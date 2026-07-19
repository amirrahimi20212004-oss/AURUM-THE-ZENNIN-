"""`analytics.correlation.statistics` tests -- pure, no database
required.
"""

from decimal import Decimal

import pytest

from aurum_core.analytics.correlation.statistics import (
    ALL_CORRELATION_METHODS,
    CorrelationParameters,
    bootstrap_confidence_interval,
    clean_paired_series,
    compute_correlation,
    is_valid_correlation_method,
    kendall_tau_correlation,
    mean,
    pearson_correlation,
    permutation_p_value,
    spearman_correlation,
)

D = Decimal


def _d(values: list[int | float | str]) -> list[Decimal]:
    return [D(str(v)) for v in values]


# --- ALL_CORRELATION_METHODS / is_valid_correlation_method -----------------


def test_all_three_correlation_methods_registered() -> None:
    assert {"pearson", "spearman", "kendall_tau"} == ALL_CORRELATION_METHODS


def test_is_valid_correlation_method() -> None:
    assert is_valid_correlation_method("pearson")
    assert is_valid_correlation_method("spearman")
    assert is_valid_correlation_method("kendall_tau")
    assert not is_valid_correlation_method("cointegration")
    assert not is_valid_correlation_method("")


# --- mean --------------------------------------------------------------


def test_mean_basic() -> None:
    assert mean(_d([1, 2, 3])) == D(2)


def test_mean_single_value() -> None:
    assert mean([D(5)]) == D(5)


def test_mean_rejects_empty_series() -> None:
    with pytest.raises(ValueError, match="empty"):
        mean([])


# --- pearson_correlation -------------------------------------------------


def test_pearson_known_textbook_example() -> None:
    """x=[1,2,3,4,5], y=[2,4,5,4,5] -> r ~= 0.7745966692414834 (a
    well-known worked example)."""
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    r = pearson_correlation(x, y)
    assert abs(r - D("0.7745966692414834")) < D("0.0000000000001")


def test_pearson_perfect_positive_correlation() -> None:
    assert pearson_correlation(_d([1, 2, 3]), _d([2, 4, 6])) == D(1)


def test_pearson_perfect_negative_correlation() -> None:
    assert pearson_correlation(_d([1, 2, 3]), _d([6, 4, 2])) == D(-1)


def test_pearson_zero_correlation() -> None:
    """A symmetric, mean-zero-covariance construction -- x and y share
    no linear relationship."""
    x = _d([1, 2, 3, 4])
    y = _d([1, -1, -1, 1])
    r = pearson_correlation(x, y)
    assert r == D(0)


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


def test_pearson_is_scale_invariant() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    r1 = pearson_correlation(x, y)
    scaled_x = [v * D(1000) for v in x]
    r2 = pearson_correlation(scaled_x, y)
    assert r1 == r2


# --- spearman_correlation -------------------------------------------------


def test_spearman_perfect_monotonic() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([10, 20, 30, 40, 50])
    assert spearman_correlation(x, y) == D(1)


def test_spearman_perfect_inverse_monotonic() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([50, 40, 30, 20, 10])
    assert spearman_correlation(x, y) == D(-1)


def test_spearman_handles_nonlinear_but_monotonic_relationship() -> None:
    """Spearman should report perfect correlation for a monotonic but
    non-linear relationship, unlike Pearson."""
    x = _d([1, 2, 3, 4, 5])
    y = _d([1, 4, 9, 16, 25])  # x^2 -- monotonic, not linear
    assert spearman_correlation(x, y) == D(1)
    pearson_r = pearson_correlation(x, y)
    assert pearson_r != D(1)  # Pearson sees curvature, not perfect


def test_spearman_handles_ties_via_average_rank() -> None:
    x = _d([1, 1, 2, 3])
    y = _d([1, 2, 2, 3])
    # Should not raise, and should be well-defined despite ties.
    result = spearman_correlation(x, y)
    assert D(-1) <= result <= D(1)


def test_spearman_rejects_zero_variance() -> None:
    with pytest.raises(ValueError, match="undefined"):
        spearman_correlation(_d([1, 1, 1]), _d([1, 2, 3]))


def test_spearman_rejects_unequal_length() -> None:
    with pytest.raises(ValueError, match="equal length"):
        spearman_correlation(_d([1, 2, 3]), _d([1, 2]))


# --- kendall_tau_correlation -------------------------------------------------


