"""A push that did not reach the phone: learned from the relay, and the person told another way."""
import datetime as dt

import pytest
from sqlalchemy import select

from app import config as cfg
from app import delivery, push_outcomes, relay, scheduler
from app import settings as st
from app.db import IS_SQLITE, SessionLocal
from app.models import Device, Incident, Notification, Occurrence, aware, now
from tests.conftest import make_integration, make_user
from tests.test_relay import KEY, URL, _Resp

MIN = dt.timedelta(minutes=1)
S = dt.timedelta(seconds=1)


class Relay:
    """/v1/push and /v1/deliveries/outcomes; `said` = {delivery id: (status, error)}."""

    def __init__(self):
        self.received = {}
        self.said, self.asked, self.n, self.push, self.down = {}, [], 0, None, False

    def __call__(self, method, url, json=None, **kw):
        path = url.removeprefix(URL)
        if self.down:
            return _Resp(503, {})
        if path == "/v1/push":
            if self.push:
                return self.push
            self.n += 1
            return _Resp(200, {"outcome": "ok", "error": None, "delivery_id": self.n})
        assert path == "/v1/deliveries/outcomes"
        self.asked.append(json["ids"])
        return _Resp(200, {"deliveries": [{"id": i, "status": self.said[i][0], "error": self.said[i][1],
                                           "received_at": self.received.get(i)}
                                          for i in json["ids"] if i in self.said]})


@pytest.fixture()
def fake(app, monkeypatch):
    f = Relay()
    monkeypatch.setattr(relay.requests, "request", f)
    f.mails = []
    monkeypatch.setattr(delivery, "send_email", lambda to, subj, body: f.mails.append(to))
    st.put({"relay_url": URL, "relay_key": KEY}, "test")
    SessionLocal.commit()
    return f


def _phone(user, n=1):
    d = Device(user_id=user.id, name=f"phone{n}", platform="android", token_hash=f"{user.id[:8]}{n}".ljust(64, "h"),
               prefix="shd_x", push_token=f"ExponentPushToken[phone{n:03d}abcdefghijk]",
               relay_device_id=f"{n:08d}-0000-0000-0000-000000000000", relay_status="registered")
    SessionLocal.add(d)
    SessionLocal.commit()
    return d


def _incident(status="triggered"):
    integ, _ = make_integration(name=f"i-{now().timestamp()}")
    t = now()
    inc = Incident(number=1, group_key="g", title="DB down", severity="critical", status=status, opened_at=t)
    occ = Occurrence(integration_id=integ.id, fingerprint="f", signature="s", alertname="DbDown",
                     severity="critical", labels={"a": "b"}, annotations={}, status="firing",
                     started_at=t, last_seen_at=t, expires_at=t + 60 * MIN)
    SessionLocal.add_all([inc, occ])
    SessionLocal.flush()
    inc.alerts.append(occ)
    SessionLocal.commit()
    return inc


def _page(inc, kind, destination, *, step=0, delay=0, status="pending", event="triggered", age=0):
    n = Notification(incident_id=inc.id, event=event, step=step, kind=kind, target="t",
                     destination=destination, status=status, until_ack=delay > 0,
                     created_at=now() - age * S, next_attempt_at=now() + delay * MIN)
    SessionLocal.add(n)
    SessionLocal.commit()
    return n.id


def _get(nid):
    SessionLocal.expire_all()
    return SessionLocal.get(Notification, nid)


def _due(*nids):
    for nid in nids:
        _get(nid).receipt_check_at = now() - S
        SessionLocal.commit()       # before the next _get, whose expire_all would drop it


def _emails(inc):
    return SessionLocal.scalars(select(Notification).where(
        Notification.incident_id == inc.id, Notification.kind == "email")).all()


def _timeline(inc):
    SessionLocal.expire_all()
    return " | ".join(e.detail for o in SessionLocal.get(Incident, inc.id).alerts for e in o.events)


GONE = ("error", "DeviceNotRegistered")


# --- learning it -------------------------------------------------------------------------------

def test_schedule_is_quick_then_hourly_then_stops():
    t0 = now()
    t, ages = t0, []
    while (t := push_outcomes.next_check(t0, t)) is not None:
        ages.append(round((t - t0).total_seconds()))
    assert ages[:4] == [20, 35, 50, 75] and ages == sorted(set(ages))
    assert 24 * 3600 < ages[-1] <= 26 * 3600


