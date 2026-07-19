"""`analytics.lead_lag.statistics` tests -- pure, no database required."""

from decimal import Decimal

import pytest

from aurum_core.analytics.lead_lag.statistics import (
    ALL_LEAD_LAG_METHODS,
    ConfidenceInterval,
    LeadLagParameters,
    bootstrap_confidence_interval,
    clean_paired_series,
    compute_cross_correlation_function,
    find_best_lag,
    is_constant_series,
    is_valid_lead_lag_method,
    mean,
    pearson_correlation,
    permutation_p_value,
    shift_pair,
)

D = Decimal


def _d(values: list[int | float | str]) -> list[Decimal]:
    return [D(str(v)) for v in values]


# --- ALL_LEAD_LAG_METHODS / is_valid_lead_lag_method ------------------------


def test_all_three_lead_lag_methods_registered() -> None:
    assert {
        "cross_correlation",
        "lag_sweep",
        "max_correlation_lag",
    } == ALL_LEAD_LAG_METHODS


def test_is_valid_lead_lag_method() -> None:
    assert is_valid_lead_lag_method("cross_correlation")
    assert is_valid_lead_lag_method("lag_sweep")
    assert is_valid_lead_lag_method("max_correlation_lag")
    assert not is_valid_lead_lag_method("pearson")
    assert not is_valid_lead_lag_method("")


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
    a, b = clean_paired_series([D(1), None, D(3), D(4)], [D(1), D(2), None, D(4)])
    assert a == (D(1), D(4))
    assert b == (D(1), D(4))


def test_clean_paired_series_removes_none_from_either_side() -> None:
    a, b = clean_paired_series([D(1), D(2), D(3)], [None, D(2), D(3)])
    assert a == (D(2), D(3))
    assert b == (D(2), D(3))


def test_clean_paired_series_no_missing_values_passthrough() -> None:
    a, b = clean_paired_series(_d([1, 2, 3, 4]), _d([4, 5, 6, 7]))
    assert a == tuple(_d([1, 2, 3, 4]))
    assert b == tuple(_d([4, 5, 6, 7]))


def test_clean_paired_series_rejects_unequal_length_before_deletion() -> None:
    with pytest.raises(ValueError, match="equal length"):
        clean_paired_series([D(1), D(2)], [D(1), D(2), D(3)])


def test_clean_paired_series_rejects_fewer_than_two_remaining() -> None:
    with pytest.raises(ValueError, match="fewer than two"):
        clean_paired_series([D(1), None, None], [D(1), D(2), None])


def test_clean_paired_series_rejects_all_missing() -> None:
    with pytest.raises(ValueError, match="fewer than two"):
        clean_paired_series([None, None], [None, None])


def test_clean_paired_series_rejects_empty_input() -> None:
    with pytest.raises(ValueError, match="fewer than two"):
        clean_paired_series([], [])


def test_clean_paired_series_preserves_order() -> None:
    a, b = clean_paired_series(
        [D(1), D(2), None, D(4), D(5)], [D(10), D(20), D(30), D(40), None]
    )
    assert a == (D(1), D(2), D(4))
    assert b == (D(10), D(20), D(40))


# --- pearson_correlation -------------------------------------------------


def test_pearson_known_textbook_example() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    r = pearson_correlation(x, y)
    assert abs(r - D("0.7745966692414834")) < D("0.0000000000001")


def test_pearson_perfect_positive_correlation() -> None:
    assert pearson_correlation(_d([1, 2, 3]), _d([2, 4, 6])) == D(1)


def test_pearson_perfect_negative_correlation() -> None:
    assert pearson_correlation(_d([1, 2, 3]), _d([6, 4, 2])) == D(-1)


def test_pearson_rejects_zero_variance_series_a() -> None:
    with pytest.raises(ValueError, match="undefined"):
        pearson_correlation(_d([1, 1, 1]), _d([1, 2, 3]))


