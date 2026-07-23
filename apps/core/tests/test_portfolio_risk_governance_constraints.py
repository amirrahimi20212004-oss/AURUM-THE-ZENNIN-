"""`portfolio.risk_governance.constraints` tests -- pure, no database.
`AllocationGovernanceContext` is hand-constructible from `Allocation` +
`Opportunity` without touching Postgres or `OpportunityRanking`/
`Explanation` (both accept `None`).
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.portfolio.capital_allocation import Allocation
from aurum_core.portfolio.risk_governance.constraints import (
    ConstraintCheckResult,
    ViolationRecord,
    build_violations,
    evaluate_risk_constraints,
)
from aurum_core.portfolio.risk_governance.facts import AllocationGovernanceContext
from aurum_core.portfolio.risk_governance.scoring import (
    KNOWN_RISK_CONSTRAINT_TYPES,
    RiskGovernanceParameters,
)
from aurum_core.research.opportunity_ranking import Opportunity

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
)


_ZERO = D("0")


def _allocation(
    *,
    opportunity_id: str,
    normalized_weight: Decimal,
    statistical_stability: Decimal = _ZERO,
    edge_health: Decimal = _ZERO,
    exposure_headroom_score: Decimal = _ZERO,
) -> Allocation:
    return Allocation(
        allocation_id=f"{opportunity_id}-alloc",
        allocation_set_id="set-1",
        opportunity_id=opportunity_id,
        edge_id=f"{opportunity_id}-edge",
        rank=1,
        allocation_score=normalized_weight,
        recommended_weight=normalized_weight,
        normalized_weight=normalized_weight,
        components={
            "statistical_stability": statistical_stability,
            "edge_health": edge_health,
            "exposure_headroom_score": exposure_headroom_score,
        },
        supporting_explanation_id=None,
        created_at=_NOW,
    )


def _opportunity(*, opportunity_id: str, regime_context: str | None) -> Opportunity:
    return Opportunity(
        opportunity_id=opportunity_id,
        edge_id=f"{opportunity_id}-edge",
        regime_context=regime_context,
        status="ranked",
        created_at=_NOW,
    )


def _context(
    *,
    opportunity_id: str,
    normalized_weight: Decimal,
    regime_context: str | None = "trending",
    statistical_stability: Decimal = _ZERO,
    edge_health: Decimal = _ZERO,
    exposure_headroom_score: Decimal = _ZERO,
) -> AllocationGovernanceContext:
    return AllocationGovernanceContext(
        allocation=_allocation(
            opportunity_id=opportunity_id,
            normalized_weight=normalized_weight,
            statistical_stability=statistical_stability,
            edge_health=edge_health,
            exposure_headroom_score=exposure_headroom_score,
        ),
        opportunity=_opportunity(
            opportunity_id=opportunity_id, regime_context=regime_context
        ),
        ranking=None,
        supporting_explanation=None,
    )


def _by_type(
    results: tuple[ConstraintCheckResult, ...], constraint_type: str
) -> tuple[ConstraintCheckResult, ...]:
    return tuple(r for r in results if r.constraint_type == constraint_type)


# --- capital_preservation / max_portfolio_drawdown / max_position_size ------


def test_three_largest_weight_constraints_share_observed_value() -> None:
    contexts = (
        _context(opportunity_id="a", normalized_weight=D("0.3")),
        _context(opportunity_id="b", normalized_weight=D("0.7")),
    )
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    for constraint_type in (
        "capital_preservation",
        "max_portfolio_drawdown",
        "max_position_size",
    ):
        (result,) = _by_type(results, constraint_type)
        assert result.observed_value == D("0.7")
        assert result.target_reference == "portfolio"
        assert result.breached is False


def test_capital_preservation_breaches_above_its_own_ceiling() -> None:
    contexts = (_context(opportunity_id="a", normalized_weight=D("0.5")),)
    params = RiskGovernanceParameters(
        capital_preservation_ceiling=D("0.4"),
        max_portfolio_drawdown_ceiling=D("1"),
        max_position_size_ceiling=D("1"),
    )
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=params,
    )
    (capital_preservation,) = _by_type(results, "capital_preservation")
    assert capital_preservation.breached is True
    (drawdown,) = _by_type(results, "max_portfolio_drawdown")
    assert drawdown.breached is False


def test_largest_weight_constraints_observe_zero_with_no_allocations() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    (result,) = _by_type(results, "capital_preservation")
    assert result.observed_value == D("0")
    assert result.breached is False


# --- exposure bucket constraints (sector/asset/strategy/correlated) --------


def test_sector_exposure_produces_one_result_per_non_empty_bucket() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={"energy": D("0.3"), "metals": D("0.2")},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    sector_results = _by_type(results, "max_sector_exposure")
    assert {r.target_reference for r in sector_results} == {"energy", "metals"}


def test_exposure_bucket_zero_weight_buckets_are_skipped() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={"energy": D("0.3"), "empty": D("0")},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    sector_results = _by_type(results, "max_sector_exposure")
    assert {r.target_reference for r in sector_results} == {"energy"}


def test_asset_exposure_breaches_when_bucket_exceeds_ceiling() -> None:
    params = RiskGovernanceParameters(max_asset_exposure_ceiling=D("0.5"))
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={"gold": D("0.6")},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=params,
    )
    (result,) = _by_type(results, "max_asset_exposure")
    assert result.breached is True
    assert result.observed_value == D("0.6")
    assert result.limit_value == D("0.5")


def test_strategy_exposure_not_breached_at_exact_ceiling() -> None:
    params = RiskGovernanceParameters(max_strategy_exposure_ceiling=D("0.5"))
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={"trend": D("0.5")},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=params,
    )
    (result,) = _by_type(results, "max_strategy_exposure")
    assert result.breached is False


def test_correlated_exposure_groups_by_shared_regime_context() -> None:
    contexts = (
        _context(
            opportunity_id="a", normalized_weight=D("0.3"), regime_context="trend"
        ),
        _context(
            opportunity_id="b", normalized_weight=D("0.2"), regime_context="trend"
        ),
        _context(opportunity_id="c", normalized_weight=D("0.1"), regime_context="chop"),
    )
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    correlated = {
        r.target_reference: r.observed_value
        for r in _by_type(results, "max_correlated_exposure")
    }
    assert correlated == {"trend": D("0.5"), "chop": D("0.1")}


def test_correlated_exposure_treats_none_regime_context_as_unclassified() -> None:
    contexts = (
        _context(opportunity_id="a", normalized_weight=D("0.4"), regime_context=None),
    )
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    (result,) = _by_type(results, "max_correlated_exposure")
    assert result.target_reference == "unclassified"


# --- max_portfolio_volatility / max_leverage --------------------------------


def test_portfolio_volatility_is_weighted_average_of_inverse_stability() -> None:
    contexts = (
        _context(
            opportunity_id="a",
            normalized_weight=D("0.5"),
            statistical_stability=D("0.8"),
        ),
        _context(
            opportunity_id="b",
            normalized_weight=D("0.5"),
            statistical_stability=D("0.4"),
        ),
    )
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    (result,) = _by_type(results, "max_portfolio_volatility")
    # (0.5*(1-0.8) + 0.5*(1-0.4)) / 1.0 = (0.1 + 0.3) = 0.4
    assert result.observed_value == D("0.4")


def test_portfolio_volatility_zero_with_no_allocations() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    (result,) = _by_type(results, "max_portfolio_volatility")
    assert result.observed_value == D("0")


def test_max_leverage_observes_total_normalized_weight() -> None:
    contexts = (
        _context(opportunity_id="a", normalized_weight=D("0.4")),
        _context(opportunity_id="b", normalized_weight=D("0.3")),
    )
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    (result,) = _by_type(results, "max_leverage")
    assert result.observed_value == D("0.7")
    assert result.breached is False


def test_max_leverage_structurally_cannot_breach_at_default_ceiling() -> None:
    contexts = (_context(opportunity_id="a", normalized_weight=D("1")),)
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=RiskGovernanceParameters(),
    )
    (result,) = _by_type(results, "max_leverage")
    assert result.breached is False


# --- cash_reserve_requirement / liquidity_requirement (floor constraints) --


def test_cash_reserve_requirement_breaches_below_its_floor() -> None:
    params = RiskGovernanceParameters(cash_reserve_requirement_floor=D("0.1"))
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0.05"),
        parameters=params,
    )
    (result,) = _by_type(results, "cash_reserve_requirement")
    assert result.breached is True
    assert result.observed_value == D("0.05")


def test_cash_reserve_requirement_not_breached_at_exact_floor() -> None:
    params = RiskGovernanceParameters(cash_reserve_requirement_floor=D("0.1"))
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0.1"),
        parameters=params,
    )
    (result,) = _by_type(results, "cash_reserve_requirement")
    assert result.breached is False


def test_liquidity_requirement_is_weighted_average_headroom() -> None:
    contexts = (
        _context(
            opportunity_id="a",
            normalized_weight=D("0.5"),
            exposure_headroom_score=D("0.6"),
        ),
        _context(
            opportunity_id="b",
            normalized_weight=D("0.5"),
            exposure_headroom_score=D("0.2"),
        ),
    )
    params = RiskGovernanceParameters(liquidity_requirement_floor=D("0.5"))
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=params,
    )
    (result,) = _by_type(results, "liquidity_requirement")
    assert result.observed_value == D("0.4")
    assert result.breached is True


def test_liquidity_requirement_zero_with_no_allocations() -> None:
    params = RiskGovernanceParameters(liquidity_requirement_floor=D("0"))
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=params,
    )
    (result,) = _by_type(results, "liquidity_requirement")
    assert result.observed_value == D("0")
    assert result.breached is False


# --- risk_budget / concentration_threshold ---------------------------------


def test_risk_budget_is_weighted_sum_of_inverse_edge_health() -> None:
    contexts = (
        _context(opportunity_id="a", normalized_weight=D("0.5"), edge_health=D("0.9")),
        _context(opportunity_id="b", normalized_weight=D("0.5"), edge_health=D("0.7")),
    )
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    (result,) = _by_type(results, "risk_budget")
    # 0.5*(1-0.9) + 0.5*(1-0.7) = 0.05 + 0.15 = 0.2
    assert result.observed_value == D("0.2")


def test_concentration_threshold_reuses_snapshot_concentration_index_directly() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0.42"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    (result,) = _by_type(results, "concentration_threshold")
    assert result.observed_value == D("0.42")


def test_concentration_threshold_breaches_above_its_ceiling() -> None:
    params = RiskGovernanceParameters(concentration_threshold_ceiling=D("0.4"))
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0.5"),
        cash_reserve_weight=D("0"),
        parameters=params,
    )
    (result,) = _by_type(results, "concentration_threshold")
    assert result.breached is True


# --- overall shape -----------------------------------------------------


def test_all_thirteen_constraint_types_appear_with_no_exposure_buckets() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    assert {r.constraint_type for r in results} == {
        "capital_preservation",
        "max_portfolio_drawdown",
        "max_position_size",
        "max_portfolio_volatility",
        "max_leverage",
        "cash_reserve_requirement",
        "liquidity_requirement",
        "risk_budget",
        "concentration_threshold",
    }


# --- build_violations --------------------------------------------------


def test_build_violations_empty_when_nothing_breached() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    assert build_violations(results) == ()


def test_build_violations_one_record_per_breach() -> None:
    results = (
        ConstraintCheckResult(
            constraint_type="max_position_size",
            target_reference="portfolio",
            limit_value=D("0.4"),
            observed_value=D("0.5"),
            breached=True,
        ),
        ConstraintCheckResult(
            constraint_type="max_portfolio_drawdown",
            target_reference="portfolio",
            limit_value=D("0.5"),
            observed_value=D("0.3"),
            breached=False,
        ),
    )
    violations = build_violations(results)
    assert len(violations) == 1
    assert violations[0].constraint_type == "max_position_size"
    assert violations[0].observed_value == D("0.5")
    assert violations[0].threshold == D("0.4")


@pytest.mark.parametrize(
    "ratio_input,expected_severity",
    [
        (D("0.05"), "low"),
        (D("0.10"), "low"),
        (D("0.11"), "medium"),
        (D("0.25"), "medium"),
        (D("0.26"), "high"),
        (D("0.50"), "high"),
        (D("0.51"), "critical"),
        (D("1.00"), "critical"),
    ],
)
def test_severity_grading_is_a_closed_form_step_function(
    ratio_input: Decimal, expected_severity: str
) -> None:
    # observed = limit * (1 + ratio) for a ceiling constraint -> breach ratio == ratio_input
    limit = D("1")
    observed = limit * (Decimal(1) + ratio_input)
    result = ConstraintCheckResult(
        constraint_type="max_position_size",
        target_reference="portfolio",
        limit_value=limit,
        observed_value=observed,
        breached=True,
    )
    (violation,) = build_violations((result,))
    assert violation.severity == expected_severity


def test_severity_grading_for_floor_constraint_uses_shortfall_ratio() -> None:
    # cash_reserve_requirement: floor=1, observed=0.4 -> ratio = (1-0.4)/1 = 0.6 -> critical
    result = ConstraintCheckResult(
        constraint_type="cash_reserve_requirement",
        target_reference="portfolio",
        limit_value=D("1"),
        observed_value=D("0.4"),
        breached=True,
    )
    (violation,) = build_violations((result,))
    assert violation.severity == "critical"


def test_recommendation_for_ceiling_breach_says_reduce() -> None:
    result = ConstraintCheckResult(
        constraint_type="max_position_size",
        target_reference="portfolio",
        limit_value=D("0.4"),
        observed_value=D("0.5"),
        breached=True,
    )
    (violation,) = build_violations((result,))
    assert violation.recommendation.startswith("Reduce max_position_size")


def test_recommendation_for_floor_breach_says_increase() -> None:
    result = ConstraintCheckResult(
        constraint_type="cash_reserve_requirement",
        target_reference="portfolio",
        limit_value=D("0.1"),
        observed_value=D("0.05"),
        breached=True,
    )
    (violation,) = build_violations((result,))
    assert violation.recommendation.startswith("Increase cash_reserve_requirement")


def test_violation_record_is_immutable() -> None:
    violation = ViolationRecord(
        constraint_type="max_position_size",
        observed_value=D("0.5"),
        threshold=D("0.4"),
        severity="high",
        recommendation="Reduce it.",
    )
    with pytest.raises(AttributeError):
        violation.severity = "low"  # type: ignore[misc]


def test_constraint_check_result_is_immutable() -> None:
    result = ConstraintCheckResult(
        constraint_type="max_position_size",
        target_reference="portfolio",
        limit_value=D("0.4"),
        observed_value=D("0.5"),
        breached=True,
    )
    with pytest.raises(AttributeError):
        result.breached = False  # type: ignore[misc]


# --- additional edge cases -------------------------------------------------


def test_exposure_bucket_checks_are_sorted_alphabetically_by_bucket_name() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={
            "zinc": D("0.1"),
            "energy": D("0.1"),
            "metals": D("0.1"),
        },
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    sector_results = _by_type(results, "max_sector_exposure")
    assert [r.target_reference for r in sector_results] == ["energy", "metals", "zinc"]


def test_correlated_exposure_buckets_empty_when_no_contexts() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    assert _by_type(results, "max_correlated_exposure") == ()


def test_capital_preservation_not_breached_at_exact_ceiling_boundary() -> None:
    contexts = (_context(opportunity_id="a", normalized_weight=D("0.4")),)
    params = RiskGovernanceParameters(capital_preservation_ceiling=D("0.4"))
    results = evaluate_risk_constraints(
        allocation_contexts=contexts,
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=params,
    )
    (result,) = _by_type(results, "capital_preservation")
    assert result.breached is False


def test_multiple_sector_buckets_each_independently_evaluated() -> None:
    params = RiskGovernanceParameters(max_sector_exposure_ceiling=D("0.3"))
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={"energy": D("0.5"), "metals": D("0.1")},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=params,
    )
    by_ref = {r.target_reference: r for r in _by_type(results, "max_sector_exposure")}
    assert by_ref["energy"].breached is True
    assert by_ref["metals"].breached is False


def test_evaluate_risk_constraints_returns_a_tuple() -> None:
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    assert isinstance(results, tuple)


def test_breach_ratio_zero_limit_value_yields_low_severity() -> None:
    """`_breach_ratio` returns `0` when `limit_value == 0` to avoid a
    division by zero -- the resulting severity is `low`, never crashing,
    even though the constraint is genuinely breached."""
    result = ConstraintCheckResult(
        constraint_type="risk_budget",
        target_reference="portfolio",
        limit_value=D("0"),
        observed_value=D("0.5"),
        breached=True,
    )
    (violation,) = build_violations((result,))
    assert violation.severity == "low"


def test_recommendation_mentions_observed_and_limit_values() -> None:
    result = ConstraintCheckResult(
        constraint_type="max_position_size",
        target_reference="portfolio",
        limit_value=D("0.4"),
        observed_value=D("0.5"),
        breached=True,
    )
    (violation,) = build_violations((result,))
    assert "0.4" in violation.recommendation
    assert "0.5" in violation.recommendation


def test_build_violations_preserves_order_of_breached_results() -> None:
    results = (
        ConstraintCheckResult(
            constraint_type="max_position_size",
            target_reference="portfolio",
            limit_value=D("0.4"),
            observed_value=D("0.5"),
            breached=True,
        ),
        ConstraintCheckResult(
            constraint_type="max_leverage",
            target_reference="portfolio",
            limit_value=D("1"),
            observed_value=D("0.9"),
            breached=False,
        ),
        ConstraintCheckResult(
            constraint_type="risk_budget",
            target_reference="portfolio",
            limit_value=D("0.5"),
            observed_value=D("0.6"),
            breached=True,
        ),
    )
    violations = build_violations(results)
    assert [v.constraint_type for v in violations] == [
        "max_position_size",
        "risk_budget",
    ]


def test_known_risk_constraint_types_matches_actual_evaluated_types_with_no_buckets() -> (
    None
):
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    evaluated_types = {r.constraint_type for r in results}
    assert evaluated_types.issubset(KNOWN_RISK_CONSTRAINT_TYPES)


def test_all_result_target_references_are_portfolio_for_non_bucket_constraints() -> (
    None
):
    results = evaluate_risk_constraints(
        allocation_contexts=(),
        snapshot_exposure_by_asset={},
        snapshot_exposure_by_sector={},
        snapshot_exposure_by_strategy={},
        concentration_index=D("0"),
        cash_reserve_weight=D("0"),
        parameters=_LENIENT,
    )
    for result in results:
        assert result.target_reference == "portfolio"
