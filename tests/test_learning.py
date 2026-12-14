"""AI triage P5 (triage.md): updates when a burst grows, marks at resolve, Insight's quality
numbers, and runbook candidates."""
import datetime as dt

from sqlalchemy import select

from app import incidents, insight, runbooks, triage
from app.db import SessionLocal
from app.models import Incident, Occurrence, Runbook, TimelineEvent, TriageJob, now
from tests.conftest import bearer, make_token
from tests.test_engine import FakeModel, _fire, _set, builtin  # noqa: F401 — fixtures
from tests.test_paging import _incidents, outbox, setup  # noqa: F401 — fixtures


def _jobs():
    SessionLocal.expire_all()
    return SessionLocal.scalars(select(TriageJob).order_by(TriageJob.created_at)).all()


def _due():
    for j in _jobs():
        if j.status == "pending":
            j.not_before = now() - dt.timedelta(seconds=1)
    SessionLocal.commit()


# --- updates --------------------------------------------------------------------------------

def test_a_related_incident_after_the_note_queues_one_update(client, builtin):
    _fire(client, builtin, pod="a", node="w3")
    builtin["fake"]["model"] = FakeModel(("end", "first: the node"), ("end", "still the node"))
    triage.run_due()
    first = [j for j in _jobs() if j.status == "done"][0]
    _fire(client, builtin, pod="b", namespace="other", node="w3")   # related: node=w3
    upd = [j for j in _jobs() if j.update_of_id == first.id]
    assert len(upd) == 1 and upd[0].status == "pending"
    merged = [j for j in _jobs() if j.merged_into_id == upd[0].id]
    assert len(merged) == 1 and "after the first note" in merged[0].why
    _due()
    triage.run_due()
    fake = builtin["fake"]["model"]
    intro = fake.requests[-1]["messages"][0]["content"]
    assert "This is an UPDATE" in intro and "first: the node" in intro
    SessionLocal.expire_all()
    notes = [e.detail for e in SessionLocal.scalars(select(TimelineEvent).where(TimelineEvent.kind == "suggestion")
                                                     .order_by(TimelineEvent.id))]
    assert notes[-1].startswith("**Update** — #2 joined after the first note.")
    assert SessionLocal.get(TriageJob, upd[0].id).note.startswith("**Update**")


def test_only_one_update_per_burst(client, builtin):
    _fire(client, builtin, pod="a", node="w3")
    builtin["fake"]["model"] = FakeModel(("end", "first"), ("end", "update"), ("end", "third"))
    triage.run_due()
    _fire(client, builtin, pod="b", namespace="n2", node="w3")
    _due()
    triage.run_due()
    _fire(client, builtin, pod="c", namespace="n3", node="w3")
    assert len([j for j in _jobs() if j.update_of_id]) == 1, "a second late incident gets its own triage"
    assert [j for j in _jobs() if j.status == "pending" and not j.update_of_id]


def test_no_update_for_an_unrelated_or_late_incident(client, builtin):
    _fire(client, builtin, pod="a", node="w3")
    builtin["fake"]["model"] = FakeModel(("end", "first"))
    triage.run_due()
    _fire(client, builtin, pod="b", namespace="n2", node="w9")
    assert not [j for j in _jobs() if j.update_of_id]
    done = [j for j in _jobs() if j.status == "done"][0]
    done.finished_at = now() - dt.timedelta(minutes=20)
    SessionLocal.commit()
    _fire(client, builtin, pod="c", namespace="n3", node="w3")
    assert not [j for j in _jobs() if j.update_of_id], "past the update window it is a new burst"


def test_webhook_payload_says_it_is_an_update(client, builtin, outbox):
    from app.models import Channel
    ch = Channel(name="agent", kind="webhook", config={"url": "https://agent.example.com/t"})
    SessionLocal.add(ch)
    SessionLocal.commit()
    _set(builtin["profile"], mode="webhook", channel_id=ch.id)
    _fire(client, builtin, pod="a", node="w3")
    triage.run_due()
    _fire(client, builtin, pod="b", namespace="n2", node="w3")
    _due()
    triage.run_due()
    bodies = [b for (_u, b, _s) in outbox["webhook"] if b.get("event") == "triage"]
    assert len(bodies) == 2 and bodies[1]["triage"]["update"] is True
    assert len(bodies[1]["update_of"]["new_incident_ids"]) == 1


# --- at resolve ---------------------------------------------------------------------------------

