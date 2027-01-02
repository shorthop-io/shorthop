"""Texting and calling people through the install's own accounts at providers."""
import datetime as dt
import json
import os
import subprocess
import sys

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app import config as cfg
from app import delivery, i18n, incidents, push_outcomes, telephony
from app.db import SessionLocal
from app.models import Channel, EscalationPolicy, Incident, Notification, PhoneProvider, Schedule, Team, TeamMember, now
from tests.conftest import bearer, make_token, make_user
from tests.test_push_outcomes import _emails, _get, _incident, _page, _phone, _timeline, fake  # noqa: F401

NUMBER = "+46701234567"
SID = "AC" + "a" * 32
ELKS = ("46elks", {"user": "u1", "sms_from": "Shorthop", "voice_from": "+46701740605"}, {"secret": "s3cret99"})
TWILIO = ("twilio", {"user": "SK1", "account": SID, "sms_from": "+15550001111", "voice_from": "+15550001111"},
          {"secret": "tw-s3cret"})
SINCH = ("sinch", {"project_id": "p1", "key_id": "k1", "region": "eu", "app_id": "app1", "sms_from": "Shorthop",
                   "voice_from": "+46701740605"}, {"key_secret": "sinch-s3cret"})
_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PEM = _KEY.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                         serialization.NoEncryption()).decode()
APP = "aaaaaaaa-bbbb-cccc-dddd-0123456789ab"
VONAGE = ("vonage", {"api_key": "vk", "application_id": APP, "sms_from": "+15550001111", "voice_from": "+15550001111"},
          {"api_secret": "v-s3cret9", "private_key": PEM})
GENERIC = ("generic", {"sms_url": "https://sms.example.com/send", "call_url": "https://sms.example.com/call",
                       "sms_body": '{"n": "{{to_digits}}", "m": "{{text}}"}', "sms_from": "Shorthop"},
           {"headers": "Authorization: Bearer generic-s3cret\nX-Team: ops"})


class Resp:
    def __init__(self, status=200, body=None, text=""):
        self.status_code, self._b, self.text = status, body, text or json.dumps(body or {})

    def json(self):
        if self._b is None:
            raise ValueError
        return self._b


@pytest.fixture()
def calls(app, monkeypatch):
    sent = []
    sent_answer = {"r": Resp(200, {"status": "created"})}

    def post(url, data=None, auth=None, json=None, headers=None, **kw):
        assert kw["allow_redirects"] is False
        sent.append({"url": url, "auth": auth, "json": json, "raw": data, "headers": headers or {},
                     **(data if isinstance(data, dict) else {})})
        r = sent_answer["r"]
        r = r(url) if callable(r) else r
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(telephony.requests, "post", post)
    sent_list = type("Sent", (list,), {})()
    sent_list.answer = lambda r: sent_answer.update(r=r)
    sent_list.all = sent
    return sent_list


def _setup(*providers):
    for i, (kind, config, secrets) in enumerate(providers or [ELKS]):
        SessionLocal.add(PhoneProvider(name=f"{kind} {i + 1}", kind=kind, position=i, config=config, secrets=secrets))
    SessionLocal.commit()


@pytest.mark.parametrize("raw,want", [
    ("+46 70 123 45 67", NUMBER), ("+46 (0)70-123 45 67", NUMBER), ("0046701234567", NUMBER),
    ("070-123 45 67", None), ("", None), (None, None), ("+0701234567", None), ("+46\n701234567x", None)])
def test_e164(raw, want):
    assert telephony.e164(raw) == want


def test_a_text_is_short_plain_and_keeps_its_link():
    t = telephony.sms_text("Firing: #12 Disk — full", "x" * 400, "https://s.example.com/i/12")
    assert len(t) <= telephony.SMS_MAX and t.endswith("... https://s.example.com/i/12") and t.isascii()


def test_46elks_text_and_call(calls):
    _setup()
    telephony.send("sms", "+46 70 123 45 67", "Firing: #1 Disk", "full", "https://x.io/1")
    telephony.send("voice", NUMBER, "Firing: #1 Disk", "full")
    sms, call = calls.all
    assert sms["url"] == "https://api.46elks.com/a1/sms" and sms["auth"] == ("u1", "s3cret99")
    assert sms["to"] == NUMBER and sms["message"] == "Firing: #1 Disk. full https://x.io/1" and sms["dontlog"] == "message"
    assert call["url"].endswith("/a1/calls") and json.loads(call["voice_start"])["play"].startswith("sound/dtmf/")


