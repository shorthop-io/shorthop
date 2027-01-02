"""Texting and calling people: the way to page somebody that needs no app, no push relay and no
Google / Apple. Each Shorthop uses its OWN accounts at providers and talks to them directly.

An admin names any number of providers (Channels → Texts and calls; table `phone_providers`) and
puts them in order. `send()` tries the first that can text (or call); when that one fails, the next.

A provider kind is one small class: its FIELDS (the form and its checks are made from them), what
it NEEDS to text and to call, and how it does each. Adding one = the class and its line in KINDS.

⚠️ They differ in one thing people notice: 46elks cannot speak text (checked 2026-12-27), so its
call rings and plays a sound, and a text says what happened. The others read the incident aloud.

⚠️ A provider that took the request but whose answer was lost counts as failed, so the next one
sends the same page. Twice beats never.

The outcome recorded is "the provider took it". Whether the text arrived or anybody answered is
not asked: escalation goes on until somebody acknowledges, which is the answer that matters.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import time
import unicodedata
import uuid
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

import jwt
import phonenumbers
import requests
from sqlalchemy import select

from . import config as cfg
from . import i18n
from .db import SessionLocal
from .models import PhoneProvider
from .i18n import said, text

logger = logging.getLogger(__name__)

TIMEOUT = (5, 10)           # connect, answer: a dead provider must not hold up the next one
RING_SECONDS = 40           # before voicemail picks up, mostly
SMS_MAX = 300               # two parts of plain text; every part is paid for
SPOKEN_MAX = 500
MAX_PROVIDERS = 10
# Four seconds of rising tones, twice: something to hear when 46elks calls and no sound is set.
TONES = "sound/dtmf/" + "1P1P5P5P9P9PPP" * 2

E164 = re.compile(r"^\+[1-9][0-9]{7,14}$")
# What a phone shows as the sender instead of a number. Many countries, not the US.
TEXT_SENDER = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,10}$")
# Any of these turns a whole text into 70-character parts instead of 160.
_PLAIN = str.maketrans({"—": "-", "–": "-", "…": "...", "·": "-", "’": "'", "‘": "'", "“": '"',
                        "”": '"', "\u00a0": " ", "\u202f": " ", "→": ">"})
# GSM 03.38, basic and extension table: a text of only these is sent 160 characters to a part.
_GSM = frozenset("@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                 "ÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà^{}\\[~]|€")
# What losing an accent does not do.
_UNACCENTED = str.maketrans({"œ": "oe", "Œ": "OE", "«": '"', "»": '"', "`": "'"})


class PhoneError(Exception):
    """Caller-safe reason. `final` = trying again will not help."""

    def __init__(self, message: str, final: bool = False):
        super().__init__(message)
        self.final = final


def e164(number: str | None) -> str | None:
    """`+46 (0)70-123 45 67` → `+46701234567`; None when it is not an international number.
    A national one (070…) is refused, not guessed at: a page to the wrong country is lost."""
    n = re.sub(r"\(0\)|[\s().\-]", "", number or "")
    if n.startswith("00"):
        n = "+" + n[2:]
    return n if E164.match(n) else None


def number_problem(number: str) -> str | None:
    """Why an e164() number cannot exist, or None. Asked when one is SAVED, never when paging: only the
    length and country code count, so a new number range is not refused."""
    try:
        why = phonenumbers.is_possible_number_with_reason(phonenumbers.parse(number))
    except phonenumbers.NumberParseException:
        return text("its country code does not exist")
    R = phonenumbers.ValidationResult
    if why in (R.IS_POSSIBLE, R.IS_POSSIBLE_LOCAL_ONLY):
        return None
    return {R.TOO_LONG: text("it has too many digits for its country"), R.TOO_SHORT: text("it has too few digits for its country"),
            R.INVALID_COUNTRY_CODE: text("its country code does not exist")}.get(why, text("it has the wrong number of digits for its country"))


@dataclass
class Account:
    """One provider as it is used: its kind and its settings, secrets included."""
    name: str
    kind: str
    conf: dict = field(repr=False)      # holds the secrets: never in a log line
    enabled: bool = True

    def get(self, key: str) -> str:
        return self.conf.get(key) or ""

    @property
    def send_content(self) -> bool:
        return self.conf.get("send_content") is not False


def from_row(row: PhoneProvider) -> Account:
    return Account(row.name, row.kind, {**(row.config or {}), **(row.secrets or {})}, row.enabled)


def from_environment() -> Account | None:
    """The PHONE_* variables: used only while no provider has been added in the UI."""
    if cfg.PHONE_PROVIDER not in ("46elks", "twilio"):
        return None
    return Account(f"{KINDS[cfg.PHONE_PROVIDER].label} (environment)", cfg.PHONE_PROVIDER, {
        "user": cfg.PHONE_USER, "secret": cfg.PHONE_SECRET, "account": cfg.PHONE_ACCOUNT,
        "sms_from": cfg.PHONE_SMS_FROM, "voice_from": cfg.PHONE_VOICE_FROM,
        "sound_url": cfg.PHONE_SOUND_URL, "send_content": cfg.PHONE_SEND_CONTENT})


def accounts() -> list[Account]:
    """Every provider in the order they are tried."""
    rows = SessionLocal.scalars(select(PhoneProvider).order_by(
        PhoneProvider.position, PhoneProvider.name)).all()
    if rows:
        return [from_row(r) for r in rows]
    env = from_environment()
    return [env] if env else []


def can(kind: str, a: Account) -> bool:
    """Can this provider text (`sms`) or call (`voice`)?"""
    p = KINDS.get(a.kind)
    return bool(a.enabled and p and all(a.get(f) for f in p.needs[kind]))


def ready(kind: str) -> bool:
    """Can this install text (`sms`) or call (`voice`) people?"""
    return any(can(kind, a) for a in accounts())


def plain(text: str) -> str:
    return " ".join(text.translate(_PLAIN).split())


def is_gsm(text: str) -> bool:
    return _GSM.issuperset(text)


def cheap(text: str) -> str:
    """Letters the basic SMS alphabet lacks (ê, ç, ô) without their accent, when that is all it takes:
    one of them makes the whole text more than twice the price. Greek or Polish stays as written."""
    if is_gsm(text):
        return text
    out = "".join(c if c in _GSM else "".join(
        x for x in unicodedata.normalize("NFD", c) if not unicodedata.combining(x))
        for c in text.translate(_UNACCENTED))
    return out if is_gsm(out) else text


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit - 3].rstrip() + "..."


def sms_text(title: str, body: str, url: str = "") -> str:
    """The link is kept whole: it is what the text is cut to make room for."""
    tail = f" {url}" if url and len(url) < 150 else ""
    return _cut(cheap(plain(f"{title}. {body}" if body else title)), SMS_MAX - len(tail)) + tail


# --- talking to a provider ----------------------------------------------------------------------

def _request(a: Account, url: str, to: str, **kw) -> dict:
    """POST, and the JSON answer. Anything but a 2xx is a PhoneError that says why."""
    name = KINDS[a.kind].label
    try:
        r = requests.post(url, timeout=TIMEOUT, allow_redirects=False, **kw)
    except requests.RequestException as e:
        raise PhoneError(text("could not reach {name} ({kind})", name=name, kind=type(e).__name__)) from None
    try:
        answer = r.json()
    except ValueError:
        answer = {}
    answer = answer if isinstance(answer, dict) else {}
    if 200 <= r.status_code < 300:
        return answer
    if r.status_code in (401, 403) and "credit" not in r.text.lower():
        # Only the message of a JSON answer: it is what tells a wrong key from a wrong number.
        said = answer.get("message")
        why = text("it refused the username, password or number")
        if isinstance(said, str) and said.strip():
            why = text("{why} ({said})", why=why, said=_hide(a, said, to))
        if a.kind == "twilio" and KINDS[a.kind].wrong_region(answer):
            why = text("{why}. A key works only in the region it was made in: check Region", why=why)
    else:
        err = answer.get("error")
        why = _hide(a, answer.get("message") or (err.get("message") if isinstance(err, dict) else None)
                    or r.text, to)
    raise PhoneError(text("{name} answered HTTP {code}: {why}", name=name, code=r.status_code, why=why) if why
                     else text("{name} answered HTTP {code}", name=name, code=r.status_code),
                     final=400 <= r.status_code < 500 and r.status_code not in (408, 429))


def _hide(a: Account, said, to: str) -> str:
    """The provider's own words, fit for the delivery log, which every responder can read."""
    # OX Agent: [python-sensitive-data-protection] masks the person's number and the account's
    # stored secrets, should the provider repeat them
    said = str(said or "").replace(to, "the number").replace(to[1:], "the number")
    for f in KINDS[a.kind].fields:
        if f.secret and len(a.get(f.name)) > 3:
            for part in [a.get(f.name), *a.get(f.name).split()]:
                if len(part) > 7:
                    said = said.replace(part, "•••")
    return " ".join(said.split())[:160]


