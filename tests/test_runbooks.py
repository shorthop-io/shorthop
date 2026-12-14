"""AI triage P3 (triage.md): runbooks per alert signature, promoting a suggestion, marks."""
import json

import pytest
from sqlalchemy import select

from app import incidents, insight, slack, triage
from app.db import SessionLocal
from app.models import RunbookVersion, TimelineEvent
from tests.conftest import bearer, make_token, make_user
from tests.test_ingest import PROM, _prom_alert
from tests.test_paging import _incidents, outbox, setup  # noqa: F401 — fixtures


def _fire(client, setup, **labels):
    r = client.post(PROM, json=[_prom_alert(**labels)], headers=bearer(setup["itok"]))
    assert r.status_code == 200, r.data


@pytest.fixture()
def alert(client, setup):
    """A CrashLoop alert routed to the Platform team (ann and bob are members)."""
    _fire(client, setup, pod="a")
    (inc,) = _incidents()
    occ = inc.alerts[0]
    return {**setup, "occ_id": occ.id, "sig": occ.signature, "inc_id": inc.id}


def _tok(user, scopes=("alerts:read", "alerts:write", "oncall:read")):
    return make_token(user, list(scopes))


def _put(client, tok, sig, **body):
    return client.put(f"/api/v1/runbooks/{sig}", headers=bearer(tok), json={"body": "x", **body})


def test_team_member_writes_and_versions_a_runbook(client, alert):
    tok = _tok(alert["ann"])
    r = _put(client, tok, alert["sig"], title="Crash loop", body="1. kubectl logs\n2. raise memory")
    assert r.status_code == 200, r.json
    assert r.json["version"] == 1 and r.json["alertname"] == "CrashLoop" and r.json["can_edit"]
    r = _put(client, tok, alert["sig"], title="Crash loop", body="1. kubectl logs\n2. raise memory")
    assert r.json["version"] == 1, "saving the same text adds no version"
    r = _put(client, tok, alert["sig"], title="Crash loop", body="1. kubectl logs --previous")
    assert r.json["version"] == 2
    assert [v["version"] for v in r.json["versions"]] == [2, 1]
    assert r.json["versions"][1]["body"] == "1. kubectl logs\n2. raise memory"
    assert client.get(f"/api/v1/runbooks/{alert['sig']}", headers=bearer(tok)).json["version"] == 2


def test_only_the_alerts_team_may_edit(client, alert):
    outsider = make_user(email="eve@example.com")
    r = _put(client, _tok(outsider), alert["sig"])
    assert r.status_code == 403 and "team" in r.json["message"]
    viewer = make_user(email="val@example.com", role="viewer")
    assert _put(client, _tok(viewer, ("alerts:read",)), alert["sig"]).status_code == 403
    assert _put(client, alert["tok"], alert["sig"]).status_code == 200   # admin
    # And the alert page says so before anyone tries.
    d = client.get(f"/api/v1/alerts/{alert['occ_id']}", headers=bearer(_tok(outsider))).json
    assert d["runbook_can_edit"] is False and d["runbook"]["body"] == "x"
    d = client.get(f"/api/v1/alerts/{alert['occ_id']}", headers=bearer(_tok(alert["bob"]))).json
    assert d["runbook_can_edit"] is True


def test_an_alert_without_a_team_is_anyones_with_alerts_write(client, setup):
    from app.models import Route
    route = SessionLocal.get(Route, setup["route"]["id"])
    route.team_id = None
    SessionLocal.commit()
    _fire(client, setup, pod="a")
    sig = _incidents()[0].alerts[0].signature
    assert _put(client, _tok(make_user(email="eve@example.com")), sig).status_code == 200


def test_no_runbook_for_a_signature_no_alert_ever_had(client, setup):
    assert _put(client, setup["tok"], "f" * 64).status_code == 404
    assert client.get("/api/v1/runbooks/nope", headers=bearer(setup["tok"])).status_code == 404


def test_empty_runbook_is_refused(client, alert):
    r = _put(client, alert["tok"], alert["sig"], body="   ")
    assert r.status_code == 422


def _suggest(occ_id, text="OOMKilled: raise the memory limit to 256Mi."):
    from app import alerts as alert_ops
    alert_ops.add_note(occ_id, "ai-triage@example.com", text, kind="suggestion")
    SessionLocal.expire_all()
    return SessionLocal.scalar(select(TimelineEvent).where(TimelineEvent.kind == "suggestion")
                               .order_by(TimelineEvent.id.desc()))


def test_promoting_a_suggestion(client, alert):
    ev = _suggest(alert["occ_id"])
    tok = _tok(alert["ann"])
    r = _put(client, tok, alert["sig"], body=ev.detail, source_event_id=ev.id)
    assert r.status_code == 200 and r.json["source_event_id"] == ev.id
    note = SessionLocal.scalar(select(TimelineEvent).where(TimelineEvent.kind == "note"))
    assert note is None, "promoting writes no note: the runbook is the record"
    plain = SessionLocal.scalar(select(TimelineEvent).where(TimelineEvent.kind == "fired"))
    assert _put(client, tok, alert["sig"], body="y", source_event_id=plain.id).status_code == 422


