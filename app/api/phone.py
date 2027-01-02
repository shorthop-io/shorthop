"""The providers that text and call people (app/telephony.py): add, order, edit, try. Admin only:
they hold keys to accounts that cost money."""
import functools
import re

from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from flask import g
from flask_smorest import Blueprint, abort
from marshmallow import EXCLUDE, Schema, fields, validate
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .. import delivery, i18n, telephony
from ..audit import record
from ..auth import require
from ..db import SessionLocal
from ..models import PhoneProvider
from ..i18n import said, text

blp = Blueprint("phone", __name__, url_prefix="/api/v1/phone-providers",
                description="Texts and calls: the providers, in the order they are tried")
db = SessionLocal


# --- one check per kind of field: the clean value, or ValueError with what it should be --------

def _match(pattern: str, want: str):
    def check(v):
        if not re.fullmatch(pattern, v):
            raise ValueError(want)
        return v
    return check


def _number(v):
    n = telephony.e164(v)
    if n is None:
        raise ValueError(text("a number with its country code, e.g. +46 70 123 45 67"))
    if why := telephony.number_problem(n):
        raise ValueError(text("check the number, {why}", why=why))
    return n


def _sender(v):
    if telephony.TEXT_SENDER.match(v):
        return v
    try:
        return _number(v)
    except ValueError as e:
        raise ValueError(text("{why}, or a name of at most 11 letters and digits", why=said(e))) from None


def _url(v):
    if len(v) > 1000 or not delivery.webhook_url_ok(v):
        raise ValueError(text("an http(s) URL"))
    if err := delivery.webhook_destination_error(v):
        raise ValueError(err)
    return v


def _template(v):
    telephony.render(v, {})
    return v


def _headers(v):
    telephony.parse_headers(v)
    return v


def _rsa_key(v):
    try:
        ok = isinstance(load_pem_private_key(v.encode(), password=None), RSAPrivateKey)
    except (ValueError, TypeError, UnicodeEncodeError):
        ok = False
    if not ok:
        raise ValueError(text("the whole private.key file, from -----BEGIN to END-----"))
    return v


