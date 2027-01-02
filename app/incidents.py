"""Incidents and escalation: from "an alert opened" to "these people are told".

Flow:
  ingest opens an occurrence → `attach()` routes it (first matching route) and puts it in the
  open incident for its group key, creating one if needed → a new incident gets
  `next_step_at = now` → the dispatch loop's `run_due()` executes the due step: it resolves
  the step's targets to destinations and writes `pending` Notification rows in the SAME
  transaction that advances the incident → `delivery.deliver_pending()` sends them.

Rules worth knowing:
* Acknowledging stops escalation — for the incident AND all its open alerts. Acknowledging
  one alert acknowledges its incident: the page is about the incident, and a person who
  acknowledged any part of it is on it.
* A step whose open alerts are ALL silenced or inhibited is HELD (re-checked every
  SUPPRESSED_RECHECK_SECONDS), not skipped — when the silence ends, paging resumes where it was.
* An incident resolves when its last open alert resolves; if the route asked for it, every
  destination that was told about it is told it is over.
"""
import datetime as dt
import logging
import re

from prometheus_client import Counter
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from . import config as cfg
from . import locks, telephony
from . import settings as st
from .core import contact, matchers, routing
from .core import levels as lv
from .db import SessionLocal
from .i18n import count, text, Text, tr
from .models import (
    Channel, Device, EscalationPolicy, Incident, Inhibition, Notification, Occurrence, Route,
    Silence, Team, TeamMember, TimelineEvent, User, aware, now,
)

logger = logging.getLogger(__name__)

STEPS_RUN = Counter("shorthop_escalation_steps_total", "Escalation steps run, by outcome.",
                    ["outcome"])
for _o in ("notified", "no_targets", "held_suppressed", "exhausted"):
    STEPS_RUN.labels(_o)

SEVERITY_RANK = {"critical": 5, "page": 5, "error": 4, "high": 4, "warning": 3, "warn": 3,
                 "medium": 3, "info": 2, "low": 1}


def _rank(sev: str) -> int:
    return SEVERITY_RANK.get((sev or "").lower(), 0)


def _route_views(db) -> tuple[list[routing.RouteView], dict[str, Route]]:
    rows = db.scalars(select(Route)).all()
    views = [routing.RouteView(r.id, r.name, r.position, r.matchers or [], r.integration_ids,
                               r.group_by or [], r.enabled) for r in rows]
    return views, {r.id: r for r in rows}


def _incident_event(inc: Incident, kind: str, actor: str = "", detail: str = "") -> None:
    """Incident-level events are written onto each open alert's timeline, so the alert page
    tells the whole story without a second timeline to look at."""
    for occ in inc.alerts:
        if occ.resolved_at is None:
            occ.events.append(TimelineEvent(kind=kind, actor=actor, detail=detail))


def _slack(db, inc: Incident, reply: Text | str | None = None) -> None:
    """The incident changed: its Slack messages are redrawn by the dispatch loop, and `reply`
    goes into their threads. In the caller's transaction, so a rolled-back action leaves Slack
    alone. A Text is worded for each conversation; Jira gets the English. Whichever door the change came through (web, phone, MCP, Slack), Slack shows it."""
    from . import jira, slack
    slack.touch(db, inc.id, reply)
    jira.touch(db, inc.id, reply)   # the same line, as a comment on the incident's Jira issue


def _derive_level(inc: Incident) -> None:
    """Follow the alerts — unless a person set the level (core/levels.py)."""
    if inc.level_manual:
        return
    levels = st.incident_levels()
    labels = [(o.labels or {}).get(lv.LEVEL_LABEL) for o in inc.alerts if o.resolved_at is None]
    inc.level = lv.derive(levels, labels, inc.severity)


# --- routing new alerts into incidents --------------------------------------------------

def attach(new_alerts: list[Occurrence]) -> None:
    if not new_alerts:
        return
    db = SessionLocal
    views, by_id = _route_views(db)
    if not views:
        return
    t = now()
    for occ in new_alerts:
        view = routing.pick(views, occ.labels or {}, occ.integration_id)
        if view is None:
            continue
        route = by_id[view.id]
        key = routing.group_key(view, occ.labels or {})
        inc = db.scalar(select(Incident).where(Incident.group_key == key,
                                               Incident.resolved_at.is_(None)))
        fresh = inc is None
        if inc is None:
            inc = _open_incident(db, route, view, key, occ, t)
        elif _rank(occ.severity) > _rank(inc.severity) and not inc.level_manual:
            # A level a person set pins the severity too: their judgement beats a label.
            inc.severity = occ.severity
        occ.incident_id = inc.id
        if occ not in inc.alerts:
            inc.alerts.append(occ)
        _derive_level(inc)
        if not fresh:
            _slack(db, inc)
        occ.events.append(TimelineEvent(kind="routed", actor="shorthop",
                                        detail=f"route {route.name} → incident #{inc.number}"))
        if inc.status == "acknowledged" and occ.status == "firing":
            # It joined an incident somebody is already handling.
            occ.status, occ.acked_at, occ.acked_by = "acknowledged", inc.acked_at, inc.acked_by
    db.commit()