@pytest.mark.parametrize("region,host", [
    ("", "api.twilio.com"), ("us1", "api.twilio.com"),
    ("ie1", "api.dublin.ie1.twilio.com"), ("au1", "api.sydney.au1.twilio.com")])
def test_twilio_region(calls, region, host):
    _setup(("twilio", {**TWILIO[1], "region": region}, TWILIO[2]))
    telephony.send("voice", NUMBER, "T", "B")
    assert calls.all[0]["url"].startswith(f"https://{host}/2010-04-01/Accounts/{SID}/")


def test_twilio_says_why_it_refused_the_key(calls):
    _setup(TWILIO)
    secret = TWILIO[2]["secret"]
    calls.answer(lambda url: Resp(401, {"code": 70051, "message": f"The authorization with Key failed {secret} {NUMBER}"}))
    with pytest.raises(telephony.PhoneError) as e:
        telephony.send("sms", NUMBER, "T", "B")
    assert "authorization with Key failed" in str(e.value) and "check Region" in str(e.value)
    assert secret not in str(e.value) and NUMBER not in str(e.value)


def test_twilio_401_about_something_else_does_not_blame_the_region(calls):
    _setup(TWILIO)
    calls.answer(lambda url: Resp(401, {"code": 20003, "message": "Primary compliance profile is not approved."}))
    with pytest.raises(telephony.PhoneError) as e:
        telephony.send("voice", NUMBER, "T", "B")
    assert "compliance profile" in str(e.value) and "Region" not in str(e.value)


@pytest.mark.parametrize("number,why", [
    ("+35677123456", None), ("+356771234567", "too many"), ("+3567712345", "too few"), (NUMBER, None),
    ("+15550001111", None), ("+4915112345678", None), ("+99912345678", "country code")])
def test_a_number_that_cannot_exist(number, why):
    said = telephony.number_problem(number)
    assert said is None if why is None else why in said and number not in said


def test_a_wrong_number_is_refused_when_saved(client, admin):
    tok = make_token(make_user(role="admin"), ["admin"])
    H = {"Authorization": f"Bearer {tok}"}
    bad = "+356 7712 34567"
    r = client.put("/api/v1/me", json={"phone": bad}, headers=H)
    assert r.status_code == 422 and "too many digits" in r.json["message"]
    assert client.put("/api/v1/me", json={"phone": "+356 7712 3456"}, headers=H).status_code == 200
    r = client.post("/api/v1/channels", headers=H, json={"name": "desk", "kind": "phone", "config": {"number": bad}})
    assert r.status_code == 422 and "too many digits" in r.json["message"]
    r = admin("post", json=_body(TWILIO, voice_from=bad))
    assert r.status_code == 422 and "too many digits" in r.json["message"]


def test_twilio_reads_it_aloud(calls):
    _setup(TWILIO)
    telephony.send("voice", NUMBER, "Firing: #1 a<b", "& more")
    assert calls.all[0]["url"] == f"https://api.twilio.com/2010-04-01/Accounts/{SID}/Calls.json"
    assert "a&lt;b. &amp; more</Say>" in calls.all[0]["Twiml"]


def test_content_can_be_kept_out(calls):
    _setup((ELKS[0], {**ELKS[1], "send_content": False}, ELKS[2]))
    telephony.send("sms", NUMBER, "Firing: #1 Secret", "thing", "https://x.io/1")
    assert "Secret" not in calls.all[0]["message"] and "https://x.io/1" in calls.all[0]["message"]


def test_errors_name_neither_the_number_nor_the_password(calls):
    _setup()
    for r, final in ((Resp(400, None, f"Invalid to number {NUMBER}"), True), (Resp(500, None, "x"), False),
                     (Resp(429, None, "slow"), False), (Resp(401, None, "s3cret99"), True),
                     (Resp(400, None, "bad key s3cret99"), True),
                     (telephony.requests.ConnectionError(f"{NUMBER} s3cret99"), False)):
        calls.answer(r)
        with pytest.raises(telephony.PhoneError) as e:
            telephony.send("sms", NUMBER, "t", "b")
        assert e.value.final is final and NUMBER[1:] not in str(e.value) and "s3cret" not in str(e.value)


# --- as a page ------------------------------------------------------------------------------