def test_a_page_that_arrived(fake):
    ann = make_user()
    n = _page(_incident(), "push", _phone(ann).id)
    delivery.deliver_pending()
    row = _get(n)
    assert (row.status, row.relay_delivery_id, row.receipt_status) == ("sent", 1, "pending")
    assert push_outcomes.poll() == 0 and fake.asked == []        # not due yet
    fake.said[1] = ("ok", None)
    _due(n)
    assert push_outcomes.poll() == 1
    row = _get(n)
    assert (row.status, row.receipt_status, row.receipt_check_at) == ("sent", "ok", None)


def test_still_pending_is_asked_again_later(fake):
    n = _page(_incident(), "push", _phone(make_user()).id)
    delivery.deliver_pending()
    fake.said[1] = ("pending", None)
    _due(n)
    assert push_outcomes.poll() == 0
    row = _get(n)
    assert row.receipt_status == "pending" and aware(row.receipt_check_at) > now()


@pytest.mark.parametrize("answer", [("missing", None), ("expired", None), None])
def test_not_knowing_is_not_a_failure(fake, answer):
    inc = _incident()
    n = _page(inc, "push", _phone(make_user()).id)
    delivery.deliver_pending()
    if answer:
        fake.said[1] = answer
    _due(n)
    push_outcomes.poll()
    assert (_get(n).status, _get(n).receipt_status) == ("sent", "unknown") and not _emails(inc)


def test_a_relay_that_is_down_changes_nothing(fake):
    n = _page(_incident(), "push", _phone(make_user()).id)
    delivery.deliver_pending()
    _due(n)
    fake.down = True
    with pytest.raises(relay.RelayError):
        push_outcomes.poll()
    assert (_get(n).status, _get(n).receipt_status) == ("sent", "pending")


def test_an_older_relay_has_nothing_to_ask(fake):
    fake.push = _Resp(200, {"outcome": "ok", "error": None})
    n = _page(_incident(), "push", _phone(make_user()).id)
    delivery.deliver_pending()
    assert (_get(n).status, _get(n).receipt_status) == ("sent", None)


# --- reaching them another way --------------------------------------------------------------------

def _late_failure(fake, *nids):
    delivery.deliver_pending()
    for nid in nids:
        fake.said[_get(nid).relay_delivery_id] = GONE
    _due(*nids)
    push_outcomes.poll()


def test_push_only_and_the_phone_is_gone_means_email(fake):
    ann, inc = make_user(), _incident()
    n = _page(inc, "push", _phone(ann).id)
    _late_failure(fake, n)
    row = _get(n)
    assert (row.status, row.receipt_status) == ("failed", "error") and "DeviceNotRegistered" in row.error
    assert [e.destination for e in _emails(inc)] == [ann.email]
    assert "emailing them instead" in _timeline(inc)
    delivery.deliver_pending()
    assert fake.mails == [ann.email]


def test_their_delayed_page_goes_out_now(fake):
    ann, inc = make_user(), _incident()
    n = _page(inc, "push", _phone(ann).id)
    later = _page(inc, "email", ann.email, delay=10)
    _late_failure(fake, n)
    assert len(_emails(inc)) == 1 and aware(_get(later).next_attempt_at) <= now()
    delivery.deliver_pending()
    assert _get(later).status == "sent" and fake.mails == [ann.email]


def test_somebody_elses_delayed_page_is_not_touched(fake):
    ann, bob, inc = make_user(), make_user("bob@example.com"), _incident()
    n = _page(inc, "push", _phone(ann).id)
    bobs = _page(inc, "email", bob.email, delay=10)
    _late_failure(fake, n)
    assert aware(_get(bobs).next_attempt_at) > now() + 5 * MIN


def test_already_emailed_is_not_emailed_twice(fake):
    ann, inc = make_user(), _incident()
    n = _page(inc, "push", _phone(ann).id)
    _page(inc, "email", ann.email)
    _late_failure(fake, n)
    assert len(_emails(inc)) == 1 and "told another way" in _timeline(inc)


