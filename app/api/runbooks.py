"""Runbooks and marks on AI suggestions (triage.md, P3)."""
from flask import g
from flask_smorest import Blueprint, abort
from marshmallow import fields, validate
from sqlalchemy import or_, select

from .. import runbooks
from ..alerts import AlertError
from ..audit import record
from ..auth import require
from ..db import SessionLocal
from ..models import Runbook, Team
from .schemas import RunbookSchema, RunbookVersionSchema, _In
from ..i18n import said, text

blp = Blueprint("runbooks", __name__, url_prefix="/api/v1",
                description="Runbooks per alert signature, and marks on AI suggestions")
db = SessionLocal


class RunbookListSchema(RunbookSchema):
    team_name = fields.Str(allow_none=True)


class RunbookDetailSchema(RunbookSchema):
    versions = fields.List(fields.Nested(RunbookVersionSchema))
    can_edit = fields.Bool()


class RunbookInSchema(_In):
    title = fields.Str(load_default="", validate=validate.Length(max=runbooks.MAX_TITLE))
    body = fields.Str(required=True, validate=validate.Length(max=runbooks.MAX_BODY))
    # Set when the text started as an AI suggestion a person promoted (its timeline event id).
    source_event_id = fields.Int(load_default=None, allow_none=True)


class RunbookListArgs(_In):
    q = fields.Str(load_default="")


@blp.route("/runbooks")
@require("alerts:read")
@blp.arguments(RunbookListArgs, location="query")
@blp.response(200, RunbookListSchema(many=True))
def list_runbooks(args):
    stmt = select(Runbook)
    if args["q"].strip():
        like = f"%{args['q'].strip()}%"
        stmt = stmt.where(or_(Runbook.alertname.ilike(like), Runbook.title.ilike(like),
                              Runbook.body.ilike(like)))
    rows = db.scalars(stmt.order_by(Runbook.alertname, Runbook.updated_at.desc()).limit(500)).all()
    names = dict(db.execute(select(Team.id, Team.name)).all())
    for r in rows:
        r.team_name = names.get(r.team_id)
    return rows


def _found(signature: str) -> Runbook:
    rb = runbooks.get(signature)
    if rb is None:
        abort(404, message=text("no runbook for this alert yet"))
    return rb


@blp.route("/runbooks/<signature>")
@require("alerts:read")
@blp.response(200, RunbookDetailSchema)
def get_runbook(signature):
    rb = _found(signature)
    rb.versions = runbooks.versions(rb)
    rb.can_edit = runbooks.can_edit(g.identity, rb.team_id)
    return rb


@blp.route("/runbooks/<signature>", methods=["PUT"])
@require("alerts:write")
@blp.arguments(RunbookInSchema)
@blp.response(200, RunbookDetailSchema)
def save_runbook(payload, signature):
    """Create or update the runbook for an alert signature. Every save is a new version.
    Needs the alert's team (any `alerts:write` when the alert has no team)."""
    try:
        rb = runbooks.save(signature, payload["title"], payload["body"], g.identity,
                           source_event_id=payload.get("source_event_id"))
    except LookupError as e:
        abort(404, message=said(e))
    except PermissionError as e:
        abort(403, message=said(e))
    except AlertError as e:
        abort(422, message=said(e))
    record(g.identity.name, "runbook.promote" if payload.get("source_event_id") else "runbook.save",
           target=f"{rb.alertname} v{rb.version}")
    rb.versions = runbooks.versions(rb)
    rb.can_edit = True
    return rb


class MarkSchema(_In):
    verdict = fields.Str(load_default=None, allow_none=True,
                         validate=validate.OneOf(runbooks.VERDICTS))


@blp.route("/suggestions/<int:event_id>/mark", methods=["POST"])
@require("alerts:write")
@blp.arguments(MarkSchema)
def mark_suggestion(payload, event_id):
    """Say an AI suggestion was right or wrong (verdict null takes the mark back). One mark per
    person; it is what Insight's triage hit rate is made of."""
    try:
        return runbooks.mark(event_id, g.identity.name, payload["verdict"])
    except LookupError as e:
        abort(404, message=said(e))
    except AlertError as e:
        abort(422, message=said(e))