def test_rules_need_a_number_and_reach_the_person(client, calls):
    _setup()
    ann = make_user()
    tok = make_token(ann, ["alerts:read", "alerts:write"])
    rules = {"rules": [{"method": "sms"}, {"method": "voice", "delay_minutes": 5}]}
    put = lambda path, body: client.put(path, headers=bearer(tok), json=body)  # noqa: E731
    assert put("/api/v1/me/contact-rules", rules).status_code == 422
    put("/api/v1/me", {"phone": "070-123 45 67"})
    assert put("/api/v1/me/contact-rules", rules).status_code == 422       # no country code
    assert put("/api/v1/me", {"phone": NUMBER}).status_code == 200
    r = put("/api/v1/me/contact-rules", rules)
    assert r.status_code == 200 and r.json["sms_available"] and r.json["voice_available"]
    assert put("/api/v1/me", {"phone": None}).status_code == 422           # would leave nobody told
    dests = incidents._destinations(SessionLocal, [{"type": "user", "id": ann.id}])
    assert [(d["kind"], d["destination"], d["delay_minutes"]) for d in dests] == [
        ("sms", f"user:{ann.id}", 0), ("voice", f"user:{ann.id}", 5)]


def test_a_text_goes_out_and_no_all_clear_by_text_or_call(calls):
    _setup()
    ann, inc = make_user(phone=NUMBER), _incident()
    ids = [_page(inc, k, f"user:{ann.id}") for k in ("sms", "voice")]
    delivery.deliver_pending()
    assert [_get(i).status for i in ids] == ["sent", "sent"] and len(calls.all) == 2
    incidents._enqueue_resolved(SessionLocal, SessionLocal.get(Incident, inc.id))
    SessionLocal.commit()
    assert SessionLocal.query(Notification).filter_by(event="resolved").count() == 0


def test_a_second_call_waits_and_is_dropped_when_acknowledged(calls):
    _setup()
    ann, one = make_user(phone=NUMBER), _incident()
    a, b = _page(one, "voice", f"user:{ann.id}"), _page(one, "voice", f"user:{ann.id}")
    delivery.deliver_pending()
    first, second = sorted((_get(a), _get(b)), key=lambda n: n.status, reverse=True)
    assert len(calls.all) == 1 and (first.status, second.status, second.until_ack) == ("sent", "pending", True)
    _get(second.id).next_attempt_at = now()
    SessionLocal.get(Incident, one.id).status = "acknowledged"
    SessionLocal.commit()
    delivery.deliver_pending()
    assert _get(second.id).status == "suppressed" and len(calls.all) == 1


def test_a_flood_of_texts_ends_in_email(calls, monkeypatch, fake):  # noqa: F811
    _setup()
    monkeypatch.setattr(cfg, "PHONE_MAX_SMS_PER_HOUR", 1)
    ann, inc = make_user(phone=NUMBER), _incident()
    _page(inc, "sms", f"user:{ann.id}")
    delivery.deliver_pending()
    late = _page(inc, "sms", f"user:{ann.id}")
    _get(late).created_at = now() + dt.timedelta(minutes=5)      # a later step
    SessionLocal.commit()
    delivery.deliver_pending()
    assert _get(late).status == "failed" and "1 texts went there" in _get(late).error
    assert len(_emails(inc)) == 1 and len(calls.all) == 1


# --- when a push does not arrive --------------------------------------------------------------

@pytest.mark.parametrize("number,texted", [(NUMBER, 1), ("070-1234567", 0), (None, 0)])
def test_a_dead_phone_is_texted_as_well_as_emailed(calls, fake, number, texted):  # noqa: F811
    _setup()
    inc = _incident()
    n = _page(inc, "push", _phone(make_user(phone=number)).id)
    push_outcomes.push_failed(SessionLocal, n)
    push_outcomes.push_failed(SessionLocal, n)       # asked twice, told once
    delivery.deliver_pending()
    assert len(_emails(inc)) == 1
    assert SessionLocal.query(Notification).filter_by(kind="sms").count() == texted == len(
        [c for c in calls.all if c["url"].endswith("/sms")])


def test_texted_even_when_an_email_went(calls, fake):  # noqa: F811
    _setup()
    ann, inc = make_user(phone=NUMBER), _incident()
    _page(inc, "email", ann.email)
    n = _page(inc, "push", _phone(ann).id)
    push_outcomes.push_failed(SessionLocal, n)
    assert SessionLocal.query(Notification).filter_by(kind="sms").count() == 1
    assert "and texting them" in _timeline(inc)


def test_without_a_provider_nothing_changes(calls, fake):  # noqa: F811
    inc = _incident()
    push_outcomes.push_failed(SessionLocal, _page(inc, "push", _phone(make_user(phone=NUMBER)).id))
    assert SessionLocal.query(Notification).filter_by(kind="sms").count() == 0 and len(_emails(inc)) == 1


