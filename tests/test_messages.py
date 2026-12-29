"""M6 messages: keys (integrations of kind `messages`) and their allowed channels."""
from app.db import SessionLocal
from app.models import Channel

from .conftest import bearer, make_integration, make_token, make_user


def _admin():
    return make_token(make_user(email="boss@example.com", role="admin"), ["admin"])


def _channel(name="ops-reports", kind="email", config=None) -> Channel:
    ch = Channel(name=name, kind=kind, config=config or {"to": ["ops@example.com"]})
    SessionLocal.add(ch)
    SessionLocal.commit()
    return ch


# --- step 1: keys -------------------------------------------------------------------------

def test_messages_key_needs_channels_of_a_message_kind(client):
    tok = _admin()
    email = _channel()
    jira = _channel("jira", "jira", {"site": "x", "project_key": "OPS"})
    url = "/api/v1/integrations"
    r = client.post(url, headers=bearer(tok), json={"name": "billing", "kind": "messages"})
    assert r.status_code == 422 and "at least one" in r.json["message"]
    r = client.post(url, headers=bearer(tok), json={"name": "billing", "kind": "messages",
                                                    "allowed_channels": ["nope"]})
    assert r.status_code == 422 and "not found" in r.json["message"]
    r = client.post(url, headers=bearer(tok), json={"name": "billing", "kind": "messages",
                                                    "allowed_channels": [jira.id]})
    assert r.status_code == 422 and "jira channel" in r.json["message"]
    r = client.post(url, headers=bearer(tok), json={"name": "billing", "kind": "messages",
                                                    "allowed_channels": [email.id, email.id]})
    assert r.status_code == 201
    assert r.json["token"].startswith("shi_")
    assert r.json["allowed_channels"] == [email.id]
    assert r.json["ingest_path"] == "/api/v1/messages"


def test_only_a_messages_key_has_allowed_channels(client):
    tok = _admin()
    email = _channel()
    r = client.post("/api/v1/integrations", headers=bearer(tok), json={
        "name": "prom", "kind": "prometheus", "allowed_channels": [email.id]})
    assert r.status_code == 422 and "only a messages" in r.json["message"]


def test_allowed_channels_can_be_changed_but_not_emptied(client):
    tok = _admin()
    a, b = _channel("a"), _channel("b")
    row, _ = make_integration("messages", allowed_channels=[a.id])
    url = f"/api/v1/integrations/{row.id}"
    r = client.patch(url, headers=bearer(tok), json={"allowed_channels": [b.id]})
    assert r.status_code == 200 and r.json["allowed_channels"] == [b.id]
    assert client.patch(url, headers=bearer(tok), json={"allowed_channels": []}).status_code == 422


def test_a_channel_a_key_may_use_cannot_be_deleted(client):
    tok = _admin()
    ch = _channel()
    make_integration("messages", name="billing", allowed_channels=[ch.id])
    r = client.delete(f"/api/v1/channels/{ch.id}", headers=bearer(tok))
    assert r.status_code == 409 and "billing" in r.json["message"]


def test_a_messages_key_cannot_post_alerts(client):
    _, key = make_integration("messages", allowed_channels=[])
    r = client.post("/ingest/webhook", headers=bearer(key), json={"labels": {"alertname": "X"}})
    assert r.status_code == 401


# --- step 2: sending ---------------------------------------------------------------------

import pytest  # noqa: E402

from app import config as cfg  # noqa: E402
from app import messages, scheduler, slack  # noqa: E402
from app.delivery import DeliveryError  # noqa: E402
from app.models import MessageDelivery  # noqa: E402


@pytest.fixture()
def sent(monkeypatch):
    """Every transport recorded instead of sent."""
    out = []
    monkeypatch.setattr(messages, "send_email", lambda to, subject, body, html=None, **kw:
                        out.append(("email", to, subject, body, html, kw)))
    monkeypatch.setattr(slack, "api", lambda method, **p: out.append(("slack", method, p)) or {"ok": True})
    monkeypatch.setattr(messages, "post_webhook", lambda config, raw, event, secret:
                        out.append(("webhook", config["url"], raw, event, secret)))
    return out


