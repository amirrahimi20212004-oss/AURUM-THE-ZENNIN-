"""`operator.daily_planning.snapshot` tests -- DB-dependent. Requires a
real Postgres with migrations applied.

**`DailyPlanVersion` is a global singleton** -- every chain/plan here is
built fresh, inline, within the one test function that checks it
immediately afterward.
"""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.generation import generate_daily_plan
from aurum_core.operator.daily_planning.snapshot import (
    build_current_daily_plan,
    build_daily_plan,
)
from support.daily_planning_fixtures import make_macro_event
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_build_daily_plan_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- the full
    aggregate bundle (watchlist, scenarios, macro agenda, risk outlook,
    portfolio summary, checklist, executive summary) is internally
    consistent, and `build_current_daily_plan` finds the same plan."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    version_id = result.daily_plan_version.daily_plan_version_id

    macro_event = make_macro_event(scheduled_at=at + timedelta(hours=1))
    evidence = DailyPlanningEvidenceInput(macro_events=(macro_event,))

    plan = build_daily_plan(version_id, at=at, evidence=evidence)
    assert plan.daily_plan_version.daily_plan_version_id == version_id
    assert plan.watchlist.total_count == 1
    assert plan.watchlist.entries[0].opportunity_id == chain["opportunity_id"]
    assert len(plan.scenarios) == 5
    assert len(plan.macro_agenda.events) == 1
    assert plan.risk_outlook.review_exists is True
    assert plan.portfolio_summary.allocation_set_exists is True
    assert (
        plan.executive_summary.overall_readiness
        == plan.daily_plan_version.overall_readiness
    )

    current = build_current_daily_plan(at=at, evidence=evidence)
    assert current is not None
    assert current.daily_plan_version.daily_plan_version_id == version_id

    with pytest.raises(LookupError):
        build_daily_plan("does-not-exist", at=at)


def test_build_daily_plan_watchlist_reflects_persisted_data_not_live_recompute() -> (
    None
):
    """A second, distinct fresh inline chain -- the watchlist returned
    by `build_daily_plan` must be the *real, persisted* entries, not a
    freshly-recomputed draft (even when called with different evidence
    than the plan was originally generated with)."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at, validate=False, publish=False)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    version_id = result.daily_plan_version.daily_plan_version_id

    different_evidence = DailyPlanningEvidenceInput(
        opportunity_assets={"unrelated-id": "EUR/USD"}
    )
    plan = build_daily_plan(version_id, at=at, evidence=different_evidence)
    assert plan.watchlist.entries == result.watchlist_entries