def test_a_text_that_cannot_be_sent_becomes_an_email(calls, fake):  # noqa: F811
    _setup()
    calls.answer(Resp(403, None, "Not enough credits"))
    ann, inc = make_user(phone=NUMBER), _incident()
    n = _page(inc, "sms", f"user:{ann.id}")
    delivery.deliver_pending()
    assert _get(n).status == "failed" and "credits" in _get(n).error
    assert len(_emails(inc)) == 1 and "could not text ann@example.com" in _timeline(inc)
    assert SessionLocal.query(Notification).filter_by(kind="sms").count() == 1


# --- several providers ------------------------------------------------------------------------

def test_the_next_provider_is_used_when_the_first_fails(calls):
    _setup(ELKS, TWILIO)
    calls.answer(lambda url: Resp(500, None, "down") if "46elks" in url else Resp(201, {}))
    ann, inc = make_user(phone=NUMBER), _incident()
    n = _page(inc, "sms", f"user:{ann.id}")
    delivery.deliver_pending()
    assert [("46elks" in c["url"]) for c in calls.all] == [True, False]
    assert _get(n).status == "sent" and _get(n).attempts == 1
    assert _get(n).via == "twilio 2 · 46elks 1 failed: 46elks answered HTTP 500: down"


def test_all_of_them_failing_says_so_and_is_final_only_when_every_one_is(calls):
    _setup(ELKS, TWILIO)
    for elks, final in ((400, True), (500, False)):
        calls.answer(lambda url, s=elks: Resp(s if "46elks" in url else 400, None, "no"))
        with pytest.raises(telephony.PhoneError) as e:
            telephony.send("sms", NUMBER, "t", "b")
        assert e.value.final is final and "46elks 1: " in str(e.value) and "twilio 2: " in str(e.value)


def test_a_provider_that_breaks_in_an_unexpected_way_does_not_stop_the_next(calls):
    _setup(ELKS, TWILIO)
    calls.answer(lambda url: RuntimeError(f"boom {NUMBER}") if "46elks" in url else Resp(201, {}))
    via = telephony.send("sms", NUMBER, "t", "b")
    assert via.startswith("twilio 2") and "RuntimeError" in via and NUMBER not in via


def test_one_that_is_off_or_cannot_do_it_is_passed_over(calls):
    _setup(ELKS, ("twilio", {**TWILIO[1], "voice_from": ""}, TWILIO[2]), SINCH)
    SessionLocal.query(PhoneProvider).filter_by(kind="46elks").one().enabled = False
    SessionLocal.commit()
    calls.answer(Resp(201, {}))
    telephony.send("voice", NUMBER, "t", "b")
    assert len(calls.all) == 1 and "sinch" in calls.all[0]["url"]


def test_the_environment_is_used_only_until_a_provider_is_added(calls, monkeypatch):
    for k, v in {"PROVIDER": "46elks", "USER": "envuser", "SECRET": "envs3cret", "SMS_FROM": "Env"}.items():
        monkeypatch.setattr(cfg, f"PHONE_{k}", v)
    assert telephony.ready("sms") and not telephony.ready("voice")
    telephony.send("sms", NUMBER, "t", "b")
    assert calls.all[0]["auth"] == ("envuser", "envs3cret")
    _setup(TWILIO)
    assert [a.kind for a in telephony.accounts()] == ["twilio"]


# --- the kinds ---------------------------------------------------------------------------------

def test_vonage(calls):
    _setup(VONAGE)
    calls.answer(Resp(200, {"messages": [{"status": "0"}]}))
    telephony.send("sms", NUMBER, "Firing: #1 Disk", "full")
    sms = calls.all[0]
    assert sms["url"] == "https://rest.nexmo.com/sms/json" and sms["auth"] == ("vk", "v-s3cret9")
    assert (sms["to"], sms["from"], sms["type"]) == (NUMBER[1:], "15550001111", "text")
    telephony.send("sms", NUMBER, "Skövde", "")        # ö is in the basic SMS alphabet
    assert (calls.all[1]["type"], calls.all[1]["text"]) == ("text", "Skövde")
    calls.answer(Resp(201, {"uuid": "x"}))
    telephony.send("voice", NUMBER, "Firing: a<b> & c", "")
    call = calls.all[2]
    claims = jwt.decode(call["headers"]["Authorization"].split()[1], _KEY.public_key(), algorithms=["RS256"])
    assert call["url"] == "https://api.nexmo.com/v1/calls" and claims["application_id"] == APP
    assert claims["exp"] - claims["iat"] == 300 and claims["jti"]
    said = call["json"]["ncco"][0]
    assert said["loop"] == 3 and "a b and c" in said["text"] and call["json"]["to"][0]["number"] == NUMBER[1:]