def _open_incident(db, route: Route, view: routing.RouteView, key: str, occ: Occurrence,
                   t: dt.datetime) -> Incident:
    labels = routing.group_labels(view, occ.labels or {})
    extra = ", ".join(f"{k}={v}" for k, v in labels.items() if k != "alertname" and v)
    # Serialise numbering across replicas (and request threads): max()+1 read by two
    # transactions at once gives two incidents the same #. Held until the commit.
    locks.xact_lock(db, locks.KEY_INCIDENT_NUMBER)
    number = (db.scalar(select(func.max(Incident.number))) or 0) + 1
    inc = Incident(
        number=number, route_id=route.id, team_id=route.team_id,
        escalation_policy_id=route.escalation_policy_id, group_key=key, group_labels=labels,
        title=(occ.alertname + (f" ({extra})" if extra else ""))[:300], severity=occ.severity,
        status="triggered", opened_at=t, notify_resolved=route.notify_resolved,
        next_step_at=t if route.escalation_policy_id else None,
    )
    db.add(inc)
    try:
        with db.begin_nested():
            db.flush()
    except IntegrityError:
        # Another request thread opened the same group a moment ago — use that one.
        existing = db.scalar(select(Incident).where(Incident.group_key == key,
                                                    Incident.resolved_at.is_(None)))
        if existing is not None:
            return existing
        raise
    # Only for an incident THIS call opened: the race above hands back one somebody else opened,
    # and they queued its triage.
    from . import triage
    triage.enqueue(db, inc, route, occ)
    return inc


# --- acknowledging and resolving ---------------------------------------------------------

def get(incident_id: str) -> Incident:
    inc = SessionLocal.get(Incident, incident_id)
    if inc is None:
        raise LookupError(text("incident not found"))
    return inc


def acknowledge(incident_id: str, actor: str) -> Incident:
    from .alerts import AlertError

    inc = get(incident_id)
    if inc.resolved_at is not None:
        raise AlertError(text("this incident is already resolved"))
    if inc.status != "acknowledged":
        t = now()
        inc.status, inc.acked_at, inc.acked_by, inc.next_step_at = "acknowledged", t, actor, None
        for occ in inc.alerts:
            if occ.resolved_at is None and occ.status == "firing":
                occ.status, occ.acked_at, occ.acked_by = "acknowledged", t, actor
                occ.events.append(TimelineEvent(kind="acknowledged", actor=actor,
                                                detail=f"incident #{inc.number}"))
        _slack(SessionLocal, inc, text(":white_check_mark: Acknowledged by {who}", who=actor))
        SessionLocal.commit()
    return inc


def team_policies(db, team: Team) -> list[EscalationPolicy]:
    """The policies that may page this team when nobody named one: just its default when it
    has one, else all it owns. Exactly one = no need to ask."""
    own = db.scalars(select(EscalationPolicy).where(EscalationPolicy.team_id == team.id)
                     .order_by(EscalationPolicy.name)).all()
    return [p for p in own if p.is_default] or list(own)


def reassign(incident_id: str, actor: str, team_id: str, policy_id: str | None,
             note: str | None = None, page: bool = True) -> Incident:
    """Move an incident to another team — it was routed wrong, or it turned out to be theirs.

    * The incident and its alerts take the new team; new alerts in the same group keep
      joining it, so it stays with the new team.
    * `policy_id` decides who is paged. None = the team's default policy, or its only one
      (the caller is told to choose otherwise — a silent "nobody" is worse).
    * Pages still QUEUED for the old policy are cancelled (status suppressed, with the reason):
      the old team should not get a page about something that is no longer theirs.
    * page=True (and always when still triggered): escalation restarts at step 1 of the new
      policy, now. An acknowledgement by the old team is cleared — it must not stop the new
      team being paged. page=False keeps an acknowledged incident acknowledged (the person on
      it is just moving ownership).
    """
    from .alerts import AlertError

    db = SessionLocal
    inc = get(incident_id)
    if inc.resolved_at is not None:
        raise AlertError(text("this incident is already resolved"))
    team = db.get(Team, team_id)
    if team is None:
        raise AlertError(text("that team does not exist"))
    if policy_id:
        policy = db.get(EscalationPolicy, policy_id)
        if policy is None:
            raise AlertError(text("that escalation policy does not exist"))
    else:
        own = team_policies(db, team)
        if len(own) != 1:
            raise AlertError(
                text("team {name} has no escalation policies — choose which one pages them", name=team.name) if not own
                else text("team {name} has {value} escalation policies — choose which one pages them",
                          name=team.name, value=len(own)))
        policy = own[0]
    if team.id == inc.team_id and policy.id == inc.escalation_policy_id:
        raise AlertError(text("the incident is already with that team and policy"))

    old_team = db.get(Team, inc.team_id) if inc.team_id else None
    old_policy = db.get(EscalationPolicy, inc.escalation_policy_id) if inc.escalation_policy_id else None
    t = now()
    from_txt = f"{old_team.name if old_team else 'no team'} ({old_policy.name if old_policy else 'no policy'})"
    to_txt = f"{team.name} ({policy.name})"

    cancelled = 0
    for n in db.scalars(select(Notification).where(Notification.incident_id == inc.id,
                                                   Notification.status == "pending")).all():
        if n.event in ("triggered", "escalated"):
            n.status, n.error = "suppressed", f"reassigned to {team.name} before it was sent"
            cancelled += 1

    inc.team_id, inc.escalation_policy_id = team.id, policy.id
    inc.reassigned_at, inc.reassigned_by = t, actor
    inc.reassign_note = f"from {from_txt}" + (f": {note.strip()}" if note and note.strip() else "")
    for occ in inc.alerts:
        occ.team_id = team.id

    repage = page or inc.status == "triggered"
    if repage:
        inc.status, inc.acked_at, inc.acked_by = "triggered", None, None
        inc.next_step, inc.pass_no, inc.next_step_at = 0, 0, t
        for occ in inc.alerts:
            if occ.resolved_at is None and occ.status == "acknowledged":
                occ.status, occ.acked_at, occ.acked_by = "firing", None, None
    detail = f"{from_txt} → {to_txt}" + (f" — {note.strip()}" if note and note.strip() else "")
    detail += "; paging the new team now" if repage else "; still acknowledged, nobody paged"
    if cancelled:
        detail += f"; {cancelled} queued page(s) to the old team cancelled"
    _incident_event(inc, "reassigned", actor, detail)
    line = text(":arrow_right: Moved by {who}: {change}; {outcome}", who=actor,
                change=f"{from_txt} → {to_txt}" + (f" — {note.strip()}" if note and note.strip() else ""),
                outcome=text("paging the new team now") if repage else text("still acknowledged, nobody paged"))
    if cancelled:
        line = count("{line}; {n} queued page to the old team cancelled",
                     "{line}; {n} queued pages to the old team cancelled", cancelled, line=line)
    _slack(db, inc, line)
    db.commit()
    return inc