def _key(*channels, name="billing"):
    row, key = make_integration("messages", name=name, allowed_channels=[c.id for c in channels])
    return row, key


def _send(client, key, **body):
    body.setdefault("text", "Weekly billing is attached.")
    return client.post("/api/v1/messages", headers=bearer(key), json=body)


def test_send_needs_a_messages_key(client):
    _, prom = make_integration("prometheus")
    ch = _channel()
    assert _send(client, prom, channels=[ch.name]).status_code == 401
    assert _send(client, "nope", channels=[ch.name]).status_code == 401


def test_send_only_to_allowed_channels(client):
    mine, _other = _channel("mine"), _channel("other")
    _, key = _key(mine)
    r = _send(client, key, channels=["other"])
    assert r.status_code == 403 and "other" in r.json["message"]
    SessionLocal.get(Channel, mine.id).enabled = False
    SessionLocal.commit()
    r = _send(client, key, channels=["mine"])
    assert r.status_code == 409 and "disabled" in r.json["message"]


def test_email_fans_out_per_address_and_is_sent_by_the_messages_loop(client, sent):
    ch = _channel(config={"to": ["a@example.com", "b@example.com"]})
    _, key = _key(ch)
    r = _send(client, key, channels=["ops-reports"], subject="Billing w51", html="<p>hi</p>")
    assert r.status_code == 202 and r.json["status"] == "pending"
    assert len(r.json["deliveries"]) == 2
    assert "destination" not in r.json["deliveries"][0]   # a key never sees addresses
    assert messages.deliver_pending() == 2
    assert sorted(s[1] for s in sent) == ["a@example.com", "b@example.com"]
    assert sent[0][2] == "Billing w51" and sent[0][4] == "<p>hi</p>"
    r = client.get(f"/api/v1/messages/{r.json['id']}", headers=bearer(key))
    assert r.json["status"] == "sent"


def test_slack_and_webhook_channels(client, sent):
    sl = _channel("ops-slack", "slack", {"channel_id": "C1"})
    wh = Channel(name="hook", kind="webhook", config={"url": "https://hooks.example.com/x"}, secret="s3")
    SessionLocal.add(wh)
    SessionLocal.commit()
    _, key = _key(sl, wh)
    _send(client, key, channels=["ops-slack", "hook"], subject="Deploy", text="done",
          blocks=[{"type": "section", "text": {"type": "mrkdwn", "text": "done"}}])
    messages.deliver_pending()
    slack_call = next(s for s in sent if s[0] == "slack")
    assert slack_call[1] == "chat.postMessage" and slack_call[2]["channel"] == "C1"
    assert slack_call[2]["text"] == "*Deploy*\ndone" and slack_call[2]["blocks"]
    hook = next(s for s in sent if s[0] == "webhook")
    assert hook[3] == "message" and hook[4] == "s3"
    assert b'"event":"message"' in hook[2] and b'"text":"done"' in hook[2]


def test_a_webhook_template_made_for_pages_works_for_messages():
    from app.models import Message
    m = Message(sender="billing", subject="Deploy", text='said "done"')
    raw = messages.render_template('{"content": "{{text}}", "x": "{{labels.cluster}}{{severity}}"}', m)
    assert raw == b'{"content": "Deploy\\nsaid \\"done\\"", "x": "{{labels.cluster}}"}'


def test_idempotency_key_sends_once(client, sent):
    ch = _channel()
    _, key = _key(ch)
    first = _send(client, key, channels=[ch.name], idempotency_key="billing-2026w51")
    again = _send(client, key, channels=[ch.name], idempotency_key="billing-2026w51")
    assert first.status_code == 202 and again.status_code == 200
    assert again.json["id"] == first.json["id"]
    assert SessionLocal.query(MessageDelivery).count() == 1