@pytest.mark.parametrize("body,final", [
    ({"messages": [{"status": "1", "error-text": "Throttled"}]}, False),
    ({"messages": [{"status": "4", "error-text": f"Bad {NUMBER[1:]} v-s3cret9"}]}, True),
    ({"messages": []}, False), ({}, False), ({"messages": "x"}, False)])
def test_vonage_says_no_with_a_200(calls, body, final):
    _setup(VONAGE)
    calls.answer(Resp(200, body))
    with pytest.raises(telephony.PhoneError) as e:
        telephony.send("sms", NUMBER, "t", "b")
    assert e.value.final is final and NUMBER[1:] not in str(e.value) and "s3cret" not in str(e.value)


def test_sinch(calls):
    telephony.KINDS["sinch"]._tokens = {}
    _setup(SINCH)
    calls.answer(lambda url: Resp(200, {"access_token": "tok"}) if "oauth2" in url else Resp(200, {}))
    telephony.send("sms", NUMBER, "Firing", "x")
    telephony.send("sms", NUMBER, "Firing", "x")
    token, sms, again = calls.all                                # one token, used twice
    assert token["auth"] == ("k1", "sinch-s3cret") and again["url"] == sms["url"]
    assert sms["url"] == "https://eu.conversation.api.sinch.com/v1/projects/p1/messages:send"
    assert sms["headers"]["Authorization"] == "Bearer tok"
    assert sms["json"]["recipient"]["identified_by"]["channel_identities"] == [{"channel": "SMS", "identity": NUMBER}]
    telephony.send("voice", NUMBER, "Firing", "x")
    call = calls.all[3]
    dial = call["json"]["commands"][0]
    assert call["url"] == "https://eu1.voice.api.sinch.com/v2/projects/p1/calls" and call["auth"] == ("k1", "sinch-s3cret")
    assert dial["to"]["phone"]["number"] == NUMBER and len(dial["events"]["onAnswer"][0]["messages"]) == 3
    calls.answer(lambda url: Resp(401, None, "expired"))
    with pytest.raises(telephony.PhoneError):
        telephony.send("sms", NUMBER, "t", "b")
    assert telephony.KINDS["sinch"]._tokens == {}                # a refused token is not used again


def test_generic(calls, monkeypatch):
    _setup(GENERIC)
    telephony.send("sms", NUMBER, 'Firing "x"', "y", "https://s.io/1")
    telephony.send("voice", NUMBER, "Firing", "y")
    sms, call = calls.all
    assert json.loads(sms["raw"]) == {"n": NUMBER[1:], "m": 'Firing "x". y https://s.io/1'}
    assert sms["headers"]["Authorization"] == "Bearer generic-s3cret" and sms["headers"]["X-Team"] == "ops"
    own = json.loads(call["raw"])
    assert own["type"] == "call" and own["to"] == NUMBER and own["text"].startswith("This is Shorthop. Firing")
    calls.answer(Resp(400, None, "no: Bearer generic-s3cret"))
    with pytest.raises(telephony.PhoneError) as e:
        telephony.send("sms", NUMBER, "t", "b")
    assert "generic-s3cret" not in str(e.value)
    monkeypatch.setattr(delivery, "_resolve", lambda host, port: ["169.254.169.254"])     # DNS changed since
    before = len(calls.all)
    with pytest.raises(telephony.PhoneError, match="private or internal"):
        telephony.send("sms", NUMBER, "t", "b")
    assert len(calls.all) == before


# --- the API -----------------------------------------------------------------------------------

URL = "/api/v1/phone-providers"


@pytest.fixture()
def admin(client):
    tok = make_token(make_user("adm@example.com", role="admin", phone=NUMBER), ["admin"])
    return lambda m, path="", **kw: getattr(client, m)(URL + path, headers=bearer(tok), **kw)


def _body(p, name="One", **values):
    return {"name": name, "kind": p[0], "values": {**p[1], **p[2], **values}}


def test_every_kind_can_be_added_and_no_secret_comes_back(admin, calls):
    for i, p in enumerate((GENERIC, TWILIO, VONAGE, SINCH, ELKS)):
        r = admin("post", json=_body(p, name=f"P{i}"))
        assert r.status_code == 201 and r.json["can_text"] and r.json["can_call"], r.json
        assert r.json["secrets_set"] == sorted(p[2])
    r = admin("get")
    text = r.get_data(as_text=True)
    assert "s3cret" not in text and "PRIVATE KEY-----\\n" not in text
    assert [k["key"] for k in r.json["kinds"]] == ["generic", "twilio", "vonage", "sinch", "46elks"]
    assert [p["name"] for p in r.json["providers"]] == ["P0", "P1", "P2", "P3", "P4"]