def on_alert_acknowledged(occ: Occurrence, actor: str) -> None:
    if occ.incident_id:
        inc = SessionLocal.get(Incident, occ.incident_id)
        if inc is not None and inc.status == "triggered":
            acknowledge(inc.id, actor)


def resolve(incident_id: str, actor: str, category: str | None = None,
            note: str | None = None) -> Incident:
    """Resolve every open alert in the incident by hand (with the same fix note). On an
    incident that is already resolved — usually by its sender — this records WHAT FIXED IT on
    its alerts, which is the part only a person can add."""
    from . import alerts as alert_ops

    inc = get(incident_id)
    open_alerts = [o for o in inc.alerts if o.resolved_at is None]
    for occ in open_alerts or (list(inc.alerts) if (category or note) else []):
        alert_ops.resolve(occ.id, actor, category=category, note=note)
    inc = get(incident_id)
    if category or (note and note.strip()):
        what = (note or "").strip()
        if category:
            kind = text(category.replace("_", " "))
            what = text("{kind} — {what}", kind=kind, what=what) if what else kind
        _slack(SessionLocal, inc, text(":wrench: What fixed it ({who}): {what}", who=actor, what=what))
        SessionLocal.commit()
    return inc


def set_level(incident_id: str, actor: str, level: str) -> Incident:
    """A person sets the level (P1 …). The severity follows the level's mapping, and BOTH stop
    following the alerts from now on (`level_manual`).

    The new severity applies to every page from here on — the next escalation step and the
    contact rules it reads ("push me for critical"). Pages already queued are not rewritten;
    raise it and press Escalate now to page the next step at once."""
    from .alerts import AlertError

    inc = get(incident_id)
    if inc.resolved_at is not None:
        raise AlertError(text("this incident is already resolved"))
    levels = st.incident_levels()
    chosen = lv.find(levels, level)
    if chosen is None:
        raise AlertError(text("unknown level {level}; use one of: {names}", level=repr(level),
                              names=", ".join(x["name"] for x in levels)))
    old = text("{level} ({severity})", level=inc.level or text("no level"),
               severity=inc.severity or text("no severity"))
    if inc.level == chosen["name"] and inc.severity == chosen["severity"] and inc.level_manual:
        return inc
    inc.level, inc.severity = chosen["name"], chosen["severity"]
    inc.level_manual, inc.level_set_by, inc.level_set_at = True, actor, now()
    detail = f"{old} → {chosen['name']} ({chosen['severity']})"
    _incident_event(inc, "level", actor, detail)
    _slack(SessionLocal, inc, text(":label: Level set by {who}: {old} → {new}", who=actor, old=old,
                                   new=f"{chosen['name']} ({chosen['severity']})"))
    SessionLocal.commit()
    return inc


def escalate_now(incident_id: str, actor: str) -> Incident:
    """Run the next escalation step now instead of after its delay. Only while paging
    (triggered): escalating an acknowledged incident means un-acknowledging it, which is a
    different decision — move it or add a responder instead."""
    from .alerts import AlertError

    inc = get(incident_id)
    if inc.resolved_at is not None:
        raise AlertError(text("this incident is already resolved"))
    if inc.status != "triggered":
        raise AlertError(text("it is acknowledged, so nobody is being paged — add a responder or move it to another team instead"))
    if inc.next_step_at is None:
        raise AlertError(text("its escalation policy has no further steps — add a responder instead"))
    inc.next_step_at = now()
    _incident_event(inc, "escalation", actor, f"escalate now: step {inc.next_step + 1}")
    SessionLocal.commit()
    return inc


