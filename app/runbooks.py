"""Runbooks: how to fix an alert, one per alert signature (triage.md, P3).

Three kinds of text, kept apart on purpose:
  runbook     — written by people, edited over time, for EVERY future occurrence;
  fix note    — written by a person at resolve, about THIS occurrence (history);
  suggestion  — written by an agent, about this incident, unverified.
A suggestion becomes knowledge only when a person promotes it: the editor opens pre-filled and
they save it. Saving is what makes it theirs.

Who may edit: `alerts:write` on the alert's team, or any `alerts:write` holder when the alert
has no team; admins and `config:write` always. Every save is a new version; nothing is lost.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import and_, func, select

from .alerts import AlertError
from . import i18n
from .db import SessionLocal
from .models import (
    Incident, Occurrence, Route, Runbook, RunbookVersion, SuggestionMark, TeamMember, TimelineEvent,
    TriageJob, now,
)

MAX_TITLE = 200
MAX_BODY = 20_000
VERDICTS = ("right", "wrong")


def get(signature: str) -> Runbook | None:
    return SessionLocal.scalar(select(Runbook).where(Runbook.signature == signature))


def for_signatures(signatures) -> dict[str, Runbook]:
    sigs = {s for s in signatures if s}
    if not sigs:
        return {}
    return {r.signature: r for r in SessionLocal.scalars(
        select(Runbook).where(Runbook.signature.in_(sigs))).all()}


def _latest_occurrence(signature: str) -> Occurrence | None:
    return SessionLocal.scalar(select(Occurrence).where(Occurrence.signature == signature)
                               .order_by(Occurrence.started_at.desc()).limit(1))


def _alert_team(occ: Occurrence | None) -> str | None:
    """An alert's team: its own (from its integration), else the team of the incident it was
    routed into — which is where a routed alert's team actually lives."""
    if occ is None:
        return None
    if occ.team_id:
        return occ.team_id
    if occ.incident_id:
        inc = SessionLocal.get(Incident, occ.incident_id)
        return inc.team_id if inc else None
    return None


def team_of(signature: str) -> str | None:
    """The team a runbook belongs to: its own once it exists, else the newest alert's."""
    rb = get(signature)
    if rb is not None:
        return rb.team_id
    return _alert_team(_latest_occurrence(signature))


def can_edit(identity, team_id: str | None) -> bool:
    if identity is None:
        return False
    if identity.can("config:write"):
        return True
    if not identity.can("alerts:write"):
        return False
    if team_id is None:
        return True
    return SessionLocal.scalar(select(TeamMember.id).where(
        TeamMember.team_id == team_id, TeamMember.user_id == identity.user_id)) is not None


def save(signature: str, title: str, body: str, identity,
         source_event_id: int | None = None) -> Runbook:
    """Create or update the runbook for a signature, as a new version. Raises LookupError for a
    signature no alert has ever had (a runbook for nothing), AlertError for bad input, and
    PermissionError for someone not on the alert's team."""
    title, body = (title or "").strip(), (body or "").strip()
    if len(title) > MAX_TITLE:
        raise AlertError(i18n.text("the title is longer than {max} characters", max=MAX_TITLE))
    if len(body) > MAX_BODY:
        raise AlertError(i18n.text("the runbook is longer than {max} characters", max=MAX_BODY))
    if not body:
        raise AlertError(i18n.text("a runbook needs some text — what to check, what fixes it"))
    db = SessionLocal
    rb = get(signature)
    occ = _latest_occurrence(signature)
    if rb is None and occ is None:
        raise LookupError(i18n.text("no alert with that signature"))
    team_id = rb.team_id if rb is not None else _alert_team(occ)
    if not can_edit(identity, team_id):
        raise PermissionError(i18n.text("only the alert's team can edit its runbook"))
    if source_event_id is not None:
        ev = db.get(TimelineEvent, source_event_id)
        if ev is None or ev.kind != "suggestion" or ev.occurrence.signature != signature:
            raise AlertError(i18n.text("that is not a suggestion on this alert"))
    t = now()
    if rb is None:
        rb = Runbook(signature=signature, alertname=occ.alertname, team_id=team_id, version=0,
                     created_at=t)
        db.add(rb)
    elif rb.title == (title or rb.alertname) and rb.body == body:
        return rb   # nothing changed: no empty version
    rb.title = title or rb.alertname
    rb.body = body
    rb.version += 1
    rb.updated_by, rb.updated_at = identity.name, t
    if source_event_id is not None:
        rb.source_event_id = source_event_id
    db.flush()
    db.add(RunbookVersion(runbook_id=rb.id, version=rb.version, title=rb.title, body=body,
                          edited_by=identity.name, edited_at=t))
    db.commit()
    return rb