@pytest.mark.parametrize("p,values", [
    (ELKS, {"user": "a/../b"}), (ELKS, {"secret": "a\nb"}), (ELKS, {"secret": ""}), (ELKS, {"sms_from": "070123"}),
    (ELKS, {"sms_from": "TooLongAName1"}), (ELKS, {"voice_from": "Shorthop"}), (ELKS, {"sound_url": "http://x.io/a"}),
    (ELKS, {"sound_url": "https://u:p@x.io/a.mp3"}), (ELKS, {"sms_from": "", "voice_from": ""}), (ELKS, {"user": 5}),
    (TWILIO, {"account": "AC1/../x"}), (TWILIO, {"account": ""}),
    (TWILIO, {"region": "au1"}), (TWILIO, {"region": "evil.example"}), (SINCH, {"region": "eu.evil.example"}),
    (SINCH, {"project_id": "../x"}), (VONAGE, {"private_key": "nonsense"}), (VONAGE, {"application_id": "x"}),
    (GENERIC, {"sms_url": "ftp://x.io"}), (GENERIC, {"sms_body": '{"a": {{text}}}'}), (GENERIC, {"sms_body": '{"a": "{{nope}}"}'}),
    (GENERIC, {"headers": "no colon"}), (GENERIC, {"headers": "Host: x"})])
def test_what_is_refused(admin, p, values):
    assert admin("post", json=_body(p, **values)).status_code == 422


def test_a_generic_url_must_be_public(admin, monkeypatch):
    monkeypatch.setattr(delivery, "_resolve", lambda host, port: ["10.0.0.5"])
    r = admin("post", json=_body(GENERIC))
    assert r.status_code == 422 and "private or internal" in r.json["message"]


def test_editing_keeps_the_secret_ordering_and_trying(admin, calls):
    one = admin("post", json=_body(ELKS, name="One", voice_from="+46 70 174 06 05")).json
    two = admin("post", json=_body(TWILIO, name="Two")).json
    assert one["config"]["voice_from"] == "+46701740605"
    assert admin("post", json=_body(ELKS, name="One")).status_code == 409
    r = admin("put", f"/{one['id']}", json={"name": "First", "kind": "46elks", "enabled": False, "values": ELKS[1]})
    assert r.status_code == 200 and r.json["secrets_set"] == ["secret"] and r.json["can_text"] is False
    assert admin("put", f"/{one['id']}", json={"name": "First", "kind": "twilio", "values": {}}).status_code == 422
    assert admin("put", "/order", json={"ids": [two["id"]]}).status_code == 422
    assert [p["name"] for p in admin("put", "/order", json={"ids": [two["id"], one["id"]]}).json] == ["Two", "First"]
    # Tried although it is off, through that provider only, and always to the admin's own number.
    r = admin("post", f"/{one['id']}/test", json={"kind": "voice", "to": "+15551234567"})
    assert r.json == {"ok": True, "error": None} and calls.all[-1]["to"] == NUMBER and "46elks" in calls.all[-1]["url"]
    assert admin("delete", f"/{one['id']}").status_code == 204 and len(admin("get").json["providers"]) == 1


def test_only_an_admin(client, calls):
    _setup()
    tok = make_token(make_user(phone=NUMBER, role="admin"), ["alerts:read", "alerts:write", "oncall:read", "config:write"])
    pid = SessionLocal.query(PhoneProvider).one().id
    for m, path in (("get", ""), ("post", ""), ("put", f"/{pid}"), ("delete", f"/{pid}"), ("post", f"/{pid}/test")):
        assert getattr(client, m)(URL + path, headers=bearer(tok), json={}).status_code == 403, (m, path)


# --- "Reach them by" --------------------------------------------------------------------------

def _dests(target, reach):
    return [(d["kind"], d["delay_minutes"]) for d in incidents._destinations(SessionLocal, [target], "critical", reach)]


def test_a_step_says_how_its_people_are_reached(calls):
    _setup()
    ann = make_user(phone=NUMBER, contact_rules=[{"method": "email", "delay_minutes": 0, "severities": None},
                                                 {"method": "email", "delay_minutes": 5, "severities": None}])
    _phone(ann)
    who = {"type": "user", "id": ann.id}
    assert _dests(who, "voice") == [("voice", 0)] and _dests(who, "sms") == [("sms", 0)]
    assert _dests(who, "push") == [("push", 0)]
    assert _dests(who, None) == [("email", 0), ("email", 5)]


