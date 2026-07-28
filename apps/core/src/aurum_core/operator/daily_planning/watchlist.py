"""Watchlist construction (`docs/71` §7, ADR-0055). `WatchlistEntryDraft`
bundles every field `docs/71` §7 requires *before* a `DailyPlanVersion`
exists to attach it to (`repository.insert_watchlist_entry` needs the
real `daily_plan_version_id` foreign key, only known after
`generation.py` persists the plan version itself) -- `Watchlist` is the
aggregate read model built *after* persistence, over the real
`repository.WatchlistEntry` rows. Mirrors
`operator_intelligence.opportunities`'s own `PublishedOpportunityView`/
`OpportunityOverview` two-tier split.
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.operator.daily_planning.facts import DailyPlanningFacts
from aurum_core.operator.daily_planning.priority import (
    PriorityAssessment,
    compute_priority_assessments,
)
from aurum_core.operator.daily_planning.repository import WatchlistEntry

_READINESS_UNCLASSIFIED = "unclassified"


@dataclass(frozen=True, slots=True, kw_only=True)
class WatchlistEntryDraft:
    opportunity_id: str
    edge_id: str
    asset: str
    direction: str
    priority_rank: int
    priority_level: str
    readiness_level: str
    activation_conditions: str
    trigger_zone: str | None
    research_confidence: Decimal | None
    validation_confidence: Decimal | None
    risk_status: str
    time_sensitivity: str
    invalidation_conditions: str


def _readiness_level_for(
    *, validation_tier: int, risk_tier: int, edge_health_tier: int
) -> str:
    """Reuses `operator_intelligence.readiness`'s own four-level
    vocabulary (`READY`/`READY_WITH_WARNINGS`/`LIMITED`/`NOT_READY`),
    computed here per-opportunity rather than platform-wide -- never a
    fifth, bespoke vocabulary."""
    if risk_tier > 0 or validation_tier == 3:
        return "not_ready"
    if validation_tier == 2 or edge_health_tier == 2:
        return "limited"
    if validation_tier == 0 and edge_health_tier == 0:
        return "ready"
    return "ready_with_warnings"


def _draft_for(
    facts: DailyPlanningFacts, assessment: PriorityAssessment
) -> WatchlistEntryDraft:
    operator_facts = facts.operator_snapshot.facts
    opportunity_id = assessment.opportunity_id
    allocation = next(
        (a for a in operator_facts.allocations if a.opportunity_id == opportunity_id),
        None,
    )
    edge_id = allocation.edge_id if allocation is not None else "unknown"
    validation = operator_facts.opportunity_validations.get(opportunity_id)
    ranking = operator_facts.opportunity_rankings.get(opportunity_id)

    asset = facts.evidence.opportunity_assets.get(
        opportunity_id, _READINESS_UNCLASSIFIED
    )
    direction = facts.evidence.opportunity_directions.get(
        opportunity_id, _READINESS_UNCLASSIFIED
    )
    trigger_zone = facts.evidence.trigger_zones.get(opportunity_id)

    activation_conditions = (
        f"Ranked #{assessment.ranking_position} "
        f"(edge health tier {assessment.edge_health_tier}); "
        f"validation status: {validation.outcome if validation else 'missing'}; "
        f"awaiting decision publication for the current allocation set."
    )
    risk_status = "clear" if assessment.risk_tier == 0 else "elevated"
    invalidation_conditions = (
        "This entry would be invalidated if: its validation study is "
        "superseded by a rejected re-validation; a new critical risk "
        "violation is recorded against the current allocation set; or "
        "this opportunity is excluded from a future ranking/allocation "
        "cycle."
    )
    readiness_level = _readiness_level_for(
        validation_tier=assessment.validation_tier,
        risk_tier=assessment.risk_tier,
        edge_health_tier=assessment.edge_health_tier,
    )

    return WatchlistEntryDraft(
        opportunity_id=opportunity_id,
        edge_id=edge_id,
        asset=asset,
        direction=direction,
        priority_rank=assessment.priority_rank,
        priority_level=assessment.priority_level,
        readiness_level=readiness_level,
        activation_conditions=activation_conditions,
        trigger_zone=trigger_zone,
        research_confidence=ranking.confidence if ranking is not None else None,
        validation_confidence=(
            validation.overall_validation_score if validation is not None else None
        ),
        risk_status=risk_status,
        time_sensitivity=assessment.time_sensitivity,
        invalidation_conditions=invalidation_conditions,
    )


def build_watchlist_entry_drafts(
    facts: DailyPlanningFacts,
) -> tuple[WatchlistEntryDraft, ...]:
    """`docs/71` §7/§8. One draft per currently-allocated opportunity,
    in `priority_rank` order (ascending -- most favourable first)."""
    assessments = compute_priority_assessments(facts)
    return tuple(_draft_for(facts, a) for a in assessments)


@dataclass(frozen=True, slots=True, kw_only=True)
class Watchlist:
    entries: tuple[WatchlistEntry, ...]
    total_count: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    watch_count: int


def build_watchlist(entries: tuple[WatchlistEntry, ...]) -> Watchlist:
    """`docs/71` §7. The aggregate read model over already-persisted
    `WatchlistEntry` rows for one plan version."""
    return Watchlist(
        entries=entries,
        total_count=len(entries),
        critical_count=sum(1 for e in entries if e.priority_level == "critical"),
        high_count=sum(1 for e in entries if e.priority_level == "high"),
        medium_count=sum(1 for e in entries if e.priority_level == "medium"),
        low_count=sum(1 for e in entries if e.priority_level == "low"),
        watch_count=sum(1 for e in entries if e.priority_level == "watch"),
    )
