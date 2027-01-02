"""The Slack app: incidents as live Slack messages you can act on.

What it does
  * A `slack` channel (or a person's "Slack" contact rule) posts ONE message per incident per
    conversation, and keeps it current: status, level, team, open alerts, the history line.
    Every change — from Slack, the web, the phone or MCP — redraws it, and says what happened
    in the message's thread ("Acknowledged by ann@…", "Escalated — step 2: …").
  * Buttons on it: Acknowledge · Resolve… · Level ▾ · Move team… · More ▾ (Escalate now,
    Add responder…, Silence… / End silence, Add note…, Open in Shorthop). A resolved one keeps
    "What fixed it?", "Add note" and Silence… (a flapping one). A silenced incident says until
    when and by whom.
  * A slash command, `/shorthop`: oncall, incidents, ack/resolve/level/escalate/silence/
    unsilence <#> (`snooze` still works as the old name for silence).

How it connects — SOCKET MODE
  Shorthop opens an OUTBOUND WebSocket to Slack with the app-level token (xapp-…); clicks and
  commands arrive on it. No public URL, which is the point: this Shorthop is LAN/NetBird
  only. Every replica connects (Slack allows ten connections per app and delivers each event
  to ONE of them), so a pod going away loses nothing. The Web API (posting, updating) uses
  the bot token (xoxb-…). Both are admin settings (Settings → Slack), write-only.

Who is acting
  ⚠️ A click is done AS the Shorthop user whose email is the clicker's Slack email (looked up
  once, then remembered in users.slack_user_id). Their role decides what they may do —
  exactly as in the web UI — and a Slack user from ANOTHER workspace (a Slack Connect channel)
  is refused even when the email matches, because that workspace vouches for its own emails,
  not ours. Every action is audited `incident.<verb>` with "via Slack".

Which language (M8): a DM in the person's own, a channel in the installation's. Forms and the answers
to a command are in the language of whoever clicked. The commands themselves are English, and so
are the reasons an action was refused (they come from the API).

Messages are changed by the DISPATCH loop, never by the request that changed the incident:
`touch()` marks the incident's messages dirty in the caller's transaction (so a rolled-back
action leaves Slack alone), and `refresh_dirty()` claims them with SKIP LOCKED — two
replicas never post the same thread reply twice.
"""
import datetime as dt
import json
import logging
import re
import threading
import time
import uuid

from prometheus_client import Counter, Gauge
from sqlalchemy import select

from . import alerts as alert_ops
from . import config as cfg
from . import i18n, incidents
from . import settings as st
from .audit import record
from .auth import find_user_by_email, role_scopes, scopes_allow
from .core import levels as lv
from .db import SessionLocal
from .i18n import said, text, Text, tn, tr
from .models import (
    Channel, EscalationPolicy, Incident, Notification, Schedule, SlackMessage, Team, User,
    aware, now,
)

logger = logging.getLogger(__name__)

ACTIONS = Counter("shorthop_slack_actions_total", "Slack button/modal/command actions, by outcome.",
                  ["action", "outcome"])
CONNECTED = Gauge("shorthop_slack_connected", "1 when this replica's Slack Socket Mode connection is up.")
CONNECTED.set(0)

TIMEOUT = 10
MAX_REFRESH_ATTEMPTS = 8
MAX_TEXT = 2900   # Slack's limit for a section's text is 3000


class SlackError(Exception):
    """Caller-safe: what Slack (or the lack of it) said."""


class NotAllowed(Exception):
    """Shown to the person who clicked, privately."""


# --- the Web API --------------------------------------------------------------------------

# Read methods take form/query parameters; the rest take a JSON body (blocks are nested).
_FORM_METHODS = {"auth.test", "users.info", "users.lookupByEmail", "conversations.list",
                 "conversations.info"}

_ERRORS = {
    "not_in_channel": text("the app is not in that channel — invite it (/invite @Shorthop), or for a "
                      "public channel give the app the chat:write.public scope"),
    "channel_not_found": text("that channel does not exist, or it is private and the app is not in it"),
    "invalid_auth": text("the bot token was refused — check Settings → Slack"),
    "not_authed": text("no bot token — check Settings → Slack"),
    "account_inactive": text("the bot token belongs to an app that was uninstalled"),
    "missing_scope": text("the Slack app is missing a scope — reinstall it from the manifest in Settings → Slack"),
    "users_not_found": text("no Slack user has that email"),
    "ratelimited": text("Slack rate-limited the app; it is retried"),
}


def api(method: str, **params) -> dict:
    """Call a Slack Web API method with the bot token. A seam: the tests replace it.
    Raises SlackError with a readable reason; the token never appears in it."""
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError, SlackClientError

    token = st.slack().bot_token
    if not token:
        raise SlackError(text("Slack is not set up (Settings → Slack: bot token)"))
    client = WebClient(token=token, timeout=TIMEOUT)
    try:
        if method in _FORM_METHODS:
            resp = client.api_call(method, http_verb="GET", params=params)
        else:
            resp = client.api_call(method, json=params)
    except (SlackApiError, SlackClientError, OSError) as e:
        raise _error(e) from None
    return dict(resp.data) if hasattr(resp, "data") else dict(resp)


def _error(e: Exception) -> SlackError:
    from slack_sdk.errors import SlackApiError

    if isinstance(e, SlackApiError):
        code = (e.response.get("error") if e.response is not None else "") or "error"
        needed = e.response.get("needed") if e.response is not None else None
        msg = _ERRORS.get(code, code)
        if code == "missing_scope" and needed:
            msg = text("{why} (needs {scope})", why=msg, scope=needed)
        return SlackError(msg)
    return SlackError(text("could not reach Slack ({kind})", kind=type(e).__name__))


def upload(conversation: str, thread_ts: str | None, files: list[tuple[str, bytes]]) -> None:
    """Upload files (name, bytes) into a conversation, in a thread when `thread_ts` is given —
    Slack's three-step external upload, done by the SDK. Needs the files:write scope. A seam:
    the tests replace it."""
    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError, SlackClientError

    token = st.slack().bot_token
    if not token:
        raise SlackError(text("Slack is not set up (Settings → Slack: bot token)"))
    client = WebClient(token=token, timeout=TIMEOUT)
    try:
        client.files_upload_v2(
            channel=conversation, thread_ts=thread_ts, request_file_info=False,
            file_uploads=[{"content": data, "filename": name, "title": name} for name, data in files])
    except (SlackApiError, SlackClientError, OSError) as e:
        raise _error(e) from None


# --- rendering ----------------------------------------------------------------------------

def _url(inc: Incident) -> str:
    return f"{cfg.PUBLIC_URL}/incidents/{inc.id}" if cfg.PUBLIC_URL else ""


def _esc(text: str) -> str:
    """Slack's mrkdwn needs only these three escaped; anything from an alert goes through it,
    so a label cannot become a link or an @channel."""
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _when(t: dt.datetime | None) -> str:
    if t is None:
        return ""
    ts = int(aware(t).timestamp())
    # Rendered in each reader's own time zone by Slack; the fallback is UTC.
    return f"<!date^{ts}^{{date_short_pretty}} {{time}}|{aware(t):%Y-%m-%d %H:%M} UTC>"


_STATUS = {"triggered": (":red_circle:", "Triggered"),
           "acknowledged": (":large_yellow_circle:", "Acknowledged"),
           "resolved": (":large_green_circle:", "Resolved")}


