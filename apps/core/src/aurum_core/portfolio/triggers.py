"""Dynamic allocation triggers (`docs/42` §4, PIE-09) -- an explicit,
closed vocabulary. Reallocation runs **only** when one of these fires;
nothing in this package recomputes an allocation on a timer, a schedule,
or any other continuous/silent basis (`docs/41` §3.2 PIE-09: "never
continuously or silently"). There is no continuous worker or scheduler
in this milestone (explicitly out of scope).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, get_args

from aurum_core.portfolio._events import record_event

AllocationTrigger = Literal[
    "MANUAL",
    "NEW_STRATEGY_REGISTERED",
    "STRATEGY_RETIRED",
    "SCHEDULED_REVIEW",
]
ALL_ALLOCATION_TRIGGERS: frozenset[str] = frozenset(get_args(AllocationTrigger))

DYNAMIC_TRIGGER_FIRED_EVENT_KIND = "DYNAMIC_TRIGGER_FIRED"


class InvalidAllocationTriggerError(Exception):
    pass


@dataclass(frozen=True, slots=True, kw_only=True)
class TriggerFiring:
    trigger: AllocationTrigger
    fired_by: str
    fired_at: datetime
    reason: str | None


def fire_trigger(
    *,
    trigger: AllocationTrigger,
    fired_by: str,
    fired_at: datetime,
    reason: str | None = None,
) -> TriggerFiring:
    """`docs/42` §4. Records the firing and returns it -- the caller
    (`portfolio.allocation.compute_and_record_allocation`) is what
    actually recomputes an allocation in response; this function never
    triggers that itself, keeping "a trigger fired" and "an allocation
    was recomputed" two separately auditable facts."""
    if trigger not in ALL_ALLOCATION_TRIGGERS:
        raise InvalidAllocationTriggerError(
            f"trigger must be one of {sorted(ALL_ALLOCATION_TRIGGERS)}, got {trigger!r}"
        )
    if not fired_by.strip():
        raise ValueError("fired_by must be a non-empty string")

    firing = TriggerFiring(
        trigger=trigger, fired_by=fired_by, fired_at=fired_at, reason=reason
    )
    record_event(
        subject_id="PORTFOLIO",
        kind=DYNAMIC_TRIGGER_FIRED_EVENT_KIND,
        payload={"trigger": trigger, "fired_by": fired_by, "reason": reason},
        recorded_at=fired_at,
    )
    return firing
