"""M7 step 2: events and updates, and what leaves this server when a page is public."""
import datetime as dt
import json

import pytest

from app import relay, status_publish
from app import settings as st
from app.db import SessionLocal
from app.models import Incident, StatusEvent, StatusPage, StatusUpdate, now
from tests.conftest import bearer, make_token, make_user
from tests.test_status import S, component, fire, h, page, prom  # noqa: F401 — fixtures

URL = "https://relay.example.test"
KEY = "shr_11111111-2222-3333-4444-555555555555." + "s" * 43


class _Resp:
    def __init__(self, status, body=None):
        self.status_code, self._body = status, body

    def json(self):
        return self._body


class FakeRelay:
    def __init__(self):
        self.calls, self.reply, self.during = [], None, None

    def __call__(self, method, url, json=None, headers=None, **kw):
        assert headers["Authorization"] == f"Bearer {KEY}" and kw["allow_redirects"] is False
        self.calls.append((method, url.removeprefix(URL), json))
        if self.during:
            self.during()
        if self.reply:
            return self.reply
        return _Resp(204) if method == "DELETE" else _Resp(200, {"url": f"https://status.test/{json['slug']}"})


@pytest.fixture()
def net(app, monkeypatch):
    f = FakeRelay()
    monkeypatch.setattr(relay.requests, "request", f)
    st.put({"relay_url": URL, "relay_key": KEY}, "test")
    SessionLocal.commit()
    return f


@pytest.fixture()
def pub(client, h, net):  # noqa: F811
    """A public page with one component, already sent: (page id, component id)."""
    pid = page(client, h)
    cid = component(client, h, pid)["id"]
    r = client.put(f"{S}/pages/{pid}/publication", json={"slug": "acme"}, headers=h)
    assert r.status_code == 200, r.json
    assert r.json["sending"] is True
    assert status_publish.tick() == 1
    return pid, cid


def view(client, h, i=0):  # noqa: F811
    return client.get(S, headers=h).json["pages"][i]


def tell(client, h, pub, **kw):  # noqa: F811
    r = client.post(f"{S}/pages/{pub[0]}/events", headers=h, json={
        "title": "Payments are failing", "impact": "down", "state": "investigating",
        "text": "We are looking into it.", "component_ids": [pub[1]], **kw})
    assert r.status_code == 201, r.json
    return r.json


def due_now():
    SessionLocal.query(StatusPage).update({"next_send_at": now() - dt.timedelta(seconds=1)})
    SessionLocal.commit()


# --- publishing -----------------------------------------------------------------------------

def test_nothing_is_sent_until_a_page_is_published(client, h, net):  # noqa: F811
    component(client, h, page(client, h))
    assert status_publish.tick() == 0 and net.calls == []


def test_a_published_page_is_sent_and_shown_as_live(client, h, net, pub):  # noqa: F811
    method, path, body = net.calls[0]
    assert (method, path) == ("PUT", f"/v1/status-pages/{pub[0]}")
    assert body["slug"] == "acme" and body["components"][0]["state"] == "operational"
    p = view(client, h)
    assert p["public_url"] == "https://status.test/acme" and p["sending"] is False
    assert body["components"][0]["since"]   # no history is claimed from before this
    assert status_publish.tick() == 0   # nothing new


def test_only_what_a_person_published_leaves(client, h, prom, net, pub):  # noqa: F811
    fire(prom, "SecretDbHost", service="payments")
    SessionLocal.add(Incident(id="i" * 36, number=7, group_key="g", title="SecretDbHost down"))
    SessionLocal.commit()
    tell(client, h, pub, incident_id="i" * 36)
    status_publish.tick()
    body = net.calls[-1][2]
    sent = json.dumps(body)
    for secret in ("SecretDbHost", "boss@example.com", "matchers", "i" * 36, "observed"):
        assert secret not in sent
    assert set(body) == {"slug", "revision", "name", "language", "components", "events"}
    assert set(body["events"][0]) == {"id", "kind", "title", "impact", "state", "started_at",
                                      "ended_at", "components", "updates"}
    assert body["events"][0]["updates"][0]["text"] == "We are looking into it."


