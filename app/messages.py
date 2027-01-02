"""Messages (M6): what other services send through Shorthop that is not an alert — a weekly
report by email, a "deploy finished" note in Slack.

A caller holds a key (an integration of kind `messages`) and names channels the key is
allowed to use; it never names addresses. `accept` writes the message and one pending
delivery per destination in one transaction; `deliver_pending` sends them from the
MESSAGES loop (app/scheduler.py), which is apart from the paging dispatch loop on purpose:
a slow SMTP server or a backlog of 500 reports delays reports, never a page.

Nothing here touches incidents, silences or alert history.
"""
import base64
import binascii
import datetime as dt
import json
import logging
import re

from prometheus_client import Counter
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from . import config as cfg
from . import ratelimit
from .db import SessionLocal
from . import i18n
from .i18n import text
from .delivery import DeliveryError, post_webhook, send_email
from .models import Channel, Integration, Message, MessageAttachment, MessageDelivery, now

logger = logging.getLogger(__name__)

SENT = Counter("shorthop_messages_total", "Message delivery attempts, by kind and outcome.",
               ["kind", "outcome"])
for _k in ("email", "webhook", "slack"):
    for _o in ("sent", "retry", "failed"):
        SENT.labels(_k, _o)

SLACK_MAX_TEXT = 39000   # chat.postMessage truncates at 40 000


class Refused(Exception):
    """Why a send request is refused, with its HTTP status. Caller-safe."""

    def __init__(self, status: int, message: str, retry_after: int | None = None):
        super().__init__(message)
        self.status, self.message, self.retry_after = status, message, retry_after


# --- accepting -------------------------------------------------------------------------------

def _channels(key: Integration, names: list[str]) -> list[Channel]:
    """The channels named, each one the key is allowed to use. Named by name (what a caller
    writes in its config) or id."""
    allowed = {c.id: c for c in SessionLocal.scalars(
        select(Channel).where(Channel.id.in_(key.allowed_channels or [])))}
    by_name = {c.name: c for c in allowed.values()}
    out = []
    for name in dict.fromkeys(names):
        ch = by_name.get(name) or allowed.get(name)
        if ch is None:
            raise Refused(403, f"this key may not send to '{name}'")
        if not ch.enabled:
            raise Refused(409, f"channel '{ch.name}' is disabled")
        out.append(ch)
    return out


def _destinations(ch: Channel) -> list[str | None]:
    if ch.kind == "email":
        to = [a for a in (ch.config or {}).get("to", []) if a]
        if not to:
            raise Refused(409, f"channel '{ch.name}' has no addresses")
        return to
    return [None]


# type/subtype, as a mail client and Slack expect it.
_CONTENT_TYPE = re.compile(r"^[a-z0-9][a-z0-9!#$&^_.+-]*/[a-z0-9][a-z0-9!#$&^_.+-]*$")


def _attachments(items: list[dict] | None) -> list[MessageAttachment]:
    """Decode and check the attachments of a send request. The name is a plain file name (no
    path, no line breaks: it ends up in a mail header); the bytes, together, at most
    MESSAGE_MAX_BYTES."""
    out, total = [], 0
    for k, item in enumerate(items or []):
        name = str(item.get("name") or "").strip()
        if not name or len(name) > 200 or any(c in name for c in "/\\\r\n\0"):
            raise Refused(422, f"attachment {k + 1}: name must be a plain file name")
        ctype = str(item.get("content_type") or "application/octet-stream").strip().lower()
        if not _CONTENT_TYPE.match(ctype) or len(ctype) > 100:
            raise Refused(422, f"attachment {name}: content_type must look like text/csv")
        try:
            data = base64.b64decode(str(item.get("content_b64") or ""), validate=True)
        except (binascii.Error, ValueError):
            raise Refused(422, f"attachment {name}: content_b64 is not valid base64") from None
        total += len(data)
        if total > cfg.MESSAGE_MAX_BYTES:
            raise Refused(413, f"attachments are over {cfg.MESSAGE_MAX_BYTES} bytes together")
        out.append(MessageAttachment(position=k, name=name, content_type=ctype, size=len(data),
                                     data=data))
    return out