def versions(rb: Runbook) -> list[RunbookVersion]:
    return SessionLocal.scalars(select(RunbookVersion).where(RunbookVersion.runbook_id == rb.id)
                                .order_by(RunbookVersion.version.desc())).all()


def text(rb: Runbook) -> str:
    """One runbook as plain text, for an agent's context and for Slack."""
    return f"{rb.alertname} — {rb.title}\n{rb.body}".strip()


# --- marks on suggestions ----------------------------------------------------------------

def mark(event_id: int, user_email: str, verdict: str | None) -> dict:
    """Right, wrong, or None to take a mark back. One per person per suggestion."""
    db = SessionLocal
    ev = db.get(TimelineEvent, event_id)
    if ev is None or ev.kind != "suggestion":
        raise LookupError(i18n.text("suggestion not found"))
    if verdict is not None and verdict not in VERDICTS:
        raise AlertError(i18n.text("verdict must be right or wrong"))
    row = db.scalar(select(SuggestionMark).where(SuggestionMark.event_id == event_id,
                                                 SuggestionMark.user_email == user_email))
    if verdict is None:
        if row is not None:
            db.delete(row)
    elif row is None:
        db.add(SuggestionMark(event_id=event_id, user_email=user_email, verdict=verdict))
    else:
        row.verdict = verdict
    db.commit()
    return marks_for([event_id], user_email).get(event_id, _empty())


def _empty() -> dict:
    return {"right": 0, "wrong": 0, "mine": None}


def marks_for(event_ids, user_email: str | None) -> dict[int, dict]:
    ids = list({i for i in event_ids if i is not None})
    if not ids:
        return {}
    out = {i: _empty() for i in ids}
    for eid, verdict, n in SessionLocal.execute(
            select(SuggestionMark.event_id, SuggestionMark.verdict, func.count())
            .where(SuggestionMark.event_id.in_(ids))
            .group_by(SuggestionMark.event_id, SuggestionMark.verdict)).all():
        out[eid][verdict] = n
    if user_email:
        for eid, verdict in SessionLocal.execute(
                select(SuggestionMark.event_id, SuggestionMark.verdict)
                .where(SuggestionMark.event_id.in_(ids),
                       SuggestionMark.user_email == user_email)).all():
            out[eid]["mine"] = verdict
    return out


def suggestion_stats(since: dt.datetime) -> dict:
    """For Insight: how many suggestions were written and how people marked them. A suggestion
    written on an incident lands on each of its open alerts' timelines, so suggestions are
    counted by (author, text) — and marks by mark."""
    db = SessionLocal
    written = db.execute(select(TimelineEvent.actor, TimelineEvent.detail)
                         .where(TimelineEvent.kind == "suggestion", TimelineEvent.at >= since)
                         .distinct()).all()
    rows = dict(db.execute(select(SuggestionMark.verdict, func.count())
                           .join(TimelineEvent, TimelineEvent.id == SuggestionMark.event_id)
                           .where(TimelineEvent.at >= since)
                           .group_by(SuggestionMark.verdict)).all())
    right, wrong = rows.get("right", 0), rows.get("wrong", 0)
    return {"written": len(written), "right": right, "wrong": wrong,
            # None, not 0, when nobody marked anything: "no data" is not "always wrong".
            "hit_rate": round(right / (right + wrong), 3) if right + wrong else None}


# --- P5: the learning loop -----------------------------------------------------------------

def latest_suggestion(inc: Incident, user_email: str | None) -> dict | None:
    """The newest AI suggestion on an incident's alerts, with its marks: shown beside "What
    fixed it?" so the person resolving can say whether it was right — the moment they know."""
    ids = [o.id for o in inc.alerts]
    if not ids:
        return None
    ev = SessionLocal.scalar(select(TimelineEvent).where(
        TimelineEvent.occurrence_id.in_(ids), TimelineEvent.kind == "suggestion")
        .order_by(TimelineEvent.at.desc(), TimelineEvent.id.desc()).limit(1))
    if ev is None:
        return None
    return {"event_id": ev.id, "actor": ev.actor, "detail": ev.detail, "at": ev.at,
            "marks": marks_for([ev.id], user_email).get(ev.id, _empty())}


def _rate(right: int, wrong: int) -> float | None:
    return round(right / (right + wrong), 3) if right + wrong else None