def _aloud(text: str, lang: str = "en") -> str:
    """What a voice reads. Markup characters go: a provider may take them for its own tags."""
    return _cut(plain(text.replace("&", f" {i18n.tr(lang, 'and##spoken')} ").replace("<", " ").replace(">", " ")), SPOKEN_MAX)


@dataclass(frozen=True)
class Field:
    """One setting of a provider kind. `check` is one of api/phone.py's CHECKS."""
    name: str
    label: str
    hint: str = ""
    check: str = "text"
    secret: bool = False
    required: bool = False
    options: tuple[str, ...] = ()
    placeholder: str = ""


SMS_FROM = Field("sms_from", text("Texts come from"), text("Your number with its country code, or a name of at most 11 "
                 "letters and digits where the country allows it. Empty = no texts."), "sender", placeholder="Shorthop")
VOICE_FROM = Field("voice_from", text("Calls come from"), text("A number your provider lets you call from. Empty = no calls."),
                   "number", placeholder="+46 70 123 45 67")


class Generic:
    """Any other service: a JSON request to a URL of yours, for texts and for calls."""
    label = "Generic"
    about = (text("Any other provider, or a service of your own: Shorthop sends the number and the text to your URL as "
             "JSON. Any 2xx answer means it was taken."))
    fields = (
        Field("sms_url", text("URL for texts"), text("Empty = no texts."), "url", placeholder="https://api.example.com/sms"),
        Field("sms_body", text("Body for texts"), text("JSON with placeholders inside quotes: {{to}} {{to_digits}} (without +) "
              "{{from}} {{text}} {{title}} {{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Empty = Shorthop's own JSON with all of them."),
              "template", placeholder='{"to": "{{to}}", "message": "{{text}}"}'),
        Field("call_url", text("URL for calls"), text("Empty = no calls."), "url", placeholder="https://api.example.com/calls"),
        Field("call_body", text("Body for calls"), text("The same placeholders; {{text}} is what to say."), "template",
              placeholder='{"to": "{{to}}", "say": "{{text}}"}'),
        Field("headers", text("Headers"), text("One per line, e.g. your API key."), "headers", secret=True,
              placeholder="Authorization: Bearer …"),
        Field("sms_from", text("Texts come from"), text("Sent as {{from}}."), "sender", placeholder="Shorthop"),
        Field("voice_from", text("Calls come from"), text("Sent as {{from}}."), "number", placeholder="+46 70 123 45 67"),
    )
    needs = {"sms": ("sms_url",), "voice": ("call_url",)}

    def sms(self, a, to, text, parts):
        self._post(a, "sms", a.get("sms_url"), a.get("sms_body"), a.get("sms_from"), to, text, parts)

    def call(self, a, to, text, parts):
        self._post(a, "call", a.get("call_url"), a.get("call_body"), a.get("voice_from"), to, _aloud(text, parts["language"]), parts)

    def _post(self, a, kind, url, template, sender, to, text, parts):
        from .delivery import webhook_destination_error
        # OX Agent: [python-ssrf-prevention] the host is resolved again before every request and must
        # be public (or on the admin's list of internal hosts); _request follows no redirect
        err = webhook_destination_error(url)
        if err:
            raise PhoneError(err, final=True)
        values = {"type": kind, "to": to, "to_digits": to[1:], "from": sender, "text": text, **parts}
        raw = render(template, values) if template else json.dumps(values)
        _request(a, url, to, data=raw.encode(), headers={
            **parse_headers(a.get("headers")), "Content-Type": "application/json", "User-Agent": "shorthop"})