def _silence(inc: Incident) -> dict | None:
    """The incident's silence state (alerts.silence_state): until when and by whom."""
    return alert_ops.silence_state(inc.alerts, alert_ops.active_silences())


def _message_language(db, user_id: str | None) -> str:
    return i18n.for_user(db.get(User, user_id) if user_id else None)


def render(inc: Incident, lang: str = "en") -> tuple[str, list[dict]]:
    """(fallback text, blocks) for the incident message."""
    db = SessionLocal
    emoji, status = _STATUS.get(inc.status, (":white_circle:", inc.status))
    status = tr(lang, status)
    title = f"#{inc.number} {_esc(inc.title)}"
    url = _url(inc)
    head = f"{emoji} *<{url}|{title}>*" if url else f"{emoji} *{title}*"
    team = db.get(Team, inc.team_id) if inc.team_id else None
    open_alerts = [o for o in inc.alerts if o.resolved_at is None]

    facts = []
    if inc.level:
        level = f"*{_esc(inc.level)}*"
        facts.append(tr(lang, "{level} (set by hand)", level=level) if inc.level_manual else level)
    if inc.severity:
        facts.append(_esc(inc.severity))
    if inc.status == "acknowledged" and inc.acked_by:
        facts.append(tr(lang, "Acknowledged by {who}", who=_esc(inc.acked_by)))
    elif inc.status == "resolved" and inc.resolved_by:
        facts.append(tr(lang, "Resolved by {who}", who=_esc(inc.resolved_by)))
    else:
        facts.append(status)
    facts.append(tr(lang, "team {name}", name=_esc(team.name)) if team else tr(lang, "no team"))
    facts.append(tr(lang, "{open} of {total} alert(s) open", open=len(open_alerts), total=len(inc.alerts)))
    facts.append(tr(lang, "opened {when}", when=_when(inc.opened_at)))

    blocks: list[dict] = [
        {"type": "section", "text": {"type": "mrkdwn", "text": head[:MAX_TEXT]}},
        {"type": "context", "elements": [{"type": "mrkdwn", "text": " · ".join(facts)[:MAX_TEXT]}]},
    ]
    if inc.status == "triggered" and inc.next_step_at:
        blocks[1]["elements"].append({"type": "mrkdwn",
                                      "text": tr(lang, "next escalation {when}", when=_when(inc.next_step_at))})
    silenced = _silence(inc)
    if silenced:
        about = {"when": _when(silenced["until"]), "who": _esc(silenced["by"])}
        line = (tr(lang, "Silenced until {when} by {who} — nothing is sent and escalation is on hold", **about)
                if inc.resolved_at is None
                else tr(lang, "Silenced until {when} by {who} — if it flaps back, nobody is paged", **about))
        blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": line[:MAX_TEXT]}]})
    if inc.reassigned_at:
        who, rest = _esc(inc.reassigned_by), _esc((inc.reassign_note or "").removeprefix("from "))
        line = (tr(lang, "Moved by {who} from {rest}", who=who, rest=rest) if rest
                else tr(lang, "Moved by {who}", who=who))
        blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": line[:MAX_TEXT]}]})

    lines = []
    for o in (open_alerts or inc.alerts)[:5]:
        summ = (o.annotations or {}).get("summary") or (o.annotations or {}).get("description") or ""
        state = "" if o.resolved_at is None else f" _{tr(lang, '(resolved)##alert')}_"
        line = f"• *{_esc(o.alertname)}*{state}" + (f" — {_esc(summ)[:300]}" if summ else "")
        runbook = (o.annotations or {}).get("runbook_url")
        if runbook and re.match(r"^https?://", runbook):
            line += f" <{runbook}|{tr(lang, 'runbook')}>"
        lines.append(line)
    more = len(open_alerts or inc.alerts) - 5
    if more > 0:
        lines.append(tr(lang, "…and {n} more", n=more))
    if lines:
        blocks.append({"type": "section", "text": {"type": "mrkdwn", "text": "\n".join(lines)[:MAX_TEXT]}})

    from .delivery import _history_line  # the differentiator, on the message itself
    hist = _history_line(inc, lang)
    if hist:
        blocks.append({"type": "context", "elements": [{"type": "mrkdwn",
                       "text": ":books: " + _esc(hist)[:MAX_TEXT]}]})
    from . import runbooks   # how to fix it, as the team wrote it (triage.md P3)
    books = runbooks.for_signatures(o.signature for o in inc.alerts)
    for rb in list(books.values())[:3]:
        blocks.append({"type": "section", "text": {"type": "mrkdwn", "text": (
            f":blue_book: *{tr(lang, 'Runbook — {title}', title=_esc(rb.title))}*\n" + _esc(rb.body))[:MAX_TEXT]}})

    blocks.append(_actions(inc, lang))
    text = f"[{status}] #{inc.number} {inc.title}" + (f" ({inc.level})" if inc.level else "")
    return text[:300], blocks


def _option(text: str, value: str) -> dict:
    return {"text": {"type": "plain_text", "text": text[:75]}, "value": value[:150]}


def _actions(inc: Incident, lang: str) -> dict:
    iid = inc.id
    silenced = _silence(inc) is not None
    if inc.resolved_at is not None:
        elements = [
            {"type": "button", "action_id": "sh_resolve", "value": iid,
             "text": {"type": "plain_text", "text": tr(lang, "What fixed it?")}},
            {"type": "button", "action_id": "sh_note", "value": iid,
             "text": {"type": "plain_text", "text": tr(lang, "Add note")}},
            # Flapping: a resolved incident is silenced so the next flap pages nobody.
            {"type": "button", "action_id": "sh_unsilence" if silenced else "sh_silence", "value": iid,
             "text": {"type": "plain_text", "text": tr(lang, "End silence") if silenced else tr(lang, "Silence…")}},
        ]
        if _url(inc):
            elements.append({"type": "button", "action_id": "sh_open", "url": _url(inc),
                             "text": {"type": "plain_text", "text": tr(lang, "Open in Shorthop")}})
        return {"type": "actions", "block_id": f"sh:{iid}", "elements": elements}

    elements = []
    if inc.status == "triggered":
        elements.append({"type": "button", "action_id": "sh_ack", "value": iid, "style": "primary",
                         "text": {"type": "plain_text", "text": tr(lang, "Acknowledge")}})
    elements.append({"type": "button", "action_id": "sh_resolve", "value": iid,
                     "text": {"type": "plain_text", "text": tr(lang, "Resolve…")}})
    levels = st.incident_levels()
    opts = [_option(f"{x['name']} · {x['severity']}", f"{x['name']}|{iid}") for x in levels]
    sel = {"type": "static_select", "action_id": "sh_level", "options": opts,
           "placeholder": {"type": "plain_text", "text": tr(lang, "Level")}}
    current = next((o for o in opts if o["value"].split("|")[0] == inc.level), None)
    if current:
        sel["initial_option"] = current
    elements.append(sel)
    elements.append({"type": "button", "action_id": "sh_move", "value": iid,
                     "text": {"type": "plain_text", "text": tr(lang, "Move team…")}})
    more = []
    if inc.status == "triggered" and inc.next_step_at:
        more.append(_option(tr(lang, "Escalate now"), f"escalate|{iid}"))
    more += [_option(tr(lang, "Add responder…"), f"responder|{iid}"),
             _option(tr(lang, "End silence") if silenced else tr(lang, "Silence…"),
                     f"{'unsilence' if silenced else 'silence'}|{iid}"),
             _option(tr(lang, "Add note…"), f"note|{iid}")]
    if _url(inc):
        o = _option(tr(lang, "Open in Shorthop"), f"open|{iid}")
        o["url"] = _url(inc)
        more.append(o)
    elements.append({"type": "overflow", "action_id": "sh_more", "options": more[:5]})
    return {"type": "actions", "block_id": f"sh:{iid}", "elements": elements}