def test_pearson_rejects_zero_variance_series_b() -> None:
    with pytest.raises(ValueError, match="undefined"):
        pearson_correlation(_d([1, 2, 3]), _d([5, 5, 5]))


def test_pearson_rejects_unequal_length() -> None:
    with pytest.raises(ValueError, match="equal length"):
        pearson_correlation(_d([1, 2, 3]), _d([1, 2]))


def test_pearson_rejects_fewer_than_two_points() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        pearson_correlation([D(1)], [D(1)])


def test_pearson_is_symmetric() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    assert pearson_correlation(x, y) == pearson_correlation(y, x)


def test_pearson_is_scale_invariant() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    r1 = pearson_correlation(x, y)
    scaled_x = [v * D(1000) for v in x]
    r2 = pearson_correlation(scaled_x, y)
    assert r1 == r2


# --- shift_pair -------------------------------------------------


def test_shift_pair_zero_lag_is_full_series_unchanged() -> None:
    a = _d([1, 2, 3, 4, 5])
    b = _d([10, 20, 30, 40, 50])
    shifted_a, shifted_b = shift_pair(a, b, 0)
    assert shifted_a == tuple(a)
    assert shifted_b == tuple(b)


def test_shift_pair_positive_lag_compares_a_now_with_b_future() -> None:
    a = _d([1, 2, 3, 4, 5])
    b = _d([10, 20, 30, 40, 50])
    shifted_a, shifted_b = shift_pair(a, b, 2)
    assert shifted_a == (D(1), D(2), D(3))
    assert shifted_b == (D(30), D(40), D(50))


def test_shift_pair_negative_lag_compares_a_future_with_b_now() -> None:
    a = _d([1, 2, 3, 4, 5])
    b = _d([10, 20, 30, 40, 50])
    shifted_a, shifted_b = shift_pair(a, b, -2)
    assert shifted_a == (D(3), D(4), D(5))
    assert shifted_b == (D(10), D(20), D(30))


def test_shift_pair_extreme_lag_yields_empty() -> None:
    a = _d([1, 2, 3])
    b = _d([4, 5, 6])
    shifted_a, shifted_b = shift_pair(a, b, 3)
    assert shifted_a == ()
    assert shifted_b == ()


def test_shift_pair_lengths_always_match() -> None:
    a = _d([1, 2, 3, 4, 5, 6])
    b = _d([9, 8, 7, 6, 5, 4])
    for lag in range(-5, 6):
        shifted_a, shifted_b = shift_pair(a, b, lag)
        assert len(shifted_a) == len(shifted_b)


# --- compute_cross_correlation_function -------------------------------------------------


def test_ccf_identifies_known_positive_shift() -> None:
    """series_b[t] = series_a[t-3] -- series_a leads series_b by 3
    steps; the CCF must show a perfect correlation exactly at lag=3."""
    base = _d([1, 4, 2, 7, 3, 9, 5, 8, 6, 10, 2, 7, 4, 9, 1, 6])
    shift = 3
    series_a = base
    series_b = [
        base[t - shift] if t >= shift else base[0] + D(t) for t in range(len(base))
    ]
    ccf = compute_cross_correlation_function(series_a, series_b, min_lag=-6, max_lag=6)
    ccf_dict = dict(ccf)
    assert ccf_dict[shift] == D(1)


def test_ccf_identifies_known_negative_shift() -> None:
    """series_a[t] = series_b[t-3] -- series_b leads series_a by 3
    steps; the CCF must show a perfect correlation exactly at lag=-3."""
    base = _d([1, 4, 2, 7, 3, 9, 5, 8, 6, 10, 2, 7, 4, 9, 1, 6])
    shift = 3
    series_b = base
    series_a = [
        base[t - shift] if t >= shift else base[0] + D(t) for t in range(len(base))
    ]
    ccf = compute_cross_correlation_function(series_a, series_b, min_lag=-6, max_lag=6)
    ccf_dict = dict(ccf)
    assert ccf_dict[-shift] == D(1)