def test_rate_limit_and_pending_cap(client, monkeypatch):
    ch = _channel()
    _, key = _key(ch)
    monkeypatch.setattr(cfg, "MESSAGES_PER_MINUTE", 2)
    assert _send(client, key, channels=[ch.name]).status_code == 202
    assert _send(client, key, channels=[ch.name]).status_code == 202
    r = _send(client, key, channels=[ch.name])
    assert r.status_code == 429 and r.headers["Retry-After"] == "60"

    _, key2 = _key(ch, name="cron")
    monkeypatch.setattr(cfg, "MESSAGES_PER_MINUTE", 100)
    monkeypatch.setattr(cfg, "MESSAGES_MAX_PENDING", 1)
    assert _send(client, key2, channels=[ch.name]).status_code == 202
    r = _send(client, key2, channels=[ch.name])
    assert r.status_code == 429 and "waiting" in r.json["message"]


def test_failures_are_retried_then_failed_with_the_reason(client, monkeypatch):
    ch = _channel()
    _, key = _key(ch)

    def boom(*a, **kw):
        raise DeliveryError("SMTP: connection refused")
    monkeypatch.setattr(messages, "send_email", boom)
    monkeypatch.setattr(cfg, "DELIVERY_MAX_ATTEMPTS", 2)
    monkeypatch.setattr(cfg, "DELIVERY_RETRY_BASE_SECONDS", 0)
    mid = _send(client, key, channels=[ch.name]).json["id"]
    messages.deliver_pending()
    messages.deliver_pending()
    r = client.get(f"/api/v1/messages/{mid}", headers=bearer(key)).json
    assert r["status"] == "failed"
    assert r["deliveries"][0]["attempts"] == 2
    assert "connection refused" in r["deliveries"][0]["error"]


def test_a_key_reads_only_its_own_messages(client, sent):
    ch = _channel()
    _, mine = _key(ch)
    _, other = _key(ch, name="other")
    mid = _send(client, mine, channels=[ch.name]).json["id"]
    assert client.get(f"/api/v1/messages/{mid}", headers=bearer(other)).status_code == 404


def test_paging_dispatch_never_sends_messages(client, sent):
    """The paging loop and the messages loop are separate: a message backlog is invisible to
    dispatch, so it cannot delay a page."""
    ch = _channel()
    _, key = _key(ch)
    for _ in range(5):
        _send(client, key, channels=[ch.name])
    scheduler.dispatch()
    assert sent == []
    assert SessionLocal.query(MessageDelivery).filter_by(status="pending").count() == 5


def test_old_messages_are_pruned(client, sent, monkeypatch):
    import datetime as dt

    from app.models import Message
    ch = _channel()
    _, key = _key(ch)
    mid = _send(client, key, channels=[ch.name]).json["id"]
    SessionLocal.get(Message, mid).created_at = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=31)
    SessionLocal.commit()
    assert messages.prune() == 1
    assert SessionLocal.query(MessageDelivery).count() == 0


# --- step 3: the log ---------------------------------------------------------------------

def test_the_log_is_for_config_write_and_shows_where_it_went(client, sent, monkeypatch):
    ch = _channel(config={"to": ["a@example.com"]})
    _, key = _key(ch)
    mid = _send(client, key, channels=[ch.name], subject="Billing").json["id"]
    viewer = make_token(make_user(email="v@example.com", role="viewer"), ["alerts:read"])
    assert client.get("/api/v1/messages", headers=bearer(viewer)).status_code == 403
    assert client.get(f"/api/v1/messages/{mid}", headers=bearer(viewer)).status_code == 403
    admin = _admin()
    rows = client.get("/api/v1/messages", headers=bearer(admin)).json
    assert [r["id"] for r in rows] == [mid]
    assert rows[0]["deliveries"][0]["destination"] == "a@example.com"
    one = client.get(f"/api/v1/messages/{mid}", headers=bearer(admin)).json
    assert one["text"] == "Weekly billing is attached." and one["sender"] == "billing"


