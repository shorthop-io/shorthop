"""AI triage P1 (triage.md): the switch on the route, the job queue, the triage loop."""
import datetime as dt

import pytest
from sqlalchemy import select

from app import config as cfg
from app import delivery, incidents, scheduler, triage
from app.db import SessionLocal
from app.models import EscalationPolicy, Route, TimelineEvent, TriageJob, aware, now
from tests.conftest import bearer, make_token, make_user
from tests.test_ingest import PROM, _prom_alert
from tests.test_paging import _incidents, _notes, outbox, setup  # noqa: F401 — fixtures


@pytest.fixture()
def agent(client, setup):
    """A webhook channel for the agent and a triage profile using it."""
    tok = setup["tok"]
    ch = client.post("/api/v1/channels", headers=bearer(tok), json={
        "name": "ai triage", "kind": "webhook",
        "config": {"url": "https://agent.example.com/triage"}}).json
    # Window 0: these tests are about the queue, not the burst (see the P2 tests below).
    prof = client.post("/api/v1/triage-profiles", headers=bearer(tok), json={
        "name": "our agent", "channel_id": ch["id"], "collection_window_s": 0})
    assert prof.status_code == 201, prof.json
    return {"channel": ch, "profile": prof.json}


def _switch_on(client, setup, profile_id):
    r = setup["route"]
    body = {k: r[k] for k in ("name", "matchers", "integration_ids", "team_id",
                              "escalation_policy_id", "group_by", "notify_resolved", "enabled")}
    resp = client.put(f"/api/v1/routes/{r['id']}", headers=bearer(setup["tok"]),
                      json={**body, "triage_profile_id": profile_id})
    assert resp.status_code == 200, resp.json
    return resp.json


def _jobs():
    SessionLocal.expire_all()
    return SessionLocal.scalars(select(TriageJob).order_by(TriageJob.created_at)).all()


def _fire(client, setup, **labels):
    resp = client.post(PROM, json=[_prom_alert(**labels)], headers=bearer(setup["itok"]))
    assert resp.status_code in (200, 202), resp.data


def test_route_with_triage_queues_one_job_per_incident(client, setup, agent):
    assert _switch_on(client, setup, agent["profile"]["id"])["triage_profile_id"] == agent["profile"]["id"]
    _fire(client, setup, pod="a")
    _fire(client, setup, pod="b")          # same group → same incident, no second job
    (inc,) = _incidents()
    (job,) = _jobs()
    assert job.incident_id == inc.id and job.status == "pending"
    assert job.incident_ids == [inc.id] and job.profile_name == "our agent"


def test_route_without_triage_queues_nothing(client, setup, agent):
    _fire(client, setup, pod="a")
    assert _incidents() and not _jobs()


def test_disabled_profile_queues_nothing(client, setup, agent):
    _switch_on(client, setup, agent["profile"]["id"])
    client.put(f"/api/v1/triage-profiles/{agent['profile']['id']}", headers=bearer(setup["tok"]),
               json={"name": "our agent", "channel_id": agent["channel"]["id"], "enabled": False,
                     "collection_window_s": 0})
    _fire(client, setup, pod="a")
    assert not _jobs()


def test_triage_sends_the_incident_with_event_triage(client, setup, agent, outbox):
    _switch_on(client, setup, agent["profile"]["id"])
    _fire(client, setup, pod="a")
    assert triage.run_due() == 1
    (url, body, secret) = outbox["webhook"][-1]
    assert url == "https://agent.example.com/triage" and secret.startswith("shs_")
    assert body["event"] == "triage" and body["incident"]["number"] == 1
    assert body["triage"]["profile"] == "our agent" and body["alerts"][0]["labels"]["pod"] == "a"
    (job,) = _jobs()
    assert job.status == "done" and job.finished_at is not None
    events = SessionLocal.scalars(select(TimelineEvent).where(TimelineEvent.kind == "triage")).all()
    assert [e.detail for e in events] == ["sent to our agent for triage"]
    assert triage.run_due() == 0   # done means done


