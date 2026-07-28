"""The briefing domain model (`docs/72` §4, ADR-0056) -- the first of
the four renderer targets Milestone 54's own instruction names, and the
single source every other renderer is derived from.

Every dataclass here is frozen and every field is a **copy of a value
the Daily Planning Engine already computed**. This layer performs no
research, ranking, scoring, feature generation, portfolio mutation,
market calculation, or business logic of any kind (ADR-0056 Decision):
where a field looks derived (`priority_opportunity_count`,
`evidence_count`), it is a `len()` over a tuple this module was handed,
never a re-classification of anything.

The deliberate structural consequence is that **no section builder can
disagree with the plan**, because none of them re-decides anything --
contrast `daily_planning`'s own read models, which genuinely compute
(priority tiers, readiness levels, scenario likelihoods) from raw facts.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from aurum_core.operator.daily_briefing.audit import BriefingAudit

BRIEFING_SECTION_KEYS: tuple[str, ...] = (
    "executive_summary",
    "market_overview",
    "priority_opportunities",
    "watchlist",
    "macro_agenda",
    "risk_outlook",
    "portfolio_summary",
    "operator_checklist",
    "explanation_summary",
    "changes",
)
"""The ten sections Milestone 54's own instruction names, in the fixed
order every renderer emits them (`docs/72` §4). Deterministic ordering
is a structural property of this tuple, not of any renderer."""

BRIEFING_SECTION_TITLES: dict[str, str] = {
    "executive_summary": "Executive Summary",
    "market_overview": "Market Overview",
    "priority_opportunities": "Priority Opportunities",
    "watchlist": "Watchlist",
    "macro_agenda": "Macro Agenda",
    "risk_outlook": "Risk Outlook",
    "portfolio_summary": "Portfolio Summary",
    "operator_checklist": "Operator Checklist",
    "explanation_summary": "Explanation Summary",
    "changes": "Day-over-day Changes",
}


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingExecutiveSummary:
    """`docs/72` §6. Every field is copied from
    `DailyPlan.executive_summary`; `headline` is built by
    `daily_planning.summary.build_daily_planning_summary` itself --
    reused, never re-worded here."""

    headline: str
    market_outlook: str
    overall_readiness: str
    todays_focus: str
    expected_volatility: str
    portfolio_readiness: str
    research_confidence: Decimal | None
    validation_confidence: Decimal | None
    highest_priority_opportunities: tuple[str, ...]
    primary_risks: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingScenario:
    """One of `daily_planning.scenarios`'s own five fixed scenarios,
    copied verbatim."""

    scenario_type: str
    description: str
    supporting_evidence: str
    likelihood: str
    invalidation_criteria: str
    expected_operator_response: str


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingMarketOverview:
    """`docs/72` §7. `market_readiness_level`/`latest_regime_context`/
    `market_data_freshness_minutes` are the only fields on this whole
    model sourced from `OperatorSnapshot` rather than `DailyPlan` -- all
    three are `None` when no snapshot is supplied (ADR-0056 Context:
    the snapshot is never rebuilt just to populate them)."""

    market_outlook: str
    expected_volatility: str
    market_readiness_level: str | None
    latest_regime_context: str | None
    market_data_freshness_minutes: int | None
    high_importance_macro_event_count: int
    scenarios: tuple[BriefingScenario, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingWatchlistEntry:
    """One persisted `daily_planning.repository.WatchlistEntry`, copied
    verbatim -- the plan's own authoritative record of what it decided
    about this opportunity."""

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


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingPriorityOpportunities:
    """`docs/72` §8. `entries` is a **filter** over the watchlist on the
    plan's own already-assigned `priority_level`, never a
    re-prioritisation (ADR-0056 Decision)."""

    entries: tuple[BriefingWatchlistEntry, ...]
    count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingWatchlist:
    """`docs/72` §9. Counts are copied from `daily_planning.watchlist
    .Watchlist`, never recounted here."""

    entries: tuple[BriefingWatchlistEntry, ...]
    total_count: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    watch_count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingMacroEvent:
    """One caller-supplied `daily_planning.facts.MacroEvent`, copied
    verbatim."""

    macro_event_id: str
    event_type: str
    description: str
    scheduled_at: datetime
    importance: str
    relevant_assets: tuple[str, ...]
    expected_impact: str
    historical_context: str | None
    supporting_evidence: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingMacroAgenda:
    """`docs/72` §10. `events` keeps `MacroAgenda`'s own chronological
    ordering -- this layer never re-sorts."""

    events: tuple[BriefingMacroEvent, ...]
    total_count: int
    high_importance_count: int
    volatility_window_count: int
    market_holiday_count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingRiskOutlook:
    """`docs/72` §11. A field-for-field copy of
    `daily_planning.read_models.RiskOutlook`."""

    review_exists: bool
    outcome: str | None
    overall_governance_score: Decimal | None
    violation_count: int
    critical_violation_count: int
    asset_concentration_violations: tuple[str, ...]
    sector_concentration_violations: tuple[str, ...]
    correlation_violations: tuple[str, ...]
    outstanding_constraints: tuple[str, ...]
    volatility_expectations: str


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingPortfolioSummary:
    """`docs/72` §12. A field-for-field copy of
    `daily_planning.read_models.PortfolioSummary`."""

    allocation_set_exists: bool
    allocation_set_status: str | None
    total_opportunities_considered: int
    total_opportunities_allocated: int
    cash_reserve_weight: Decimal | None
    allocation_count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingOperatorChecklist:
    """`docs/72` §13. A field-for-field copy of
    `daily_planning.read_models.OperatorChecklist`."""

    markets_to_monitor: tuple[str, ...]
    key_price_levels: tuple[str, ...]
    expected_trigger_zones: tuple[str, ...]
    upcoming_macro_events: tuple[str, ...]
    portfolio_constraints: tuple[str, ...]
    risk_reminders: tuple[str, ...]
    evidence_requiring_confirmation: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingExplanationSummary:
    """`docs/72` §14. The six deterministic answers
    `daily_planning.explanation.explain_daily_plan` already produced --
    this layer never composes a seventh, and never rewrites any of the
    six."""

    why: str
    why_not: str | None
    what_changed_from_yesterday: str
    what_evidence_changed: str
    what_to_monitor_first: str | None
    what_would_invalidate: str
    evidence_ids: tuple[str, ...]
    evidence_count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingPriorityChange:
    """One `daily_planning.comparison.WatchlistPriorityDelta`, copied
    verbatim."""

    opportunity_id: str
    previous_priority_level: str
    previous_priority_rank: int
    new_priority_level: str
    new_priority_rank: int


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingChangeSummary:
    """`docs/72` §15. A field-for-field copy of
    `daily_planning.comparison.DailyPlanComparison`, including its own
    already-composed `narrative`."""

    previous_daily_plan_version_id: str | None
    added_opportunities: tuple[str, ...]
    removed_opportunities: tuple[str, ...]
    priority_changes: tuple[BriefingPriorityChange, ...]
    research_confidence_changed: bool
    validation_confidence_changed: bool
    readiness_changed: bool
    portfolio_readiness_changed: bool
    macro_outlook_changed: bool
    narrative: str


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyBriefing:
    """`docs/72` §4. The complete, immutable briefing -- audit metadata
    plus the ten sections, in `BRIEFING_SECTION_KEYS` order."""

    audit: BriefingAudit
    plan_date: date
    plan_status: str
    plan_version: int
    executive_summary: BriefingExecutiveSummary
    market_overview: BriefingMarketOverview
    priority_opportunities: BriefingPriorityOpportunities
    watchlist: BriefingWatchlist
    macro_agenda: BriefingMacroAgenda
    risk_outlook: BriefingRiskOutlook
    portfolio_summary: BriefingPortfolioSummary
    operator_checklist: BriefingOperatorChecklist
    explanation_summary: BriefingExplanationSummary
    changes: BriefingChangeSummary
