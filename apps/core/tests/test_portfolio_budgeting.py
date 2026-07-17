"""`portfolio.budgeting` tests -- pure functions, no database required.
"""

from decimal import Decimal

import pytest
from aurum_contracts import DecimalValue

from aurum_core.portfolio.budgeting import (
    apply_correlation_adjustment,
    assign_capital_budgets,
    compute_inverse_volatility_weights,
)


def test_single_strategy_gets_full_weight_with_volatility() -> None:
    weights = compute_inverse_volatility_weights({"strat-a": Decimal("1.5")})
    assert weights.weights == {"strat-a": Decimal(1)}
    assert weights.equal_weight_fallback_used_for == ()


def test_single_strategy_gets_full_weight_without_volatility() -> None:
    weights = compute_inverse_volatility_weights({"strat-a": None})
    assert weights.weights == {"strat-a": Decimal(1)}
    assert weights.equal_weight_fallback_used_for == ("strat-a",)


def test_inverse_volatility_weighting_favours_lower_volatility() -> None:
    weights = compute_inverse_volatility_weights(
        {"low-vol": Decimal("1"), "high-vol": Decimal("4")}
    )
    assert weights.weights["low-vol"] > weights.weights["high-vol"]
    total = sum(weights.weights.values())
    assert total == Decimal(1)


def test_zero_volatility_strategies_fall_back_to_equal_weight() -> None:
    weights = compute_inverse_volatility_weights({"a": Decimal("0"), "b": Decimal("2")})
    assert set(weights.equal_weight_fallback_used_for) == {"a"}
    total = sum(weights.weights.values())
    assert total == Decimal(1)


def test_all_strategies_lacking_volatility_split_equally() -> None:
    weights = compute_inverse_volatility_weights(
        {"a": None, "b": None, "c": Decimal("0")}
    )
    assert weights.weights == {
        "a": Decimal(1) / Decimal(3),
        "b": Decimal(1) / Decimal(3),
        "c": Decimal(1) / Decimal(3),
    }


def test_empty_volatility_map_rejected() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        compute_inverse_volatility_weights({})


def test_weights_must_sum_to_one() -> None:
    from aurum_core.portfolio.budgeting import AllocationWeights

    with pytest.raises(ValueError, match="sum to 1"):
        AllocationWeights(
            weights={"a": Decimal("0.5")}, equal_weight_fallback_used_for=()
        )


def test_correlation_adjustment_is_noop_for_single_strategy() -> None:
    weights = compute_inverse_volatility_weights({"only": Decimal("1")})
    adjusted = apply_correlation_adjustment(weights, correlations={})
    assert adjusted.weights == weights.weights


def test_correlation_adjustment_penalises_positively_correlated_pair() -> None:
    weights = compute_inverse_volatility_weights({"a": Decimal("1"), "b": Decimal("1")})
    correlations = {("a", "b"): Decimal("0.9")}
    adjusted = apply_correlation_adjustment(weights, correlations=correlations)
    # Both strategies are penalised identically (symmetric correlation),
    # so the resulting weights remain equal to each other and still sum
    # to 1 -- the penalty changes absolute weight, not the split, for a
    # symmetric two-strategy case.
    assert adjusted.weights["a"] == adjusted.weights["b"]
    assert sum(adjusted.weights.values()) == Decimal(1)


def test_correlation_adjustment_never_rewards_anticorrelation() -> None:
    weights = compute_inverse_volatility_weights({"a": Decimal("1"), "b": Decimal("1")})
    correlations = {("a", "b"): Decimal("-0.9")}
    adjusted = apply_correlation_adjustment(weights, correlations=correlations)
    # Anti-correlation is clamped to zero penalty -- weights are
    # unchanged, not boosted.
    assert adjusted.weights["a"] == weights.weights["a"]
    assert adjusted.weights["b"] == weights.weights["b"]


def test_correlation_adjustment_falls_back_when_fully_penalised() -> None:
    weights = compute_inverse_volatility_weights({"a": Decimal("1"), "b": Decimal("1")})
    correlations = {("a", "b"): Decimal("1")}
    adjusted = apply_correlation_adjustment(weights, correlations=correlations)
    assert adjusted.weights == weights.weights


def test_assign_capital_budgets_scales_by_total_allocatable_fraction() -> None:
    weights = compute_inverse_volatility_weights({"only": Decimal("1")})
    budgets = assign_capital_budgets(
        weights, total_allocatable_risk_fraction=DecimalValue.from_str("0.0025")
    )
    assert budgets["only"].to_decimal() == Decimal("0.0025")


def test_assign_capital_budgets_splits_across_strategies() -> None:
    weights = compute_inverse_volatility_weights({"a": Decimal("1"), "b": Decimal("1")})
    budgets = assign_capital_budgets(
        weights, total_allocatable_risk_fraction=DecimalValue.from_str("0.0025")
    )
    assert budgets["a"].to_decimal() + budgets["b"].to_decimal() == Decimal("0.0025")
    assert budgets["a"].to_decimal() == budgets["b"].to_decimal()