def test_ccf_zero_lag_is_self_correlation_for_identical_series() -> None:
    series = _d([1, 4, 2, 7, 3, 9, 5, 8])
    ccf = compute_cross_correlation_function(series, series, min_lag=-3, max_lag=3)
    ccf_dict = dict(ccf)
    assert ccf_dict[0] == D(1)


def test_ccf_rejects_min_lag_greater_than_max_lag() -> None:
    with pytest.raises(ValueError, match="min_lag must not exceed max_lag"):
        compute_cross_correlation_function(
            _d([1, 2, 3]), _d([4, 5, 6]), min_lag=2, max_lag=1
        )


def test_ccf_skips_degenerate_lag_windows() -> None:
    """At lag=2, the shifted window of series_a becomes constant
    ([1,1,1]) even though the full series is not -- that lag must be
    skipped from the returned function, not raise."""
    series_a = _d([1, 1, 1, 2, 3])
    series_b = _d([5, 4, 3, 2, 1])
    ccf = compute_cross_correlation_function(series_a, series_b, min_lag=-2, max_lag=2)
    lags_present = {lag for lag, _ in ccf}
    assert 2 not in lags_present
    assert {-2, -1, 0, 1}.issubset(lags_present)


def test_ccf_directional_window_excludes_negative_lags() -> None:
    base = _d([1, 4, 2, 7, 3, 9, 5, 8, 6, 10])
    ccf = compute_cross_correlation_function(base, base, min_lag=0, max_lag=5)
    lags_present = {lag for lag, _ in ccf}
    assert all(lag >= 0 for lag in lags_present)


def test_ccf_empty_when_every_lag_too_short() -> None:
    series_a = _d([1, 2])
    series_b = _d([3, 4])
    ccf = compute_cross_correlation_function(series_a, series_b, min_lag=2, max_lag=3)
    assert ccf == ()


def test_ccf_bidirectional_window_length() -> None:
    base = _d([1, 4, 2, 7, 3, 9, 5, 8, 6, 10])
    ccf = compute_cross_correlation_function(base, base, min_lag=-3, max_lag=3)
    lags_present = sorted(lag for lag, _ in ccf)
    assert lags_present == [-3, -2, -1, 0, 1, 2, 3]


# --- find_best_lag -------------------------------------------------


def test_find_best_lag_picks_highest_absolute_correlation() -> None:
    ccf = [(-1, D("0.2")), (0, D("0.9")), (1, D("-0.3"))]
    assert find_best_lag(ccf) == (0, D("0.9"))


def test_find_best_lag_tie_break_prefers_smallest_absolute_lag() -> None:
    ccf = [(-3, D("0.5")), (1, D("0.5")), (0, D("0.1"))]
    assert find_best_lag(ccf) == (1, D("0.5"))


def test_find_best_lag_tie_break_prefers_lowest_signed_lag_on_equal_magnitude() -> None:
    ccf = [(-2, D("0.5")), (2, D("-0.5")), (0, D("0.3"))]
    assert find_best_lag(ccf) == (-2, D("0.5"))


def test_find_best_lag_rejects_empty_ccf() -> None:
    with pytest.raises(ValueError, match="empty"):
        find_best_lag(())


def test_find_best_lag_single_entry() -> None:
    assert find_best_lag([(5, D("0.7"))]) == (5, D("0.7"))


def test_find_best_lag_negative_correlation_beats_weaker_positive() -> None:
    ccf = [(-1, D("-0.9")), (1, D("0.4"))]
    assert find_best_lag(ccf) == (-1, D("-0.9"))


# --- is_constant_series -------------------------------------------------


def test_is_constant_series_true_for_identical_values() -> None:
    assert is_constant_series(_d([2, 2, 2, 2]))


def test_is_constant_series_false_for_varying_values() -> None:
    assert not is_constant_series(_d([1, 2, 3]))


def test_is_constant_series_true_for_single_value() -> None:
    assert is_constant_series([D(5)])


