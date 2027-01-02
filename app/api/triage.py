"""AI triage API (triage.md, P1): triage profiles, and moving an old escalation-step setup onto
them. Routes switch triage on with `triage_profile_id` (api/paging.py)."""
import re

from flask import g
from flask_smorest import Blueprint, abort
from marshmallow import EXCLUDE, Schema, fields, validate
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..audit import record
from ..auth import require
from ..db import SessionLocal
from ..core import triage_context as tc
from .. import delivery, llm, mcp_client
from .. import incidents as incident_ops
from .. import settings as st
from ..core import levels as lv
from ..models import Channel, EscalationPolicy, Incident, McpServer, Route, TriageJob, TriageProfile, now
from ..triage import MODES, merge_labels
from ..triage_engine import SHORTHOP_TOOLS
from ..i18n import text
from .schemas import Said

blp = Blueprint("triage", __name__, url_prefix="/api/v1", description="AI triage")
db = SessionLocal
LABEL_NAME = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")
MAX_WINDOW_S = 1800
MAX_MERGE_LABELS = 20


class _In(Schema):
    class Meta:
        unknown = EXCLUDE


class TriageProfileSchema(Schema):
    id = fields.Str()
    name = fields.Str()
    mode = fields.Str()
    channel_id = fields.Str(allow_none=True)
    collection_window_s = fields.Int()
    max_window_s = fields.Int()
    merge_labels = fields.Function(lambda p: merge_labels(p))   # never null: the defaults show
    related_threshold = fields.Float()
    # builtin (P4). The API key is write-only: only whether one is set comes back.
    provider = fields.Str(allow_none=True)
    model = fields.Str(allow_none=True)
    base_url = fields.Str(allow_none=True)
    has_api_key = fields.Function(lambda p: bool(p.api_key))
    effort = fields.Str(allow_none=True)
    tool_allowlist = fields.Function(lambda p: list(p.tool_allowlist or []))
    instructions = fields.Str(allow_none=True)
    max_turns = fields.Int()
    max_wall_s = fields.Int()
    max_jobs_per_hour = fields.Int()
    min_level = fields.Str(allow_none=True)
    enabled = fields.Bool()
    created_at = fields.DateTime()
    # Filled per request: what a reader needs before switching a profile off or deleting it.
    channel_name = fields.Str(allow_none=True)
    routes = fields.List(fields.Str())


class TriageProfileInSchema(_In):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    mode = fields.Str(load_default="webhook", validate=validate.OneOf(MODES))
    channel_id = fields.Str(load_default=None, allow_none=True)
    collection_window_s = fields.Int(load_default=tc.DEFAULT_WINDOW_S,
                                     validate=validate.Range(min=0, max=600))
    max_window_s = fields.Int(load_default=tc.DEFAULT_MAX_WINDOW_S,
                              validate=validate.Range(min=0, max=MAX_WINDOW_S))
    # null = the defaults (node, instance, service); [] = labels never merge.
    merge_labels = fields.List(fields.Str(), load_default=None, allow_none=True)
    related_threshold = fields.Float(load_default=tc.DEFAULT_RELATED_THRESHOLD,
                                     validate=validate.Range(min=0, max=1))
    provider = fields.Str(load_default=None, allow_none=True, validate=validate.OneOf(llm.PROVIDERS))
    model = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    base_url = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=500))
    # Omit to keep the stored key; "" or null clears it.
    api_key = fields.Str(allow_none=True, validate=validate.Length(max=500))
    effort = fields.Str(load_default=None, allow_none=True, validate=validate.OneOf(llm.EFFORTS))
    tool_allowlist = fields.List(fields.Str(), load_default=list, validate=validate.Length(max=100))
    instructions = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=4000))
    max_turns = fields.Int(load_default=8, validate=validate.Range(min=1, max=30))
    max_wall_s = fields.Int(load_default=180, validate=validate.Range(min=10, max=900))
    max_jobs_per_hour = fields.Int(load_default=30, validate=validate.Range(min=0, max=1000))
    min_level = fields.Str(load_default=None, allow_none=True)
    enabled = fields.Bool(load_default=True)


def _decorate(rows: list[TriageProfile]) -> list[TriageProfile]:
    chans = dict(db.execute(select(Channel.id, Channel.name)).all())
    used: dict[str, list[str]] = {}
    for r in db.scalars(select(Route).where(Route.triage_profile_id.is_not(None))
                        .order_by(Route.position)).all():
        used.setdefault(r.triage_profile_id, []).append(r.name)
    for p in rows:
        p.channel_name = chans.get(p.channel_id) if p.channel_id else None
        p.routes = used.get(p.id, [])
    return rows


