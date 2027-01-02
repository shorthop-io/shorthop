"""Sending the notifications the escalation engine queued. Run from the dispatch loop.

Each pending row is one destination. A failure is retried with exponential backoff up to
DELIVERY_MAX_ATTEMPTS, then marked failed with the reason — never dropped silently, because
"we tried to page you and could not" is itself the most important thing to see in the log.

The message is built at SEND time from the incident's current state, so a retry of a
"triggered" page sent after somebody acknowledged it says so.
"""
import datetime as dt
import hashlib
import hmac
import ipaddress
import json
import logging
import re
import smtplib
import socket
import time
from email.message import EmailMessage
from urllib.parse import urlparse

import requests
from prometheus_client import Counter
from sqlalchemy import func, select

from . import alerts as alert_ops
from . import config as cfg
from . import push_outcomes, relay, settings, telephony
from .i18n import default, for_user, said, text, tn, tr
from .db import SessionLocal
from .models import Channel, Device, Incident, Notification, Silence, User, aware, now

logger = logging.getLogger(__name__)

SENT = Counter("shorthop_notifications_total", "Notification delivery attempts, by kind and outcome.",
               ["kind", "outcome"])
for _k in ("email", "webhook", "push", "slack", "sms", "voice"):
    for _o in ("sent", "retry", "failed", "silenced"):
        SENT.labels(_k, _o)

WEBHOOK_TIMEOUT = 10
# Expo's push service fronts FCM and APNs. A FIXED endpoint, never user-supplied.
EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"


class DeliveryError(Exception):
    """Caller-safe reason, stored on the notification row."""


class PhoneUnreachable(DeliveryError):
    """No retry will help: something has to change first (on the phone, its account, the settings). The page
    fails at once, so the person is reached another way now instead of minutes later."""


# --- message content -------------------------------------------------------------------

def _incident_url(inc: Incident) -> str:
    return f"{cfg.PUBLIC_URL}/incidents/{inc.id}" if cfg.PUBLIC_URL else ""


def _reassigned_line(inc: Incident, lang: str = "en", details: bool = True) -> str:
    if not inc.reassigned_at:
        return ""
    if not details:
        return tr(lang, "Moved to this team.")
    rest = (inc.reassign_note or "").removeprefix("from ")      # "from <team> (<policy>): <note>"
    if not rest:
        return tr(lang, "Moved to this team by {who}.", who=inc.reassigned_by)
    return tr(lang, "Moved to this team by {who} from {rest}.", who=inc.reassigned_by, rest=rest)


def _history_line(inc: Incident, lang: str = "en") -> str:
    """The differentiator, in the page itself: what fixed this alert the last time."""
    first = next((o for o in inc.alerts), None)
    if first is None:
        return ""
    h = alert_ops.history(first.signature, exclude_id=first.id, limit=10)
    if not h["total"]:
        return tr(lang, "First time this alert has fired.")
    line = tn(lang, "Seen {n} time before.", "Seen {n} times before.", h["total"])
    if h["recent_fixes"]:
        f = h["recent_fixes"][0]
        kind = tr(lang, f.resolution_category.replace("_", " ")) if f.resolution_category else ""
        what = " ".join(x for x in (kind, f.resolution_note) if x)
        line += " " + (tr(lang, "Last fixed by {who}: {what}", who=f.resolved_by, what=what) if f.resolved_by
                       else tr(lang, "Last fixed: {what}", what=what))
    return line


def payload(inc: Incident, event: str, lang: str = "en") -> dict:
    """The webhook body. English for a program; `lang` when a template turns it into a chat message."""
    alerts = [{"id": o.id, "alertname": o.alertname, "status": o.status, "severity": o.severity,
               "labels": o.labels, "annotations": o.annotations,
               "started_at": o.started_at.isoformat() if o.started_at else None,
               "resolved_at": o.resolved_at.isoformat() if o.resolved_at else None}
              for o in inc.alerts]
    return {
        "version": "1",
        "event": event,
        "incident": {
            "id": inc.id, "number": inc.number, "title": inc.title, "severity": inc.severity,
            "status": inc.status, "url": _incident_url(inc), "group_labels": inc.group_labels,
            "opened_at": inc.opened_at.isoformat() if inc.opened_at else None,
            "acknowledged_by": inc.acked_by,
            "resolved_at": inc.resolved_at.isoformat() if inc.resolved_at else None,
            "history": _history_line(inc, lang),
            "reassigned": _reassigned_line(inc, lang) or None,
        },
        "alerts": alerts,
    }