def test_triage_is_not_in_the_dispatch_loop(client, setup, agent, monkeypatch, outbox):
    """The page must not wait for the agent: dispatch neither runs nor blocks on triage."""
    _switch_on(client, setup, agent["profile"]["id"])
    called = []
    monkeypatch.setattr(triage, "run_due", lambda *a, **k: called.append(1) or 0)
    _fire(client, setup, pod="a")
    scheduler.dispatch()
    assert not called
    assert outbox["email"], "the page went out"  # step 1 pages ann by email
    assert _jobs()[0].status == "pending"


def test_a_failing_agent_never_stops_the_page(client, setup, agent, monkeypatch, outbox):
    _switch_on(client, setup, agent["profile"]["id"])

    def down(config, body, secret):
        if body.get("event") == "triage":
            raise delivery.DeliveryError("could not reach the webhook (ConnectTimeout)")
        outbox["webhook"].append((config["url"], body, secret))
    monkeypatch.setattr(delivery, "send_webhook", down)
    _fire(client, setup, pod="a")
    triage.run_due()
    incidents.run_due()
    delivery.deliver_pending()
    assert [n.status for n in _notes("triggered")] == ["sent"]
    (job,) = _jobs()
    assert job.status == "pending" and job.attempts == 1 and "ConnectTimeout" in job.error
    assert aware(job.not_before) > now(), "backed off, not retried every tick"


def test_failure_is_retried_then_failed_and_said_on_the_timeline(client, setup, agent, monkeypatch):
    _switch_on(client, setup, agent["profile"]["id"])
    monkeypatch.setattr(cfg, "DELIVERY_MAX_ATTEMPTS", 2)

    def boom(config, body, secret):
        raise delivery.DeliveryError("webhook answered HTTP 500")
    monkeypatch.setattr(delivery, "send_webhook", boom)
    _fire(client, setup, pod="a")
    for _ in range(2):
        job = _jobs()[0]
        job.not_before = now() - dt.timedelta(seconds=1)
        SessionLocal.commit()
        triage.run_due()
    (job,) = _jobs()
    assert job.status == "failed" and job.attempts == 2 and "HTTP 500" in job.error
    ev = SessionLocal.scalar(select(TimelineEvent).where(TimelineEvent.kind == "triage"))
    assert ev.detail.startswith("triage failed (our agent)")


def test_unexpected_error_backs_off(client, setup, agent, monkeypatch):
    _switch_on(client, setup, agent["profile"]["id"])

    def bug(config, body, secret):
        raise RuntimeError("boom")
    monkeypatch.setattr(delivery, "send_webhook", bug)
    _fire(client, setup, pod="a")
    triage.run_due()
    (job,) = _jobs()
    assert job.status == "pending" and job.attempts == 1 and aware(job.not_before) > now()


def test_resolved_before_it_ran_is_skipped(client, setup, agent, outbox):
    _switch_on(client, setup, agent["profile"]["id"])
    _fire(client, setup, pod="a")
    (inc,) = _incidents()
    incidents.resolve(inc.id, "ann@example.com")
    triage.run_due()
    (job,) = _jobs()
    assert job.status == "skipped" and job.error == "resolved before triage ran"
    assert not [b for (_u, b, _s) in outbox["webhook"] if b.get("event") == "triage"]


def test_profile_switched_off_after_queueing_skips(client, setup, agent, outbox):
    _switch_on(client, setup, agent["profile"]["id"])
    _fire(client, setup, pod="a")
    client.put(f"/api/v1/triage-profiles/{agent['profile']['id']}", headers=bearer(setup["tok"]),
               json={"name": "our agent", "channel_id": agent["channel"]["id"], "enabled": False,
                     "collection_window_s": 0})
    triage.run_due()
    (job,) = _jobs()
    assert job.status == "skipped" and "switched off" in job.error


