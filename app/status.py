"""Status components: reading their sources and storing what was observed (M7).

The leader works every component out each STATUS_INTERVAL_SECONDS (scheduler), and an edit does
it at once. Two kinds of source:

* `alerts` — the open alerts its matchers match, whoever sent them (an uptime service posting
  to a `webhook` integration is one of these). Silenced and inhibited alerts do not count: a
  person, or a rule, said to look away. Acknowledged ones do — somebody is on it, but it is
  still broken.
* `watch` — a Shorthop Watch check, asked of the push relay at most once per
  WATCH_REFRESH_SECONDS. The last answer is kept, so one failed request changes nothing; after
  WATCH_STALE_SECONDS without an answer the source is `unknown`.

⚠️ Nothing here may show green by default. No source, no answer, or no recent look = `unknown`.
"""
from __future__ import annotations

import datetime as dt
import logging
import time

from sqlalchemy import select, update

from . import alerts as alert_ops
from . import config as cfg
from . import relay, watch
from .core import matchers, routing
from .core import status as core
from .db import SessionLocal
from .models import Inhibition, Integration, Occurrence, StatusComponent, StatusSource, aware, now
from .i18n import text

logger = logging.getLogger(__name__)

WATCH_REFRESH_SECONDS = 60
WATCH_STALE_SECONDS = 300
# Older than this and the stored state is not believed (the leader's loop is not running).
STALE_SECONDS = 120
MAX_REASONS = 10

_last_watch = 0.0


def tick() -> None:
    """Leader only."""
    global _last_watch
    if time.monotonic() - _last_watch >= WATCH_REFRESH_SECONDS:
        _last_watch = time.monotonic()
        refresh_watch()
    evaluate()


def refresh_watch() -> None:
    """Ask the relay for every Watch check and keep the answer on the sources that use one.
    Never raises: the previous answer stands until it is too old."""
    db = SessionLocal
    if db.scalar(select(StatusSource.id).where(StatusSource.kind == "watch").limit(1)) is None:
        return
    db.commit()  # no transaction held open across the request
    try:
        resp = watch.call("GET", "/checks")
        if resp.status_code != 200:
            raise relay.RelayError(text("the push relay answered HTTP {code}", code=resp.status_code))
        checks = {c["id"]: c for c in resp.json()["checks"]}
    except (relay.RelayError, ValueError, KeyError, TypeError) as e:
        logger.warning("Watch checks not read for the status components: %s", e)
        return
    t = now()
    for sid, cid in db.execute(select(StatusSource.id, StatusSource.watch_check_id).where(
            StatusSource.kind == "watch")).all():
        c = checks.get(cid)
        seen = {k: c.get(k) for k in ("name", "state", "paused", "down_since")} if c else None
        if seen is None:
            # Keep the name: "Backups no longer exists" says more than an id.
            old = db.scalar(select(StatusSource.watch_seen).where(StatusSource.id == sid)) or {}
            seen = {"name": old.get("name"), "state": "missing"}
        db.execute(update(StatusSource).where(StatusSource.id == sid)
                   .values(watch_seen=seen, watch_seen_at=t),
                   execution_options={"synchronize_session": False})
    db.commit()
    db.expire_all()


def _live_alerts() -> list[Occurrence]:
    """Open alerts that count: neither silenced nor inhibited (the test paging uses)."""
    db = SessionLocal
    rows = db.scalars(select(Occurrence).where(Occurrence.resolved_at.is_(None))
                      .order_by(Occurrence.started_at)).all()
    if not rows:
        return []
    silences = alert_ops.active_silences()
    rules = [{"source_matchers": r.source_matchers, "target_matchers": r.target_matchers,
              "equal": r.equal or []}
             for r in db.scalars(select(Inhibition).where(Inhibition.enabled.is_(True))).all()]
    firing = [o.labels or {} for o in rows]
    return [o for o in rows
            if not alert_ops.silenced_by(o, silences)
            and not (rules and routing.inhibited(o.labels or {}, firing, rules))]


