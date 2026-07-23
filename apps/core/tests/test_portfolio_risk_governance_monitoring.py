"""`portfolio.risk_governance.monitoring` tests. Requires a real
Postgres with migrations applied. `rank_opportunities()` is called
exactly once for this whole file (`[[aurum-test-isolation-pattern]]`).

Every query here is platform-wide (docs/67 §9 has no per-allocation-set
scoping for Monitoring, unlike `capital_allocation.monitoring`'s own
per-set design) -- against the shared, persistent, ever-growing test
database (`[[aurum-test-isolation-pattern]]`), so assertions are either
structural bounds (a rate lies in `[0, 1]`), exact mathematical
identities that hold regardless of accumulated history (approval rate
plus rejection rate is always exactly `1`), or before/after deltas
around a single known registration -- never a hardcoded absolute value.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import register_allocation_set
from aurum_core.portfolio.risk_governance import monitoring, repository
from aurum_core.portfolio.risk_governance.generation import register_risk_review
from aurum_core.portfolio.risk_governance.scoring import RiskGovernanceParameters
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal

_LENIENT = RiskGovernanceParameters(
    capital_preservation_ceiling=D("1"),
    max_portfolio_drawdown_ceiling=D("1"),
    max_position_size_ceiling=D("1"),
    max_sector_exposure_ceiling=D("1"),
    max_asset_exposure_ceiling=D("1"),
    max_strategy_exposure_ceiling=D("1"),
    max_correlated_exposure_ceiling=D("1"),
    max_portfolio_volatility_ceiling=D("1"),
    max_leverage_ceiling=D("1"),
    cash_reserve_requirement_floor=D("0"),
    liquidity_requirement_floor=D("0"),
    risk_budget_ceiling=D("1"),
    concentration_threshold_ceiling=D("1"),
    approval_score_floor=D("0"),
    rejection_score_floor=D("0"),
)

_STRICT_EXPOSURE = RiskGovernanceParameters(
    capital_preservation_ceiling=D("1"),
    max_portfolio_drawdown_ceiling=D("1"),
    max_position_size_ceiling=D("1"),
    max_sector_exposure_ceiling=D("0.50"),
    max_asset_exposure_ceiling=D("0.50"),
    max_strategy_exposure_ceiling=D("0.50"),
    max_correlated_exposure_ceiling=D("1"),
    max_portfolio_volatility_ceiling=D("1"),
    max_leverage_ceiling=D("1"),
    cash_reserve_requirement_floor=D("0"),
    liquidity_requirement_floor=D("0"),
    risk_budget_ceiling=D("1"),
    concentration_threshold_ceiling=D("1"),
    approval_score_floor=D("0"),
    rejection_score_floor=D("0"),
)


def _id(prefix: str = "mon-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_opportunity(i: int) -> str:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.5") + D(str(i % 7)) * D("0.05"),
        stability=D("0.5"),
        regime_consistency=D("0.6"),
        at=_NOW,
    )
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    return opportunity_id


_POOL_APPROVED_IDS = tuple(_new_opportunity(i) for i in range(4))
_POOL_WARNINGS_IDS = tuple(_new_opportunity(i) for i in range(8))
_SINGLE_ID = _new_opportunity(0)

rank_opportunities(at=_NOW)

_CYCLE_APPROVED = register_allocation_set(at=_NOW, opportunity_ids=_POOL_APPROVED_IDS)
_ALLOCATION_SET_APPROVED_ID = _CYCLE_APPROVED.allocation_set.allocation_set_id

_CYCLE_WARNINGS = register_allocation_set(
    at=_NOW, opportunity_ids=_POOL_WARNINGS_IDS, cash_reserve_weight=D("0.30")
)
_ALLOCATION_SET_WARNINGS_ID = _CYCLE_WARNINGS.allocation_set.allocation_set_id

_CYCLE_REJECTED = register_allocation_set(
    at=_NOW, opportunity_ids=(_SINGLE_ID,), cash_reserve_weight=D("0.20")
)
_ALLOCATION_SET_REJECTED_ID = _CYCLE_REJECTED.allocation_set.allocation_set_id


# --- compute_approval_rate / compute_rejection_rate ------------------------


def test_approval_and_rejection_rate_are_none_or_in_unit_interval() -> None:
    approval = monitoring.compute_approval_rate()
    rejection = monitoring.compute_rejection_rate()
    if approval is not None:
        assert D("0") <= approval <= D("1")
    if rejection is not None:
        assert D("0") <= rejection <= D("1")


def test_approval_rate_plus_rejection_rate_is_exactly_one() -> None:
    """Every rendered decision is exactly one of `approved`/
    `approved_with_warnings` (counted by approval rate) or `rejected`
    (counted by rejection rate) -- a mathematical identity that holds
    regardless of the shared database's own accumulated history."""
    register_risk_review(
        allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=_NOW, parameters=_LENIENT
    )
    approval = monitoring.compute_approval_rate()
    rejection = monitoring.compute_rejection_rate()
    assert approval is not None
    assert rejection is not None
    assert approval + rejection == D("1")


# --- list_most_violated_constraints ------------------------


def test_list_most_violated_constraints_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        monitoring.list_most_violated_constraints(0)


def test_list_most_violated_constraints_respects_limit() -> None:
    result = monitoring.list_most_violated_constraints(2)
    assert len(result) <= 2