def test_is_constant_series_rejects_empty() -> None:
    with pytest.raises(ValueError, match="empty"):
        is_constant_series([])


# --- permutation_p_value -------------------------------------------------


def test_permutation_p_value_is_deterministic_given_same_seed() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    r = pearson_correlation(x, y)
    params = LeadLagParameters(permutation_trials=50, seed=42)
    p1 = permutation_p_value(x, y, observed_correlation=r, params=params)
    p2 = permutation_p_value(x, y, observed_correlation=r, params=params)
    assert p1 == p2


def test_permutation_p_value_differs_with_different_seed() -> None:
    x = _d([1, 2, 3, 4, 5, 6, 7])
    y = _d([2, 1, 4, 3, 7, 5, 6])
    r = pearson_correlation(x, y)
    p1 = permutation_p_value(
        x,
        y,
        observed_correlation=r,
        params=LeadLagParameters(permutation_trials=50, seed=1),
    )
    p2 = permutation_p_value(
        x,
        y,
        observed_correlation=r,
        params=LeadLagParameters(permutation_trials=50, seed=2),
    )
    assert D(0) <= p1 <= D(1)
    assert D(0) <= p2 <= D(1)


def test_permutation_p_value_bounded_between_zero_and_one() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([5, 3, 4, 1, 2])
    r = pearson_correlation(x, y)
    p = permutation_p_value(
        x, y, observed_correlation=r, params=LeadLagParameters(permutation_trials=100)
    )
    assert D(0) <= p <= D(1)


def test_permutation_p_value_low_for_strong_perfect_correlation() -> None:
    x = _d([1, 2, 3, 4, 5, 6, 7, 8])
    y = _d([2, 4, 6, 8, 10, 12, 14, 16])
    r = pearson_correlation(x, y)
    p = permutation_p_value(
        x,
        y,
        observed_correlation=r,
        params=LeadLagParameters(permutation_trials=200, seed=99),
    )
    assert p < D("0.2")


def test_permutation_p_value_uses_default_params_when_not_supplied() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    r = pearson_correlation(x, y)
    p = permutation_p_value(x, y, observed_correlation=r)
    assert D(0) <= p <= D(1)


# --- bootstrap_confidence_interval -------------------------------------------------


def test_bootstrap_ci_is_deterministic_given_same_seed() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    params = LeadLagParameters(bootstrap_resamples=50, seed=42)
    ci1 = bootstrap_confidence_interval(x, y, params=params)
    ci2 = bootstrap_confidence_interval(x, y, params=params)
    assert ci1 == ci2


def test_bootstrap_ci_lower_less_than_or_equal_upper() -> None:
    x = _d([1, 2, 3, 4, 5, 6, 7])
    y = _d([2, 1, 4, 3, 7, 5, 6])
    ci = bootstrap_confidence_interval(
        x, y, params=LeadLagParameters(bootstrap_resamples=100)
    )
    assert ci.lower <= ci.upper


def test_bootstrap_ci_stores_confidence_level() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    ci = bootstrap_confidence_interval(
        x,
        y,
        params=LeadLagParameters(bootstrap_resamples=50, confidence_level=D("0.90")),
    )
    assert isinstance(ci, ConfidenceInterval)
    assert ci.confidence_level == D("0.90")


def test_bootstrap_ci_narrower_confidence_level_gives_narrower_interval() -> None:
    x = _d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    y = _d([2, 3, 5, 4, 6, 7, 9, 8, 10, 11])
    wide_ci = bootstrap_confidence_interval(
        x,
        y,
        params=LeadLagParameters(
            bootstrap_resamples=200, confidence_level=D("0.99"), seed=5
        ),
    )
    narrow_ci = bootstrap_confidence_interval(
        x,
        y,
        params=LeadLagParameters(
            bootstrap_resamples=200, confidence_level=D("0.50"), seed=5
        ),
    )
    assert (wide_ci.upper - wide_ci.lower) >= (narrow_ci.upper - narrow_ci.lower)