def test_the_log_filters_by_status_and_channel(client, monkeypatch):
    a, b = _channel("a"), _channel("b")
    _, key = _key(a, b)

    def boom(*args, **kw):
        raise DeliveryError("SMTP: no")
    monkeypatch.setattr(messages, "send_email", boom)
    monkeypatch.setattr(cfg, "DELIVERY_MAX_ATTEMPTS", 1)
    failed = _send(client, key, channels=["a"]).json["id"]
    messages.deliver_pending()
    pending = _send(client, key, channels=["b"]).json["id"]
    admin = _admin()

    def ids(qs):
        return [r["id"] for r in client.get(f"/api/v1/messages?{qs}", headers=bearer(admin)).json]
    assert ids("status=failed") == [failed]
    assert ids("status=pending") == [pending]
    assert ids("status=sent") == []
    assert ids("channel=b") == [pending]


def test_a_failed_delivery_can_be_retried(client, monkeypatch, sent):
    ch = _channel()
    _, key = _key(ch)
    real = messages.send_email

    def boom(*args, **kw):
        raise DeliveryError("SMTP: no")
    monkeypatch.setattr(messages, "send_email", boom)
    monkeypatch.setattr(cfg, "DELIVERY_MAX_ATTEMPTS", 1)
    mid = _send(client, key, channels=[ch.name]).json["id"]
    messages.deliver_pending()
    admin = _admin()
    did = client.get(f"/api/v1/messages/{mid}", headers=bearer(admin)).json["deliveries"][0]["id"]
    url = f"/api/v1/messages/{mid}/deliveries/{did}/retry"
    monkeypatch.setattr(messages, "send_email", real)
    r = client.post(url, headers=bearer(admin))
    assert r.status_code == 200 and r.json["status"] == "pending"
    assert client.post(url, headers=bearer(admin)).status_code == 409
    messages.deliver_pending()
    assert client.get(f"/api/v1/messages/{mid}", headers=bearer(admin)).json["status"] == "sent"


# --- step 4: attachments -----------------------------------------------------------------

import base64  # noqa: E402

CSV = base64.b64encode(b"invoice,amount\n1,10\n").decode()


@pytest.fixture()
def uploads(monkeypatch):
    out = []
    monkeypatch.setattr(slack, "upload", lambda conv, thread_ts, files: out.append((conv, thread_ts, files)))
    return out


def test_email_carries_the_attachments_and_the_bytes_are_cleared_once_sent(client, sent):
    from app.models import MessageAttachment
    ch = _channel()
    _, key = _key(ch)
    r = _send(client, key, channels=[ch.name], attachments=[
        {"name": "billing.csv", "content_type": "text/csv", "content_b64": CSV}])
    assert r.status_code == 202
    assert r.json["attachments"] == [{"name": "billing.csv", "content_type": "text/csv", "size": 20}]
    messages.deliver_pending()
    assert sent[0][5]["attachments"] == [("billing.csv", "text/csv", b"invoice,amount\n1,10\n")]
    a = SessionLocal.query(MessageAttachment).one()
    assert a.data is None and a.size == 20   # the log keeps the name and size


def test_attachment_checks(client):
    ch = _channel()
    _, key = _key(ch)
    bad = [
        ({"name": "../etc/passwd", "content_b64": CSV}, "plain file name"),
        ({"name": "a\nBcc: x", "content_b64": CSV}, "plain file name"),
        ({"name": "a.csv", "content_type": "csv", "content_b64": CSV}, "text/csv"),
        ({"name": "a.csv", "content_b64": "not base64!"}, "base64"),
    ]
    for att, why in bad:
        r = _send(client, key, channels=[ch.name], attachments=[att])
        assert r.status_code == 422 and why in r.json["message"], (att, r.json)