# --- marking messages for a redraw (called from incidents.py) -------------------------------

def touch(db, incident_id: str, reply: Text | str | None = None) -> None:
    """Mark the incident's Slack messages for a redraw, with `reply` for their threads.

    ⚠️ Locks the rows (FOR UPDATE): a refresh holding one is posting its pending replies, and
    without the lock this would append to the list it read before the refresh cleared it —
    re-posting replies already in the thread."""
    rows = db.scalars(select(SlackMessage).where(SlackMessage.incident_id == incident_id)
                      .with_for_update()).all()
    for r in rows:
        r.dirty, r.dirty_at = True, now()
        if reply:
            r.pending_replies = list(r.pending_replies or []) + [i18n.say(_message_language(db, r.user_id), reply)[:MAX_TEXT]]


# --- sending (the outbox calls this for kind=slack) ---------------------------------------

def _slack_user_id(db, user: User) -> str:
    if user.slack_user_id:
        return user.slack_user_id
    found = api("users.lookupByEmail", email=user.email)
    sid = (found.get("user") or {}).get("id")
    if not sid:
        raise SlackError(text("no Slack user has the email {email}", email=user.email))
    user.slack_user_id = sid
    return sid


def _conversation(db, n: Notification) -> tuple[str, str | None]:
    """(Slack conversation id, Shorthop user id for a DM)."""
    if n.destination.startswith("user:"):
        user = db.get(User, n.destination[5:])
        if user is None or user.disabled:
            raise SlackError(text("that person no longer exists or is disabled"))
        opened = api("conversations.open", users=_slack_user_id(db, user))
        conv = (opened.get("channel") or {}).get("id")
        if not conv:
            raise SlackError(text("Slack did not open a DM"))
        return conv, user.id
    ch = db.get(Channel, n.channel_id) if n.channel_id else None
    if ch is None:
        raise SlackError(text("the channel no longer exists"))
    conv = (ch.config or {}).get("channel_id")
    if not conv:
        raise SlackError(text("the channel has no Slack channel set"))
    return conv, None


_PAGED_AGAIN = {"triggered": ":bell: You are paged about this incident",
                "escalated": ":rotating_light: Still not acknowledged — you are paged again"}


def deliver(db, n: Notification, inc: Incident) -> None:
    conv, user_id = _conversation(db, n)
    lang = _message_language(db, user_id)
    if n.event == "test":
        api("chat.postMessage", channel=conv, text=tr(
            lang, ":wave: A test from Shorthop — this is where its incidents will appear.")
            + (" " + tr(lang, "Sent by {who}", who=n.target) if n.target else ""))
        return
    msg = db.scalar(select(SlackMessage).where(SlackMessage.incident_id == inc.id,
                                               SlackMessage.conversation == conv).with_for_update())
    text, blocks = render(inc, lang)
    if msg is None:
        posted = api("chat.postMessage", channel=conv, text=text, blocks=blocks,
                     unfurl_links=False, unfurl_media=False)
        db.add(SlackMessage(incident_id=inc.id, conversation=posted.get("channel") or conv,
                            ts=posted["ts"], channel_id=n.channel_id, user_id=user_id,
                            pending_replies=[], updated_at=now()))
        return
    api("chat.update", channel=conv, ts=msg.ts, text=text, blocks=blocks)
    msg.updated_at = now()
    if not msg.pending_replies:
        msg.dirty = False  # replies still queued: the redraw loop posts them
    if user_id and n.event in _PAGED_AGAIN:
        # A DM thread reply does not notify; broadcast it so the person is actually paged.
        api("chat.postMessage", channel=conv, thread_ts=msg.ts, reply_broadcast=True,
            text=tr(lang, _PAGED_AGAIN[n.event]))


def send_test(channel: Channel, actor: str) -> None:
    conv = (channel.config or {}).get("channel_id")
    if not conv:
        raise SlackError(text("the channel has no Slack channel set"))
    api("chat.postMessage", channel=conv,
        text=tr(i18n.default(), ":wave: A test from Shorthop channel *{name}*, sent by {who}. Incidents routed here "
                "will appear like this, with buttons to act on them.", name=_esc(channel.name), who=_esc(actor)))


# --- the redraw loop (dispatch loop, every replica) -------------------------------------------

def _claim_dirty(db, t: dt.datetime, skip: set[str]) -> SlackMessage | None:
    return db.scalar(select(SlackMessage).where(
        SlackMessage.dirty.is_(True), SlackMessage.dirty_at <= t,
        SlackMessage.id.not_in(skip or {""}))
        .order_by(SlackMessage.dirty_at).limit(1).with_for_update(skip_locked=True))


def refresh_dirty(limit: int = 30) -> int:
    """Post pending thread replies and redraw every message that is out of date. One claimed
    row per transaction. A failure backs off (30 s × 2ⁿ, ≤ 10 min) and keeps the replies not
    yet posted; after MAX_REFRESH_ATTEMPTS it stops with the error recorded."""
    if not st.slack().bot_token:
        return 0
    db = SessionLocal
    t = now()
    handled: set[str] = set()
    while len(handled) < limit:
        m = _claim_dirty(db, t, handled)
        if m is None:
            db.rollback()
            break
        handled.add(m.id)
        inc = db.get(Incident, m.incident_id)
        pending = list(m.pending_replies or [])
        try:
            while pending:
                api("chat.postMessage", channel=m.conversation, thread_ts=m.ts, text=pending[0])
                pending.pop(0)
            text, blocks = render(inc, _message_language(db, m.user_id))
            api("chat.update", channel=m.conversation, ts=m.ts, text=text, blocks=blocks)
            m.dirty, m.attempts, m.error, m.updated_at = False, 0, None, now()
        except SlackError as e:
            m.attempts += 1
            m.error = str(e)
            if m.attempts >= MAX_REFRESH_ATTEMPTS:
                m.dirty = False
                logger.warning("slack message %s: giving up: %s", m.id, e)
            else:
                m.dirty_at = now() + dt.timedelta(seconds=min(600, 30 * 2 ** (m.attempts - 1)))
        except Exception:  # noqa: BLE001 — one broken message must not stop the others
            logger.exception("slack message %s: unexpected error", m.id)
            m.attempts += 1
            m.dirty_at = now() + dt.timedelta(seconds=60)
        m.pending_replies = pending
        try:
            db.commit()
        except Exception:  # noqa: BLE001
            db.rollback()
            logger.exception("slack message %s: could not record the outcome", m.id)
    return len(handled)


# --- who clicked ------------------------------------------------------------------------------

_state_lock = threading.Lock()
_state: dict = {"client": None, "tokens": None, "team_id": None, "team": None, "bot_user": None,
                "error": None, "since": None}


def _installed_team() -> str | None:
    with _state_lock:
        if _state["team_id"]:
            return _state["team_id"]
    try:
        info = api("auth.test")
    except SlackError:
        return None
    with _state_lock:
        _state["team_id"], _state["team"] = info.get("team_id"), info.get("team")
        _state["bot_user"] = info.get("user")
    return info.get("team_id")