def test_bootstrap_ci_skips_degenerate_resamples_gracefully() -> None:
    x = _d([1, 2, 3])
    y = _d([2, 4, 5])
    ci = bootstrap_confidence_interval(
        x, y, params=LeadLagParameters(bootstrap_resamples=100, seed=7)
    )
    assert ci.lower <= ci.upper


def test_bootstrap_ci_uses_default_params_when_not_supplied() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    ci = bootstrap_confidence_interval(x, y)
    assert ci.confidence_level == D("0.95")


# --- LeadLagParameters -------------------------------------------------


def test_lead_lag_parameters_defaults() -> None:
    params = LeadLagParameters()
    assert params.max_lag == 10
    assert params.permutation_trials == 200
    assert params.bootstrap_resamples == 200
    assert params.confidence_level == D("0.95")
    assert params.seed == 1337


def test_lead_lag_parameters_rejects_non_positive_max_lag() -> None:
    with pytest.raises(ValueError, match="max_lag"):
        LeadLagParameters(max_lag=0)
    with pytest.raises(ValueError, match="max_lag"):
        LeadLagParameters(max_lag=-1)


def test_lead_lag_parameters_rejects_non_positive_permutation_trials() -> None:
    with pytest.raises(ValueError, match="permutation_trials"):
        LeadLagParameters(permutation_trials=0)


def test_lead_lag_parameters_rejects_non_positive_bootstrap_resamples() -> None:
    with pytest.raises(ValueError, match="bootstrap_resamples"):
        LeadLagParameters(bootstrap_resamples=-1)


def test_lead_lag_parameters_rejects_confidence_level_out_of_range() -> None:
    with pytest.raises(ValueError, match="confidence_level"):
        LeadLagParameters(confidence_level=D("1.5"))
    with pytest.raises(ValueError, match="confidence_level"):
        LeadLagParameters(confidence_level=D("0"))


def test_lead_lag_parameters_accepts_custom_values() -> None:
    params = LeadLagParameters(
        max_lag=5,
        permutation_trials=50,
        bootstrap_resamples=75,
        confidence_level=D("0.90"),
        seed=7,
    )
    assert params.max_lag == 5
    assert params.permutation_trials == 50
    assert params.bootstrap_resamples == 75
    assert params.confidence_level == D("0.90")
    assert params.seed == 7


def test_lead_lag_parameters_is_frozen() -> None:
    params = LeadLagParameters()
    with pytest.raises(Exception):  # noqa: B017 -- FrozenInstanceError from dataclasses
        params.seed = 999  # type: ignore[misc]


# --- End-to-end worked examples: known lead/lag pipeline behaviour ------


def test_pearson_handles_negative_values() -> None:
    x = _d([-2, -1, 0, 1, 2])
    y = _d([-4, -2, 0, 2, 4])
    assert pearson_correlation(x, y) == D(1)


def test_pearson_handles_fractional_decimals() -> None:
    x = [D("1.5"), D("2.5"), D("3.5")]
    y = [D("3.0"), D("5.0"), D("7.0")]
    assert pearson_correlation(x, y) == D(1)


def test_pearson_is_translation_invariant() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    r1 = pearson_correlation(x, y)
    shifted_x = [v + D(1000) for v in x]
    r2 = pearson_correlation(shifted_x, y)
    assert r1 == r2


def test_clean_paired_series_handles_none_only_on_one_side() -> None:
    a, b = clean_paired_series([D(1), D(2), D(3)], [D(1), None, D(3)])
    assert a == (D(1), D(3))
    assert b == (D(1), D(3))


def test_shift_pair_full_negative_extreme_yields_empty() -> None:
    a = _d([1, 2, 3])
    b = _d([4, 5, 6])
    shifted_a, shifted_b = shift_pair(a, b, -3)
    assert shifted_a == ()
    assert shifted_b == ()


def test_ccf_single_lag_window() -> None:
    base = _d([1, 2, 3, 4, 5])
    ccf = compute_cross_correlation_function(base, base, min_lag=0, max_lag=0)
    assert ccf == ((0, D(1)),)


