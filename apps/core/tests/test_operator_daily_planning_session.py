"""`operator.daily_planning.session` tests -- DB-dependent. Requires a
real Postgres with migrations applied.

**`DailyPlanVersion` is a global singleton** -- every chain/plan here is
built fresh, inline, within the one test function that checks it
immediately afterward.
"""

from datetime import UTC, datetime

from aurum_core.operator.daily_planning.generation import generate_daily_plan
from aurum_core.operator.daily_planning.session import open_daily_planning_session
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_open_daily_planning_session_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- session
    identity, operator id threading, explanation population, and
    non-determinism of session id (but determinism of the underlying
    plan) across two calls, all in one pass."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    version_id = result.daily_plan_version.daily_plan_version_id

    session = open_daily_planning_session(version_id, at=at)
    assert session.session_id
    assert session.operator_id is None
    assert session.opened_at == at
    assert session.daily_plan.daily_plan_version.daily_plan_version_id == version_id
    assert set(session.watchlist_explanations.keys()) == {chain["opportunity_id"]}
    assert session.plan_explanation.target_id == version_id

    explicit = open_daily_planning_session(
        version_id, at=at, session_id="explicit-session-id"
    )
    assert explicit.session_id == "explicit-session-id"

    identified = open_daily_planning_session(
        version_id, at=at, operator_id="operator-42"
    )
    assert identified.operator_id == "operator-42"

    second = open_daily_planning_session(version_id, at=at)
    assert second.session_id != session.session_id
    assert (
        second.daily_plan.daily_plan_version.overall_readiness
        == session.daily_plan.daily_plan_version.overall_readiness
    )
