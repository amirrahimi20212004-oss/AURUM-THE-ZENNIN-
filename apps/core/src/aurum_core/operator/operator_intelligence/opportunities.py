"""Operator-ready opportunity read models (`docs/70` §4, ADR-0054).
`PublishedOpportunityView` is the "operator-ready form" the instruction's
own Core Principle names -- one row per already-published `Allocation`,
bundling that opportunity's own already-governed edge/ranking/health/
validation facts into a single flat, reproducible view. Never a new
score: every numeric field here is read verbatim from an already-
governed sibling row.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.operator.operator_intelligence.facts import OperatorFacts


@dataclass(frozen=True, slots=True, kw_only=True)
class PublishedOpportunityView:
    opportunity_id: str
    edge_id: str
    edge_type: str
    regime_context: str | None
    rank: int
    allocation_score: Decimal
    recommended_weight: Decimal
    normalized_weight: Decimal
    ranking_confidence: Decimal | None
    edge_health_score: Decimal | None
    validation_outcome: str | None
    validation_study_id: str | None


def build_published_opportunity_view(
    facts: OperatorFacts, *, allocation_id: str
) -> PublishedOpportunityView:
    """`docs/70` §4. Raises `LookupError` if `allocation_id` does not
    belong to `facts.allocations`."""
    allocation = next(
        (a for a in facts.allocations if a.allocation_id == allocation_id), None
    )
    if allocation is None:
        raise LookupError(f"no allocation {allocation_id!r} in these facts")

    opportunity_id = allocation.opportunity_id
    edge = facts.edges.get(allocation.edge_id)
    ranking = facts.opportunity_rankings.get(opportunity_id)
    health = facts.edge_health.get(allocation.edge_id)
    validation = facts.opportunity_validations.get(opportunity_id)

    return PublishedOpportunityView(
        opportunity_id=opportunity_id,
        edge_id=allocation.edge_id,
        edge_type=edge.edge_type if edge is not None else "unknown",
        regime_context=edge.regime_context if edge is not None else None,
        rank=allocation.rank,
        allocation_score=allocation.allocation_score,
        recommended_weight=allocation.recommended_weight,
        normalized_weight=allocation.normalized_weight,
        ranking_confidence=ranking.confidence if ranking is not None else None,
        edge_health_score=health.health_score if health is not None else None,
        validation_outcome=validation.outcome if validation is not None else None,
        validation_study_id=(
            validation.validation_study_id if validation is not None else None
        ),
    )


def build_published_opportunity_views(
    facts: OperatorFacts,
) -> tuple[PublishedOpportunityView, ...]:
    """`docs/70` §7: "Opportunity priority ranking" -- always sorted by
    `rank` ascending, the same priority order `capital_allocation`
    itself already rendered."""
    views = [
        build_published_opportunity_view(facts, allocation_id=a.allocation_id)
        for a in facts.allocations
    ]
    return tuple(sorted(views, key=lambda v: v.rank))


@dataclass(frozen=True, slots=True, kw_only=True)
class OpportunityOverview:
    total_considered: int
    total_allocated: int
    published_opportunities: tuple[PublishedOpportunityView, ...]
    average_allocation_score: Decimal | None
    average_ranking_confidence: Decimal | None


def build_opportunity_overview(facts: OperatorFacts) -> OpportunityOverview:
    """`docs/70` §4. `average_*` fields are `None` when there is nothing
    to average -- never a fabricated zero."""
    views = build_published_opportunity_views(facts)
    scores = [v.allocation_score for v in views]
    confidences = [
        v.ranking_confidence for v in views if v.ranking_confidence is not None
    ]

    average_allocation_score = (
        sum(scores, Decimal(0)) / Decimal(len(scores)) if scores else None
    )
    average_ranking_confidence = (
        sum(confidences, Decimal(0)) / Decimal(len(confidences))
        if confidences
        else None
    )

    return OpportunityOverview(
        total_considered=(
            facts.allocation_set.total_opportunities_considered
            if facts.allocation_set is not None
            else 0
        ),
        total_allocated=(
            facts.allocation_set.total_opportunities_allocated
            if facts.allocation_set is not None
            else 0
        ),
        published_opportunities=views,
        average_allocation_score=average_allocation_score,
        average_ranking_confidence=average_ranking_confidence,
    )
