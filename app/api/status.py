"""Status pages, components and their sources (M7). What customers are told — events and
updates — is in status_events.py.

    GET    /api/v1/status                          alerts:read   every page, with observed states
    POST   /api/v1/status/pages                    config:write
    PUT    /api/v1/status/pages/<id>               config:write
    DELETE /api/v1/status/pages/<id>               config:write  (with its components)
    PUT    /api/v1/status/pages/<id>/order         config:write  {ids}
    POST   /api/v1/status/pages/<id>/components    config:write  {name, group, sources}
    PUT    /api/v1/status/components/<id>          config:write  replaces the sources
    DELETE /api/v1/status/components/<id>          config:write
    PUT    /api/v1/status/pages/<id>/publication   config:write  {slug}: make it public, or move it
    DELETE /api/v1/status/pages/<id>/publication   config:write  take the public page down

Once a page is public, its name, its components' names and groups, and their published states
are public too. Observed states, sources and alerts never are (app/status_publish.py).
"""
from flask import g
from flask_smorest import Blueprint, abort
from marshmallow import Schema, fields, validate
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from .. import i18n, relay, status, status_publish
from ..audit import record
from ..auth import require
from ..core import matchers
from ..core import status as core
from ..db import SessionLocal
from ..models import StatusComponent, StatusEventComponent, StatusPage, StatusSource, now
from .schemas import _In, Said
from .status_events import EventSchema
from ..i18n import said, text, thing

blp = Blueprint("status", __name__, url_prefix="/api/v1",
                description="Status components and their observed state")
db = SessionLocal

MAX_SOURCES = 20


def _text(v: str) -> None:
    if not v.strip():
        raise validate.ValidationError(text("must not be blank"))


class ReasonSchema(Schema):
    source_id = fields.Str(allow_none=True)
    state = fields.Str()
    text = Said()
    since = fields.Str(allow_none=True)
    alert_id = fields.Str(allow_none=True)


class SourceSchema(Schema):
    id = fields.Str()
    kind = fields.Str()
    impact = fields.Str()
    matchers = fields.List(fields.Dict())
    watch_check_id = fields.Str(allow_none=True)
    watch_name = fields.Function(lambda s: (s.watch_seen or {}).get("name"))


class ComponentSchema(Schema):
    id = fields.Str()
    page_id = fields.Str()
    name = fields.Str()
    group = fields.Str()
    sources = fields.List(fields.Nested(SourceSchema))
    state = fields.Function(lambda c: c.shown["state"])
    since = fields.Function(lambda c: c.shown["since"].isoformat() if c.shown["since"] else None)
    why = fields.Function(lambda c: ReasonSchema(many=True).dump(c.shown["why"]))
    # What the public page says; null while the page is not public.
    public_state = fields.Str(allow_none=True)
    differs = fields.Bool()


class PageSchema(Schema):
    id = fields.Str()
    name = fields.Str()
    language = fields.Str()   # of the public page
    # The worst component; null while the page is empty.
    state = fields.Str(allow_none=True)
    components = fields.List(fields.Nested(ComponentSchema))
    published = fields.Bool()
    slug = fields.Str(allow_none=True)
    public_url = fields.Str(allow_none=True)
    # The newest version is not out yet (or the page is not down yet), and why if it failed.
    sending = fields.Function(lambda p: p.revision != p.sent_revision)
    withdrawing = fields.Function(status_publish.withdrawing)
    send_error = Said(allow_none=True)
    confirmed_at = fields.DateTime(allow_none=True)
    # Open events and the last 90 days, open ones first.
    events = fields.List(fields.Nested(EventSchema))


class StatusSchema(Schema):
    pages = fields.List(fields.Nested(PageSchema))
    # Prometheus integrations that went quiet: "no alert" from them proves nothing.
    silent_integrations = fields.List(fields.Str())


SLUG = validate.Regexp(core.SLUG, error=text("3 to 40 lower-case letters, digits and dashes"))


class PageInSchema(_In):
    name = fields.Str(required=True, validate=[validate.Length(min=1, max=120), _text])
    # The public page's fixed words. Left out: unchanged; on a new page, the installation's default.
    language = fields.Str(load_default=None, allow_none=True, validate=validate.OneOf(i18n.LANGUAGES))


class NewPageSchema(PageInSchema):
    # The address it gets when it is made public. Only remembered here, not reserved.
    slug = fields.Str(load_default=None, allow_none=True, validate=SLUG)


class HostingSchema(Schema):
    # Where public pages are served; null = nowhere, and why.
    url = fields.Str(allow_none=True)
    problem = fields.Str(allow_none=True)


class SourceInSchema(_In):
    kind = fields.Str(required=True, validate=validate.OneOf(core.KINDS))
    impact = fields.Str(load_default="auto", validate=validate.OneOf(core.IMPACTS))
    matchers = fields.List(fields.Dict(), load_default=list)
    watch_check_id = fields.Str(load_default=None, allow_none=True, validate=validate.Length(equal=36))


