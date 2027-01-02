"""Languages (M8, step 2): what wakes people is in their own language, and nothing is forgotten."""
import ast
import datetime as dt
import re
from pathlib import Path

import pytest

from app import alerts as alert_ops
from app import delivery, i18n, incidents, relay, schedules, slack
from app import scheduler as sched
from app import settings as st
from app.db import SessionLocal
from app.models import Device, EscalationPolicy, SlackMessage, User
from tests.conftest import bearer, make_token, make_user
from tests.test_paging import outbox, setup  # noqa: F401
from tests.test_slack import _click, _dispatch, _fire, _inc, _slack_channel, fake  # noqa: F401
from tests.test_slack import _cmd, _submit

APP = Path(i18n.__file__).parent
NB = "\u00a0"
# What `thing()` is asked to name, wherever an id is looked up.
THINGS = {m for f in APP.glob("api/*.py") for m in re.findall(r'_(?:get|check_ref)\(\w+, [^\n]+?, "([a-z ]+)"\)', f.read_text())
          } | {"channel", "schedule", "team", "user"}
# Keys made from a value: `tr(lang, f"{status}##alert")` and the like.
FROM_VALUES = ({f"{s}##incident" for s in ("triggered", "acknowledged", "resolved")}
               | {f"{s}##alert" for s in ("firing", "acknowledged", "resolved")}
               | {c.replace("_", " ") for c in alert_ops.RESOLUTION_CATEGORIES}
               | {s for _, s in slack._STATUS.values()} | set(slack._PAGED_AGAIN.values())
               | set(i18n.FORM_ERRORS) | {f"{t}##thing" for t in THINGS}
               | {"FIRING", "STILL FIRING", "RESOLVED", "TEST"}
               | {f"{v}: {{what}}" for v in ("Firing", "Still firing", "Resolved", "Test")})


def _keys_in_code() -> dict[str, str]:
    """{English text: where} for every tr / tn / text / count call with a literal."""
    place = {"tr": 1, "tn": 2, "text": 0, "count": 1}
    out = {}
    for f in APP.rglob("*.py"):
        tree = ast.parse(f.read_text())
        ours = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "i18n" for a in n.names}
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            if isinstance(node.func, ast.Name) and (node.func.id in ours or f.name == "i18n.py"):
                name = node.func.id
            elif isinstance(node.func, ast.Attribute) and getattr(node.func.value, "id", "") == "i18n":
                name = node.func.attr
            else:
                continue
            if name not in place or len(node.args) <= place[name]:
                continue
            arg = node.args[place[name]]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                out[arg.value] = f"{f.name}:{node.lineno}"
    return out


@pytest.mark.parametrize("lang", i18n.LANGUAGES[1:])
def test_every_server_text_is_translated_and_none_is_left_over(lang):
    words, used = i18n._WORDS[lang], _keys_in_code()
    # A text of only placeholders and signs has nothing to translate.
    wordless = {k for k in used if not re.search(r"[^\W\d_]{2}", re.sub(r"\{\w+\}", "", k))} | {"{m} min"}
    missing = {k: at for k, at in used.items() if k not in words and k not in wordless}
    assert not missing
    assert not set(words) - set(used) - FROM_VALUES
    assert not FROM_VALUES - set(words)
    for key, said in words.items():
        for v in said if isinstance(said, tuple) else (said,):
            assert set(re.findall(r"\{(\w+)\}", v)) == set(re.findall(r"\{(\w+)\}", key)), key


def _speaks(user, lang):
    SessionLocal.get(User, user.id).language = lang
    SessionLocal.commit()


def _default(lang):
    st.put({"default_language": lang}, "test")
    SessionLocal.commit()


# --- whose language ------------------------------------------------------------------------------

def test_own_choice_then_the_installations_default(app):
    ann = make_user(email="ann@example.com")
    assert i18n.for_user(ann) == i18n.for_user(None) == "en"
    _default("fr")
    assert i18n.for_user(ann) == i18n.default() == "fr"
    ann.language = "en"
    assert i18n.for_user(ann) == "en"
    ann.language = "xx"         # a language that was taken away
    assert i18n.for_user(ann) == "fr"


def test_the_default_is_a_setting(client):
    h = bearer(make_token(make_user(email="boss@example.com", role="admin"), ["admin"]))
    assert client.put("/api/v1/settings", headers=h, json={"default_language": "fr"}).status_code == 200
    assert i18n.default() == "fr"
    assert client.put("/api/v1/settings", headers=h, json={"default_language": "xx"}).status_code == 422
    client.put("/api/v1/settings", headers=h, json={"default_language": None})
    assert i18n.default() == "en"