def add_responder(incident_id: str, actor: str, user_id: str | None = None,
                  schedule_id: str | None = None, note: str | None = None) -> list[dict]:
    """Page one more person (or whoever is on call for a schedule) about this incident now,
    outside its escalation policy. Works on an acknowledged incident too — "I need Ann on
    this" is exactly when it is asked. Their own contact rules decide how they are reached.
    Returns the destinations paged."""
    from .alerts import AlertError

    db = SessionLocal
    inc = get(incident_id)
    if inc.resolved_at is not None:
        raise AlertError(text("this incident is already resolved"))
    if bool(user_id) == bool(schedule_id):
        raise AlertError(text("name one person or one schedule"))
    if user_id:
        u = db.get(User, user_id)
        if u is None or u.disabled:
            raise AlertError(text("that person does not exist or is disabled"))
        target, who = {"type": "user", "id": u.id}, u.name or u.email
    else:
        from .models import Schedule
        sch = db.get(Schedule, schedule_id)
        if sch is None:
            raise AlertError(text("that schedule does not exist"))
        target, who = {"type": "schedule", "id": sch.id}, text("on call for {schedule}", schedule=sch.name)
    dests = _destinations(db, [target], inc.severity)
    # A delayed contact rule ("email me after 5 min if I have not reacted") is about being
    # paged by the policy; a person ASKED for is reached by every rule at once.
    immediate = [d for d in dests if not d.get("delay_minutes")] or dests
    if not immediate:
        raise AlertError(text("{who} cannot be reached — no email, phone or Slack to page", who=who))
    t = now()
    for d in immediate:
        db.add(Notification(incident_id=inc.id, event="triggered", step=None, kind=d["kind"],
                            target=(d["target"] + f" (added by {actor})")[:300],
                            destination=d["destination"][:500], channel_id=d["channel_id"],
                            status="pending", next_attempt_at=t))
    why = (note or "").strip()
    _incident_event(inc, "responder", actor, f"added responder {who}" + (f": {why}" if why else ""))
    _slack(db, inc, _with_note(text(":sos: {who} added responder {added}", who=actor, added=who), why))
    db.commit()
    return immediate


def _with_note(line: Text, note: str) -> Text:
    return text("{line}: {note}", line=line, note=note) if note else line


def add_note(incident_id: str, actor: str, note: str, kind: str = "note") -> Incident:
    """A note on the incident: written onto every open alert's timeline (and the Slack
    threads). On a resolved incident it goes on its alerts all the same — the debrief happens
    after. kind="suggestion" marks an automation's note (an AI triage summary), shown apart
    from people's notes everywhere it appears."""
    from .alerts import check_note

    note = check_note(note, kind)
    inc = get(incident_id)
    targets = [o for o in inc.alerts if o.resolved_at is None] or list(inc.alerts)
    for occ in targets:
        occ.events.append(TimelineEvent(kind=kind, actor=actor, detail=note[:4000]))
    _slack(SessionLocal, inc, text(":robot_face: Suggestion from {who} (unverified): {text}", who=actor, text=note[:2900])
           if kind == "suggestion" else f":memo: {actor}: {note[:2900]}")
    SessionLocal.commit()
    return inc


def snooze_matchers(inc: Incident) -> list[dict]:
    """The silence that covers THIS incident: its group labels (what made the alerts one
    incident), or — for a route that groups nothing — the alert name, when every alert shares
    one. Anything wider would silence other incidents too."""
    labels = {k: v for k, v in (inc.group_labels or {}).items() if v}
    if labels.get("alertname") == HELP_ALERTNAME:
        # A help request: THIS request only — the group labels would silence every future
        # request to the same team.
        req = next(((o.labels or {}).get("request") for o in inc.alerts if (o.labels or {}).get("request")), None)
        if not req:
            return []
        labels = {"alertname": HELP_ALERTNAME, "request": req}
    if not labels:
        names = {o.alertname for o in inc.alerts if o.resolved_at is None} or \
            {o.alertname for o in inc.alerts}
        if len(names) != 1:
            return []
        labels = {"alertname": names.pop()}
    return [{"name": k, "value": v, "isRegex": False, "isEqual": True}
            for k, v in sorted(labels.items())]