def _verb(event: str, lang: str) -> str:
    v = {"triggered": "FIRING", "escalated": "STILL FIRING", "resolved": "RESOLVED", "test": "TEST"}.get(event)
    return tr(lang, v) if v else event.upper()


def _state(o, lang: str) -> str:
    return tr(lang, f"{'resolved' if o.resolved_at else o.status}##alert")


def _email(inc: Incident, event: str, lang: str = "en") -> tuple[str, str]:
    open_alerts = [o for o in inc.alerts if o.resolved_at is None]
    sev = f"[{inc.severity}] " if inc.severity else ""
    subject = f"[{_verb(event, lang)}] #{inc.number} {sev}{inc.title}"
    lines = [tr(lang, "Incident #{n}: {title}", n=inc.number, title=inc.title),
             tr(lang, "Status: {status}", status=tr(lang, f"{inc.status}##incident"))]
    if inc.acked_by:
        lines.append(tr(lang, "Acknowledged by {who}", who=inc.acked_by))
    url = _incident_url(inc)
    if url:
        lines += ["", tr(lang, "Open in Shorthop: {url}", url=url)]
    if inc.reassigned_at:
        lines += ["", _reassigned_line(inc, lang)]
    lines += ["", _history_line(inc, lang), "",
              tr(lang, "Alerts ({open} open of {total}):", open=len(open_alerts), total=len(inc.alerts))]
    for o in inc.alerts[:25]:
        summary = (o.annotations or {}).get("summary", "")
        lines.append(f"- [{_state(o, lang)}] {o.alertname}: {summary}")
        lines.append("    " + " ".join(f"{k}={v}" for k, v in sorted((o.labels or {}).items())
                                       if k != "alertname"))
        runbook = (o.annotations or {}).get("runbook_url")
        if runbook:
            lines.append("    " + tr(lang, "runbook: {url}", url=runbook))
    if len(inc.alerts) > 25:
        lines.append(tr(lang, "…and {n} more", n=len(inc.alerts) - 25))
    return subject[:250], "\n".join(lines)


# --- transports ------------------------------------------------------------------------

def send_email(to: str, subject: str, body: str, html: str | None = None,
               attachments: list[tuple[str, str, bytes]] = ()) -> None:
    """Plain text, or text with an HTML alternative (a message's `html`), plus attachments
    as (filename, content type, bytes)."""
    smtp = settings.smtp()  # the Settings page, falling back to the environment
    if not smtp.host or not smtp.sender:
        raise DeliveryError(text("email is not configured (Settings → Email: server and From address)"))
    msg = EmailMessage()
    msg["From"] = smtp.sender
    msg["To"] = to
    # OX Agent: Header Injection prevented — CR/LF stripped from the header value
    msg["Subject"] = subject.replace("\r", " ").replace("\n", " ")
    msg.set_content(body)
    if html:
        msg.add_alternative(html, subtype="html")
    for name, ctype, data in attachments:
        maintype, _, subtype = ctype.partition("/")
        msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=name)
    try:
        if smtp.port == 465:
            server = smtplib.SMTP_SSL(smtp.host, smtp.port, timeout=20)
        else:
            server = smtplib.SMTP(smtp.host, smtp.port, timeout=20)
            if smtp.starttls:
                server.starttls()
        with server:
            if smtp.user:
                server.login(smtp.user, smtp.password)
            server.send_message(msg)
    except (smtplib.SMTPException, OSError) as e:
        raise DeliveryError(text("SMTP: {kind}: {value}", kind=type(e).__name__, value=str(e)[:200])) from None


# --- webhook channels ------------------------------------------------------------------
#
# A webhook channel is a URL plus, optionally, a method, extra headers and a body template —
# that is what makes one channel type reach Slack, Telegram, Teams, Discord or Jira, each of
# which wants its own JSON shape. Without a template the body is Shorthop's own JSON
# (`payload()`), signed with the channel secret.
#
# The destination must be a PUBLIC address (webhook_destination_error): a channel is a URL
# the server fetches with headers of the author's choosing, so without the check anyone with
# config:write — or their leaked token — could make Shorthop call its own database, the
# cluster API or a cloud metadata endpoint. Hosts in WEBHOOK_PRIVATE_HOSTS (Settings) are
# exempt, for an internal chat server. Also: http(s) only, no redirects, a timeout.