def test_somebody_who_cannot_be_reached_that_way_is_paged_by_their_own_rules(calls):
    bob = make_user("bob@example.com")
    who = {"type": "user", "id": bob.id}
    assert _dests(who, "voice") == _dests(who, "push") == [("email", 0)]       # no number, no phone
    ann = make_user(phone=NUMBER)
    assert _dests({"type": "user", "id": ann.id}, "voice") == [("email", 0)]   # nothing to call with


def test_push_first_then_a_call_unless_acknowledged(client, calls):
    _setup()
    ann, bob = make_user(phone=NUMBER, role="admin"), make_user("bob@example.com", name="Bob")
    _phone(ann)
    team = Team(name="ops", slug="ops")
    team.members = [TeamMember(user_id=ann.id), TeamMember(user_id=bob.id)]
    rota = Schedule(name="rota", layers=[{"name": "all", "users": [ann.id, bob.id], "rotation_hours": 168, "start": "2026-01-05T09:00", "restriction": None}])
    SessionLocal.add_all([team, rota])
    SessionLocal.commit()
    tok = make_token(ann, ["oncall:read", "config:write"])
    steps = [{"targets": [{"type": "user", "id": ann.id}], "reach": "push"},
             {"delay_minutes": 5, "targets": [{"type": "team", "id": team.id}, {"type": "schedule", "id": rota.id}],
              "reach": "voice"}]
    post = lambda s: client.post("/api/v1/escalation-policies", headers=bearer(tok), json={"name": "p", "steps": s})  # noqa: E731
    assert post([{**steps[0], "reach": "pigeon"}]).status_code == 422
    r = post(steps)
    assert r.status_code == 201 and [s.get("reach") for s in r.json["steps"]] == ["push", "voice"]
    assert r.json["reach_gaps"] == [{"step": 1, "who": ["Bob"]}]
    inc = SessionLocal.get(Incident, _incident().id)
    inc.escalation_policy_id, inc.next_step, inc.next_step_at = r.json["id"], 0, now()
    assert SessionLocal.get(EscalationPolicy, r.json["id"])
    incidents._run_step(SessionLocal, inc, now())
    SessionLocal.commit()
    kinds = lambda: sorted(n.kind for n in SessionLocal.query(Notification).filter_by(incident_id=inc.id))  # noqa: E731
    assert kinds() == ["push"]
    incidents._run_step(SessionLocal, inc, now())
    SessionLocal.commit()
    assert "voice" in kinds() and "email" in kinds()        # Ann is called; Bob has no number


# --- a phone number as a channel ----------------------------------------------------------------

def test_a_phone_channel(client, calls):
    _setup()
    boss = make_token(make_user("adm@example.com", role="admin"), ["admin"])
    ann = make_token(make_user(role="admin"), ["oncall:read", "config:write"])
    looker = make_token(make_user("lo@example.com"), ["oncall:read"])
    body = {"name": "ops desk", "kind": "phone", "config": {"number": "+46 70 123 45 67"}}
    post = lambda tok, path="", b=body: client.post(f"/api/v1/channels{path}", headers=bearer(tok), json=b)  # noqa: E731
    assert post(ann).status_code == 403
    for bad in ({"number": "070-1"}, {"number": NUMBER, "method": "fax"}):
        assert post(boss, b={**body, "config": bad}).status_code == 422
    ch = post(boss).json
    assert ch["config"] == {"number": NUMBER, "method": "voice"}
    assert client.put(f"/api/v1/channels/{ch['id']}", headers=bearer(ann), json=body).status_code == 403
    assert post(ann, f"/{ch['id']}/test").status_code == 403 and post(boss, f"/{ch['id']}/test").json["ok"]
    seen = client.get("/api/v1/channels", headers=bearer(looker)).json[0]
    assert seen["config"]["number"] == "+46…67"

    inc = _incident()
    d, = incidents._destinations(SessionLocal, [{"type": "channel", "id": ch["id"]}])
    assert (d["kind"], d["destination"]) == ("voice", f"channel:{ch['id']}") and NUMBER not in str(d)
    n = _page(inc, "voice", d["destination"])
    delivery.deliver_pending()
    assert _get(n).status == "sent" and calls.all[-1]["to"] == NUMBER
    SessionLocal.delete(SessionLocal.get(Channel, ch["id"]))
    late = _page(inc, "sms", d["destination"])
    delivery.deliver_pending()
    assert _get(late).status == "failed" and "no longer exists" in _get(late).error


# --- the settings from before there were several -----------------------------------------------