def test_attachments_over_the_limit_are_refused(client, monkeypatch):
    ch = _channel()
    _, key = _key(ch)
    monkeypatch.setattr(cfg, "MESSAGE_MAX_BYTES", 30)
    r = _send(client, key, channels=[ch.name], attachments=[
        {"name": "a.csv", "content_b64": CSV}, {"name": "b.csv", "content_b64": CSV}])
    assert r.status_code == 413


def test_slack_gets_the_files_in_the_thread_and_a_retry_does_not_post_twice(client, monkeypatch):
    posts, tries = [], []
    monkeypatch.setattr(slack, "api", lambda method, **p: posts.append(p) or {"ok": True, "ts": "171.5"})

    def flaky(conv, thread_ts, files):
        tries.append((conv, thread_ts, files))
        if len(tries) == 1:
            raise slack.SlackError("the Slack app is missing a scope (needs files:write)")
    monkeypatch.setattr(slack, "upload", flaky)
    monkeypatch.setattr(cfg, "DELIVERY_RETRY_BASE_SECONDS", 0)
    ch = _channel("ops-slack", "slack", {"channel_id": "C1"})
    _, key = _key(ch)
    mid = _send(client, key, channels=[ch.name], attachments=[{"name": "a.csv", "content_b64": CSV}]).json["id"]
    messages.deliver_pending()
    messages.deliver_pending()
    assert len(posts) == 1
    assert [t[:2] for t in tries] == [("C1", "171.5"), ("C1", "171.5")]
    assert tries[1][2] == [("a.csv", b"invoice,amount\n1,10\n")]
    assert client.get(f"/api/v1/messages/{mid}", headers=bearer(key)).json["status"] == "sent"


def test_a_webhook_gets_attachment_names_not_bytes(client, sent):
    wh = Channel(name="hook", kind="webhook", config={"url": "https://hooks.example.com/x"})
    SessionLocal.add(wh)
    SessionLocal.commit()
    _, key = _key(wh)
    _send(client, key, channels=["hook"], attachments=[{"name": "a.csv", "content_b64": CSV}])
    messages.deliver_pending()
    raw = sent[0][2]
    assert b'"attachments":[{"name":"a.csv","content_type":"application/octet-stream","size":20}]' in raw
    assert CSV.encode() not in raw


def test_a_failed_delivery_keeps_the_attachment_for_a_retry(client, monkeypatch):
    from app.models import MessageAttachment
    ch = _channel()
    _, key = _key(ch)

    def boom(*a, **kw):
        raise DeliveryError("SMTP: no")
    monkeypatch.setattr(messages, "send_email", boom)
    monkeypatch.setattr(cfg, "DELIVERY_MAX_ATTEMPTS", 1)
    _send(client, key, channels=[ch.name], attachments=[{"name": "a.csv", "content_b64": CSV}])
    messages.deliver_pending()
    assert SessionLocal.query(MessageAttachment).one().data is not None


def test_the_real_email_has_the_attachment(monkeypatch):
    """send_email builds a multipart mail: text, HTML alternative, the file."""
    from app import delivery, settings
    captured = {}

    class FakeSMTP:
        def __init__(self, *a, **kw): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def send_message(self, msg): captured["msg"] = msg
    monkeypatch.setattr(settings, "smtp", lambda: type("S", (), {
        "host": "smtp.example.com", "sender": "s@example.com", "port": 25, "starttls": False,
        "user": "", "password": ""})())
    monkeypatch.setattr(delivery.smtplib, "SMTP", FakeSMTP)
    delivery.send_email("a@example.com", "Report", "hi", html="<p>hi</p>",
                        attachments=[("r.csv", "text/csv", b"x,y\n")])
    msg = captured["msg"]
    parts = list(msg.iter_attachments())
    assert [p.get_filename() for p in parts] == ["r.csv"]
    assert parts[0].get_content_type() == "text/csv" and parts[0].get_content() == "x,y\n"
    assert msg.get_body(("html",)).get_content().strip() == "<p>hi</p>"