def _parse(v) -> dt.datetime | None:
    try:
        return aware(dt.datetime.fromisoformat(v)) if v else None
    except (TypeError, ValueError):
        return None


def _observe(src: StatusSource, live: list[Occurrence], t: dt.datetime) -> tuple[str, list[dict]]:
    """(state, reasons) of one source. A reason is given for anything but operational."""
    def reason(state, why, since=None, alert_id=None):
        return {"source_id": src.id, "state": state, "text": why, "alert_id": alert_id,
                "since": since.isoformat() if since else None}

    if src.kind == "watch":
        seen_at = aware(src.watch_seen_at) if src.watch_seen_at else None
        fresh = seen_at is not None and (t - seen_at).total_seconds() <= WATCH_STALE_SECONDS
        check = src.watch_seen
        state, why = core.watch_state(check, fresh, src.impact)
        if state == core.OPERATIONAL:
            return state, []
        failing = state in (core.DOWN, core.DEGRADED)
        name = (check or {}).get("name") or text("Watch check")
        return state, [reason(state, f"{name}: {why}",
                              _parse(check.get("down_since")) if failing else None)]

    out = []
    for o in live:
        if not matchers.matches(src.matchers, o.labels or {}):
            continue
        state = core.alert_state(o.severity, src.impact)
        if state is None:
            continue
        summary = str((o.annotations or {}).get("summary") or "").strip()
        out.append(reason(state, f"{o.alertname}: {summary}"[:300] if summary else o.alertname,
                          aware(o.started_at), o.id))
    return (core.worst(r["state"] for r in out) if out else core.OPERATIONAL), out


def evaluate() -> None:
    """Work out and store the observed state of every component."""
    db = SessionLocal
    comps = db.scalars(select(StatusComponent)).all()
    if not comps:
        db.commit()
        return
    live = _live_alerts()
    t = now()
    for c in comps:
        states, why = [], []
        for src in c.sources:
            state, reasons = _observe(src, live, t)
            states.append(state)
            why += reasons
        state = core.worst(states)
        if not c.sources:
            why = [{"source_id": None, "state": state, "text": text("No source yet"), "since": None,
                    "alert_id": None}]
        began = [b for r in why if r["state"] == state and (b := _parse(r["since"]))]
        previous_since = aware(c.observed_since) if c.observed_since else None
        # By statement, not through the object: a component deleted by the other replica in
        # the meantime must not fail the whole round.
        db.execute(update(StatusComponent).where(StatusComponent.id == c.id).values(
            observed=state, observed_at=t,
            observed_since=core.since(state, c.observed, previous_since, began, t),
            observed_why=sorted(why, key=lambda r: core.STATES.index(r["state"]))[:MAX_REASONS],
        ), execution_options={"synchronize_session": False})
    db.commit()
    db.expire_all()


def view(c: StatusComponent, t: dt.datetime) -> dict:
    """A component's observed state as shown: the stored one, unless it is too old to believe."""
    at = aware(c.observed_at) if c.observed_at else None
    if at is None or (t - at).total_seconds() > STALE_SECONDS:
        return {"state": core.UNKNOWN, "since": at,
                "why": [{"source_id": None, "state": core.UNKNOWN, "since": None, "alert_id": None,
                         "text": text("Shorthop has stopped checking") if at else text("Not checked yet")}]}
    return {"state": c.observed, "since": aware(c.observed_since) if c.observed_since else None,
            "why": c.observed_why or []}


def silent_integrations(t: dt.datetime) -> list[str]:
    """Prometheus integrations whose Watchdog has stopped. Their alerts are not arriving, so
    "no alert" from them proves nothing — the page says so beside the states."""
    limit = t - dt.timedelta(minutes=cfg.WATCHDOG_STALE_MINUTES)
    return [i.name for i in SessionLocal.scalars(select(Integration).where(
        Integration.kind == "prometheus", Integration.enabled.is_(True),
        Integration.archived_at.is_(None), Integration.last_watchdog_at.is_not(None))
        .order_by(Integration.name)).all() if aware(i.last_watchdog_at) < limit]
