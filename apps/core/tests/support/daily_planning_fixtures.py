"""Shared `DailyPlanningFacts`/`MacroEvent` constructors for
`operator.daily_planning` pure unit tests -- no DB round-trip needed,
since `DailyPlanningFacts` wraps an `OperatorSnapshot` that can be built
entirely from hand-built `OperatorFacts` via the identical *pure*
compute functions `operator_intelligence` itself exposes
(`build_daily_operator_plan`/`build_operator_digest`/
`build_operator_state`). Reuses `tests.support
.operator_intelligence_fixtures`'s own builders directly rather than
duplicating them -- mirrors that file's own reuse-first precedent one
layer up.

For genuinely DB-dependent tests, reuse
`tests.support.operator_intelligence_fixtures.build_real_governance_chain`
directly -- `daily_planning`'s own `gather_daily_planning_facts` reads
through the identical `capital_allocation`/`risk_governance`/
`decision_authorization`/`opportunity_ranking`/`edge_lifecycle`/
`validation_science` tables that helper already populates, so no new
DB-fixture chain-builder is needed here.
"""

from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from aurum_core.operator.daily_planning.facts import (
    DailyPlanningEvidenceInput,
    DailyPlanningFacts,
    MacroEvent,
)
from aurum_core.operator.operator_intelligence.facts import OperatorFacts
from aurum_core.operator.operator_intelligence.plan import build_daily_operator_plan
from aurum_core.operator.operator_intelligence.snapshot import OperatorSnapshot
from aurum_core.operator.operator_intelligence.state import build_operator_state
from aurum_core.operator.operator_intelligence.summary import build_operator_digest
from support.operator_intelligence_fixtures import NOW as NOW
from support.operator_intelligence_fixtures import (
    make_empty_facts,
    make_full_facts,
)

D = Decimal
PLAN_DATE = NOW.date()


def snapshot_from_facts(
    facts: OperatorFacts, *, as_of: datetime = NOW
) -> OperatorSnapshot:
    """Builds a full `OperatorSnapshot` purely from hand-built
    `OperatorFacts`, using the identical pure compute functions
    `operator_intelligence.build_operator_snapshot` itself calls -- no
    DB round-trip."""
    plan = build_daily_operator_plan(facts)
    digest = build_operator_digest(facts, plan=plan)
    state = build_operator_state(facts, plan=plan, digest=digest)
    return OperatorSnapshot(
        as_of=as_of,
        facts=facts,
        readiness=plan.readiness,
        plan=plan,
        digest=digest,
        state=state,
    )


def make_macro_event(
    *,
    macro_event_id: str = "macro-1",
    event_type: str = "central_bank_event",
    description: str = "test macro event",
    scheduled_at: datetime | None = None,
    importance: str = "high",
    relevant_assets: tuple[str, ...] = ("XAU/USD",),
    expected_impact: str = "test expected impact",
    historical_context: str | None = None,
    supporting_evidence: str | None = None,
) -> MacroEvent:
    return MacroEvent(
        macro_event_id=macro_event_id,
        event_type=event_type,
        description=description,
        scheduled_at=scheduled_at if scheduled_at is not None else NOW,
        importance=importance,
        relevant_assets=relevant_assets,
        expected_impact=expected_impact,
        historical_context=historical_context,
        supporting_evidence=supporting_evidence,
    )


def make_daily_planning_facts(
    *,
    empty: bool = False,
    as_of: datetime = NOW,
    plan_date: date = PLAN_DATE,
    evidence: DailyPlanningEvidenceInput | None = None,
    validation_outcome: str = "validated",
    risk_outcome: str = "approved",
    decision_status: str = "published",
    decision_outcome: str = "approved",
    allocation_status: str = "published",
    include_ranking: bool = True,
    include_validation: bool = True,
    include_second_opportunity: bool = False,
) -> DailyPlanningFacts:
    """One published allocation, fully governed, by default -- mirrors
    `operator_intelligence_fixtures.make_full_facts`'s own shape and
    parameter set exactly, wrapped one layer up into
    `DailyPlanningFacts`."""
    operator_facts = (
        make_empty_facts()
        if empty
        else make_full_facts(
            validation_outcome=validation_outcome,
            risk_outcome=risk_outcome,
            decision_status=decision_status,
            decision_outcome=decision_outcome,
            allocation_status=allocation_status,
            include_ranking=include_ranking,
            include_validation=include_validation,
            include_second_opportunity=include_second_opportunity,
        )
    )
    snapshot = snapshot_from_facts(operator_facts, as_of=as_of)
    resolved_evidence = (
        evidence if evidence is not None else DailyPlanningEvidenceInput()
    )
    return DailyPlanningFacts(
        as_of=as_of,
        plan_date=plan_date,
        operator_snapshot=snapshot,
        evidence=resolved_evidence,
    )


def with_operator_facts(
    daily_planning_facts: DailyPlanningFacts, **operator_facts_overrides: Any
) -> DailyPlanningFacts:
    """Rebuilds `daily_planning_facts` with `dataclasses.replace(...)`
    applied to its own underlying `OperatorFacts` -- then re-derives the
    whole `OperatorSnapshot` (readiness/plan/digest/state) fresh from
    that, exactly as `snapshot_from_facts` does, so every derived field
    stays consistent with the override, never stale. Lets a test
    concisely override e.g. `edge_health={...}` without hand-assembling
    a full `OperatorFacts`/`OperatorSnapshot` from scratch."""
    base_facts = daily_planning_facts.operator_snapshot.facts
    new_facts = replace(base_facts, **operator_facts_overrides)
    new_snapshot = snapshot_from_facts(new_facts, as_of=daily_planning_facts.as_of)
    return replace(daily_planning_facts, operator_snapshot=new_snapshot)