_PLACEHOLDER = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")
TEMPLATE_KEYS = ("type", "to", "to_digits", "from", "text", "title", "body", "url", "language")


def render(template: str, values: dict) -> str:
    """Fill a JSON template. Values are escaped for a JSON string. ValueError = not usable."""
    def sub(m):
        if m.group(1) not in TEMPLATE_KEYS:
            raise ValueError(text("unknown placeholder {{{{{value}}}}}", value=m.group(1)))
        return json.dumps(str(values.get(m.group(1)) or ""))[1:-1]
    out = _PLACEHOLDER.sub(sub, template)
    try:
        json.loads(out)
    except ValueError:
        raise ValueError(text("does not become valid JSON; placeholders belong inside quotes")) from None
    return out


def parse_headers(text: str) -> dict[str, str]:
    """`Name: value` lines. ValueError when a line is not one."""
    out = {}
    for line in filter(None, (x.strip() for x in (text or "").splitlines())):
        name, sep, value = (x.strip() for x in line.partition(":"))
        if not sep or not re.fullmatch(r"[A-Za-z0-9!#$%&'*+.^_`|~-]{1,100}", name) or not value.isprintable():
            raise ValueError(i18n.text("one header per line, as Name: value"))
        if name.lower() in ("host", "content-length", "content-type"):
            raise ValueError(i18n.text("{name} is set by Shorthop", name=name))
        out[name] = value
    return out