def accept(key: Integration, body: dict) -> tuple[Message, bool]:
    """Queue a message. Returns (message, created); created=False is a repeat of an earlier
    request with the same idempotency key — nothing new is sent."""
    db = SessionLocal
    idem = body.get("idempotency_key")
    if idem:
        old = db.scalar(select(Message).where(Message.integration_id == key.id,
                                              Message.idempotency_key == idem))
        if old is not None:
            return old, False
    if ratelimit.hit("messages", key.id, cfg.MESSAGES_PER_MINUTE, 60):
        raise Refused(429, f"more than {cfg.MESSAGES_PER_MINUTE} messages a minute from this key",
                      retry_after=60)
    pending = db.scalar(select(func.count(MessageDelivery.id)).join(Message).where(
        Message.integration_id == key.id, MessageDelivery.status == "pending"))
    if pending >= cfg.MESSAGES_MAX_PENDING:
        raise Refused(429, f"this key already has {pending} deliveries waiting — try later",
                      retry_after=60)
    channels = _channels(key, body["channels"])
    msg = Message(integration_id=key.id, sender=key.name, subject=body.get("subject"),
                  text=body["text"], html=body.get("html"), blocks=body.get("blocks"),
                  idempotency_key=idem, attachments=_attachments(body.get("attachments")))
    for ch in channels:
        for dest in _destinations(ch):
            msg.deliveries.append(MessageDelivery(channel_id=ch.id, channel_name=ch.name,
                                                  kind=ch.kind, destination=dest))
    db.add(msg)
    key.last_received_at = now()
    try:
        db.commit()
    except IntegrityError:
        # The same idempotency key, sent twice at the same moment: the other one won.
        db.rollback()
        old = db.scalar(select(Message).where(Message.integration_id == key.id,
                                              Message.idempotency_key == idem))
        if old is None:
            raise
        return old, False
    return msg, True


# --- sending ---------------------------------------------------------------------------------

_PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


def _headline(m: Message) -> str:
    return m.subject or (m.text.strip().splitlines() or [""])[0][:200]


def webhook_body(m: Message) -> dict:
    return {"version": "1", "event": "message",
            "message": {"id": m.id, "sender": m.sender, "subject": m.subject, "text": m.text,
                        "html": m.html,
                        "created_at": m.created_at.isoformat() if m.created_at else None,
                        # Names and sizes only: a webhook gets no file bytes.
                        "attachments": [{"name": a.name, "content_type": a.content_type,
                                         "size": a.size} for a in m.attachments]}}


def render_template(template: str, m: Message) -> bytes:
    """A webhook channel's body template, for a message. The placeholders a template made for
    pages most often uses — {{text}}, {{headline}}, {{title}} — mean the same here, so one
    Discord or Teams channel serves both; every other placeholder renders empty."""
    values = {"text": (f"{m.subject}\n{m.text}" if m.subject else m.text), "headline": _headline(m),
              "title": _headline(m), "subject": m.subject or "", "body": m.text, "sender": m.sender,
              "event": "message"}

    def sub(match):
        return json.dumps(str(values.get(match.group(1), "")))[1:-1]
    out = _PLACEHOLDER.sub(sub, template)
    try:
        json.loads(out)
    except ValueError as e:
        raise DeliveryError(f"the body template does not render to valid JSON ({e})") from None
    return out.encode()


def _files(m: Message) -> list[MessageAttachment]:
    if any(a.data is None for a in m.attachments):
        # Cleared once every delivery was sent; only a retry of an old message gets here.
        raise DeliveryError(text("the attachments are no longer stored"))
    return list(m.attachments)


def _send_slack(ch: Channel, m: Message, d: MessageDelivery) -> None:
    """The text as one message, then the attachments in its thread. `d.ref` remembers the
    posted message, so a retry after a failed upload does not post the text twice."""
    from . import slack
    conv = (ch.config or {}).get("channel_id")
    if not conv:
        raise DeliveryError(i18n.text("Slack: {why}", why=i18n.text("the channel has no Slack channel set")))
    files = _files(m)
    text = f"*{slack._esc(m.subject)}*\n{m.text}" if m.subject else m.text
    params = {"channel": conv, "text": text[:SLACK_MAX_TEXT], "unfurl_links": False,
              "unfurl_media": False}
    if m.blocks:
        params["blocks"] = m.blocks
    try:
        if d.ref is None:
            d.ref = slack.api("chat.postMessage", **params).get("ts") or ""
        if files:
            slack.upload(conv, d.ref or None, [(a.name, a.data) for a in files])
    except slack.SlackError as e:
        raise DeliveryError(f"Slack: {e}") from None