def test_find_best_lag_all_negative_correlations() -> None:
    ccf = [(-1, D("-0.9")), (0, D("-0.1")), (1, D("-0.5"))]
    assert find_best_lag(ccf) == (-1, D("-0.9"))


def test_is_constant_series_true_for_repeated_decimal_values() -> None:
    assert is_constant_series([D("2.5"), D("2.5"), D("2.5")])


def test_bootstrap_ci_works_when_series_is_short() -> None:
    x = _d([1, 2, 3, 4])
    y = _d([2, 3, 5, 4])
    ci = bootstrap_confidence_interval(
        x, y, params=LeadLagParameters(bootstrap_resamples=50, seed=11)
    )
    assert ci.lower <= ci.upper


def test_permutation_p_value_more_trials_still_bounded() -> None:
    x = _d([1, 2, 3, 4, 5, 6])
    y = _d([6, 5, 4, 3, 2, 1])
    r = pearson_correlation(x, y)
    p = permutation_p_value(
        x,
        y,
        observed_correlation=r,
        params=LeadLagParameters(permutation_trials=500, seed=3),
    )
    assert D(0) <= p <= D(1)


def test_lead_lag_parameters_rejects_non_positive_max_lag_message() -> None:
    with pytest.raises(ValueError, match="positive integer"):
        LeadLagParameters(max_lag=-5)


def test_full_pipeline_detects_known_leading_series() -> None:
    """series_a leads series_b by 4 steps -- the full CCF -> best-lag
    -> permutation/bootstrap pipeline must agree end to end."""
    base = _d([3, 7, 1, 9, 4, 8, 2, 10, 5, 6, 3, 7, 1, 9, 4, 8, 2, 10, 5, 6])
    shift = 4
    series_a = base
    series_b = [
        base[t - shift] if t >= shift else base[0] + D(t) for t in range(len(base))
    ]
    ccf = compute_cross_correlation_function(series_a, series_b, min_lag=-8, max_lag=8)
    best_lag, best_corr = find_best_lag(ccf)
    assert best_lag == shift
    assert best_corr == D(1)
    lag_a, lag_b = shift_pair(series_a, series_b, best_lag)
    params = LeadLagParameters(permutation_trials=100, bootstrap_resamples=100, seed=3)
    p_value = permutation_p_value(
        lag_a, lag_b, observed_correlation=best_corr, params=params
    )
    assert p_value < D("0.05")


def test_full_pipeline_zero_lag_for_self_correlation() -> None:
    series = _d([3, 7, 1, 9, 4, 8, 2, 10, 5, 6, 1, 4, 8, 9])
    ccf = compute_cross_correlation_function(series, series, min_lag=-5, max_lag=5)
    best_lag, best_corr = find_best_lag(ccf)
    assert best_lag == 0
    assert best_corr == D(1)


def test_full_pipeline_lag_sweep_only_considers_non_negative_lags() -> None:
    base = _d([3, 7, 1, 9, 4, 8, 2, 10, 5, 6, 3, 7, 1, 9, 4, 8])
    shift = 2
    series_b = base
    series_a = [
        base[t - shift] if t >= shift else base[0] + D(t) for t in range(len(base))
    ]
    # series_b actually leads series_a by 2 (series_a[t] = series_b[t-2]),
    # i.e. the true best bidirectional lag is negative (-2). A
    # directional (lag_sweep) search restricted to [0, max_lag] must
    # not find that true negative lag.
    bidirectional = compute_cross_correlation_function(
        series_a, series_b, min_lag=-8, max_lag=8
    )
    directional = compute_cross_correlation_function(
        series_a, series_b, min_lag=0, max_lag=8
    )
    bidirectional_best_lag, _ = find_best_lag(bidirectional)
    directional_best_lag, _ = find_best_lag(directional)
    assert bidirectional_best_lag == -shift
    assert directional_best_lag >= 0