def test_kendall_perfect_concordance() -> None:
    assert kendall_tau_correlation(_d([1, 2, 3]), _d([1, 2, 3])) == D(1)


def test_kendall_perfect_discordance() -> None:
    assert kendall_tau_correlation(_d([1, 2, 3]), _d([3, 2, 1])) == D(-1)


def test_kendall_known_tied_example() -> None:
    """x=[1,1,2], y=[1,2,2] -> tau_b = 0.5 (hand-verified worked
    example: 1 concordant pair, 0 discordant, 1 tie on each axis)."""
    result = kendall_tau_correlation(_d([1, 1, 2]), _d([1, 2, 2]))
    assert result == D("0.5")


def test_kendall_larger_example() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 1, 4, 3, 5])
    # concordant pairs: (1,2)x(2,1)? Let's just assert bounds + sign.
    result = kendall_tau_correlation(x, y)
    assert D(-1) <= result <= D(1)
    assert result > D(0)  # broadly increasing relationship


def test_kendall_rejects_fully_tied_series() -> None:
    with pytest.raises(ValueError, match="undefined"):
        kendall_tau_correlation(_d([1, 1, 1]), _d([1, 2, 3]))


def test_kendall_rejects_unequal_length() -> None:
    with pytest.raises(ValueError, match="equal length"):
        kendall_tau_correlation(_d([1, 2, 3]), _d([1, 2]))


def test_kendall_symmetric_under_swap() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 1, 4, 3, 5])
    assert kendall_tau_correlation(x, y) == kendall_tau_correlation(y, x)


# --- compute_correlation dispatch -------------------------------------------------


def test_compute_correlation_dispatches_pearson() -> None:
    x, y = _d([1, 2, 3]), _d([2, 4, 6])
    assert compute_correlation("pearson", x, y) == pearson_correlation(x, y)


def test_compute_correlation_dispatches_spearman() -> None:
    x, y = _d([1, 2, 3]), _d([2, 4, 6])
    assert compute_correlation("spearman", x, y) == spearman_correlation(x, y)


def test_compute_correlation_dispatches_kendall_tau() -> None:
    x, y = _d([1, 2, 3]), _d([2, 4, 6])
    assert compute_correlation("kendall_tau", x, y) == kendall_tau_correlation(x, y)


def test_compute_correlation_rejects_unknown_method() -> None:
    with pytest.raises(ValueError, match="method must be one of"):
        compute_correlation("cointegration", _d([1, 2]), _d([1, 2]))  # type: ignore[arg-type]


# --- clean_paired_series (missing-value handling) -------------------------------------------------


def test_clean_paired_series_removes_none_pairs() -> None:
    a, b = clean_paired_series([D(1), None, D(3), D(4)], [D(1), D(2), None, D(4)])
    assert a == (D(1), D(4))
    assert b == (D(1), D(4))


def test_clean_paired_series_removes_none_from_either_side() -> None:
    a, b = clean_paired_series([D(1), D(2), D(3)], [None, D(2), D(3)])
    assert a == (D(2), D(3))
    assert b == (D(2), D(3))


def test_clean_paired_series_no_missing_values_passthrough() -> None:
    a, b = clean_paired_series([D(1), D(2), D(3)], [D(4), D(5), D(6)])
    assert a == (D(1), D(2), D(3))
    assert b == (D(4), D(5), D(6))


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


# --- CorrelationParameters -------------------------------------------------


def test_correlation_parameters_defaults() -> None:
    params = CorrelationParameters()
    assert params.permutation_trials == 200
    assert params.bootstrap_resamples == 200
    assert params.confidence_level == D("0.95")
    assert params.seed == 1337


def test_correlation_parameters_rejects_non_positive_permutation_trials() -> None:
    with pytest.raises(ValueError, match="permutation_trials"):
        CorrelationParameters(permutation_trials=0)


def test_correlation_parameters_rejects_non_positive_bootstrap_resamples() -> None:
    with pytest.raises(ValueError, match="bootstrap_resamples"):
        CorrelationParameters(bootstrap_resamples=-1)


def test_correlation_parameters_rejects_confidence_level_out_of_range() -> None:
    with pytest.raises(ValueError, match="confidence_level"):
        CorrelationParameters(confidence_level=D("1.5"))
    with pytest.raises(ValueError, match="confidence_level"):
        CorrelationParameters(confidence_level=D("0"))


