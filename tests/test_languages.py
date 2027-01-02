"""Languages (M8): the person's own choice, and the sign-in page before anybody is known."""
import datetime as dt
import re
from pathlib import Path

import pytest

from app import i18n
from tests.conftest import bearer, make_token, make_user

WEB = Path(__file__).resolve().parents[1] / "web/src/i18n"


def test_language_is_the_persons_own_setting(client):
    tok = bearer(make_token(make_user(email="ann@example.com"), ["alerts:read"]))
    assert client.get("/api/v1/me", headers=tok).json["language"] is None  # = the device's
    assert client.put("/api/v1/me", headers=tok, json={"language": "fr"}).json["language"] == "fr"
    # Another field saved alone leaves it.
    assert client.put("/api/v1/me", headers=tok, json={"name": "Ann"}).json["language"] == "fr"
    assert client.put("/api/v1/me", headers=tok, json={"language": "xx"}).status_code == 422
    assert client.put("/api/v1/me", headers=tok, json={"language": None}).json["language"] is None


@pytest.mark.parametrize("header,lang,button", [
    ("fr-CA,fr;q=0.9,en;q=0.8", "fr", "Se connecter</button>"),
    ("en-GB,en;q=0.9,fr;q=0.1", "en", "Sign in</button>"),
    ("ja", "en", "Sign in</button>"),   # a language we do not have
    (None, "en", "Sign in</button>"),
])
def test_sign_in_page_follows_the_browser(client, header, lang, button):
    r = client.get("/login", headers={"Accept-Language": header} if header else {})
    assert f'<html lang="{lang}">' in r.text and button in r.text
    assert "Accept-Language" in r.headers["Vary"]


def test_sign_in_error_is_translated_and_still_escaped(client):
    r = client.post("/login", headers={"Accept-Language": "fr"},
                    data={"email": "x@example.com", "password": "no", "next": '/"><script>'})
    assert r.status_code == 401 and "E-mail ou mot de passe incorrect." in r.text
    assert "<script>" not in r.text


def test_server_and_web_offer_the_same_languages():
    src = (WEB / "index.ts").read_text()
    web = re.findall(r'code: "(\w+)"', src)
    assert web == list(i18n.LANGUAGES)
    # Every one of them, English apart, has its words in both places.
    for lang in web[1:]:
        assert (WEB / f"{lang}.ts").exists() and i18n._WORDS[lang]
        # French alone writes a space before a colon, so it also has the texts that are only signs.
        worded = [{k for k in i18n._WORDS[x] if re.search(r"[^\W\d_]{2}", re.sub(r"\{\w+\}", "", k))} for x in (lang, "fr")]
        assert worded[0] == worded[1]


def test_dates_and_counts_follow_the_language():
    t = dt.datetime(2026, 12, 3, 14, 30)
    assert i18n.date("de", t) == "Do 3. Dez. 14:30" and i18n.date("it", t) == "gio 03 dic 14:30"
    for lang, zero in (("fr", True), ("pt", True), ("it", False), ("es", False), ("de", False)):
        one, other = i18n._WORDS[lang]["{n} open alerts."]
        assert i18n.tn(lang, "{n} open alert.", "{n} open alerts.", 0) == (one if zero else other).format(n=0)
    for days, months in i18n._DATES.values():
        assert (len(days), len(months)) == (7, 12)


def test_a_slack_forms_title_and_button_are_never_cut():
    """Slack holds 24 characters there; app/slack.py cuts the rest off."""
    src = (Path(i18n.__file__).parent / "slack.py").read_text()
    keys = {k for k in re.findall(r'"([^"\n]+)"', src) if k in i18n._WORDS["fr"]} & {
        "Resolve incident", "Resolve", "Move to another team", "Move", "Add a responder", "Page them", "Silence incident",
        "Silence", "Add a note", "Add", "Cancel", "What fixed it?##title", "Save"}
    assert len(keys) == 13
    for lang in i18n.LANGUAGES[1:]:
        assert not {k: i18n._WORDS[lang][k] for k in keys if len(i18n._WORDS[lang][k]) > 24}