def silence(incident_id: str, actor: str, minutes: int, comment: str | None = None):
    """Silence the incident's alerts for a while — up to MAX_SILENCE_DAYS, like any silence.
    While it lasts nothing about the incident is sent: escalation HOLDS and resumes where it
    was when the silence ends, and the resolved notice is not sent either. It is an ordinary
    silence, so it is on the Silences page and can be ended there or on the incident.

    ("Snooze" is the old name for exactly this; `snooze` stays as an alias.)"""
    from . import alerts as alert_ops
    from .alerts import AlertError

    inc = get(incident_id)
    # A resolved incident may be silenced too: a flapping one is resolved between flaps, and a
    # silence on its labels is what keeps the next flap from opening a new page.
    m = snooze_matchers(inc)
    if not m:
        raise AlertError(text("this incident's alerts share no labels to silence on — make a silence on the Silences page"))
    days = cfg.MAX_SILENCE_DAYS
    if not 1 <= int(minutes) <= days * 24 * 60:
        raise AlertError(text("silence for 1 minute to {days} days", days=days))
    t = now()
    why = (comment or "").strip()
    s = alert_ops.create_silence(m, t, t + dt.timedelta(minutes=int(minutes)),
                                 why or f"silenced incident #{inc.number}", actor,
                                 team_id=inc.team_id)
    span = alert_ops.span_text(minutes)
    _incident_event(inc, "silenced", actor, f"for {span}" + (f": {why}" if why else ""))
    _slack(SessionLocal, inc, _with_note(text(":zzz: Silenced for {span} by {who}", span=span, who=actor), why))
    SessionLocal.commit()
    return s


snooze = silence


def unsilence(incident_id: str, actor: str) -> list:
    """End every silence covering this incident. Escalation picks up at once — not on the
    next recheck — because whoever ended it wants the incident live again."""
    from . import alerts as alert_ops

    inc = get(incident_id)
    ended = alert_ops.end_silences(inc.alerts, actor)
    n = len(ended)
    _incident_event(inc, "unsilenced", actor, f"ended {n} silence" + ("" if n == 1 else "s"))
    _slack(SessionLocal, inc, text(":bell: Silence ended by {who}", who=actor))
    resume_after_silence(inc.id)
    SessionLocal.commit()
    return ended


def resume_after_silence(incident_id: str) -> None:
    """A held escalation step is rechecked every SUPPRESSED_RECHECK_SECONDS; after a silence
    is ended by hand, run it now instead. Only a step within one recheck of now can be a held
    one — a step scheduled further out keeps its time (ending a silence must not skip the
    delay a policy puts between steps)."""
    inc = SessionLocal.get(Incident, incident_id)
    if inc is not None and inc.status == "triggered" and inc.next_step_at is not None:
        t = now()
        if t < aware(inc.next_step_at) <= t + dt.timedelta(seconds=cfg.SUPPRESSED_RECHECK_SECONDS):
            inc.next_step_at = t


HELP_ALERTNAME = "HelpRequested"
# A help request stays open until a person resolves it — it must never time out quietly.
HELP_OPEN_DAYS = 30


def find_team(ref: str) -> Team | None:
    """A team by slug or name, case-insensitive (`techops`, `TechOps`, `Tech Ops`)."""
    r = (ref or "").strip().lstrip("@#").lower()
    if not r:
        return None
    for t in SessionLocal.scalars(select(Team)).all():
        if r in (t.slug.lower(), t.name.lower(), t.name.lower().replace(" ", "")):
            return t
    return None


def page_team(team_id: str, actor: str, message: str, level: str | None = None,
              policy_id: str | None = None, via: str = "", request: str | None = None) -> Incident:
    """A person asks a team for help: a new incident owned by that team, paged NOW by the
    team's escalation policy — no alert sender involved.

    It is an ordinary incident with one alert from the built-in `shorthop` integration
    (`alertname=HelpRequested, team=<slug>`), so ack / resolve / snooze / reassign, the fix
    note and the history all work as for any other. Each request is its own alert (a unique
    `request` label) — two people asking for help are two problems — but the label is left out
    of the signature, so the history reads "this team was asked for help N times before".

    Level: the one named, else the most urgent — asking a team for help means "page them",
    and saying P3 is how to make it a softer ask. The level counts as set by a person.
    Policy: the one given, else the team's default, else its only one (as for a move);
    several and no default raises PolicyChoice.
    `request`: the caller's id for this request. A second call with the same one returns the
    incident the first one opened — a button clicked twice must not page twice."""
    import uuid

    from .alerts import AlertError, PolicyChoice
    from .core import identity
    from .selfmon import internal_integration

    db = SessionLocal
    message = (message or "").strip()
    if not message:
        raise AlertError(text("say what you need help with"))
    team = db.get(Team, team_id)
    if team is None:
        raise AlertError(text("that team does not exist"))
    if policy_id:
        policy = db.get(EscalationPolicy, policy_id)
        if policy is None:
            raise AlertError(text("that escalation policy does not exist"))
    else:
        own = team_policies(db, team)
        if not own:
            # None owned by the team: the one its routes already page it with, if just one.
            ids = {r.escalation_policy_id for r in db.scalars(select(Route).where(
                Route.team_id == team.id, Route.escalation_policy_id.is_not(None))).all()}
            own = [db.get(EscalationPolicy, i) for i in sorted(ids)]
        if not own:
            raise AlertError(text("team {name} has no escalation policy — give it one (Escalation), so Shorthop knows who to page", name=team.name))
        if len(own) > 1:
            raise PolicyChoice(text("team {name} is paged by {value} escalation policies ({names}) — choose which one", name=team.name, value=len(own), names=', '.join((p.name for p in own))), own)
        policy = own[0]
    levels = st.incident_levels()
    chosen = lv.find(levels, level) if level else levels[0]
    if chosen is None:
        raise AlertError(text("unknown level {level}; use one of: {names}", level=repr(level),
                              names=", ".join(x["name"] for x in levels)))

    internal = internal_integration()
    t = now()
    if request:
        # Under the same lock that numbers incidents, so two replicas cannot both miss it.
        locks.xact_lock(db, locks.KEY_INCIDENT_NUMBER)
        asked = db.scalar(select(Incident).where(
            Incident.group_key == identity.fingerprint("help", {"request": request})))
        if asked is not None:
            db.commit()
            return asked
    request = request or uuid.uuid4().hex[:12]
    labels = {"alertname": HELP_ALERTNAME, "team": team.slug, "severity": chosen["severity"],
              "level": chosen["name"], "request": request}
    sig, sig_labels = identity.signature(labels, ["request", "severity", "level"])
    occ = Occurrence(
        integration_id=internal.id, team_id=team.id,
        fingerprint=identity.fingerprint(internal.id, labels), signature=sig,
        signature_labels=sig_labels, alertname=HELP_ALERTNAME, severity=chosen["severity"],
        labels=labels, annotations={"summary": message[:2000], "requested_by": actor,
                                    **({"via": via} if via else {})},
        status="firing", started_at=t, last_seen_at=t,
        expires_at=t + dt.timedelta(days=HELP_OPEN_DAYS),
    )
    occ.events.append(TimelineEvent(kind="opened", actor=actor,
                                    detail=f"asked {team.name} for help" + (f" ({via})" if via else "")
                                    + f": {message[:2000]}"))
    db.add(occ)
    locks.xact_lock(db, locks.KEY_INCIDENT_NUMBER)
    number = (db.scalar(select(func.max(Incident.number))) or 0) + 1
    inc = Incident(
        number=number, route_id=None, team_id=team.id, escalation_policy_id=policy.id,
        group_key=identity.fingerprint("help", {"request": request}),
        group_labels={"alertname": HELP_ALERTNAME, "team": team.slug},
        title=f"{team.name}: {message}"[:300], severity=chosen["severity"], status="triggered",
        opened_at=t, notify_resolved=True, next_step_at=t,
        level=chosen["name"], level_manual=True, level_set_by=actor, level_set_at=t,
    )
    db.add(inc)
    db.flush()
    occ.incident_id = inc.id
    inc.alerts.append(occ)
    db.commit()
    return inc