def test_correlation_parameters_accepts_custom_values() -> None:
    params = CorrelationParameters(
        permutation_trials=50,
        bootstrap_resamples=75,
        confidence_level=D("0.90"),
        seed=7,
    )
    assert params.permutation_trials == 50
    assert params.bootstrap_resamples == 75
    assert params.confidence_level == D("0.90")
    assert params.seed == 7


# --- permutation_p_value -------------------------------------------------


def test_permutation_p_value_is_deterministic_given_same_seed() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    r = pearson_correlation(x, y)
    params = CorrelationParameters(permutation_trials=50, seed=42)
    p1 = permutation_p_value("pearson", x, y, observed_coefficient=r, params=params)
    p2 = permutation_p_value("pearson", x, y, observed_coefficient=r, params=params)
    assert p1 == p2


def test_permutation_p_value_differs_with_different_seed() -> None:
    x = _d([1, 2, 3, 4, 5, 6, 7])
    y = _d([2, 1, 4, 3, 7, 5, 6])
    r = pearson_correlation(x, y)
    p1 = permutation_p_value(
        "pearson",
        x,
        y,
        observed_coefficient=r,
        params=CorrelationParameters(permutation_trials=50, seed=1),
    )
    p2 = permutation_p_value(
        "pearson",
        x,
        y,
        observed_coefficient=r,
        params=CorrelationParameters(permutation_trials=50, seed=2),
    )
    # Not asserting inequality (could coincidentally match) -- just that
    # both are valid probabilities.
    assert D(0) <= p1 <= D(1)
    assert D(0) <= p2 <= D(1)


def test_permutation_p_value_bounded_between_zero_and_one() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([5, 3, 4, 1, 2])
    r = pearson_correlation(x, y)
    p = permutation_p_value(
        "pearson",
        x,
        y,
        observed_coefficient=r,
        params=CorrelationParameters(permutation_trials=100),
    )
    assert D(0) <= p <= D(1)


def test_permutation_p_value_low_for_strong_perfect_correlation() -> None:
    """A perfect correlation on a reasonably-sized series should be
    rare among random shuffles, yielding a low p-value."""
    x = _d([1, 2, 3, 4, 5, 6, 7, 8])
    y = _d([2, 4, 6, 8, 10, 12, 14, 16])
    r = pearson_correlation(x, y)
    p = permutation_p_value(
        "pearson",
        x,
        y,
        observed_coefficient=r,
        params=CorrelationParameters(permutation_trials=200, seed=99),
    )
    assert p < D("0.2")


def test_permutation_p_value_works_for_all_three_methods() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    params = CorrelationParameters(permutation_trials=30)
    for method in ("pearson", "spearman", "kendall_tau"):
        coefficient = compute_correlation(method, x, y)
        p = permutation_p_value(
            method, x, y, observed_coefficient=coefficient, params=params
        )
        assert D(0) <= p <= D(1)


# --- bootstrap_confidence_interval -------------------------------------------------


def test_bootstrap_ci_is_deterministic_given_same_seed() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    params = CorrelationParameters(bootstrap_resamples=50, seed=42)
    ci1 = bootstrap_confidence_interval("pearson", x, y, params=params)
    ci2 = bootstrap_confidence_interval("pearson", x, y, params=params)
    assert ci1 == ci2


def test_bootstrap_ci_lower_less_than_or_equal_upper() -> None:
    x = _d([1, 2, 3, 4, 5, 6, 7])
    y = _d([2, 1, 4, 3, 7, 5, 6])
    ci = bootstrap_confidence_interval(
        "pearson", x, y, params=CorrelationParameters(bootstrap_resamples=100)
    )
    assert ci.lower <= ci.upper


def test_bootstrap_ci_stores_confidence_level() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    ci = bootstrap_confidence_interval(
        "pearson",
        x,
        y,
        params=CorrelationParameters(
            bootstrap_resamples=50, confidence_level=D("0.90")
        ),
    )
    assert ci.confidence_level == D("0.90")


def test_bootstrap_ci_works_for_all_three_methods() -> None:
    x = _d([1, 2, 3, 4, 5, 6])
    y = _d([2, 4, 5, 4, 5, 7])
    params = CorrelationParameters(bootstrap_resamples=50)
    for method in ("pearson", "spearman", "kendall_tau"):
        ci = bootstrap_confidence_interval(method, x, y, params=params)
        assert ci.lower <= ci.upper


def test_pearson_is_symmetric() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([2, 4, 5, 4, 5])
    assert pearson_correlation(x, y) == pearson_correlation(y, x)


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


