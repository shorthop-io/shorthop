"""AI triage: hand new incidents to an agent that investigates them (design: triage.md).

P1 — the switch is on the ROUTE (`routes.triage_profile_id`), the work is a QUEUE:

  `incidents._open_incident` → `enqueue()` writes a `triage_jobs` row in the same transaction
  that opens the incident → the TRIAGE loop (its own thread, see scheduler.py) runs
  `run_due()` → webhook mode POSTs the incident to the profile's channel, and the operator's
  agent writes back a suggestion note (`POST /incidents/{id}/notes {"kind": "suggestion"}`).

P2 — one triage per BURST, not per incident (rules in core/triage_context.py):

  A job waits the profile's collection window before it is sent. An incident that opens
  meanwhile on a route with the SAME profile, and is related to the job's incidents (a shared
  merge label, the same alert, or alerts that history says fire together), JOINS that job: it
  gets a `merged` row of its own and the job's deadline moves a little later, capped at the
  profile's maximum window. When the job runs, the most urgent incident (then the oldest) is the
  PRIMARY: the agent is given its id to write the note on, its team owns the investigation, and
  every other incident in the burst gets a pointer on its timeline and Slack thread. Teams do
  not limit a burst; profiles do, because a profile is a choice of where alert text may go.

Rules worth knowing:
* Triage never delays or blocks a page. It is not in the dispatch loop: a webhook that hangs
  for its full timeout here costs a late NOTE, never a late page.
* A job is claimed with `SKIP LOCKED` and the row lock is held while it is sent (like
  notifications), so replicas share the queue and nothing is triaged twice. `enqueue` also
  skips a locked job: an incident never joins a burst that is already being sent.
* A burst whose incidents have ALL resolved before it ran is `skipped` — nobody is waiting.
* A failure is retried with the delivery backoff, then `failed` with the reason, and the
  incident's timeline says so: "triage failed" must be visible, not a note that never came.
"""
from __future__ import annotations

import datetime as dt
import logging
import time

from prometheus_client import Counter, Gauge
from sqlalchemy import func, select

from . import config as cfg
from . import delivery, llm
from . import settings as st
from .core import levels as lv
from .core import triage_context as tc
from .db import SessionLocal
from . import i18n
from .i18n import text
from .models import Channel, Incident, Occurrence, Route, Team, TriageJob, TriageProfile, aware, now

logger = logging.getLogger(__name__)

JOBS = Counter("shorthop_triage_jobs_total", "Triage jobs finished, by outcome.", ["outcome"])
for _o in ("done", "retry", "failed", "skipped", "merged"):
    JOBS.labels(_o)
RUNS_COST = Counter("shorthop_triage_cost_usd_total",
                    "Estimated model cost of built-in triage runs, in USD (unknown prices count 0).")
LAST_TICK = Gauge("shorthop_triage_last_tick_timestamp_seconds",
                  "Unix time of the last completed triage-loop tick.")

MODES = ("webhook", "builtin")   # builtin = app/triage_engine.py (P4)
RECENT = dt.timedelta(minutes=15)     # "also happening right now", for the agent's context
UPDATE_WINDOW = dt.timedelta(minutes=15)   # P5: a related incident this soon after a note → one update
PAIRS_DAYS = 14                       # history read for "fires together"
PAIRS_TTL_S = 600
PAIRS_MIN_RATIO = 0.3                 # a profile threshold below this behaves as this

# Signature pairs that fire together, refreshed by the triage loop (never on the ingest path:
# reading two weeks of history is not something a new alert should wait for). Per process;
# until the first refresh only labels and same-alert merge.
_pairs: dict[frozenset, float] = {}
_pairs_at: float | None = None


def refresh_pairs(force: bool = False) -> None:
    global _pairs, _pairs_at
    if not force and _pairs_at is not None and time.monotonic() - _pairs_at < PAIRS_TTL_S:
        return
    from . import insight
    from .core import insight as core

    eps, _ = insight._episodes(now() - dt.timedelta(days=PAIRS_DAYS))
    rows = core.correlations(eps, min_ratio=PAIRS_MIN_RATIO, limit=100_000)
    _pairs = {frozenset((r["a"], r["b"])): r["ratio"] for r in rows}
    _pairs_at = time.monotonic()


