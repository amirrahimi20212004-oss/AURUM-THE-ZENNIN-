"""The ten section builders (`docs/72` §6-§15, ADR-0056).

Every function here is a **pure transform of already-decided values**:
copy, filter on an already-assigned label, or `len()`. None of them
classifies, scores, ranks, averages, or re-derives anything -- the one
architectural rule this whole milestone exists to enforce (ADR-0056
Decision). Two consequences worth stating explicitly, because both were
deliberate choices rather than accidents of implementation:

* `build_briefing_priority_opportunities` filters on the **persisted**
  `WatchlistEntry.priority_level`, not on
  `ExecutiveSummary.highest_priority_opportunities`. Both answer "which
  opportunities are highest priority", but the persisted row is the plan
  version's own authoritative, immutable record, while the executive
  summary is recomputed fresh from live facts on every
  `build_daily_plan` call (`daily_planning.snapshot` docstring) and can
  therefore drift from what the plan actually recorded. A briefing must
  report what the plan *decided*, not what the same inputs would decide
  again now.
* `_HIGHEST_PRIORITY_LEVELS` intentionally mirrors
  `daily_planning.summary`'s own private constant of the same name
  rather than importing it. Importing a private name across a module
  boundary to save four tokens is worse than the duplication; a
  regression test asserts the two stay in agreement.
"""

from aurum_core.operator.daily_briefing.model import (
    BriefingChangeSummary,
    BriefingExecutiveSummary,
    BriefingExplanationSummary,
    BriefingMacroAgenda,
    BriefingMacroEvent,
    BriefingMarketOverview,
    BriefingOperatorChecklist,
    BriefingPortfolioSummary,
    BriefingPriorityChange,
    BriefingPriorityOpportunities,
    BriefingRiskOutlook,
    BriefingScenario,
    BriefingWatchlist,
    BriefingWatchlistEntry,
)
from aurum_core.operator.daily_planning.comparison import DailyPlanComparison
from aurum_core.operator.daily_planning.explanation import DailyPlanningExplanation
from aurum_core.operator.daily_planning.repository import WatchlistEntry
from aurum_core.operator.daily_planning.snapshot import DailyPlan
from aurum_core.operator.daily_planning.summary import build_daily_planning_summary
from aurum_core.operator.operator_intelligence.snapshot import OperatorSnapshot

_HIGHEST_PRIORITY_LEVELS: frozenset[str] = frozenset({"critical", "high"})
"""Mirrors `daily_planning.summary._HIGHEST_PRIORITY_LEVELS` (module
docstring). Kept in agreement by a regression test, never imported."""


def _briefing_entry(entry: WatchlistEntry) -> BriefingWatchlistEntry:
    return BriefingWatchlistEntry(
        opportunity_id=entry.opportunity_id,
        edge_id=entry.edge_id,
        asset=entry.asset,
        direction=entry.direction,
        priority_rank=entry.priority_rank,
        priority_level=entry.priority_level,
        readiness_level=entry.readiness_level,
        activation_conditions=entry.activation_conditions,
        trigger_zone=entry.trigger_zone,
        research_confidence=entry.research_confidence,
        validation_confidence=entry.validation_confidence,
        risk_status=entry.risk_status,
        time_sensitivity=entry.time_sensitivity,
        invalidation_conditions=entry.invalidation_conditions,
    )


def build_briefing_executive_summary(plan: DailyPlan) -> BriefingExecutiveSummary:
    """`docs/72` §6. `headline` is produced by the planning layer's own
    `build_daily_planning_summary` -- reused, never re-worded."""
    summary = plan.executive_summary
    planning_summary = build_daily_planning_summary(
        as_of=plan.daily_plan_version.created_at,
        plan_status=plan.daily_plan_version.status,
        executive_summary=summary,
        critical_count=plan.watchlist.critical_count,
        high_count=plan.watchlist.high_count,
        watchlist_count=plan.watchlist.total_count,
    )
    return BriefingExecutiveSummary(
        headline=planning_summary.headline,
        market_outlook=summary.market_outlook,
        overall_readiness=summary.overall_readiness,
        todays_focus=summary.todays_focus,
        expected_volatility=summary.expected_volatility,
        portfolio_readiness=summary.portfolio_readiness,
        research_confidence=summary.research_confidence,
        validation_confidence=summary.validation_confidence,
        highest_priority_opportunities=summary.highest_priority_opportunities,
        primary_risks=summary.primary_risks,
    )