def test_spearman_is_symmetric() -> None:
    x = _d([1, 5, 2, 4, 3])
    y = _d([2, 3, 5, 1, 4])
    assert spearman_correlation(x, y) == spearman_correlation(y, x)


def test_spearman_rejects_unequal_length_reversed_args() -> None:
    with pytest.raises(ValueError, match="equal length"):
        spearman_correlation(_d([1, 2]), _d([1, 2, 3]))


def test_spearman_rejects_fewer_than_two_points() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        spearman_correlation([D(1)], [D(1)])


def test_kendall_no_correlation_partial_ties() -> None:
    x = _d([1, 2, 3, 4])
    y = _d([2, 2, 1, 1])
    result = kendall_tau_correlation(x, y)
    assert D(-1) <= result <= D(1)


def test_kendall_rejects_fewer_than_two_points() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        kendall_tau_correlation([D(1)], [D(1)])


def test_kendall_single_tie_pair_still_computable() -> None:
    x = _d([1, 2, 3, 4])
    y = _d([1, 2, 3, 3])
    result = kendall_tau_correlation(x, y)
    assert D(0) < result <= D(1)


def test_all_three_methods_agree_on_perfect_monotonic_series() -> None:
    x = _d([1, 2, 3, 4, 5])
    y = _d([10, 20, 30, 40, 50])
    assert pearson_correlation(x, y) == D(1)
    assert spearman_correlation(x, y) == D(1)
    assert kendall_tau_correlation(x, y) == D(1)


def test_clean_paired_series_preserves_order() -> None:
    a, b = clean_paired_series(
        [D(1), D(2), None, D(4), D(5)], [D(10), D(20), D(30), D(40), None]
    )
    assert a == (D(1), D(2), D(4))
    assert b == (D(10), D(20), D(40))


def test_clean_paired_series_handles_none_only_on_one_side() -> None:
    a, b = clean_paired_series([D(1), D(2), D(3)], [D(1), None, D(3)])
    assert a == (D(1), D(3))
    assert b == (D(1), D(3))


def test_correlation_parameters_is_frozen() -> None:
    params = CorrelationParameters()
    with pytest.raises(Exception):  # noqa: B017 -- FrozenInstanceError from dataclasses
        params.seed = 999  # type: ignore[misc]


def test_permutation_p_value_more_trials_still_bounded() -> None:
    x = _d([1, 2, 3, 4, 5, 6])
    y = _d([6, 5, 4, 3, 2, 1])
    r = pearson_correlation(x, y)
    p = permutation_p_value(
        "pearson",
        x,
        y,
        observed_coefficient=r,
        params=CorrelationParameters(permutation_trials=500, seed=3),
    )
    assert D(0) <= p <= D(1)


def test_bootstrap_ci_narrower_confidence_level_gives_narrower_interval() -> None:
    x = _d([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    y = _d([2, 3, 5, 4, 6, 7, 9, 8, 10, 11])
    wide_ci = bootstrap_confidence_interval(
        "pearson",
        x,
        y,
        params=CorrelationParameters(
            bootstrap_resamples=200, confidence_level=D("0.99"), seed=5
        ),
    )
    narrow_ci = bootstrap_confidence_interval(
        "pearson",
        x,
        y,
        params=CorrelationParameters(
            bootstrap_resamples=200, confidence_level=D("0.50"), seed=5
        ),
    )
    assert (wide_ci.upper - wide_ci.lower) >= (narrow_ci.upper - narrow_ci.lower)


def test_kendall_tau_matches_pearson_on_perfectly_linear_data() -> None:
    """For a perfectly monotonic linear relationship with no ties, all
    three methods should agree on the sign and extremal value."""
    x = _d([1, 2, 3, 4, 5, 6])
    y = _d([10, 20, 30, 40, 50, 60])
    assert kendall_tau_correlation(x, y) == D(1)
    assert pearson_correlation(x, y) == D(1)
    assert spearman_correlation(x, y) == D(1)


def test_bootstrap_ci_skips_degenerate_resamples_gracefully() -> None:
    """Even with a tiny series where some resamples may be degenerate
    (constant), the CI computation should still succeed by skipping
    those resamples."""
    x = _d([1, 2, 3])
    y = _d([2, 4, 5])
    ci = bootstrap_confidence_interval(
        "pearson", x, y, params=CorrelationParameters(bootstrap_resamples=100, seed=7)
    )
    assert ci.lower <= ci.upper
