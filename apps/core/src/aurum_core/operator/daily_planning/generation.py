"""`generate_daily_plan` -- the sole creation entry point (`docs/71`
§5, ADR-0055). A single, atomic call -- mirrors
`capital_allocation.register_allocation_set`'s/`research.explainability
.generate_explanation`'s own identical single-entry-point shape: facts
are gathered once, every read model (priority assessments, watchlist
drafts, scenarios, macro agenda, risk outlook, portfolio summary,
executive summary) is computed from that one snapshot, then the
`DailyPlanVersion` row, every `WatchlistEntry` row, and every
`DailyPlanningEvidence` row are persisted together before returning --
`draft` (via `DailyPlanCreated`) and `generated` (via `DailyPlanGenerated`)
both complete within this one function, exactly like `AllocationSetRow`'s
own "inserted once, fully populated, immutable from the start" shape.
"""

from dataclasses import dataclass
from datetime import date, datetime

from aurum_core.common.identifiers import new_id
from aurum_core.operator.daily_planning import events, repository
from aurum_core.operator.daily_planning.facts import (
    DailyPlanningEvidenceInput,
    gather_daily_planning_facts,
)
from aurum_core.operator.daily_planning.read_models import (
    build_macro_agenda,
    build_risk_outlook,
)
from aurum_core.operator.daily_planning.summary import build_executive_summary
from aurum_core.operator.daily_planning.watchlist import build_watchlist_entry_drafts

_PARAMETERS_VERSION = "v1"


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanGenerationResult:
    daily_plan_version: repository.DailyPlanVersion
    watchlist_entries: tuple[repository.WatchlistEntry, ...]
    evidence: tuple[repository.DailyPlanningEvidence, ...]


def generate_daily_plan(
    *,
    plan_date: date,
    at: datetime,
    evidence: DailyPlanningEvidenceInput | None = None,
    daily_plan_version_id: str | None = None,
) -> DailyPlanGenerationResult:
    """`docs/71` §5. `plan_date` is the trading day this plan is *for*;
    `at` is when generation happened. Raises `ValueError` (via
    `require_utc`, inside `gather_daily_planning_facts`) for a naive
    `at`."""
    facts = gather_daily_planning_facts(
        as_of=at, plan_date=plan_date, evidence=evidence
    )

    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    executive_summary = build_executive_summary(
        facts, drafts=drafts, risk_outlook=risk_outlook
    )

    resolved_id = daily_plan_version_id or new_id()
    next_version = repository.get_latest_daily_plan_version_number() + 1

    repository.insert_daily_plan_version(
        daily_plan_version_id=resolved_id,
        version=next_version,
        parameters_version=_PARAMETERS_VERSION,
        plan_date=plan_date,
        market_outlook=executive_summary.market_outlook,
        overall_readiness=executive_summary.overall_readiness,
        primary_focus=executive_summary.todays_focus,
        expected_volatility=executive_summary.expected_volatility,
        research_confidence=executive_summary.research_confidence,
        validation_confidence=executive_summary.validation_confidence,
        portfolio_readiness=executive_summary.portfolio_readiness,
        created_at=at,
    )
    events.record_event(
        daily_plan_version_id=resolved_id,
        kind="DailyPlanCreated",
        payload={"plan_date": plan_date.isoformat()},
        recorded_at=at,
    )

    for draft in drafts:
        repository.insert_watchlist_entry(
            watchlist_entry_id=new_id(),
            daily_plan_version_id=resolved_id,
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
            created_at=at,
        )
        operator_facts = facts.operator_snapshot.facts
        ranking = operator_facts.opportunity_rankings.get(draft.opportunity_id)
        if ranking is not None:
            evidence_id = new_id()
            repository.insert_daily_planning_evidence(
                daily_planning_evidence_id=evidence_id,
                daily_plan_version_id=resolved_id,
                evidence_type="opportunity_ranking",
                reference_id=ranking.opportunity_ranking_id,
                claim=draft.activation_conditions,
                created_at=at,
            )
        validation = operator_facts.opportunity_validations.get(draft.opportunity_id)
        if validation is not None:
            evidence_id = new_id()
            repository.insert_daily_planning_evidence(
                daily_planning_evidence_id=evidence_id,
                daily_plan_version_id=resolved_id,
                evidence_type="validation_study",
                reference_id=validation.validation_study_id,
                claim=draft.invalidation_conditions,
                created_at=at,
            )

    operator_facts = facts.operator_snapshot.facts
    if operator_facts.risk_review is not None:
        repository.insert_daily_planning_evidence(
            daily_planning_evidence_id=new_id(),
            daily_plan_version_id=resolved_id,
            evidence_type="risk_review",
            reference_id=operator_facts.risk_review.risk_review_id,
            claim="Supports the plan's own risk outlook.",
            created_at=at,
        )
    if operator_facts.decision is not None:
        repository.insert_daily_planning_evidence(
            daily_planning_evidence_id=new_id(),
            daily_plan_version_id=resolved_id,
            evidence_type="decision",
            reference_id=operator_facts.decision.decision_id,
            claim="Supports the plan's own decision-publication status.",
            created_at=at,
        )
    for macro_event in macro_agenda.events:
        repository.insert_daily_planning_evidence(
            daily_planning_evidence_id=new_id(),
            daily_plan_version_id=resolved_id,
            evidence_type="macro_event",
            reference_id=macro_event.macro_event_id,
            claim="Supports the plan's own macro agenda.",
            created_at=at,
        )

    events.record_event(
        daily_plan_version_id=resolved_id,
        kind="DailyPlanGenerated",
        payload={"watchlist_entry_count": len(drafts)},
        recorded_at=at,
    )

    return DailyPlanGenerationResult(
        daily_plan_version=repository.assemble_daily_plan_version(resolved_id),
        watchlist_entries=repository.list_watchlist_entries_for_plan(resolved_id),
        evidence=repository.list_evidence_for_plan(resolved_id),
    )
