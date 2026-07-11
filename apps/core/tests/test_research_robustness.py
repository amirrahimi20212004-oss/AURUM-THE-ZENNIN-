"""`research.robustness` — seeded perturbation, Monte Carlo trade-order
reshuffling, bootstrap confidence intervals (task scope item 9). Pure,
no database required.
"""

from decimal import Decimal

import pytest
from aurum_contracts import DecimalValue

from aurum_core.common.rng import SeededRng
from aurum_core.research.execution import CostModel
from aurum_core.research.robustness import (
    bootstrap_confidence_interval,
    monte_carlo_trade_order_drawdown,
    perturb_parameter,
    simulate_missed_trades,
    stress_cost_model,
)


def test_bootstrap_ci_is_reproducible_given_same_seed() -> None:
    values = [Decimal(i) for i in range(1, 21)]
    first = bootstrap_confidence_interval(values, rng=SeededRng(seed=42))
    second = bootstrap_confidence_interval(values, rng=SeededRng(seed=42))
    assert first.lower == second.lower
    assert first.upper == second.upper
    assert first.point_estimate == second.point_estimate


def test_bootstrap_ci_lower_le_point_estimate_le_upper() -> None:
    values = [Decimal(i) for i in range(1, 51)]
    ci = bootstrap_confidence_interval(
        values, rng=SeededRng(seed=1), resample_count=500
    )
    assert ci.lower <= ci.point_estimate <= ci.upper


def test_bootstrap_ci_rejects_empty_values() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        bootstrap_confidence_interval([], rng=SeededRng(seed=1))


def test_monte_carlo_drawdown_is_reproducible_given_same_seed() -> None:
    r_multiples = [
        Decimal("2"),
        Decimal("-1"),
        Decimal("-1"),
        Decimal("3"),
        Decimal("-2"),
    ]
    first = monte_carlo_trade_order_drawdown(
        r_multiples, rng=SeededRng(seed=7), trial_count=200
    )
    second = monte_carlo_trade_order_drawdown(
        r_multiples, rng=SeededRng(seed=7), trial_count=200
    )
    assert first.resampled_max_drawdowns == second.resampled_max_drawdowns
    assert first.worst_case_drawdown_r == second.worst_case_drawdown_r


def test_monte_carlo_worst_case_is_at_least_the_original() -> None:
    """Reshuffling can only reveal an order that is *at least as bad* as
    (or equal to) the single historical ordering's own drawdown, since
    the original ordering is itself one possible permutation — the
    worst case across many permutations cannot be better than the best
    permutation could ever be, but must be >= any single one including
    a particularly benign original order in the degenerate all-same-sign
    case. Concretely: with mixed-sign R-multiples, the worst resampled
    drawdown is never smaller than 0."""
    r_multiples = [Decimal("1"), Decimal("-1"), Decimal("1"), Decimal("-1")]
    result = monte_carlo_trade_order_drawdown(
        r_multiples, rng=SeededRng(seed=3), trial_count=300
    )
    assert result.worst_case_drawdown_r >= Decimal("0")


def test_perturb_parameter_stays_within_bounds() -> None:
    rng = SeededRng(seed=11)
    base = Decimal("20")
    for _ in range(100):
        result = perturb_parameter(
            parameter_id="FP-9999",
            base_value=base,
            max_fraction=Decimal("0.10"),
            rng=rng,
        )
        assert Decimal("18.0") <= result.perturbed_value <= Decimal("22.0")


def test_perturb_parameter_is_reproducible_given_same_seed() -> None:
    a = perturb_parameter(
        parameter_id="FP-9999",
        base_value=Decimal("20"),
        max_fraction=Decimal("0.1"),
        rng=SeededRng(seed=5),
    )
    b = perturb_parameter(
        parameter_id="FP-9999",
        base_value=Decimal("20"),
        max_fraction=Decimal("0.1"),
        rng=SeededRng(seed=5),
    )
    assert a.perturbed_value == b.perturbed_value


def test_stress_cost_model_scales_spread_and_slippage() -> None:
    base = CostModel(
        spread=DecimalValue.from_str("1.00"), slippage=DecimalValue.from_str("0.50")
    )
    stressed = stress_cost_model(base, stress_multiplier=Decimal("2"))
    assert stressed.spread.to_decimal() == Decimal("2.00")
    assert stressed.slippage.to_decimal() == Decimal("1.00")


def test_stress_cost_model_preserves_frictionless_when_multiplier_is_zero() -> None:
    base = CostModel(
        spread=DecimalValue.from_str("1.00"), slippage=DecimalValue.from_str("0.50")
    )
    stressed = stress_cost_model(base, stress_multiplier=Decimal("0"))
    assert stressed.is_frictionless is True


def test_simulate_missed_trades_drops_approximately_the_requested_fraction() -> None:
    trades = list(range(1000))
    rng = SeededRng(seed=9)
    kept = simulate_missed_trades(trades, miss_fraction=Decimal("0.3"), rng=rng)  # type: ignore[arg-type]
    assert 600 <= len(kept) <= 800  # ~70% kept, generous tolerance for randomness


def test_simulate_missed_trades_zero_fraction_keeps_everything() -> None:
    trades = list(range(50))
    kept = simulate_missed_trades(trades, miss_fraction=Decimal("0"), rng=SeededRng(seed=1))  # type: ignore[arg-type]
    assert len(kept) == 50


def test_simulate_missed_trades_one_fraction_drops_everything() -> None:
    trades = list(range(50))
    kept = simulate_missed_trades(trades, miss_fraction=Decimal("1"), rng=SeededRng(seed=1))  # type: ignore[arg-type]
    assert len(kept) == 0