def test_an_alert_never_changes_the_public_page_but_the_difference_shows(client, h, prom, net, pub):  # noqa: F811
    from app import status
    fire(prom)
    status.evaluate()
    c = view(client, h)["components"][0]
    assert (c["state"], c["public_state"], c["differs"]) == ("down", "operational", True)
    assert status_publish.tick() == 0
    tell(client, h, pub)
    c = view(client, h)["components"][0]
    assert (c["public_state"], c["differs"]) == ("down", False)


def test_every_public_change_is_sent_with_a_higher_revision(client, h, net, pub):  # noqa: F811
    pid, cid = pub
    e = tell(client, h, pub)
    steps = [
        lambda: client.put(f"{S}/pages/{pid}", json={"name": "Store"}, headers=h),
        lambda: client.post(f"{S}/pages/{pid}/components", json={"name": "Search"}, headers=h),
        lambda: client.post(f"{S}/events/{e['id']}/updates", json={"state": "identified", "text": "Found it."}, headers=h),
        lambda: client.put(f"{S}/updates/{e['updates'][0]['id']}", json={"text": "Looking."}, headers=h),
        lambda: client.put(f"{S}/events/{e['id']}", json={"title": "T", "impact": "degraded", "component_ids": [cid]}, headers=h),
        lambda: client.delete(f"{S}/events/{e['id']}", headers=h),
        lambda: client.delete(f"{S}/components/{cid}", headers=h),
    ]
    status_publish.tick()
    last = net.calls[-1][2]["revision"]
    for i, step in enumerate(steps):
        assert step().status_code < 300, i
        assert status_publish.tick() == 1, i
        assert net.calls[-1][2]["revision"] > last, i
        last = net.calls[-1][2]["revision"]
    assert [c["name"] for c in net.calls[-1][2]["components"]] == ["Search"]


def test_an_unchanged_page_is_confirmed_every_ten_minutes(client, h, net, pub):  # noqa: F811
    p = SessionLocal.get(StatusPage, pub[0])
    wait = (p.next_send_at - p.confirmed_at).total_seconds()
    assert wait == status_publish.CONFIRM_SECONDS
    due_now()
    assert status_publish.tick() == 1
    assert net.calls[0][2]["revision"] == net.calls[1][2]["revision"]


def test_a_failed_send_is_tried_again_and_says_why(client, h, net, pub):  # noqa: F811
    tell(client, h, pub)
    net.reply = _Resp(503, {})
    assert status_publish.tick() == 0
    p = view(client, h)
    assert p["sending"] is True and "503" in p["send_error"]
    assert status_publish.tick() == 0 and len(net.calls) == 2   # not hammered
    net.reply = None
    due_now()
    assert status_publish.tick() == 1
    p = view(client, h)
    assert p["sending"] is False and p["send_error"] is None


def test_a_refusal_is_shown_in_the_relays_words_and_a_change_is_sent_at_once(client, h, net, pub):  # noqa: F811
    net.reply = _Resp(409, {"message": "that address is taken"})
    client.put(f"{S}/pages/{pub[0]}/publication", json={"slug": "other"}, headers=h)
    status_publish.tick()
    assert view(client, h)["send_error"] == "that address is taken"
    net.reply = None
    client.put(f"{S}/pages/{pub[0]}/publication", json={"slug": "another"}, headers=h)
    assert status_publish.tick() == 1


def test_a_change_made_while_sending_is_sent_too(client, h, net, pub):  # noqa: F811
    tell(client, h, pub)

    def edit():
        net.during = None
        p = SessionLocal.get(StatusPage, pub[0])
        p.name = "Changed meanwhile"
        status_publish.touch(p)
        SessionLocal.commit()
    net.during = edit
    status_publish.tick()
    assert view(client, h)["sending"] is True
    status_publish.tick()
    assert net.calls[-1][2]["name"] == "Changed meanwhile" and view(client, h)["sending"] is False