CHECKS = {
    "word": _match(r"[A-Za-z0-9_.\-]{1,200}", text("letters and digits only, no spaces")),
    "uuid": _match(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", text("an ID like 1a2b3c4d-…")),
    "twilio_account": _match(r"AC[0-9a-f]{32}", text("the Twilio account SID (AC and 32 characters)")),
    "sound": _match(r"https://[^\s/@]+/\S{1,450}", text("https://… to an MP3, WAV or OGG file")),
    "number": _number, "sender": _sender, "url": _url, "template": _template, "headers": _headers,
    "rsa_key": _rsa_key,
}


def _clean(kind: str, values: dict, old: PhoneProvider | None) -> tuple[dict, dict]:
    """(config, secrets) from what the form sent. A secret left out is kept; "" clears it."""
    p = telephony.KINDS[kind]
    config: dict = {"send_content": values.get("send_content") is not False}
    secrets = dict(old.secrets or {}) if old else {}
    for f in p.fields:
        raw = values.get(f.name)
        if raw is not None and (not isinstance(raw, str) or len(raw) > 10000):
            abort(422, message=text("{label}: must be text", label=f.label))
        if f.secret and raw is None:
            continue
        value = (raw or "").strip()
        if value:
            try:
                value = value if f.check != "choice" else _match("|".join(f.options), ", ".join(f.options))(value)
                value = CHECKS[f.check](value) if f.check in CHECKS else value
            except ValueError as e:
                # OX Agent: [python-sensitive-data-protection] says what is expected, never
                # repeats what was typed
                abort(422, message=text("{label}: {why}", label=f.label, why=said(e)))
        where = secrets if f.secret else config
        if value:
            where[f.name] = value
        else:
            where.pop(f.name, None)
    both = {**config, **secrets}
    missing = [f.label for f in p.fields if f.required and not both.get(f.name)]
    if missing:
        abort(422, message=text("still needed: {names}", names=i18n.listed(missing)))
    if kind == "twilio" and not both.get("account") and not both["user"].startswith("AC"):
        abort(422, message=text("Account SID: needed with an API key (AC…)"))
    if kind == "twilio" and both.get("region") == "au1" and both.get("sms_from"):
        abort(422, message=text("Texts come from: Twilio does not send texts from Australia (au1). Leave it empty, or use a key from us1 or ie1"))
    a = telephony.Account("", kind, both)
    if not any(telephony.can(k, a) for k in ("sms", "voice")):
        abort(422, message=text("it can neither text nor call yet: fill in what texts, or calls, need"))
    return config, secrets


# --- the API ------------------------------------------------------------------------------------

class ProviderSchema(Schema):
    id = fields.Str()
    name = fields.Str()
    kind = fields.Str()
    enabled = fields.Bool()
    config = fields.Dict()
    secrets_set = fields.Function(lambda o: sorted(k for k, v in (o.secrets or {}).items() if v))
    can_text = fields.Function(lambda o: telephony.can("sms", telephony.from_row(o)))
    can_call = fields.Function(lambda o: telephony.can("voice", telephony.from_row(o)))


class ProviderInSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    kind = fields.Str(required=True, validate=validate.OneOf(list(telephony.KINDS)))
    enabled = fields.Bool(load_default=True)
    # Field name -> text. Secrets are write-only: leave one out to keep what is stored.
    values = fields.Dict(keys=fields.Str(), required=True)


class ProviderOrderSchema(Schema):
    ids = fields.List(fields.Str(), required=True)


class TestSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    kind = fields.Str(required=True, validate=validate.OneOf(["sms", "voice"]))


def _rows():
    return db.scalars(select(PhoneProvider).order_by(PhoneProvider.position, PhoneProvider.name)).all()


def _get(provider_id: str) -> PhoneProvider:
    row = db.get(PhoneProvider, provider_id)
    if row is None:
        abort(404, message=text("no such provider"))
    return row


def _name(payload: dict) -> str:
    name = " ".join(payload["name"].split())
    if not name:
        abort(422, message=text("name: give it a name"))
    return name


def _commit() -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        abort(409, message=text("a provider with that name already exists"))


@blp.route("")
@require("admin")
def list_providers():
    """The providers in order, every kind there is with its fields (the form is made from them),
    and the one the PHONE_* variables set up, if it is in use."""
    env = telephony.from_environment()
    rows = _rows()
    say = functools.partial(i18n.say, i18n.of_reader())
    return {
        "providers": ProviderSchema(many=True).dump(rows),
        "environment": {"name": env.name, "can_text": telephony.can("sms", env),
                        "can_call": telephony.can("voice", env)} if env and not rows else None,
        "kinds": [{"key": key, "label": p.label, "about": say(p.about), "fields": [
            {"name": f.name, "label": say(f.label), "hint": say(f.hint), "check": f.check, "secret": f.secret,
             "required": f.required, "options": list(f.options), "placeholder": f.placeholder}
            for f in p.fields]} for key, p in telephony.KINDS.items()],
    }


@blp.route("", methods=["POST"])
@require("admin")
@blp.arguments(ProviderInSchema)
@blp.response(201, ProviderSchema)
def create_provider(payload):
    if db.scalar(select(func.count()).select_from(PhoneProvider)) >= telephony.MAX_PROVIDERS:
        abort(422, message=text("at most {max} providers", max=telephony.MAX_PROVIDERS))
    config, secrets = _clean(payload["kind"], payload["values"], None)
    last = db.scalar(select(func.max(PhoneProvider.position))) or 0
    row = PhoneProvider(name=_name(payload), kind=payload["kind"], enabled=payload["enabled"],
                        config=config, secrets=secrets, position=last + 10)
    db.add(row)
    _commit()
    record(g.identity.name, "phone_provider.create", target=row.name, detail=row.kind)
    return row


@blp.route("/<provider_id>", methods=["PUT"])
@require("admin")
@blp.arguments(ProviderInSchema)
@blp.response(200, ProviderSchema)
def update_provider(payload, provider_id):
    row = _get(provider_id)
    if payload["kind"] != row.kind:
        abort(422, message=text("a provider's kind cannot change — add a new one"))
    config, secrets = _clean(row.kind, payload["values"], row)
    row.name, row.enabled, row.config, row.secrets = _name(payload), payload["enabled"], config, secrets
    _commit()
    record(g.identity.name, "phone_provider.update", target=row.name)
    return row


@blp.route("/<provider_id>", methods=["DELETE"])
@require("admin")
@blp.response(204)
def delete_provider(provider_id):
    row = _get(provider_id)
    db.delete(row)
    db.commit()
    record(g.identity.name, "phone_provider.delete", target=row.name)


@blp.route("/order", methods=["PUT"])
@require("admin")
@blp.arguments(ProviderOrderSchema)
@blp.response(200, ProviderSchema(many=True))
def order_providers(payload):
    rows = {r.id: r for r in _rows()}
    if len(payload["ids"]) != len(rows) or set(payload["ids"]) != set(rows):
        abort(422, message=text("ids must list every provider exactly once"))
    for i, pid in enumerate(payload["ids"]):
        rows[pid].position = (i + 1) * 10
    db.commit()
    record(g.identity.name, "phone_provider.order")
    return _rows()


@blp.route("/<provider_id>/test", methods=["POST"])
@require("admin")
@blp.arguments(TestSchema)
def test_provider(payload, provider_id):
    """Text or call YOURSELF through this provider, switched on or not. Only yourself: this is
    not a way to send texts to anybody."""
    row, kind = _get(provider_id), payload["kind"]
    account = telephony.from_row(row)
    account.enabled = True
    try:
        lang = i18n.for_user(g.identity.user)
        telephony.send(kind, g.identity.user.phone, i18n.tr(lang, "Test from Shorthop"),
                       i18n.tr(lang, "If you can read this, Shorthop can text you.") if kind == "sms"
                       else i18n.tr(lang, "If you can hear this, Shorthop can call you."), only=account, lang=lang)
    except telephony.PhoneError as e:
        record(g.identity.name, "phone_provider.test", target=row.name, status="error", detail=str(e))
        return {"ok": False, "error": i18n.say(i18n.of_reader(), said(e))}
    record(g.identity.name, "phone_provider.test", target=row.name, detail=kind)
    return {"ok": True, "error": None}
