"""The Strategy Lifecycle Manager (`docs/73` §9, ADR-0057) -- the five
recommendations Milestone 55 names, each with structured justification.

**A recommendation is advice, never an action.** Nothing in this module
writes anything; `retire_edge` and every other `edge_lifecycle` mutator
is deliberately not imported, and a regression test proves it. The same
reasoning that keeps decay detection evidence-only (`decay.py` module
docstring) applies with more force here: `Retire` is irreversible, and
an irreversible act taken by a rule cascade that no human reviewed is
exactly what this architecture is arranged to prevent.

Like the health engine, the recommendation is an ordered rule cascade
over the current status and health state -- never a weighted score. The
matrix is small enough to state completely, which is the point: an
operator can predict what this module will say before running it.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.edge_intelligence.health import EdgeHealthAssessment, EdgeHealthState
from aurum_core.edge_intelligence.identifiers import derive_recommendation_id
from aurum_core.edge_intelligence.statuses import EdgeIntelligenceStatus

LifecycleAction = Literal["promote", "continue", "watch", "quarantine", "retire"]
ALL_LIFECYCLE_ACTIONS: frozenset[str] = frozenset(get_args(LifecycleAction))

_PROMOTION_CONFIDENCE_FLOOR = Decimal("0.8")
"""A candidate is only promoted on strong agreement. Named, not buried
-- promotion puts capital behind an edge."""


@dataclass(frozen=True, slots=True, kw_only=True)
class LifecycleRecommendation:
    """`docs/73` §9. The action, the rule that produced it, and every
    input that rule read -- so the justification is reconstructible
    without re-running anything."""

    recommendation_id: str
    edge_id: str
    assessment_id: str
    action: LifecycleAction
    current_status: EdgeIntelligenceStatus
    health_state: EdgeHealthState
    confidence: Decimal
    deciding_rule: str
    justification: tuple[str, ...]


def _decide(
    *,
    status: EdgeIntelligenceStatus,
    health_state: EdgeHealthState,
    confidence: Decimal,
) -> tuple[LifecycleAction, str]:
    """The complete cascade. Ordered most-severe first, so a broken edge
    is never promoted by a later rule."""
    if status == "retired":
        return "retire", "already_retired: a retired edge stays retired"
    if health_state == "broken":
        return "retire", "broken_health: the edge no longer works"
    if health_state == "weakening" and status == "quarantined":
        return (
            "retire",
            "weakening_while_quarantined: review has not restored the edge",
        )
    if health_state == "weakening":
        return "quarantine", "weakening_health: hold the edge back pending review"
    if status == "quarantined":
        return "watch", "recovering_from_quarantine: observe before restoring"
    if status == "candidate" and health_state == "improving":
        if confidence >= _PROMOTION_CONFIDENCE_FLOOR:
            return (
                "promote",
                f"improving_candidate: agreement {confidence} at or above the "
                f"{_PROMOTION_CONFIDENCE_FLOOR} promotion floor",
            )
        return (
            "watch",
            f"improving_candidate_low_agreement: agreement {confidence} below the "
            f"{_PROMOTION_CONFIDENCE_FLOOR} promotion floor",
        )
    if status == "candidate":
        return "watch", "unproven_candidate: not yet evidenced enough to promote"
    if status == "watch":
        return "watch", "already_watched: continue observing"
    return "continue", "healthy_active: no adverse condition"


def recommend_lifecycle_action(
    *,
    assessment: EdgeHealthAssessment,
    current_status: EdgeIntelligenceStatus,
) -> LifecycleRecommendation:
    """`docs/73` §9. Produces advice only -- this call writes nothing
    (module docstring)."""
    action, deciding_rule = _decide(
        status=current_status,
        health_state=assessment.state,
        confidence=assessment.confidence,
    )
    justification = (
        f"Current status: {current_status}.",
        f"Health state: {assessment.state} ({assessment.deciding_rule}).",
        f"Assessment agreement: {assessment.confidence}.",
        *assessment.supporting_evidence,
    )
    return LifecycleRecommendation(
        recommendation_id=derive_recommendation_id(
            edge_id=assessment.edge_id, assessment_id=assessment.assessment_id
        ),
        edge_id=assessment.edge_id,
        assessment_id=assessment.assessment_id,
        action=action,
        current_status=current_status,
        health_state=assessment.state,
        confidence=assessment.confidence,
        deciding_rule=deciding_rule,
        justification=justification,
    )
