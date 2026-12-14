"""Silence = the one verb for "tell nobody about this until X" (it used to be two: snooze on an
incident, silence on an alert). What it promises: nothing about a silenced incident is sent,
it can last as long as any silence, and the incident/alert says so — until when, by whom."""
import datetime as dt

from sqlalchemy import select

from app import alerts as alert_ops
from app import config as cfg
from app import delivery, incidents
from app.db import SessionLocal
from app.models import Notification, Silence, TimelineEvent, aware, now
from tests.conftest import bearer
from tests.test_ingest import PROM, _prom_alert
from tests.test_paging import _due_now, _incidents, _notes, outbox, setup  # noqa: F401

RESOLVED = dict(ends_in=-dt.timedelta(minutes=1))


def _fire(client, setup, **kw):  # noqa: F811
    client.post(PROM, json=[_prom_alert(**kw)], headers=bearer(setup["itok"]))
    return [i for i in _incidents() if i.resolved_at is None]


def _tick():
    incidents.run_due()
    delivery.deliver_pending()
    SessionLocal.expire_all()


def test_a_silenced_incident_does_not_announce_that_it_resolved(client, setup, outbox):  # noqa: F811
    # Lab, 2026-11-09: paged at 02:01, silenced at 02:03, and still said "resolved" at 02:23.
    (inc,) = _fire(client, setup)
    _tick()
    assert [n.event for n in _notes()] == ["triggered"]
    h = bearer(setup["tok"])
    assert client.post(f"/api/v1/incidents/{inc.id}/silence", headers=h,
                       json={"minutes": 60}).status_code == 200
    client.post(PROM, json=[_prom_alert(**RESOLVED)], headers=bearer(setup["itok"]))
    _tick()
    resolved = _notes("resolved")
    assert resolved and all(n.status == "suppressed" and "silenced until" in n.error for n in resolved)
    assert len(outbox["email"]) == 1          # only the page from before the silence


def test_a_page_queued_before_the_silence_is_not_sent(client, setup, outbox):  # noqa: F811
    (inc,) = _fire(client, setup)
    _tick()
    # a step whose page is due later (a contact rule's delay) — queued, not yet sent
    later = Notification(incident_id=inc.id, event="escalated", step=1, kind="email",
                         target="user bob", destination="bob@example.com", status="pending",
                         next_attempt_at=now() + dt.timedelta(minutes=5), until_ack=True)
    SessionLocal.add(later)
    SessionLocal.commit()
    incidents.silence(inc.id, "ann@example.com", 120)
    later = SessionLocal.get(Notification, later.id)
    later.next_attempt_at = now() - dt.timedelta(seconds=1)
    SessionLocal.commit()
    delivery.deliver_pending()
    SessionLocal.expire_all()
    assert SessionLocal.get(Notification, later.id).status == "suppressed"
    assert [to for to, *_ in outbox["email"]] == ["ann@example.com"]


def test_a_page_a_person_asks_for_is_sent_even_while_silenced(client, setup, outbox):  # noqa: F811
    (inc,) = _fire(client, setup)
    incidents.silence(inc.id, "ann@example.com", 120)
    r = client.post(f"/api/v1/incidents/{inc.id}/responders", headers=bearer(setup["tok"]),
                    json={"user_id": setup["bob"].id})
    assert r.status_code == 200
    _tick()
    assert "bob@example.com" in [to for to, *_ in outbox["email"]]


def test_incident_says_it_is_silenced_until_when_and_by_whom(client, setup):  # noqa: F811
    (inc,) = _fire(client, setup)
    h = bearer(setup["tok"])
    assert client.get(f"/api/v1/incidents/{inc.id}", headers=h).json["silence"] is None
    r = client.post(f"/api/v1/incidents/{inc.id}/silence", headers=h,
                    json={"minutes": 3 * 1440, "comment": "known, fix on Monday"})
    assert r.status_code == 200, r.json
    st = r.json["silence"]
    assert st["by"] == "boss@example.com" and st["comment"] == "known, fix on Monday"
    until = dt.datetime.fromisoformat(st["until"])
    assert dt.timedelta(days=2, hours=23) < until - now() <= dt.timedelta(days=3)
    assert r.json["alerts"][0]["silence"]["by"] == "boss@example.com"
    listed = client.get("/api/v1/incidents", headers=h).json
    assert listed[0]["silence"]["by"] == "boss@example.com"
    events = SessionLocal.scalars(select(TimelineEvent).where(TimelineEvent.kind == "silenced")).all()
    assert events and events[0].detail == "for 3 days: known, fix on Monday"