def test_another_phone_may_have_been_reached(fake):
    ann, inc = make_user(), _incident()
    a, b = _page(inc, "push", _phone(ann, 1).id), _page(inc, "push", _phone(ann, 2).id)
    _late_failure(fake, a)
    assert not _emails(inc) and "another phone was paged" in _timeline(inc)
    fake.said[_get(b).relay_delivery_id] = GONE      # … until that one fails too
    _due(b)
    push_outcomes.poll()
    assert [e.destination for e in _emails(inc)] == [ann.email]


@pytest.mark.parametrize("status", ["acknowledged", "resolved"])
def test_nobody_is_woken_for_an_incident_in_hand(fake, status):
    ann, inc = make_user(), _incident()
    n = _page(inc, "push", _phone(ann).id)
    delivery.deliver_pending()
    SessionLocal.get(Incident, inc.id).status = status
    SessionLocal.commit()
    fake.said[1] = GONE
    _due(n)
    push_outcomes.poll()
    assert _get(n).status == "failed" and not _emails(inc)


def test_a_resolved_notice_that_failed_is_only_recorded(fake):
    inc = _incident()
    n = _page(inc, "push", _phone(make_user()).id, step=None, event="resolved")
    _late_failure(fake, n)
    assert _get(n).status == "failed" and not _emails(inc)


def test_an_earlier_steps_email_does_not_count(fake):
    ann, inc = make_user(), _incident()
    _page(inc, "email", ann.email, step=0, status="sent", age=600)
    n = _page(inc, "push", _phone(ann).id, step=1, event="escalated")
    _late_failure(fake, n)
    assert len(_emails(inc)) == 2


def test_a_phone_known_to_be_gone_falls_back_at_once(fake):
    ann, inc = make_user(), _incident()
    fake.push = _Resp(410, {"errors": {"reason": "unregistered"}})
    n = _page(inc, "push", _phone(ann).id)
    delivery.deliver_pending()
    assert (_get(n).status, _get(n).attempts) == ("failed", 1) and len(_emails(inc)) == 1


def test_a_relay_outage_falls_back_on_the_second_try_and_keeps_trying(fake):
    ann, inc = make_user(), _incident()
    fake.down = True
    n = _page(inc, "push", _phone(ann).id)

    def attempt():
        _get(n).next_attempt_at = now() - S
        SessionLocal.commit()
        delivery.deliver_pending()

    attempt()
    assert not _emails(inc)
    attempt()
    assert _get(n).status == "pending" and len(_emails(inc)) == 1
    while _get(n).status == "pending":
        attempt()
    assert _get(n).attempts == cfg.DELIVERY_MAX_ATTEMPTS and len(_emails(inc)) == 1


def test_a_broken_fallback_still_records_the_failure(fake, monkeypatch):
    inc = _incident()
    n = _page(inc, "push", _phone(make_user()).id)

    def boom(*a):
        raise RuntimeError("bug")
    monkeypatch.setattr(push_outcomes, "_reach_another_way", boom)
    _late_failure(fake, n)
    assert _get(n).status == "failed"


# --- why the phone left the relay -------------------------------------------------------------------

@pytest.mark.parametrize("reason,kind,token_kept,words", [
    ("unregistered", "app_removed", False, "no longer has the Shorthop app"),
    ("stale", "signed_out", True, "unused for two months"),
    ("customer", "signed_out_there", True, "account page"),
    (None, "signed_out", True, "unused for two months")])        # an older relay
def test_the_owner_is_told_the_real_reason(fake, monkeypatch, reason, kind, token_kept, words):
    ann = make_user()
    dev = _phone(ann)
    left = [{"id": dev.relay_device_id, "reason": reason}] if reason else []

    def call(method, url, **kw):
        return _Resp(200, {"devices": [], "signed_out": left, "updated": 0})
    monkeypatch.setattr(relay.requests, "request", call)
    bodies, kinds = [], []
    monkeypatch.setattr(delivery, "send_email", lambda to, subj, body: bodies.append(body))

    def notify(d, k, when):
        kinds.append(k)
        scheduler.notify_unused_phone(d, k, when)
    relay.housekeeping(SessionLocal, notify)
    relay.housekeeping(SessionLocal, notify)
    assert kinds == [kind] and words in bodies[0]
    assert (SessionLocal.get(Device, dev.id).push_token is not None) is token_kept


