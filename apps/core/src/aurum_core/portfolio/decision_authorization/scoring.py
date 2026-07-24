"""Deterministic, `Decimal`-only decision scoring (`docs/68` §5.3/§10,
ADR-0052). No floats, no seeded randomness, no ML, no optimisation
algorithm anywhere in this module -- every assessment is a closed-form
ratio over already-governed `capital_allocation`/`risk_governance`
facts, mirroring `risk_governance.scoring`'s identical discipline one
level up the governance stack.

Four of nine assessment dimensions (`portfolio_stability`,
`portfolio_diversification`, `capital_preservation`,
`constraint_compliance`) are read directly from `RiskReview.assessments`
-- never recomputed, never caller-supplied, disclosed exactly as
`risk_governance.scoring`'s own "several named constraints share one
underlying observed value" precedent. `risk_approval` reuses
`RiskReview.overall_governance_score` directly. Only four dimensions
(`research_completeness`, `allocation_completeness`,
`governance_readiness`, `decision_confidence`) are genuinely new
closed-form computations this module introduces.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from aurum_core.portfolio.decision_authorization.facts import DecisionAllocationContext
from aurum_core.portfolio.risk_governance import RiskReview

KNOWN_DECISION_ASSESSMENT_DIMENSIONS: frozenset[str] = frozenset(
    {
        "research_completeness",
        "allocation_completeness",
        "risk_approval",
        "portfolio_stability",
        "portfolio_diversification",
        "capital_preservation",
        "constraint_compliance",
        "governance_readiness",
        "decision_confidence",
    }
)
"""Documentation only, per `docs/68` §5.3 -- never validated against by
`compute_base_assessment_scores`. Explicitly non-exhaustive, mirrors
`risk_governance.scoring.KNOWN_RISK_ASSESSMENT_DIMENSIONS`'s identical
precedent."""

_RISK_ASSESSMENT_REUSE_MAP: dict[str, str] = {
    "portfolio_stability": "portfolio_stability",
    "portfolio_diversification": "diversification",
    "capital_preservation": "capital_preservation",
    "constraint_compliance": "constraint_compliance",
}
"""Decision-dimension name -> `RiskReview.assessments` key it reuses
directly, disclosed rather than silently duplicated (ADR-0052 Context)."""


def _default_assessment_weights() -> dict[str, Decimal]:
    return {
        "research_completeness": Decimal("0.10"),
        "allocation_completeness": Decimal("0.10"),
        "risk_approval": Decimal("0.20"),
        "portfolio_stability": Decimal("0.10"),
        "portfolio_diversification": Decimal("0.10"),
        "capital_preservation": Decimal("0.15"),
        "constraint_compliance": Decimal("0.10"),
        "governance_readiness": Decimal("0.10"),
        "decision_confidence": Decimal("0.05"),
    }


@dataclass(frozen=True, slots=True, kw_only=True)
class DecisionParameters:
    """Plain, hardcoded numerical parameters -- not routed through
    `aurum_core.registry`, mirroring `risk_governance
    .RiskGovernanceParameters`'s identical precedent (ADR-0052
    Decision)."""

    version: str = "decision-authorization-v1"
    assessment_weights: dict[str, Decimal] = field(
        default_factory=_default_assessment_weights
    )
    research_completeness_floor: Decimal = Decimal("0.80")
    evidence_presence_floor: Decimal = Decimal("0.50")
    approval_score_floor: Decimal = Decimal("0.70")
    rejection_score_floor: Decimal = Decimal("0.40")

    def __post_init__(self) -> None:
        if not self.assessment_weights:
            raise ValueError("assessment_weights must be a non-empty mapping")
        if any(weight < 0 for weight in self.assessment_weights.values()):
            raise ValueError("assessment_weights must each be non-negative")
        total = sum(self.assessment_weights.values(), Decimal(0))
        if total != Decimal(1):
            raise ValueError(f"assessment_weights must sum to exactly 1, got {total}")
        for name in ("research_completeness_floor", "evidence_presence_floor"):
            value = getattr(self, name)
            if not (Decimal(0) <= value <= Decimal(1)):
                raise ValueError(f"{name} must be in [0, 1]")
        if not (Decimal(0) <= self.rejection_score_floor <= self.approval_score_floor):
            raise ValueError(
                "rejection_score_floor must be non-negative and at most "
                "approval_score_floor"
            )
        if self.approval_score_floor > Decimal(1):
            raise ValueError("approval_score_floor must be at most 1")


def default_decision_parameters() -> DecisionParameters:
    return DecisionParameters()


def compute_research_completeness(
    contexts: Sequence[DecisionAllocationContext],
) -> Decimal:
    """`docs/68` §5.3: fraction of allocated opportunities that carry a
    real `OpportunityRanking` -- `1` when there are no allocations to
    evaluate at all (vacuously complete), mirrors `risk_governance
    .scoring.compute_constraint_compliance_score`'s identical
    completeness-ratio precedent."""
    if not contexts:
        return Decimal(1)
    with_ranking = sum(1 for context in contexts if context.ranking is not None)
    return Decimal(with_ranking) / Decimal(len(contexts))


def compute_allocation_completeness(
    *, total_considered: int, total_allocated: int
) -> Decimal:
    """`docs/68` §5.3: `AllocationSet`'s own considered-vs-allocated
    ratio, reused directly rather than recomputed from the pooled
    `Allocation` rows."""
    if total_considered <= 0:
        return Decimal(1)
    return Decimal(total_allocated) / Decimal(total_considered)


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


def compute_weighted_allocation_score(
    contexts: Sequence[DecisionAllocationContext], total_weight: Decimal
) -> Decimal:
    """`docs/68` §7: the "Allocation Quality" reason's own value --
    weighted average of each allocation's own already-computed
    `allocation_score` (the seven-component composite `capital_allocation
    .scoring` produces), never recomputed here."""
    if total_weight == Decimal(0) or not contexts:
        return Decimal(0)
    weighted_sum = sum(
        (
            context.allocation.normalized_weight * context.allocation.allocation_score
            for context in contexts
        ),
        Decimal(0),
    )
    return weighted_sum / total_weight


def compute_decision_confidence(
    contexts: Sequence[DecisionAllocationContext], total_weight: Decimal
) -> Decimal:
    """`docs/68` §5.3: weighted average of each allocation's own
    `OpportunityRanking.confidence` -- an allocation with no ranking
    contributes `0`, honestly pulling the average down rather than being
    excluded (no fabricated baseline)."""
    if total_weight == Decimal(0) or not contexts:
        return Decimal(0)
    weighted_sum = sum(
        (
            context.allocation.normalized_weight
            * (
                context.ranking.confidence
                if context.ranking is not None
                else Decimal(0)
            )
            for context in contexts
        ),
        Decimal(0),
    )
    return weighted_sum / total_weight


def compute_governance_readiness(
    *,
    research_completeness: Decimal,
    allocation_completeness: Decimal,
    risk_decision_rendered: bool,
) -> Decimal:
    """`docs/68` §5.3: a process-completion composite, deliberately
    distinct from `risk_approval` (which measures governance *quality*,
    not whether the governance *process itself* has completed)."""
    terms = (
        research_completeness,
        allocation_completeness,
        Decimal(1) if risk_decision_rendered else Decimal(0),
    )
    return sum(terms, Decimal(0)) / Decimal(len(terms))


def extract_reused_risk_assessments(risk_review: RiskReview) -> dict[str, Decimal]:
    """`docs/68` §5.3, ADR-0052 Context: four decision dimensions read
    directly from `RiskReview.assessments`, disclosed rather than
    silently duplicated."""
    return {
        decision_dim: risk_review.assessments.get(risk_dim, Decimal(0))
        for decision_dim, risk_dim in _RISK_ASSESSMENT_REUSE_MAP.items()
    }


def compute_base_assessment_scores(
    *,
    contexts: Sequence[DecisionAllocationContext],
    total_considered: int,
    total_allocated: int,
    risk_review: RiskReview,
    risk_decision_rendered: bool,
) -> dict[str, Decimal]:
    """`docs/68` §5.3. All nine named assessment dimensions."""
    total_weight = sum(
        (context.allocation.normalized_weight for context in contexts), Decimal(0)
    )
    research_completeness = compute_research_completeness(contexts)
    allocation_completeness = compute_allocation_completeness(
        total_considered=total_considered, total_allocated=total_allocated
    )
    decision_confidence = compute_decision_confidence(contexts, total_weight)
    governance_readiness = compute_governance_readiness(
        research_completeness=research_completeness,
        allocation_completeness=allocation_completeness,
        risk_decision_rendered=risk_decision_rendered,
    )
    reused = extract_reused_risk_assessments(risk_review)

    return {
        "research_completeness": research_completeness,
        "allocation_completeness": allocation_completeness,
        "risk_approval": risk_review.overall_governance_score,
        "portfolio_stability": reused["portfolio_stability"],
        "portfolio_diversification": reused["portfolio_diversification"],
        "capital_preservation": reused["capital_preservation"],
        "constraint_compliance": reused["constraint_compliance"],
        "governance_readiness": governance_readiness,
        "decision_confidence": decision_confidence,
    }


def compute_overall_decision_score(
    *, assessments: dict[str, Decimal], parameters: DecisionParameters
) -> Decimal:
    """`docs/68` §5.3. The tenth, composite score -- a weighted sum over
    all nine assessment dimensions using `parameters.assessment_weights`."""
    return sum(
        (
            assessments[name] * weight
            for name, weight in parameters.assessment_weights.items()
            if name in assessments
        ),
        Decimal(0),
    )