def test_silence_lasts_up_to_the_silence_limit_not_24_hours(client, setup):  # noqa: F811
    (inc,) = _fire(client, setup)
    h = bearer(setup["tok"])
    ok = client.post(f"/api/v1/incidents/{inc.id}/silence", headers=h, json={"minutes": 7 * 1440})
    assert ok.status_code == 200, ok.json
    too_long = client.post(f"/api/v1/incidents/{inc.id}/silence", headers=h,
                           json={"minutes": (cfg.MAX_SILENCE_DAYS + 1) * 1440})
    assert too_long.status_code == 409 and f"{cfg.MAX_SILENCE_DAYS} days" in too_long.json["message"]
    # the old door still works, with the same limit
    assert client.post(f"/api/v1/incidents/{inc.id}/snooze", headers=h,
                       json={"minutes": 2 * 1440}).status_code == 200


def test_ending_the_silence_resumes_escalation_at_once(client, setup, outbox):  # noqa: F811
    (inc,) = _fire(client, setup)
    h = bearer(setup["tok"])
    client.post(f"/api/v1/incidents/{inc.id}/silence", headers=h, json={"minutes": 60})
    _tick()
    assert outbox["email"] == []              # held
    SessionLocal.expire_all()
    held_until = aware(incidents.get(inc.id).next_step_at)
    assert held_until > now()
    r = client.delete(f"/api/v1/incidents/{inc.id}/silence", headers=h)
    assert r.status_code == 200 and r.json["silence"] is None
    assert aware(SessionLocal.get(Silence, SessionLocal.scalars(select(Silence)).one().id).ends_at) <= now()
    _tick()
    assert [to for to, *_ in outbox["email"]] == ["ann@example.com"]
    assert client.delete(f"/api/v1/incidents/{inc.id}/silence", headers=h).status_code == 409


def test_ending_a_silence_keeps_a_later_steps_delay(client, setup):  # noqa: F811
    (inc,) = _fire(client, setup)
    _tick()                                    # step 1 ran; step 2 is due in 5 min
    SessionLocal.expire_all()
    due = aware(incidents.get(inc.id).next_step_at)
    incidents.silence(inc.id, "ann@example.com", 60)
    incidents.unsilence(inc.id, "ann@example.com")
    SessionLocal.expire_all()
    assert aware(incidents.get(inc.id).next_step_at) == due


def test_a_resolved_incident_shows_its_silence_and_its_next_flap_is_quiet(client, setup):  # noqa: F811
    (inc,) = _fire(client, setup)
    h = bearer(setup["tok"])
    client.post(f"/api/v1/incidents/{inc.id}/resolve", headers=h, json={})
    r = client.post(f"/api/v1/incidents/{inc.id}/silence", headers=h, json={"minutes": 1440})
    assert r.status_code == 200 and r.json["silence"]["by"] == "boss@example.com"
    (flap,) = _fire(client, setup)
    assert client.get(f"/api/v1/incidents/{flap.id}", headers=h).json["silence"] is not None


def test_one_unsilenced_alert_means_the_incident_is_not_silenced(client, setup):  # noqa: F811
    client.post(PROM, json=[_prom_alert(pod="a"), _prom_alert(pod="b")], headers=bearer(setup["itok"]))
    (inc,) = _incidents()
    a, b = sorted(inc.alerts, key=lambda o: o.labels["pod"])
    alert_ops.create_silence([{"name": "pod", "value": "a"}], None, now() + dt.timedelta(hours=1),
                             "", "ann@example.com")
    SessionLocal.expire_all()
    inc = incidents.get(inc.id)
    assert alert_ops.silence_state(inc.alerts, alert_ops.active_silences()) is None
    assert alert_ops.silence_state([a], alert_ops.active_silences())["by"] == "ann@example.com"


def test_alert_silence_state_and_ending_it(client, setup):  # noqa: F811
    (inc,) = _fire(client, setup)
    aid = inc.alerts[0].id
    h = bearer(setup["tok"])
    r = client.post(f"/api/v1/alerts/{aid}/silence", headers=h, json={"minutes": 2 * 1440})
    assert r.status_code == 201, r.json
    got = client.get(f"/api/v1/alerts/{aid}", headers=h).json
    assert got["silence"]["by"] == "boss@example.com" and got["silenced_by"] == [r.json["id"]]
    ended = client.delete(f"/api/v1/alerts/{aid}/silence", headers=h)
    assert ended.status_code == 200 and [s["id"] for s in ended.json] == [r.json["id"]]
    assert client.get(f"/api/v1/alerts/{aid}", headers=h).json["silence"] is None
    assert client.delete(f"/api/v1/alerts/{aid}/silence", headers=h).status_code == 409


def test_span_text():
    assert [alert_ops.span_text(m) for m in (45, 60, 90, 1440, 4320 + 360, 10080)] == \
        ["45 min", "1 h", "1 h 30 min", "1 day", "3 days 6 h", "7 days"]
