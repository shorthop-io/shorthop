"""What customers are told: events on a public status page, and the updates posted on them (M7).

    GET    /api/v1/status/events?incident_id=      alerts:read     events about one incident
    POST   /api/v1/status/pages/<id>/events        status:publish  {title, impact, state, text, …}
    PUT    /api/v1/status/events/<id>              status:publish  title, impact, components
    DELETE /api/v1/status/events/<id>              status:publish  posted by mistake
    POST   /api/v1/status/events/<id>/updates      status:publish  {state, text, impact?}
    PUT    /api/v1/status/updates/<id>             status:publish  correct the text
    DELETE /api/v1/status/updates/<id>             status:publish

⚠️ Everything a person types here is published as written. Nothing is filled in from an alert:
alert titles and labels name hosts, databases and people. `author`, `created_by` and the linked
incidents stay inside (app/status_publish.snapshot).
"""
from flask import g
from flask_smorest import Blueprint, abort
from marshmallow import Schema, fields, validate
from sqlalchemy import select

from .. import status_publish
from ..audit import record
from ..auth import require
from ..core import status as core
from ..db import SessionLocal
from ..models import (
    Incident, StatusComponent, StatusEvent, StatusEventIncident, StatusPage, StatusUpdate, now,
)
from .schemas import _In
from ..i18n import text, thing

blp = Blueprint("status_events", __name__, url_prefix="/api/v1",
                description="Updates posted on public status pages")
db = SessionLocal


def _text(v: str) -> None:
    if not v.strip():
        raise validate.ValidationError(text("must not be blank"))


TITLE = [validate.Length(min=1, max=200), _text]
TEXT = [validate.Length(min=1, max=4000), _text]


class UpdateSchema(Schema):
    id = fields.Str()
    at = fields.DateTime()
    state = fields.Str()
    impact = fields.Str()
    text = fields.Str()
    author = fields.Str()


class LinkedIncidentSchema(Schema):
    id = fields.Str()
    number = fields.Int()
    title = fields.Str()
    status = fields.Str()


class EventSchema(Schema):
    id = fields.Str()
    page_id = fields.Str()
    kind = fields.Str()
    title = fields.Str()
    impact = fields.Str()
    state = fields.Str()
    started_at = fields.DateTime()
    ended_at = fields.DateTime(allow_none=True)
    created_by = fields.Str()
    component_ids = fields.Function(lambda e: [c.id for c in e.components])
    incidents = fields.List(fields.Nested(LinkedIncidentSchema))
    updates = fields.List(fields.Nested(UpdateSchema))   # oldest first


class EventsQuerySchema(_In):
    incident_id = fields.Str(required=True)


class UpdateInSchema(_In):
    state = fields.Str(required=True, validate=validate.OneOf(core.EVENT_STATES))
    text = fields.Str(required=True, validate=TEXT)
    # Absent = as it was.
    impact = fields.Str(load_default=None, allow_none=True, validate=validate.OneOf(core.PUBLIC_IMPACTS))


class EventInSchema(UpdateInSchema):
    title = fields.Str(required=True, validate=TITLE)
    impact = fields.Str(required=True, validate=validate.OneOf(core.PUBLIC_IMPACTS))
    component_ids = fields.List(fields.Str(), required=True, validate=validate.Length(max=200))
    incident_id = fields.Str(load_default=None, allow_none=True)


class EventEditSchema(_In):
    title = fields.Str(required=True, validate=TITLE)
    impact = fields.Str(required=True, validate=validate.OneOf(core.PUBLIC_IMPACTS))
    component_ids = fields.List(fields.Str(), required=True, validate=validate.Length(max=200))


class TextSchema(_In):
    text = fields.Str(required=True, validate=TEXT)


def _get(model, obj_id, what):
    row = db.get(model, obj_id)
    if row is None:
        abort(404, message=text("{what} not found", what=thing(what)))
    return row


def _components(page_id: str, ids: list[str], impact: str) -> list[StatusComponent]:
    rows = db.scalars(select(StatusComponent).where(
        StatusComponent.page_id == page_id, StatusComponent.id.in_(ids))).all()
    if len(rows) != len(set(ids)):
        abort(422, message=text("component_ids: not all of them are on this page"))
    if not rows and impact != "none":
        abort(422, message=text("choose which components are affected"))
    return list(rows)