def test_a_phone_that_fails_after_the_fallback_sends_no_second_email(fake):
    """phone1 is gone at once; phone2 fails twice (email), then gets through, then its receipt
    says it did not after all."""
    ann, inc = make_user(), _incident()
    gone, flaky = _phone(ann, 1), _phone(ann, 2)
    gone.relay_status = "signed_out"
    SessionLocal.commit()
    _page(inc, "push", gone.id, age=60)
    n = _page(inc, "push", flaky.id, age=60)
    fake.push = _Resp(503, {})
    delivery.deliver_pending()
    assert not _emails(inc)
    _get(n).next_attempt_at = now() - S
    SessionLocal.commit()
    delivery.deliver_pending()
    assert len(_emails(inc)) == 1
    fake.push = None
    _get(n).next_attempt_at = now() - S
    SessionLocal.commit()
    _late_failure(fake, n)
    assert _get(n).status == "failed" and len(_emails(inc)) == 1


@pytest.mark.skipif(IS_SQLITE, reason="needs Postgres row locks")
def test_two_phones_failing_on_two_replicas_send_one_email(fake):
    from tests.test_ha import _both
    ann, inc = make_user(), _incident()
    a, b = _page(inc, "push", _phone(ann, 1).id), _page(inc, "push", _phone(ann, 2).id)
    delivery.deliver_pending()
    fake.said.update({1: GONE, 2: GONE})
    _due(a, b)
    SessionLocal.remove()
    _both(push_outcomes.poll)
    inc = SessionLocal.scalar(select(Incident))
    assert {_get(a).status, _get(b).status} == {"failed"} and len(_emails(inc)) == 1


@pytest.mark.skipif(IS_SQLITE, reason="needs Postgres row locks")
def test_a_reassign_holding_the_incident_does_not_deadlock(fake):
    """The reassign has the incident and wants the page's row; the failing page must not hold
    that row while it asks for the incident."""
    import threading
    from sqlalchemy.orm import Session
    from app.db import engine
    ann, inc = make_user(), _incident()
    n = _page(inc, "push", _phone(ann).id)
    fake.push = _Resp(410, {"errors": {"reason": "unregistered"}})
    inc_id = inc.id
    SessionLocal.remove()
    other = Session(engine)
    other.scalar(select(Incident).where(Incident.id == inc_id).with_for_update())

    def deliver():
        delivery.deliver_pending()
        SessionLocal.remove()
    t = threading.Thread(target=deliver)
    t.start()
    t.join(1)
    row = other.scalar(select(Notification).where(Notification.id == n).with_for_update(nowait=True))
    assert row.status == "failed"
    other.commit()
    other.close()
    t.join(10)
    assert not t.is_alive()
    assert len(_emails(SessionLocal.get(Incident, inc_id))) == 1


# --- the phone itself says so ----------------------------------------------------------------------

def _sent_ago(nid, seconds):
    _get(nid).sent_at = now() - seconds * S
    SessionLocal.commit()


def _confirming_phone(user, n=1, confirms=True):
    d = _phone(user, n)
    d.confirms = confirms
    SessionLocal.commit()
    return d


def test_the_phone_confirms(fake):
    ann, inc = make_user(), _incident()
    dev = _confirming_phone(ann, confirms=False)
    n = _page(inc, "push", dev.id)
    delivery.deliver_pending()
    fake.said[1] = ("ok", None)
    _due(n)
    assert push_outcomes.poll() == 0                     # accepted, but the phone has yet to say
    assert _get(n).receipt_status == "ok" and _get(n).receipt_check_at
    fake.received[1] = "2026-12-27T21:14:03Z"
    _due(n)
    assert push_outcomes.poll() == 1
    row = _get(n)
    assert aware(row.received_at).isoformat() == "2026-12-27T21:14:03+00:00"
    assert row.receipt_check_at is None and SessionLocal.get(Device, dev.id).confirms is True