def test_incident_detail_shows_triage(client, setup, agent, outbox):
    _switch_on(client, setup, agent["profile"]["id"])
    _fire(client, setup, pod="a")
    (inc,) = _incidents()
    d = client.get(f"/api/v1/incidents/{inc.id}", headers=bearer(setup["tok"])).json
    assert d["triage_jobs"][0]["status"] == "pending" and d["triage_jobs"][0]["profile_name"] == "our agent"
    triage.run_due()
    d = client.get(f"/api/v1/incidents/{inc.id}", headers=bearer(setup["tok"])).json
    assert d["triage_jobs"][0]["status"] == "done"


def test_profile_validation_and_guards(client, setup, agent):
    tok = setup["tok"]
    email = client.post("/api/v1/channels", headers=bearer(tok), json={
        "name": "mailbox", "kind": "email", "config": {"to": ["ops@example.com"]}}).json
    r = client.post("/api/v1/triage-profiles", headers=bearer(tok),
                    json={"name": "x", "channel_id": email["id"]})
    assert r.status_code == 422 and "webhook" in r.json["message"]
    r = client.post("/api/v1/triage-profiles", headers=bearer(tok), json={"name": "x"})
    assert r.status_code == 422
    r = client.post("/api/v1/triage-profiles", headers=bearer(tok),
                    json={"name": "our agent", "channel_id": agent["channel"]["id"]})
    assert r.status_code == 409
    r = client.post("/api/v1/triage-profiles", headers=bearer(tok),
                    json={"name": "x", "mode": "builtin", "channel_id": agent["channel"]["id"]})
    assert r.status_code == 422   # not until P4
    _switch_on(client, setup, agent["profile"]["id"])
    r = client.delete(f"/api/v1/triage-profiles/{agent['profile']['id']}", headers=bearer(tok))
    assert r.status_code == 409 and "crashloops" in r.json["message"]
    r = client.delete(f"/api/v1/channels/{agent['channel']['id']}", headers=bearer(tok))
    assert r.status_code == 409 and "our agent" in r.json["message"]
    listed = client.get("/api/v1/triage-profiles", headers=bearer(tok)).json
    assert listed[0]["routes"] == ["crashloops"] and listed[0]["channel_name"] == "ai triage"


def test_route_rejects_unknown_profile(client, setup):
    r = setup["route"]
    resp = client.put(f"/api/v1/routes/{r['id']}", headers=bearer(setup["tok"]), json={
        "name": r["name"], "matchers": r["matchers"], "triage_profile_id": "nope"})
    assert resp.status_code == 422


def test_responder_cannot_manage_profiles(client, setup, agent):
    tok = make_token(make_user(email="eve@example.com"), ["alerts:read", "alerts:write", "oncall:read"])
    r = client.post("/api/v1/triage-profiles", headers=bearer(tok),
                    json={"name": "x", "channel_id": agent["channel"]["id"]})
    assert r.status_code == 403
    assert client.get("/api/v1/triage-profiles", headers=bearer(tok)).status_code == 200


def _old_setup(client, setup):
    """Today's documented setup: the AI triage preset channel in the policy's first step."""
    tok = setup["tok"]
    ch = client.post("/api/v1/channels", headers=bearer(tok), json={
        "name": "agent", "kind": "webhook", "config": {
            "url": "https://agent.example.com/in", "events": ["triggered"],
            "body_template": '{"incident_id": "{{incident_id}}", "alerts": "{{alerts_text}}"}'}}).json
    pol = setup["policy"]
    steps = [dict(s) for s in pol["steps"]]
    steps[0] = {**steps[0], "targets": steps[0]["targets"] + [{"type": "channel", "id": ch["id"]}]}
    resp = client.put(f"/api/v1/escalation-policies/{pol['id']}", headers=bearer(tok),
                      json={"name": pol["name"], "steps": steps})
    assert resp.status_code == 200, resp.json
    return ch


