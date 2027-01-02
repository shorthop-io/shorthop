"""Did the page reach the phone — and if not, reach the person another way.

A page is `sent` once the relay and Expo have taken it. What Google / Apple said comes later;
the relay learns it and `poll()` asks for it (outbound only, so a self-hosted server needs no
inbound port). A push they refused turns from `sent` to `failed`, with the reason.

`push_failed()` is what follows from ANY push that did not get through, whenever we learn it:
when no phone of that person can have been reached by this step, their delayed pages ("email me
if I have not reacted in 5 minutes") go out NOW, and a person with nothing else is emailed even
if their rules only say push. ☠️ Somebody who chose push only and whose phone is dead would
otherwise simply never be told. Where texting is set up and they gave a number, they are texted as
well: an email wakes nobody. A text or call that cannot be made is followed up the same way.

The app also says, by itself, that a page ARRIVED (`received_at`, through the relay). From a phone
that does this, silence means something: after UNCONFIRMED_AFTER the person is reached another way
as well. The page stays `sent` — the phone may be off, and show it later.

⚠️ `poll()` runs on its own thread (scheduler._receipts_loop): it waits on the relay, and a page
must never wait on that. No lock or transaction is held while the relay answers.
"""
from __future__ import annotations

import datetime as dt
import logging

from prometheus_client import Counter
from sqlalchemy import select

from . import relay, telephony
from .db import SessionLocal
from .i18n import text
from .models import Device, Incident, Notification, User, aware, now

logger = logging.getLogger(__name__)

FALLBACKS = Counter("shorthop_push_fallbacks_total",
                    "Pushes that reached no phone of a person, by what was done instead.", ["action"])
for _a in ("brought_forward", "emailed", "already_told", "texted", "nothing"):
    FALLBACKS.labels(_a)

# Ages (seconds since sending) at which to ask; just behind the relay's own checks. Hourly after.
CHECK_AGES = (20, 35, 50, 75, 130, 310, 915, 1815)
THEN_EVERY = 3600
GIVE_UP_AFTER = 26 * 3600       # the relay settles every push within a day
BATCH = 200
# A phone that confirms does so within seconds. ⚠️ Not shorter: it costs a second alarm.
UNCONFIRMED_AFTER = 120
# Everything one escalation step sent is written in one transaction, moments apart.
SAME_STEP = dt.timedelta(seconds=10)
# A push still being retried counts as "not getting through" from this attempt on.
TRIES_BEFORE_FALLBACK = 2

REASONS = {
    "DeviceNotRegistered": "the Shorthop app is no longer on this phone",
    "InvalidCredentials": "Google / Apple refused the push service's credentials",
    "MismatchSenderId": "Google / Apple refused the push service's credentials",
}


