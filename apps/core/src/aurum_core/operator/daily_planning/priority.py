"""The Opportunity Prioritisation Engine (`docs/71` §8, ADR-0055).
"Never use weighted scoring. Priority must be rule-based and
reproducible" is enforced structurally, not by convention: every input
the instruction names (Research quality, Validation outcome, Risk
limits, Evidence completeness, Macro relevance, Time sensitivity,
Current market regime) is first mapped to a small, fixed **ordinal
tier** (an `int` naming a discrete category, e.g. "strong edge health"
= tier `0`), never a continuous score -- the final ranking is a plain
lexicographic comparison of fixed-length tuples of these tiers, exactly
`sorted()`'s own stable, deterministic semantics, never a weighted sum
or average. Deliberately distinct from `decision_authorization.scoring`'s
/`risk_governance.scoring`'s own weighted-composite precedent, and a
direct extension of `operator_intelligence.readiness`'s own "`_worse`,
never averaged" discipline one layer down (ADR-0054 Context) into a
genuine multi-item *ranking*, not just a single overall level.

"Portfolio constraints"/"Decision authorisation" are deliberately *not*
tuple components here: both are already-published, allocation-set-wide
facts (identical for every opportunity in one plan), so they gate the
plan's own `overall_readiness`/`portfolio_readiness` fields
(`snapshot.py`), never differentiate one opportunity's priority from
another's within the same plan.
"""

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from typing import Literal, get_args

from aurum_core.operator.daily_planning.facts import DailyPlanningFacts

PriorityLevel = Literal["critical", "high", "medium", "low", "watch"]
ALL_PRIORITY_LEVELS: frozenset[str] = frozenset(get_args(PriorityLevel))

_EDGE_HEALTH_STRONG_FLOOR = Decimal("0.8")
_EDGE_HEALTH_MODERATE_FLOOR = Decimal("0.5")

_NEAR_TERM_WINDOW = timedelta(hours=24)
_THIS_WEEK_WINDOW = timedelta(days=7)