def merge_labels(profile: TriageProfile) -> list[str]:
    return list(profile.merge_labels) if profile.merge_labels is not None else list(tc.DEFAULT_MERGE_LABELS)


def _view(inc: Incident, levels: list[dict], extra: Occurrence | None = None) -> tc.IncView:
    alerts = list(inc.alerts) + ([extra] if extra is not None and extra not in inc.alerts else [])
    labels: dict[str, str] = dict(inc.group_labels or {})
    for o in alerts:
        for k, v in (o.labels or {}).items():
            labels.setdefault(k, v)
    return tc.IncView(id=inc.id, number=inc.number, opened_at=aware(inc.opened_at),
                      level_rank=lv.rank(levels, inc.level), resolved=inc.resolved_at is not None,
                      labels=labels, signatures={o.signature for o in alerts if o.signature})


def enqueue(db, inc: Incident, route: Route, occ: Occurrence | None = None) -> TriageJob | None:
    """Queue triage for a freshly opened incident, if its route asks for it — joining a pending
    burst of the same profile when it is related. Called inside the transaction that opens the
    incident, so a rolled-back incident leaves no job behind. `occ` is the alert that opened it
    (not attached to the incident yet)."""
    if not route.triage_profile_id:
        return None
    profile = db.get(TriageProfile, route.triage_profile_id)
    if profile is None or not profile.enabled:
        return None
    t = now()
    levels = st.incident_levels()
    new = _view(inc, levels, occ)
    oldest = t - dt.timedelta(seconds=max(profile.max_window_s, profile.collection_window_s))
    candidates = db.scalars(select(TriageJob).where(
        TriageJob.status == "pending", TriageJob.profile_id == profile.id,
        TriageJob.merged_into_id.is_(None), TriageJob.attempts == 0,
        TriageJob.created_at >= oldest)
        .order_by(TriageJob.created_at).with_for_update(skip_locked=True)).all()
    for job in candidates:
        # Only what is still happening: an incident that already resolved says nothing about a
        # new one, and a burst that is all resolved will be skipped, not sent.
        members = [m for m in (db.get(Incident, i) for i in job.incident_ids or [])
                   if m is not None and m.resolved_at is None]
        if not members:
            continue
        why = tc.related(new, [_view(m, levels) for m in members], merge_labels(profile),
                         _pairs, profile.related_threshold)
        if why:
            job.incident_ids = [*(job.incident_ids or []), inc.id]   # a NEW list: JSON tracks assignment
            job.not_before = tc.extend(aware(job.not_before), aware(job.created_at), t,
                                       profile.collection_window_s, profile.max_window_s)
            row = TriageJob(incident_id=inc.id, profile_id=profile.id, profile_name=profile.name,
                            incident_ids=[inc.id], status="merged", merged_into_id=job.id,
                            why=why, not_before=t, finished_at=t)
            db.add(row)
            JOBS.labels("merged").inc()
            return row
    update = _queue_update(db, inc, new, profile, levels, t)
    if update is not None:
        return update
    job = TriageJob(incident_id=inc.id, profile_id=profile.id, profile_name=profile.name,
                    incident_ids=[inc.id],
                    not_before=t + dt.timedelta(seconds=profile.collection_window_s))
    db.add(job)
    return job