def after_alerts_resolved(occs: list[Occurrence], actor: str = "") -> None:
    """Close each touched incident whose last open alert just resolved."""
    db = SessionLocal
    ids = {o.incident_id for o in occs if o.incident_id}
    for inc_id in ids:
        inc = db.get(Incident, inc_id)
        if inc is None or inc.resolved_at is not None:
            continue
        if any(o.resolved_at is None for o in inc.alerts):
            continue
        inc.status, inc.resolved_at, inc.resolved_by, inc.next_step_at = \
            "resolved", now(), actor or None, None
        _slack(db, inc, text(":large_green_circle: Resolved by {who}", who=actor) if actor
               else text(":large_green_circle: Resolved — every alert cleared"))
        if inc.notify_resolved:
            _enqueue_resolved(db, inc)
    db.commit()


# --- escalation ----------------------------------------------------------------------------

def reachable_by(db, u: User, method: str) -> bool:
    """Can this person be paged this way at all? Decides whether a step's `reach` applies."""
    if method == "push":
        return db.scalar(select(Device.id).where(
            Device.user_id == u.id, Device.revoked.is_(False), Device.push_token.is_not(None)).limit(1)) is not None
    return telephony.ready(method) and telephony.e164(u.phone) is not None


_TARGET = re.compile(r"(user|channel) (.+?)( \(team\)| \(on call\))?(?: — (.+?))?(?: \(after (\d+) min\))?(?: \(added by (.+)\))?", re.S)


def say_target(lang: str, target: str) -> str:
    """Whom a page went to, as `_destinations` and `add_responder` write it, in this language."""
    m = _TARGET.fullmatch(target or "") if lang != "en" else None
    if m is None:
        return target
    what, name, why, how, delay, actor = m.groups()
    out = tr(lang, "user {email}", email=name) if what == "user" else tr(lang, "channel {name}", name=name)
    if why:
        out += " (" + (tr(lang, "team##target") if "team" in why else tr(lang, "on call##target")) + ")"
    if how:
        out += " — " + {"text": tr(lang, "text##target"), "call": tr(lang, "call##target")}.get(how, how)
    if delay:
        out += " (" + tr(lang, "after {n} min", n=delay) + ")"
    if actor:
        out += " (" + tr(lang, "added by {actor}", actor=actor) + ")"
    return out


