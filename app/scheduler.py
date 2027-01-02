"""The background loops: a few threads, in-process, on EVERY replica.

Escalations (M2) need timing to the second, which a CronJob cannot give, so periodic work
lives here rather than in CronJobs. Running several replicas is safe (see app/locks.py):

  * the DISPATCH loop runs on every replica — escalation steps and notifications are claimed
    row by row with `SKIP LOCKED`, so replicas share the queue and nothing is sent twice;
  * the housekeeping TICK runs only on the LEADER (a Postgres advisory lock). The others
    check every interval and take over within one tick when the leader's session dies.

Each tick (leader only):
  1. resolves alerts whose sender stopped repeating them (sweep_expired);
  2. raises/clears ShorthopIngestSilent per Prometheus integration (selfmon), and forwards
     each NEW Watchdog to its Shorthop Watch check, if bound (app/watch.py);
  3. every SHADOW_CHECK_INTERVAL_SECONDS, compares each Prometheus with what is open here;
  4. pings HEARTBEAT_URL — the dead-man's switch, watched by something OUTSIDE Shorthop
     (a Shorthop Watch check's ping URL works here: see README → Shorthop Watch).
     ⚠️ Only while this process's DISPATCH loop is completing ticks (SHOR-24): the ping means
     "this Shorthop can deliver a page", so a dispatch loop that hangs while the pod stays up
     stops the ping, and the outside watcher pages — the one path that does not go through
     the dispatch that is stuck.

A second, FASTER loop (`DISPATCH_INTERVAL_SECONDS`, 5 s) runs due escalation steps and sends
pending notifications — a page must not wait 30 s for the housekeeping tick to come round.

A THIRD loop (`TRIAGE_INTERVAL_SECONDS`) works AI-triage jobs (app/triage.py). It is apart
from dispatch on purpose: an agent endpoint that hangs for its timeout delays a note, never a
page, and never the heartbeat.

A FOURTH loop (`MESSAGES_INTERVAL_SECONDS`) sends messages (M6, app/messages.py), apart from
dispatch for the same reason: other services' reports must never queue in front of a page.

A FIFTH loop (`RECEIPTS_INTERVAL_SECONDS`) asks the push relay what became of the pushes it took
(app/push_outcomes.py) and reaches people another way when a phone could not be. Apart from
dispatch because it waits on the relay.

A SIXTH loop (`STATUS_INTERVAL_SECONDS`, leader only) works out the observed state of the status
components (app/status.py). Apart from the housekeeping tick because it asks the relay about Watch
checks, and a status view must never hold up the expiry sweep or the heartbeat.

A SEVENTH loop (`PUBLISH_INTERVAL_SECONDS`, leader only) sends status pages that changed to the
relay, and confirms them every hour (app/status_publish.py).

A tick that raises is logged and the loop carries on: the loop dying silently would be the
worst possible failure for a paging tool.
"""
import logging
import threading
import time

import requests
from prometheus_client import Counter, Gauge

from . import alerts as alert_ops
from . import config as cfg
from . import (delivery, i18n, incidents, jira, locks, messages, push_outcomes, ratelimit, relay, schedules, selfmon,
               slack, status, status_publish, triage, watch)
from .db import SessionLocal
from .i18n import tr

logger = logging.getLogger(__name__)

LAST_DISPATCH = Gauge("shorthop_dispatch_last_tick_timestamp_seconds",
                      "Unix time of the last completed dispatch (escalation + delivery) tick.")
LAST_TICK = Gauge("shorthop_scheduler_last_tick_timestamp_seconds",
                  "Unix time of the last completed scheduler tick.")
HEARTBEAT_OK = Gauge("shorthop_heartbeat_last_ok_timestamp_seconds",
                     "Unix time of the last successful heartbeat ping.")
HEARTBEAT_WITHHELD = Counter("shorthop_heartbeat_withheld_total",
                             "Heartbeat pings NOT sent because the dispatch loop is stale.")
HEARTBEAT_WITHHELD.inc(0)

# monotonic time of this process's last completed dispatch tick; None = none yet
_last_dispatch_ok: float | None = None

RECEIPTS_INTERVAL_SECONDS = 5
STATUS_INTERVAL_SECONDS = 15
PUBLISH_INTERVAL_SECONDS = 5

_started = False
_last_shadow = 0.0
_last_relay = 0.0