def _queue_update(db, inc: Incident, new: tc.IncView, profile: TriageProfile, levels,
                  t: dt.datetime) -> TriageJob | None:
    """P5 — the picture changed after the note was written: a related incident opened within
    UPDATE_WINDOW of a finished triage. Queue ONE update of that burst (never a second: a burst
    still growing after its update is a new burst, and gets triage of its own)."""
    since = t - UPDATE_WINDOW
    done = db.scalars(select(TriageJob).where(
        TriageJob.status == "done", TriageJob.profile_id == profile.id,
        TriageJob.merged_into_id.is_(None), TriageJob.update_of_id.is_(None),
        TriageJob.finished_at >= since).order_by(TriageJob.finished_at.desc())).all()
    if not done:
        return None
    updated = set(db.scalars(select(TriageJob.update_of_id).where(
        TriageJob.update_of_id.in_([j.id for j in done]))).all())
    for job in done:
        if job.id in updated:
            continue
        members = [m for m in (db.get(Incident, i) for i in job.incident_ids or [job.incident_id])
                   if m is not None and m.resolved_at is None]
        if not members:
            continue
        why = tc.related(new, [_view(m, levels) for m in members], merge_labels(profile),
                         _pairs, profile.related_threshold)
        if not why:
            continue
        upd = TriageJob(incident_id=job.incident_id, profile_id=profile.id, profile_name=profile.name,
                        incident_ids=[*(job.incident_ids or [job.incident_id]), inc.id],
                        update_of_id=job.id,
                        not_before=t + dt.timedelta(seconds=profile.collection_window_s))
        db.add(upd)
        db.flush()
        row = TriageJob(incident_id=inc.id, profile_id=profile.id, profile_name=profile.name,
                        incident_ids=[inc.id], status="merged", merged_into_id=upd.id,
                        why=text("{why}, after the first note (an update)", why=why), not_before=t, finished_at=t)
        db.add(row)
        JOBS.labels("merged").inc()
        return row
    return None


# --- what the agent is sent ----------------------------------------------------------------

def _entry(inc: Incident, teams: dict[str, str], primary: bool, why: str | None,
           books: dict) -> dict:
    sigs = list(dict.fromkeys(o.signature for o in inc.alerts))
    return {
        # The team's own knowledge FIRST (P3): what people wrote about fixing these alerts.
        "runbooks": [{"alertname": books[s].alertname, "title": books[s].title, "body": books[s].body,
                      "version": books[s].version} for s in sigs if s in books],
        "id": inc.id, "number": inc.number, "title": inc.title, "team": teams.get(inc.team_id),
        "level": inc.level, "severity": inc.severity, "status": inc.status,
        "opened_at": aware(inc.opened_at).isoformat() if inc.opened_at else None,
        "url": delivery._incident_url(inc), "primary": primary, "why": why,
        "history": delivery._history_line(inc),
        "alerts": [{"alertname": o.alertname, "severity": o.severity, "status": o.status,
                    "labels": o.labels, "summary": (o.annotations or {}).get("summary", "")}
                   for o in list(inc.alerts)[:25]],
    }


def body(db, job: TriageJob, primary: Incident, members: list[Incident]) -> dict:
    """The incident payload every channel gets, for the PRIMARY, with event "triage" — so a body
    template reads it the same way ({{incident_id}}, {{alerts_text}}, …) — plus the burst:
    `incidents` (primary first, each with why it joined and its history), `related_recent`
    (other incidents of this profile in the last 15 min, not merged) and `burst_text`."""
    teams = dict(db.execute(select(Team.id, Team.name)).all())
    whys = dict(db.execute(select(TriageJob.incident_id, TriageJob.why)
                           .where(TriageJob.merged_into_id == job.id)).all())
    from . import runbooks
    ordered = [primary] + [m for m in members if m.id != primary.id]
    books = runbooks.for_signatures(o.signature for m in ordered for o in m.alerts)
    entries = [_entry(m, teams, m.id == primary.id, whys.get(m.id), books) for m in ordered]
    since = now() - RECENT
    ids = {m.id for m in members}
    recent_ids = [i for i in db.scalars(select(TriageJob.incident_id).where(
        TriageJob.profile_id == job.profile_id, TriageJob.created_at >= since)).all() if i not in ids]
    recent = []
    for i in dict.fromkeys(recent_ids):
        r = db.get(Incident, i)
        if r is not None:
            recent.append({"id": r.id, "number": r.number, "title": r.title,
                           "team": teams.get(r.team_id), "status": r.status,
                           "opened_at": aware(r.opened_at).isoformat() if r.opened_at else None,
                           "url": delivery._incident_url(r)})
    out = delivery.payload(primary, "triage")
    out["triage"] = {"job_id": job.id, "profile": job.profile_name,
                     "incident_count": len(entries), "primary_incident_id": primary.id}
    out["incidents"] = entries
    out["related_recent"] = recent
    if job.update_of_id:
        # P5: the agent is told it is updating, what it said before, and what is new.
        prev = db.get(TriageJob, job.update_of_id)
        before = set(prev.incident_ids or [prev.incident_id]) if prev else set()
        out["triage"]["update"] = True
        out["update_of"] = {"job_id": job.update_of_id, "note": prev.note if prev else None,
                            "new_incident_ids": [m.id for m in ordered if m.id not in before]}
    out["burst_text"] = tc.burst_text(entries)
    # Every runbook in the burst, once, as text — for body templates ({{runbook_text}}).
    seen = list(dict.fromkeys(o.signature for m in ordered for o in m.alerts))
    out["runbook_text"] = "\n\n".join(runbooks.text(books[s]) for s in seen if s in books)
    return out


