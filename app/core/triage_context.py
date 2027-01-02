"""Pure rules for AI triage bursts (triage.md, P2). No database: unit-tested on plain values.

* `related()` — may a new incident join a pending triage job? A shared value in one of the
  profile's merge labels (`node=worker-3`), the same alert signature, or a pair of signatures
  that history says fire together (`related_alerts`, ratio ≥ threshold). Returns WHY, because
  "merged because node=worker-3" is what the agent and the responder both need to see.
* `pick_primary()` — the incident that carries the full note and whose team owns it: the most
  urgent level, then the oldest. Open incidents beat resolved ones.
* `extend()` — how a merge moves the job's deadline: a little later, never past the maximum.
* `burst_text()` — the burst as plain lines, for webhook body templates.

Teams play no part in any of it on purpose: a burst crosses teams (see Decisions in
triage.md). The PROFILE does: only incidents of the same profile are ever merged, because a
profile is a choice of where alert text may be sent.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from ..i18n import text

# Labels that name ONE machine or service. Not `cluster` (in a one-cluster install every alert
# shares it, so everything would be one burst) and not `namespace` (a busy namespace is the
# same): the fires-together history covers the related alerts these miss.
DEFAULT_MERGE_LABELS = ["node", "instance", "service"]
DEFAULT_WINDOW_S = 60
DEFAULT_MAX_WINDOW_S = 180
DEFAULT_RELATED_THRESHOLD = 0.5
# Each merge pushes the deadline out by at most this, so a storm still landing gets a moment
# longer, and a storm that never stops is triaged at the maximum anyway.
EXTEND_S = 30


@dataclass
class IncView:
    id: str
    number: int
    opened_at: dt.datetime
    level_rank: int            # 0 = most urgent; unknown/none ranks after every known level
    resolved: bool = False
    labels: dict[str, str] = field(default_factory=dict)   # union over its alerts
    signatures: set[str] = field(default_factory=set)


def shared_label(a: dict[str, str], b: dict[str, str], merge_labels: list[str]) -> str | None:
    """`name=value` of the first merge label both carry with the SAME non-empty value."""
    for name in merge_labels:
        va, vb = a.get(name), b.get(name)
        if va and va == vb:
            return f"{name}={va}"
    return None


def co_fire(a: set[str], b: set[str], pairs: dict[frozenset, float], threshold: float) -> str | None:
    """Same signature, or a pair history says fires together at least `threshold` of the time.
    threshold 0 switches the history half off (the same signature still counts)."""
    same = a & b
    if same:
        return text("same alert")
    if threshold <= 0:
        return None
    best = 0.0
    for x in a:
        for y in b:
            best = max(best, pairs.get(frozenset((x, y)), 0.0))
    return text("usually fires together ({percent}%)", percent=round(best * 100)) if best >= threshold else None


def related(new: IncView, members: list[IncView], merge_labels: list[str],
            pairs: dict[frozenset, float], threshold: float) -> str | None:
    """Why `new` belongs to the burst `members`, or None. The first member that relates wins."""
    for m in members:
        why = shared_label(new.labels, m.labels, merge_labels)
        if why:
            return text("{why} as #{n}", why=why, n=m.number)
        why = co_fire(new.signatures, m.signatures, pairs, threshold)
        if why:
            return text("{why} with #{n}", why=why, n=m.number)
    return None


def pick_primary(members: list[IncView]) -> IncView | None:
    if not members:
        return None
    return min(members, key=lambda m: (m.resolved, m.level_rank, m.opened_at, m.number))


def extend(not_before: dt.datetime, created_at: dt.datetime, now: dt.datetime,
           window_s: int, max_window_s: int) -> dt.datetime:
    """The deadline after a merge: at least `now + min(EXTEND_S, window)`, never earlier than it
    was, never later than `created_at + max_window`."""
    bump = now + dt.timedelta(seconds=min(EXTEND_S, window_s))
    cap = created_at + dt.timedelta(seconds=max(max_window_s, window_s))
    return min(max(not_before, bump), cap)


def burst_text(incidents: list[dict]) -> str:
    """One line per incident in the burst, primary first, for a body template ({{burst_text}})."""
    lines = []
    for i in incidents[:25]:
        head = f"#{i.get('number')} [{i.get('team') or 'no team'}] {i.get('title', '')}"
        tail = [x for x in [i.get("level"), i.get("status"),
                            f"opened {i['opened_at']}" if i.get("opened_at") else None,
                            None if i.get("primary") else i.get("why")] if x]
        lines.append(head + (f" ({', '.join(tail)})" if tail else ""))
    return "\n".join(lines)
