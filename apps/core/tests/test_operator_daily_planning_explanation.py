"""`operator.daily_planning.explanation` tests -- DB-dependent. Requires
a real Postgres with migrations applied.

**`DailyPlanVersion` is a global singleton** -- every chain/plan here is
built fresh, inline, within the one test function that checks it
immediately afterward.
"""

from datetime import UTC, datetime

import pytest

from aurum_core.operator.daily_planning.explanation import (
    KNOWN_DAILY_PLANNING_EXPLANATION_TARGET_TYPES,
    explain_daily_plan,
    explain_watchlist_entry,
)
from aurum_core.operator.daily_planning.generation import generate_daily_plan
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_known_explanation_target_types_registered() -> None:
    assert {
        "opportunity",
        "daily_plan",
    } == KNOWN_DAILY_PLANNING_EXPLANATION_TARGET_TYPES


def test_explanation_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- both
    per-opportunity and plan-level explanations, including the
    'different from yesterday' comparison reuse, all in one pass."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)
    first = generate_daily_plan(plan_date=at.date(), at=at)
    second = generate_daily_plan(plan_date=at.date(), at=at)
    version_id = second.daily_plan_version.daily_plan_version_id

    entry_explanation = explain_watchlist_entry(
        version_id, opportunity_id=chain["opportunity_id"]
    )
    assert entry_explanation.target_type == "opportunity"
    assert entry_explanation.target_id == chain["opportunity_id"]
    assert entry_explanation.why
    assert entry_explanation.what_would_invalidate
    assert (
        entry_explanation.what_changed_from_yesterday
        == "No priority change since the previous plan."
    )
    assert entry_explanation.what_to_monitor_first is None
    assert len(entry_explanation.evidence_ids) > 0

    with pytest.raises(LookupError):
        explain_watchlist_entry(version_id, opportunity_id="does-not-exist")

    plan_explanation = explain_daily_plan(version_id)
    assert plan_explanation.target_type == "daily_plan"
    assert plan_explanation.target_id == version_id
    assert plan_explanation.why
    assert plan_explanation.what_to_monitor_first is not None
    assert chain["opportunity_id"] in plan_explanation.what_to_monitor_first
    assert (
        plan_explanation.what_changed_from_yesterday
        == "No differences detected relative to the previous plan."
    )
    assert len(plan_explanation.evidence_ids) > 0

    assert first.daily_plan_version.daily_plan_version_id != version_id


def test_explanation_why_not_populated_when_priority_low() -> None:
    """A second, distinct fresh inline chain -- an unvalidated,
    unpublished opportunity is deprioritised, so `why_not` must be
    populated."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at, validate=False, publish=False)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    version_id = result.daily_plan_version.daily_plan_version_id

    explanation = explain_watchlist_entry(
        version_id, opportunity_id=chain["opportunity_id"]
    )
    assert explanation.why_not is not None


def test_explain_daily_plan_why_not_populated_since_allocation_set_never_published() -> (
    None
):
    """`build_real_governance_chain` never publishes the allocation set
    (only the decision) -- `portfolio_readiness` is therefore always
    `limited`, never `ready`, dragging `overall_readiness` to `limited`
    too via `_worse` -- so `why_not` must always be populated here, a
    third, distinct fresh inline chain confirms this reliably."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    assert result.daily_plan_version.overall_readiness == "limited"
    explanation = explain_daily_plan(result.daily_plan_version.daily_plan_version_id)
    assert explanation.why_not is not None
