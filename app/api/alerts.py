"""Alerts, history and silences — /api/v1/alerts, /api/v1/silences."""
import datetime as dt

from flask import g
from flask_smorest import Blueprint, abort
from marshmallow import fields, validate
from sqlalchemy import select

from .. import alerts as alert_ops
from ..audit import record
from ..auth import require
from ..db import SessionLocal
from ..models import Silence, aware, now
from .schemas import (
    AlertListArgs, HistorySchema, NoteSchema, OccurrenceDetailSchema, OccurrenceSchema,
    ResolveSchema, SilenceCreateSchema, _In, SilenceListArgs, SilencePreviewSchema, SilenceSchema,
)
from ..i18n import said, text

blp = Blueprint("alerts", __name__, url_prefix="/api/v1",
                description="Alerts (occurrences), their history, and silences")


def _with_silences(rows):
    return alert_ops.with_silence_state(rows)


def _detail(occ):
    from .. import runbooks
    _with_silences([occ])
    occ.history = alert_ops.history(occ.signature, exclude_id=occ.id)
    attach_runbook(occ)
    occ.runbook_can_edit = runbooks.can_edit(g.identity, runbooks.team_of(occ.signature))
    marks = runbooks.marks_for([e.id for e in occ.events if e.kind == "suggestion"], g.identity.name)
    for e in occ.events:
        e.marks = marks.get(e.id) if e.kind == "suggestion" else None
    return occ


def attach_runbook(occ):
    """The runbook for an alert's signature on the occurrence (None when there is none)."""
    from .. import runbooks
    occ.runbook = runbooks.get(occ.signature)
    return occ


def _act(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except LookupError as e:
        abort(404, message=said(e))
    except alert_ops.AlertError as e:
        abort(409, message=said(e))


def label_filters(raw: list[str]) -> dict[str, str]:
    out = {}
    for item in raw:
        if "=" not in item:
            abort(422, message=text("label filter '{item}' must be key=value", item=item))
        k, v = item.split("=", 1)
        out[k.strip()] = v
    return out


@blp.route("/alerts")
@require("alerts:read")
@blp.arguments(AlertListArgs, location="query")
@blp.response(200, OccurrenceSchema(many=True))
def list_alerts(args):
    """Alerts, newest first. `status=open` (default) is everything not yet resolved."""
    rows = alert_ops.list_occurrences(
        status=args["status"], label_filters=label_filters(args["label"]), q=args["q"],
        team_id=args["team_id"], limit=args["limit"], routed=args["routed"])
    return _with_silences(rows)


@blp.route("/alerts/<occurrence_id>")
@require("alerts:read")
@blp.response(200, OccurrenceDetailSchema)
def get_alert(occurrence_id):
    """One alert with its timeline and the history of its signature."""
    return _detail(_act(alert_ops.get, occurrence_id))


@blp.route("/alerts/<occurrence_id>/ack", methods=["POST"])
@require("alerts:write")
@blp.response(200, OccurrenceDetailSchema)
def ack_alert(occurrence_id):
    occ = _act(alert_ops.acknowledge, occurrence_id, g.identity.name)
    record(g.identity.name, "alert.ack", target=occurrence_id)
    return _detail(occ)


@blp.route("/alerts/<occurrence_id>/resolve", methods=["POST"])
@require("alerts:write")
@blp.arguments(ResolveSchema)
@blp.response(200, OccurrenceDetailSchema)
def resolve_alert(payload, occurrence_id):
    """Resolve by hand, optionally saying what fixed it. Also works on an alert the sender
    already resolved: adding the fix afterwards is the point."""
    occ = _act(alert_ops.resolve, occurrence_id, g.identity.name,
               category=payload.get("category"), note=payload.get("note"))
    record(g.identity.name, "alert.resolve", target=occurrence_id,
           detail=payload.get("category") or "")
    return _detail(occ)


@blp.route("/alerts/<occurrence_id>/notes", methods=["POST"])
@require("alerts:write")
@blp.arguments(NoteSchema)
@blp.response(200, OccurrenceDetailSchema)
def note_alert(payload, occurrence_id):
    occ = _act(alert_ops.add_note, occurrence_id, g.identity.name, payload["text"],
               kind=payload["kind"])
    return _detail(occ)


@blp.route("/signatures/<signature>/history")
@require("alerts:read")
@blp.response(200, HistorySchema)
def signature_history(signature):
    """Every time this alert fired before, newest first, and what fixed it."""
    return alert_ops.history(signature, limit=50)


# --- silences ------------------------------------------------------------------------

def _state(s: Silence, t: dt.datetime) -> str:
    if aware(s.ends_at) <= t:
        return "expired"
    return "pending" if aware(s.starts_at) > t else "active"


@blp.route("/silences")
@require("alerts:read")
@blp.arguments(SilenceListArgs, location="query")
@blp.response(200, SilenceSchema(many=True))
def list_silences(args):
    t = now()
    stmt = select(Silence).order_by(Silence.ends_at.desc())
    if args["state"] in ("current", "active", "pending"):
        stmt = stmt.where(Silence.ends_at > t)
    rows = SessionLocal.scalars(stmt.limit(500)).all()
    for s in rows:
        s.state = _state(s, t)
    if args["state"] in ("active", "pending", "expired"):
        rows = [s for s in rows if s.state == args["state"]]
    return rows


@blp.route("/silences", methods=["POST"])
@require("alerts:write")
@blp.arguments(SilenceCreateSchema)
@blp.response(201, SilenceSchema)
def create_silence(payload):
    s = _act(alert_ops.create_silence, payload["matchers"], payload.get("starts_at"),
             payload["ends_at"], payload["comment"], g.identity.name,
             team_id=payload.get("team_id"))
    record(g.identity.name, "silence.create", target=s.id, detail=s.comment)
    s.state = _state(s, now())
    return s


class AlertSilenceSchema(_In):
    minutes = fields.Int(required=True, validate=validate.Range(min=1))  # capped by MAX_SILENCE_DAYS
    comment = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=2000))