def test_it_may_confirm_before_google_does(fake):
    n = _page(_incident(), "push", _confirming_phone(make_user()).id)
    delivery.deliver_pending()
    fake.said[1], fake.received[1] = ("pending", None), "2026-12-27T21:14:03Z"
    _due(n)
    push_outcomes.poll()
    assert (_get(n).receipt_status, _get(n).status) == ("ok", "sent") and _get(n).received_at


@pytest.mark.parametrize("confirms", [None, False])
@pytest.mark.parametrize("said", ["ok", "pending"])
def test_silence_from_an_app_that_never_confirmed_means_nothing(fake, confirms, said):
    """The build in the stores today. ☠️ Acting on its silence would send everybody a second alarm."""
    inc = _incident()
    n = _page(inc, "push", _confirming_phone(make_user(), confirms=confirms).id)
    delivery.deliver_pending()
    fake.said[1] = (said, None)
    _sent_ago(n, 600)
    _due(n)
    push_outcomes.poll()
    assert _get(n).unconfirmed_at is None and not _emails(inc)
    if confirms is None and said == "ok":
        assert _get(n).receipt_check_at is None          # nothing more to wait for


@pytest.mark.parametrize("said", ["ok", "pending"])
def test_silence_from_one_that_does_reaches_them_another_way_once(fake, said):
    ann, inc = make_user(), _incident()
    n = _page(inc, "push", _confirming_phone(ann).id)
    delivery.deliver_pending()
    fake.said[1] = (said, None)
    _sent_ago(n, push_outcomes.UNCONFIRMED_AFTER - 10)
    _due(n)
    push_outcomes.poll()
    assert not _emails(inc)                              # it may just be slow
    _sent_ago(n, push_outcomes.UNCONFIRMED_AFTER + 1)
    for _ in range(3):
        _due(n)
        push_outcomes.poll()
    assert [e.destination for e in _emails(inc)] == [ann.email]
    assert "has not confirmed the page" in _timeline(inc) and _get(n).status == "sent"
    fake.received[1] = now().isoformat()                 # switched on again in the morning
    _due(n)
    push_outcomes.poll()
    assert _get(n).received_at and len(_emails(inc)) == 1


def test_given_up_on_and_then_refused_is_one_fallback(fake):
    inc = _incident()
    n = _page(inc, "push", _confirming_phone(make_user()).id)
    delivery.deliver_pending()
    fake.said[1] = ("pending", None)
    _sent_ago(n, 200)
    _due(n)
    push_outcomes.poll()
    fake.said[1] = GONE
    _due(n)
    push_outcomes.poll()
    assert _get(n).status == "failed" and len(_emails(inc)) == 1


@pytest.mark.parametrize("answers", [True, False])
def test_two_phones_that_confirm(fake, answers):
    """One of them answering is enough; both silent is one fallback, not two."""
    ann, inc = make_user(), _incident()
    a = _page(inc, "push", _confirming_phone(ann, 1).id)
    b = _page(inc, "push", _confirming_phone(ann, 2).id)
    delivery.deliver_pending()
    fake.said.update({1: ("ok", None), 2: ("ok", None)})
    for nid in (a, b):
        _sent_ago(nid, 200)
    if answers:
        fake.received[_get(b).relay_delivery_id] = now().isoformat()
    _due(a, b)
    push_outcomes.poll()
    assert len(_emails(inc)) == (0 if answers else 1)


def test_an_acknowledged_incident_wakes_nobody(fake):
    inc = _incident()
    n = _page(inc, "push", _confirming_phone(make_user()).id)
    delivery.deliver_pending()
    SessionLocal.get(Incident, inc.id).status = "acknowledged"
    SessionLocal.commit()
    fake.said[1] = ("ok", None)
    _sent_ago(n, 200)
    _due(n)
    push_outcomes.poll()
    assert not _emails(inc)


def test_waiting_for_the_phone_ends_with_what_google_said(fake):
    n = _page(_incident(), "push", _confirming_phone(make_user()).id)
    delivery.deliver_pending()
    row = _get(n)
    row.receipt_status, row.sent_at = "ok", now() - push_outcomes.GIVE_UP_AFTER * S
    SessionLocal.commit()
    _due(n)
    push_outcomes.poll()
    assert (_get(n).receipt_status, _get(n).receipt_check_at) == ("ok", None) and fake.asked == []
