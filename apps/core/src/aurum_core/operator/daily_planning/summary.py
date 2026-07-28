"""The Executive Summary (`docs/71` §6, ADR-0055) and the condensed
`DailyPlanningSummary` headline (mirrors `operator_intelligence.summary
.OperatorSummary`'s own shape). `build_executive_summary`'s nine
scalar/tuple fields are the instruction's own literal §6 list -- seven
of the nine (every field except `highest_priority_opportunities`/
`primary_risks`) are exactly what `generation.py` persists onto
`DailyPlanVersionRow`, so this function is the single source of truth
both the persisted row and the read-only summary are built from, never
two divergent computations.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.operator.daily_planning.facts import DailyPlanningFacts
from aurum_core.operator.daily_planning.read_models import RiskOutlook
from aurum_core.operator.daily_planning.watchlist import WatchlistEntryDraft

_HIGHEST_PRIORITY_LEVELS = frozenset({"critical", "high"})


@dataclass(frozen=True, slots=True, kw_only=True)
class ExecutiveSummary:
    market_outlook: str
    overall_readiness: str
    highest_priority_opportunities: tuple[str, ...]
    primary_risks: tuple[str, ...]
    todays_focus: str
    expected_volatility: str
    portfolio_readiness: str
    research_confidence: Decimal | None
    validation_confidence: Decimal | None


def _average_confidence(values: list[Decimal]) -> Decimal | None:
    if not values:
        return None
    return sum(values, Decimal(0)) / Decimal(len(values))


def build_executive_summary(
    facts: DailyPlanningFacts,
    *,
    drafts: tuple[WatchlistEntryDraft, ...],
    risk_outlook: RiskOutlook,
) -> ExecutiveSummary:
    """`docs/71` §6."""
    readiness = facts.operator_snapshot.readiness
    highest_priority = tuple(
        d.opportunity_id for d in drafts if d.priority_level in _HIGHEST_PRIORITY_LEVELS
    )
    primary_risks = risk_outlook.outstanding_constraints
    market_outlook = (
        f"Market readiness: {readiness.market.level}; "
        f"latest regime context: {readiness.market.latest_regime_context or 'none recorded'}."
    )
    expected_volatility = (
        "elevated"
        if risk_outlook.violation_count > 0
        else ("watch" if readiness.market.level != "ready" else "normal")
    )
    todays_focus = (
        f"{len(highest_priority)} highest-priority opportunit"
        f"{'y' if len(highest_priority) == 1 else 'ies'} out of "
        f"{len(drafts)} on today's watchlist."
    )
    research_confidence = _average_confidence(
        [d.research_confidence for d in drafts if d.research_confidence is not None]
    )
    validation_confidence = _average_confidence(
        [d.validation_confidence for d in drafts if d.validation_confidence is not None]
    )
    return ExecutiveSummary(
        market_outlook=market_outlook,
        overall_readiness=readiness.level,
        highest_priority_opportunities=highest_priority,
        primary_risks=primary_risks,
        todays_focus=todays_focus,
        expected_volatility=expected_volatility,
        portfolio_readiness=readiness.portfolio.level,
        research_confidence=research_confidence,
        validation_confidence=validation_confidence,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanningSummary:
    as_of: datetime
    plan_status: str
    overall_readiness: str
    watchlist_count: int
    critical_count: int
    high_count: int
    headline: str


def build_daily_planning_summary(
    *,
    as_of: datetime,
    plan_status: str,
    executive_summary: ExecutiveSummary,
    critical_count: int,
    high_count: int,
    watchlist_count: int,
) -> DailyPlanningSummary:
    headline = (
        f"{executive_summary.overall_readiness}: {watchlist_count} watchlist "
        f"entr{'y' if watchlist_count == 1 else 'ies'}, {critical_count} "
        f"critical, {high_count} high priority."
    )
    return DailyPlanningSummary(
        as_of=as_of,
        plan_status=plan_status,
        overall_readiness=executive_summary.overall_readiness,
        watchlist_count=watchlist_count,
        critical_count=critical_count,
        high_count=high_count,
        headline=headline,
    )
