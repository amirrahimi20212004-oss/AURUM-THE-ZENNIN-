"""`operator.daily_planning.comparison` tests -- DB-dependent. Requires
a real Postgres with migrations applied.

**`DailyPlanVersion` is a global singleton** -- every chain/plan pair
here is built fresh, inline, within the one test function that checks
it immediately afterward. `generate_daily_plan` itself never builds a
new governance chain (it only reads *current* state), so calling it
twice against the *same* chain, within one test function, cheaply
produces two consecutive, comparable plan versions without paying the
governance-chain cost twice.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.operator.daily_planning.comparison import compare_daily_plans
from aurum_core.operator.daily_planning.generation import generate_daily_plan
from aurum_core.operator.daily_planning.repository import (
    insert_daily_plan_version,
    insert_watchlist_entry,
)
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_compare_daily_plans_no_prior_plan() -> None:
    """`DailyPlanVersion.version` is a real, ever-growing global-singleton
    counter (`repository.py` Context) -- against the shared, persistent
    test database, `generate_daily_plan`'s own auto-assigned `version`
    can never genuinely be `1` (many prior versions already exist from
    other test runs). To reliably exercise the "no prior plan" branch,
    this test constructs a synthetic first plan directly via the
    low-level repository primitives with an explicit `version=1`, rather
    than relying on `generate_daily_plan`'s own real versioning."""
    at = datetime.now(UTC)
    version_id = f"synthetic-first-{uuid4().hex[:12]}"
    insert_daily_plan_version(
        daily_plan_version_id=version_id,
        version=1,
        parameters_version="v1",
        plan_date=at.date(),
        market_outlook="test outlook",
        overall_readiness="ready",
        primary_focus="test focus",
        expected_volatility="normal",
        research_confidence=Decimal("0.7"),
        validation_confidence=Decimal("0.8"),
        portfolio_readiness="ready",
        created_at=at,
    )
    opportunity_id = f"synthetic-opp-{uuid4().hex[:12]}"
    insert_watchlist_entry(
        watchlist_entry_id=f"synthetic-we-{uuid4().hex[:12]}",
        daily_plan_version_id=version_id,
        opportunity_id=opportunity_id,
        edge_id="synthetic-edge",
        asset="unclassified",
        direction="unclassified",
        priority_rank=1,
        priority_level="high",
        readiness_level="ready",
        activation_conditions="conditions",
        trigger_zone=None,
        research_confidence=None,
        validation_confidence=None,
        risk_status="clear",
        time_sensitivity="none",
        invalidation_conditions="invalidation",
        created_at=at,
    )

    comparison = compare_daily_plans(version_id)
    assert comparison.previous_daily_plan_version_id is None
    assert comparison.added_opportunities == (opportunity_id,)
    assert comparison.removed_opportunities == ()
    assert comparison.priority_changes == ()
    assert "new" in comparison.narrative


def test_compare_daily_plans_identical_consecutive_plans_report_no_differences() -> (
    None
):
    """One fresh inline chain, reused (never rebuilt) for a second
    `generate_daily_plan` call -- since nothing in the underlying
    governance facts changed between the two calls, the comparison must
    report zero differences."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at)
    first = generate_daily_plan(plan_date=at.date(), at=at)
    second = generate_daily_plan(plan_date=at.date(), at=at)

    comparison = compare_daily_plans(second.daily_plan_version.daily_plan_version_id)
    assert (
        comparison.previous_daily_plan_version_id
        == first.daily_plan_version.daily_plan_version_id
    )
    assert comparison.added_opportunities == ()
    assert comparison.removed_opportunities == ()
    assert comparison.priority_changes == ()
    assert comparison.research_confidence_changed is False
    assert comparison.validation_confidence_changed is False
    assert comparison.readiness_changed is False
    assert comparison.portfolio_readiness_changed is False
    assert comparison.macro_outlook_changed is False
    assert (
        comparison.narrative == "No differences detected relative to the previous plan."
    )


def test_compare_daily_plans_detects_added_opportunity_across_regenerated_chains() -> (
    None
):
    """A second, distinct fresh inline chain-pair -- generating a plan
    against a smaller pool, then again after a second, independent chain
    adds a new opportunity to the currently-allocated pool, must report
    the new opportunity as added."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at, validate=False, publish=False)
    first = generate_daily_plan(plan_date=at.date(), at=at)

    second_chain = build_real_governance_chain(at=at, validate=False, publish=False)
    second = generate_daily_plan(plan_date=at.date(), at=at)

    comparison = compare_daily_plans(second.daily_plan_version.daily_plan_version_id)
    assert (
        comparison.previous_daily_plan_version_id
        == first.daily_plan_version.daily_plan_version_id
    )
    assert second_chain["opportunity_id"] in comparison.added_opportunities