def _destinations(db, targets: list[dict], severity: str = "", reach: str | None = None) -> list[dict]:
    """Resolve step targets to concrete destinations, de-duplicated. A target that resolves to
    nothing (deleted user, empty team, disabled channel) is reported, not silently dropped.
    `delay_minutes` > 0 = a page from a person's delayed contact rule.

    `reach` = the step says how its people are paged (push, a text, a call), at once and instead
    of by their own rules. ☠️ Somebody who cannot be reached that way is paged by their own
    rules after all: a missing phone number must not mean that nobody is told."""
    out, seen = [], set()

    def add(kind, target, destination, channel_id=None, delay=0):
        k = (kind, destination, channel_id, delay)
        if destination and k not in seen:
            seen.add(k)
            out.append({"kind": kind, "target": target, "destination": destination,
                        "channel_id": channel_id, "delay_minutes": delay})

    def person(u, why=""):
        """A person is paged by THEIR rules (My account → How I'm paged): each rule that
        admits this severity is a page, by email or on every paired phone, after its delay.
        No rules = email + every phone at once."""
        devices = None
        rules = contact.applicable(u.contact_rules, severity)
        if reach and reachable_by(db, u, reach):
            rules = [{"method": reach, "delay_minutes": 0}]
        for rule in rules:
            delay = rule["delay_minutes"]
            later = f" (after {delay} min)" if delay else ""
            if rule["method"] == "email":
                add("email", f"user {u.email}{why}{later}", u.email, None, delay)
            elif rule["method"] == "slack":
                # The DM conversation is found at send time (by email the first time).
                add("slack", f"user {u.email}{why} — Slack{later}", f"user:{u.id}", None, delay)
            elif rule["method"] in contact.NEED_A_NUMBER:
                # The number is read at send time and never written to the delivery log.
                what = "text" if rule["method"] == "sms" else "call"
                add(rule["method"], f"user {u.email}{why} — {what}{later}", f"user:{u.id}", None, delay)
            else:
                if devices is None:
                    devices = db.scalars(select(Device).where(
                        Device.user_id == u.id, Device.revoked.is_(False),
                        Device.push_token.is_not(None))).all()
                for dev in devices:
                    add("push", f"user {u.email}{why} — {dev.name}{later}", dev.id, None, delay)

    for t in targets or []:
        typ, tid = t.get("type"), t.get("id")
        if typ == "user":
            u = db.get(User, tid)
            if u is not None and not u.disabled:
                person(u)
        elif typ == "team":
            for m in db.scalars(select(TeamMember).where(TeamMember.team_id == tid)).all():
                if m.user and not m.user.disabled:
                    person(m.user, " (team)")
        elif typ == "schedule":
            from .schedules import on_call_user
            u = on_call_user(tid)
            if u is not None:
                person(u, " (on call)")
        elif typ == "channel":
            ch = db.get(Channel, tid)
            if ch is None or not ch.enabled:
                continue
            if ch.kind == "email":
                for addr in (ch.config or {}).get("to", []):
                    add("email", f"channel {ch.name}", addr, ch.id)
            elif ch.kind == "webhook":
                # The URL is often the credential (Slack, Telegram) — the log shows the origin.
                from .delivery import redact_url
                add("webhook", f"channel {ch.name}",
                    redact_url((ch.config or {}).get("url", "")), ch.id)
            elif ch.kind == "slack":
                cfg_ = ch.config or {}
                add("slack", f"channel {ch.name}",
                    "#" + (cfg_.get("channel_name") or cfg_.get("channel_id") or "?"), ch.id)
            elif ch.kind == "jira":
                add("jira", f"channel {ch.name}",
                    "Jira " + ((ch.config or {}).get("project_key") or "?"), ch.id)
            elif ch.kind == "phone":
                # The number stays out of the delivery log, like a person's.
                add("sms" if (ch.config or {}).get("method") == "sms" else "voice",
                    f"channel {ch.name}", f"channel:{ch.id}", ch.id)
    return out


def _suppressed(db, inc: Incident) -> str | None:
    """Why the incident should not page right now, or None. Every open alert must be
    silenced or inhibited — one live alert is enough to page."""
    open_alerts = [o for o in inc.alerts if o.resolved_at is None]
    if not open_alerts:
        return "no open alerts"
    t = now()
    silences = db.scalars(select(Silence).where(Silence.starts_at <= t, Silence.ends_at > t)).all()
    rules = [{"source_matchers": r.source_matchers, "target_matchers": r.target_matchers,
              "equal": r.equal or []}
             for r in db.scalars(select(Inhibition).where(Inhibition.enabled.is_(True))).all()]
    firing = [o.labels or {} for o in db.scalars(select(Occurrence).where(
        Occurrence.resolved_at.is_(None))).all()] if rules else []
    reasons = []
    for o in open_alerts:
        labels = o.labels or {}
        if any(matchers.matches(s.matchers, labels) for s in silences):
            reasons.append("silenced")
        elif rules and routing.inhibited(labels, firing, rules):
            reasons.append("inhibited")
        else:
            return None
    return " and ".join(sorted(set(reasons)))


def _claim_due(db, t: dt.datetime, skip: set[str]) -> Incident | None:
    """Lock ONE due incident for this transaction, skipping any another replica holds.

    ⚠️ The due conditions are re-evaluated under the lock, never trusted from an earlier
    read: the other replica may have run the step and committed a moment ago, and running it
    again is a duplicate page. `SKIP LOCKED` makes two replicas share the queue instead of
    queueing behind each other. On SQLite `with_for_update` is a no-op (one process)."""
    return db.scalar(select(Incident).where(
        Incident.status == "triggered", Incident.next_step_at.is_not(None),
        Incident.next_step_at <= t, Incident.id.not_in(skip or {""}))
        .order_by(Incident.next_step_at).limit(1).with_for_update(skip_locked=True))