def identify(slack_user_id: str, slack_team_id: str | None = None) -> User:
    """The Shorthop user behind a Slack user, or NotAllowed with what to do about it."""
    db = SessionLocal
    if not slack_user_id or not re.fullmatch(r"[UW][A-Z0-9]{2,30}", slack_user_id):
        raise NotAllowed(text("Shorthop could not tell who you are in Slack"))
    team = _installed_team()
    if slack_team_id and team and slack_team_id != team:
        raise NotAllowed(text("you are in another Slack workspace — act on this in Shorthop instead"))
    u = db.scalar(select(User).where(User.slack_user_id == slack_user_id))
    if u is None:
        try:
            info = (api("users.info", user=slack_user_id).get("user") or {})
        except SlackError as e:
            raise NotAllowed(text("Shorthop could not look you up in Slack: {why}", why=said(e))) from None
        if team and info.get("team_id") and info["team_id"] != team:
            raise NotAllowed(text("you are in another Slack workspace — act on this in Shorthop instead"))
        if info.get("is_bot") or info.get("deleted"):
            raise NotAllowed(text("bots and deactivated users cannot act on incidents"))
        email = ((info.get("profile") or {}).get("email") or "").strip().lower()
        if not email:
            raise NotAllowed(text("Shorthop could not read your Slack email (the app needs the users:read.email scope — see Settings → Slack)"))
        u = find_user_by_email(email)
        if u is None:
            raise NotAllowed(text("{email} is not a Shorthop user — ask an admin to invite you (People → Invite), then try again", email=email))
        u.slack_user_id = slack_user_id
        db.commit()
    if u.disabled:
        raise NotAllowed(text("your Shorthop account is disabled"))
    return u


def _need(user: User, scope: str) -> None:
    if not scopes_allow(role_scopes(user.role), scope):
        raise NotAllowed(text("your Shorthop role ({role}) may not do that — it needs {scope}", role=user.role, scope=scope))


# --- interactivity -------------------------------------------------------------------------

def _say(user: User | None, e: Exception) -> str:
    """A refusal, in the language of whoever clicked; the installation's when we cannot tell who."""
    return i18n.say(i18n.for_user(user), said(e))


def _ephemeral(payload: dict, text: str) -> None:
    """Tell only the person who clicked. Best effort."""
    channel = ((payload.get("channel") or {}).get("id")
               or (payload.get("container") or {}).get("channel_id"))
    user = (payload.get("user") or {}).get("id")
    if not channel or not user:
        return
    try:
        api("chat.postEphemeral", channel=channel, user=user, text=text[:MAX_TEXT])
    except SlackError as e:
        logger.info("slack: could not tell %s privately: %s", user, e)


def _input(block_id: str, label: str, element: dict, optional: bool = False, hint: str = "") -> dict:
    b = {"type": "input", "block_id": block_id, "optional": optional,
         "label": {"type": "plain_text", "text": label}, "element": element}
    if hint:
        b["hint"] = {"type": "plain_text", "text": hint[:150]}
    return b


def _text(action_id: str, multiline: bool = False, initial: str = "", max_length: int = 2000) -> dict:
    e = {"type": "plain_text_input", "action_id": action_id, "multiline": multiline,
         "max_length": max_length}
    if initial:
        e["initial_value"] = initial
    return e


def _select(action_id: str, options: list[dict], placeholder: str, initial: str | None = None) -> dict:
    e = {"type": "static_select", "action_id": action_id, "options": options[:100],
         "placeholder": {"type": "plain_text", "text": placeholder}}
    init = next((o for o in options if o["value"] == initial), None) if initial else None
    if init:
        e["initial_option"] = init
    return e


def _modal(lang: str, callback_id: str, inc: Incident, title: str, submit: str, blocks: list[dict]) -> dict:
    return {"type": "modal", "callback_id": callback_id, "private_metadata": inc.id,
            "title": {"type": "plain_text", "text": title[:24]},
            "submit": {"type": "plain_text", "text": submit[:24]},
            "close": {"type": "plain_text", "text": tr(lang, "Cancel")},
            "blocks": [{"type": "context", "elements": [{"type": "mrkdwn",
                        "text": f"*#{inc.number}* {_esc(inc.title)}"[:MAX_TEXT]}]}] + blocks}


def _resolve_modal(inc: Incident, lang: str) -> dict:
    cats = [_option(tr(lang, c.replace("_", " ")), c) for c in alert_ops.RESOLUTION_CATEGORIES]
    done = inc.resolved_at is not None
    return _modal(lang, "sh_resolve", inc, tr(lang, "What fixed it?##title") if done else tr(lang, "Resolve incident"),
                  tr(lang, "Save") if done else tr(lang, "Resolve"), [
        _input("category", tr(lang, "What kind of fix"), _select("v", cats, tr(lang, "Choose…")), optional=True),
        _input("note", tr(lang, "What fixed it"), _text("v", multiline=True, max_length=4000), optional=True,
               hint=tr(lang, "The next person paged for this alert sees it. Worth two sentences.")),
    ])


def _move_modal(inc: Incident, lang: str) -> dict:
    db = SessionLocal
    teams = db.scalars(select(Team).order_by(Team.name)).all()
    policies = db.scalars(select(EscalationPolicy).order_by(EscalationPolicy.name)).all()
    team_names = {t.id: t.name for t in teams}
    page = _option(tr(lang, "Page the new team now (even if acknowledged)"), "page")
    return _modal(lang, "sh_move", inc, tr(lang, "Move to another team"), tr(lang, "Move"), [
        _input("team", tr(lang, "Team"), _select("v", [_option(t.name, t.id) for t in teams], tr(lang, "Choose a team"))),
        _input("policy", tr(lang, "Escalation policy"),
               _select("v", [_option(p.name + (f" ({team_names[p.team_id]})" if p.team_id in team_names else ""),
                                     p.id) for p in policies], tr(lang, "The team's own")), optional=True,
               hint=tr(lang, "Empty = the team's default policy, or its only one.")),
        _input("note", tr(lang, "Why"), _text("v", multiline=True), optional=True),
        _input("page", tr(lang, "Paging"), {"type": "checkboxes", "action_id": "v", "options": [page], "initial_options": [page]},
            optional=True),
    ])


def _responder_modal(inc: Incident, lang: str) -> dict:
    db = SessionLocal
    people = db.scalars(select(User).where(User.disabled.is_(False)).order_by(User.name, User.email)).all()
    schedules = db.scalars(select(Schedule).order_by(Schedule.name)).all()
    return _modal(lang, "sh_responder", inc, tr(lang, "Add a responder"), tr(lang, "Page them"), [
        _input("user", tr(lang, "A person"), _select("v", [_option(u.name or u.email, u.id) for u in people],
                                            tr(lang, "Choose someone")), optional=True),
        _input("schedule", tr(lang, "…or whoever is on call"),
               _select("v", [_option(s.name, s.id) for s in schedules], tr(lang, "Choose a schedule")),
               optional=True),
        _input("note", tr(lang, "Why (in the page)"), _text("v", multiline=True), optional=True),
    ])


_SILENCES = (30, 60, 120, 240, 480, 1440, 4320, 10080)     # minutes