def _builtin_fields(payload, row: TriageProfile | None) -> None:
    """A builtin profile must be runnable as saved: a provider, a model it can name, a key where
    the provider needs one, reachable URLs, and only tools that exist."""
    prov = payload.get("provider")
    if prov not in llm.PROVIDERS:
        abort(422, message=text("a built-in profile needs a model provider (anthropic or openai_compatible)"))
    payload["model"] = (payload.get("model") or "").strip() or llm.DEFAULT_MODELS[prov] or None
    base = (payload.get("base_url") or "").strip() or None
    payload["base_url"] = base
    if prov == "openai_compatible" and not (base and payload["model"]):
        abort(422, message=text("an OpenAI-compatible profile needs a base URL and a model name"))
    if base:
        err = delivery.webhook_destination_error(base, text("the model URL"))
        if err:
            abort(422, message=err)
    key_after = payload["api_key"] if "api_key" in payload else (row.api_key if row else None)
    if prov == "anthropic" and not key_after:
        abort(422, message=text("an Anthropic profile needs an API key"))
    if payload.get("min_level") and lv.find(st.incident_levels(), payload["min_level"]) is None:
        abort(422, message=text("unknown level {min_level}", min_level=repr(payload['min_level'])))
    servers = {s.id: s for s in db.scalars(select(McpServer)).all()}
    clean = []
    for key in dict.fromkeys(payload.get("tool_allowlist") or []):
        source, _, name = key.partition(":")
        if source == "shorthop":
            if name not in SHORTHOP_TOOLS:
                abort(422, message=text("{key}: not one of Shorthop's read tools", key=key))
        else:
            srv = servers.get(source)
            if srv is None:
                abort(422, message=text("{key}: no such MCP server", key=key))
            if not any(t.get("name") == name for t in srv.tools_cache or []):
                abort(422, message=text("{name} does not offer a tool named {name2} — refresh its tool list", name=srv.name, name2=repr(name)))
        clean.append(key)
    payload["tool_allowlist"] = clean


def _fields(payload, row: TriageProfile | None = None) -> dict:
    if "api_key" in payload:
        payload["api_key"] = (payload["api_key"] or "").strip() or None
    if payload["mode"] == "builtin":
        _builtin_fields(payload, row)
    if payload["mode"] == "webhook":
        cid = payload.get("channel_id")
        ch = db.get(Channel, cid) if cid else None
        if ch is None:
            abort(422, message=text("a webhook triage profile needs a webhook channel to send to"))
        if ch.kind != "webhook":
            abort(422, message=text("channel {name} is a {kind} channel — triage needs a webhook channel", name=ch.name, kind=ch.kind))
    if payload["max_window_s"] < payload["collection_window_s"]:
        abort(422, message=text("the maximum window must be at least the collection window"))
    labels = payload.get("merge_labels")
    if labels is not None:
        labels = list(dict.fromkeys(x.strip() for x in labels if x.strip()))
        bad = [x for x in labels if not LABEL_NAME.match(x)]
        if bad:
            abort(422, message=text("merge labels: not label names: {names}", names=', '.join(bad)))
        if len(labels) > MAX_MERGE_LABELS:
            abort(422, message=text("at most {max} merge labels", max=MAX_MERGE_LABELS))
        if labels == tc.DEFAULT_MERGE_LABELS:
            labels = None   # stored as "the defaults", so a better default reaches it later
        payload["merge_labels"] = labels
    return payload


def _commit_or_conflict() -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        abort(409, message=text("a triage profile with that name already exists"))


@blp.route("/triage-profiles")
@require("oncall:read")
@blp.response(200, TriageProfileSchema(many=True))
def list_profiles():
    return _decorate(db.scalars(select(TriageProfile).order_by(TriageProfile.name)).all())


@blp.route("/triage-profiles", methods=["POST"])
@require("config:write")
@blp.arguments(TriageProfileInSchema)
@blp.response(201, TriageProfileSchema)
def create_profile(payload):
    row = TriageProfile(**_fields(payload))
    db.add(row)
    _commit_or_conflict()
    record(g.identity.name, "triage_profile.create", target=row.name)
    return _decorate([row])[0]