def build_briefing_market_overview(
    plan: DailyPlan, *, operator_snapshot: OperatorSnapshot | None = None
) -> BriefingMarketOverview:
    """`docs/72` §7. The three snapshot-sourced fields are `None` when
    no snapshot is supplied -- never rebuilt just to populate them
    (ADR-0056 Context)."""
    market = (
        operator_snapshot.readiness.market if operator_snapshot is not None else None
    )
    return BriefingMarketOverview(
        market_outlook=plan.executive_summary.market_outlook,
        expected_volatility=plan.executive_summary.expected_volatility,
        market_readiness_level=market.level if market is not None else None,
        latest_regime_context=(
            market.latest_regime_context if market is not None else None
        ),
        market_data_freshness_minutes=(
            market.market_data_freshness_minutes if market is not None else None
        ),
        high_importance_macro_event_count=plan.macro_agenda.high_importance_count,
        scenarios=tuple(
            BriefingScenario(
                scenario_type=s.scenario_type,
                description=s.description,
                supporting_evidence=s.supporting_evidence,
                likelihood=s.likelihood,
                invalidation_criteria=s.invalidation_criteria,
                expected_operator_response=s.expected_operator_response,
            )
            for s in plan.scenarios
        ),
    )


def build_briefing_priority_opportunities(
    plan: DailyPlan,
) -> BriefingPriorityOpportunities:
    """`docs/72` §8. A filter on the persisted `priority_level`, in the
    watchlist's own existing `priority_rank` order -- never a
    re-prioritisation, never a re-sort (module docstring)."""
    entries = tuple(
        _briefing_entry(e)
        for e in plan.watchlist.entries
        if e.priority_level in _HIGHEST_PRIORITY_LEVELS
    )
    return BriefingPriorityOpportunities(entries=entries, count=len(entries))


def build_briefing_watchlist(plan: DailyPlan) -> BriefingWatchlist:
    """`docs/72` §9. Counts are copied from the planning layer's own
    `Watchlist`, never recounted."""
    watchlist = plan.watchlist
    return BriefingWatchlist(
        entries=tuple(_briefing_entry(e) for e in watchlist.entries),
        total_count=watchlist.total_count,
        critical_count=watchlist.critical_count,
        high_count=watchlist.high_count,
        medium_count=watchlist.medium_count,
        low_count=watchlist.low_count,
        watch_count=watchlist.watch_count,
    )


def build_briefing_macro_agenda(plan: DailyPlan) -> BriefingMacroAgenda:
    """`docs/72` §10. Chronological order is `MacroAgenda`'s own; the
    two `*_count` fields are `len()` over tuples `MacroAgenda` already
    filtered."""
    agenda = plan.macro_agenda
    return BriefingMacroAgenda(
        events=tuple(
            BriefingMacroEvent(
                macro_event_id=e.macro_event_id,
                event_type=e.event_type,
                description=e.description,
                scheduled_at=e.scheduled_at,
                importance=e.importance,
                relevant_assets=e.relevant_assets,
                expected_impact=e.expected_impact,
                historical_context=e.historical_context,
                supporting_evidence=e.supporting_evidence,
            )
            for e in agenda.events
        ),
        total_count=len(agenda.events),
        high_importance_count=agenda.high_importance_count,
        volatility_window_count=len(agenda.volatility_window_events),
        market_holiday_count=len(agenda.market_holiday_events),
    )