def next_check(sent_at: dt.datetime, t: dt.datetime) -> dt.datetime | None:
    """When to ask (again) at `t` about a push sent at `sent_at`; None = stop asking."""
    age = (t - sent_at).total_seconds()
    ahead = next((a for a in CHECK_AGES if a > age), None)
    if ahead is None:
        ahead = CHECK_AGES[-1] + THEN_EVERY * (int((age - CHECK_AGES[-1]) // THEN_EVERY) + 1)
    return sent_at + dt.timedelta(seconds=ahead) if ahead <= GIVE_UP_AFTER else None


def await_outcome(n: Notification, delivery_id: int | None) -> None:
    """`n` was just sent. Remember to ask what became of it, if there is anything to ask."""
    if delivery_id is None:
        return
    n.relay_delivery_id, n.receipt_status = delivery_id, "pending"
    n.receipt_check_at = next_check(aware(n.sent_at), aware(n.sent_at))


def poll() -> int:
    """Ask the relay about the pushes that are due. Returns how many were settled. Raises
    relay.RelayError when it cannot answer; those pushes are simply asked about again later."""
    if not relay.configured():
        return 0
    db, t = SessionLocal, now()
    # Claimed by moving the next check on, and committed BEFORE asking: another replica skips
    # them, and a crash costs one check, never the push.
    # `ok` with a check still planned = accepted, and we are waiting for the phone itself.
    due = db.scalars(select(Notification).where(
        Notification.receipt_status.in_(("pending", "ok")), Notification.receipt_check_at <= t)
        .order_by(Notification.receipt_check_at).limit(BATCH).with_for_update(skip_locked=True)).all()
    ask: dict[str, int] = {}
    for n in due:
        n.receipt_check_at = next_check(aware(n.sent_at), t)
        if n.receipt_check_at is not None:
            ask[n.id] = n.relay_delivery_id
        elif n.receipt_status == "pending":
            n.receipt_status = "unknown"
    db.commit()
    if not ask:
        return 0
    answers = relay.outcomes(sorted(set(ask.values())))
    settled = 0
    for nid, delivery_id in ask.items():
        # Not in the answer = not this installation's (the relay key was changed since).
        said = answers.get(delivery_id) or relay.Outcome("unknown")
        try:
            done, unreached = _settle(db, nid, said, t)
            db.commit()
            settled += done
            if unreached:
                push_failed(db, nid)
        except Exception:  # noqa: BLE001 — one row must not stop the others
            db.rollback()
            logger.exception("notification %s: could not record what became of it", nid)
    return settled


def _settle(db, nid: str, said: relay.Outcome, t: dt.datetime) -> tuple[bool, bool]:
    """Write down what the relay said. Returns (nothing more to ask, reach the person another way)."""
    n = db.scalar(select(Notification).where(Notification.id == nid)
                  .with_for_update().execution_options(populate_existing=True))
    if n is None or n.receipt_status not in ("pending", "ok") or n.received_at is not None:
        return False, False
    dev = db.get(Device, n.destination)
    if said.received_at is not None:
        # Whatever Google / Apple have yet to say, it is there.
        n.received_at, n.receipt_status, n.receipt_check_at = said.received_at, "ok", None
        if dev is not None:
            dev.confirms = True
        return True, False
    if said.status == "error":
        from .delivery import SENT
        n.receipt_status, n.status, n.receipt_check_at = "error", "failed", None
        n.error = (f"push: {REASONS.get(said.error, 'Google / Apple refused it')} "
                   f"({said.error or 'no reason given'})")
        SENT.labels("push", "failed").inc()
        logger.warning("notification %s did not reach the phone: %s", n.id, n.error)
        # Once per page: already done if we had given up waiting for it.
        return True, n.unconfirmed_at is None
    if said.status != "pending":
        n.receipt_status = "ok" if said.status == "ok" else "unknown"
    waiting = dev is not None and dev.confirms is not None and n.receipt_status != "unknown"
    if said.status != "pending" and not waiting:
        n.receipt_check_at = None
        return True, False
    if waiting and dev.confirms and n.unconfirmed_at is None and (t - aware(n.sent_at)).total_seconds() >= UNCONFIRMED_AFTER:
        n.unconfirmed_at = t
        logger.warning("notification %s: the phone has not confirmed the page", n.id)
        return False, True
    return False, False


def _may_have_arrived(n: Notification) -> bool:
    if n.unconfirmed_at is not None and n.received_at is None:
        return False
    return n.status == "sent" or (n.status == "pending" and not n.until_ack
                                  and n.attempts < TRIES_BEFORE_FALLBACK)


def push_failed(db, nid: str) -> None:
    """A page to a phone did not get through, or it does not say so. See the module docstring.

    ⚠️ Call it AFTER committing that failure: this is a transaction of its own that locks the
    incident first and never waits for a notification. Holding the notification's lock while
    asking for the incident's would deadlock with a reassign, which takes them the other way
    round. Never raises."""
    try:
        n = db.get(Notification, nid)
        if n is not None:
            _reach_another_way(db, n)
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()
        logger.exception("notification %s: could not fall back from a failed push", nid)


def _reach_another_way(db, n: Notification) -> None:
    from . import incidents

    if n.kind not in ("push", "sms", "voice") or n.event not in ("triggered", "escalated"):
        return
    dev = db.get(Device, n.destination) if n.kind == "push" else None
    user = dev.user if dev else db.get(User, n.destination.removeprefix("user:"))
    if user is None or user.disabled:
        return
    # Locked: two phones of one person failing at once, on two replicas, would otherwise each
    # see the other's page as still under way, and neither would fall back.
    inc = db.scalar(select(Incident).where(Incident.id == n.incident_id).with_for_update()
                    .execution_options(populate_existing=True))
    if inc is None or inc.status != "triggered":
        return      # somebody is on it

    phones = set(db.scalars(select(Device.id).where(Device.user_id == user.id)))
    created = aware(n.created_at)
    step = db.scalars(select(Notification).where(
        Notification.incident_id == inc.id, Notification.event == n.event,
        Notification.step.is_(None) if n.step is None else Notification.step == n.step,
        Notification.created_at >= created - SAME_STEP,
        Notification.created_at <= created + SAME_STEP, Notification.id != n.id)
        .execution_options(populate_existing=True)).all()
    mine = [o for o in step if (o.kind == "push" and o.destination in phones)
            or (o.channel_id is None and ((o.kind == "email" and o.destination == user.email)
                                          or (o.kind in ("slack", "sms", "voice") and o.destination == f"user:{user.id}")))]
    lead = (f"could not {'text' if n.kind == 'sms' else 'call'} {user.email}: {n.error or 'unknown reason'}"
            if dev is None else
            f"could not page {user.email} on {dev.name}: {n.error or 'unknown reason'}"
            if n.unconfirmed_at is None else
            f"{dev.name} of {user.email} has not confirmed the page")
    if any(o.kind == "push" and _may_have_arrived(o) for o in mine):
        incidents._incident_event(inc, "escalation", "shorthop", f"{lead} — another phone was paged")
        return

    waiting = [o.id for o in mine if o.status == "pending" and o.until_ack]
    # SKIP LOCKED: one being sent this moment needs no hurrying (and must not be waited for).
    ahead = db.scalars(select(Notification).where(
        Notification.id.in_(waiting), Notification.status == "pending")
        .with_for_update(skip_locked=True)).all() if waiting else []
    if waiting:
        for o in ahead:
            o.next_attempt_at = min(aware(o.next_attempt_at), now())
        did, action = text("sending their delayed pages now"), "brought_forward"
    elif any(o.kind != "push" and o.status in ("sent", "pending") for o in mine):
        did, action = text("they were told another way"), "already_told"
    elif any(o.kind == "email" for o in mine):
        did, action = text("and email failed too"), "nothing"
    else:
        db.add(Notification(
            incident_id=inc.id, event=n.event, step=n.step, kind="email",
            target=f"user {user.email} — email, no phone could be reached"[:300],
            destination=user.email, status="pending", next_attempt_at=now(), until_ack=True,
            # Belongs to that step, so a second phone failing later finds it and sends no other.
            created_at=n.created_at))
        did, action = text("emailing them instead"), "emailed"
    # One text per step, and never after one that failed.
    if (n.kind != "sms" and not any(o.kind == "sms" for o in mine)
            and telephony.ready("sms") and telephony.e164(user.phone)):
        db.add(Notification(
            incident_id=inc.id, event=n.event, step=n.step, kind="sms",
            target=f"user {user.email} — text, no phone could be reached"[:300],
            destination=f"user:{user.id}", status="pending", next_attempt_at=now(), until_ack=True,
            created_at=n.created_at))
        did, action = (text("texting them instead") if action == "nothing"
                       else text("{did}, and texting them", did=did)), "texted"
    FALLBACKS.labels(action).inc()
    incidents._incident_event(inc, "escalation", "shorthop", f"{lead} — {did}")
    incidents._slack(db, inc, text(":warning: Could not reach {who} by phone — {did}",
                                   who=user.name or user.email, did=did))
