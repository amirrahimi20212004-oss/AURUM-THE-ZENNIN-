"""The AllocationSet lifecycle state machine (`docs/66` §3/§5.1,
ADR-0050). `archived` is reachable from every non-terminal status via
the *same* single `archive_allocation_set()` operation -- read as a
happy-path diagram, not an exhaustive transition enumeration, mirroring
every prior module's identical discipline since Milestone 26.
`calculated -> superseded` is a genuine, deliberate direct skip (not a
typo): a still-unpublished set is immediately superseded if a newer
calculation runs before it was ever published (ADR-0050 Context) --
"monotonic" has never meant "must visit every status," only "never
regresses."

`AllocationSet` is a **global singleton concept** -- there is exactly
one portfolio, so unlike every prior `research.*` sibling's per-target
or per-edge supersession key, there is no partition key here at all:
`register_allocation_set` supersedes whichever other `AllocationSet` is
currently non-terminal, platform-wide, with no finer scope (ADR-0050
Context) -- the coarsest possible key, one step past Milestone 47's own
`(target_type, target_id)`.

Five named events are given directly by the instruction's own Events
section (`AllocationCalculated`, `AllocationPublished`,
`AllocationSuperseded`, `AllocationArchived`,
`AllocationConstraintApplied`); `AllocationSetRegistered` is one
ADR-added audit event for the `draft` status itself, mirroring
`OpportunityCreated`/`ExplanationGenerated`'s identical precedent of a
disclosed creation-audit event that does not participate in status-index
derivation (`draft` is reached by the row's own existence, index 0,
exactly like `pending`/`generated` before it).
"""

from typing import Literal, get_args

AllocationStatus = Literal[
    "draft",
    "calculated",
    "published",
    "superseded",
    "archived",
]
ALL_ALLOCATION_STATUSES: frozenset[str] = frozenset(get_args(AllocationStatus))

AllocationEventKind = Literal[
    "AllocationSetRegistered",
    "AllocationCalculated",
    "AllocationConstraintApplied",
    "AllocationPublished",
    "AllocationSuperseded",
    "AllocationArchived",
]
ALL_ALLOCATION_EVENT_KINDS: frozenset[str] = frozenset(get_args(AllocationEventKind))

_ALLOCATION_TRANSITIONS: dict[str, frozenset[str]] = {
    "draft": frozenset({"calculated", "archived"}),
    "calculated": frozenset({"published", "superseded", "archived"}),
    "published": frozenset({"superseded", "archived"}),
    "superseded": frozenset({"archived"}),
    "archived": frozenset(),
}


class AllocationLifecycleError(ValueError):
    """An illegal `AllocationSet` status transition was attempted --
    "nothing may skip stages" (beyond the one disclosed
    `calculated -> superseded` exception), enforced here, not merely
    documented (mirrors every prior module's identical discipline)."""


def is_valid_allocation_status(value: str) -> bool:
    return value in ALL_ALLOCATION_STATUSES


def assert_legal_allocation_transition(
    current: AllocationStatus, target: AllocationStatus
) -> None:
    if target not in _ALLOCATION_TRANSITIONS[current]:
        raise AllocationLifecycleError(
            f"illegal allocation-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_ALLOCATION_TRANSITIONS[current]) or 'none — terminal'})"
        )