def test_promoting_a_suggestion_from_another_alert_is_refused(client, alert):
    _fire(client, alert, pod="b", namespace="other")   # another signature
    other = [i for i in _incidents() if i.id != alert["inc_id"]][0].alerts[0]
    ev = _suggest(other.id)
    r = _put(client, alert["tok"], alert["sig"], body="z", source_event_id=ev.id)
    assert r.status_code == 422


def test_marks_one_per_person_changeable_and_counted(client, alert):
    ev = _suggest(alert["occ_id"])
    ann, bob = _tok(alert["ann"]), _tok(alert["bob"])
    url = f"/api/v1/suggestions/{ev.id}/mark"
    assert client.post(url, headers=bearer(ann), json={"verdict": "right"}).json == {"right": 1, "wrong": 0, "mine": "right"}
    assert client.post(url, headers=bearer(bob), json={"verdict": "wrong"}).json == {"right": 1, "wrong": 1, "mine": "wrong"}
    assert client.post(url, headers=bearer(ann), json={"verdict": "wrong"}).json["wrong"] == 2
    assert client.post(url, headers=bearer(ann), json={"verdict": None}).json == {"right": 0, "wrong": 1, "mine": None}
    assert client.post(url, headers=bearer(ann), json={"verdict": "maybe"}).status_code == 422
    fired = SessionLocal.scalar(select(TimelineEvent).where(TimelineEvent.kind == "fired"))
    assert client.post(f"/api/v1/suggestions/{fired.id}/mark", headers=bearer(ann),
                       json={"verdict": "right"}).status_code == 404
    d = client.get(f"/api/v1/alerts/{alert['occ_id']}", headers=bearer(bob)).json
    s = next(e for e in d["events"] if e["kind"] == "suggestion")
    assert s["marks"] == {"right": 0, "wrong": 1, "mine": "wrong"} and s["id"] == ev.id
    assert next(e for e in d["events"] if e["kind"] == "fired")["marks"] is None


def test_insight_counts_suggestions_once_and_marks_by_mark(client, alert):
    from app import alerts as alert_ops
    # An incident note lands on every open alert's timeline — still ONE suggestion.
    _fire(client, alert, pod="b")
    incidents.add_note(alert["inc_id"], "ai-triage@example.com", "it is the node", kind="suggestion")
    assert insight.report(7)["suggestions"] == {"written": 1, "right": 0, "wrong": 0, "hit_rate": None}
    ev = SessionLocal.scalar(select(TimelineEvent).where(TimelineEvent.kind == "suggestion"))
    client.post(f"/api/v1/suggestions/{ev.id}/mark", headers=bearer(_tok(alert["ann"])), json={"verdict": "right"})
    client.post(f"/api/v1/suggestions/{ev.id}/mark", headers=bearer(_tok(alert["bob"])), json={"verdict": "wrong"})
    s = insight.report(7)["suggestions"]
    assert s["right"] == 1 and s["wrong"] == 1 and s["hit_rate"] == 0.5
    assert alert_ops  # imported for symmetry with _suggest


def test_runbook_reaches_incident_mcp_slack_and_triage(client, alert, outbox):
    _put(client, alert["tok"], alert["sig"], title="Crash loop", body="raise memory to 256Mi")
    d = client.get(f"/api/v1/incidents/{alert['inc_id']}", headers=bearer(alert["tok"])).json
    assert [r["title"] for r in d["runbooks"]] == ["Crash loop"]
    # MCP
    tok = make_token(alert["ann"], ["alerts:read"])
    rpc = lambda name, args: client.post("/mcp", headers=bearer(tok), json={  # noqa: E731
        "jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}}).json
    out = json.loads(rpc("get_runbook", {"alert_id": alert["occ_id"]})["result"]["content"][0]["text"])
    assert out["found"] and out["body"] == "raise memory to 256Mi"
    out = json.loads(rpc("get_alert", {"alert_id": alert["occ_id"]})["result"]["content"][0]["text"])
    assert out["runbook"]["title"] == "Crash loop" and "runbook_can_edit" not in out
    out = json.loads(rpc("get_runbook", {"signature": "f" * 64})["result"]["content"][0]["text"])
    assert out == {"found": False, "signature": "f" * 64}
    # Slack
    _text, blocks = slack.render(incidents.get(alert["inc_id"]))
    assert any("Runbook — Crash loop" in json.dumps(b, ensure_ascii=False) for b in blocks)
    # The triage agent gets it first, and as a template variable.
    from app.models import Incident, TriageJob
    inc = SessionLocal.get(Incident, alert["inc_id"])
    job = TriageJob(incident_id=inc.id, incident_ids=[inc.id], profile_name="p")
    SessionLocal.add(job)
    SessionLocal.flush()
    body = triage.body(SessionLocal, job, inc, [inc])
    assert list(body["incidents"][0])[0] == "runbooks"
    assert body["incidents"][0]["runbooks"][0]["body"] == "raise memory to 256Mi"
    assert "Crash loop" in body["runbook_text"]
    from app import delivery
    assert json.loads(delivery.render_template('{"r": "{{runbook_text}}"}', body))["r"].startswith("CrashLoop — Crash loop")


def test_every_save_is_kept(client, alert):
    for i in range(3):
        _put(client, alert["tok"], alert["sig"], body=f"v{i}")
    SessionLocal.expire_all()
    assert [v.body for v in SessionLocal.scalars(select(RunbookVersion).order_by(RunbookVersion.version))] == ["v0", "v1", "v2"]
