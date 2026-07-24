"""Structured `DecisionReason` construction (`docs/68` §7, ADR-0052).
"Each reason must be independently recorded" -- one `DecisionReasonRecord`
per named reason type, always all ten, regardless of outcome. Several
reasons deliberately reuse one already-computed value from a different
angle (`risk_governance`/`constraint_compliance`/`diversification`/
`liquidity`/`capital_preservation` all read directly from
`RiskReview`/its own assessment dimensions) -- disclosed exactly as
`risk_governance.constraints`'/`scoring.py`'s own "shared formula,
distinct policy angle" precedent one level up the governance stack.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.portfolio.decision_authorization.facts import DecisionAllocationContext
from aurum_core.portfolio.decision_authorization.scoring import (
    compute_weighted_allocation_score,
)
from aurum_core.portfolio.risk_governance import RiskReview

KNOWN_DECISION_REASON_TYPES: frozenset[str] = frozenset(
    {
        "research_evidence",
        "opportunity_ranking",
        "edge_health",
        "allocation_quality",
        "risk_governance",
        "constraint_compliance",
        "portfolio_health",
        "diversification",
        "liquidity",
        "capital_preservation",
    }
)
"""The instruction's own ten named structured reasons, each
independently configurable via its own deterministic formula."""


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionReasonRecord:
    reason_type: str
    value: Decimal
    narrative: str


def build_decision_reasons(
    *,
    contexts: Sequence[DecisionAllocationContext],
    assessments: dict[str, Decimal],
    risk_review: RiskReview,
) -> tuple[DecisionReasonRecord, ...]:
    """`docs/68` §7. Always exactly ten records, in
    `KNOWN_DECISION_REASON_TYPES`'s own declared order."""
    total_weight = sum(
        (context.allocation.normalized_weight for context in contexts), Decimal(0)
    )
    edge_health = _weighted_average_component(contexts, "edge_health", total_weight)
    allocation_quality = compute_weighted_allocation_score(contexts, total_weight)
    liquidity = risk_review.assessments.get("liquidity", Decimal(0))
    portfolio_health = (
        assessments["capital_preservation"]
        + assessments["portfolio_diversification"]
        + assessments["portfolio_stability"]
    ) / Decimal(3)

    return (
        DecisionReasonRecord(
            reason_type="research_evidence",
            value=assessments["research_completeness"],
            narrative=(
                f"Research evidence completeness is "
                f"{assessments['research_completeness']} across the allocated pool."
            ),
        ),
        DecisionReasonRecord(
            reason_type="opportunity_ranking",
            value=assessments["decision_confidence"],
            narrative=(
                f"Weighted opportunity-ranking confidence is "
                f"{assessments['decision_confidence']}."
            ),
        ),
        DecisionReasonRecord(
            reason_type="edge_health",
            value=edge_health,
            narrative=f"Weighted edge health across allocations is {edge_health}.",
        ),
        DecisionReasonRecord(
            reason_type="allocation_quality",
            value=allocation_quality,
            narrative=(
                f"Weighted allocation quality (allocation score) is "
                f"{allocation_quality}."
            ),
        ),
        DecisionReasonRecord(
            reason_type="risk_governance",
            value=assessments["risk_approval"],
            narrative=(
                f"Risk Review overall governance score is "
                f"{assessments['risk_approval']}."
            ),
        ),
        DecisionReasonRecord(
            reason_type="constraint_compliance",
            value=assessments["constraint_compliance"],
            narrative=(
                f"Risk constraint compliance is "
                f"{assessments['constraint_compliance']}."
            ),
        ),
        DecisionReasonRecord(
            reason_type="portfolio_health",
            value=portfolio_health,
            narrative=(
                f"Composite portfolio health (capital preservation, "
                f"diversification, stability) is {portfolio_health}."
            ),
        ),
        DecisionReasonRecord(
            reason_type="diversification",
            value=assessments["portfolio_diversification"],
            narrative=(
                f"Portfolio diversification is "
                f"{assessments['portfolio_diversification']}."
            ),
        ),
        DecisionReasonRecord(
            reason_type="liquidity",
            value=liquidity,
            narrative=f"Risk Review liquidity assessment is {liquidity}.",
        ),
        DecisionReasonRecord(
            reason_type="capital_preservation",
            value=assessments["capital_preservation"],
            narrative=(
                f"Capital preservation is {assessments['capital_preservation']}."
            ),
        ),
    )


def _weighted_average_component(
    contexts: Sequence[DecisionAllocationContext],
    component_key: str,
    total_weight: Decimal,
) -> Decimal:
    if total_weight == Decimal(0) or not contexts:
        return Decimal(0)
    weighted_sum = sum(
        (
            context.allocation.normalized_weight
            * context.allocation.components.get(component_key, Decimal(0))
            for context in contexts
        ),
        Decimal(0),
    )
    return weighted_sum / total_weight