def test_legacy_setup_is_found_and_moved_onto_the_route(client, setup, outbox):
    tok = setup["tok"]
    ch = _old_setup(client, setup)
    (row,) = client.get("/api/v1/triage-profiles/legacy", headers=bearer(tok)).json
    assert row["channel_id"] == ch["id"] and row["routes"] == ["crashloops"] and not row["only_target"]
    out = client.post("/api/v1/triage-profiles/adopt", headers=bearer(tok),
                      json={"policy_id": row["policy_id"], "channel_id": ch["id"]}).json
    assert out["profile_created"] and out["routes_switched"] == ["crashloops"]
    assert client.get("/api/v1/triage-profiles/legacy", headers=bearer(tok)).json == []
    SessionLocal.expire_all()
    pol = SessionLocal.get(EscalationPolicy, setup["policy"]["id"])
    assert all(t["type"] != "channel" for t in pol.steps[0]["targets"])
    assert SessionLocal.get(Route, setup["route"]["id"]).triage_profile_id == out["profile_id"]
    # Now triaged ONCE, by the queue — not also by the escalation step.
    _fire(client, setup, pod="a")
    incidents.run_due()
    delivery.deliver_pending()
    for j in _jobs():   # the adopted profile has the default 60 s window
        j.not_before = now() - dt.timedelta(seconds=1)
    SessionLocal.commit()
    triage.run_due()
    events = [b["event"] for (u, b, _s) in outbox["webhook"] if u == "https://agent.example.com/in"]
    assert events == ["triage"]


def test_adopt_refuses_to_leave_step_one_empty(client, setup):
    tok = setup["tok"]
    ch = _old_setup(client, setup)
    pol = setup["policy"]
    steps = [dict(s) for s in pol["steps"]]
    steps[0] = {**steps[0], "targets": [{"type": "channel", "id": ch["id"]}]}
    client.put(f"/api/v1/escalation-policies/{pol['id']}", headers=bearer(tok),
               json={"name": pol["name"], "steps": steps})
    (row,) = client.get("/api/v1/triage-profiles/legacy", headers=bearer(tok)).json
    assert row["only_target"]
    r = client.post("/api/v1/triage-profiles/adopt", headers=bearer(tok),
                    json={"policy_id": pol["id"], "channel_id": ch["id"]})
    assert r.status_code == 409 and "nobody would be paged" in r.json["message"]
    SessionLocal.expire_all()
    assert SessionLocal.get(Route, setup["route"]["id"]).triage_profile_id is None


# --- P2: bursts ---------------------------------------------------------------------------

from app.core import triage_context as tc  # noqa: E402
from app.models import Incident  # noqa: E402


@pytest.fixture()
def burst(client, setup, agent):
    """Two teams, two routes, ONE profile with a 60 s window: Platform takes CrashLoop (the
    setup route), Infra takes NodeDown."""
    tok = setup["tok"]
    infra = client.post("/api/v1/teams", headers=bearer(tok), json={"slug": "infra", "name": "Infra"}).json
    client.put(f"/api/v1/triage-profiles/{agent['profile']['id']}", headers=bearer(tok), json={
        "name": "our agent", "channel_id": agent["channel"]["id"], "collection_window_s": 60})
    _switch_on(client, setup, agent["profile"]["id"])
    nodes = client.post("/api/v1/routes", headers=bearer(tok), json={
        "name": "nodes", "matchers": [{"name": "alertname", "value": "NodeDown"}],
        "team_id": infra["id"], "group_by": ["alertname", "node"],
        "triage_profile_id": agent["profile"]["id"]}).json
    return {**setup, "infra": infra, "nodes": nodes, "profile": agent["profile"], "channel": agent["channel"]}


def _due(job_id=None):
    for j in _jobs():
        if j.status == "pending" and (job_id is None or j.id == job_id):
            j.not_before = now() - dt.timedelta(seconds=1)
    SessionLocal.commit()


def _node_down(client, setup, node="worker-3", severity="critical"):
    # No namespace: a node alert has none.
    _fire(client, setup, alertname="NodeDown", node=node, severity=severity, pod="", namespace="")