def tick() -> dict:
    global _last_shadow, _last_relay
    out = {"expired": 0, "leader": False}
    if not locks.leader.is_leader():
        LAST_TICK.set_to_current_time()  # alive and standing by — not a stalled loop
        return out
    out["leader"] = True
    try:
        out["expired"] = alert_ops.sweep_expired()
        selfmon.check_watchdogs()
        watch.forward_watchdogs()   # to Shorthop Watch, outside this installation
        schedules.check_handovers()
        ratelimit.prune()
        messages.prune()
        if time.monotonic() - _last_shadow >= cfg.SHADOW_CHECK_INTERVAL_SECONDS:
            _last_shadow = time.monotonic()
            selfmon.check_all_shadows()
        if relay.configured() and time.monotonic() - _last_relay >= cfg.RELAY_SYNC_INTERVAL_SECONDS:
            _last_relay = time.monotonic()
            relay.housekeeping(SessionLocal, notify_unused_phone)
    finally:
        SessionLocal.remove()
    if cfg.HEARTBEAT_URL and not dispatch_healthy():
        HEARTBEAT_WITHHELD.inc()
        logger.error("heartbeat withheld: the dispatch loop has not completed a tick for %ss",
                     "?" if _last_dispatch_ok is None else int(time.monotonic() - _last_dispatch_ok))
    elif cfg.HEARTBEAT_URL:
        try:
            requests.get(cfg.HEARTBEAT_URL, timeout=10)
            HEARTBEAT_OK.set_to_current_time()
        except requests.RequestException as e:
            logger.warning("heartbeat ping failed: %s", type(e).__name__)
    LAST_TICK.set_to_current_time()
    return out


def dispatch() -> dict:
    """Run due escalation steps, then send what they queued — in that order, so a step that
    just became due is delivered in the same tick."""
    try:
        steps = incidents.run_due()
        sent = delivery.deliver_pending()
        redrawn = slack.refresh_dirty()   # Slack messages of incidents that changed
        commented = jira.refresh_dirty()  # comments queued on incidents' Jira issues
    finally:
        SessionLocal.remove()
    global _last_dispatch_ok
    _last_dispatch_ok = time.monotonic()
    LAST_DISPATCH.set_to_current_time()
    return {"steps": steps, "sent": sent, "slack": redrawn, "jira": commented}


def dispatch_healthy(now: float | None = None) -> bool:
    """Has this process's dispatch loop completed a tick recently? Never ticked counts as NOT
    healthy: a process that cannot deliver must not tell the outside it can."""
    if _last_dispatch_ok is None:
        return False
    return (now if now is not None else time.monotonic()) - _last_dispatch_ok \
        <= cfg.HEARTBEAT_DISPATCH_MAX_AGE_SECONDS


def _dispatch_loop() -> None:
    while True:
        try:
            dispatch()
        except Exception:  # noqa: BLE001
            logger.exception("dispatch tick failed")
        time.sleep(cfg.DISPATCH_INTERVAL_SECONDS)


def _triage_loop() -> None:
    """AI triage (triage.md) on its own thread, so it can never hold up a page."""
    while True:
        try:
            triage.tick()
        except Exception:  # noqa: BLE001
            logger.exception("triage tick failed")
        time.sleep(cfg.TRIAGE_INTERVAL_SECONDS)


def _messages_loop() -> None:
    """Messages (M6) on their own thread, like triage: a slow SMTP server or a backlog of
    reports delays reports, never a page."""
    while True:
        try:
            messages.deliver_pending()
        except Exception:  # noqa: BLE001
            logger.exception("messages tick failed")
        finally:
            SessionLocal.remove()
        time.sleep(cfg.MESSAGES_INTERVAL_SECONDS)


def _receipts_loop() -> None:
    """What became of pushes, on its own thread: a relay that hangs delays the answer, never a
    page."""
    while True:
        try:
            push_outcomes.poll()
        except relay.RelayError as e:
            logger.warning("could not ask what became of pushes: %s", e)
        except Exception:  # noqa: BLE001
            logger.exception("push outcomes tick failed")
        finally:
            SessionLocal.remove()
        time.sleep(RECEIPTS_INTERVAL_SECONDS)


def _status_loop() -> None:
    """The status components' observed state, on its own thread and on the leader only."""
    while True:
        try:
            if locks.leader.is_leader():
                status.tick()
        except Exception:  # noqa: BLE001
            logger.exception("status tick failed")
        finally:
            SessionLocal.remove()
        time.sleep(STATUS_INTERVAL_SECONDS)


