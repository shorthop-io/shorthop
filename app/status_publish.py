"""Publishing status pages (M7 step 2): the public snapshot and its outbox.

A published page is sent to the push relay as ONE snapshot — name, components with their
published state, events and updates — with a revision number. The relay hands it to the Worker
that serves the page, so the page stays up when this server does not.

* Every change that customers would see calls `touch(page)` in its own transaction; the leader's
  publish loop sends the newest snapshot. A failed send is tried again, with a pause that grows
  to MAX_RETRY_SECONDS.
* Every CONFIRM_SECONDS an unchanged page is sent again. That is what lets the page say "last
  confirmed 14:02" instead of a green nobody stands behind when we go quiet.

⚠️ `snapshot` is the whole list of what leaves this server. It never carries who wrote an update,
which incidents an event is about, an observed state, a source or a label.
"""
from __future__ import annotations

import datetime as dt
import logging

from prometheus_client import Counter
from sqlalchemy import or_, select, update

from . import relay
from .core import status as core
from .db import SessionLocal
from .models import StatusEvent, StatusPage, aware, now

logger = logging.getLogger(__name__)

# Hourly, not more often: every confirmation is a write to the Workers KV behind all hosted pages,
# and Cloudflare's free plan has 1,000 a day for the whole account (the canaries use 576).
CONFIRM_SECONDS = 3600
RETRY_SECONDS = 10
MAX_RETRY_SECONDS = 300
HISTORY_DAYS = 90
MAX_EVENTS = 100

SENDS = Counter("shorthop_status_publishes_total", "Status page snapshots sent, by outcome.", ["outcome"])
for _o in ("ok", "retry", "refused"):
    SENDS.labels(_o)


def touch(page: StatusPage) -> None:
    """The public page changed: send it. A page nobody has published has nothing to send. The
    caller commits."""
    if not page.published:
        return
    _bump(page)


def _bump(page: StatusPage) -> None:
    # Locked and re-read, so two people saving at once get two revisions.
    SessionLocal.flush()
    current = SessionLocal.scalar(select(StatusPage.revision).where(StatusPage.id == page.id)
                                  .with_for_update())
    page.revision = max((current or 0) + 1, int(now().timestamp() * 1000))
    page.next_send_at, page.send_attempts, page.send_error = now(), 0, None


def publish(page: StatusPage, slug: str) -> None:
    page.slug, page.published = slug, True
    page.published_at = page.published_at or now()
    _bump(page)


def withdraw(page: StatusPage) -> None:
    """Take the public page down. The row stays until the relay has confirmed it is gone."""
    page.published = False
    _bump(page)


def withdrawing(page: StatusPage) -> bool:
    return not page.published and page.revision != page.sent_revision


def events(page_id: str, limit: int = MAX_EVENTS) -> list[StatusEvent]:
    """Open events, and what ended in the last HISTORY_DAYS, newest first."""
    since = now() - dt.timedelta(days=HISTORY_DAYS)
    rows = SessionLocal.scalars(select(StatusEvent).where(
        StatusEvent.page_id == page_id,
        or_(StatusEvent.ended_at.is_(None), StatusEvent.ended_at >= since))
        # Open ones first, so a long history can never push out what is going on now.
        .order_by(StatusEvent.ended_at.is_not(None), StatusEvent.started_at.desc())
        .limit(limit)).all()
    return list(rows)


def published_states(page: StatusPage, evs: list[StatusEvent]) -> dict[str, str]:
    """{component id: what the public page says}."""
    impacts: dict[str, list[str]] = {c.id: [] for c in page.components}
    for e in evs:
        if e.ended_at is None:
            for c in e.components:
                impacts.setdefault(c.id, []).append(e.impact)
    return {cid: core.published_state(v) for cid, v in impacts.items()}


def _iso(t: dt.datetime | None) -> str | None:
    return aware(t).astimezone(dt.timezone.utc).isoformat(timespec="seconds") if t else None


def snapshot(page: StatusPage) -> dict:
    evs = events(page.id)
    states = published_states(page, evs)
    return {
        "slug": page.slug, "revision": page.revision, "name": page.name, "language": page.language,
        "components": [{"id": c.id, "name": c.name, "group": c.group, "state": states[c.id],
                        "since": _iso(max(aware(page.published_at), aware(c.created_at)))}
                       for c in page.components],
        "events": [{"id": e.id, "kind": e.kind, "title": e.title, "impact": e.impact,
                    "state": e.state, "started_at": _iso(e.started_at), "ended_at": _iso(e.ended_at),
                    "components": [c.id for c in e.components],
                    "updates": [{"at": _iso(u.at), "state": u.state, "impact": u.impact, "text": u.text}
                                for u in reversed(e.updates)]}
                   for e in evs],
    }


def tick() -> int:
    """Send every page that is due. Leader only. Returns how many were sent."""
    db = SessionLocal
    due = db.scalars(select(StatusPage.id).where(
        StatusPage.next_send_at.is_not(None), StatusPage.next_send_at <= now())
        .order_by(StatusPage.next_send_at)).all()
    sent = 0
    for pid in due:
        page = db.get(StatusPage, pid, populate_existing=True)
        if page is not None:
            sent += _send(page)
    return sent


def _send(page: StatusPage) -> int:
    db = SessionLocal
    pid, name, revision, attempts = page.id, page.name, page.revision, page.send_attempts
    body = snapshot(page) if page.published else None
    db.commit()  # no transaction held open across the request
    t = now()
    try:
        url = relay.put_status_page(pid, body) if body else relay.delete_status_page(pid)
    except relay.RelayError as e:
        refused = isinstance(e, relay.StatusPageRefused)
        SENDS.labels("refused" if refused else "retry").inc()
        wait = MAX_RETRY_SECONDS if refused else min(RETRY_SECONDS * 2 ** min(attempts, 10),
                                                     MAX_RETRY_SECONDS)
        logger.warning("status page %s not published: %s", name, e)
        # Only if nobody changed the page meanwhile: a change is due now, not after the pause.
        db.execute(update(StatusPage).where(StatusPage.id == pid, StatusPage.revision == revision)
                   .values(next_send_at=now() + dt.timedelta(seconds=wait),
                           send_attempts=attempts + 1, send_error=str(e)[:500]),
                   execution_options={"synchronize_session": False})
        db.commit()
        db.expire_all()
        return 0
    SENDS.labels("ok").inc()
    db.execute(update(StatusPage).where(StatusPage.id == pid)
               .values(sent_revision=revision, confirmed_at=t, public_url=url),
               execution_options={"synchronize_session": False})
    db.execute(update(StatusPage).where(StatusPage.id == pid, StatusPage.revision == revision)
               .values(next_send_at=t + dt.timedelta(seconds=CONFIRM_SECONDS) if body else None,
                       send_attempts=0, send_error=None),
               execution_options={"synchronize_session": False})
    db.commit()
    db.expire_all()
    return 1