class ComponentInSchema(_In):
    name = fields.Str(required=True, validate=[validate.Length(min=1, max=120), _text])
    group = fields.Str(load_default="", validate=validate.Length(max=120))
    # Move to another page (PUT only).
    page_id = fields.Str(load_default=None, allow_none=True)
    sources = fields.List(fields.Nested(SourceInSchema), load_default=list,
                          validate=validate.Length(max=MAX_SOURCES))


class PublicationSchema(_In):
    slug = fields.Str(required=True, validate=SLUG)


class ComponentOrderSchema(_In):
    ids = fields.List(fields.Str(), required=True)


def _get(model, obj_id, what):
    row = db.get(model, obj_id)
    if row is None:
        abort(404, message=text("{what} not found", what=thing(what)))
    return row


def _show(page: StatusPage) -> StatusPage:
    t = now()
    page.events = status_publish.events(page.id)
    public = status_publish.published_states(page, page.events) if page.published else {}
    for c in page.components:
        _show_component(c, public.get(c.id), t)
    page.state = core.worst(c.shown["state"] for c in page.components) if page.components else None
    return page


def _show_component(c: StatusComponent, public: str | None, t) -> StatusComponent:
    c.shown = status.view(c, t)
    c.public_state = public
    c.differs = public is not None and core.differs(c.shown["state"], public)
    return c


def _component_out(row: StatusComponent) -> StatusComponent:
    page = row.page
    public = status_publish.published_states(page, status_publish.events(page.id)) if page.published else {}
    return _show_component(row, public.get(row.id), now())


def _commit_page() -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        abort(409, message=text("a page with that name already exists"))


def _set_sources(row: StatusComponent, wanted: list[dict]) -> bool:
    """Replace the sources. True when a Watch check is new here, and must be asked about."""
    seen = {s.watch_check_id: (s.watch_seen, s.watch_seen_at)
            for s in row.sources if s.kind == "watch"}
    new, ask = [], False
    for i, s in enumerate(wanted):
        src = StatusSource(position=i, kind=s["kind"], impact=s["impact"], matchers=[])
        if s["kind"] == "alerts":
            try:
                # Matching everything is refused: every component would fail with any alert.
                src.matchers = matchers.validate(s["matchers"])
            except matchers.MatcherError as e:
                abort(422, message=text("source {value}: {why}", value=i + 1, why=said(e)))
        else:
            if not s["watch_check_id"]:
                abort(422, message=text("source {value}: choose a Watch check", value=i + 1))
            src.watch_check_id = s["watch_check_id"]
            src.watch_seen, src.watch_seen_at = seen.get(src.watch_check_id, (None, None))
            ask = ask or src.watch_seen is None
        new.append(src)
    row.sources = new
    return ask


def _observe_now(ask_watch: bool) -> None:
    if ask_watch:
        status.refresh_watch()
    status.evaluate()


@blp.route("/status")
@require("alerts:read")
@blp.response(200, StatusSchema)
def get_status():
    """Every page with its components: observed state, since when, and why."""
    pages = db.scalars(select(StatusPage).order_by(StatusPage.name).options(
        selectinload(StatusPage.components).selectinload(StatusComponent.sources))).all()
    return {"pages": [_show(p) for p in pages], "silent_integrations": status.silent_integrations(now())}


@blp.route("/status/hosting")
@require("alerts:read")
@blp.response(200, HostingSchema)
def get_hosting():
    """Where a page would be public. Asks the relay, so it is not part of GET /status: that one must
    answer at once when things are down."""
    if not relay.configured():
        return {"url": None, "problem": "public pages are hosted through the push relay, which is not set up"}
    try:
        url = relay.status_pages_url()
    except relay.RelayError as e:
        return {"url": None, "problem": i18n.say(i18n.of_reader(), said(e))}
    return {"url": url, "problem": None if url else "this push relay does not host status pages yet"}


@blp.route("/status/pages", methods=["POST"])
@require("config:write")
@blp.arguments(NewPageSchema)
@blp.response(201, PageSchema)
def create_page(payload):
    row = StatusPage(name=payload["name"].strip(), slug=payload["slug"],
                     language=payload["language"] or i18n.default())
    db.add(row)
    _commit_page()
    record(g.identity.name, "status_page.create", target=row.name)
    return _show(row)


@blp.route("/status/pages/<page_id>", methods=["PUT"])
@require("config:write")
@blp.arguments(PageInSchema)
@blp.response(200, PageSchema)
def update_page(payload, page_id):
    row = _get(StatusPage, page_id, "status page")
    row.name = payload["name"].strip()
    row.language = payload["language"] or row.language
    try:
        status_publish.touch(row)
    except IntegrityError:
        db.rollback()
        abort(409, message=text("a page with that name already exists"))
    _commit_page()
    record(g.identity.name, "status_page.update", target=row.name)
    return _show(row)


