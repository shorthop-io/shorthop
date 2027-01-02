"""Observed state of a status component (M7), worked out from its sources. Pure.

Four states, worst first: `down`, `degraded`, `unknown`, `operational`. A component is as bad
as its worst source. `unknown` ranks above `operational` on purpose: when one source cannot be
read, "operational" would be a claim nobody checked — so it is never shown as green.

This is the OBSERVED state, seen only inside Shorthop. What customers are told is a separate
state that a person publishes; nothing here is ever published by itself.
"""
import datetime as dt

from ..i18n import text

DOWN, DEGRADED, UNKNOWN, OPERATIONAL = "down", "degraded", "unknown", "operational"
STATES = (DOWN, DEGRADED, UNKNOWN, OPERATIONAL)  # worst first

KINDS = ("alerts", "watch")
# What a failing source means for its component. `auto`: an alert's severity decides, and a
# Watch check that stopped checking in is down.
IMPACTS = ("auto", DEGRADED, DOWN)

_DOWN_SEVERITIES = {"critical", "page", "emergency", "fatal", "disaster", "p1", "sev1"}
_NO_IMPACT = {"info", "none", "low", "debug", "p4"}


def worst(states) -> str:
    """The worst of these; `unknown` when there are none (nothing is watching it)."""
    states = list(states)
    return min(states, key=STATES.index) if states else UNKNOWN


def alert_state(severity: str | None, impact: str) -> str | None:
    """What one firing alert does to the component, or None when it does nothing (an info
    alert, under `auto`). A severity we do not know counts as degraded: it did fire."""
    if impact != "auto":
        return impact
    sev = (severity or "").strip().lower()
    if sev in _NO_IMPACT:
        return None
    return DOWN if sev in _DOWN_SEVERITIES else DEGRADED


def watch_state(check: dict | None, fresh: bool, impact: str) -> tuple[str, str]:
    """(state, why) of a Watch check as the relay last described it. Anything but a clear
    "up" or "down" is unknown: paused, never pinged, deleted, or not heard of lately."""
    if not check:
        return UNKNOWN, text("not read from the push relay yet")
    if check.get("state") == "missing":
        return UNKNOWN, text("the Watch check no longer exists")
    if not fresh:
        return UNKNOWN, text("the push relay could not be asked")
    if check.get("paused"):
        return UNKNOWN, text("the check is paused")
    if check.get("state") == "up":
        return OPERATIONAL, text("checking in")
    if check.get("state") == "down":
        return (DOWN if impact == "auto" else impact), text("not checking in")
    return UNKNOWN, text("never pinged")


def since(state: str, previous: str | None, previous_since: dt.datetime | None,
          began: list[dt.datetime], t: dt.datetime) -> dt.datetime:
    """When the component entered `state`. Unchanged = the moment already recorded, even if
    the alert behind it was replaced by another. Newly failing = when the earliest cause
    began, which is before we noticed it."""
    if state == previous and previous_since is not None:
        return previous_since
    return min([*began, t])


# --- published ------------------------------------------------------------------------------
# What a person told customers. `none`: worth saying, but nothing is broken for them.
PUBLIC_IMPACTS = ("none", DEGRADED, DOWN)
EVENT_STATES = ("investigating", "identified", "monitoring", "resolved")


def published_state(impacts) -> str:
    """A component's public state from its OPEN events. Never `unknown`: nobody has said
    anything is wrong, and that is exactly what the page claims."""
    return worst([OPERATIONAL, *(i for i in impacts if i in (DEGRADED, DOWN))])


def differs(observed: str, published: str) -> bool:
    """Is the page saying something else than what we see? Unknown is not a difference: we
    cannot contradict the page with nothing."""
    return observed != UNKNOWN and observed != published


SLUG = r"^[a-z0-9](?:[a-z0-9-]{1,38}[a-z0-9])$"