def test_list_most_violated_constraints_includes_a_known_violated_type() -> None:
    register_risk_review(
        allocation_set_id=_ALLOCATION_SET_WARNINGS_ID,
        at=_NOW,
        parameters=_STRICT_EXPOSURE,
    )
    result = monitoring.list_most_violated_constraints(50)
    types = {c.constraint_type for c in result}
    assert "max_sector_exposure" in types


def test_list_most_violated_constraints_is_ordered_descending() -> None:
    result = monitoring.list_most_violated_constraints(50)
    counts = [c.violation_count for c in result]
    assert counts == sorted(counts, reverse=True)


# --- compute_average_governance_score / volatility / leverage --------------


def test_compute_average_governance_score_in_unit_interval_or_none() -> None:
    value = monitoring.compute_average_governance_score()
    if value is not None:
        assert D("0") <= value <= D("1")


def test_compute_average_portfolio_volatility_in_unit_interval_or_none() -> None:
    value = monitoring.compute_average_portfolio_volatility()
    if value is not None:
        assert D("0") <= value <= D("1")


def test_compute_average_leverage_in_unit_interval_or_none() -> None:
    """Structurally always `<= 1` -- no margin capability exists on this
    platform (ADR-0051 Context, scoring.py)."""
    value = monitoring.compute_average_leverage()
    if value is not None:
        assert D("0") <= value <= D("1")


# --- compute_constraint_distribution / compute_violation_distribution ------


def test_compute_constraint_distribution_grows_by_thirteen_after_registration() -> None:
    before = monitoring.compute_constraint_distribution()
    register_risk_review(
        allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=_NOW, parameters=_LENIENT
    )
    after = monitoring.compute_constraint_distribution()
    total_before = sum(before.values())
    total_after = sum(after.values())
    assert total_after == total_before + 13


def test_compute_violation_distribution_medium_count_grows_by_three() -> None:
    before = monitoring.compute_violation_distribution()
    register_risk_review(
        allocation_set_id=_ALLOCATION_SET_WARNINGS_ID,
        at=_NOW,
        parameters=_STRICT_EXPOSURE,
    )
    after = monitoring.compute_violation_distribution()
    assert after.get("medium", 0) == before.get("medium", 0) + 3


# --- compute_risk_trend ------------------------


def test_compute_risk_trend_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        monitoring.compute_risk_trend(0)


def test_compute_risk_trend_respects_limit() -> None:
    result = monitoring.compute_risk_trend(3)
    assert len(result) <= 3


def test_compute_risk_trend_is_chronological() -> None:
    result = monitoring.compute_risk_trend(20)
    timestamps = [p.created_at for p in result]
    assert timestamps == sorted(timestamps)


def test_compute_risk_trend_includes_the_most_recent_registration_last() -> None:
    """A far-future timestamp, not merely a fresh `datetime.now(UTC)` --
    `risk_reviews` is written to by several sibling test files
    (`migration.py`'s/`schema_grants.py`'s own raw-SQL fixtures, each
    stamped with their own real `datetime.now(UTC)`), and this test's
    own position in a full-suite run relative to theirs is not
    guaranteed. A multi-year offset is order-independent: no other test
    in this suite ever backdates or postdates a fixture that far
    (`[[aurum-test-isolation-pattern]]`)."""
    later = datetime.now(UTC) + timedelta(days=3650)
    fresh = register_risk_review(
        allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=later, parameters=_LENIENT
    )
    result = monitoring.compute_risk_trend(1)
    assert len(result) == 1
    assert result[0].risk_review_id == fresh.risk_review.risk_review_id


# --- compute_portfolio_health_trend ------------------------


def test_compute_portfolio_health_trend_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        monitoring.compute_portfolio_health_trend(0)


def test_compute_portfolio_health_trend_respects_limit() -> None:
    result = monitoring.compute_portfolio_health_trend(3)
    assert len(result) <= 3


def test_compute_portfolio_health_trend_scores_are_in_unit_interval() -> None:
    result = monitoring.compute_portfolio_health_trend(10)
    for point in result:
        assert D("0") <= point.health_score <= D("1")


# --- compute_review_count / compute_outcome_distribution --------------------


def test_compute_review_count_increases_by_one_after_registration() -> None:
    before = monitoring.compute_review_count()
    register_risk_review(
        allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=_NOW, parameters=_LENIENT
    )
    after = monitoring.compute_review_count()
    assert after == before + 1


def test_compute_review_count_matches_repository_list_all_length() -> None:
    assert monitoring.compute_review_count() == len(repository.list_all_risk_reviews())


def test_compute_outcome_distribution_rejected_count_grows_after_rejection() -> None:
    before = monitoring.compute_outcome_distribution()
    register_risk_review(allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW)
    after = monitoring.compute_outcome_distribution()
    assert after.get("rejected", 0) == before.get("rejected", 0) + 1


def test_compute_outcome_distribution_approved_count_grows_after_approval() -> None:
    before = monitoring.compute_outcome_distribution()
    register_risk_review(
        allocation_set_id=_ALLOCATION_SET_APPROVED_ID, at=_NOW, parameters=_LENIENT
    )
    after = monitoring.compute_outcome_distribution()
    assert after.get("approved", 0) == before.get("approved", 0) + 1
