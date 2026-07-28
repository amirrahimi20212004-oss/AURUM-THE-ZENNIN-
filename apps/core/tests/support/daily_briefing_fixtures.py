"""Shared `DailyPlan`/`DailyPlanComparison`/`DailyPlanningExplanation`
constructors for `operator.daily_briefing` pure unit tests.

The briefing layer consumes only already-complete planning artefacts
(ADR-0056), and every one of those is a frozen dataclass, so the whole
subpackage is testable with **no DB round-trip at all** -- the reason
this milestone's tests are overwhelmingly pure. The plan built here is
assembled from the identical pure read-model builders `build_daily_plan`
itself calls (`build_watchlist_entry_drafts`/`build_scenario_assessments`
/`build_macro_agenda`/...), with the persisted `WatchlistEntry` rows
synthesised from the same drafts `generate_daily_plan` would have
persisted -- never a hand-written approximation that could disagree with
what the planning layer actually produces.

Reuses `support.daily_planning_fixtures` directly rather than
duplicating its builders, mirroring that file's own reuse-first
precedent one layer up.
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.operator.daily_briefing.briefing import (
    BriefingInputs,
    build_daily_briefing,
)
from aurum_core.operator.daily_briefing.model import DailyBriefing
from aurum_core.operator.daily_briefing.renderers import RENDERER_VERSION
from aurum_core.operator.daily_planning.comparison import (
    DailyPlanComparison,
    WatchlistPriorityDelta,
)
from aurum_core.operator.daily_planning.explanation import DailyPlanningExplanation
from aurum_core.operator.daily_planning.facts import DailyPlanningFacts
from aurum_core.operator.daily_planning.read_models import (
    build_macro_agenda,
    build_operator_checklist,
    build_portfolio_summary,
    build_risk_outlook,
)
from aurum_core.operator.daily_planning.repository import (
    DailyPlanVersion,
    WatchlistEntry,
)
from aurum_core.operator.daily_planning.scenarios import build_scenario_assessments
from aurum_core.operator.daily_planning.snapshot import DailyPlan
from aurum_core.operator.daily_planning.summary import build_executive_summary
from aurum_core.operator.daily_planning.watchlist import (
    WatchlistEntryDraft,
    build_watchlist,
    build_watchlist_entry_drafts,
)
from aurum_core.operator.operator_intelligence.snapshot import OperatorSnapshot
from support.daily_planning_fixtures import NOW as NOW
from support.daily_planning_fixtures import PLAN_DATE as PLAN_DATE
from support.daily_planning_fixtures import (
    make_daily_planning_facts,
    make_macro_event,
    with_operator_facts,
)

D = Decimal

DEFAULT_PLAN_VERSION_ID = "dpv-briefing-fixture"
DEFAULT_PREVIOUS_PLAN_VERSION_ID = "dpv-briefing-fixture-previous"

__all__ = [
    "DEFAULT_PLAN_VERSION_ID",
    "DEFAULT_PREVIOUS_PLAN_VERSION_ID",
    "NOW",
    "PLAN_DATE",
    "D",
    "make_briefing",
    "make_briefing_inputs",
    "make_comparison",
    "make_daily_plan",
    "make_daily_planning_facts",
    "make_explanation",
    "make_macro_event",
    "make_watchlist_entry",
    "with_operator_facts",
]


def make_watchlist_entry(
    draft: WatchlistEntryDraft,
    *,
    daily_plan_version_id: str = DEFAULT_PLAN_VERSION_ID,
    created_at: datetime = NOW,
) -> WatchlistEntry:
    """The persisted row `generate_daily_plan` would have written for
    this draft -- every field copied straight across, exactly as that
    function does."""
    return WatchlistEntry(
        watchlist_entry_id=f"wle-{daily_plan_version_id}-{draft.opportunity_id}",
        daily_plan_version_id=daily_plan_version_id,
        opportunity_id=draft.opportunity_id,
        edge_id=draft.edge_id,
        asset=draft.asset,
        direction=draft.direction,
        priority_rank=draft.priority_rank,
        priority_level=draft.priority_level,
        readiness_level=draft.readiness_level,
        activation_conditions=draft.activation_conditions,
        trigger_zone=draft.trigger_zone,
        research_confidence=draft.research_confidence,
        validation_confidence=draft.validation_confidence,
        risk_status=draft.risk_status,
        time_sensitivity=draft.time_sensitivity,
        invalidation_conditions=draft.invalidation_conditions,
        created_at=created_at,
    )


def make_daily_plan(
    *,
    facts: DailyPlanningFacts | None = None,
    daily_plan_version_id: str = DEFAULT_PLAN_VERSION_ID,
    version: int = 7,
    status: str = "published",
    parameters_version: str = "v1",
    created_at: datetime = NOW,
    entries: tuple[WatchlistEntry, ...] | None = None,
) -> DailyPlan:
    """A complete `DailyPlan`, assembled exactly as `build_daily_plan`
    does but from hand-built facts -- no DB. `entries` defaults to the
    persisted rows the same facts would have produced; pass an explicit
    tuple to test a plan whose persisted watchlist deliberately differs
    from what a fresh recomputation would give (the drift
    `build_briefing_priority_opportunities` exists to respect)."""
    resolved_facts = facts if facts is not None else make_daily_planning_facts()
    drafts = build_watchlist_entry_drafts(resolved_facts)
    resolved_entries = (
        entries
        if entries is not None
        else tuple(
            make_watchlist_entry(
                draft,
                daily_plan_version_id=daily_plan_version_id,
                created_at=created_at,
            )
            for draft in drafts
        )
    )
    risk_outlook = build_risk_outlook(resolved_facts)
    macro_agenda = build_macro_agenda(resolved_facts)
    executive_summary = build_executive_summary(
        resolved_facts, drafts=drafts, risk_outlook=risk_outlook
    )
    return DailyPlan(
        daily_plan_version=DailyPlanVersion(
            daily_plan_version_id=daily_plan_version_id,
            version=version,
            status=status,  # type: ignore[arg-type]
            parameters_version=parameters_version,
            plan_date=resolved_facts.plan_date,
            market_outlook=executive_summary.market_outlook,
            overall_readiness=executive_summary.overall_readiness,
            primary_focus=executive_summary.todays_focus,
            expected_volatility=executive_summary.expected_volatility,
            research_confidence=executive_summary.research_confidence,
            validation_confidence=executive_summary.validation_confidence,
            portfolio_readiness=executive_summary.portfolio_readiness,
            created_at=created_at,
        ),
        watchlist=build_watchlist(resolved_entries),
        scenarios=build_scenario_assessments(resolved_facts),
        macro_agenda=macro_agenda,
        risk_outlook=risk_outlook,
        portfolio_summary=build_portfolio_summary(resolved_facts),
        checklist=build_operator_checklist(
            resolved_facts,
            drafts=drafts,
            macro_agenda=macro_agenda,
            risk_outlook=risk_outlook,
        ),
        executive_summary=executive_summary,
    )


def make_comparison(
    *,
    new_daily_plan_version_id: str = DEFAULT_PLAN_VERSION_ID,
    previous_daily_plan_version_id: str | None = DEFAULT_PREVIOUS_PLAN_VERSION_ID,
    added_opportunities: tuple[str, ...] = ("opp-added",),
    removed_opportunities: tuple[str, ...] = ("opp-removed",),
    priority_changes: tuple[WatchlistPriorityDelta, ...] | None = None,
    research_confidence_changed: bool = True,
    validation_confidence_changed: bool = False,
    readiness_changed: bool = True,
    portfolio_readiness_changed: bool = False,
    macro_outlook_changed: bool = True,
    narrative: str = "1 opportunity(ies) added: opp-added.",
) -> DailyPlanComparison:
    return DailyPlanComparison(
        previous_daily_plan_version_id=previous_daily_plan_version_id,
        new_daily_plan_version_id=new_daily_plan_version_id,
        added_opportunities=added_opportunities,
        removed_opportunities=removed_opportunities,
        priority_changes=(
            priority_changes
            if priority_changes is not None
            else (
                WatchlistPriorityDelta(
                    opportunity_id="opp-moved",
                    previous_priority_level="medium",
                    previous_priority_rank=3,
                    new_priority_level="high",
                    new_priority_rank=1,
                ),
            )
        ),
        research_confidence_changed=research_confidence_changed,
        validation_confidence_changed=validation_confidence_changed,
        readiness_changed=readiness_changed,
        portfolio_readiness_changed=portfolio_readiness_changed,
        macro_outlook_changed=macro_outlook_changed,
        narrative=narrative,
    )


def make_explanation(
    *,
    target_type: str = "daily_plan",
    target_id: str = DEFAULT_PLAN_VERSION_ID,
    why: str = "Overall readiness ready: 1 watchlist entry.",
    why_not: str | None = None,
    what_changed_from_yesterday: str = "1 opportunity(ies) added: opp-added.",
    what_evidence_changed: str = "3 evidence reference(s) recorded.",
    what_to_monitor_first: str | None = "opp-1 (critical, rank #1)",
    what_would_invalidate: str = "This plan would be invalidated if ...",
    evidence_ids: tuple[str, ...] = ("dpe-1", "dpe-2", "dpe-3"),
) -> DailyPlanningExplanation:
    return DailyPlanningExplanation(
        target_type=target_type,
        target_id=target_id,
        why=why,
        why_not=why_not,
        what_changed_from_yesterday=what_changed_from_yesterday,
        what_evidence_changed=what_evidence_changed,
        what_to_monitor_first=what_to_monitor_first,
        what_would_invalidate=what_would_invalidate,
        evidence_ids=evidence_ids,
    )


def make_briefing_inputs(
    *,
    plan: DailyPlan | None = None,
    comparison: DailyPlanComparison | None = None,
    explanation: DailyPlanningExplanation | None = None,
    operator_snapshot: OperatorSnapshot | None = None,
) -> BriefingInputs:
    return BriefingInputs(
        plan=plan if plan is not None else make_daily_plan(),
        comparison=comparison if comparison is not None else make_comparison(),
        explanation=explanation if explanation is not None else make_explanation(),
        operator_snapshot=operator_snapshot,
    )


def make_briefing(
    *,
    inputs: BriefingInputs | None = None,
    generated_at: datetime = NOW,
    renderer_version: str = RENDERER_VERSION,
    briefing_id: str | None = None,
) -> DailyBriefing:
    return build_daily_briefing(
        inputs if inputs is not None else make_briefing_inputs(),
        generated_at=generated_at,
        renderer_version=renderer_version,
        briefing_id=briefing_id,
    )
