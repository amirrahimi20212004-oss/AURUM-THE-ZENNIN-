"""The Decision/Evidence/Recommendation lifecycle state machines
(`docs/56` §3/§5.1, ADR-0040). `archived` (Decision) is reachable from
every non-terminal status via the *same* single `archive_decision()`
operation -- read as the instruction's own happy-path diagram, not an
exhaustive transition enumeration, mirroring the unbroken precedent
every module since Milestone 26 has established.

`evaluating -> recommended` is never reached through a direct,
caller-invoked Decision operation -- it is a read-time derivation
resolved in `repository.assemble_decision` as a side effect of the
first `RecommendationGenerated` while `evaluating` (a cross-entity
extension of `strategy_evolution.REVISED`/`portfolio_intelligence
.RecommendationGenerated`'s dual-role event pattern, ADR-0040 Context).
It is still listed in `_DECISION_TRANSITIONS` below for documentation/
testing completeness, but no code path calls
`assert_legal_decision_transition` with that target -- only
`begin_evaluation` (`created` -> `evaluating`), `approve_decision`/
`reject_decision` (`recommended` -> `approved`/`rejected`), and
`archive_decision` (any non-terminal -> `archived`) do.

`DecisionEvidence` has no lifecycle diagram of its own -- its `status`
is fixed at `"attached"` for its entire life (see `repository.py`).
`DecisionRecommendation.archived` is also reachable as a sweep effect
of the parent's own `DecisionArchived` event, regardless of the
recommendation's own prior status -- disclosed asymmetry with
`DecisionEvidence`, which is never swept (ADR-0040 Context/Consequences
item 4).
"""

from typing import Literal, get_args

DecisionStatus = Literal[
    "created", "evaluating", "recommended", "approved", "rejected", "archived"
]
ALL_DECISION_STATUSES: frozenset[str] = frozenset(get_args(DecisionStatus))

EvidenceStatus = Literal["attached"]
ALL_EVIDENCE_STATUSES: frozenset[str] = frozenset(get_args(EvidenceStatus))

RecommendationStatus = Literal[
    "generated", "reviewed", "accepted", "declined", "archived"
]
ALL_RECOMMENDATION_STATUSES: frozenset[str] = frozenset(get_args(RecommendationStatus))

EventKind = Literal[
    "CREATED",
    "EVALUATION_STARTED",
    "EVIDENCE_ATTACHED",
    "GENERATED",
    "REVIEWED",
    "ACCEPTED",
    "DECLINED",
    "APPROVED",
    "REJECTED",
    "ARCHIVED",
]
ALL_EVENT_KINDS: frozenset[str] = frozenset(get_args(EventKind))

_DECISION_TRANSITIONS: dict[str, frozenset[str]] = {
    "created": frozenset({"evaluating", "archived"}),
    "evaluating": frozenset({"recommended", "archived"}),
    "recommended": frozenset({"approved", "rejected", "archived"}),
    "approved": frozenset({"archived"}),
    "rejected": frozenset({"archived"}),
    "archived": frozenset(),
}

_RECOMMENDATION_TRANSITIONS: dict[str, frozenset[str]] = {
    "generated": frozenset({"reviewed", "archived"}),
    "reviewed": frozenset({"accepted", "declined", "archived"}),
    "accepted": frozenset({"archived"}),
    "declined": frozenset({"archived"}),
    "archived": frozenset(),
}


class LifecycleError(ValueError):
    """An illegal Decision/Recommendation status transition was
    attempted -- "nothing may skip stages," enforced here, not merely
    documented (mirrors every prior module's identical discipline since
    `challenger.lifecycle`)."""


def is_valid_decision_status(value: str) -> bool:
    return value in ALL_DECISION_STATUSES


def is_valid_evidence_status(value: str) -> bool:
    return value in ALL_EVIDENCE_STATUSES


def is_valid_recommendation_status(value: str) -> bool:
    return value in ALL_RECOMMENDATION_STATUSES


def assert_legal_decision_transition(
    current: DecisionStatus, target: DecisionStatus
) -> None:
    if target not in _DECISION_TRANSITIONS[current]:
        raise LifecycleError(
            f"illegal decision-status transition: {current!r} -> {target!r} is "
            f"not permitted (legal next states: "
            f"{sorted(_DECISION_TRANSITIONS[current]) or 'none — terminal'})"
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