def test_related_incidents_on_two_teams_are_one_burst(client, burst, outbox):
    _fire(client, burst, pod="a", node="worker-3", severity="warning")     # Platform, #1
    _node_down(client, burst)                                              # Infra, #2
    jobs = _jobs()
    pending = [j for j in jobs if j.status == "pending"]
    merged = [j for j in jobs if j.status == "merged"]
    assert len(pending) == 1 and len(merged) == 1
    assert merged[0].merged_into_id == pending[0].id and "node=worker-3" in merged[0].why
    assert len(pending[0].incident_ids) == 2
    assert triage.run_due() == 0, "the window is still open"
    _due()
    assert triage.run_due() == 1
    sent = [b for (_u, b, _s) in outbox["webhook"] if b.get("event") == "triage"]
    assert len(sent) == 1, "one triage for the burst"
    b = sent[0]
    one, two = _incidents()
    # The critical NodeDown is the primary even though it opened second.
    assert b["incident"]["id"] == two.id and b["triage"]["incident_count"] == 2
    assert [i["number"] for i in b["incidents"]] == [2, 1] and b["incidents"][0]["primary"]
    assert b["incidents"][0]["team"] == "Infra" and b["incidents"][1]["team"] == "Platform"
    assert "#1 [Platform]" in b["burst_text"] and "#2 [Infra]" in b["burst_text"]
    # Rows swapped: each incident still finds its own row, the job is on the primary.
    SessionLocal.expire_all()
    job = SessionLocal.get(TriageJob, pending[0].id)
    assert job.incident_id == two.id and job.status == "done"
    row = SessionLocal.get(TriageJob, merged[0].id)
    assert row.incident_id == one.id and "more urgent" in row.why
    pointer = [e.detail for o in SessionLocal.get(Incident, one.id).alerts for e in o.events if e.kind == "triage"]
    assert pointer == ["part of a burst of 2 incidents — triage is on #2 (owned by Infra)"]
    detail = client.get(f"/api/v1/incidents/{one.id}", headers=bearer(burst["tok"])).json
    assert detail["triage_jobs"][0]["status"] == "merged"
    assert detail["triage_jobs"][0]["merged_into_number"] == 2
    detail = client.get(f"/api/v1/incidents/{two.id}", headers=bearer(burst["tok"])).json
    assert detail["triage_jobs"][0]["burst"] == [{"id": one.id, "number": 1}]


def test_unrelated_incident_gets_its_own_triage(client, burst, outbox):
    _fire(client, burst, pod="a", node="worker-3")
    _node_down(client, burst, node="worker-9")
    assert len([j for j in _jobs() if j.status == "pending"]) == 2
    _due()
    assert triage.run_due() == 2


def test_other_profile_is_never_merged_but_also_never_listed(client, burst, outbox):
    """A profile is a choice of where alert text may go: a burst never crosses it."""
    tok = burst["tok"]
    other = client.post("/api/v1/channels", headers=bearer(tok), json={
        "name": "other agent", "kind": "webhook", "config": {"url": "https://other.example.com/in"}}).json
    prof = client.post("/api/v1/triage-profiles", headers=bearer(tok), json={
        "name": "other", "channel_id": other["id"]}).json
    n = burst["nodes"]
    client.put(f"/api/v1/routes/{n['id']}", headers=bearer(tok), json={
        "name": n["name"], "matchers": n["matchers"], "team_id": n["team_id"],
        "group_by": n["group_by"], "triage_profile_id": prof["id"]})
    _fire(client, burst, pod="a", node="worker-3")
    _node_down(client, burst)
    assert not [j for j in _jobs() if j.status == "merged"]
    _due()
    triage.run_due()
    bodies = {u: b for (u, b, _s) in outbox["webhook"] if b.get("event") == "triage"}
    assert bodies["https://agent.example.com/triage"]["related_recent"] == []
    assert bodies["https://other.example.com/in"]["related_recent"] == []