@blp.route("/triage-profiles/<profile_id>", methods=["PUT"])
@require("config:write")
@blp.arguments(TriageProfileInSchema)
@blp.response(200, TriageProfileSchema)
def update_profile(payload, profile_id):
    row = db.get(TriageProfile, profile_id)
    if row is None:
        abort(404, message=text("triage profile not found"))
    for k, v in _fields(payload, row).items():
        setattr(row, k, v)
    _commit_or_conflict()
    record(g.identity.name, "triage_profile.update", target=row.name)
    return _decorate([row])[0]


@blp.route("/triage-profiles/<profile_id>", methods=["DELETE"])
@require("config:write")
@blp.response(204)
def delete_profile(profile_id):
    """Refused while a route uses it: deleting would switch triage off on those routes with
    nothing on screen saying so. Switch the routes off (or the profile, `enabled`) instead."""
    row = db.get(TriageProfile, profile_id)
    if row is None:
        abort(404, message=text("triage profile not found"))
    used = [r.name for r in db.scalars(select(Route).where(Route.triage_profile_id == row.id)).all()]
    if used:
        abort(409, message=text("used by route(s): {names} — change them first", names=', '.join(used)))
    db.delete(row)
    db.commit()
    record(g.identity.name, "triage_profile.delete", target=row.name)


# --- the old setup: a triage webhook as a target in an escalation policy's first step ---------

def _looks_like_triage(ch: Channel) -> bool:
    """The "AI triage agent" preset (web/src/pages/Channels.tsx) sends {{incident_id}} so the
    agent can write back; a channel named for triage is the other tell. A guess, which is why
    the move is offered and never done on its own."""
    if ch.kind != "webhook":
        return False
    tpl = str((ch.config or {}).get("body_template") or "")
    return "{{incident_id}}" in tpl or "triage" in ch.name.lower()


def _legacy(policy: EscalationPolicy, channels: dict[str, Channel]) -> list[Channel]:
    first = (policy.steps or [{}])[0]
    return [channels[t["id"]] for t in first.get("targets", [])
            if t.get("type") == "channel" and t.get("id") in channels
            and _looks_like_triage(channels[t["id"]])]


class LegacySchema(Schema):
    policy_id = fields.Str()
    policy_name = fields.Str()
    channel_id = fields.Str()
    channel_name = fields.Str()
    routes = fields.List(fields.Str())
    only_target = fields.Bool()


@blp.route("/triage-profiles/legacy")
@require("oncall:read")
@blp.response(200, LegacySchema(many=True))
def list_legacy():
    """Escalation policies that still triage the old way: a triage webhook in step 1. It runs
    once per policy step rather than once per incident, and it is invisible on the route."""
    channels = {c.id: c for c in db.scalars(select(Channel)).all()}
    routes = db.scalars(select(Route).order_by(Route.position)).all()
    out = []
    for p in db.scalars(select(EscalationPolicy).order_by(EscalationPolicy.name)).all():
        for ch in _legacy(p, channels):
            out.append({"policy_id": p.id, "policy_name": p.name, "channel_id": ch.id,
                        "channel_name": ch.name,
                        "routes": [r.name for r in routes if r.escalation_policy_id == p.id],
                        "only_target": len((p.steps or [{}])[0].get("targets", [])) == 1})
    return out


class AdoptSchema(_In):
    policy_id = fields.Str(required=True)
    channel_id = fields.Str(required=True)


@blp.route("/triage-profiles/adopt", methods=["POST"])
@require("config:write")
@blp.arguments(AdoptSchema)
def adopt(payload):
    """Move a triage webhook out of a policy's first step and onto the routes that use the
    policy, in one transaction: find or create a profile for the channel, switch it on for every
    route on that policy that has no profile yet, and take the channel out of step 1 — so the
    incident is triaged once, by the queue, and never twice."""
    policy = db.get(EscalationPolicy, payload["policy_id"])
    ch = db.get(Channel, payload["channel_id"])
    if policy is None or ch is None:
        abort(404, message=text("policy or channel not found"))
    if ch.kind != "webhook":
        abort(422, message=text("channel {name} is not a webhook channel", name=ch.name))
    steps = [dict(s) for s in policy.steps or []]
    first = steps[0] if steps else {"targets": []}
    keep = [t for t in first.get("targets", [])
            if not (t.get("type") == "channel" and t.get("id") == ch.id)]
    if len(keep) == len(first.get("targets", [])):
        abort(422, message=text("channel {name} is not in the first step of {name2}", name=ch.name, name2=policy.name))
    if not keep:
        abort(409, message=text("step 1 of {name} pages only {name2} — add a person to it first, or nobody would be paged when it fires", name=policy.name, name2=ch.name))

    profile = db.scalar(select(TriageProfile).where(TriageProfile.channel_id == ch.id,
                                                    TriageProfile.mode == "webhook"))
    created = profile is None
    if created:
        name = ch.name
        if db.scalar(select(TriageProfile).where(TriageProfile.name == name)) is not None:
            name = f"{ch.name} (triage)"
        profile = TriageProfile(name=name, mode="webhook", channel_id=ch.id)
        db.add(profile)
        db.flush()
    switched, kept = [], []
    for r in db.scalars(select(Route).where(Route.escalation_policy_id == policy.id)
                        .order_by(Route.position)).all():
        if r.triage_profile_id in (None, profile.id):
            r.triage_profile_id = profile.id
            switched.append(r.name)
        else:
            kept.append(r.name)
    first = {**first, "targets": keep}
    policy.steps = [first, *steps[1:]]   # a NEW list: JSON columns track assignment, not mutation
    _commit_or_conflict()
    record(g.identity.name, "triage.adopt", target=policy.name,
           detail=f"channel {ch.name} → profile {profile.name}; routes: {', '.join(switched) or 'none'}")
    return {"profile_id": profile.id, "profile_name": profile.name, "profile_created": created,
            "routes_switched": switched, "routes_kept_other_profile": kept}