def _span(lang: str, minutes: int) -> str:
    if minutes < 60:
        return tn(lang, "{n} minute", "{n} minutes", minutes)
    if minutes < 1440:
        return tn(lang, "{n} hour", "{n} hours", minutes // 60)
    if minutes < 10080:
        return tn(lang, "{n} day", "{n} days", minutes // 1440)
    return tn(lang, "{n} week", "{n} weeks", minutes // 10080)


def _silence_modal(inc: Incident, lang: str) -> dict:
    m = incidents.snooze_matchers(inc)
    shown = ", ".join(f"{x['name']}={x['value']}" for x in m) or tr(lang, "(nothing to silence on)")
    opts = [_option(_span(lang, m), str(m)) for m in _SILENCES if m <= cfg.MAX_SILENCE_DAYS * 1440]
    return _modal(lang, "sh_silence", inc, tr(lang, "Silence incident"), tr(lang, "Silence"), [
        _input("minutes", tr(lang, "For"), _select("v", opts, tr(lang, "How long"), initial="60")),
        _input("comment", tr(lang, "Why"), _text("v"), optional=True,
               hint=tr(lang, "The next person needs to know why this is quiet.")),
        {"type": "context", "elements": [{"type": "mrkdwn",
         "text": tr(lang, "Silences alerts matching `{labels}` — nothing is sent while it lasts, escalation "
                    "holds and resumes when the silence ends.", labels=_esc(shown)[:500])}]},
    ])


def _note_modal(inc: Incident, lang: str) -> dict:
    return _modal(lang, "sh_note", inc, tr(lang, "Add a note"), tr(lang, "Add"), [
        _input("note", tr(lang, "Note"), _text("v", multiline=True, max_length=2900),
               hint=tr(lang, "Goes on the incident's timeline in Shorthop and into this thread.")),
    ])


_MODALS = {"resolve": _resolve_modal, "move": _move_modal, "responder": _responder_modal,
           "silence": _silence_modal, "snooze": _silence_modal, "note": _note_modal}


def _open_modal(payload: dict, kind: str, inc: Incident, lang: str) -> None:
    api("views.open", trigger_id=payload.get("trigger_id"), view=_MODALS[kind](inc, lang))


def _who(payload: dict) -> User:
    user = payload.get("user") or {}
    return identify(user.get("id"), user.get("team_id") or (payload.get("team") or {}).get("id"))


def handle_block_action(payload: dict) -> None:
    """A click on an incident message. The socket ack has already been sent."""
    action = (payload.get("actions") or [{}])[0]
    aid = action.get("action_id", "")
    if aid == "sh_open":
        return  # a link button; Slack opens the URL
    if aid.startswith(PING_ACTION):
        _ping_chosen(payload, action.get("value") or "")
        return
    value = action.get("value") or (action.get("selected_option") or {}).get("value") or ""
    user = None
    try:
        if aid == "sh_level":
            level, _, iid = value.partition("|")
            verb = "level"
        elif aid == "sh_more":
            verb, _, iid = value.partition("|")
            if verb == "open":
                return
        else:
            verb, iid = aid.removeprefix("sh_"), value
        user = _who(payload)
        _need(user, "alerts:write")
        inc = incidents.get(iid)
        if verb == "snooze":
            verb = "silence"      # a message drawn before the rename
        if verb in ("resolve", "move", "responder", "silence", "note"):
            _open_modal(payload, verb, inc, i18n.for_user(user))          # trigger_id is good for 3 s: open first
            ACTIONS.labels(verb, "modal").inc()
            return
        if verb == "ack":
            incidents.acknowledge(iid, user.email)
        elif verb == "level":
            incidents.set_level(iid, user.email, level)
        elif verb == "escalate":
            incidents.escalate_now(iid, user.email)
        elif verb == "unsilence":
            incidents.unsilence(iid, user.email)
        else:
            return
        record(user.email, f"incident.{verb}", target=iid, detail="via Slack")
        ACTIONS.labels(verb, "ok").inc()
    except NotAllowed as e:
        ACTIONS.labels(aid, "refused").inc()
        _ephemeral(payload, f":no_entry: {_say(user, e)}")
    except (alert_ops.AlertError, LookupError) as e:
        ACTIONS.labels(aid, "error").inc()
        _ephemeral(payload, f":warning: {_say(user, e)}")
        if isinstance(e, alert_ops.AlertError):
            # The message may be stale (someone else acted first) — redraw it.
            try:
                touch(SessionLocal, iid)
                SessionLocal.commit()
            except Exception:  # noqa: BLE001
                SessionLocal.rollback()
    except SlackError as e:
        ACTIONS.labels(aid, "error").inc()
        _ephemeral(payload, f":warning: Slack: {_say(user, e)}")


def _value(state: dict, block: str):
    v = ((state.get(block) or {}).get("v") or {})
    if v.get("type") == "static_select":
        return (v.get("selected_option") or {}).get("value")
    if v.get("type") == "checkboxes":
        return [o.get("value") for o in v.get("selected_options") or []]
    return (v.get("value") or "").strip() or None


def handle_view_submission(payload: dict) -> dict | None:
    """A modal's Submit. Runs BEFORE the ack, because a refusal has to be the ack itself
    ({"response_action": "errors"}) for the modal to stay open and show it."""
    view = payload.get("view") or {}
    cb = view.get("callback_id", "")
    iid = view.get("private_metadata", "")
    state = (view.get("state") or {}).get("values") or {}
    verb = cb.removeprefix("sh_")
    if verb == "snooze":
        verb = "silence"          # a modal opened before the rename
    first_block = {"resolve": "note", "move": "team", "responder": "user", "silence": "comment",
                   "note": "note"}.get(verb, "note")

    def err(text: str, block: str = first_block) -> dict:
        ACTIONS.labels(verb, "error").inc()
        return {"response_action": "errors", "errors": {block: text[:150]}}
    user = None
    try:
        user = _who(payload)
        _need(user, "alerts:write")
        if verb == "resolve":
            incidents.resolve(iid, user.email, category=_value(state, "category"),
                              note=_value(state, "note"))
        elif verb == "move":
            incidents.reassign(iid, user.email, _value(state, "team"), _value(state, "policy"),
                               note=_value(state, "note"), page="page" in (_value(state, "page") or []))
        elif verb == "responder":
            uid, sid = _value(state, "user"), _value(state, "schedule")
            if bool(uid) == bool(sid):
                return err(tr(i18n.for_user(user), "Choose one person or one schedule"), "user")
            incidents.add_responder(iid, user.email, user_id=uid, schedule_id=sid,
                                    note=_value(state, "note"))
        elif verb == "silence":
            incidents.silence(iid, user.email, int(_value(state, "minutes") or 60),
                              comment=_value(state, "comment"))
        elif verb == "note":
            incidents.add_note(iid, user.email, _value(state, "note") or "")
        else:
            return None
        record(user.email, f"incident.{verb}", target=iid, detail="via Slack")
        ACTIONS.labels(verb, "ok").inc()
        return None
    except NotAllowed as e:
        return err(_say(user, e))
    except (alert_ops.AlertError, LookupError, ValueError) as e:
        return err(_say(user, e))
    except SlackError as e:
        return err(f"Slack: {_say(user, e)}")


# --- the slash command -----------------------------------------------------------------------

def help_text(lang: str) -> str:
    return "\n".join([
        tr(lang, "*{cmd}* — Shorthop in Slack", cmd=cfg.SLACK_COMMAND),
        tr(lang, "• `{cmd} oncall [schedule]` — who is on call now", cmd=cfg.SLACK_COMMAND),
        tr(lang, "• `{cmd} ping techops [P2] what you need` — open an incident for a team and page them now",
           cmd=cfg.SLACK_COMMAND),
        tr(lang, "• `{cmd} incidents` — open incidents", cmd=cfg.SLACK_COMMAND),
        tr(lang, "• `{cmd} show 42` — post incident #42 here, with its buttons", cmd=cfg.SLACK_COMMAND),
        tr(lang, "• `{cmd} ack 42` · `resolve 42 [what fixed it]` · `level 42 P1` · `escalate 42` · `silence 42 2h` "
           "(up to {days}d) · `unsilence 42` · `note 42 text`", cmd=cfg.SLACK_COMMAND, days=cfg.MAX_SILENCE_DAYS),
    ])


_DURATION = re.compile(r"^(\d{1,5})\s*(m|mins?|minutes?|h|hrs?|hours?|d|days?|w|weeks?)?$", re.I)
_UNIT_MINUTES = {"m": 1, "h": 60, "d": 1440, "w": 10080}


def _minutes(text: str) -> int | None:
    """`30m`, `2h` (the default unit), `3d`, `1w` → minutes; None if it is not a duration."""
    m = _DURATION.match(text.strip())
    if not m:
        return None
    return int(m.group(1)) * _UNIT_MINUTES[(m.group(2) or "h")[0].lower()]


def _by_number(text: str) -> Incident:
    n = text.lstrip("#")
    if not n.isdigit():
        raise alert_ops.AlertError(i18n.text("give the incident number, e.g. 42"))
    inc = SessionLocal.scalar(select(Incident).where(Incident.number == int(n)))
    if inc is None:
        raise LookupError(i18n.text("no incident #{n}", n=n))
    return inc


def _oncall(arg: str, lang: str) -> str:
    from . import schedules
    rows = SessionLocal.scalars(select(Schedule).order_by(Schedule.name)).all()
    if arg:
        rows = [s for s in rows if arg.lower() in s.name.lower()]
    if not rows:
        return tr(lang, "No schedule matches.") if arg else tr(lang, "No schedules yet.")
    out = []
    t = now()
    for s in rows[:20]:
        uid = schedules.on_call_now(s, t)["user_id"]
        u = SessionLocal.get(User, uid) if uid else None
        who = (f"<@{u.slack_user_id}>" if u and u.slack_user_id else _esc(u.name or u.email)) if u \
            else f":warning: *{tr(lang, 'nobody')}*"
        until = schedules.next_change(s, t)
        out.append(tr(lang, "• *{schedule}*: {who} until {when}", schedule=_esc(s.name), who=who, when=_when(until))
                   if until else tr(lang, "• *{schedule}*: {who}", schedule=_esc(s.name), who=who))
    return "\n".join(out)


def _incident_list(lang: str) -> str:
    rows = SessionLocal.scalars(select(Incident).where(Incident.resolved_at.is_(None))
                                .order_by(Incident.opened_at.desc()).limit(15)).all()
    if not rows:
        return tr(lang, ":large_green_circle: No open incidents.")
    lines = []
    for i in rows:
        emoji = _STATUS.get(i.status, (":white_circle:", ""))[0]
        url = _url(i)
        name = f"#{i.number} {_esc(i.title)}"
        lines.append(f"{emoji} " + (f"<{url}|{name}>" if url else name)
                     + (f" · *{_esc(i.level)}*" if i.level else "")
                     + (" · " + tr(lang, "acked by {who}", who=_esc(i.acked_by)) if i.acked_by else ""))
    return "\n".join(lines)


def _teams_line(lang: str) -> str:
    teams = SessionLocal.scalars(select(Team).order_by(Team.slug)).all()
    return ", ".join(f"`{t.slug}`" for t in teams) or tr(lang, "(no teams yet)")


def _post_live(inc: Incident, channel: str | None) -> bool:
    """Post the incident's live message into `channel` (the one the command came from), so
    the conversation about it happens where it was asked for. False when Slack refused."""
    if not channel:
        return False
    if SessionLocal.scalar(select(SlackMessage).where(SlackMessage.incident_id == inc.id,
                                                      SlackMessage.conversation == channel)):
        return True
    t, blocks = render(inc, i18n.default())
    try:
        posted = api("chat.postMessage", channel=channel, text=t, blocks=blocks, unfurl_links=False)
    except SlackError as e:
        logger.info("slack: could not post #%s into %s: %s", inc.number, channel, e)
        return False
    SessionLocal.add(SlackMessage(incident_id=inc.id, conversation=posted.get("channel") or channel,
                                  ts=posted["ts"], pending_replies=[], updated_at=now()))
    SessionLocal.commit()
    return True


def _ping(user: User, args: list[str], payload: dict) -> dict:
    """`ping <team> [level] <what you need>` — a new incident for that team, paged now."""
    def reply(t: str) -> dict:
        return {"response_type": "ephemeral", "text": t[:MAX_TEXT]}
    lang = i18n.for_user(user)
    _need(user, "alerts:write")
    if not args:
        return reply(tr(lang, "Which team? `{cmd} ping <team> [level] what you need` — teams: {teams}",
                        cmd=cfg.SLACK_COMMAND, teams=_teams_line(lang)))
    team = incidents.find_team(args[0])
    if team is None:
        return reply(tr(lang, "No team `{name}` — teams: {teams}", name=_esc(args[0]), teams=_teams_line(lang)))
    rest = args[1:]
    level = rest[0] if rest and lv.find(st.incident_levels(), rest[0]) else None
    if level:
        rest = rest[1:]
    message = " ".join(rest).strip()
    if not message:
        return reply(tr(lang, "Say what you need: `{cmd} ping {team} the database is down`",
                        cmd=cfg.SLACK_COMMAND, team=team.slug))
    channel = payload.get("channel_id")
    where = f"Slack #{payload['channel_name']}" if payload.get("channel_name") else "Slack"
    try:
        return reply(_page_team(user, team, message, level, None, where, channel))
    except alert_ops.PolicyChoice as e:
        return _ask_policy(team, message, level, e.policies, lang)


def _page_team(user: User, team: Team, message: str, level: str | None, policy_id: str | None,
               where: str, channel: str | None, request: str | None = None) -> str:
    """Page the team; returns what to tell the person who asked."""
    started, lang = now(), i18n.for_user(user)
    inc = incidents.page_team(team.id, user.email, message, level=level, policy_id=policy_id,
                              via=where, request=request)
    url = _url(inc)
    name = f"#{inc.number}"
    link = f"<{url}|{name}>" if url else name
    if aware(inc.opened_at) < started:
        # The same request again (a second click). Never say "paging now" when nobody is.
        return tr(lang, "You already asked: incident {link} is {status}. Nobody was paged again — send a new "
                  "`{cmd} ping` if you need them again.", link=link, cmd=cfg.SLACK_COMMAND,
                  status=tr(lang, f"{inc.status}##incident"))
    record(user.email, "incident.ping", target=inc.id, detail=f"{team.slug}: {message[:200]} (via Slack)")
    ACTIONS.labels("cmd_ping", "ok").inc()
    posted = _post_live(inc, channel)
    return (tr(lang, ":sos: Paging *{team}* now ({level}) — incident {link}.", team=_esc(team.name),
               level=inc.level, link=link)
            + ("" if posted else " " + tr(lang, "(Could not post it in this channel — invite the app here to "
                                                "follow it in the channel.)")))


PING_ACTION = "sh_ping:"     # + the policy's id: Slack wants every button's action_id unique
_MAX_VALUE = 2000            # Slack's limit for a button's value
_MAX_CHOICES = 25            # … and for the buttons in one row


def _ask_policy(team: Team, message: str, level: str | None, policies: list, lang: str) -> dict:
    """The team has several policies and no default: one button for each. The whole request
    travels in the button, so nothing is stored until somebody is really paged."""
    request = uuid.uuid4().hex[:12]

    def value(policy_id: str) -> str:
        # A very long message is cut to fit: help half described beats help refused.
        text = message
        while True:
            v = json.dumps({"t": team.id, "p": policy_id, "l": level, "r": request, "m": text},
                           ensure_ascii=False)
            if len(v) <= _MAX_VALUE:
                return v
            text = text[:-100]

    ask = tr(lang, "*Nobody is paged yet.* Which of {team}'s policies should page them?", team=_esc(team.name))
    return {"response_type": "ephemeral", "text": ask, "blocks": [
        {"type": "section", "text": {"type": "mrkdwn", "text": ask}},
        {"type": "actions", "elements": [
            {"type": "button", "action_id": PING_ACTION + p.id, "value": value(p.id),
             "text": {"type": "plain_text", "text": p.name[:75]}} for p in policies[:_MAX_CHOICES]]},
        {"type": "context", "elements": [{"type": "mrkdwn", "text":
            tr(lang, "Make one of them the team's default (Shorthop → Escalation) and this is not asked again.")}]},
    ]}


def respond(url: str, text: str) -> bool:
    """Replace the message that was clicked, through Slack's one-time address for it. Works in
    a channel the app was never invited to, where chat.postEphemeral is refused. A seam: the
    tests replace it."""
    from slack_sdk.webhook import WebhookClient

    if not url.startswith("https://hooks.slack.com/"):
        return False
    try:
        return WebhookClient(url, timeout=10).send(
            text=text[:MAX_TEXT], response_type="ephemeral", replace_original=True).status_code == 200
    except Exception as e:  # noqa: BLE001
        # OX Agent: [python-sensitive-data-protection] logs only the error's kind: the one-time URL lets anyone who has it post
        logger.info("slack: could not answer a click: %s", type(e).__name__)
        return False


def _ping_chosen(payload: dict, value: str) -> None:
    """A click on one of _ask_policy's buttons."""
    def answer(text: str) -> None:
        if not respond(payload.get("response_url") or "", text):
            _ephemeral(payload, text)
    user = None
    try:
        user = _who(payload)
        _need(user, "alerts:write")
        ask = json.loads(value)
        team = SessionLocal.get(Team, ask["t"])
        if team is None:
            raise LookupError(text("that team does not exist any more"))
        channel = payload.get("channel") or {}
        where = f"Slack #{channel['name']}" if channel.get("name") else "Slack"
        answer(_page_team(user, team, ask["m"], ask["l"], ask["p"], where,
                                       channel.get("id"), request=ask["r"]))
    except NotAllowed as e:
        ACTIONS.labels("cmd_ping", "refused").inc()
        answer(f":no_entry: {_say(user, e)}")
    except (alert_ops.AlertError, LookupError) as e:
        ACTIONS.labels("cmd_ping", "error").inc()
        answer(f":warning: {_say(user, e)}")
    except SlackError as e:
        ACTIONS.labels("cmd_ping", "error").inc()
        answer(f":warning: Slack: {_say(user, e)}")


def handle_command(payload: dict) -> dict:
    """`/shorthop …` — answered privately (ephemeral), except `show`, which posts the
    incident's live message into the channel."""
    text = (payload.get("text") or "").strip()
    parts = text.split()
    sub = parts[0].lower() if parts else "help"
    rest = parts[1:]
    lang = i18n.default()       # until we know who is asking

    def reply(t: str) -> dict:
        return {"response_type": "ephemeral", "text": t[:MAX_TEXT]}
    user = None
    try:
        if sub in ("help", "?"):
            known = SessionLocal.scalar(select(User).where(User.slack_user_id == (payload.get("user_id") or "")))
            return reply(help_text(i18n.for_user(known)))
        user = identify(payload.get("user_id"), payload.get("team_id"))
        lang = i18n.for_user(user)
        if sub in ("oncall", "on-call", "who"):
            _need(user, "oncall:read")
            return reply(_oncall(" ".join(rest), lang))
        if sub in ("incidents", "open", "list"):
            _need(user, "alerts:read")
            return reply(_incident_list(lang))
        if sub in ("ping", "page", "help-me", "sos"):
            return _ping(user, rest, payload)
        if not rest:
            return reply(help_text(lang))
        inc = _by_number(rest[0])
        if sub == "show":
            _need(user, "alerts:read")
            channel = payload.get("channel_id")
            existing = SessionLocal.scalar(select(SlackMessage).where(
                SlackMessage.incident_id == inc.id, SlackMessage.conversation == channel))
            if existing:
                touch(SessionLocal, inc.id)
                SessionLocal.commit()
                return reply(tr(lang, "#{n} is already in this channel — it was redrawn.", n=inc.number))
            t, blocks = render(inc, i18n.default())
            posted = api("chat.postMessage", channel=channel, text=t, blocks=blocks,
                         unfurl_links=False)
            SessionLocal.add(SlackMessage(incident_id=inc.id, conversation=posted.get("channel") or channel,
                                          ts=posted["ts"], pending_replies=[], updated_at=now()))
            SessionLocal.commit()
            return {"response_type": "ephemeral", "text": tr(lang, "Posted.")}
        _need(user, "alerts:write")
        if sub in ("ack", "acknowledge"):
            incidents.acknowledge(inc.id, user.email)
            done = tr(lang, "#{n} acknowledged.", n=inc.number)
        elif sub == "resolve":
            note = " ".join(rest[1:]) or None
            incidents.resolve(inc.id, user.email, note=note)
            done = tr(lang, "#{n} resolved.", n=inc.number)
        elif sub == "level":
            if len(rest) < 2:
                return reply(tr(lang, "Which level? {levels}",
                                levels=", ".join(x["name"] for x in st.incident_levels())))
            incidents.set_level(inc.id, user.email, rest[1])
            done = tr(lang, "#{n} set to {level}.", n=inc.number, level=rest[1])
        elif sub == "escalate":
            incidents.escalate_now(inc.id, user.email)
            done = tr(lang, "#{n} escalated — the next step runs now.", n=inc.number)
        elif sub in ("silence", "snooze", "mute"):
            minutes = _minutes(rest[1] if len(rest) > 1 else "1h")
            if not minutes:
                return reply(tr(lang, "For how long? e.g. `{verb} 42 30m`, `{verb} 42 2h` or `{verb} 42 3d`", verb=sub))
            incidents.silence(inc.id, user.email, minutes, comment=" ".join(rest[2:]) or None)
            done = tr(lang, "#{n} silenced for {span}.", n=inc.number, span=alert_ops.span_text(minutes))
            sub = "silence"
        elif sub in ("unsilence", "unmute"):
            incidents.unsilence(inc.id, user.email)
            done = tr(lang, "#{n} no longer silenced — escalation picks up where it was.", n=inc.number)
            sub = "unsilence"
        elif sub == "note":
            incidents.add_note(inc.id, user.email, " ".join(rest[1:]))
            done = tr(lang, "#{n} noted.", n=inc.number)
        else:
            return reply(help_text(lang))
        record(user.email, f"incident.{sub}", target=inc.id, detail="via Slack command")
        ACTIONS.labels(f"cmd_{sub}", "ok").inc()
        return reply(done)
    except NotAllowed as e:
        ACTIONS.labels(f"cmd_{sub}", "refused").inc()
        return reply(f":no_entry: {_say(user, e)}")
    except (alert_ops.AlertError, LookupError) as e:
        ACTIONS.labels(f"cmd_{sub}", "error").inc()
        return reply(f":warning: {_say(user, e)}")
    except SlackError as e:
        return reply(f":warning: Slack: {_say(user, e)}")


# --- Socket Mode ------------------------------------------------------------------------------

def handle_request(req_type: str, payload: dict) -> dict | None:
    """One Socket Mode envelope → the payload to ack with (or None). The DB session is the
    thread's own and is removed afterwards — these run on the socket client's thread pool."""
    try:
        if req_type == "slash_commands":
            return handle_command(payload)
        if req_type == "interactive":
            kind = payload.get("type")
            if kind == "view_submission":
                return handle_view_submission(payload)
        return None
    finally:
        SessionLocal.remove()


def _listener(client, req) -> None:
    from slack_sdk.socket_mode.response import SocketModeResponse

    payload = req.payload or {}
    if req.type == "interactive" and payload.get("type") == "block_actions":
        # Ack at once (Slack wants it within 3 s), then work: opening a modal, a DB write.
        client.send_socket_mode_response(SocketModeResponse(envelope_id=req.envelope_id))
        try:
            handle_block_action(payload)
        except Exception:  # noqa: BLE001
            logger.exception("slack: block action failed")
        finally:
            SessionLocal.remove()
        return
    try:
        body = handle_request(req.type, payload)
    except Exception:  # noqa: BLE001
        logger.exception("slack: %s failed", req.type)
        body = ({"response_type": "ephemeral", "text": ":warning: Shorthop failed to do that — "
                 "see its logs"} if req.type == "slash_commands" else None)
    client.send_socket_mode_response(SocketModeResponse(envelope_id=req.envelope_id, payload=body))


def _stop() -> None:
    with _state_lock:
        client, _state["client"], _state["tokens"] = _state["client"], None, None
        _state["team_id"] = _state["team"] = _state["bot_user"] = None
    if client is not None:
        try:
            client.close()
        except Exception:  # noqa: BLE001
            logger.exception("slack: closing the socket failed")
    CONNECTED.set(0)


def _start(bot: str, app_token: str) -> None:
    from slack_sdk import WebClient
    from slack_sdk.socket_mode import SocketModeClient

    try:
        info = WebClient(token=bot, timeout=TIMEOUT).auth_test()
        client = SocketModeClient(app_token=app_token, web_client=WebClient(token=bot, timeout=TIMEOUT))
        client.socket_mode_request_listeners.append(_listener)
        client.connect()
    except Exception as e:  # noqa: BLE001 — never let a bad token stop the reconcile loop
        msg = getattr(getattr(e, "response", None), "get", lambda *_: None)("error") or type(e).__name__
        with _state_lock:
            _state.update(client=None, tokens=(bot, app_token), error=_ERRORS.get(msg, str(msg)),
                          since=now())
        CONNECTED.set(0)
        logger.warning("slack: could not connect: %s", msg)
        return
    with _state_lock:
        _state.update(client=client, tokens=(bot, app_token), team_id=info.get("team_id"),
                      team=info.get("team"), bot_user=info.get("user"), error=None, since=now())
    CONNECTED.set(1)
    logger.info("slack: connected to %s as %s (Socket Mode)", info.get("team"), info.get("user"))


def reconcile() -> None:
    """Connect, reconnect or disconnect to match the current settings."""
    s = st.slack()
    SessionLocal.remove()
    tokens = (s.bot_token, s.app_token) if s.configured else None
    with _state_lock:
        current, client = _state["tokens"], _state["client"]
    if tokens is None:
        if current is not None:
            _stop()
            with _state_lock:
                _state["error"] = None
        return
    if tokens != current:
        _stop()
        _start(*tokens)
        return
    if client is not None and not client.is_connected():
        CONNECTED.set(0)   # the client reconnects by itself; the gauge says it is down meanwhile
    elif client is not None:
        CONNECTED.set(1)
    elif client is None and current is not None:
        # The last attempt failed; try again on the next pass (a minute of back-off is fine).
        with _state_lock:
            since = _state["since"]
        if since is None or (now() - aware(since)).total_seconds() >= 60:
            _start(*tokens)


def status() -> dict:
    """What THIS replica sees — for the Settings page."""
    s = st.slack()
    with _state_lock:
        client = _state["client"]
        out = {"configured": s.configured, "connected": bool(client and client.is_connected()),
               "team": _state["team"], "team_id": _state["team_id"], "bot_user": _state["bot_user"],
               "error": i18n.say(i18n.of_reader(), _state["error"]),
               "since": aware(_state["since"]).isoformat() if _state["since"] else None,
               "command": cfg.SLACK_COMMAND}
    return out


_started = False


def start() -> None:
    global _started
    if _started:
        return
    _started = True

    def loop():
        while True:
            try:
                reconcile()
            except Exception:  # noqa: BLE001
                logger.exception("slack: reconcile failed")
            time.sleep(cfg.SLACK_RECONCILE_SECONDS)
    threading.Thread(target=loop, name="slack", daemon=True).start()


# --- the app manifest --------------------------------------------------------------------------

def manifest(name: str = "Shorthop") -> dict:
    """Paste into api.slack.com/apps → Create New App → From a manifest. Socket Mode, so no
    URLs. Scopes: post and update messages (and in public channels without being invited),
    DM people, read users' emails to know who clicked, list channels for the picker, upload a
    message's attachments (files:write, M6)."""
    return {
        "display_information": {"name": name, "description": "Alerts and on-call — act on incidents from Slack",
                                "background_color": "#0f172a"},
        "features": {
            "bot_user": {"display_name": name.lower(), "always_online": True},
            "slash_commands": [{"command": cfg.SLACK_COMMAND, "description": "Incidents and on-call",
                                "usage_hint": "ping techops <what you need> | oncall | incidents | ack 42", "should_escape": False}],
        },
        "oauth_config": {"scopes": {"bot": [
            "chat:write", "chat:write.public", "commands", "im:write", "users:read",
            "users:read.email", "channels:read", "groups:read", "files:write"]}},
        "settings": {"interactivity": {"is_enabled": True}, "org_deploy_enabled": False,
                     "socket_mode_enabled": True, "token_rotation_enabled": False},
    }


def list_channels() -> list[dict]:
    """Public and private channels the app can see, for the channel picker (≤ 1000)."""
    out, cursor = [], None
    for _ in range(5):
        params = {"types": "public_channel,private_channel", "exclude_archived": "true", "limit": 200}
        if cursor:
            params["cursor"] = cursor
        r = api("conversations.list", **params)
        out += [{"id": c["id"], "name": c.get("name", ""), "private": bool(c.get("is_private")),
                 "member": bool(c.get("is_member"))} for c in r.get("channels") or []]
        cursor = (r.get("response_metadata") or {}).get("next_cursor")
        if not cursor:
            break
    return sorted(out, key=lambda c: c["name"])