class Twilio:
    label = "Twilio"
    about = text("Texts, and calls that read the incident aloud. Worldwide.")
    fields = (
        Field("user", text("API key SID"), text("SK…, or the account SID (AC…) with its auth token."), "word", required=True),
        Field("secret", text("API key secret"), check="word", secret=True, required=True),
        Field("account", text("Account SID"), text("AC… Needed with an API key."), "twilio_account"),
        Field("region", text("Region"), text("Where the API key or auth token was made: a key works only in its own region. "
              "us1 = United States, ie1 = Ireland, au1 = Australia (calls only)."), "choice",
              options=("us1", "ie1", "au1")),
        SMS_FROM, VOICE_FROM,
    )
    needs = {"sms": ("user", "secret", "sms_from"), "voice": ("user", "secret", "voice_from")}
    # Twilio's docs, 2026-12-28: outside the US the host needs its edge too, or us1 answers.
    HOSTS = {"us1": "api.twilio.com", "ie1": "api.dublin.ie1.twilio.com", "au1": "api.sydney.au1.twilio.com"}

    @staticmethod
    def wrong_region(answer) -> bool:
        """Only when the key itself was refused: a 401 also means, say, an identity check not done."""
        said = str(answer.get("message") or "").lower()
        return answer.get("code") == 70051 or said.startswith("authenticat")

    # Twilio reads any text with the voice it is given, so each language names one. English names none:
    # the voice chosen in the Twilio console. Docs read 2026-12-31.
    VOICES = {"fr": ("fr-FR", "Polly.Mathieu"), "it": ("it-IT", "Polly.Giorgio"), "es": ("es-ES", "Polly.Enrique"),
              "de": ("de-DE", "Polly.Hans"), "pt": ("pt-BR", "Polly.Ricardo")}

    def _url(self, a, what):
        sid = a.get("account") or a.get("user")     # an auth token signs in as the account itself
        if not re.fullmatch(r"AC[0-9a-f]{32}", sid):
            raise PhoneError(text("the Twilio account SID is missing (AC…)"), final=True)
        host = self.HOSTS[a.get("region") or "us1"]     # none saved = from before there was a choice
        return f"https://{host}/2010-04-01/Accounts/{sid}/{what}.json"

    def sms(self, a, to, text, parts):
        _request(a, self._url(a, "Messages"), to, auth=(a.get("user"), a.get("secret")),
                 data={"From": a.get("sms_from"), "To": to, "Body": text})

    def call(self, a, to, text, parts):
        locale, voice = self.VOICES.get(parts["language"], ("", ""))
        who = f' voice="{voice}" language="{locale}"' if voice else ""
        _request(a, self._url(a, "Calls"), to, auth=(a.get("user"), a.get("secret")),
                 data={"From": a.get("voice_from"), "To": to, "Timeout": RING_SECONDS,
                       "Twiml": f'<Response><Pause length="1"/><Say{who} loop="3">{escape(_cut(plain(text), SPOKEN_MAX))}</Say></Response>'})