# --- MCP servers (P4) ----------------------------------------------------------------------

MASK = "••••••"


class McpServerSchema(Schema):
    id = fields.Str()
    name = fields.Str()
    url = fields.Method("_url")
    auth_kind = fields.Str()
    auth_header_name = fields.Str(allow_none=True)
    has_secret = fields.Function(lambda s: bool(s.auth_secret))
    tools = fields.Function(lambda s: list(s.tools_cache or []))
    tools_cached_at = fields.DateTime(allow_none=True)
    last_ok_at = fields.DateTime(allow_none=True)
    last_error = Said(allow_none=True)
    enabled = fields.Bool()
    created_at = fields.DateTime()
    used_by = fields.List(fields.Str())

    def _url(self, obj):
        # Often the gateway's address is itself sensitive: in full only to those who may edit.
        return obj.url if g.identity.can("config:write") else delivery.redact_url(obj.url)


class McpServerInSchema(_In):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    url = fields.Str(required=True, validate=validate.Length(min=1, max=500))
    auth_kind = fields.Str(load_default="none", validate=validate.OneOf(["none", "bearer", "header"]))
    auth_header_name = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=100))
    # Omit to keep the stored secret; "" or null clears it.
    auth_secret = fields.Str(allow_none=True, validate=validate.Length(max=1000))
    enabled = fields.Bool(load_default=True)


HEADER_NAME = re.compile(r"^[A-Za-z0-9!#$%&'*+.^_`|~-]{1,100}$")


def _servers_used_by() -> dict[str, list[str]]:
    used: dict[str, list[str]] = {}
    for p in db.scalars(select(TriageProfile)).all():
        for key in p.tool_allowlist or []:
            src = key.partition(":")[0]
            if src != "shorthop" and p.name not in used.setdefault(src, []):
                used[src].append(p.name)
    return used


def _server_out(rows):
    used = _servers_used_by()
    for r in rows:
        r.used_by = used.get(r.id, [])
    return rows


def _server_fields(payload) -> dict:
    url = payload["url"].strip()
    if not mcp_client_url_ok(url):
        abort(422, message=text("the MCP server URL must be http(s)"))
    err = delivery.webhook_destination_error(url, text("the MCP server URL"))
    if err:
        abort(422, message=err)
    payload["url"] = url
    if payload["auth_kind"] == "header" and not HEADER_NAME.match(payload.get("auth_header_name") or ""):
        abort(422, message=text("a header credential needs a valid header name"))
    if "auth_secret" in payload:
        payload["auth_secret"] = (payload["auth_secret"] or "").strip() or None
    return payload


def mcp_client_url_ok(url: str) -> bool:
    return delivery.webhook_url_ok(url)


@blp.route("/mcp-servers")
@require("oncall:read")
@blp.response(200, McpServerSchema(many=True))
def list_mcp_servers():
    return _server_out(db.scalars(select(McpServer).order_by(McpServer.name)).all())


@blp.route("/mcp-servers", methods=["POST"])
@require("config:write")
@blp.arguments(McpServerInSchema)
@blp.response(201, McpServerSchema)
def create_mcp_server(payload):
    row = McpServer(**_server_fields(payload))
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        abort(409, message=text("an MCP server with that name already exists"))
    record(g.identity.name, "mcp_server.create", target=row.name)
    return _server_out([row])[0]