class _Skip(Exception):
    """Not an error to retry: there is nothing to send. The reason is stored on the job."""


def _profile(db, job: TriageJob) -> TriageProfile:
    profile = db.get(TriageProfile, job.profile_id) if job.profile_id else None
    if profile is None:
        raise _Skip(text("the triage profile was deleted before this job ran"))
    if not profile.enabled:
        raise _Skip(text("triage profile {name} is switched off", name=profile.name))
    if profile.mode not in MODES:
        raise delivery.DeliveryError(text("unsupported triage mode {mode}", mode=profile.mode))
    return profile


def _channel(db, profile: TriageProfile) -> Channel:
    ch = db.get(Channel, profile.channel_id) if profile.channel_id else None
    if ch is None:
        raise delivery.DeliveryError(text("triage profile {name} has no channel", name=profile.name))
    if ch.kind != "webhook":
        raise delivery.DeliveryError(text("channel {name} is not a webhook channel", name=ch.name))
    if not ch.enabled:
        raise _Skip(text("channel {name} is switched off", name=ch.name))
    return ch


def _make_primary(db, job: TriageJob, primary: Incident) -> None:
    """Swap the job onto `primary`: its merged row takes the incident the job was on, so both
    incidents still find their row."""
    if job.incident_id == primary.id:
        return
    row = db.scalar(select(TriageJob).where(TriageJob.merged_into_id == job.id,
                                            TriageJob.incident_id == primary.id))
    old = db.get(Incident, job.incident_id)
    if row is not None:
        row.incident_id = job.incident_id
        row.why = text("opened first; #{n} is more urgent, so it carries the triage", n=primary.number)
    job.incident_id = primary.id
    if old is not None:
        logger.info("triage job %s: primary #%s → #%s", job.id, old.number, primary.number)


def _claim(db, t: dt.datetime, skip: set[str]) -> TriageJob | None:
    return db.scalar(select(TriageJob).where(
        TriageJob.status == "pending", TriageJob.not_before <= t,
        TriageJob.id.not_in(skip or {""}))
        .order_by(TriageJob.not_before).limit(1).with_for_update(skip_locked=True))


def run_due(limit: int = 20) -> int:
    """Work due triage jobs, one claimed row per transaction. Returns how many were handled."""
    from . import incidents

    db = SessionLocal
    t = now()
    handled: set[str] = set()
    while len(handled) < limit:
        job = _claim(db, t, handled)
        if job is None:
            db.rollback()
            break
        handled.add(job.id)
        try:
            _run_one(db, job, incidents)
            db.commit()
        except Exception:  # noqa: BLE001 — never let one job stop the queue
            db.rollback()
            logger.exception("triage job %s: could not record the outcome", job.id)
    return len(handled)


def _skip(job: TriageJob, reason: str) -> None:
    job.status, job.error, job.finished_at = "skipped", reason, now()
    JOBS.labels("skipped").inc()