WEBHOOK_METHODS = ("POST", "PUT", "PATCH")
WEBHOOK_EVENTS = ("triggered", "escalated", "resolved")
# Headers Shorthop owns; a channel may not override them (the signature would lie).
RESERVED_HEADERS = {"content-length", "host", "x-shorthop-signature", "x-shorthop-timestamp",
                    "x-shorthop-event"}
# {{name}} = a built-in variable (template_vars), or a label when no built-in has that name;
# {{labels.name}} / {{annotations.name}} = always that alert field. Label names follow the
# Prometheus rule ([A-Za-z_][A-Za-z0-9_]*).
_PLACEHOLDER = re.compile(
    r"\{\{\s*((?:labels|annotations)\.[A-Za-z_][A-Za-z0-9_]*|[A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


def webhook_url_ok(url: str) -> bool:
    parsed = urlparse(url or "")
    return parsed.scheme in ("http", "https") and bool(parsed.hostname)


def _resolve(host: str, port: int) -> list[str]:
    """Every address `host` resolves to. A seam: the tests replace it."""
    return [ai[4][0] for ai in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]


def _public(addr: str) -> bool:
    ip = ipaddress.ip_address(addr.split("%", 1)[0])
    if getattr(ip, "ipv4_mapped", None):
        ip = ip.ipv4_mapped
    # is_global is False for private, loopback, link-local (169.254.x — the cloud metadata
    # address), carrier-grade NAT, reserved and documentation ranges.
    return ip.is_global and not ip.is_multicast


def webhook_destination_error(url: str, what: str | None = None) -> str | None:
    """Why Shorthop will not call this URL, or None. Checked when a channel is saved AND
    before every send — DNS can change after the channel was saved. `what` names the URL.

    Known gap: the address checked here and the one `requests` connects to come from two
    lookups, so a DNS server answering differently the second time (rebinding) could slip
    through. Bounded by redirects being off; closing it means pinning the connection."""
    parsed = urlparse(url or "")
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or not host:
        return text("{what} is not an http(s) URL", what=what or text("the webhook URL"))
    if host in settings.webhook_private_hosts():
        return None
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        addrs = _resolve(host, port)
    except (OSError, ValueError, UnicodeError):
        return text("{host} does not resolve", host=host)
    if not addrs:
        return text("{host} does not resolve", host=host)
    if not all(_public(a) for a in addrs):
        return text("{host} points at a private or internal address — add it to "
                    "WEBHOOK_PRIVATE_HOSTS (Settings) if that is intended", host=host)
    return None


def redact_url(url: str) -> str:
    """What may be shown to anyone who can read channels or the delivery log. A Slack or
    Discord webhook URL and a Telegram bot URL ARE the credential, so only the origin shows."""
    parsed = urlparse(url or "")
    if not parsed.hostname:
        return ""
    return f"{parsed.scheme}://{parsed.netloc.rsplit('@', 1)[-1]}/…"


def template_vars(body: dict, lang: str = "en") -> dict[str, str]:
    """The placeholders a body template may use, derived from the Shorthop payload."""
    inc = body.get("incident") or {}
    alerts = body.get("alerts") or []
    event = body.get("event", "")
    verb = _verb(event, lang)
    first = (alerts[0].get("annotations") or {}) if alerts else {}
    open_n = sum(1 for a in alerts if not a.get("resolved_at"))
    title = inc.get("title") or (tr(lang, "Test from Shorthop channel {name}", name=body.get("channel"))
                                 if event == "test" else "")
    sev = inc.get("severity") or ""
    number = str(inc.get("number") or "")
    url = inc.get("url") or ""
    head = f"[{verb}] " + (f"#{number} " if number else "") + (f"[{sev}] " if sev else "") + title
    lines = []
    for a in alerts[:25]:
        summ = (a.get("annotations") or {}).get("summary", "")
        state = tr(lang, f"{'resolved' if a.get('resolved_at') else a.get('status')}##alert")
        lines.append(f"- [{state}] "
                     f"{a.get('alertname')}: {summ}".rstrip(": "))
    alerts_text = "\n".join(lines)
    text = "\n".join(x for x in [head, url, inc.get("reassigned") or "", inc.get("history") or "",
                                 alerts_text] if x)
    return {
        "event": event, "verb": verb, "number": number, "incident_id": inc.get("id") or "", "title": title, "severity": sev,
        "status": inc.get("status") or "", "url": url, "history": inc.get("history") or "",
        "summary": first.get("summary", ""), "description": first.get("description", ""),
        "alert_count": str(len(alerts)), "open_count": str(open_n),
        "acknowledged_by": inc.get("acknowledged_by") or "", "alerts_text": alerts_text,
        "reassigned": inc.get("reassigned") or "",
        "text": text, "headline": head,
        # AI triage (triage.md): the burst, one line per incident, primary first. Empty elsewhere.
        "burst_text": body.get("burst_text") or "",
        "incident_count": str(len(body.get("incidents") or [])) if body.get("incidents") else "1",
        "runbook_text": body.get("runbook_text") or "",
    }


TEMPLATE_VARIABLES = tuple(template_vars({"event": "test"}).keys())


def _alert_fields(body: dict) -> tuple[dict, dict]:
    """The labels and annotations a template reads: the incident's group labels, overlaid by
    the first still-open alert (else the first alert). That alert carries what label rules
    added, since rules run on every alert before routing."""
    alerts = body.get("alerts") or []
    first = next((a for a in alerts if not a.get("resolved_at")), alerts[0] if alerts else {})
    labels = {**((body.get("incident") or {}).get("group_labels") or {}), **(first.get("labels") or {})}
    return labels, dict(first.get("annotations") or {})


def render_template(template: str, body: dict, known_labels: set[str] | None = None,
                    lang: str = "en") -> bytes:
    """Substitute {{placeholders}} in a JSON template. Values are JSON-string-escaped, so a
    placeholder belongs INSIDE quotes: {"text": "{{text}}"}. The result must be valid JSON.

    `known_labels` = validating on save: a bare {{name}} that is neither a built-in nor in
    this set is refused, so a typo of a built-in fails then rather than sending a blank. At
    send time (None) a label or annotation an alert does not carry renders empty — alerts
    differ, and a page with an empty field beats a page that is never sent."""
    values = template_vars(body, lang)
    labels, annotations = _alert_fields(body)

    def sub(m):
        key = m.group(1)
        if key in values:
            v = values[key]
        elif key.startswith("labels."):
            v = labels.get(key[7:], "")
        elif key.startswith("annotations."):
            v = annotations.get(key[12:], "")
        elif known_labels is None or key in known_labels:
            v = labels.get(key, "")
        else:
            raise DeliveryError(text("unknown placeholder {{{{{key}}}}} — for an alert label use {{{{labels.{key}}}}}", key=key))
        return json.dumps(str(v))[1:-1]
    out = _PLACEHOLDER.sub(sub, template)
    try:
        json.loads(out)
    except ValueError as e:
        raise DeliveryError(text("the body template does not render to valid JSON ({why})", why=said(e))) from None
    return out.encode()


def template_language(ch: Channel) -> str:
    """A body template makes the message people read in Teams or Discord; without one, a program reads it."""
    return default() if (ch.config or {}).get("body_template") else "en"


def send_webhook(config: dict, body: dict, secret: str | None, lang: str = "en") -> None:
    template = config.get("body_template")
    raw = (render_template(template, body, lang=lang) if template
           else json.dumps(body, separators=(",", ":"), default=str).encode())
    post_webhook(config, raw, body.get("event", ""), secret)


def post_webhook(config: dict, raw: bytes, event: str, secret: str | None) -> None:
    """Send an already-built body to a webhook channel: the method, the channel's own headers,
    the signature. Shared by pages and messages (app/messages.py)."""
    url = str(config.get("url") or "")
    err = webhook_destination_error(url)
    if err:
        raise DeliveryError(err)
    method = str(config.get("method") or "POST").upper()
    if method not in WEBHOOK_METHODS:
        raise DeliveryError(text("unsupported method {method}", method=method))
    ts = str(int(time.time()))
    headers = {"Content-Type": "application/json", "User-Agent": "shorthop"}
    for k, v in (config.get("headers") or {}).items():
        if k.lower() not in RESERVED_HEADERS:
            headers[k] = v
    headers.update({"X-Shorthop-Event": event, "X-Shorthop-Timestamp": ts})
    if secret:
        # Signed over "<timestamp>.<body>" so a captured request cannot be replayed later
        # with a fresh timestamp.
        sig = hmac.new(secret.encode(), ts.encode() + b"." + raw, hashlib.sha256).hexdigest()
        headers["X-Shorthop-Signature"] = f"sha256={sig}"
    try:
        resp = requests.request(method, url, data=raw, headers=headers, timeout=WEBHOOK_TIMEOUT,
                                allow_redirects=False)
    except requests.RequestException as e:
        raise DeliveryError(text("could not reach the webhook ({kind})", kind=type(e).__name__)) from None
    if not 200 <= resp.status_code < 300:
        detail = (resp.text or "").strip().replace("\n", " ")[:200]
        raise DeliveryError(text("webhook answered HTTP {code}: {detail}", code=resp.status_code, detail=detail)
                            if detail else text("webhook answered HTTP {code}", code=resp.status_code))


def _alert_text(inc: Incident) -> str:
    """What the alert says about itself: the summary (or description) of the first alert still
    open — or of the first alert, once all are resolved. One line, whitespace collapsed."""
    alerts = list(inc.alerts)
    a = next((o for o in alerts if o.resolved_at is None), alerts[0] if alerts else None)
    if a is None:
        return ""
    ann = a.annotations or {}
    text = str(ann.get("summary") or ann.get("description") or "")
    return " ".join(text.split())


def push_text(inc: Incident, event: str, lang: str = "en", details: bool = True) -> tuple[str, str]:
    """The lock-screen title and body: what fired (or resolved) and what the alert says about
    it, so the page can be read without opening the app. Shared by the direct Expo path and the
    relay, so the two cannot word a page differently.

    ⚠️ Through the relay `details` is False: who resolved it, who fixed it last time and how,
    and who moved it here with what note, never leave the installation that way (shorthop.io/privacy says so).
    The app shows them."""
    title = tr(lang, {"triggered": "Firing: {what}", "escalated": "Still firing: {what}",
                      "resolved": "Resolved: {what}", "test": "Test: {what}"}.get(event, "{what}"),
               what=f"#{inc.number} {inc.title}")[:180]
    lead = _alert_text(inc)
    if event == "resolved":
        tail = (tr(lang, "All alerts resolved.") if not inc.resolved_by
                else tr(lang, "Resolved by {who}.", who=inc.resolved_by) if details else tr(lang, "Resolved."))
        parts = [lead, tail]
    else:
        open_n = sum(1 for o in inc.alerts if o.resolved_at is None)
        parts = [lead, (f"{inc.severity} · " if inc.severity else "")
                 + tn(lang, "{n} open alert.", "{n} open alerts.", open_n),
                 _reassigned_line(inc, lang, details), _history_line(inc, lang) if details else ""]
    body = " ".join(p for p in parts if p)
    return title, (body[:399] + "…" if len(body) > 400 else body)


def push_prefs(dev: Device) -> dict:
    """How this phone wants this Shorthop's pages (it is paired with several): sent by the app
    with its push token. Empty = as before."""
    return {k: v for k, v in (("label", dev.push_label), ("channel_id", dev.push_channel),
                              ("interruption", dev.push_interruption)) if v}


def send_push(db, device_id: str, inc: Incident, event: str) -> int | None:
    """Page one phone. Returns the relay's id for the push when its outcome can be asked for."""
    dev = db.get(Device, device_id)
    if dev is None or dev.revoked or not dev.push_token:
        raise PhoneUnreachable(text("that phone is unpaired or has no push token"))
    if relay.configured():
        return _send_push_via_relay(dev, inc, event)
    title, body = push_text(inc, event, for_user(dev.user))
    prefs = push_prefs(dev)
    if prefs.get("label"):
        title = f"{prefs['label']} · {title}"   # the lock screen says which Shorthop
    message = {
        "to": dev.push_token,
        "title": title,
        "body": body,
        # The app opens this incident when the notification is tapped, and its
        # Acknowledge action calls the API with the phone's own token.
        "data": {"incident_id": inc.id, "event": event},
        "sound": "default", "priority": "high", "channelId": prefs.get("channel_id") or "alerts",
    }
    if prefs.get("interruption"):
        message["interruptionLevel"] = prefs["interruption"]
        if prefs["interruption"] == "passive":
            del message["sound"]
    if (inst := relay.installation_id()) is not None:
        # Which server this page is from — the relay stamps it itself; direct, we do.
        message["data"]["installation"] = inst
    if event != "resolved":
        message["categoryId"] = "incident"  # the app's Acknowledge / Open actions
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if cfg.EXPO_ACCESS_TOKEN:
        headers["Authorization"] = f"Bearer {cfg.EXPO_ACCESS_TOKEN}"
    try:
        resp = requests.post(EXPO_PUSH_URL, json=message, headers=headers, timeout=WEBHOOK_TIMEOUT,
                             allow_redirects=False)
    except requests.RequestException as e:
        raise DeliveryError(text("could not reach Expo push ({kind})", kind=type(e).__name__)) from None
    if resp.status_code != 200:
        raise DeliveryError(text("Expo push answered HTTP {code}", code=resp.status_code))
    # ⚠️ Expo answers 200 even for a rejected message — the verdict is in the ticket.
    ticket = ((resp.json() or {}).get("data") or {})
    if isinstance(ticket, list):
        ticket = ticket[0] if ticket else {}
    if ticket.get("status") == "error":
        err = (ticket.get("details") or {}).get("error") or ticket.get("message") or "rejected"
        if err == "DeviceNotRegistered":
            dev.push_token = None  # the app was removed; stop trying this phone
            raise PhoneUnreachable(text("Expo push: {err}", err=err))
        raise DeliveryError(text("Expo push: {err}", err=err))
    return None


def _send_push_via_relay(dev: Device, inc: Incident, event: str) -> int | None:
    """Page a phone through the push relay. The relay gets the incident id, the event and —
    unless the admin turned it off — the lock-screen title and body (push_text). Never labels;
    the app fetches the full incident from this server on open.

    Every failure is a DeliveryError, so the outbox retries it with backoff and the Delivery
    log shows the reason. Changes to `dev` are committed with the notification's outcome."""
    relay.sync_device(dev)   # a phone paired while the relay was down registers on its first page
    if dev.relay_status == "signed_out":
        raise PhoneUnreachable(dev.relay_message or text("signed out of the push relay"))
    if dev.relay_status == "refused":
        raise PhoneUnreachable(text("push relay: {value}", value=dev.relay_message or text('this phone was refused')))
    if dev.relay_status != "registered":
        raise DeliveryError(text("push relay: {value}", value=dev.relay_message or text('this phone is not registered')))
    lang = for_user(dev.user)
    try:
        r = relay.push(dev.relay_device_id, inc.id, event,
                       push_text(inc, event, lang, details=False) if relay.send_content() else None, push_prefs(dev), lang)
    except relay.RelayError as e:
        raise DeliveryError(text("push relay: {why}", why=said(e))) from None
    if r.outcome == "ok":
        return r.delivery_id
    if r.outcome == "unregistered" or r.reason == "unregistered":
        # The app was removed from the phone; the relay has already freed the seat.
        relay.mark_signed_out(dev, "unregistered")
        raise PhoneUnreachable(text("Expo push: DeviceNotRegistered"))
    if r.outcome == "signed_out" and r.reason == "stale":
        relay.mark_signed_out(dev, "stale")
        raise PhoneUnreachable(dev.relay_message)
    if r.outcome == "signed_out":
        # The relay signed the phone out (e.g. not heard from for 60 days). Forget the
        # registration; the next attempt signs it in again.
        relay.forget(dev)
        raise DeliveryError(text("push relay: the phone was signed out ({value}); it is signed in again on the next attempt", value=r.reason or text('no reason given')))
    raise DeliveryError(text("push relay: {why}", why=f"{r.outcome}{': ' + r.error if r.error else ''}"))


def send_phone(db, n: Notification, inc: Incident) -> None:
    """Text or call a person, or a phone channel's number. Read now, so a corrected number is
    used at once."""
    if n.destination.startswith("channel:"):
        ch = db.get(Channel, n.destination.removeprefix("channel:"))
        if ch is None or ch.kind != "phone":
            raise PhoneUnreachable(text("the channel no longer exists"))
        number, lang = (ch.config or {}).get("number"), default()
    else:
        user = db.get(User, n.destination.removeprefix("user:"))
        if user is None or user.disabled:
            raise PhoneUnreachable(text("that person no longer has an account here"))
        number, lang = user.phone, for_user(user)
    if n.kind == "sms":
        hour = db.scalar(select(func.count()).select_from(Notification).where(
            Notification.kind == "sms", Notification.destination == n.destination,
            Notification.sent_at > now() - dt.timedelta(hours=1)))
        if hour >= cfg.PHONE_MAX_SMS_PER_HOUR:
            raise PhoneUnreachable(text("{hour} texts went there in the last hour already", hour=hour))
    title, body = push_text(inc, n.event, lang)
    if n.kind == "voice":
        body = _alert_text(inc)     # what a person half asleep can take in
    try:
        n.via = telephony.send(n.kind, number, title, body, _incident_url(inc), lang=lang)
    except telephony.PhoneError as e:
        raise (PhoneUnreachable if e.final else DeliveryError)(said(e)) from None


def _called_just_now(db, n: Notification) -> dt.datetime | None:
    """When this call may go, if the person was called too recently; else None."""
    last = db.scalar(select(func.max(Notification.sent_at)).where(
        Notification.kind == "voice", Notification.destination == n.destination))
    ready = aware(last) + dt.timedelta(seconds=cfg.PHONE_CALL_GAP_SECONDS) if last else None
    return ready if ready and ready > now() else None


# --- the loop ----------------------------------------------------------------------------

def _send(db, n: Notification) -> int | None:
    """Send one page. Returns the relay's delivery id for a push, when there is one."""
    inc = db.get(Incident, n.incident_id)
    if n.kind == "email":
        # A channel's address belongs to nobody in particular, even when somebody here has it.
        to = None if n.channel_id else db.scalar(select(User).where(func.lower(User.email) == n.destination.lower()))
        subject, body = _email(inc, n.event, for_user(to))
        send_email(n.destination, subject, body)
    elif n.kind == "webhook":
        ch = db.get(Channel, n.channel_id) if n.channel_id else None
        if ch is None:
            raise DeliveryError(text("the channel no longer exists"))
        lang = template_language(ch)
        send_webhook(ch.config or {}, payload(inc, n.event, lang), ch.secret, lang)
    elif n.kind == "push":
        return send_push(db, n.destination, inc, n.event)
    elif n.kind in ("sms", "voice"):
        send_phone(db, n, inc)
    elif n.kind == "slack":
        from . import slack
        try:
            slack.deliver(db, n, inc)
        except slack.SlackError as e:
            raise DeliveryError(text("Slack: {why}", why=said(e))) from None
    elif n.kind == "jira":
        from . import jira
        try:
            jira.deliver(db, n, inc)
        except jira.JiraError as e:
            raise DeliveryError(text("Jira: {why}", why=said(e))) from None
    else:
        raise DeliveryError(text("unknown kind {kind}", kind=n.kind))
    return None


def _event_not_wanted(db, n: Notification) -> bool:
    """A webhook channel may send only some events — a Jira channel that opens an issue
    wants `triggered`, not a second issue per escalation and a third on resolve."""
    if n.kind != "webhook" or not n.channel_id:
        return False
    ch = db.get(Channel, n.channel_id)
    events = (ch.config or {}).get("events") if ch else None
    return bool(events) and n.event in WEBHOOK_EVENTS and n.event not in events


def _silenced(db, n: Notification) -> str | None:
    """A silenced incident sends nothing — checked at SEND time, so a silence made after a
    page was queued (a delayed step, a resolved notice) still stops it. ☠️ Before this only
    the escalation step looked at silences: an incident silenced two minutes after it paged
    still announced "resolved" when it cleared. A page a person asked for by hand (add a
    responder: `triggered` with no step) is their decision and is sent regardless."""
    if n.event not in WEBHOOK_EVENTS or (n.event == "triggered" and n.step is None):
        return None
    inc = db.get(Incident, n.incident_id)
    if inc is None:
        return None
    t = now()
    silences = db.scalars(select(Silence).where(Silence.starts_at <= t, Silence.ends_at > t)).all()
    state = alert_ops.silence_state(inc.alerts, silences)
    if state is None:
        return None
    until = state["until"].strftime("%Y-%m-%d %H:%M UTC")
    return text("silenced until {until} by {who}", until=until, who=state["by"])


def _claim_pending(db, t: dt.datetime, skip: set[str]) -> Notification | None:
    """Lock ONE notification that is due, skipping any another replica is sending.

    ⚠️ The row lock is held while the page is SENT and released by the commit that records
    the outcome — so two replicas can never send the same page. If a replica dies mid-send
    the lock goes with its session and the page is sent again: at-least-once, which is the
    right failure for a pager (a duplicate page beats a lost one)."""
    return db.scalar(select(Notification).where(
        Notification.status == "pending", Notification.next_attempt_at <= t,
        Notification.id.not_in(skip or {""}))
        .order_by(Notification.created_at).limit(1).with_for_update(skip_locked=True))


def deliver_pending(limit: int = 50) -> int:
    """Send due notifications, one claimed row per transaction. Safe with several replicas.
    Returns how many rows were handled."""
    db = SessionLocal
    t = now()
    handled: set[str] = set()
    while len(handled) < limit:
        n = _claim_pending(db, t, handled)
        if n is None:
            db.rollback()
            break
        handled.add(n.id)
        try:
            unreached = _deliver_one(db, n)
            db.commit()
            if unreached:
                push_outcomes.push_failed(db, n.id)
        except Exception:  # noqa: BLE001 — never let one row stop the queue
            db.rollback()
            logger.exception("notification %s: could not record the outcome", n.id)
    return len(handled)


def _deliver_one(db, n: Notification) -> bool:
    """Try one page. True = it is not getting through, so (once committed) see whether the
    person can be reached another way; said once per page."""
    if n.until_ack and n.event in ("triggered", "escalated"):
        inc = db.get(Incident, n.incident_id)
        if inc is None or inc.status != "triggered":
            who = (inc.acked_by or inc.resolved_by) if inc else None
            n.status = "suppressed"
            state = {"acknowledged": text("acknowledged##incident"), "resolved": text("resolved##incident")}.get(
                inc.status if inc else "", text("gone##incident"))
            n.error = (text("{state} by {who} before this delayed page was due", state=state, who=who) if who
                       else text("{state} before this delayed page was due", state=state))
            return False
    if _event_not_wanted(db, n):
        n.status, n.error = "suppressed", text("the channel does not send '{event}' events", event=n.event)
        return False
    why = _silenced(db, n)
    if why:
        n.status, n.error = "suppressed", why
        SENT.labels(n.kind, "silenced").inc()
        return False
    if n.kind == "voice" and (wait := _called_just_now(db, n)):
        # It waits like any delayed page: whoever answers the first call may acknowledge.
        n.next_attempt_at, n.until_ack = wait, True
        return False
    n.attempts += 1
    try:
        delivery_id = _send(db, n)
        n.status, n.sent_at, n.error = "sent", now(), None
        push_outcomes.await_outcome(n, delivery_id)
        SENT.labels(n.kind, "sent").inc()
    except DeliveryError as e:
        n.error = str(e)
        if n.attempts >= cfg.DELIVERY_MAX_ATTEMPTS or isinstance(e, PhoneUnreachable):
            n.status = "failed"
            SENT.labels(n.kind, "failed").inc()
            logger.warning("notification %s failed for good: %s", n.id, e)
        else:
            n.next_attempt_at = now() + dt.timedelta(
                seconds=cfg.DELIVERY_RETRY_BASE_SECONDS * 2 ** (n.attempts - 1))
            SENT.labels(n.kind, "retry").inc()
    except Exception:  # noqa: BLE001
        logger.exception("notification %s: unexpected error", n.id)
        n.error = text("unexpected error — see Shorthop's logs")
        n.next_attempt_at = now() + dt.timedelta(seconds=cfg.DELIVERY_RETRY_BASE_SECONDS)
        if n.attempts >= cfg.DELIVERY_MAX_ATTEMPTS:
            n.status = "failed"
    # At the second failed try (retries go on beside it), or when it fails for good before that.
    tries = push_outcomes.TRIES_BEFORE_FALLBACK
    return n.status != "sent" and (n.attempts == tries or (n.status == "failed" and n.attempts < tries))
