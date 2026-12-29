"""M7 step 1: status components, their sources, and the observed state."""
import datetime as dt

import pytest

from app import relay, status, watch
from app import alerts as ops
from app.core import status as core
from app.db import SessionLocal
from app.models import Inhibition, Integration, Silence, StatusComponent, StatusSource, now
from tests.conftest import bearer, make_integration, make_token, make_user
from tests.test_watch import FakeWatch, _Resp, fake  # noqa: F401 — `fake` is a fixture

S = "/api/v1/status"
CHECK = "00000001-0000-0000-0000-000000000000"


def m(name, value, regex=False):
    return {"name": name, "value": value, "isRegex": regex, "isEqual": True}


@pytest.fixture()
def h(app):
    return bearer(make_token(make_user("boss@example.com", "admin"), ["alerts:read", "config:write", "status:publish"]))


@pytest.fixture()
def prom(app):
    return make_integration("prometheus")[0].id


def fire(iid, name="PaymentErrors", sev="critical", started_min=10, resolved=False, **labels):
    t = now()
    ops.ingest(SessionLocal.get(Integration, iid), [ops.IncomingAlert(
        labels={"alertname": name, "severity": sev, "service": "payments", **labels},
        annotations={"summary": "errors over 5%"}, starts_at=t - dt.timedelta(minutes=started_min),
        ends_at=t + dt.timedelta(minutes=4), resolved=resolved)])


def page(client, h, name="Shop"):
    r = client.post(f"{S}/pages", json={"name": name}, headers=h)
    assert r.status_code == 201, r.json
    return r.json["id"]


def component(client, h, pid, name="Payments", sources=None, **kw):
    if sources is None:
        sources = [{"kind": "alerts", "matchers": [m("service", "payments")]}]
    r = client.post(f"{S}/pages/{pid}/components", json={"name": name, "sources": sources, **kw}, headers=h)
    assert r.status_code == 201, r.json
    return r.json


def shown(client, h, i=0):
    status.evaluate()
    return client.get(S, headers=h).json["pages"][0]["components"][i]


def ago(iso):
    return (now() - dt.datetime.fromisoformat(iso)).total_seconds()


# --- the rules ------------------------------------------------------------------------------

def test_the_worst_source_wins_and_unknown_is_never_green():
    assert core.worst(["operational", "degraded", "down"]) == "down"
    assert core.worst(["operational", "unknown", "degraded"]) == "degraded"
    assert core.worst(["operational", "unknown"]) == "unknown"
    assert core.worst([]) == "unknown"


@pytest.mark.parametrize("severity,impact,state", [
    ("critical", "auto", "down"), ("high", "auto", "degraded"), ("warning", "auto", "degraded"),
    ("made-up", "auto", "degraded"), ("", "auto", "degraded"), ("info", "auto", None),
    ("info", "down", "down"), ("critical", "degraded", "degraded"),
])
def test_severity_decides_unless_the_source_says(severity, impact, state):
    assert core.alert_state(severity, impact) == state


# --- alerts ---------------------------------------------------------------------------------

def test_an_alert_fails_its_component_and_says_why_and_since_when(client, h, prom):
    c = component(client, h, page(client, h))
    assert c["state"] == "operational" and c["why"] == []
    fire(prom, "Unrelated", service="search")
    assert shown(client, h)["state"] == "operational"

    fire(prom, sev="warning", started_min=10)
    c = shown(client, h)
    assert c["state"] == "degraded"
    assert c["why"][0]["text"] == "PaymentErrors: errors over 5%" and c["why"][0]["alert_id"]
    assert 590 < ago(c["since"]) < 620   # when it began, not when we looked

    fire(prom, "PaymentsGone", sev="critical", started_min=2)
    c = shown(client, h)
    assert c["state"] == "down" and [w["state"] for w in c["why"]] == ["down", "degraded"]
    assert client.get(S, headers=h).json["pages"][0]["state"] == "down"

    fire(prom, sev="warning", resolved=True)
    fire(prom, "PaymentsGone", sev="critical", resolved=True)
    c = shown(client, h)
    assert c["state"] == "operational" and ago(c["since"]) < 10