@blp.route("/status/pages/<page_id>", methods=["DELETE"])
@require("config:write")
@blp.response(204)
def delete_page(page_id):
    row = _get(StatusPage, page_id, "status page")
    if row.published or status_publish.withdrawing(row):
        abort(409, message=text("take the public page down first") if row.published
              else text("the public page is still being taken down; try again in a moment"))
    name = row.name
    db.delete(row)
    db.commit()
    record(g.identity.name, "status_page.delete", target=name)


@blp.route("/status/pages/<page_id>/order", methods=["PUT"])
@require("config:write")
@blp.arguments(ComponentOrderSchema)
@blp.response(200, PageSchema)
def order_components(payload, page_id):
    page = _get(StatusPage, page_id, "status page")
    rows = {c.id: c for c in page.components}
    if len(payload["ids"]) != len(rows) or set(payload["ids"]) != set(rows):
        abort(422, message=text("ids must list every component of the page exactly once"))
    for i, cid in enumerate(payload["ids"]):
        rows[cid].position = (i + 1) * 10
    status_publish.touch(page)
    db.commit()
    db.expire_all()
    record(g.identity.name, "status_component.order", target=page.name)
    return _show(page)


def _last_position(page: StatusPage) -> int:
    return max((c.position for c in page.components), default=0) + 10


@blp.route("/status/pages/<page_id>/components", methods=["POST"])
@require("config:write")
@blp.arguments(ComponentInSchema)
@blp.response(201, ComponentSchema)
def create_component(payload, page_id):
    """Added at the end of the page. Without a source its state is unknown."""
    page = _get(StatusPage, page_id, "status page")
    row = StatusComponent(name=payload["name"].strip(), group=payload["group"].strip(),
                          position=_last_position(page))
    ask = _set_sources(row, payload["sources"])
    page.components.append(row)
    status_publish.touch(page)
    db.commit()
    record(g.identity.name, "status_component.create", target=f"{page.name} / {row.name}")
    _observe_now(ask)
    return _component_out(row)


@blp.route("/status/components/<component_id>", methods=["PUT"])
@require("config:write")
@blp.arguments(ComponentInSchema)
@blp.response(200, ComponentSchema)
def update_component(payload, component_id):
    row = _get(StatusComponent, component_id, "component")
    page = row.page
    if payload["page_id"] and payload["page_id"] != row.page_id:
        page = db.get(StatusPage, payload["page_id"])
        if page is None:
            abort(422, message=text("that status page does not exist"))
    ask = _set_sources(row, payload["sources"])
    row.name, row.group = payload["name"].strip(), payload["group"].strip()
    if page.id != row.page_id:
        if db.scalar(select(StatusEventComponent.event_id).where(
                StatusEventComponent.component_id == row.id).limit(1)):
            abort(409, message=text("this component is named in updates on its page; it cannot move"))
        old = row.page
        row.position = _last_position(page)
        row.page = page
        status_publish.touch(old)
    status_publish.touch(page)
    db.commit()
    record(g.identity.name, "status_component.update", target=f"{page.name} / {row.name}")
    _observe_now(ask)
    return _component_out(row)


@blp.route("/status/components/<component_id>", methods=["DELETE"])
@require("config:write")
@blp.response(204)
def delete_component(component_id):
    row = _get(StatusComponent, component_id, "component")
    page = row.page
    target = f"{page.name} / {row.name}"
    db.delete(row)
    status_publish.touch(page)
    db.commit()
    record(g.identity.name, "status_component.delete", target=target)


@blp.route("/status/pages/<page_id>/publication", methods=["PUT"])
@require("config:write")
@blp.arguments(PublicationSchema)
@blp.response(200, PageSchema)
def publish_page(payload, page_id):
    """Make the page public at this address, or move a public one to another address."""
    page = _get(StatusPage, page_id, "status page")
    if not relay.configured():
        abort(409, message=text("public pages are hosted through the push relay — set Settings → Push relay first"))
    if not page.components:
        abort(409, message=text("add a component first; an empty page tells nobody anything"))
    status_publish.publish(page, payload["slug"])
    db.commit()
    record(g.identity.name, "status_page.publish", target=page.name, detail=payload["slug"])
    return _show(page)


@blp.route("/status/pages/<page_id>/publication", methods=["DELETE"])
@require("config:write")
@blp.response(200, PageSchema)
def withdraw_page(page_id):
    """Take the public page down. Its events stay here."""
    page = _get(StatusPage, page_id, "status page")
    if page.published:
        status_publish.withdraw(page)
        db.commit()
        record(g.identity.name, "status_page.withdraw", target=page.name)
    return _show(page)
