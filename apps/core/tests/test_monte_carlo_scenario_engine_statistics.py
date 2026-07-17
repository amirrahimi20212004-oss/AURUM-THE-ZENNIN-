"""`monte_carlo_scenario_engine.statistics` tests -- pure, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.monte_carlo_scenario_engine.statistics import (
    conditional_value_at_risk,
    drawdown_distribution,
    max_drawdown,
    mean,
    median,
    percentile,
    stdev,
    value_at_risk,
)


def _decimals(values: list[int | str]) -> tuple[Decimal, ...]:
    return tuple(Decimal(str(v)) for v in values)


def test_mean_known_value() -> None:
    assert mean(_decimals([1, 2, 3, 4, 5])) == Decimal("3")


def test_mean_rejects_empty_series() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        mean(())


def test_median_odd_length() -> None:
    assert median(_decimals([5, 1, 3])) == Decimal("3")


def test_median_even_length() -> None:
    assert median(_decimals([1, 2, 3, 4])) == Decimal("2.5")


def test_median_rejects_empty_series() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        median(())


def test_stdev_known_value() -> None:
    assert stdev(_decimals([1, 2, 3, 4, 5])) == Decimal("2.5").sqrt()


def test_stdev_rejects_fewer_than_two_points() -> None:
    with pytest.raises(ValueError, match="at least 2 points"):
        stdev(_decimals([1]))


def test_percentile_min_median_max() -> None:
    series = _decimals([1, 2, 3, 4, 5])
    assert percentile(series, Decimal("0")) == Decimal("1")
    assert percentile(series, Decimal("0.5")) == Decimal("3")
    assert percentile(series, Decimal("1")) == Decimal("5")


def test_percentile_interpolates_between_ranks() -> None:
    series = _decimals([10, 20, 30, 40])
    # index = 0.25 * 3 = 0.75 -> between ordered[0]=10 and ordered[1]=20
    assert percentile(series, Decimal("0.25")) == Decimal("17.5")


def test_percentile_single_value_series() -> None:
    assert percentile(_decimals([42]), Decimal("0.5")) == Decimal("42")


def test_percentile_rejects_out_of_range_p() -> None:
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        percentile(_decimals([1, 2, 3]), Decimal("1.5"))
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        percentile(_decimals([1, 2, 3]), Decimal("-0.1"))


def test_percentile_rejects_empty_series() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        percentile((), Decimal("0.5"))


def test_drawdown_distribution_known_values() -> None:
    equity = _decimals([100, 110, 90, 95, 80, 120])
    assert drawdown_distribution(equity) == _decimals([0, 0, 20, 15, 30, 0])


def test_drawdown_distribution_rejects_empty_curve() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        drawdown_distribution(())


def test_max_drawdown_known_value() -> None:
    equity = _decimals([100, 110, 90, 95, 80, 120])
    assert max_drawdown(equity) == Decimal("30")


def test_max_drawdown_zero_for_monotonically_increasing_curve() -> None:
    equity = _decimals([100, 110, 120, 130])
    assert max_drawdown(equity) == Decimal("0")


def test_value_at_risk_known_value() -> None:
    outcomes = _decimals(list(range(1, 101)))  # 1..100
    # (1 - 0.95) = 0.05 percentile: index = 0.05 * 99 = 4.95
    # ordered[4]=5, ordered[5]=6, interpolated = 5 + 0.95*(6-5) = 5.95
    assert value_at_risk(outcomes, confidence_level=Decimal("0.95")) == Decimal("5.95")


def test_value_at_risk_rejects_out_of_range_confidence_level() -> None:
    outcomes = _decimals([1, 2, 3])
    with pytest.raises(ValueError, match=r"\(0, 1\)"):
        value_at_risk(outcomes, confidence_level=Decimal("1"))
    with pytest.raises(ValueError, match=r"\(0, 1\)"):
        value_at_risk(outcomes, confidence_level=Decimal("0"))


def test_conditional_value_at_risk_known_value() -> None:
    outcomes = _decimals(list(range(1, 101)))  # 1..100
    # VaR(0.95) = 5.95; tail = outcomes <= 5.95 = [1,2,3,4,5]; mean = 3
    assert conditional_value_at_risk(
        outcomes, confidence_level=Decimal("0.95")
    ) == Decimal("3")


def test_conditional_value_at_risk_is_never_better_than_value_at_risk() -> None:
    """CVaR (the average of the worst tail) must never be a better
    (higher) outcome than VaR (the tail's own boundary)."""
    outcomes = _decimals([10, 20, 30, 40, 50, 5, 1, 100])
    var = value_at_risk(outcomes, confidence_level=Decimal("0.8"))
    cvar = conditional_value_at_risk(outcomes, confidence_level=Decimal("0.8"))
    assert cvar <= var
