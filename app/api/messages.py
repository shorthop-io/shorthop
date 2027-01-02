"""Messages (M6): POST /api/v1/messages with a messages key (`shi_…`), and reading back
what became of one. See app/messages.py."""
from flask import g, jsonify
from flask_smorest import Blueprint, abort
from marshmallow import ValidationError, fields, validate, validates_schema
from sqlalchemy import exists, select

from .. import messages
from ..audit import record
from ..auth import INTEGRATION_TOKEN_PREFIX, _bearer, integration_from_request, require
from ..db import SessionLocal
from ..models import Message, MessageDelivery, now
from .schemas import _In, Said, Schema
from ..i18n import text

blp = Blueprint("messages", __name__, url_prefix="/api/v1",
                description="Send non-alert messages (reports, notes) to Shorthop's channels")

db = SessionLocal


class AttachmentInSchema(_In):
    name = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    content_type = fields.Str(load_default=None, validate=validate.Length(max=100))
    content_b64 = fields.Str(required=True)


class MessageInSchema(_In):
    channels = fields.List(fields.Str(validate=validate.Length(min=1, max=200)), required=True,
                           validate=validate.Length(min=1, max=20))
    subject = fields.Str(load_default=None, validate=validate.Length(max=250))
    text = fields.Str(required=True, validate=validate.Length(min=1, max=100_000))
    html = fields.Str(load_default=None, validate=validate.Length(max=1_000_000))
    blocks = fields.List(fields.Dict(), load_default=None, validate=validate.Length(max=50))
    idempotency_key = fields.Str(load_default=None, validate=validate.Length(min=1, max=200))
    # Base64 file content, MESSAGE_MAX_BYTES (decoded) for all of them together. Email gets the
    # files; Slack gets them in the message's thread; a webhook gets names and sizes only.
    attachments = fields.List(fields.Nested(AttachmentInSchema), load_default=None,
                              validate=validate.Length(max=10))

    @validates_schema
    def _no_newlines_in_subject(self, data, **kwargs):
        if data.get("subject") and ("\n" in data["subject"] or "\r" in data["subject"]):
            raise ValidationError(text("one line only"), "subject")


class DeliverySchema(Schema):
    id = fields.Str()
    channel = fields.Str(attribute="channel_name")
    kind = fields.Str()
    status = fields.Str()
    attempts = fields.Int()
    error = Said(allow_none=True)
    sent_at = fields.DateTime(allow_none=True)


class AttachmentSchema(Schema):
    name = fields.Str()
    content_type = fields.Str()
    size = fields.Int()


class MessageSchema(Schema):
    id = fields.Str()
    sender = fields.Str()
    subject = fields.Str(allow_none=True)
    idempotency_key = fields.Str(allow_none=True)
    created_at = fields.DateTime()
    status = fields.Method("_status")
    deliveries = fields.List(fields.Nested(DeliverySchema))
    attachments = fields.List(fields.Nested(AttachmentSchema))

    def _status(self, obj):
        """pending while anything is; then failed if any delivery failed, else sent."""
        states = {d.status for d in obj.deliveries}
        return "pending" if "pending" in states else "failed" if "failed" in states else "sent"


class DeliveryDetailSchema(DeliverySchema):
    """For people who manage Shorthop: where it went. A key never sees addresses."""
    destination = fields.Str(allow_none=True)
    created_at = fields.DateTime()
    next_attempt_at = fields.DateTime()


class AttachmentDetailSchema(AttachmentSchema):
    stored = fields.Method("_stored")

    def _stored(self, obj):
        return obj.data is not None


class MessageDetailSchema(MessageSchema):
    integration_id = fields.Str(allow_none=True)
    text = fields.Str()
    html = fields.Str(allow_none=True)
    blocks = fields.List(fields.Dict(), allow_none=True)
    deliveries = fields.List(fields.Nested(DeliveryDetailSchema))
    attachments = fields.List(fields.Nested(AttachmentDetailSchema))


