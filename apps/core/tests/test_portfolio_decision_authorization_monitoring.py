"""`portfolio.decision_authorization.monitoring` tests. Requires a real
Postgres with migrations applied. `rank_opportunities()` is called
exactly once for this whole file (`[[aurum-test-isolation-pattern]]`).

Every query here is platform-wide (docs/68 §10 has no per-allocation-set
scoping for Monitoring, unlike `capital_allocation.monitoring`'s own
per-set design) against the shared, persistent, ever-growing test
database (`[[aurum-test-isolation-pattern]]`), so assertions are either
structural bounds (a rate lies in `[0, 1]`, or the three named-outcome
rates never collectively exceed `1` -- they are *not* guaranteed to sum
to exactly `1`, since `test_portfolio_decision_authorization_migration
.py`'s own deliberate raw-SQL proof leaves at least one row with a
non-standard `outcome` value in the shared table, contributing to each
rate's own denominator but to none of the three numerators), exact
integer-count identities (`compute_outcome_distribution`'s own values
always sum to `compute_decision_count()` exactly, since `GROUP BY`
partitions every row exhaustively regardless of how many distinct
outcome values exist), or before/after deltas around a single known
registration -- never a hardcoded absolute value.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import register_allocation_set
from aurum_core.portfolio.decision_authorization import monitoring, repository
from aurum_core.portfolio.decision_authorization.generation import register_decision
from aurum_core.portfolio.decision_authorization.lifecycle_ops import publish_decision
from aurum_core.portfolio.decision_authorization.scoring import DecisionParameters
from aurum_core.portfolio.risk_governance import register_risk_review
from aurum_core.portfolio.risk_governance.scoring import RiskGovernanceParameters
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal

_LENIENT_RISK = RiskGovernanceParameters(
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

_LENIENT_DECISION = DecisionParameters(
    research_completeness_floor=D("0"),
    evidence_presence_floor=D("0"),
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


_POOL_APPROVABLE_IDS = tuple(_new_opportunity(i) for i in range(4))
_SINGLE_ID = _new_opportunity(0)

rank_opportunities(at=_NOW)

_CYCLE_REJECTED = register_allocation_set(
    at=_NOW, opportunity_ids=(_SINGLE_ID,), cash_reserve_weight=D("0.20")
)
_ALLOCATION_SET_REJECTED_ID = _CYCLE_REJECTED.allocation_set.allocation_set_id
_REVIEW_REJECTED = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_REJECTED_ID, at=_NOW
)
_RISK_REVIEW_REJECTED_ID = _REVIEW_REJECTED.risk_review.risk_review_id
assert _REVIEW_REJECTED.decision.outcome == "rejected"

_CYCLE_APPROVABLE = register_allocation_set(
    at=_NOW, opportunity_ids=_POOL_APPROVABLE_IDS
)
_ALLOCATION_SET_APPROVABLE_ID = _CYCLE_APPROVABLE.allocation_set.allocation_set_id
_REVIEW_APPROVABLE = register_risk_review(
    allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID, at=_NOW, parameters=_LENIENT_RISK
)
_RISK_REVIEW_APPROVABLE_ID = _REVIEW_APPROVABLE.risk_review.risk_review_id


# --- approval / conditional-approval / rejection rate ------------------------


def test_rates_are_none_or_in_unit_interval() -> None:
    approval = monitoring.compute_approval_rate()
    conditional = monitoring.compute_conditional_approval_rate()
    rejection = monitoring.compute_rejection_rate()
    if approval is not None:
        assert D("0") <= approval <= D("1")
    if conditional is not None:
        assert D("0") <= conditional <= D("1")
    if rejection is not None:
        assert D("0") <= rejection <= D("1")


def test_three_rates_never_exceed_one_combined() -> None:
    """The three named rates are *not* guaranteed to sum to exactly `1`
    against this shared, persistent database: `test_portfolio_decision
    _authorization_migration.py`'s own deliberate raw-SQL proof that no
    database-level `CHECK` constraint exists on `outcome` inserts at
    least one row with a non-standard outcome value, which counts
    toward each rate's own denominator (`total`) but toward none of the
    three numerators. The mathematically sound, still-meaningful
    invariant that survives this is an upper bound, not an equality --
    the three named outcomes can never *collectively* account for more
    than the whole (`[[aurum-test-isolation-pattern]]`)."""
    register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    approval = monitoring.compute_approval_rate()
    conditional = monitoring.compute_conditional_approval_rate()
    rejection = monitoring.compute_rejection_rate()
    assert approval is not None
    assert conditional is not None
    assert rejection is not None
    assert approval + conditional + rejection <= D("1")


def test_outcome_distribution_counts_exactly_partition_the_total() -> None:
    """The exact-integer counterpart to the rate-based test above --
    `approved + approved_with_conditions + rejected` must equal the
    total decision count exactly, with no rounding involved at all."""
    register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    distribution = monitoring.compute_outcome_distribution()
    assert sum(distribution.values()) == monitoring.compute_decision_count()


# --- compute_average_decision_score -------------------------------------------------


def test_compute_average_decision_score_in_unit_interval_or_none() -> None:
    value = monitoring.compute_average_decision_score()
    if value is not None:
        assert D("0") <= value <= D("1")


def test_compute_average_decision_score_none_before_any_decision() -> None:
    # Cannot assert None globally (shared DB), but can assert the
    # function never raises and is consistent with compute_decision_count.
    value = monitoring.compute_average_decision_score()
    count = monitoring.compute_decision_count()
    assert (value is None) == (count == 0)


# --- compute_decision_confidence_distribution -------------------------------------------------


def test_decision_confidence_distribution_buckets_are_known() -> None:
    distribution = monitoring.compute_decision_confidence_distribution()
    assert set(distribution).issubset({"low", "medium", "high"})


def test_decision_confidence_distribution_total_matches_decision_count() -> None:
    distribution = monitoring.compute_decision_confidence_distribution()
    assert sum(distribution.values()) == monitoring.compute_decision_count()


def test_decision_confidence_distribution_grows_by_one_after_registration() -> None:
    before = monitoring.compute_decision_confidence_distribution()
    register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    after = monitoring.compute_decision_confidence_distribution()
    assert sum(after.values()) == sum(before.values()) + 1


# --- compute_decision_trend -------------------------------------------------


def test_compute_decision_trend_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        monitoring.compute_decision_trend(0)


def test_compute_decision_trend_respects_limit() -> None:
    result = monitoring.compute_decision_trend(3)
    assert len(result) <= 3


def test_compute_decision_trend_is_chronological() -> None:
    result = monitoring.compute_decision_trend(20)
    timestamps = [p.created_at for p in result]
    assert timestamps == sorted(timestamps)


def test_compute_decision_trend_includes_the_most_recent_registration_last() -> None:
    """A far-future timestamp, order-independent regardless of sibling
    test-file execution order (`[[aurum-test-isolation-pattern]]`)."""
    later = datetime.now(UTC) + timedelta(days=3650)
    fresh = register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=later,
        parameters=_LENIENT_DECISION,
    ).decision
    result = monitoring.compute_decision_trend(1)
    assert len(result) == 1
    assert result[0].decision_id == fresh.decision_id


def test_decision_trend_scores_are_in_unit_interval() -> None:
    result = monitoring.compute_decision_trend(10)
    for point in result:
        assert D("0") <= point.overall_decision_score <= D("1")


# --- compute_portfolio_readiness -------------------------------------------------


def test_portfolio_readiness_in_unit_interval_or_none() -> None:
    value = monitoring.compute_portfolio_readiness()
    if value is not None:
        assert D("0") <= value <= D("1")


def test_portfolio_readiness_reflects_current_decision_not_rejected() -> None:
    register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    value = monitoring.compute_portfolio_readiness()
    assert value is not None
    assert value > D("0")


# --- compute_governance_completion -------------------------------------------------


def test_governance_completion_in_unit_interval_or_none() -> None:
    value = monitoring.compute_governance_completion()
    if value is not None:
        assert D("0") <= value <= D("1")


def test_governance_completion_none_iff_no_decisions() -> None:
    value = monitoring.compute_governance_completion()
    count = monitoring.compute_decision_count()
    assert (value is None) == (count == 0)


# --- compute_publication_history -------------------------------------------------


def test_compute_publication_history_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        monitoring.compute_publication_history(0)


def test_compute_publication_history_respects_limit() -> None:
    result = monitoring.compute_publication_history(2)
    assert len(result) <= 2


def test_compute_publication_history_grows_after_a_publish() -> None:
    fresh = register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    ).decision
    before = monitoring.compute_publication_history(100_000)
    publish_decision(decision_id=fresh.decision_id, at=_NOW)
    after = monitoring.compute_publication_history(100_000)
    assert len(after) == len(before) + 1
    assert any(p.decision_id == fresh.decision_id for p in after)


def test_compute_publication_history_is_chronological() -> None:
    result = monitoring.compute_publication_history(50)
    timestamps = [p.published_at for p in result]
    assert timestamps == sorted(timestamps)


# --- compute_decision_count / compute_outcome_distribution --------------------


def test_compute_decision_count_increases_by_one_after_registration() -> None:
    before = monitoring.compute_decision_count()
    register_decision(
        allocation_set_id=_ALLOCATION_SET_APPROVABLE_ID,
        risk_review_id=_RISK_REVIEW_APPROVABLE_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    after = monitoring.compute_decision_count()
    assert after == before + 1


def test_compute_decision_count_matches_repository_list_all_length() -> None:
    assert monitoring.compute_decision_count() == len(repository.list_all_decisions())


def test_compute_outcome_distribution_rejected_count_grows_after_rejection() -> None:
    before = monitoring.compute_outcome_distribution()
    register_decision(
        allocation_set_id=_ALLOCATION_SET_REJECTED_ID,
        risk_review_id=_RISK_REVIEW_REJECTED_ID,
        at=_NOW,
        parameters=_LENIENT_DECISION,
    )
    after = monitoring.compute_outcome_distribution()
    assert after.get("rejected", 0) == before.get("rejected", 0) + 1


def test_compute_outcome_distribution_total_matches_decision_count() -> None:
    distribution = monitoring.compute_outcome_distribution()
    assert sum(distribution.values()) == monitoring.compute_decision_count()