def triage_quality(since: dt.datetime) -> dict:
    """For Insight: is triage any use, and where? Hit rate per route and per agent (marks
    only), time to acknowledge on incidents that got a suggestion vs those that did not, and
    the built-in engine's cost per useful note (a suggestion marked right more than wrong)."""
    from .core import insight as core
    db = SessionLocal
    rows = db.execute(
        select(Route.name, TimelineEvent.actor, SuggestionMark.verdict, func.count())
        .join(TimelineEvent, TimelineEvent.id == SuggestionMark.event_id)
        .join(Occurrence, Occurrence.id == TimelineEvent.occurrence_id)
        .join(Incident, Incident.id == Occurrence.incident_id, isouter=True)
        .join(Route, Route.id == Incident.route_id, isouter=True)
        .where(TimelineEvent.at >= since)
        .group_by(Route.name, TimelineEvent.actor, SuggestionMark.verdict)).all()
    by_route: dict[str, list[int]] = {}
    by_agent: dict[str, list[int]] = {}
    for route, actor, verdict, n in rows:
        for bucket, key in ((by_route, route or "(no route)"), (by_agent, actor or "?")):
            pair = bucket.setdefault(key, [0, 0])
            pair[0 if verdict == "right" else 1] += n

    def listing(bucket):
        return sorted(({"name": k, "right": r, "wrong": w, "hit_rate": _rate(r, w)}
                       for k, (r, w) in bucket.items()), key=lambda x: (-(x["right"] + x["wrong"]), x["name"]))

    # Time to acknowledge: incidents that got a suggestion vs the rest. Correlation, not cause.
    with_sugg = set(db.scalars(select(Occurrence.incident_id).join(
        TimelineEvent, TimelineEvent.occurrence_id == Occurrence.id).where(
        TimelineEvent.kind == "suggestion", Occurrence.incident_id.is_not(None)).distinct()).all())
    tta: dict[str, list[float]] = {"with": [], "without": []}
    for iid, opened, acked in db.execute(select(Incident.id, Incident.opened_at, Incident.acked_at)
                                         .where(Incident.opened_at >= since, Incident.acked_at.is_not(None))).all():
        secs = (_aware(acked) - _aware(opened)).total_seconds()
        tta["with" if iid in with_sugg else "without"].append(secs)

    # Cost per useful note (built-in only: its notes and its costs are both known).
    cost = db.scalar(select(func.coalesce(func.sum(TriageJob.cost), 0.0)).where(
        TriageJob.model.is_not(None), TriageJob.finished_at >= since)) or 0.0
    marks = db.execute(select(TimelineEvent.actor, TimelineEvent.detail, SuggestionMark.verdict, func.count())
                       .join(SuggestionMark, SuggestionMark.event_id == TimelineEvent.id)
                       .where(TimelineEvent.at >= since, TimelineEvent.actor.like("ai-triage (%"))
                       .group_by(TimelineEvent.actor, TimelineEvent.detail, SuggestionMark.verdict)).all()
    notes: dict[tuple, list[int]] = {}
    for actor, detail, verdict, n in marks:
        pair = notes.setdefault((actor, detail), [0, 0])
        pair[0 if verdict == "right" else 1] += n
    useful = sum(1 for r, w in notes.values() if r > w)
    return {
        "by_route": listing(by_route), "by_agent": listing(by_agent),
        "time_to_ack": {k: {"n": len(v), "p50_s": core.percentile(v, 0.5)} for k, v in tta.items()},
        "builtin_cost": round(float(cost), 4), "useful_notes": useful,
        # None, not 0 or infinity, when there is nothing to divide by.
        "cost_per_useful_note": round(float(cost) / useful, 4) if useful else None,
    }


def _aware(v: dt.datetime) -> dt.datetime:
    return v if v.tzinfo else v.replace(tzinfo=dt.timezone.utc)


def candidates(days: int = 90, min_fired: int = 5, min_fixes: int = 2, limit: int = 20) -> list[dict]:
    """Alerts that deserve a runbook: fired often, fixed by hand with notes several times, and
    no runbook yet. A queue for a person — the draft is what people already wrote, not a guess."""
    db = SessionLocal
    since = now() - dt.timedelta(days=days)
    has_note = and_(Occurrence.resolution_note.is_not(None), Occurrence.resolution_note != "")
    rows = db.execute(
        select(Occurrence.signature, func.max(Occurrence.alertname), func.count(),
               func.count().filter(has_note), func.max(Occurrence.started_at))
        .where(Occurrence.started_at >= since)
        .group_by(Occurrence.signature)
        .having(func.count() >= min_fired, func.count().filter(has_note) >= min_fixes)).all()
    sigs = [r[0] for r in rows]
    covered = set(db.scalars(select(Runbook.signature).where(Runbook.signature.in_(sigs))).all()) if sigs else set()
    out = []
    for sig, name, fired, fixes, last in rows:
        if sig in covered:
            continue
        latest = db.scalar(select(Occurrence.id).where(Occurrence.signature == sig)
                           .order_by(Occurrence.started_at.desc()).limit(1))
        out.append({"signature": sig, "alertname": name, "fired": fired, "fixes": fixes,
                    "last_started_at": last, "alert_id": latest})
    out.sort(key=lambda r: (-r["fixes"], -r["fired"], r["alertname"]))
    return out[:limit]
