"""`discovery.metrics` tests. Pure functions -- no database required."""

from decimal import Decimal

from aurum_core.discovery.metrics import (
    compute_discovery_metrics,
    compute_expectancy,
    compute_martin_ratio,
    compute_max_drawdown,
    compute_profit_factor,
    compute_sharpe_ratio,
    compute_sortino_ratio,
    compute_stability_score,
    compute_ulcer_index,
    compute_win_rate,
)


def test_expectancy_on_empty_sequence_is_none() -> None:
    assert compute_expectancy([]) is None


def test_expectancy_is_mean_of_outcomes() -> None:
    assert compute_expectancy([Decimal("1"), Decimal("-1"), Decimal("2")]) == Decimal(
        "2"
    ) / Decimal("3")


def test_win_rate() -> None:
    outcomes = [Decimal("1"), Decimal("-1"), Decimal("0.5"), Decimal("-0.5")]
    assert compute_win_rate(outcomes) == Decimal("0.5")


def test_profit_factor_none_with_no_losses() -> None:
    assert compute_profit_factor([Decimal("1"), Decimal("2")]) is None


def test_profit_factor() -> None:
    outcomes = [Decimal("2"), Decimal("-1")]
    assert compute_profit_factor(outcomes) == Decimal("2")


def test_sharpe_ratio_none_below_two_samples() -> None:
    assert compute_sharpe_ratio([Decimal("1")]) is None


def test_sharpe_ratio_none_with_zero_variance() -> None:
    assert compute_sharpe_ratio([Decimal("1"), Decimal("1"), Decimal("1")]) is None


def test_sortino_ratio_none_below_two_downside_observations() -> None:
    assert compute_sortino_ratio([Decimal("1"), Decimal("-1")]) is None


def test_sortino_ratio_computed_with_enough_downside_observations() -> None:
    outcomes = [Decimal("1"), Decimal("-1"), Decimal("-2"), Decimal("2")]
    assert compute_sortino_ratio(outcomes) is not None


def test_max_drawdown_on_monotonic_gains_is_zero() -> None:
    outcomes = [Decimal("1"), Decimal("1"), Decimal("1")]
    assert compute_max_drawdown(outcomes) == Decimal("0")


def test_max_drawdown_measures_peak_to_trough() -> None:
    outcomes = [Decimal("2"), Decimal("-3"), Decimal("1")]
    # cumulative: 2, -1, 0 -- peak reaches 2, trough at -1 -> drawdown 3
    assert compute_max_drawdown(outcomes) == Decimal("3")


def test_ulcer_index_none_when_peak_never_exceeds_zero() -> None:
    outcomes = [Decimal("-1"), Decimal("-2")]
    assert compute_ulcer_index(outcomes) is None


def test_ulcer_index_and_martin_ratio_computed_together() -> None:
    outcomes = [Decimal("2"), Decimal("-1"), Decimal("3"), Decimal("-1")]
    ulcer = compute_ulcer_index(outcomes)
    martin = compute_martin_ratio(outcomes)
    expectancy = compute_expectancy(outcomes)
    assert ulcer is not None
    assert martin is not None
    assert expectancy is not None
    assert martin == expectancy / ulcer


def test_martin_ratio_none_when_ulcer_index_is_none() -> None:
    assert compute_martin_ratio([Decimal("-1"), Decimal("-2")]) is None


def test_stability_score_perfectly_stable_for_identical_halves() -> None:
    outcomes = [Decimal("1"), Decimal("1"), Decimal("1"), Decimal("1")]
    assert compute_stability_score(outcomes) == Decimal("1")


def test_stability_score_lower_for_diverging_halves() -> None:
    outcomes = [Decimal("1"), Decimal("1"), Decimal("-1"), Decimal("-1")]
    score = compute_stability_score(outcomes)
    assert score is not None
    assert score < Decimal("1")


def test_compute_discovery_metrics_assembles_every_field() -> None:
    outcomes = [Decimal("2"), Decimal("-1"), Decimal("3"), Decimal("-1"), Decimal("1")]
    metrics = compute_discovery_metrics(outcomes)
    assert metrics.sample_count == 5
    assert metrics.expectancy is not None
    assert metrics.win_rate is not None


def test_compute_discovery_metrics_on_empty_input_never_raises() -> None:
    metrics = compute_discovery_metrics([])
    assert metrics.sample_count == 0
    assert metrics.expectancy is None
    assert metrics.win_rate is None
    assert metrics.max_drawdown is None