class Vonage:
    """Texts use the API key; calls are signed by an application's private key (a JWT), because the
    Voice API refuses key and secret. Docs read 2026-12-28."""
    label = "Vonage"
    about = (text("Texts, and calls that read the incident aloud. Worldwide. Calls need an application with Voice switched "
             "on (Vonage dashboard → Applications), its private key, and your number linked to it."))
    fields = (
        Field("api_key", text("API key"), text("For texts."), "word"),
        Field("api_secret", text("API secret"), text("For texts."), "word", secret=True),
        Field("application_id", text("Application ID"), text("For calls."), "uuid"),
        Field("private_key", text("Application private key"), text("For calls: the whole private.key file."), "rsa_key", secret=True,
              placeholder="-----BEGIN PRIVATE KEY-----"),
        SMS_FROM, VOICE_FROM,
    )
    needs = {"sms": ("api_key", "api_secret", "sms_from"), "voice": ("application_id", "private_key", "voice_from")}
    # Throttled, their own error, too many connections: worth another try. The rest are not.
    RETRY = {"1", "5", "10"}
    # None given = American English. Docs read 2026-12-31.
    LOCALES = {"fr": "fr-FR", "it": "it-IT", "es": "es-ES", "de": "de-DE", "pt": "pt-BR"}

    def sms(self, a, to, text, parts):
        r = _request(a, "https://rest.nexmo.com/sms/json", to, auth=(a.get("api_key"), a.get("api_secret")),
                     data={"from": a.get("sms_from").lstrip("+"), "to": to[1:], "text": text,
                           "type": "text" if is_gsm(text) else "unicode"})
        # ⚠️ HTTP 200 even when it refuses: the verdict is in each message's status.
        messages = r.get("messages")
        first = messages[0] if isinstance(messages, list) and messages and isinstance(messages[0], dict) else {}
        status = str(first.get("status", ""))
        if status != "0":
            why = _hide(a, first.get("error-text"), to)
            why = f"{status or '?'}{': ' + why if why else ''}"
            raise PhoneError(i18n.text("Vonage refused the text (status {why})", why=why),
                             final=bool(status) and status not in self.RETRY)

    def call(self, a, to, text, parts):
        talk = {"action": "talk", "text": _aloud(text, parts["language"]), "loop": 3}
        if parts["language"] in self.LOCALES:
            talk["language"] = self.LOCALES[parts["language"]]
        t = int(time.time())
        token = jwt.encode({"application_id": a.get("application_id"), "iat": t, "exp": t + 300,
                            "jti": str(uuid.uuid4())}, a.get("private_key"), algorithm="RS256")
        _request(a, "https://api.nexmo.com/v1/calls", to, headers={"Authorization": f"Bearer {token}"}, json={
            "to": [{"type": "phone", "number": to[1:]}],
            "from": {"type": "phone", "number": a.get("voice_from").lstrip("+")},
            "ringing_timer": RING_SECONDS,
            "ncco": [talk]})