def test_taking_a_page_down_waits_for_the_relay_before_it_can_be_deleted(client, h, net, pub):  # noqa: F811
    url = f"{S}/pages/{pub[0]}"
    assert client.delete(url, headers=h).status_code == 409
    net.reply = _Resp(503, {})
    r = client.delete(f"{url}/publication", headers=h)
    assert r.json["withdrawing"] is True and r.json["published"] is False
    status_publish.tick()
    assert client.delete(url, headers=h).status_code == 409   # still public
    net.reply = None
    due_now()
    assert status_publish.tick() == 1 and net.calls[-1][0] == "DELETE"
    assert view(client, h)["withdrawing"] is False
    due_now_ids = SessionLocal.query(StatusPage).filter(StatusPage.next_send_at.is_not(None)).count()
    assert due_now_ids == 0
    assert client.delete(url, headers=h).status_code == 204


def test_what_cannot_be_published(client, h, app):  # noqa: F811
    pid = page(client, h)
    put = lambda slug: client.put(f"{S}/pages/{pid}/publication", json={"slug": slug}, headers=h)  # noqa: E731
    assert "push relay" in put("acme").json["message"]
    st.put({"relay_url": URL, "relay_key": KEY}, "test")
    SessionLocal.commit()
    assert put("acme").status_code == 409   # empty page
    component(client, h, pid)
    for bad in ("ab", "Acme", "a/b", "-ab", "ab-", "a" * 41, "a.b"):
        assert put(bad).status_code == 422, bad
    r = client.post(f"{S}/pages/{pid}/events", headers=h, json={
        "title": "x", "impact": "none", "state": "investigating", "text": "x", "component_ids": []})
    assert r.status_code == 409


# --- events ---------------------------------------------------------------------------------

def test_an_event_runs_its_course(client, h, pub):  # noqa: F811
    e = tell(client, h, pub)
    post = lambda **b: client.post(f"{S}/events/{e['id']}/updates", json=b, headers=h).json  # noqa: E731
    assert post(state="monitoring", text="Fixed, watching.", impact="degraded")["impact"] == "degraded"
    assert view(client, h)["components"][0]["public_state"] == "degraded"
    done = post(state="resolved", text="All good.")
    assert [u["impact"] for u in done["updates"]] == ["down", "degraded", "degraded"]   # history kept
    assert done["ended_at"] and [u["state"] for u in done["updates"]] == ["investigating", "monitoring", "resolved"]
    assert view(client, h)["components"][0]["public_state"] == "operational"
    assert post(state="investigating", text="It is back.")["ended_at"] is None
    last = post(state="resolved", text="Now.")["updates"][-1]
    back = client.delete(f"{S}/updates/{last['id']}", headers=h).json   # undo the resolve
    assert back["state"] == "investigating" and back["ended_at"] is None


def test_the_last_update_cannot_be_deleted_but_the_event_can(client, h, pub):  # noqa: F811
    e = tell(client, h, pub)
    assert client.delete(f"{S}/updates/{e['updates'][0]['id']}", headers=h).status_code == 409
    assert client.delete(f"{S}/events/{e['id']}", headers=h).status_code == 204
    assert SessionLocal.query(StatusUpdate).count() == 0


def test_an_event_names_components_of_its_own_page(client, h, pub):  # noqa: F811
    other = component(client, h, page(client, h, "Trade"))["id"]
    base = {"title": "x", "impact": "down", "state": "investigating", "text": "x"}
    for ids in ([other], [], ["nope"]):
        r = client.post(f"{S}/pages/{pub[0]}/events", json={**base, "component_ids": ids}, headers=h)
        assert r.status_code == 422, ids


def test_events_about_an_incident_are_found_from_it(client, h, pub):  # noqa: F811
    SessionLocal.add(Incident(id="i" * 36, number=7, group_key="g", title="t"))
    SessionLocal.commit()
    e = tell(client, h, pub, incident_id="i" * 36)
    r = client.get(f"{S}/events?incident_id={'i' * 36}", headers=h).json
    assert [x["id"] for x in r] == [e["id"]] and r[0]["incidents"][0]["number"] == 7