def build_briefing_risk_outlook(plan: DailyPlan) -> BriefingRiskOutlook:
    """`docs/72` §11. A field-for-field copy."""
    outlook = plan.risk_outlook
    return BriefingRiskOutlook(
        review_exists=outlook.review_exists,
        outcome=outlook.outcome,
        overall_governance_score=outlook.overall_governance_score,
        violation_count=outlook.violation_count,
        critical_violation_count=outlook.critical_violation_count,
        asset_concentration_violations=outlook.asset_concentration_violations,
        sector_concentration_violations=outlook.sector_concentration_violations,
        correlation_violations=outlook.correlation_violations,
        outstanding_constraints=outlook.outstanding_constraints,
        volatility_expectations=outlook.volatility_expectations,
    )


def build_briefing_portfolio_summary(plan: DailyPlan) -> BriefingPortfolioSummary:
    """`docs/72` §12. A field-for-field copy."""
    summary = plan.portfolio_summary
    return BriefingPortfolioSummary(
        allocation_set_exists=summary.allocation_set_exists,
        allocation_set_status=summary.allocation_set_status,
        total_opportunities_considered=summary.total_opportunities_considered,
        total_opportunities_allocated=summary.total_opportunities_allocated,
        cash_reserve_weight=summary.cash_reserve_weight,
        allocation_count=summary.allocation_count,
    )


def build_briefing_operator_checklist(plan: DailyPlan) -> BriefingOperatorChecklist:
    """`docs/72` §13. A field-for-field copy."""
    checklist = plan.checklist
    return BriefingOperatorChecklist(
        markets_to_monitor=checklist.markets_to_monitor,
        key_price_levels=checklist.key_price_levels,
        expected_trigger_zones=checklist.expected_trigger_zones,
        upcoming_macro_events=checklist.upcoming_macro_events,
        portfolio_constraints=checklist.portfolio_constraints,
        risk_reminders=checklist.risk_reminders,
        evidence_requiring_confirmation=checklist.evidence_requiring_confirmation,
    )


def build_briefing_explanation_summary(
    explanation: DailyPlanningExplanation,
) -> BriefingExplanationSummary:
    """`docs/72` §14. The planning layer's own six answers, copied --
    never rewritten, never extended."""
    return BriefingExplanationSummary(
        why=explanation.why,
        why_not=explanation.why_not,
        what_changed_from_yesterday=explanation.what_changed_from_yesterday,
        what_evidence_changed=explanation.what_evidence_changed,
        what_to_monitor_first=explanation.what_to_monitor_first,
        what_would_invalidate=explanation.what_would_invalidate,
        evidence_ids=explanation.evidence_ids,
        evidence_count=len(explanation.evidence_ids),
    )


def build_briefing_change_summary(
    comparison: DailyPlanComparison,
) -> BriefingChangeSummary:
    """`docs/72` §15. A field-for-field copy, including the planning
    layer's own already-composed `narrative`."""
    return BriefingChangeSummary(
        previous_daily_plan_version_id=comparison.previous_daily_plan_version_id,
        added_opportunities=comparison.added_opportunities,
        removed_opportunities=comparison.removed_opportunities,
        priority_changes=tuple(
            BriefingPriorityChange(
                opportunity_id=d.opportunity_id,
                previous_priority_level=d.previous_priority_level,
                previous_priority_rank=d.previous_priority_rank,
                new_priority_level=d.new_priority_level,
                new_priority_rank=d.new_priority_rank,
            )
            for d in comparison.priority_changes
        ),
        research_confidence_changed=comparison.research_confidence_changed,
        validation_confidence_changed=comparison.validation_confidence_changed,
        readiness_changed=comparison.readiness_changed,
        portfolio_readiness_changed=comparison.portfolio_readiness_changed,
        macro_outlook_changed=comparison.macro_outlook_changed,
        narrative=comparison.narrative,
    )