@pytest.mark.skipif(bool(os.environ.get("POSTGRES_HOST")), reason="makes its own database (SQLite)")
@pytest.mark.parametrize("rows,want", [
    ({"phone_provider": "46elks", "phone_user": "u1", "phone_sms_from": "Shorthop", "phone_send_content": False},
     ("46elks", {"user": "u1", "sms_from": "Shorthop", "send_content": False}, {"secret": "from-env"})),
    ({"phone_sms_from": "x"}, None), ({}, None)])
def test_the_one_provider_becomes_the_first(tmp_path, rows, want):
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp_path}/m.db", "PHONE_SECRET": "from-env"}
    alembic = lambda rev: subprocess.run([sys.executable, "-m", "alembic", "upgrade", rev], env=env, check=True,  # noqa: E731
                                         capture_output=True)
    alembic("c5f1a8e3b926")
    import sqlite3
    con = sqlite3.connect(tmp_path / "m.db")
    con.executemany("INSERT INTO settings (key, value, updated_at, updated_by) VALUES (?, ?, '2026-12-28', 't')",
                    [(k, json.dumps(v)) for k, v in rows.items()])
    con.commit()
    alembic("d8c2f6a4e917")
    got = con.execute("SELECT kind, config, secrets FROM phone_providers").fetchall()
    assert [(k, json.loads(c), json.loads(s)) for k, c, s in got] == ([want] if want else [])


# --- languages (M8) -------------------------------------------------------------------------

@pytest.mark.parametrize("said,sent", [
    ("Déclenché : disque à 94 %", "Déclenché : disque à 94 %"),      # all in the SMS alphabet
    ("Tâche arrêtée, ça va", "Tache arretée, ca va"),                 # â, ê and ç are not
    ("Cœur «lent»", 'Coeur "lent"'),
    ("Łódź", "Łódź"),                                                 # Ł cannot be written without: as it is
    ("Δίσκος", "Δίσκος"),
])
def test_a_text_loses_an_accent_only_when_that_makes_it_cheap(said, sent):
    assert telephony.sms_text(said, "") == sent


def test_vonage_sends_unicode_when_it_must(calls):
    _setup(VONAGE)
    calls.answer(Resp(200, {"messages": [{"status": "0"}]}))
    telephony.send("sms", NUMBER, "Łódź", "")
    assert calls.all[0]["type"] == "unicode"


def test_a_french_call_has_a_french_voice(calls):
    _setup(TWILIO)
    telephony.send("voice", NUMBER, "Déclenché : #1 a & b", "plein", lang="fr")
    twiml = calls.all[0]["Twiml"]
    assert '<Say voice="Polly.Mathieu" language="fr-FR" loop="3">Ici Shorthop. ' in twiml and "a &amp; b" in twiml
    telephony.send("voice", NUMBER, "Firing: #1", "full")
    assert '<Say loop="3">This is Shorthop. ' in calls.all[1]["Twiml"]


def test_a_french_call_through_vonage_and_sinch(calls):
    _setup(VONAGE)
    calls.answer(Resp(201, {"uuid": "x"}))
    telephony.send("voice", NUMBER, "a & b", "", lang="fr")
    (talk,) = calls.all[0]["json"]["ncco"]
    assert talk["language"] == "fr-FR" and talk["text"].startswith("Ici Shorthop. a et b")
    telephony.send("voice", NUMBER, "a & b", "")
    assert "language" not in calls.all[1]["json"]["ncco"][0]
    a = telephony.Account("s", "sinch", {**SINCH[1], **SINCH[2], "voice": "Brian"})
    said = []
    for lang in ("fr", "en"):
        telephony.send("voice", NUMBER, "t", "b", only=a, lang=lang)
        said.append(calls.all[-1]["json"]["commands"][0]["events"]["onAnswer"][0]["messages"][0]["say"]["voiceName"])
    assert said == ["Celine", "Brian"]      # the chosen voice is the English one


def test_every_language_has_a_voice_at_every_provider():
    for lang in i18n.LANGUAGES[1:]:
        assert lang in telephony.Twilio.VOICES and lang in telephony.Vonage.LOCALES and lang in telephony.Sinch.VOICES


def test_a_generic_provider_is_told_the_language(calls):
    _setup(("generic", {"call_url": "https://api.example.com/c", "send_content": False}, {}))
    telephony.send("voice", NUMBER, "Firing: #1 Secret", "x", lang="fr")
    said = json.loads(calls.all[0]["raw"])
    assert said["language"] == "fr" and "un incident requiert votre attention" in said["text"].replace("\u00a0", " ")
    assert "Secret" not in calls.all[0]["raw"].decode()