def test_since_survives_one_cause_being_replaced_by_another(client, h, prom):
    component(client, h, page(client, h))
    fire(prom, "First", started_min=30)
    first = shown(client, h)["since"]
    fire(prom, "Second", started_min=1)
    fire(prom, "First", resolved=True)
    c = shown(client, h)
    assert c["why"][0]["text"].startswith("Second") and c["since"] == first


def test_acknowledged_counts_but_silenced_and_inhibited_do_not(client, h, prom):
    component(client, h, page(client, h))
    fire(prom)
    SessionLocal.query(ops.Occurrence).update({"status": "acknowledged"})
    SessionLocal.commit()
    assert shown(client, h)["state"] == "down"

    sil = Silence(matchers=[m("alertname", "PaymentErrors")], starts_at=now() - dt.timedelta(minutes=1),
                  ends_at=now() + dt.timedelta(hours=1), created_by="t", comment="")
    SessionLocal.add(sil)
    SessionLocal.commit()
    assert shown(client, h)["state"] == "operational"
    SessionLocal.query(Silence).delete()
    SessionLocal.commit()
    assert shown(client, h)["state"] == "down"

    SessionLocal.add(Inhibition(name="i", source_matchers=[m("alertname", "NodeDown")],
                                target_matchers=[m("service", "payments")], equal=[]))
    SessionLocal.commit()
    fire(prom, "NodeDown", service="node")
    assert shown(client, h)["state"] == "operational"


# --- never green without having looked --------------------------------------------------------

def test_no_source_is_unknown(client, h):
    c = component(client, h, page(client, h), sources=[])
    assert c["state"] == "unknown" and c["why"][0]["text"] == "No source yet"


def test_a_state_nobody_refreshes_stops_being_believed(client, h):
    component(client, h, page(client, h))
    assert shown(client, h)["state"] == "operational"
    SessionLocal.query(StatusComponent).update(
        {"observed_at": now() - dt.timedelta(seconds=status.STALE_SECONDS + 5)})
    SessionLocal.commit()
    c = client.get(S, headers=h).json["pages"][0]["components"][0]
    assert c["state"] == "unknown" and "stopped checking" in c["why"][0]["text"]


def test_a_prometheus_that_went_quiet_is_named(client, h, prom):
    assert client.get(S, headers=h).json["silent_integrations"] == []
    SessionLocal.get(Integration, prom).last_watchdog_at = now() - dt.timedelta(hours=2)
    SessionLocal.commit()
    assert client.get(S, headers=h).json["silent_integrations"] == ["prometheus-1"]


# --- watch ------------------------------------------------------------------------------------

def _watch(client, h, **kw):
    return component(client, h, page(client, h), name="Backups",
                     sources=[{"kind": "watch", "watch_check_id": CHECK, **kw}])


def _check(**kw):
    return {"id": CHECK, "name": "nightly backup", "state": "up", "paused": False, "down_since": None, **kw}


def test_a_watch_check_is_asked_at_once_and_followed(client, h, fake):  # noqa: F811
    fake.checks[CHECK] = _check()
    c = _watch(client, h)
    assert c["state"] == "operational" and c["sources"][0]["watch_name"] == "nightly backup"

    fake.checks[CHECK] = _check(state="down", down_since=(now() - dt.timedelta(minutes=7)).isoformat())
    status.refresh_watch()
    c = shown(client, h)
    assert c["state"] == "down" and c["why"][0]["text"] == "nightly backup: not checking in"
    assert 410 < ago(c["since"]) < 430


@pytest.mark.parametrize("check,why", [
    (_check(paused=True), "paused"), (_check(state="new"), "never pinged"), (None, "no longer exists")])
def test_a_check_that_tells_nothing_is_unknown(client, h, fake, check, why):  # noqa: F811
    if check:
        fake.checks[CHECK] = check
    c = _watch(client, h)
    assert c["state"] == "unknown" and why in c["why"][0]["text"]


def test_one_failed_request_keeps_the_last_answer_but_not_for_long(client, h, fake):  # noqa: F811
    fake.checks[CHECK] = _check()
    _watch(client, h)
    fake.reply = _Resp(503, {})
    status.refresh_watch()
    assert shown(client, h)["state"] == "operational"
    SessionLocal.query(StatusSource).update(
        {"watch_seen_at": now() - dt.timedelta(seconds=status.WATCH_STALE_SECONDS + 5)})
    SessionLocal.commit()
    assert shown(client, h)["state"] == "unknown"