def _send(db, d: MessageDelivery) -> None:
    ch = db.get(Channel, d.channel_id) if d.channel_id else None
    if ch is None:
        raise DeliveryError(text("the channel no longer exists"))
    if not ch.enabled:
        raise DeliveryError(text("the channel is disabled"))
    m = d.message
    if d.kind == "email":
        send_email(d.destination, m.subject or _headline(m), m.text, html=m.html,
                   attachments=[(a.name, a.content_type, a.data) for a in _files(m)])
    elif d.kind == "slack":
        _send_slack(ch, m, d)
    elif d.kind == "webhook":
        config = ch.config or {}
        template = config.get("body_template")
        raw = (render_template(template, m) if template
               else json.dumps(webhook_body(m), separators=(",", ":"), default=str).encode())
        post_webhook(config, raw, "message", ch.secret)
    else:
        raise DeliveryError(f"unknown kind {d.kind}")


def _claim(db, t: dt.datetime, skip: set[str]) -> MessageDelivery | None:
    """One due delivery, locked; the lock is held while it is sent (see delivery._claim_pending)."""
    return db.scalar(select(MessageDelivery).where(
        MessageDelivery.status == "pending", MessageDelivery.next_attempt_at <= t,
        MessageDelivery.id.not_in(skip or {""}))
        .order_by(MessageDelivery.created_at).limit(1).with_for_update(skip_locked=True))


def _deliver_one(db, d: MessageDelivery) -> None:
    d.attempts += 1
    try:
        _send(db, d)
        d.status, d.sent_at, d.error = "sent", now(), None
        SENT.labels(d.kind, "sent").inc()
    except DeliveryError as e:
        d.error = str(e)
        if d.attempts >= cfg.DELIVERY_MAX_ATTEMPTS:
            d.status = "failed"
            SENT.labels(d.kind, "failed").inc()
            logger.warning("message delivery %s failed for good: %s", d.id, e)
        else:
            d.next_attempt_at = now() + dt.timedelta(
                seconds=cfg.DELIVERY_RETRY_BASE_SECONDS * 2 ** (d.attempts - 1))
            SENT.labels(d.kind, "retry").inc()
    except Exception:  # noqa: BLE001
        logger.exception("message delivery %s: unexpected error", d.id)
        d.error = text("unexpected error — see Shorthop's logs")
        d.next_attempt_at = now() + dt.timedelta(seconds=cfg.DELIVERY_RETRY_BASE_SECONDS)
        if d.attempts >= cfg.DELIVERY_MAX_ATTEMPTS:
            d.status = "failed"


def deliver_pending(limit: int | None = None) -> int:
    """Send due message deliveries, one claimed row per transaction. Safe with several
    replicas. Returns how many rows were handled."""
    db = SessionLocal
    t = now()
    handled: set[str] = set()
    limit = cfg.MESSAGES_PER_TICK if limit is None else limit
    while len(handled) < limit:
        d = _claim(db, t, handled)
        if d is None:
            db.rollback()
            break
        handled.add(d.id)
        try:
            _deliver_one(db, d)
            _clear_when_sent(d.message)
            db.commit()
        except Exception:  # noqa: BLE001 — never let one row stop the queue
            db.rollback()
            logger.exception("message delivery %s: could not record the outcome", d.id)
    return len(handled)


def _clear_when_sent(m: Message) -> None:
    """Once every delivery is sent, the attachment bytes have done their job. Not while one
    is pending or failed: a failed delivery can be sent again from the log."""
    if m.attachments and all(x.status == "sent" for x in m.deliveries):
        for a in m.attachments:
            a.data = None


def prune() -> int:
    """Delete messages past MESSAGE_RETENTION_DAYS (their deliveries go with them). Messages
    are not history. Called from the leader's tick."""
    db = SessionLocal
    cutoff = now() - dt.timedelta(days=cfg.MESSAGE_RETENTION_DAYS)
    old = select(Message.id).where(Message.created_at < cutoff)
    db.execute(delete(MessageDelivery).where(MessageDelivery.message_id.in_(old)))
    db.execute(delete(MessageAttachment).where(MessageAttachment.message_id.in_(old)))
    gone = db.execute(delete(Message).where(Message.created_at < cutoff)).rowcount
    db.commit()
    return gone or 0
