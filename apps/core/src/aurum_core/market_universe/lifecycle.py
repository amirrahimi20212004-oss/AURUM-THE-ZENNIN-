"""Closed vocabularies and the relationship lifecycle state machine
(`docs/50` §3/§5.1, ADR-0034). Deliberately one-directional -- no
`weakening`/`decayed` recovery path -- mirroring
`relationship_discovery.lifecycle` exactly (ADR-0029), which also means
every non-terminal status has exactly one legal predecessor reached by
exactly one operation, avoiding by construction the shared-target-status
ambiguity `research_scheduler.retry()` had to fix (ADR-0028; the sole
exception, `retired`, is reachable from every non-terminal status via
the *same* single `retire_relationship()` operation).

`Market` has no lifecycle state machine this milestone -- "Illegal
transitions must be rejected" is scoped to Relationship only in the
instruction; see `markets.py`.
"""

from typing import Literal, get_args

RelationshipStatus = Literal[
    "discovered", "validated", "active", "weakening", "decayed", "retired"
]
ALL_RELATIONSHIP_STATUSES: frozenset[str] = frozenset(get_args(RelationshipStatus))

MarketStatus = Literal["active", "inactive", "suspended", "delisted"]
ALL_MARKET_STATUSES: frozenset[str] = frozenset(get_args(MarketStatus))

MarketEventKind = Literal["REGISTERED"]
ALL_MARKET_EVENT_KINDS: frozenset[str] = frozenset(get_args(MarketEventKind))

RelationshipEventKind = Literal[
    "DISCOVERED",
    "VALIDATED",
    "ACTIVATED",
    "WEAKENED",
    "DECAYED",
    "RETIRED",
    "EVIDENCE_ATTACHED",
    "REVIEWED",
]
ALL_RELATIONSHIP_EVENT_KINDS: frozenset[str] = frozenset(
    get_args(RelationshipEventKind)
)

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "discovered": frozenset({"validated", "retired"}),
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
    `research_scheduler.vocabulary`/`relationship_discovery.lifecycle`'s
    identical discipline)."""


def is_valid_market_status(value: str) -> bool:
    return value in ALL_MARKET_STATUSES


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