def _run_one(db, job: TriageJob, incidents) -> None:
    members = [m for m in (db.get(Incident, i) for i in (job.incident_ids or [job.incident_id]))
               if m is not None]
    if not members:   # cascade normally removes the job with them
        _skip(job, "the incident is gone")
        return
    if all(m.resolved_at is not None for m in members):
        _skip(job, "resolved before triage ran")
        return
    levels = st.incident_levels()
    pick = tc.pick_primary([_view(m, levels) for m in members])
    primary = next(m for m in members if m.id == pick.id)
    job.attempts += 1
    try:
        profile = _profile(db, job)
        if profile.mode == "builtin":
            _guard_builtin(db, job, profile, primary, levels)
        _make_primary(db, job, primary)
        if profile.mode == "webhook":
            ch = _channel(db, profile)
            delivery.send_webhook(ch.config or {}, body(db, job, primary, members), ch.secret)
        else:
            _run_builtin(db, job, profile, primary, members, incidents)
            if job.status == "failed":
                return
    except _Skip as e:
        _skip(job, str(e))
        incidents._incident_event(primary, "triage", "shorthop", f"triage skipped: {e}")
        return
    except (delivery.DeliveryError, llm.LlmError) as e:
        job.error = str(e)
        if job.attempts >= cfg.DELIVERY_MAX_ATTEMPTS or not getattr(e, "retry", True):
            job.status, job.finished_at = "failed", now()
            JOBS.labels("failed").inc()
            logger.warning("triage job %s failed for good: %s", job.id, e)
            incidents._incident_event(primary, "triage", "shorthop",
                                      f"triage failed ({job.profile_name}): {e}")
        else:
            job.not_before = now() + dt.timedelta(
                seconds=cfg.DELIVERY_RETRY_BASE_SECONDS * 2 ** (job.attempts - 1))
            JOBS.labels("retry").inc()
        return
    except Exception:  # noqa: BLE001 — a bug must back off, not spin every tick
        logger.exception("triage job %s: unexpected error", job.id)
        job.error = text("unexpected error — see Shorthop's logs")
        if job.attempts >= cfg.DELIVERY_MAX_ATTEMPTS:
            job.status, job.finished_at = "failed", now()
            JOBS.labels("failed").inc()
        else:
            job.not_before = now() + dt.timedelta(seconds=cfg.DELIVERY_RETRY_BASE_SECONDS)
            JOBS.labels("retry").inc()
        return
    job.status, job.error, job.finished_at = "done", None, now()
    JOBS.labels("done").inc()
    others = [m for m in members if m.id != primary.id]
    verb = "triaged by" if job.model else "sent to"   # builtin ran here; webhook went out
    tail = "" if job.model else " for triage"
    if job.update_of_id:
        tail += " (an update: the burst grew after the first note)"
    if not others:
        incidents._incident_event(primary, "triage", "shorthop", f"{verb} {job.profile_name}{tail}")
        return
    incidents._incident_event(primary, "triage", "shorthop",
                              f"{verb} {job.profile_name}{tail}, with {len(others)} related "
                              f"incident(s): " + ", ".join(f"#{m.number}" for m in others))
    owner = db.get(Team, primary.team_id) if primary.team_id else None
    pointer = (f"part of a burst of {len(members)} incidents — triage is on #{primary.number}"
               + (f" (owned by {owner.name})" if owner else ""))
    about = {"n": len(members), "number": primary.number}
    burst = (text(":sparkles: Part of a burst of {n} incidents — triage is on #{number} (owned by {team})",
                  **about, team=owner.name) if owner
             else text(":sparkles: Part of a burst of {n} incidents — triage is on #{number}", **about))
    for m in others:
        incidents._incident_event(m, "triage", "shorthop", pointer)
        incidents._slack(db, m, burst)


# --- the built-in engine (P4) -------------------------------------------------------------