def test_recent_unmerged_incidents_of_the_profile_are_context(client, burst, outbox):
    _fire(client, burst, pod="a", node="worker-3")
    _node_down(client, burst, node="worker-9")
    _due()
    triage.run_due()
    bodies = [b for (_u, b, _s) in outbox["webhook"] if b.get("event") == "triage"]
    assert sorted(len(b["related_recent"]) for b in bodies) == [1, 1]


def test_fires_together_history_merges_without_shared_labels(client, burst, outbox, monkeypatch):
    _fire(client, burst, pod="a")
    crash = _incidents()[0].alerts[0].signature
    monkeypatch.setattr(triage, "_pairs", {})   # no history yet
    _node_down(client, burst, node="worker-9")
    assert len([j for j in _jobs() if j.status == "pending"]) == 2   # no history: separate
    node_sig = [i for i in _incidents() if i.number == 2][0].alerts[0].signature
    assert node_sig != crash
    # Same storm again, now with history saying they fire together 80% of the time.
    for inc in _incidents():
        incidents.resolve(inc.id, "ann@example.com")
    triage.run_due()
    monkeypatch.setattr(triage, "_pairs", {frozenset((crash, node_sig)): 0.8})
    _fire(client, burst, pod="b")
    _node_down(client, burst, node="worker-9")
    merged = [j for j in _jobs() if j.status == "merged"]
    assert len(merged) == 1 and "fires together (80%)" in merged[0].why


def test_threshold_zero_switches_history_off(client, burst, outbox, monkeypatch):
    tok = burst["tok"]
    client.put(f"/api/v1/triage-profiles/{burst['profile']['id']}", headers=bearer(tok), json={
        "name": "our agent", "channel_id": burst["channel"]["id"], "related_threshold": 0})
    _fire(client, burst, pod="a")
    _node_down(client, burst, node="worker-9")
    crash, node = [i.alerts[0].signature for i in _incidents()]
    for inc in _incidents():
        incidents.resolve(inc.id, "ann@example.com")
    monkeypatch.setattr(triage, "_pairs", {frozenset((crash, node)): 1.0})
    _fire(client, burst, pod="b")
    _node_down(client, burst, node="worker-9")
    assert not [j for j in _jobs() if j.status == "merged"]


def test_a_burst_whose_incidents_all_resolved_is_skipped(client, burst, outbox):
    _fire(client, burst, pod="a", node="worker-3")
    _node_down(client, burst)
    for inc in _incidents():
        incidents.resolve(inc.id, "ann@example.com")
    _due()
    triage.run_due()
    assert [j.status for j in _jobs() if j.merged_into_id is None] == ["skipped"]


def test_a_job_being_retried_takes_no_new_members(client, burst, monkeypatch):
    def boom(config, body, secret):
        raise delivery.DeliveryError("webhook answered HTTP 502")
    monkeypatch.setattr(delivery, "send_webhook", boom)
    _fire(client, burst, pod="a", node="worker-3")
    _due()
    triage.run_due()
    _node_down(client, burst)
    assert not [j for j in _jobs() if j.status == "merged"]


def test_merging_extends_the_window_but_never_past_the_maximum(client, burst):
    _fire(client, burst, pod="a", node="worker-3")
    (job,) = _jobs()
    first = aware(job.not_before)
    _node_down(client, burst)
    SessionLocal.expire_all()
    job = SessionLocal.get(TriageJob, job.id)
    assert aware(job.not_before) >= first
    assert aware(job.not_before) <= aware(job.created_at) + dt.timedelta(seconds=180)


def test_body_template_reads_the_burst(client, burst, outbox):
    body = {"event": "triage", "incident": {"id": "x"}, "alerts": [],
            "incidents": [{"number": 2}, {"number": 1}], "burst_text": "#2 [Infra] NodeDown\n#1 x"}
    out = delivery.render_template('{"b": "{{burst_text}}", "n": "{{incident_count}}"}', body)
    import json
    assert json.loads(out) == {"b": "#2 [Infra] NodeDown\n#1 x", "n": "2"}