def _post(event: StatusEvent, state: str, text: str) -> None:
    t = now()
    event.updates.append(StatusUpdate(at=t, state=state, impact=event.impact, text=text.strip(),
                                      author=g.identity.name))
    _follow(event)


def _follow(event: StatusEvent) -> None:
    """The event has the state and impact of its newest update; resolved closes it, anything else opens
    it again."""
    last = event.updates[-1]
    event.state, event.impact = last.state, last.impact
    event.ended_at = last.at if last.state == "resolved" else None


def _save(event: StatusEvent, action: str) -> StatusEvent:
    status_publish.touch(db.get(StatusPage, event.page_id))
    db.commit()
    record(g.identity.name, action, target=event.title, detail=event.state)
    return event


@blp.route("/status/events")
@require("alerts:read")
@blp.arguments(EventsQuerySchema, location="query")
@blp.response(200, EventSchema(many=True))
def list_events(args):
    return db.scalars(select(StatusEvent).join(
        StatusEventIncident, StatusEventIncident.event_id == StatusEvent.id)
        .where(StatusEventIncident.incident_id == args["incident_id"])
        .order_by(StatusEvent.started_at.desc())).all()


@blp.route("/status/pages/<page_id>/events", methods=["POST"])
@require("status:publish")
@blp.arguments(EventInSchema)
@blp.response(201, EventSchema)
def create_event(payload, page_id):
    """Tell customers. Published as written, within seconds."""
    page = _get(StatusPage, page_id, "status page")
    if not page.published:
        abort(409, message=text("this page is not public, so nobody would see the update"))
    event = StatusEvent(page_id=page.id, title=payload["title"].strip(), impact=payload["impact"],
                        state=payload["state"], created_by=g.identity.name, started_at=now(),
                        components=_components(page.id, payload["component_ids"], payload["impact"]))
    if payload["incident_id"]:
        inc = db.get(Incident, payload["incident_id"])
        if inc is None:
            abort(422, message=text("that incident does not exist"))
        event.incidents = [inc]
    db.add(event)
    _post(event, payload["state"], payload["text"])
    return _save(event, "status_event.create")


@blp.route("/status/events/<event_id>", methods=["PUT"])
@require("status:publish")
@blp.arguments(EventEditSchema)
@blp.response(200, EventSchema)
def update_event(payload, event_id):
    event = _get(StatusEvent, event_id, "event")
    event.components = _components(event.page_id, payload["component_ids"], payload["impact"])
    event.title = payload["title"].strip()
    event.updates[-1].impact = payload["impact"]   # corrects what is said now, not the history
    _follow(event)
    return _save(event, "status_event.update")


@blp.route("/status/events/<event_id>", methods=["DELETE"])
@require("status:publish")
@blp.response(204)
def delete_event(event_id):
    """Remove it from the public page too, with all its updates."""
    event = _get(StatusEvent, event_id, "event")
    page, title = db.get(StatusPage, event.page_id), event.title
    db.delete(event)
    status_publish.touch(page)
    db.commit()
    record(g.identity.name, "status_event.delete", target=title)


@blp.route("/status/events/<event_id>/updates", methods=["POST"])
@require("status:publish")
@blp.arguments(UpdateInSchema)
@blp.response(201, EventSchema)
def post_update(payload, event_id):
    event = _get(StatusEvent, event_id, "event")
    if payload["impact"]:
        if payload["impact"] != "none" and not event.components:
            abort(422, message=text("choose which components are affected"))
        event.impact = payload["impact"]
    _post(event, payload["state"], payload["text"])
    return _save(event, "status_event.post")


@blp.route("/status/updates/<update_id>", methods=["PUT"])
@require("status:publish")
@blp.arguments(TextSchema)
@blp.response(200, EventSchema)
def edit_update(payload, update_id):
    """Correct the text. When it was posted stays as it was."""
    row = _get(StatusUpdate, update_id, "update")
    row.text = payload["text"].strip()
    return _save(row.event, "status_update.edit")


@blp.route("/status/updates/<update_id>", methods=["DELETE"])
@require("status:publish")
@blp.response(200, EventSchema)
def delete_update(update_id):
    row = _get(StatusUpdate, update_id, "update")
    event = row.event
    if len(event.updates) == 1:
        abort(409, message=text("an event needs at least one update; delete the event instead"))
    event.updates.remove(row)
    _follow(event)
    return _save(event, "status_update.delete")