def test_the_relay_being_away_does_not_stop_the_alerts(client, h, prom, monkeypatch):
    def away(*a, **kw):
        raise relay.RelayError("away")
    monkeypatch.setattr(watch, "call", away)
    monkeypatch.setattr(status, "_last_watch", 0.0)
    component(client, h, page(client, h), sources=[
        {"kind": "watch", "watch_check_id": CHECK},
        {"kind": "alerts", "matchers": [m("service", "payments")]}])
    fire(prom)
    status.tick()
    assert client.get(S, headers=h).json["pages"][0]["components"][0]["state"] == "down"


def test_the_relay_is_not_asked_when_no_component_uses_it(client, h, fake):  # noqa: F811
    component(client, h, page(client, h))
    status.refresh_watch()
    assert fake.calls == []


# --- editing ----------------------------------------------------------------------------------

def test_everything_can_be_edited(client, h, prom):
    a, b = page(client, h, "Shop"), page(client, h, "Trade")
    one, two = component(client, h, a, "One"), component(client, h, a, "Two", group="Core")
    assert client.put(f"{S}/pages/{a}", json={"name": "Store"}, headers=h).json["name"] == "Store"
    r = client.put(f"{S}/pages/{a}/order", json={"ids": [two["id"], one["id"]]}, headers=h)
    assert [c["name"] for c in r.json["components"]] == ["Two", "One"]

    fire(prom)
    r = client.put(f"{S}/components/{one['id']}", headers=h, json={
        "name": "Uno", "group": "Extra", "page_id": b,
        "sources": [{"kind": "alerts", "impact": "degraded", "matchers": [m("service", "payments")]}]})
    assert r.status_code == 200, r.json
    assert (r.json["name"], r.json["group"], r.json["page_id"], r.json["state"]) == ("Uno", "Extra", b, "degraded")
    assert SessionLocal.query(StatusSource).count() == 2   # replaced, not added

    assert client.delete(f"{S}/components/{two['id']}", headers=h).status_code == 204
    assert client.delete(f"{S}/pages/{b}", headers=h).status_code == 204
    assert SessionLocal.query(StatusComponent).count() == SessionLocal.query(StatusSource).count() == 0


def test_what_is_refused(client, h):
    pid = page(client, h)
    assert client.post(f"{S}/pages", json={"name": "Shop"}, headers=h).status_code == 409
    assert client.post(f"{S}/pages", json={"name": "  "}, headers=h).status_code == 422
    for bad in ({"kind": "alerts", "matchers": []}, {"kind": "watch"}, {"kind": "guess"},
                {"kind": "alerts", "matchers": [m("a", "(", True)]},
                {"kind": "alerts", "impact": "fine", "matchers": [m("a", "b")]}):
        r = client.post(f"{S}/pages/{pid}/components", json={"name": "X", "sources": [bad]}, headers=h)
        assert r.status_code == 422, bad
    c = component(client, h, pid)
    for ids in ([], [c["id"], c["id"]], ["nope"]):
        assert client.put(f"{S}/pages/{pid}/order", json={"ids": ids}, headers=h).status_code == 422
    assert client.get(S, headers=h).json["pages"][0]["components"][0]["name"] == "Payments"


def test_reading_needs_alerts_read_and_editing_config_write(client, h):
    pid = page(client, h)
    c = component(client, h, pid)
    reader = bearer(make_token(make_user("r@example.com", "admin"), ["alerts:read"]))
    other = bearer(make_token(make_user("o@example.com", "admin"), ["oncall:read"]))
    assert client.get(S, headers=reader).status_code == 200
    assert client.get(S, headers=other).status_code == 403
    for call, path in ((client.post, f"{S}/pages"), (client.put, f"{S}/pages/{pid}"),
                       (client.delete, f"{S}/pages/{pid}"), (client.put, f"{S}/pages/{pid}/order"),
                       (client.post, f"{S}/pages/{pid}/components"),
                       (client.put, f"{S}/components/{c['id']}"), (client.delete, f"{S}/components/{c['id']}")):
        assert call(path, json={"name": "x", "ids": []}, headers=reader).status_code == 403