class Sinch:
    """One project key for both. Texts go through the Conversation API: the older SMS API has not
    been sold since April 2026. Docs read 2026-12-28."""
    label = "Sinch"
    about = (text("Texts, and calls that read the incident aloud. Worldwide. Uses an access key of your Sinch project; "
             "texts also need a Conversation API app with the SMS channel."))
    fields = (
        Field("project_id", text("Project ID"), check="word", required=True),
        Field("key_id", text("Access key ID"), check="word", required=True),
        Field("key_secret", text("Access key secret"), check="word", secret=True, required=True),
        Field("region", text("Region"), text("Where your Conversation app was made."), "choice", required=True,
              options=("eu", "us", "br")),
        Field("app_id", text("Conversation app ID"), text("For texts."), "word"),
        SMS_FROM, VOICE_FROM,
        Field("voice", text("Voice"), text("Who reads the incident aloud in English. Empty = Emma. Other languages have "
              "a voice of their own."), "word", placeholder="Emma"),
    )
    _KEY = ("project_id", "key_id", "key_secret", "region")
    needs = {"sms": (*_KEY, "app_id", "sms_from"), "voice": (*_KEY, "voice_from")}

    # Standard voices, with no dearer kind of the same name. Docs read 2026-12-31.
    VOICES = {"fr": "Celine", "it": "Carla", "es": "Conchita", "de": "Marlene", "pt": "Ricardo"}

    def __init__(self):
        self._tokens: dict[str, tuple[str, float]] = {}
        self._lock = threading.Lock()

    def _token(self, a, to):
        """Their Conversation API slows down key-and-secret requests: made for trying things out."""
        key = hashlib.sha256(f"{a.get('key_id')}:{a.get('key_secret')}".encode()).hexdigest()
        with self._lock:
            token, until = self._tokens.get(key, ("", 0.0))
        if time.monotonic() < until:
            return key, token
        r = _request(a, "https://auth.sinch.com/oauth2/token", to, auth=(a.get("key_id"), a.get("key_secret")),
                     data={"grant_type": "client_credentials"})
        token = str(r.get("access_token") or "")
        if not token:
            raise PhoneError(text("Sinch gave no access token"))
        with self._lock:
            self._tokens = {key: (token, time.monotonic() + 1800)}      # they last an hour
        return key, token

    def sms(self, a, to, text, parts):
        key, token = self._token(a, to)
        try:
            _request(a, f"https://{a.get('region')}.conversation.api.sinch.com/v1/projects/{a.get('project_id')}"
                        "/messages:send", to, headers={"Authorization": f"Bearer {token}"}, json={
                "app_id": a.get("app_id"),
                "recipient": {"identified_by": {"channel_identities": [{"channel": "SMS", "identity": to}]}},
                "message": {"text_message": {"text": text}},
                "channel_priority_order": ["SMS"],
                "channel_properties": {"SMS_SENDER": a.get("sms_from")}})
        except PhoneError:
            with self._lock:
                self._tokens.pop(key, None)     # it may be the token that was refused
            raise

    def call(self, a, to, text, parts):
        said = _aloud(text, parts["language"])
        voice = self.VOICES.get(parts["language"]) or a.get("voice") or "Emma"
        _request(a, f"https://{a.get('region')}1.voice.api.sinch.com/v2/projects/{a.get('project_id')}/calls", to,
                 auth=(a.get("key_id"), a.get("key_secret")), json={"commands": [{
                     "command": "dial", "callName": "page",
                     "from": {"type": "PHONE", "phone": {"number": a.get("voice_from")}},
                     "to": {"type": "PHONE", "phone": {"number": to}},
                     "dialTimeoutDurationSeconds": RING_SECONDS, "maxCallDurationSeconds": 180,
                     "events": {"onAnswer": [{
                         "command": "messages", "messagesName": "page",
                         "messages": [{"type": "SAY", "say": {"text": said, "voiceName": voice}}] * 3,
                         "events": {"onFinish": [{"command": "hangup"}]}}]}}]})


