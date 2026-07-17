"""Closed vocabularies and the hypothesis lifecycle state machine
(`docs/46` §3/§5.1, ADR-0030). `research_domain` is deliberately **not**
a closed vocabulary here (see `KNOWN_RESEARCH_DOMAINS` below) --
`Origin`/`HypothesisStatus`/`EventKind` stay closed `Literal`s.
`archived` is reachable from every non-terminal status via the *same*
single `archive_hypothesis()` operation, mirroring
`research_scheduler.cancel()`/`relationship_discovery.
retire_relationship()`'s identical "one unambiguous universal-terminal
operation" precedent.
"""

from typing import Literal, get_args

KNOWN_RESEARCH_DOMAINS: frozenset[str] = frozenset(
    {
        "intraday",
        "systematic_macro",
        "statistical_arbitrage",
        "behavioural_finance",
        "cross_asset_relationships",
    }
)
"""Documented reference set only -- `research_domain` is a plain `str`
field, never validated against this set, so that "additional research
domains without modification" (the instruction's own requirement) is
literally true: adding a new domain requires no code change at all."""

Origin = Literal[
    "relationship_discovery",
    "behavioural_observation",
    "statistical_observation",
    "manual_research",
    "knowledge_graph",
]
ALL_ORIGINS: frozenset[str] = frozenset(get_args(Origin))

HypothesisStatus = Literal[
    "proposed", "accepted", "under_validation", "confirmed", "rejected", "archived"
]
ALL_HYPOTHESIS_STATUSES: frozenset[str] = frozenset(get_args(HypothesisStatus))

EventKind = Literal[
    "CREATED",
    "ACCEPTED",
    "VALIDATION_STARTED",
    "CONFIRMED",
    "REJECTED",
    "ARCHIVED",
    "REVALIDATED",
    "REVALIDATION_FAILED",
    "EVIDENCE_ASSOCIATED",
    "PRIORITY_ASSIGNED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_LEGAL_TRANSITIONS: dict[str, frozenset[str]] = {
    "proposed": frozenset({"accepted", "rejected", "archived"}),
    "accepted": frozenset({"under_validation", "rejected", "archived"}),
    "under_validation": frozenset({"confirmed", "rejected", "archived"}),
    "confirmed": frozenset({"archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal hypothesis-status transition was attempted --
    "nothing may skip stages," enforced here, not merely documented
    (mirrors `challenger.lifecycle`/`discovery.lifecycle`/
    `research_scheduler.vocabulary`/`relationship_discovery.
    lifecycle`'s identical discipline)."""


def is_valid_origin(value: str) -> bool:
    return value in ALL_ORIGINS


def is_valid_hypothesis_status(value: str) -> bool:
    return value in ALL_HYPOTHESIS_STATUSES


def assert_legal_transition(
    current: HypothesisStatus, target: HypothesisStatus
) -> None:
    if target not in _LEGAL_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal hypothesis-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_LEGAL_TRANSITIONS[current]) or 'none — terminal'})"
        )