def test_old_history_is_left_out_but_an_old_open_event_never_is(client, h, net, pub):  # noqa: F811
    old, still = tell(client, h, pub), tell(client, h, pub)
    long_ago = now() - dt.timedelta(days=200)
    SessionLocal.query(StatusEvent).update({"started_at": long_ago})
    SessionLocal.query(StatusEvent).filter(StatusEvent.id == old["id"]).update({"ended_at": long_ago})
    SessionLocal.commit()
    assert [e["id"] for e in view(client, h)["events"]] == [still["id"]]


def test_posting_takes_status_publish_and_nothing_more(client, h, pub):  # noqa: F811
    support = bearer(make_token(make_user("s@example.com", "responder"), ["alerts:read", "status:publish"]))
    reader = bearer(make_token(make_user("r@example.com", "responder"), ["alerts:read", "alerts:write"]))
    e = tell(client, support, pub)
    u = e["updates"][0]["id"]
    assert client.put(f"{S}/pages/{pub[0]}/publication", json={"slug": "x-y"}, headers=support).status_code == 403
    assert client.delete(f"{S}/pages/{pub[0]}/publication", headers=support).status_code == 403
    for call, path in ((client.post, f"{S}/pages/{pub[0]}/events"), (client.put, f"{S}/events/{e['id']}"),
                       (client.delete, f"{S}/events/{e['id']}"), (client.post, f"{S}/events/{e['id']}/updates"),
                       (client.put, f"{S}/updates/{u}"), (client.delete, f"{S}/updates/{u}")):
        assert call(path, json={}, headers=reader).status_code == 403, path


def test_a_component_named_in_updates_does_not_change_page(client, h, pub):  # noqa: F811
    tell(client, h, pub)
    b = page(client, h, "Trade")
    r = client.put(f"{S}/components/{pub[1]}", json={"name": "P", "page_id": b, "sources": []}, headers=h)
    assert r.status_code == 409


def test_the_address_is_chosen_when_the_page_is_created(client, h, net):  # noqa: F811
    r = client.post(f"{S}/pages", json={"name": "Shop", "slug": "acme"}, headers=h)
    assert r.status_code == 201 and r.json["slug"] == "acme" and r.json["published"] is False
    assert status_publish.tick() == 0 and net.calls == []   # remembered, not published
    assert client.post(f"{S}/pages", json={"name": "B", "slug": "No Good"}, headers=h).status_code == 422


def test_where_pages_are_hosted(client, h, net):  # noqa: F811
    net.reply = _Resp(200, {"url": "https://status.test"})
    assert client.get(f"{S}/hosting", headers=h).json == {"url": "https://status.test", "problem": None}
    net.reply = _Resp(200, {"url": "javascript:alert(1)"})
    assert client.get(f"{S}/hosting", headers=h).json["url"] is None
    for status in (404, 500):
        net.reply = _Resp(status, {})
        r = client.get(f"{S}/hosting", headers=h)
        assert r.status_code == 200 and r.json["url"] is None and r.json["problem"]


def test_a_page_has_its_own_language(client, h, net, pub):  # noqa: F811
    """Not the editor's, and not translated by us: it only goes along with the snapshot."""
    assert net.calls[-1][2]["language"] == "en"
    put = lambda **b: client.put(f"{S}/pages/{pub[0]}", json={"name": "Shop", **b}, headers=h)  # noqa: E731
    assert put(language="fr").json["language"] == "fr"
    assert status_publish.tick() == 1 and net.calls[-1][2]["language"] == "fr"
    assert put().json["language"] == "fr"   # an older client that does not know of it
    assert put(language="sv").status_code == 422


def test_a_new_page_starts_in_the_installations_language(client, h, app):  # noqa: F811
    st.put({"default_language": "it"}, "test")
    SessionLocal.commit()
    new = lambda **b: client.post(f"{S}/pages", json=b, headers=h).json["language"]  # noqa: E731
    assert new(name="A") == "it" and new(name="B", language="de") == "de"