class Elks46:
    label = "46elks"
    about = (text("Texts, and calls that ring and play a sound. Swedish. It cannot read text aloud, so let a text say "
             "what happened."))
    fields = (
        Field("user", text("API username"), text("From your 46elks dashboard."), "word", required=True),
        Field("secret", text("API password"), check="word", secret=True, required=True),
        SMS_FROM, VOICE_FROM,
        Field("sound_url", text("Sound to play"), text("https address of an MP3, WAV or OGG file. Empty = tones."), "sound",
              placeholder="https://example.com/page.mp3"),
    )
    needs = {"sms": ("user", "secret", "sms_from"), "voice": ("user", "secret", "voice_from")}
    base = "https://api.46elks.com/a1"

    def sms(self, a, to, text, parts):
        # dontlog: 46elks does not keep what the text said.
        r = _request(a, f"{self.base}/sms", to, auth=(a.get("user"), a.get("secret")),
                     data={"from": a.get("sms_from"), "to": to, "message": text, "dontlog": "message"})
        if r.get("status") == "failed":
            raise PhoneError(i18n.text("46elks could not send the text"))

    def call(self, a, to, text, parts):
        r = _request(a, f"{self.base}/calls", to, auth=(a.get("user"), a.get("secret")),
                     data={"from": a.get("voice_from"), "to": to, "timeout": RING_SECONDS,
                           "voice_start": json.dumps({"play": a.get("sound_url") or TONES})})
        if r.get("state") == "failed":
            raise PhoneError(i18n.text("46elks could not make the call"))


# In the order the UI offers them.
KINDS = {"generic": Generic(), "twilio": Twilio(), "vonage": Vonage(), "sinch": Sinch(), "46elks": Elks46()}


# --- sending ------------------------------------------------------------------------------------

def _send_one(a: Account, kind: str, to: str, title: str, body: str, url: str, lang: str) -> None:
    if not a.send_content:
        title, body = i18n.tr(lang, "Shorthop: an incident needs your attention"), ""
    parts = {"title": title, "body": body, "url": url, "language": lang}
    try:
        if kind == "sms":
            KINDS[a.kind].sms(a, to, sms_text(title, body, url), parts)
        else:
            KINDS[a.kind].call(a, to, i18n.tr(lang, "This is Shorthop. {title}. {body}", title=title, body=body), parts)
    except PhoneError:
        raise
    except Exception as e:  # noqa: BLE001 — one provider's surprise must not keep the page from the next
        # OX Agent: [python-sensitive-data-protection] only the exception's type: its text may
        # hold the number or a key
        logger.error("phone provider %s: unexpected %s", a.name, type(e).__name__)
        raise PhoneError(text("unexpected error ({kind})", kind=type(e).__name__)) from None


def send(kind: str, number: str | None, title: str, body: str, url: str = "",
         only: Account | None = None, lang: str = "en") -> str:
    """Text (`sms`) or call (`voice`) this number, through the first provider that takes it (or
    `only` that one). `lang` = the language it is written in, for the voice that reads it. Returns which did, for the delivery log. Raises PhoneError when none did."""
    able = [a for a in ([only] if only else accounts()) if can(kind, a)]
    if not able:
        what = text("texting") if kind == "sms" else text("calling##by phone")
        raise PhoneError(text("{what} is not set up for {name}", what=what, name=only.name) if only
                         else text("{what} is not set up (Channels → Texts and calls)", what=what), final=True)
    to = e164(number)
    if to is None:
        raise PhoneError(text("there is no phone number with a country code (My account → Profile)"), final=True)
    failed: list[tuple[str, PhoneError]] = []
    for a in able:
        try:
            _send_one(a, kind, to, title, body, url, lang)
        except PhoneError as e:
            failed.append((a.name, e))
            continue
        return a.name + "".join(f" · {name} failed: {e}" for name, e in failed)
    if len(able) == 1:
        raise failed[0][1]
    why = failed[0][1]
    why = text("{name}: {why}", name=failed[0][0], why=said(why))
    for name, e in failed[1:]:
        why = text("{first}; {name}: {why}", first=why, name=name, why=said(e))
    raise PhoneError(why, final=all(e.final for _, e in failed))