def _server(server_id: str) -> McpServer:
    row = db.get(McpServer, server_id)
    if row is None:
        abort(404, message=text("MCP server not found"))
    return row


@blp.route("/mcp-servers/<server_id>", methods=["PUT"])
@require("config:write")
@blp.arguments(McpServerInSchema)
@blp.response(200, McpServerSchema)
def update_mcp_server(payload, server_id):
    row = _server(server_id)
    for k, v in _server_fields(payload).items():
        setattr(row, k, v)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        abort(409, message=text("an MCP server with that name already exists"))
    record(g.identity.name, "mcp_server.update", target=row.name)
    return _server_out([row])[0]


@blp.route("/mcp-servers/<server_id>", methods=["DELETE"])
@require("config:write")
@blp.response(204)
def delete_mcp_server(server_id):
    """Refused while a profile lists one of its tools: deleting would quietly take tools away
    from an agent."""
    row = _server(server_id)
    used = _servers_used_by().get(row.id)
    if used:
        abort(409, message=text("used by triage profile(s): {names} — take its tools off them first", names=', '.join(used)))
    db.delete(row)
    db.commit()
    record(g.identity.name, "mcp_server.delete", target=row.name)


@blp.route("/mcp-servers/<server_id>/refresh", methods=["POST"])
@require("config:write")
@blp.response(200, McpServerSchema)
def refresh_mcp_server(server_id):
    """Connect now and read the tool list — also the "does this work?" test."""
    row = _server(server_id)
    try:
        mcp_client.refresh_tools(row)
    except mcp_client.McpError:
        db.commit()   # keep last_error
        record(g.identity.name, "mcp_server.refresh", target=row.name, status="error", detail=row.last_error or "")
        return _server_out([row])[0]
    db.commit()
    record(g.identity.name, "mcp_server.refresh", target=row.name, detail=f"{len(row.tools_cache or [])} tools")
    return _server_out([row])[0]


@blp.route("/triage-tools")
@require("oncall:read")
def list_triage_tools():
    """Every tool a built-in profile can be given: Shorthop's read tools, and each enabled MCP
    server's cached list (with its read-only hint, which the server itself declares)."""
    from .. import mcp as shorthop_mcp
    out = [{"key": f"shorthop:{n}", "server": "Shorthop", "server_id": "shorthop", "name": n,
            "description": shorthop_mcp.TOOLS[n].description, "read_only": True}
           for n in SHORTHOP_TOOLS if n in shorthop_mcp.TOOLS]
    for srv in db.scalars(select(McpServer).order_by(McpServer.name)).all():
        for t in srv.tools_cache or []:
            out.append({"key": f"{srv.id}:{t['name']}", "server": srv.name, "server_id": srv.id,
                        "name": t["name"], "description": t.get("description") or "",
                        "read_only": bool(t.get("read_only")), "enabled": srv.enabled})
    return out


# --- "Run triage now" -----------------------------------------------------------------------

class RunNowSchema(_In):
    profile_id = fields.Str(load_default=None, allow_none=True)


@blp.route("/incidents/<incident_id>/triage", methods=["POST"])
@require("alerts:write")
@blp.arguments(RunNowSchema)
def run_triage_now(payload, incident_id):
    """Queue a triage of this incident now — again, or for an incident whose route has none.
    Not merged into a burst: the person asked about THIS incident."""
    inc = db.get(Incident, incident_id)
    if inc is None:
        abort(404, message=text("incident not found"))
    pid = payload.get("profile_id")
    if not pid and inc.route_id:
        route = db.get(Route, inc.route_id)
        pid = route.triage_profile_id if route else None
    profile = db.get(TriageProfile, pid) if pid else None
    if profile is None:
        abort(409, message=text("its route has no triage profile — pick one"))
    if not profile.enabled:
        abort(409, message=text("triage profile {name} is switched off", name=profile.name))
    waiting = db.scalar(select(TriageJob).where(TriageJob.incident_id == inc.id,
                                                TriageJob.status == "pending"))
    if waiting is not None:
        abort(409, message=text("a triage of this incident is already queued"))
    job = TriageJob(incident_id=inc.id, profile_id=profile.id, profile_name=profile.name,
                    incident_ids=[inc.id], not_before=now(), requested_by=g.identity.name)
    db.add(job)
    incident_ops._incident_event(inc, "triage", g.identity.name, f"asked {profile.name} to triage it")
    db.commit()
    record(g.identity.name, "incident.triage", target=f"#{inc.number}", detail=profile.name)
    return {"job_id": job.id, "profile": profile.name}