# --- email and push ----------------------------------------------------------------------------------

def test_an_email_is_in_the_language_of_who_gets_it(client, setup, outbox):
    _speaks(setup["ann"], "fr")
    _fire(client, setup)
    incidents.run_due()
    delivery.deliver_pending()
    ((to, subject, body),) = outbox["email"]
    assert to == "ann@example.com" and subject.startswith("[DÉCLENCHÉ] #1 ")
    assert f"État{NB}: déclenché" in body and "Première fois que cette alerte se déclenche." in body
    assert "- [déclenchée] CrashLoop" in body


def test_push_text_in_french(client, setup):
    inc = _inc(_fire(client, setup))
    title, body = delivery.push_text(inc, "triggered", "fr")
    assert title.startswith(f"Déclenché{NB}: #1 ") and "1 alerte ouverte. Première fois" in body


def test_history_names_the_last_fix(client, setup):
    iid = _fire(client, setup)
    incidents.resolve(iid, "ann@example.com", category="config_change", note="bigger heap")
    inc = _inc(_fire(client, setup, pod="again"))
    assert delivery._history_line(inc, "fr") == (
        f"Déjà vue 1 fois. Dernière correction par ann@example.com{NB}: changement de configuration bigger heap")
    assert delivery._history_line(inc) == "Seen 1 time before. Last fixed by ann@example.com: config change bigger heap"


def test_webhook_json_stays_english_and_a_chat_template_follows_the_default(client, setup):
    _default("fr")
    inc = _inc(_fire(client, setup))
    assert delivery.payload(inc, "triggered")["incident"]["history"] == "First time this alert has fired."
    ch = type("Ch", (), {"config": {}})()
    assert delivery.template_language(ch) == "en"
    ch.config = {"body_template": '{"text": "{{text}}"}'}
    lang = delivery.template_language(ch)
    raw = delivery.render_template(ch.config["body_template"], delivery.payload(inc, "triggered", lang), lang=lang)
    assert "[DÉCLENCHÉ] #1" in raw.decode().encode().decode("unicode_escape")


def test_the_relay_learns_each_phones_language(client, setup, monkeypatch):
    sent = []

    class Ok:
        status_code = 200

        def json(self):
            return {"id": "r1", "updated": 1}
    monkeypatch.setattr(relay, "_call", lambda m, p, b=None: sent.append((p, b)) or Ok())
    monkeypatch.setattr(relay, "configured", lambda: True)
    _speaks(setup["ann"], "fr")
    dev = Device(user_id=setup["ann"].id, name="pixel", push_token="ExponentPushToken[aaaaaaaaaaaa]",
                 token_hash="h" * 64, prefix="shd_x", last_seen_at=dt.datetime.now(dt.timezone.utc))
    SessionLocal.add(dev)
    SessionLocal.flush()
    relay.sync_device(dev)
    SessionLocal.commit()
    relay.report_seen(SessionLocal)
    assert sent[0][1]["language"] == "fr" and sent[1][1]["devices"][0]["language"] == "fr"


def test_the_unused_phone_email(app):
    dev = type("Dev", (), {"name": "Pixel"})()
    when = dt.datetime(2026, 12, 30)
    subject, body = sched._unused_phone_text("fr", dev, None, "warning", when)
    assert subject.endswith("à partir du mer. 30 déc. 2026") and "déconnecté du relais le mer. 30 déc. 2026" in body
    subject, body = sched._unused_phone_text("en", dev, None, "warning", when)
    assert "on Wed 30 Dec 2026" in subject and 'A phone, "Pixel", has not been used' in body
    for kind in ("signed_out", "app_removed", "signed_out_there"):
        for lang in i18n.LANGUAGES:
            subject, body = sched._unused_phone_text(lang, dev, None, kind, None)
            assert "Pixel" in subject and "Pixel" in body


# --- Slack ---------------------------------------------------------------------------------------