PrioritySortKey = tuple[int, int, int, int, int, int, str]
"""(validation_tier, risk_tier, edge_health_tier, ranking_position,
macro_relevance_tier, time_sensitivity_tier, opportunity_id) --
ascending; `0` is always the most-favourable tier at every position.
`opportunity_id` is the final, purely-alphabetic tiebreaker, guaranteeing
a strict total order (no two opportunities can ever tie)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PriorityAssessment:
    opportunity_id: str
    priority_level: PriorityLevel
    priority_rank: int
    sort_key: PrioritySortKey
    validation_tier: int
    risk_tier: int
    edge_health_tier: int
    ranking_position: int
    macro_relevance_tier: int
    time_sensitivity: str
    reasoning: str


def _validation_tier(outcome: str | None) -> int:
    if outcome == "validated":
        return 0
    if outcome == "conditionally_validated":
        return 1
    if outcome is None:
        return 2
    return 3  # "rejected"


def _edge_health_tier(health_score: Decimal | None) -> int:
    if health_score is None:
        return 3
    if health_score >= _EDGE_HEALTH_STRONG_FLOOR:
        return 0
    if health_score >= _EDGE_HEALTH_MODERATE_FLOOR:
        return 1
    return 2


def _nearest_relevant_macro_event_delta(
    facts: DailyPlanningFacts, *, asset: str | None
) -> timedelta | None:
    if asset is None:
        return None
    deltas = [
        abs(event.scheduled_at - facts.as_of)
        for event in facts.evidence.macro_events
        if asset in event.relevant_assets
    ]
    return min(deltas) if deltas else None


def _macro_relevance_tier(delta: timedelta | None) -> int:
    if delta is None:
        return 2
    if delta <= _NEAR_TERM_WINDOW:
        return 0
    return 1


def _time_sensitivity(delta: timedelta | None) -> str:
    if delta is None:
        return "none"
    if delta <= _NEAR_TERM_WINDOW:
        return "immediate"
    if delta <= _THIS_WEEK_WINDOW:
        return "this_week"
    return "none"


_TIME_SENSITIVITY_TIER = {"immediate": 0, "this_week": 1, "none": 2}


def _priority_level(
    *, validation_tier: int, risk_tier: int, edge_health_tier: int
) -> PriorityLevel:
    """`docs/71` §8. A fixed decision tree over the three most
    governance-critical tiers -- never a threshold on a summed score."""
    if risk_tier > 0 or validation_tier == 3:
        return "low"
    if validation_tier == 0 and edge_health_tier == 0:
        return "critical"
    if validation_tier <= 1 and edge_health_tier <= 1:
        return "high"
    if validation_tier == 2:
        return "watch"
    return "medium"


def compute_priority_assessment(
    facts: DailyPlanningFacts, *, opportunity_id: str, risk_tier: int
) -> PriorityAssessment:
    """`docs/71` §8. Computes every tier for one opportunity -- does not
    itself assign `priority_rank` (relative to the whole watchlist);
    `compute_priority_assessments` does that after sorting."""
    operator_facts = facts.operator_snapshot.facts
    validation = operator_facts.opportunity_validations.get(opportunity_id)
    validation_tier = _validation_tier(validation.outcome if validation else None)

    allocation = next(
        (a for a in operator_facts.allocations if a.opportunity_id == opportunity_id),
        None,
    )
    edge_health = (
        operator_facts.edge_health.get(allocation.edge_id) if allocation else None
    )
    edge_health_tier = _edge_health_tier(
        edge_health.health_score if edge_health is not None else None
    )

    ranking = operator_facts.opportunity_rankings.get(opportunity_id)
    ranking_position = ranking.rank if ranking is not None else 999_999

    asset = facts.evidence.opportunity_assets.get(opportunity_id)
    delta = _nearest_relevant_macro_event_delta(facts, asset=asset)
    macro_relevance_tier = _macro_relevance_tier(delta)
    time_sensitivity = _time_sensitivity(delta)
    time_sensitivity_tier = _TIME_SENSITIVITY_TIER[time_sensitivity]

    priority_level = _priority_level(
        validation_tier=validation_tier,
        risk_tier=risk_tier,
        edge_health_tier=edge_health_tier,
    )

    sort_key: PrioritySortKey = (
        validation_tier,
        risk_tier,
        edge_health_tier,
        ranking_position,
        macro_relevance_tier,
        time_sensitivity_tier,
        opportunity_id,
    )

    reasoning = (
        f"validation={validation.outcome if validation else 'missing'}, "
        f"risk_tier={risk_tier}, edge_health_tier={edge_health_tier}, "
        f"ranking_position={ranking_position}, "
        f"macro_relevance_tier={macro_relevance_tier}, "
        f"time_sensitivity={time_sensitivity}"
    )

    return PriorityAssessment(
        opportunity_id=opportunity_id,
        priority_level=priority_level,
        priority_rank=0,
        sort_key=sort_key,
        validation_tier=validation_tier,
        risk_tier=risk_tier,
        edge_health_tier=edge_health_tier,
        ranking_position=ranking_position,
        macro_relevance_tier=macro_relevance_tier,
        time_sensitivity=time_sensitivity,
        reasoning=reasoning,
    )


def compute_priority_assessments(
    facts: DailyPlanningFacts,
) -> tuple[PriorityAssessment, ...]:
    """`docs/71` §8. One assessment per currently-allocated opportunity,
    sorted by `sort_key` ascending (most favourable first) with
    `priority_rank` assigned 1-based from that fixed order -- the whole
    ranking is reproducible: the identical `facts` always yields the
    identical order, since `sort_key`'s own final component
    (`opportunity_id`) makes every comparison a strict total order,
    never a tie broken by insertion order."""
    operator_facts = facts.operator_snapshot.facts
    risk_tier = 0 if not operator_facts.risk_violations else 1
    if operator_facts.risk_review is None:
        risk_tier = 1

    assessments = [
        compute_priority_assessment(
            facts, opportunity_id=opportunity_id, risk_tier=risk_tier
        )
        for opportunity_id in operator_facts.opportunities
    ]
    ordered = sorted(assessments, key=lambda a: a.sort_key)
    return tuple(
        PriorityAssessment(
            opportunity_id=a.opportunity_id,
            priority_level=a.priority_level,
            priority_rank=position,
            sort_key=a.sort_key,
            validation_tier=a.validation_tier,
            risk_tier=a.risk_tier,
            edge_health_tier=a.edge_health_tier,
            ranking_position=a.ranking_position,
            macro_relevance_tier=a.macro_relevance_tier,
            time_sensitivity=a.time_sensitivity,
            reasoning=a.reasoning,
        )
        for position, a in enumerate(ordered, start=1)
    )
