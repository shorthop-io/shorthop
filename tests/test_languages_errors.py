"""Languages (M8, step 4): errors and reasons are said in the reader's language, and only when asked for."""
import pytest

from app import i18n, incidents, slack
from app.db import SessionLocal
from app.models import Notification
from tests.conftest import bearer, make_token, make_user
from tests.test_paging import outbox, setup  # noqa: F401
from tests.test_slack import _click, _cmd, _fire, fake  # noqa: F401


def _admin(lang=None):
    h = bearer(make_token(make_user(email="boss@example.com", role="admin"), ["admin"]))
    return {**h, i18n.READER_HEADER: lang} if lang else h


@pytest.mark.parametrize("lang", i18n.LANGUAGES[1:])
def test_an_error_is_in_the_readers_language_and_english_for_a_script(client, lang):
    h = _admin()
    english = client.get("/api/v1/incidents/nope", headers=h)
    said = client.get("/api/v1/incidents/nope", headers={**h, i18n.READER_HEADER: lang})
    assert english.status_code == said.status_code == 404
    assert english.json["message"] == "incident not found"
    assert said.json["message"] == i18n.tr(lang, "incident not found") != "incident not found"
    # A browser's own Accept-Language is not a choice, and an unknown language is English.
    for other in ({"Accept-Language": lang}, {i18n.READER_HEADER: "xx"}):
        assert client.get("/api/v1/incidents/nope", headers={**h, **other}).json["message"] == "incident not found"


def test_a_refused_form_names_the_field_and_says_why(client):
    h = _admin("fr")
    r = client.post("/api/v1/teams", headers=h, json={"slug": "x"})
    assert r.status_code == 422
    assert r.json["errors"]["json"]["name"] == [i18n.tr("fr", "Missing data for required field.")]


def test_a_message_inside_a_message(client):
    inner = i18n.text("check the number, {why}", why=i18n.text("its country code does not exist"))
    said = i18n.text("{label}: {why}", label=i18n.text("Calls come from"), why=inner)
    assert str(said) == "Calls come from: check the number, its country code does not exist"
    assert i18n.tr("fr", "its country code does not exist") in i18n.say("fr", said)
    assert i18n.tr("fr", "Calls come from") in i18n.say("fr", said)


@pytest.mark.parametrize("lang", i18n.LANGUAGES[1:])
def test_what_was_stored_in_english_is_recognised(lang):
    for made in (i18n.text("could not reach the webhook ({kind})", kind="ConnectTimeout"),
                 i18n.text("Slack: {why}", why=i18n.text("the channel no longer exists")),
                 i18n.text("{name} answered HTTP {code}: {why}", name="Twilio", code=401,
                           why=i18n.text("it refused the username, password or number")),
                 i18n.text("Watch check"), i18n.text("the check is paused")):
        assert i18n.stored(lang, str(made)) == i18n.say(lang, made) != str(made)
    assert i18n.stored(lang, "A provider's own words") == "A provider's own words"
    assert i18n.stored("en", "the check is paused") == "the check is paused"
    assert i18n.stored(lang, None) is None


def test_the_delivery_log(client, setup):
    iid = _fire(client, setup)
    incidents.run_due()
    n = SessionLocal.query(Notification).filter_by(incident_id=iid).first()
    n.error = "that phone is unpaired or has no push token"
    n.target = "user ann@example.com (on call) — Pixel (after 5 min)"
    SessionLocal.commit()
    h = bearer(setup["tok"])
    row = client.get(f"/api/v1/incidents/{iid}", headers=h).json["notifications"]
    assert any(x["target"] == n.target and x["error"] == n.error for x in row)
    row = client.get(f"/api/v1/incidents/{iid}", headers={**h, i18n.READER_HEADER: "de"}).json["notifications"]
    x = next(x for x in row if x["id"] == n.id)
    assert x["error"] == i18n.tr("de", n.error)
    assert "ann@example.com" in x["target"] and "Pixel" in x["target"] and "after" not in x["target"]


@pytest.mark.parametrize("target", [
    "user a@b.se", "user a@b.se (team) — Slack", "user a@b.se — text (after 10 min)", "channel ops",
    "user a@b.se (on call) — call (added by c@d.se)"])
def test_a_target_keeps_its_names(target):
    assert incidents.say_target("en", target) == target
    for lang in i18n.LANGUAGES[1:]:
        assert target.split(" ")[1] in incidents.say_target(lang, target)
    assert incidents.say_target("fr", "something older") == "something older"


def test_slack_refuses_in_the_language_of_whoever_clicks(client, setup, fake):
    fake.users["U0ANN"] = {"email": "ann@example.com"}
    from app.models import User
    SessionLocal.get(User, setup["ann"].id).language = "it"
    SessionLocal.commit()
    iid = _fire(client, setup)
    incidents.resolve(iid, "ann@example.com")
    assert i18n.tr("it", "this incident is already resolved") in _cmd("escalate 1")["text"]
    slack.handle_block_action(_click("sh_escalate", iid))
    assert i18n.tr("it", "this incident is already resolved") in fake.of("chat.postEphemeral")[-1]["text"]


def test_the_provider_form(client):
    h = _admin()
    kinds = client.get("/api/v1/phone-providers", headers=h).json["kinds"]
    said = client.get("/api/v1/phone-providers", headers={**h, i18n.READER_HEADER: "es"}).json["kinds"]
    pick = lambda ks: next(f for f in ks[1]["fields"] if f["name"] == "sms_from")["label"]  # noqa: E731
    assert pick(kinds) == "Texts come from" and pick(said) == i18n.tr("es", "Texts come from") != "Texts come from"