def test_slack_a_dm_follows_the_person_and_a_channel_the_default(client, setup, fake):
    _speaks(setup["ann"], "fr")
    _slack_channel(setup["policy"]["id"], client, setup["tok"])
    iid = _fire(client, setup)
    _dispatch()
    SessionLocal.add(SlackMessage(incident_id=iid, conversation="DANN", ts="1.1", user_id=setup["ann"].id,
                                  pending_replies=[]))
    SessionLocal.commit()
    incidents.set_level(iid, "boss@example.com", "P4")
    incidents.silence(iid, "boss@example.com", 1440 * 2 + 60, comment="known")
    other = EscalationPolicy(name="other", steps=[])
    SessionLocal.add(other)
    SessionLocal.commit()
    incidents.reassign(iid, "boss@example.com", setup["team"]["id"], other.id)
    incidents.acknowledge(iid, "boss@example.com")
    _dispatch()
    said = {c: [p["text"] for p in fake.of("chat.postMessage") if p.get("thread_ts") and p["channel"] == c]
            for c in ("C0OPS", "DANN")}
    assert len(said["C0OPS"]) == len(said["DANN"]) == 4
    assert said["C0OPS"][1] == ":zzz: Silenced for 2 days 1 h by boss@example.com: known"
    assert said["DANN"][1] == f":zzz: Mis en silence pour 2 jours 1 h par boss@example.com{NB}: known"
    assert "paging the new team now" in said["C0OPS"][2] and "la nouvelle équipe est prévenue" in said["DANN"][2]
    assert said["DANN"][3] == ":white_check_mark: Pris en charge par boss@example.com"
    drawn = {p["channel"]: str(p["blocks"]) for p in fake.of("chat.update")}
    assert "Pris en charge par" in drawn["DANN"] and "Acknowledged by" in drawn["C0OPS"]
    assert "Changer d'équipe…" in drawn["DANN"] and "Move team…" in drawn["C0OPS"]


def test_slack_shows_when_a_silence_ends_as_a_date(client, setup, fake):
    iid = _fire(client, setup)
    incidents.silence(iid, "a<b@example.com", 60)
    line = next(e["text"] for b in slack.render(_inc(iid))[1] if b["type"] == "context"
                for e in b["elements"] if "Silenced until" in e["text"])
    assert "<!date^" in line and "a&lt;b@example.com" in line


def test_slack_forms_and_commands_follow_whoever_clicks(client, setup, fake):
    fake.users["U0ANN"] = {"email": "ann@example.com"}
    _speaks(setup["ann"], "fr")
    iid = _fire(client, setup)
    slack.handle_block_action(_click("sh_more", f"silence|{iid}"))
    view = fake.of("views.open")[-1]["view"]
    assert view["submit"]["text"] == "Mettre en silence" and "30 minutes" in str(view) and "1 semaine" in str(view)
    assert _cmd("incidents")["text"].startswith(":red_circle:")
    assert _cmd("ack 1")["text"] == "#1 pris en charge."
    assert "qui est d'astreinte" in _cmd("help")["text"]
    out = slack.handle_view_submission(_submit("sh_responder", iid, {"user": None, "schedule": None}))
    assert out["errors"] == {"user": "Choisissez une personne ou un planning"}


@pytest.mark.parametrize("lang", i18n.LANGUAGES)
@pytest.mark.parametrize("kind", ["resolve", "move", "responder", "silence", "note"])
def test_slack_forms_fit_slacks_limits(client, setup, monkeypatch, lang, kind):
    """A form's title and button are cut at 24 characters, hints at 150: a cut one is a wrong text."""
    seen = []
    monkeypatch.setattr(slack, "tr", lambda *a, **kw: seen.append(i18n.tr(*a, **kw)) or seen[-1])
    iid = _fire(client, setup)
    for done in (False, True):
        if done:
            incidents.resolve(iid, "ann@example.com")
        view = slack._MODALS[kind](_inc(iid), lang)
        for part in ("title", "submit", "close"):
            assert view[part]["text"] in seen, view[part]["text"]
        for b in view["blocks"]:
            assert "hint" not in b or b["hint"]["text"] in seen
            for o in b.get("element", {}).get("options", []) if b.get("element", {}).get("type") == "checkboxes" else []:
                assert o["text"]["text"] in seen


# --- handover ------------------------------------------------------------------------------------

def test_the_handover_email_is_in_the_language_of_who_comes_on_call(client, setup, outbox, monkeypatch):
    from app.models import Schedule
    _speaks(setup["bob"], "fr")
    s = Schedule(name="Primary", timezone="Europe/Paris", last_on_call=setup["ann"].id, handover_notify=True)
    SessionLocal.add(s)
    SessionLocal.commit()
    monkeypatch.setattr(schedules, "on_call_now", lambda s, t=None: {"user_id": setup["bob"].id})
    monkeypatch.setattr(schedules, "next_change", lambda s, t: dt.datetime(2026, 12, 30, 8, tzinfo=dt.timezone.utc))
    schedules.check_handovers()
    ((to, subject, body),) = outbox["email"]
    assert to == "bob@example.com" and subject == f"[ASTREINTE] Vous êtes maintenant d'astreinte{NB}: Primary"
    assert body.startswith(f"Vous êtes d'astreinte{NB}: Primary, jusqu'au mer. 30 déc. 09:00 (Europe/Paris).")