def test_profile_window_and_label_validation(client, burst):
    tok, pid, cid = burst["tok"], burst["profile"]["id"], burst["channel"]["id"]
    put = lambda **kw: client.put(f"/api/v1/triage-profiles/{pid}", headers=bearer(tok),  # noqa: E731
                                  json={"name": "our agent", "channel_id": cid, **kw})
    assert put(collection_window_s=120, max_window_s=60).status_code == 422
    assert put(merge_labels=["node", "bad-label"]).status_code == 422
    assert put(related_threshold=1.5).status_code == 422
    r = put(merge_labels=["node", " node", "cluster"])
    assert r.status_code == 200 and r.json["merge_labels"] == ["node", "cluster"]
    r = put(merge_labels=list(tc.DEFAULT_MERGE_LABELS))
    assert r.json["merge_labels"] == tc.DEFAULT_MERGE_LABELS
    SessionLocal.expire_all()
    from app.models import TriageProfile
    assert SessionLocal.get(TriageProfile, pid).merge_labels is None   # "the defaults", not a copy
    r = put(merge_labels=[])
    assert r.json["merge_labels"] == []


# --- the pure rules -----------------------------------------------------------------------

T0 = dt.datetime(2026, 11, 1, 12, 0, tzinfo=dt.timezone.utc)


def _v(n, rank=4, minutes=0, resolved=False, **labels):
    return tc.IncView(id=str(n), number=n, opened_at=T0 + dt.timedelta(minutes=minutes),
                      level_rank=rank, resolved=resolved, labels=labels)


def test_primary_is_most_urgent_then_oldest_and_open_beats_resolved():
    assert tc.pick_primary([_v(1, rank=2), _v(2, rank=0, minutes=1)]).number == 2
    assert tc.pick_primary([_v(1, rank=1), _v(2, rank=1, minutes=1)]).number == 1
    assert tc.pick_primary([_v(1, rank=0, resolved=True), _v(2, rank=3, minutes=1)]).number == 2
    assert tc.pick_primary([]) is None


def test_default_merge_labels_are_not_cluster_wide():
    """In a one-cluster install every alert shares `cluster`: as a default it would make every
    incident one burst."""
    assert "cluster" not in tc.DEFAULT_MERGE_LABELS and "namespace" not in tc.DEFAULT_MERGE_LABELS


def test_shared_label_needs_the_same_non_empty_value():
    assert tc.shared_label({"node": "a"}, {"node": "a"}, ["node"]) == "node=a"
    assert tc.shared_label({"node": "a"}, {"node": "b"}, ["node"]) is None
    assert tc.shared_label({"node": ""}, {"node": ""}, ["node"]) is None
    assert tc.shared_label({"pod": "a"}, {"pod": "a"}, ["node"]) is None   # not a merge label


def test_extend_moves_later_and_is_capped():
    created = T0
    nb = T0 + dt.timedelta(seconds=60)
    assert tc.extend(nb, created, T0 + dt.timedelta(seconds=50), 60, 180) == T0 + dt.timedelta(seconds=80)
    assert tc.extend(nb, created, T0 + dt.timedelta(seconds=10), 60, 180) == nb   # never earlier
    assert tc.extend(nb, created, T0 + dt.timedelta(seconds=170), 60, 180) == T0 + dt.timedelta(seconds=180)


def test_co_fire_threshold():
    pairs = {frozenset(("a", "b")): 0.6}
    assert tc.co_fire({"a"}, {"b"}, pairs, 0.5) == "usually fires together (60%)"
    assert tc.co_fire({"a"}, {"b"}, pairs, 0.7) is None
    assert tc.co_fire({"a"}, {"b"}, pairs, 0) is None
    assert tc.co_fire({"a"}, {"a"}, {}, 0) == "same alert"


def test_a_burst_that_has_all_resolved_takes_no_new_members(client, burst):
    _fire(client, burst, pod="a", node="worker-3")
    (inc,) = _incidents()
    incidents.resolve(inc.id, "ann@example.com")
    _node_down(client, burst)                     # shares node=worker-3, but #1 is over
    assert not [j for j in _jobs() if j.status == "merged"]