@blp.route("/alerts/<occurrence_id>/silence", methods=["POST"])
@require("alerts:write")
@blp.arguments(AlertSilenceSchema)
@blp.response(201, SilenceSchema)
def silence_alert(payload, occurrence_id):
    """One tap from the phone: silence this alert (its signature labels) for `minutes`, no
    reason needed. Works on a resolved alert — the way to quiet one that flaps."""
    s = _act(alert_ops.silence_alert, occurrence_id, g.identity.name, payload["minutes"],
             comment=payload.get("comment"))
    record(g.identity.name, "silence.create", target=s.id, detail=s.comment or f"alert {occurrence_id}")
    s.state = _state(s, now())
    return s


@blp.route("/alerts/<occurrence_id>/silence", methods=["DELETE"])
@require("alerts:write")
@blp.response(200, SilenceSchema(many=True))
def unsilence_alert(occurrence_id):
    """End the silence on this alert: every active silence that covers it (one made on the
    Silences page for a whole group too — the response lists what was ended)."""
    ended = _act(alert_ops.unsilence_alert, occurrence_id, g.identity.name)
    t = now()
    for s in ended:
        record(g.identity.name, "silence.expire", target=s.id, detail=f"alert {occurrence_id}")
        s.state = _state(s, t)
    return ended


@blp.route("/silences/preview", methods=["POST"])
@require("alerts:read")
@blp.arguments(SilencePreviewSchema)
@blp.response(200, OccurrenceSchema(many=True))
def preview_silence(payload):
    """The open alerts these matchers would mute right now."""
    return _with_silences(_act(alert_ops.preview_silence, payload["matchers"]))


@blp.route("/silences/<silence_id>", methods=["DELETE"])
@require("alerts:write")
@blp.response(200, SilenceSchema)
def expire_silence(silence_id):
    """Expire now. Silences are never deleted — who muted what, and why, stays on record."""
    s = _act(alert_ops.expire_silence, silence_id, g.identity.name)
    record(g.identity.name, "silence.expire", target=silence_id)
    s.state = _state(s, now())
    return s
