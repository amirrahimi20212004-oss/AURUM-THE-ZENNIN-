"""`analytics.cointegration.statistics` tests -- pure, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.analytics.cointegration.statistics import (
    ALL_COINTEGRATION_METHODS,
    CointegrationParameters,
    ConfidenceInterval,
    OlsResult,
    PhillipsOuliarisTest,
    bootstrap_coefficient_confidence_interval,
    clean_paired_series,
    clean_single_series,
    critical_values_from_null,
    dickey_fuller_statistic,
    is_valid_cointegration_method,
    mean,
    ols_regression,
    p_value_from_null,
    simulate_null_distribution,
)
from aurum_core.common.rng import SeededRng

D = Decimal


def _d(values: list[int | float | str]) -> list[Decimal]:
    return [D(str(v)) for v in values]


# --- ALL_COINTEGRATION_METHODS / is_valid_cointegration_method --------------


def test_all_three_cointegration_methods_registered() -> None:
    assert {
        "engle_granger",
        "residual_stationarity",
        "phillips_ouliaris",
    } == ALL_COINTEGRATION_METHODS


def test_is_valid_cointegration_method() -> None:
    assert is_valid_cointegration_method("engle_granger")
    assert is_valid_cointegration_method("residual_stationarity")
    assert is_valid_cointegration_method("phillips_ouliaris")
    assert not is_valid_cointegration_method("pearson")
    assert not is_valid_cointegration_method("")


# --- mean --------------------------------------------------------------


def test_mean_basic() -> None:
    assert mean(_d([1, 2, 3])) == D(2)


def test_mean_single_value() -> None:
    assert mean([D(5)]) == D(5)


def test_mean_rejects_empty_series() -> None:
    with pytest.raises(ValueError, match="empty"):
        mean([])


# --- clean_paired_series -------------------------------------------------


def test_clean_paired_series_removes_none_pairs() -> None:
    a, b = clean_paired_series(
        [D(1), None, D(3), D(4), D(5)], [D(1), D(2), D(3), D(4), D(5)]
    )
    assert a == (D(1), D(3), D(4), D(5))
    assert b == (D(1), D(3), D(4), D(5))


def test_clean_paired_series_removes_none_from_either_side() -> None:
    a, b = clean_paired_series(
        [D(1), D(2), D(3), D(4), D(5)], [None, D(2), D(3), D(4), D(5)]
    )
    assert a == (D(2), D(3), D(4), D(5))
    assert b == (D(2), D(3), D(4), D(5))


def test_clean_paired_series_no_missing_values_passthrough() -> None:
    a, b = clean_paired_series(_d([1, 2, 3, 4]), _d([4, 5, 6, 7]))
    assert a == tuple(_d([1, 2, 3, 4]))
    assert b == tuple(_d([4, 5, 6, 7]))


def test_clean_paired_series_rejects_unequal_length_before_deletion() -> None:
    with pytest.raises(ValueError, match="equal length"):
        clean_paired_series([D(1), D(2)], [D(1), D(2), D(3)])


def test_clean_paired_series_rejects_fewer_than_four_remaining() -> None:
    with pytest.raises(ValueError, match="fewer than four"):
        clean_paired_series([D(1), D(2), D(3), None], [D(1), D(2), D(3), D(4)])


def test_clean_paired_series_rejects_all_missing() -> None:
    with pytest.raises(ValueError, match="fewer than four"):
        clean_paired_series([None, None, None, None], [None, None, None, None])


def test_clean_paired_series_rejects_empty_input() -> None:
    with pytest.raises(ValueError, match="fewer than four"):
        clean_paired_series([], [])


def test_clean_paired_series_preserves_order() -> None:
    a, b = clean_paired_series(
        [D(1), D(2), None, D(4), D(5)], [D(10), D(20), D(30), D(40), D(50)]
    )
    assert a == (D(1), D(2), D(4), D(5))
    assert b == (D(10), D(20), D(40), D(50))


def test_clean_paired_series_exactly_four_remaining_accepted() -> None:
    a, b = clean_paired_series(
        [D(1), D(2), D(3), D(4), None], [D(1), D(2), D(3), D(4), D(5)]
    )
    assert len(a) == 4
    assert len(b) == 4


# --- clean_single_series -------------------------------------------------


def test_clean_single_series_removes_none() -> None:
    result = clean_single_series([D(1), None, D(3), D(4), D(5)])
    assert result == (D(1), D(3), D(4), D(5))


def test_clean_single_series_no_missing_passthrough() -> None:
    result = clean_single_series(_d([1, 2, 3, 4]))
    assert result == tuple(_d([1, 2, 3, 4]))


def test_clean_single_series_rejects_fewer_than_four_remaining() -> None:
    with pytest.raises(ValueError, match="fewer than four"):
        clean_single_series([D(1), D(2), D(3), None])


def test_clean_single_series_rejects_empty() -> None:
    with pytest.raises(ValueError, match="fewer than four"):
        clean_single_series([])


def test_clean_single_series_rejects_all_missing() -> None:
    with pytest.raises(ValueError, match="fewer than four"):
        clean_single_series([None, None, None, None])


def test_clean_single_series_exactly_four_remaining_accepted() -> None:
    result = clean_single_series([D(1), D(2), D(3), D(4), None])
    assert len(result) == 4


# --- ols_regression -------------------------------------------------


def test_ols_regression_recovers_known_slope_and_intercept() -> None:
    """y = 2x + 3, no noise -- OLS should recover the exact line."""
    x = _d([1, 2, 3, 4, 5])
    y = [D(2) * xi + D(3) for xi in x]
    result = ols_regression(x, y)
    assert isinstance(result, OlsResult)
    assert result.slope == D(2)
    assert result.intercept == D(3)
    assert all(r == D(0) for r in result.residuals)


def test_ols_regression_residuals_length_matches_input() -> None:
    x = _d([1, 2, 3, 4])
    y = _d([2, 3, 5, 7])
    result = ols_regression(x, y)
    assert len(result.residuals) == 4


def test_ols_regression_rejects_unequal_length() -> None:
    with pytest.raises(ValueError, match="equal length"):
        ols_regression(_d([1, 2, 3]), _d([1, 2]))


def test_ols_regression_rejects_fewer_than_two_points() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        ols_regression([D(1)], [D(1)])


def test_ols_regression_rejects_zero_variance_regressor() -> None:
    with pytest.raises(ValueError, match="zero variance"):
        ols_regression(_d([1, 1, 1]), _d([1, 2, 3]))


def test_ols_regression_residuals_sum_near_zero() -> None:
    """OLS residuals sum to (approximately) zero by construction, once
    an intercept is estimated."""
    x = _d([1, 2, 3, 4, 5, 6])
    y = _d([2, 3, 5, 4, 6, 8])
    result = ols_regression(x, y)
    assert abs(sum(result.residuals, D(0))) < D("0.0000000001")


def test_ols_regression_negative_slope() -> None:
    x = _d([1, 2, 3, 4])
    y = [D(-3) * xi + D(10) for xi in x]
    result = ols_regression(x, y)
    assert result.slope == D(-3)
    assert result.intercept == D(10)


def test_ols_regression_scale_invariant_residual_shape() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 5, 4, 8, 7])
    result_1 = ols_regression(x, y)
    result_2 = ols_regression(x, [v * D(1000) for v in y])
    assert result_2.slope == result_1.slope * D(1000)


# --- dickey_fuller_statistic -------------------------------------------------


def test_dickey_fuller_rejects_too_short_series() -> None:
    with pytest.raises(ValueError, match="at least 4"):
        dickey_fuller_statistic(_d([1, 2, 3]))


def test_dickey_fuller_rejects_zero_variance_series() -> None:
    """A series that is identically zero has `Σ(u_{t-1}^2) == 0`, the
    direct denominator guard -- distinct from a nonzero-but-constant
    series, which instead fails via a zero standard error (both raise
    `ValueError`, but with different, equally honest messages)."""
    with pytest.raises(ValueError, match="zero variance"):
        dickey_fuller_statistic(_d([0, 0, 0, 0, 0]))


def test_dickey_fuller_rejects_nonzero_constant_series() -> None:
    """A nonzero constant series has no variation in `Δu_t` either,
    which surfaces as a zero standard error rather than the direct
    zero-variance denominator guard."""
    with pytest.raises(ValueError, match="zero standard error"):
        dickey_fuller_statistic(_d([1, 1, 1, 1, 1]))


def test_dickey_fuller_negative_for_mean_reverting_series() -> None:
    series = _d([0, 1, -1, 1, -1, 1, -1, 1, -1, 1])
    stat = dickey_fuller_statistic(series)
    assert stat < D(0)


def test_dickey_fuller_positive_for_strictly_trending_series() -> None:
    trending = _d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    stat = dickey_fuller_statistic(trending)
    assert stat > D(0)


def test_dickey_fuller_mean_reverting_more_negative_than_trending() -> None:
    """A hand-verified sanity check: an oscillating (stationary-looking)
    series must produce a more negative Dickey-Fuller statistic than a
    strictly trending (unit-root-looking) series -- more negative is
    stronger evidence of stationarity."""
    trending = _d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    oscillating = _d([0, 1, -1, 1, -1, 1, -1, 1, -1, 1])
    assert dickey_fuller_statistic(oscillating) < dickey_fuller_statistic(trending)


def test_dickey_fuller_exactly_four_points_computable() -> None:
    stat = dickey_fuller_statistic(_d([1, 2, 1, 3]))
    assert isinstance(stat, Decimal)


def test_dickey_fuller_rejects_perfect_fit_zero_standard_error() -> None:
    """A geometric series (`u_t = 2*u_{t-1}` exactly) makes `Δu_t`
    perfectly proportional to `u_{t-1}` with zero residual variance,
    leaving the standard error undefined."""
    with pytest.raises(ValueError, match="zero standard error"):
        dickey_fuller_statistic(_d([1, 2, 4, 8, 16, 32]))


# --- _simulate_random_walk / simulate_null_distribution ---------------------


def test_simulate_null_distribution_rejects_unknown_method() -> None:
    with pytest.raises(ValueError, match="engle_granger"):
        simulate_null_distribution("not_a_method", 10)  # type: ignore[arg-type]


def test_simulate_null_distribution_rejects_too_small_sample_size() -> None:
    with pytest.raises(ValueError, match="at least 4"):
        simulate_null_distribution("engle_granger", 3)


def test_simulate_null_distribution_is_deterministic_given_same_seed() -> None:
    params = CointegrationParameters(null_simulations=20, seed=42)
    dist1 = simulate_null_distribution("engle_granger", 15, params=params)
    dist2 = simulate_null_distribution("engle_granger", 15, params=params)
    assert dist1 == dist2


def test_simulate_null_distribution_differs_with_different_seed() -> None:
    dist1 = simulate_null_distribution(
        "engle_granger", 15, params=CointegrationParameters(null_simulations=20, seed=1)
    )
    dist2 = simulate_null_distribution(
        "engle_granger", 15, params=CointegrationParameters(null_simulations=20, seed=2)
    )
    assert dist1 != dist2


def test_simulate_null_distribution_is_sorted() -> None:
    dist = simulate_null_distribution(
        "engle_granger", 15, params=CointegrationParameters(null_simulations=30, seed=3)
    )
    assert list(dist) == sorted(dist)


def test_simulate_null_distribution_works_for_residual_stationarity() -> None:
    dist = simulate_null_distribution(
        "residual_stationarity",
        15,
        params=CointegrationParameters(null_simulations=30, seed=3),
    )
    assert len(dist) > 0


def test_simulate_null_distribution_engle_granger_stricter_than_residual_stationarity() -> (
    None
):
    """The well-known econometric distinction this milestone's design
    depends on: the two-random-walk spurious-regression null
    (`engle_granger`) must produce more negative (stricter) critical
    values than the single-random-walk plain unit-root null
    (`residual_stationarity`), for matched sample sizes and seed."""
    params = CointegrationParameters(null_simulations=200, seed=7)
    eg_dist = simulate_null_distribution("engle_granger", 100, params=params)
    rs_dist = simulate_null_distribution("residual_stationarity", 100, params=params)
    eg_5pct = critical_values_from_null(eg_dist)[1]
    rs_5pct = critical_values_from_null(rs_dist)[1]
    assert eg_5pct < rs_5pct


# --- critical_values_from_null / p_value_from_null --------------------------


def test_critical_values_from_null_ordered_ascending() -> None:
    dist = simulate_null_distribution(
        "engle_granger",
        20,
        params=CointegrationParameters(null_simulations=100, seed=5),
    )
    cv1, cv5, cv10 = critical_values_from_null(dist)
    assert cv1 <= cv5 <= cv10


def test_p_value_from_null_bounded_between_zero_and_one() -> None:
    dist = simulate_null_distribution(
        "engle_granger",
        20,
        params=CointegrationParameters(null_simulations=100, seed=5),
    )
    p = p_value_from_null(dist, D("-2"))
    assert D(0) <= p <= D(1)


def test_p_value_from_null_is_one_when_observed_is_maximum() -> None:
    dist = (D("-3"), D("-1"), D("0"), D("2"))
    p = p_value_from_null(dist, D("100"))
    assert p == D(1)


def test_p_value_from_null_is_small_when_observed_is_extreme_minimum() -> None:
    dist = tuple(D(v) for v in range(-50, 50))
    p = p_value_from_null(dist, D("-1000"))
    assert p == D(0)


# --- bootstrap_coefficient_confidence_interval -------------------------------------------------


def test_bootstrap_coefficient_ci_is_deterministic_given_same_seed() -> None:
    x = _d([1, 2, 3, 4, 5, 6])
    y = _d([2, 5, 4, 8, 7, 10])
    params = CointegrationParameters(bootstrap_resamples=50, seed=42)
    ci1 = bootstrap_coefficient_confidence_interval(x, y, params=params)
    ci2 = bootstrap_coefficient_confidence_interval(x, y, params=params)
    assert ci1 == ci2


def test_bootstrap_coefficient_ci_lower_less_than_or_equal_upper() -> None:
    x = _d([1, 2, 3, 4, 5, 6, 7])
    y = _d([2, 1, 4, 3, 7, 5, 6])
    ci = bootstrap_coefficient_confidence_interval(
        x, y, params=CointegrationParameters(bootstrap_resamples=100)
    )
    assert ci.lower <= ci.upper


def test_bootstrap_coefficient_ci_stores_confidence_level() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    ci = bootstrap_coefficient_confidence_interval(
        x,
        y,
        params=CointegrationParameters(
            bootstrap_resamples=50, confidence_level=D("0.90")
        ),
    )
    assert isinstance(ci, ConfidenceInterval)
    assert ci.confidence_level == D("0.90")


def test_bootstrap_coefficient_ci_recovers_known_slope_for_noiseless_data() -> None:
    x = _d([1, 2, 3, 4, 5, 6, 7, 8])
    y = [D(2) * xi + D(1) for xi in x]
    ci = bootstrap_coefficient_confidence_interval(
        x, y, params=CointegrationParameters(bootstrap_resamples=50, seed=3)
    )
    assert ci.lower == D(2)
    assert ci.upper == D(2)


def test_bootstrap_coefficient_ci_narrower_confidence_level_gives_narrower_interval() -> (
    None
):
    x = _d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    y = _d([2, 3, 5, 4, 6, 7, 9, 8, 10, 11])
    wide_ci = bootstrap_coefficient_confidence_interval(
        x,
        y,
        params=CointegrationParameters(
            bootstrap_resamples=200, confidence_level=D("0.99"), seed=5
        ),
    )
    narrow_ci = bootstrap_coefficient_confidence_interval(
        x,
        y,
        params=CointegrationParameters(
            bootstrap_resamples=200, confidence_level=D("0.50"), seed=5
        ),
    )
    assert (wide_ci.upper - wide_ci.lower) >= (narrow_ci.upper - narrow_ci.lower)


def test_bootstrap_coefficient_ci_skips_degenerate_resamples_gracefully() -> None:
    x = _d([1, 2, 3, 4])
    y = _d([2, 4, 5, 7])
    ci = bootstrap_coefficient_confidence_interval(
        x, y, params=CointegrationParameters(bootstrap_resamples=100, seed=7)
    )
    assert ci.lower <= ci.upper


# --- CointegrationParameters -------------------------------------------------


def test_cointegration_parameters_defaults() -> None:
    params = CointegrationParameters()
    assert params.null_simulations == 200
    assert params.bootstrap_resamples == 200
    assert params.confidence_level == D("0.95")
    assert params.significance_level == D("0.05")
    assert params.seed == 1337


def test_cointegration_parameters_rejects_non_positive_null_simulations() -> None:
    with pytest.raises(ValueError, match="null_simulations"):
        CointegrationParameters(null_simulations=0)


def test_cointegration_parameters_rejects_non_positive_bootstrap_resamples() -> None:
    with pytest.raises(ValueError, match="bootstrap_resamples"):
        CointegrationParameters(bootstrap_resamples=-1)


def test_cointegration_parameters_rejects_confidence_level_out_of_range() -> None:
    with pytest.raises(ValueError, match="confidence_level"):
        CointegrationParameters(confidence_level=D("1.5"))
    with pytest.raises(ValueError, match="confidence_level"):
        CointegrationParameters(confidence_level=D("0"))


def test_cointegration_parameters_rejects_significance_level_out_of_range() -> None:
    with pytest.raises(ValueError, match="significance_level"):
        CointegrationParameters(significance_level=D("1.5"))
    with pytest.raises(ValueError, match="significance_level"):
        CointegrationParameters(significance_level=D("0"))


def test_cointegration_parameters_accepts_custom_values() -> None:
    params = CointegrationParameters(
        null_simulations=50,
        bootstrap_resamples=75,
        confidence_level=D("0.90"),
        significance_level=D("0.10"),
        seed=7,
    )
    assert params.null_simulations == 50
    assert params.bootstrap_resamples == 75
    assert params.confidence_level == D("0.90")
    assert params.significance_level == D("0.10")
    assert params.seed == 7


def test_cointegration_parameters_is_frozen() -> None:
    params = CointegrationParameters()
    with pytest.raises(Exception):  # noqa: B017 -- FrozenInstanceError from dataclasses
        params.seed = 999  # type: ignore[misc]


# --- PhillipsOuliarisTest Protocol -------------------------------------------------


def test_phillips_ouliaris_test_is_a_runtime_checkable_protocol() -> None:
    class _FakeImplementation:
        def evaluate(self, series_a: list[Decimal], series_b: list[Decimal]) -> Decimal:
            return D(0)

    assert isinstance(_FakeImplementation(), PhillipsOuliarisTest)


def test_phillips_ouliaris_test_rejects_non_conforming_object() -> None:
    class _NotAnImplementation:
        pass

    assert not isinstance(_NotAnImplementation(), PhillipsOuliarisTest)


# --- End-to-end worked examples: known-cointegrated / known-non-cointegrated ------


def test_engle_granger_pipeline_detects_known_cointegrated_pair() -> None:
    """A deterministic, noiseless cointegrated construction: y = 2x + a
    small, exactly bounded oscillation. The OLS residuals must be
    strongly stationary (a large-magnitude negative Dickey-Fuller
    statistic, comfortably beyond the 1% simulated critical value)."""
    x = _d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12])
    oscillation = _d([1, -1, 1, -1, 1, -1, 1, -1, 1, -1, 1, -1])
    y = [D(2) * xi + noise for xi, noise in zip(x, oscillation, strict=True)]

    ols = ols_regression(x, y)
    stat = dickey_fuller_statistic(ols.residuals)
    params = CointegrationParameters(null_simulations=200, seed=11)
    null_dist = simulate_null_distribution("engle_granger", len(x), params=params)
    cv1, _, _ = critical_values_from_null(null_dist)
    p_value = p_value_from_null(null_dist, stat)

    assert stat < cv1  # comfortably beyond the 1% critical value
    assert p_value < D("0.05")


def test_p_value_from_null_is_symmetric_around_median_for_symmetric_distribution() -> (
    None
):
    dist = tuple(D(v) for v in range(-10, 11))  # symmetric around 0
    assert p_value_from_null(dist, D("0")) > D("0.4")


def test_critical_values_from_null_single_element_distribution() -> None:
    cv1, cv5, cv10 = critical_values_from_null((D("-2.5"),))
    assert cv1 == cv5 == cv10 == D("-2.5")


def test_ols_regression_handles_negative_and_positive_mixed_values() -> None:
    x = _d([-2, -1, 0, 1, 2])
    y = _d([-4, -2, 0, 2, 4])
    result = ols_regression(x, y)
    assert result.slope == D(2)
    assert result.intercept == D(0)


def test_dickey_fuller_statistic_is_deterministic_pure_function() -> None:
    series = _d([1, 3, 2, 4, 3, 5])
    assert dickey_fuller_statistic(series) == dickey_fuller_statistic(series)


def test_clean_single_series_preserves_order() -> None:
    result = clean_single_series([D(1), None, D(3), None, D(5), D(6)])
    assert result == (D(1), D(3), D(5), D(6))


def test_bootstrap_coefficient_ci_confidence_level_matches_requested() -> None:
    x = _d([1, 2, 3, 4, 5, 6])
    y = _d([2, 5, 4, 8, 7, 10])
    ci = bootstrap_coefficient_confidence_interval(
        x,
        y,
        params=CointegrationParameters(
            bootstrap_resamples=60, confidence_level=D("0.80")
        ),
    )
    assert ci.confidence_level == D("0.80")


def test_simulate_null_distribution_respects_null_simulations_count_upper_bound() -> (
    None
):
    """No more simulated statistics than requested trials can ever be
    produced (some trials may be skipped as degenerate, but never
    exceeded)."""
    dist = simulate_null_distribution(
        "engle_granger", 10, params=CointegrationParameters(null_simulations=25, seed=4)
    )
    assert len(dist) <= 25


def test_engle_granger_pipeline_rejects_two_independent_random_walks() -> None:
    """The classic spurious-regression counter-example (Granger &
    Newbold, 1974): two independent random walks share no true
    equilibrium at all. Regressing one on the other must NOT look
    stationary -- correctly rejecting cointegration_detected."""
    rng = SeededRng(seed=99)

    def _walk(length: int) -> list[Decimal]:
        total = D(0)
        out = []
        for _ in range(length):
            total += D(1) if rng.random() > 0.5 else D(-1)
            out.append(total)
        return out

    n = 200
    x = _walk(n)
    y = _walk(n)

    ols = ols_regression(x, y)
    stat = dickey_fuller_statistic(ols.residuals)
    params = CointegrationParameters(null_simulations=200, seed=11)
    null_dist = simulate_null_distribution("engle_granger", n, params=params)
    p_value = p_value_from_null(null_dist, stat)

    assert p_value > D("0.05")