class MessageListArgs(_In):
    status = fields.Str(load_default=None, validate=validate.OneOf(["pending", "sent", "failed"]))
    integration_id = fields.Str(load_default=None)
    channel = fields.Str(load_default=None)
    limit = fields.Int(load_default=200, validate=validate.Range(min=1, max=1000))


def _unauthorized():
    # OX Agent: Broken Authentication prevented — only a key of kind `messages` may send
    return jsonify({"code": 401, "message": "missing or invalid messages key"}), 401


@blp.route("/messages", methods=["POST"])
@blp.arguments(MessageInSchema)
@blp.response(202, MessageSchema)
@blp.alt_response(200, schema=MessageSchema, description="A repeat of an earlier idempotency_key")
def send_message(payload):
    """Queue a message to one or more channels. Authenticate with a messages key:
    `Authorization: Bearer shi_…`. Channels are named, and must be on the key's list."""
    key = integration_from_request("messages")
    if key is None:
        return _unauthorized()
    try:
        msg, created = messages.accept(key, payload)
    except messages.Refused as e:
        resp = jsonify({"code": e.status, "message": e.message})
        if e.retry_after:
            resp.headers["Retry-After"] = str(e.retry_after)
        return resp, e.status
    return msg, 202 if created else 200


@blp.route("/messages")
@require("config:write")
@blp.arguments(MessageListArgs, location="query")
@blp.response(200, MessageDetailSchema(many=True))
def list_messages(args):
    """The message log, newest first. Messages carry other services' reports, so reading
    them takes config:write — the people who hand out the keys."""
    stmt = select(Message).order_by(Message.created_at.desc()).limit(args["limit"])

    def has(status):
        return exists().where(MessageDelivery.message_id == Message.id,
                              MessageDelivery.status == status)
    if args["status"] == "sent":
        stmt = stmt.where(~has("pending"), ~has("failed"))
    elif args["status"] == "pending":
        stmt = stmt.where(has("pending"))
    elif args["status"] == "failed":
        stmt = stmt.where(~has("pending"), has("failed"))
    if args["integration_id"]:
        stmt = stmt.where(Message.integration_id == args["integration_id"])
    if args["channel"]:
        stmt = stmt.where(exists().where(MessageDelivery.message_id == Message.id,
                                         MessageDelivery.channel_name == args["channel"]))
    return db.scalars(stmt).all()


@blp.route("/messages/<message_id>")
@blp.response(200, MessageDetailSchema)
def get_message(message_id):
    """What became of a message: each delivery's status, attempts and last error. A key reads
    only its own messages, and never sees addresses or content; a person with config:write
    reads any message in full."""
    if _bearer().startswith(INTEGRATION_TOKEN_PREFIX):
        key = integration_from_request("messages")
        if key is None:
            return _unauthorized()
        msg = db.get(Message, message_id)
        if msg is None or msg.integration_id != key.id:
            return jsonify({"code": 404, "message": "message not found"}), 404
        return jsonify(MessageSchema().dump(msg))   # a Response: not re-dumped as the detail
    return _get_as_person(message_id)


@require("config:write")
def _get_as_person(message_id):
    msg = db.get(Message, message_id)
    if msg is None:
        abort(404, message=text("message not found"))
    return msg


@blp.route("/messages/<message_id>/deliveries/<delivery_id>/retry", methods=["POST"])
@require("config:write")
@blp.response(200, MessageDetailSchema)
def retry_delivery(message_id, delivery_id):
    """Send a failed delivery again, from attempt one (after fixing the channel, say)."""
    d = db.get(MessageDelivery, delivery_id)
    if d is None or d.message_id != message_id:
        abort(404, message=text("delivery not found"))
    if d.status != "failed":
        abort(409, message=text("only a failed delivery can be retried; this one is {status}", status=text("sent##delivery") if d.status == "sent" else text("pending##delivery")))
    d.status, d.attempts, d.next_attempt_at = "pending", 0, now()
    db.commit()
    record(g.identity.name, "message.retry", target=message_id,
           detail=f"{d.channel_name}{' ' + d.destination if d.destination else ''}")
    return d.message