def _publish_loop() -> None:
    """Public status pages, on their own thread: only the leader sends, so two versions of one
    page are never on their way at once."""
    while True:
        try:
            if locks.leader.is_leader():
                status_publish.tick()
        except Exception:  # noqa: BLE001
            logger.exception("status publish tick failed")
        finally:
            SessionLocal.remove()
        time.sleep(PUBLISH_INTERVAL_SECONDS)


def _loop() -> None:
    while True:
        try:
            result = tick()
            if result["expired"]:
                logger.info("scheduler: resolved %s expired alert(s)", result["expired"])
        except Exception:  # noqa: BLE001
            logger.exception("scheduler tick failed")
        time.sleep(cfg.SCHEDULER_INTERVAL_SECONDS)


def start() -> None:
    global _started
    if _started or not cfg.SCHEDULER_ENABLED:
        return
    _started = True
    threading.Thread(target=_loop, name="scheduler", daemon=True).start()
    threading.Thread(target=_dispatch_loop, name="dispatch", daemon=True).start()
    threading.Thread(target=_triage_loop, name="triage", daemon=True).start()
    threading.Thread(target=_messages_loop, name="messages", daemon=True).start()
    threading.Thread(target=_receipts_loop, name="receipts", daemon=True).start()
    threading.Thread(target=_status_loop, name="status", daemon=True).start()
    threading.Thread(target=_publish_loop, name="status-publish", daemon=True).start()
    slack.start()   # Socket Mode, on every replica — Slack delivers each click to one of them


def _unused_phone_text(lang: str, dev, owner, kind: str, when) -> tuple[str, str]:
    whose = (tr(lang, "{name}'s phone \"{phone}\"", name=owner.name or owner.email, phone=dev.name) if owner
             else tr(lang, "A phone, \"{phone}\",", phone=dev.name))
    if kind == "warning":
        date = i18n.date(lang, when, "{day} {d:02d} {month} {t:%Y}") if when else None
        subject = (tr(lang, "[Shorthop] {phone} will stop receiving pages on {date}", phone=dev.name, date=date) if date
                   else tr(lang, "[Shorthop] {phone} will stop receiving pages soon", phone=dev.name))
        paragraphs = [
            tr(lang, "{whose} has not been used with Shorthop for a month.", whose=whose),
            tr(lang, "Unless the Shorthop app is opened on it, it is signed out of the push relay on {date} and stops "
               "receiving pages. Opening the app once is enough.", date=date) if date else
            tr(lang, "Unless the Shorthop app is opened on it, it is soon signed out of the push relay and stops "
               "receiving pages. Opening the app once is enough."),
            tr(lang, "If the phone is no longer used, unpair it in Shorthop (My account → Phones) to free its seat now.")]
    else:
        subject = tr(lang, "[Shorthop] {phone} was signed out and no longer receives pages", phone=dev.name)
        if kind == "app_removed":
            why = tr(lang, "{whose} no longer has the Shorthop app (or its notifications were reset), so it was signed "
                     "out of the push relay.", whose=whose)
        elif kind == "signed_out_there":
            why = tr(lang, "{whose} was signed out on the push relay's account page.", whose=whose)
        else:
            why = tr(lang, "{whose} went unused for two months and was signed out of the push relay.", whose=whose)
        paragraphs = [why + " " + tr(lang, "It receives no pages until the Shorthop app is opened on it again.")]
    if cfg.PUBLIC_URL:
        paragraphs.append(f"{cfg.PUBLIC_URL}/account?tab=phones")
    return subject, "\n\n".join(paragraphs) + "\n"


def notify_unused_phone(dev, kind: str, when) -> None:
    """Email a phone's owner and every admin that the push relay is about to sign it out
    (kind="warning", at `when`) or has: unused ("signed_out"), the app was removed
    ("app_removed"), or by somebody there ("signed_out_there"). Best effort: the warning push
    to the phone itself has already gone out from the relay."""
    from .models import User

    db = SessionLocal
    owner = dev.user
    to = {u.email: u for u in db.query(User).filter(User.role == "admin", User.disabled.is_(False)).all()}
    if owner is not None and not owner.disabled:
        to[owner.email] = owner
    for addr in sorted(to):
        try:
            delivery.send_email(addr, *_unused_phone_text(i18n.for_user(to[addr]), dev, owner, kind, when))
        except delivery.DeliveryError as e:
            logger.warning("unused-phone notice to %s failed: %s", addr, e)