def _guard_builtin(db, job: TriageJob, profile: TriageProfile, primary: Incident, levels) -> None:
    """Reasons not to spend a model run: the kill switch, the profile's minimum level, its
    hourly budget. Each is a SKIP with the reason, never a silent nothing."""
    if not st.get("triage_builtin_enabled"):
        raise _Skip(text("built-in triage is switched off (AI triage page)"))
    if profile.min_level and lv.rank(levels, primary.level) > lv.rank(levels, profile.min_level):
        raise _Skip(text("{value} is below the profile's minimum {min_level}", value=primary.level or text("no level"), min_level=profile.min_level))
    if profile.max_jobs_per_hour:
        since = now() - dt.timedelta(hours=1)
        used = db.scalar(select(func.count()).select_from(TriageJob).where(
            TriageJob.profile_id == profile.id, TriageJob.model.is_not(None),
            TriageJob.finished_at >= since)) or 0
        if used >= profile.max_jobs_per_hour:
            raise _Skip(text("the profile's budget of {max_jobs_per_hour} runs an hour is used up", max_jobs_per_hour=profile.max_jobs_per_hour))


def _run_builtin(db, job: TriageJob, profile: TriageProfile, primary: Incident,
                 members: list[Incident], incidents) -> None:
    from . import triage_engine

    result = triage_engine.run(db, profile, body(db, job, primary, members))
    job.model, job.tool_calls = result.model, result.calls
    job.tokens_in = result.usage.get("input", 0) + result.usage.get("cache_read", 0) + result.usage.get("cache_write", 0)
    job.tokens_out, job.cost = result.usage.get("output", 0), result.cost
    job.cut_short = bool(result.cut_short)
    if result.refused:
        # Not transient: trying again gets the same answer. Said, not retried.
        job.status, job.finished_at = "failed", now()
        job.error = i18n.text("the model declined ({why})", why=result.refused)
        JOBS.labels("failed").inc()
        incidents._incident_event(primary, "triage", "shorthop",
                                  f"triage by {profile.name}: the model declined ({result.refused})")
        return
    text = triage_engine.note_text(result)
    if job.update_of_id:
        prev = db.get(TriageJob, job.update_of_id)
        fresh = [m for m in members if prev is None or m.id not in (prev.incident_ids or [])]
        text = f"**Update** — {', '.join(f'#{m.number}' for m in fresh)} joined after the first note.\n\n{text}"
    job.note = text
    _suggest(db, primary, f"ai-triage ({profile.name})", text, incidents)
    RUNS_COST.inc(result.cost or 0)


def _suggest(db, inc: Incident, actor: str, note: str, incidents) -> None:
    """incidents.add_note without its commit: the job's row lock is still held, and the note and
    the job's outcome are one transaction."""
    from .models import TimelineEvent
    targets = [o for o in inc.alerts if o.resolved_at is None] or list(inc.alerts)
    for occ in targets:
        occ.events.append(TimelineEvent(kind="suggestion", actor=actor, detail=note[:4000]))
    incidents._slack(db, inc, text(":robot_face: Suggestion from {who} (unverified): {text}",
                                   who=actor, text=note[:2900]))


def cost_stats(since: dt.datetime) -> dict:
    """For Insight: built-in runs, their estimated cost, and how many have no known price."""
    db = SessionLocal
    runs, cost, unknown = db.execute(select(
        func.count(), func.coalesce(func.sum(TriageJob.cost), 0.0),
        func.count().filter(TriageJob.cost.is_(None)))
        .where(TriageJob.model.is_not(None), TriageJob.finished_at >= since)).one()
    return {"runs": runs, "cost": round(float(cost or 0), 4), "cost_unknown": unknown}


def tick() -> int:
    try:
        try:
            refresh_pairs()
        except Exception:  # noqa: BLE001 — merging by labels still works without history
            logger.exception("triage: could not refresh the fires-together pairs")
        return run_due()
    finally:
        SessionLocal.remove()
        LAST_TICK.set_to_current_time()


def profiles_using_channel(db, channel_id: str) -> list[str]:
    return [p.name for p in db.scalars(select(TriageProfile).where(
        TriageProfile.channel_id == channel_id)).all()]
