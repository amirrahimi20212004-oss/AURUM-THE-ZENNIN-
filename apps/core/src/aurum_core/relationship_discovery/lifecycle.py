"""Closed vocabularies and the relationship lifecycle state machine
(`docs/45` §3/§5.1, ADR-0029). Deliberately one-directional -- no
`weakening`/`decayed` recovery path -- which also means every non-
terminal status has exactly one legal predecessor reached by exactly
one operation, avoiding by construction the shared-target-status
ambiguity `research_scheduler.retry()` had to fix (ADR-0028; the sole
exception, `retired`, is reachable from every non-terminal status via
the *same* single `retire_relationship()` operation, mirroring
`research_scheduler.cancel()`'s own precedent).
"""

from typing import Literal, get_args

RelationshipType = Literal[
    "correlation",
    "rolling_correlation",
    "cointegration",
    "lead_lag",
    "relative_strength",
    "spread",
    "distance",
]
ALL_RELATIONSHIP_TYPES: frozenset[str] = frozenset(get_args(RelationshipType))

RelationshipStatus = Literal[
    "candidate", "validated", "active", "weakening", "decayed", "retired"
]
ALL_RELATIONSHIP_STATUSES: frozenset[str] = frozenset(get_args(RelationshipStatus))

EventKind = Literal[
    "DISCOVERED",
    "VALIDATED",
    "REVALIDATED",
    "VALIDATION_FAILED",
    "ACTIVATED",
    "WEAKENED",
    "DECAYED",
    "RETIRED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "candidate": frozenset({"validated", "retired"}),
    "validated": frozenset({"active", "retired"}),
    "active": frozenset({"weakening", "retired"}),
    "weakening": frozenset({"decayed", "retired"}),
    "decayed": frozenset({"retired"}),
    "retired": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal relationship-status transition was attempted --
    "nothing may skip stages," enforced here, not merely documented
    (mirrors `challenger.lifecycle`/`discovery.lifecycle`/
    `research_scheduler.vocabulary`'s identical discipline)."""


def is_valid_relationship_type(value: str) -> bool:
    return value in ALL_RELATIONSHIP_TYPES


def is_valid_relationship_status(value: str) -> bool:
    return value in ALL_RELATIONSHIP_STATUSES


def assert_legal_transition(
    current: RelationshipStatus, target: RelationshipStatus
) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal relationship-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