def run_due(limit: int = 50) -> int:
    """Run every escalation step that is due, one claimed incident per transaction.
    Safe with several replicas. Returns how many ran."""
    db = SessionLocal
    t = now()
    ran, failed = 0, set()
    while ran + len(failed) < limit:
        inc = _claim_due(db, t, failed)  # a failed step stays due; retried next tick
        if inc is None:
            db.rollback()
            break
        try:
            _run_step(db, inc, t)
            db.commit()
            ran += 1
        except Exception:  # noqa: BLE001 — one broken incident must not stop the others
            db.rollback()
            failed.add(inc.id)
            logger.exception("escalation step failed for incident %s", inc.id)
    return ran


def _run_step(db, inc: Incident, t: dt.datetime) -> None:
    policy = db.get(EscalationPolicy, inc.escalation_policy_id) if inc.escalation_policy_id else None
    steps = (policy.steps if policy else None) or []
    if not steps:
        inc.next_step_at = None
        STEPS_RUN.labels("no_targets").inc()
        return

    why = _suppressed(db, inc)
    if why:
        inc.next_step_at = t + dt.timedelta(seconds=cfg.SUPPRESSED_RECHECK_SECONDS)
        STEPS_RUN.labels("held_suppressed").inc()
        return

    idx = inc.next_step
    step = steps[idx]
    dests = _destinations(db, step.get("targets", []), inc.severity, step.get("reach"))
    event = "triggered" if (idx == 0 and inc.pass_no == 0) else "escalated"
    for d in dests:
        delay = d.get("delay_minutes", 0)
        db.add(Notification(incident_id=inc.id, event=event, step=idx, kind=d["kind"],
                            target=d["target"][:300], destination=d["destination"][:500],
                            channel_id=d["channel_id"], status="pending",
                            next_attempt_at=t + dt.timedelta(minutes=delay),
                            until_ack=delay > 0))
    _incident_event(inc, "notified" if dests else "escalation", "shorthop",
                    (f"step {idx + 1}: " + ", ".join(d["target"] for d in dests)) if dests
                    else f"step {idx + 1} has no reachable targets")
    if event == "escalated":
        who = ", ".join(sorted({d["target"].split(" (")[0].split(" — ")[0] for d in dests}))
        _slack(db, inc, text(":rotating_light: Escalated — step {n}: {who}", n=idx + 1,
                              who=who or text("nobody reachable")))
    STEPS_RUN.labels("notified" if dests else "no_targets").inc()

    # Advance: next step after its delay, or start the next pass, or stop.
    if idx + 1 < len(steps):
        inc.next_step = idx + 1
        inc.next_step_at = t + dt.timedelta(minutes=float(steps[idx + 1].get("delay_minutes", 0)))
    elif inc.pass_no < (policy.repeat or 0):
        inc.pass_no += 1
        inc.next_step = 0
        inc.next_step_at = t + dt.timedelta(minutes=float(steps[0].get("delay_minutes", 0)) or 5)
    else:
        inc.next_step_at = None
        STEPS_RUN.labels("exhausted").inc()


def _enqueue_resolved(db, inc: Incident) -> None:
    """Tell everyone who was told about it that it is over (each destination once). Not by text
    or call: those are for waking somebody up."""
    told = db.scalars(select(Notification).where(
        Notification.incident_id == inc.id, Notification.event.in_(("triggered", "escalated")),
        Notification.status.in_(("pending", "sent")))).all()
    seen = set()
    for n in told:
        if n.until_ack and n.status == "pending":
            continue  # a delayed page that never went out: nothing to take back
        if n.kind in contact.NEED_A_NUMBER:
            continue
        k = (n.kind, n.destination, n.channel_id)
        if k in seen:
            continue
        seen.add(k)
        db.add(Notification(incident_id=inc.id, event="resolved", step=None, kind=n.kind,
                            target=n.target, destination=n.destination, channel_id=n.channel_id,
                            status="pending", next_attempt_at=now()))


def explain_routing(labels: dict[str, str], integration_id: str) -> dict:
    """For the routing tester: every route in order, whether it matched and why."""
    views, by_id = _route_views(SessionLocal)
    rows, chosen = [], None
    for v in sorted(views, key=lambda r: (r.position, r.name)):
        ok, why = routing.explain(v, labels, integration_id)
        if ok and chosen is None:
            chosen = v.id
        rows.append({"route_id": v.id, "name": v.name, "matched": ok, "why": why,
                     "chosen": ok and chosen == v.id})
    return {"chosen_route_id": chosen,
            "group_labels": routing.group_labels(next(v for v in views if v.id == chosen), labels)
            if chosen else {},
            "routes": rows}


def ages(inc: Incident) -> dict:
    return {"open_alerts": sum(1 for o in inc.alerts if o.resolved_at is None),
            "alerts": len(inc.alerts),
            "next_step_in_s": max(0, int((aware(inc.next_step_at) - now()).total_seconds()))
            if inc.next_step_at else None}