def test_incident_detail_offers_the_latest_suggestion_for_marking(client, builtin):
    _fire(client, builtin, pod="a")
    (inc,) = _incidents()
    tok = builtin["tok"]
    assert client.get(f"/api/v1/incidents/{inc.id}", headers=bearer(tok)).json["latest_suggestion"] is None
    incidents.add_note(inc.id, "ai-triage@example.com", "old guess", kind="suggestion")
    incidents.add_note(inc.id, "ai-triage@example.com", "newer guess", kind="suggestion")
    d = client.get(f"/api/v1/incidents/{inc.id}", headers=bearer(tok)).json["latest_suggestion"]
    assert d["detail"] == "newer guess" and d["marks"] == {"right": 0, "wrong": 0, "mine": None}
    client.post(f"/api/v1/suggestions/{d['event_id']}/mark", headers=bearer(tok), json={"verdict": "right"})
    d = client.get(f"/api/v1/incidents/{inc.id}", headers=bearer(tok)).json["latest_suggestion"]
    assert d["marks"]["mine"] == "right"


# --- Insight ----------------------------------------------------------------------------------

def test_quality_per_route_and_agent_tta_and_cost_per_useful_note(client, builtin):
    _fire(client, builtin, pod="a")                       # gets a suggestion, acked after 60 s
    _fire(client, builtin, pod="b", namespace="other")    # no suggestion, acked after 600 s
    one, two = _incidents()
    builtin["fake"]["model"] = FakeModel(("end", "it is the node"))
    triage.run_due()                                       # one built-in run: writes a note, costs money
    SessionLocal.expire_all()
    for inc, secs in ((one, 60), (two, 600)):
        row = SessionLocal.get(Incident, inc.id)
        row.acked_at = row.opened_at + dt.timedelta(seconds=secs)
    SessionLocal.commit()
    ev = SessionLocal.scalar(select(TimelineEvent).where(TimelineEvent.kind == "suggestion"))
    tok_a = make_token(builtin["ann"], ["alerts:read", "alerts:write"])
    tok_b = make_token(builtin["bob"], ["alerts:read", "alerts:write"])
    client.post(f"/api/v1/suggestions/{ev.id}/mark", headers=bearer(tok_a), json={"verdict": "right"})
    client.post(f"/api/v1/suggestions/{ev.id}/mark", headers=bearer(tok_b), json={"verdict": "right"})
    q = insight.report(7)["triage_quality"]
    assert q["by_route"] == [{"name": "crashloops", "right": 2, "wrong": 0, "hit_rate": 1.0}]
    assert q["by_agent"][0]["name"] == "ai-triage (claude)"
    assert q["time_to_ack"]["with"] == {"n": 1, "p50_s": 60.0}
    assert q["time_to_ack"]["without"]["p50_s"] == 600.0
    assert q["useful_notes"] == 1 and q["cost_per_useful_note"] == q["builtin_cost"] > 0


def test_cost_per_useful_note_is_none_without_useful_notes(client, builtin):
    q = insight.report(7)["triage_quality"]
    assert q["cost_per_useful_note"] is None and q["useful_notes"] == 0


# --- runbook candidates -------------------------------------------------------------------------

def _history(sig_from: Occurrence, n: int, fixed: int):
    t = now()
    for k in range(n):
        o = Occurrence(integration_id=sig_from.integration_id, fingerprint=f"f{k}", signature=sig_from.signature,
                       alertname=sig_from.alertname, severity="warning", status="resolved", labels={},
                       annotations={}, started_at=t - dt.timedelta(days=k + 1),
                       last_seen_at=t - dt.timedelta(days=k + 1), expires_at=t - dt.timedelta(days=k + 1),
                       resolved_at=t - dt.timedelta(days=k + 1), resolved_how="manual",
                       resolution_note=f"restarted it ({k})" if k < fixed else None)
        SessionLocal.add(o)
    SessionLocal.commit()


def test_candidates_need_frequency_fixes_and_no_runbook(client, builtin):
    _fire(client, builtin, pod="a")
    occ = _incidents()[0].alerts[0]
    _history(occ, n=6, fixed=1)
    assert runbooks.candidates() == [], "one fix note is not yet a pattern"
    unfixed = SessionLocal.scalars(select(Occurrence).where(Occurrence.resolution_note.is_(None),
                                                            Occurrence.resolved_how == "manual")).first()
    unfixed.resolution_note = "scaled up"
    SessionLocal.commit()
    (c,) = runbooks.candidates()
    assert c["alertname"] == "CrashLoop" and c["fixes"] == 2 and c["fired"] == 7 and c["alert_id"] == occ.id
    assert insight.report(30)["runbook_candidates"][0]["signature"] == occ.signature
    SessionLocal.add(Runbook(signature=occ.signature, alertname="CrashLoop", title="t", body="b"))
    SessionLocal.commit()
    assert runbooks.candidates() == [], "a runbook takes it off the queue"
