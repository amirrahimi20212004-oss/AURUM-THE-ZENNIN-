"""The Portfolio/Position/Recommendation lifecycle state machines
(`docs/55` §3/§5.1, ADR-0039). `archived` is reachable from every
non-terminal Portfolio status via the *same* single
`archive_portfolio()` operation -- read as the instruction's own
happy-path diagram, not an exhaustive transition enumeration, mirroring
the unbroken precedent every module since Milestone 26 has established.

`active -> under_review` and `under_review -> approved` are never
reached through a direct, caller-invoked Portfolio operation -- they
are read-time derivations resolved in `repository.assemble_portfolio`
as a side effect of `RecommendationGenerated`/`RecommendationAccepted`
(a cross-entity extension of `strategy_evolution.REVISED`'s dual-role
event pattern, ADR-0039 Context). They are still listed in
`_PORTFOLIO_TRANSITIONS` below for documentation/testing completeness,
but no code path calls `assert_legal_portfolio_transition` with either
target -- only `activate_portfolio` (`created` -> `active`) and
`archive_portfolio` (any non-terminal -> `archived`) do.

`PortfolioPosition` and `PortfolioRecommendation` each derive genuine
point-in-time status from the parent portfolio's own shared event log
-- see `repository.py`. `PortfolioRecommendation.archived` is also
reachable as a sweep effect of the parent's own `PortfolioArchived`
event, regardless of the recommendation's own prior status -- disclosed
asymmetry with `PortfolioPosition`, which is never swept (ADR-0039
Context/Consequences item 3).
"""

from typing import Literal, get_args

PortfolioStatus = Literal["created", "active", "under_review", "approved", "archived"]
ALL_PORTFOLIO_STATUSES: frozenset[str] = frozenset(get_args(PortfolioStatus))

PositionStatus = Literal["active", "removed"]
ALL_POSITION_STATUSES: frozenset[str] = frozenset(get_args(PositionStatus))

RecommendationStatus = Literal[
    "generated", "reviewed", "accepted", "rejected", "archived"
]
ALL_RECOMMENDATION_STATUSES: frozenset[str] = frozenset(get_args(RecommendationStatus))

EventKind = Literal[
    "CREATED",
    "ACTIVATED",
    "POSITION_ADDED",
    "POSITION_REMOVED",
    "GENERATED",
    "REVIEWED",
    "ACCEPTED",
    "REJECTED",
    "ARCHIVED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_PORTFOLIO_TRANSITIONS: dict[str, frozenset[str]] = {
    "created": frozenset({"active", "archived"}),
    "active": frozenset({"under_review", "archived"}),
    "under_review": frozenset({"approved", "archived"}),
    "approved": frozenset({"archived"}),
    "archived": frozenset(),
}

_POSITION_TRANSITIONS: dict[str, frozenset[str]] = {
    "active": frozenset({"removed"}),
    "removed": frozenset(),
}

_RECOMMENDATION_TRANSITIONS: dict[str, frozenset[str]] = {
    "generated": frozenset({"reviewed", "archived"}),
    "reviewed": frozenset({"accepted", "rejected", "archived"}),
    "accepted": frozenset({"archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal Portfolio/Position/Recommendation status transition
    was attempted -- "nothing may skip stages," enforced here, not
    merely documented (mirrors every prior module's identical
    discipline since `challenger.lifecycle`)."""


def is_valid_portfolio_status(value: str) -> bool:
    return value in ALL_PORTFOLIO_STATUSES


def is_valid_position_status(value: str) -> bool:
    return value in ALL_POSITION_STATUSES


def is_valid_recommendation_status(value: str) -> bool:
    return value in ALL_RECOMMENDATION_STATUSES


def assert_legal_portfolio_transition(
    current: PortfolioStatus, target: PortfolioStatus
) -> None:
    if target not in _PORTFOLIO_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal portfolio-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_PORTFOLIO_TRANSITIONS[current]) or 'none — terminal'})"
        )


def assert_legal_position_transition(
    current: PositionStatus, target: PositionStatus
) -> None:
    if target not in _POSITION_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal position-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_POSITION_TRANSITIONS[current]) or 'none — terminal'})"
        )


def assert_legal_recommendation_transition(
    current: RecommendationStatus, target: RecommendationStatus
) -> None:
    if target not in _RECOMMENDATION_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal recommendation-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_RECOMMENDATION_TRANSITIONS[current]) or 'none — terminal'})"
        )
