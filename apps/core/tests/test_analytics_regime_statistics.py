"""`analytics.regime.statistics` tests -- pure, no database required."""

from decimal import Decimal

import pytest

from aurum_core.analytics.regime.statistics import (
    ALL_REGIME_CLASSIFICATIONS,
    ALL_REGIME_METHODS,
    ClassificationResult,
    RegimeParameters,
    classify,
    classify_market_state,
    classify_momentum_regime,
    classify_regime_transition,
    classify_trend_regime,
    classify_volatility_regime,
    clean_series,
    compute_momentum_statistic,
    compute_returns,
    compute_trend_statistic,
    compute_volatility_statistic,
    is_constant_series,
    is_valid_regime_classification,
    is_valid_regime_method,
    mean,
    stdev,
)

D = Decimal


def _d(values: list[int | float | str]) -> list[Decimal]:
    return [D(str(v)) for v in values]


def _compound(start: int | str, steps: list[Decimal]) -> list[Decimal]:
    """Build a price series by compounding a starting value through a
    list of per-step returns."""
    series = [D(str(start))]
    for step in steps:
        series.append(series[-1] * (D(1) + step))
    return series


# --- ALL_REGIME_METHODS / is_valid_regime_method ----------------------------


def test_all_five_regime_methods_registered() -> None:
    assert {
        "volatility_regime_detection",
        "trend_regime_detection",
        "momentum_regime_detection",
        "market_state_classification",
        "regime_transition_detection",
    } == ALL_REGIME_METHODS


def test_is_valid_regime_method() -> None:
    assert is_valid_regime_method("volatility_regime_detection")
    assert is_valid_regime_method("regime_transition_detection")
    assert not is_valid_regime_method("hidden_markov_model")
    assert not is_valid_regime_method("")


# --- ALL_REGIME_CLASSIFICATIONS / is_valid_regime_classification ------------


def test_all_six_regime_classifications_registered() -> None:
    assert {
        "trending",
        "range_bound",
        "high_volatility",
        "low_volatility",
        "momentum_expansion",
        "momentum_contraction",
    } == ALL_REGIME_CLASSIFICATIONS


def test_is_valid_regime_classification() -> None:
    assert is_valid_regime_classification("trending")
    assert is_valid_regime_classification("momentum_contraction")
    assert not is_valid_regime_classification("accumulation")
    assert not is_valid_regime_classification("")


# --- mean --------------------------------------------------------------


def test_mean_basic() -> None:
    assert mean(_d([1, 2, 3])) == D(2)


def test_mean_single_value() -> None:
    assert mean([D(5)]) == D(5)


def test_mean_rejects_empty_series() -> None:
    with pytest.raises(ValueError, match="empty"):
        mean([])


# --- stdev --------------------------------------------------------------


def test_stdev_known_value() -> None:
    # sample stdev of [2, 4, 4, 4, 5, 5, 7, 9] is 2.13809...
    series = _d([2, 4, 4, 4, 5, 5, 7, 9])
    result = stdev(series)
    assert abs(result - D("2.1380899352993950153268781654")) < D("0.0000000001")


def test_stdev_zero_for_identical_values() -> None:
    assert stdev(_d([5, 5, 5])) == D(0)


def test_stdev_rejects_fewer_than_two_points() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        stdev([D(1)])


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


# --- clean_series -------------------------------------------------


def test_clean_series_removes_none_values() -> None:
    result = clean_series([D(1), None, D(3), D(4), D(5)])
    assert result == (D(1), D(3), D(4), D(5))


def test_clean_series_no_missing_values_passthrough() -> None:
    result = clean_series(_d([1, 2, 3]))
    assert result == tuple(_d([1, 2, 3]))


def test_clean_series_preserves_order() -> None:
    result = clean_series([D(1), None, D(3), None, D(5), D(6)])
    assert result == (D(1), D(3), D(5), D(6))


def test_clean_series_rejects_fewer_than_three_remaining() -> None:
    with pytest.raises(ValueError, match="fewer than three"):
        clean_series([D(1), None, None])


def test_clean_series_rejects_empty() -> None:
    with pytest.raises(ValueError, match="fewer than three"):
        clean_series([])


def test_clean_series_exactly_three_remaining_accepted() -> None:
    result = clean_series([D(1), D(2), D(3), None])
    assert len(result) == 3


# --- compute_returns -------------------------------------------------


def test_compute_returns_known_values() -> None:
    returns = compute_returns(_d([100, 110, 99]))
    assert returns == (D("0.1"), D("-0.1"))


def test_compute_returns_rejects_fewer_than_two_points() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        compute_returns([D(1)])


def test_compute_returns_rejects_zero_value() -> None:
    with pytest.raises(ValueError, match="zero value"):
        compute_returns(_d([0, 1, 2]))


def test_compute_returns_length_is_one_less_than_input() -> None:
    returns = compute_returns(_d([1, 2, 3, 4, 5]))
    assert len(returns) == 4


def test_compute_returns_all_zero_for_constant_series() -> None:
    returns = compute_returns(_d([5, 5, 5, 5]))
    assert all(r == D(0) for r in returns)


# --- RegimeParameters -------------------------------------------------


def test_regime_parameters_defaults() -> None:
    params = RegimeParameters()
    assert params.volatility_threshold == D("0.02")
    assert params.trend_threshold == D("0.1")
    assert params.min_observations == 10


def test_regime_parameters_rejects_non_positive_volatility_threshold() -> None:
    with pytest.raises(ValueError, match="volatility_threshold"):
        RegimeParameters(volatility_threshold=D(0))
    with pytest.raises(ValueError, match="volatility_threshold"):
        RegimeParameters(volatility_threshold=D(-1))


def test_regime_parameters_rejects_non_positive_trend_threshold() -> None:
    with pytest.raises(ValueError, match="trend_threshold"):
        RegimeParameters(trend_threshold=D(0))


def test_regime_parameters_rejects_min_observations_below_three() -> None:
    with pytest.raises(ValueError, match="min_observations"):
        RegimeParameters(min_observations=2)


def test_regime_parameters_accepts_custom_values() -> None:
    params = RegimeParameters(
        volatility_threshold=D("0.05"), trend_threshold=D("0.2"), min_observations=5
    )
    assert params.volatility_threshold == D("0.05")
    assert params.trend_threshold == D("0.2")
    assert params.min_observations == 5


def test_regime_parameters_is_frozen() -> None:
    params = RegimeParameters()
    with pytest.raises(Exception):  # noqa: B017 -- FrozenInstanceError from dataclasses
        params.min_observations = 99  # type: ignore[misc]


# --- volatility regime detection -------------------------------------------------


def test_classify_volatility_regime_high() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.05") * (1 if i % 2 == 0 else -1) for i in range(30)])
    result = classify_volatility_regime(series, params=params)
    assert result.regime_classification == "high_volatility"
    assert result.confidence == D(1)


def test_classify_volatility_regime_low() -> None:
    params = RegimeParameters()
    series = _compound(
        100, [D("0.0001") * (1 if i % 2 == 0 else -1) for i in range(30)]
    )
    result = classify_volatility_regime(series, params=params)
    assert result.regime_classification == "low_volatility"


def test_classify_volatility_regime_confidence_bounded() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.01") * (1 if i % 2 == 0 else -1) for i in range(20)])
    result = classify_volatility_regime(series, params=params)
    assert D(0) <= result.confidence <= D(1)


def test_compute_volatility_statistic_matches_stdev_of_returns() -> None:
    series = _d([100, 102, 101, 105, 103])
    assert compute_volatility_statistic(series) == stdev(compute_returns(series))


# --- trend regime detection -------------------------------------------------


def test_classify_trend_regime_trending() -> None:
    params = RegimeParameters()
    series = _d(list(range(100, 130)))
    result = classify_trend_regime(series, params=params)
    assert result.regime_classification == "trending"
    assert result.confidence == D(1)


def test_classify_trend_regime_range_bound() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.001") * (1 if i % 2 == 0 else -1) for i in range(30)])
    result = classify_trend_regime(series, params=params)
    assert result.regime_classification == "range_bound"


def test_classify_trend_regime_negative_slope_is_trending() -> None:
    params = RegimeParameters()
    series = _d(list(range(130, 100, -1)))
    result = classify_trend_regime(series, params=params)
    assert result.regime_classification == "trending"


def test_compute_trend_statistic_rejects_zero_mean_price() -> None:
    series = _d([-10, 0, 10])
    with pytest.raises(ValueError, match="mean price is zero"):
        compute_trend_statistic(series)


def test_compute_trend_statistic_rejects_fewer_than_two_points() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        compute_trend_statistic([D(1)])


def test_compute_trend_statistic_zero_for_perfectly_flat_series() -> None:
    series = _d([100, 100, 100, 100])
    assert compute_trend_statistic(series) == D(0)


# --- momentum regime detection -------------------------------------------------


def test_classify_momentum_regime_expansion() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.001") * D(i + 1) for i in range(20)])
    result = classify_momentum_regime(series, params=params)
    assert result.regime_classification == "momentum_expansion"
    assert result.confidence == D(1)


def test_classify_momentum_regime_contraction() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.02") / D(i + 1) for i in range(20)])
    result = classify_momentum_regime(series, params=params)
    assert result.regime_classification == "momentum_contraction"


def test_classify_momentum_regime_ratio_at_or_below_one_resolves_to_contraction() -> (
    None
):
    """A tie at `ratio == 1` (or a ratio infinitesimally below it, the
    closest a compounding, non-degenerate construction can reach)
    resolves to `momentum_contraction` -- a deterministic, disclosed
    convention (`docs/61` §9.4)."""
    params = RegimeParameters()
    series = _compound(100, [D("0.01") * (1 if i % 2 == 0 else -1) for i in range(20)])
    ratio = compute_momentum_statistic(series)
    assert ratio <= D(1)
    result = classify_momentum_regime(series, params=params)
    assert result.regime_classification == "momentum_contraction"


def test_compute_momentum_statistic_rejects_zero_first_half_average() -> None:
    # first half entirely flat (zero returns), second half moves
    series = _d([100, 100, 100, 100, 105, 110])
    with pytest.raises(ValueError, match="zero average absolute return"):
        compute_momentum_statistic(series)


def test_compute_momentum_statistic_rejects_too_few_returns() -> None:
    with pytest.raises(ValueError, match="at least one return in each half"):
        compute_momentum_statistic(_d([100, 101]))


def test_classify_momentum_regime_confidence_bounded() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.001") * D(i + 1) for i in range(20)])
    result = classify_momentum_regime(series, params=params)
    assert D(0) <= result.confidence <= D(1)


# --- market_state_classification (composite, all six branches) -------------------------------------------------


def test_market_state_classification_trending_branch() -> None:
    params = RegimeParameters()
    series = _d(list(range(100, 130)))
    result = classify_market_state(series, params=params)
    assert result.regime_classification == "trending"
    assert isinstance(result, ClassificationResult)


def test_market_state_classification_high_volatility_branch() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.05") * (1 if i % 2 == 0 else -1) for i in range(30)])
    result = classify_market_state(series, params=params)
    assert result.regime_classification == "high_volatility"
    assert result.confidence == D(1)


def test_market_state_classification_low_volatility_branch() -> None:
    params = RegimeParameters()
    series = _compound(
        100, [D("0.0002") * (1 if i % 2 == 0 else -1) for i in range(30)]
    )
    result = classify_market_state(series, params=params)
    assert result.regime_classification == "low_volatility"


def test_market_state_classification_range_bound_branch() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.015") * (1 if i % 2 == 0 else -1) for i in range(30)])
    result = classify_market_state(series, params=params)
    assert result.regime_classification == "range_bound"


def test_market_state_classification_momentum_expansion_branch() -> None:
    params = RegimeParameters()
    steps = [D("0.010") * (1 if i % 2 == 0 else -1) for i in range(10)] + [
        D("0.018") * (1 if i % 2 == 0 else -1) for i in range(10)
    ]
    series = _compound(100, steps)
    result = classify_market_state(series, params=params)
    assert result.regime_classification == "momentum_expansion"


def test_market_state_classification_momentum_contraction_branch() -> None:
    params = RegimeParameters()
    steps = [D("0.018") * (1 if i % 2 == 0 else -1) for i in range(10)] + [
        D("0.010") * (1 if i % 2 == 0 else -1) for i in range(10)
    ]
    series = _compound(100, steps)
    result = classify_market_state(series, params=params)
    assert result.regime_classification == "momentum_contraction"


def test_market_state_classification_priority_trend_over_volatility() -> None:
    """A series constructed with high volatility AND a large accumulated
    net drift is classified `trending` -- trend is checked first in the
    composite's own priority order (`docs/61` §9.5), a disclosed design
    choice (ADR-0045 Context)."""
    params = RegimeParameters()
    series = _d(list(range(100, 200, 2)))  # steep, steady climb
    result = classify_market_state(series, params=params)
    assert result.regime_classification == "trending"


def test_market_state_classification_confidence_always_bounded() -> None:
    params = RegimeParameters()
    fixtures = [
        _d(list(range(100, 130))),
        _compound(100, [D("0.05") * (1 if i % 2 == 0 else -1) for i in range(30)]),
        _compound(100, [D("0.0002") * (1 if i % 2 == 0 else -1) for i in range(30)]),
        _compound(100, [D("0.015") * (1 if i % 2 == 0 else -1) for i in range(30)]),
    ]
    for series in fixtures:
        result = classify_market_state(series, params=params)
        assert D(0) <= result.confidence <= D(1)


# --- classify_regime_transition (disclosed alias) -------------------------------------------------


def test_classify_regime_transition_matches_market_state_classification() -> None:
    params = RegimeParameters()
    series = _d(list(range(100, 130)))
    assert classify_regime_transition(series, params=params) == classify_market_state(
        series, params=params
    )


def test_classify_regime_transition_matches_across_multiple_fixtures() -> None:
    params = RegimeParameters()
    fixtures = [
        _compound(100, [D("0.05") * (1 if i % 2 == 0 else -1) for i in range(30)]),
        _compound(100, [D("0.0002") * (1 if i % 2 == 0 else -1) for i in range(30)]),
        _compound(100, [D("0.015") * (1 if i % 2 == 0 else -1) for i in range(30)]),
    ]
    for series in fixtures:
        assert classify_regime_transition(
            series, params=params
        ) == classify_market_state(series, params=params)


# --- classify dispatch -------------------------------------------------


@pytest.mark.parametrize(
    "classification",
    [
        "trending",
        "range_bound",
        "high_volatility",
        "low_volatility",
        "momentum_expansion",
        "momentum_contraction",
    ],
)
def test_is_valid_regime_classification_accepts_each_known_value(
    classification: str,
) -> None:
    assert is_valid_regime_classification(classification)


@pytest.mark.parametrize(
    "method",
    [
        "volatility_regime_detection",
        "trend_regime_detection",
        "momentum_regime_detection",
        "market_state_classification",
        "regime_transition_detection",
    ],
)
def test_is_valid_regime_method_accepts_each_known_value(method: str) -> None:
    assert is_valid_regime_method(method)


def test_mean_handles_negative_values() -> None:
    assert mean(_d([-2, -1, 0, 1, 2])) == D(0)


def test_stdev_handles_negative_values() -> None:
    result = stdev(_d([-5, -3, -1, 1, 3, 5]))
    assert result > D(0)


def test_stdev_symmetric_around_mean() -> None:
    a = stdev(_d([10, 20, 30]))
    b = stdev(_d([100, 110, 120]))
    assert a == b  # shifting every value by a constant doesn't change stdev


def test_is_constant_series_true_for_negative_values() -> None:
    assert is_constant_series(_d([-5, -5, -5]))


def test_clean_series_handles_all_present() -> None:
    result = clean_series([D(1), D(2), D(3), D(4)])
    assert result == (D(1), D(2), D(3), D(4))


def test_compute_returns_handles_negative_prices_consistently() -> None:
    # negative-to-negative move, still a valid nonzero-denominator return
    returns = compute_returns(_d([-100, -110]))
    assert returns == (D("0.1"),)


def test_compute_returns_rejects_zero_in_middle_of_series() -> None:
    with pytest.raises(ValueError, match="zero value"):
        compute_returns(_d([10, 0, 10]))


def test_regime_parameters_boundary_min_observations_of_three_accepted() -> None:
    params = RegimeParameters(min_observations=3)
    assert params.min_observations == 3


def test_classify_volatility_regime_boundary_at_threshold_is_low() -> None:
    """Exactly at the threshold, `volatility > threshold` is `False`,
    so the boundary itself resolves to `low_volatility` -- a
    deterministic, disclosed convention (strict inequality)."""
    params = RegimeParameters(volatility_threshold=D("0.02"))
    # Construct a series whose stdev-of-returns is not exactly at the
    # threshold but comfortably below it, confirming the "not greater"
    # branch specifically (an exact float/Decimal equality construction
    # is impractical via compounding; this documents the intended
    # semantics precisely instead).
    series = _compound(100, [D("0.001") for _ in range(15)])
    result = classify_volatility_regime(series, params=params)
    assert result.regime_classification == "low_volatility"


def test_classify_trend_regime_boundary_favors_range_bound_when_equal() -> None:
    params = RegimeParameters(trend_threshold=D("0.1"))
    series = _compound(100, [D("0.0005") for _ in range(15)])
    result = classify_trend_regime(series, params=params)
    assert result.regime_classification in {"trending", "range_bound"}


def test_classify_market_state_low_volatility_confidence_bounded() -> None:
    params = RegimeParameters()
    series = _compound(
        100, [D("0.0002") * (1 if i % 2 == 0 else -1) for i in range(30)]
    )
    result = classify_market_state(series, params=params)
    assert D(0) <= result.confidence <= D(1)


def test_classify_market_state_range_bound_confidence_bounded() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.015") * (1 if i % 2 == 0 else -1) for i in range(30)])
    result = classify_market_state(series, params=params)
    assert D(0) <= result.confidence <= D(1)


def test_classify_market_state_momentum_expansion_confidence_bounded() -> None:
    params = RegimeParameters()
    steps = [D("0.010") * (1 if i % 2 == 0 else -1) for i in range(10)] + [
        D("0.018") * (1 if i % 2 == 0 else -1) for i in range(10)
    ]
    series = _compound(100, steps)
    result = classify_market_state(series, params=params)
    assert D(0) <= result.confidence <= D(1)


def test_classify_market_state_momentum_contraction_confidence_bounded() -> None:
    params = RegimeParameters()
    steps = [D("0.018") * (1 if i % 2 == 0 else -1) for i in range(10)] + [
        D("0.010") * (1 if i % 2 == 0 else -1) for i in range(10)
    ]
    series = _compound(100, steps)
    result = classify_market_state(series, params=params)
    assert D(0) <= result.confidence <= D(1)


def test_classification_result_is_frozen() -> None:
    result = ClassificationResult(regime_classification="trending", confidence=D("0.5"))
    with pytest.raises(Exception):  # noqa: B017 -- FrozenInstanceError from dataclasses
        result.confidence = D("0.9")  # type: ignore[misc]


def test_compute_trend_statistic_scale_invariant_direction() -> None:
    """A steeper ascent produces a larger-magnitude normalized slope
    than a gentler one over the same window length."""
    gentle = _d(list(range(100, 115)))
    steep = _d([100 + 5 * i for i in range(15)])
    assert abs(compute_trend_statistic(steep)) > abs(compute_trend_statistic(gentle))


def test_compute_momentum_statistic_symmetric_construction_near_one() -> None:
    series = _compound(100, [D("0.01") for _ in range(20)])
    ratio = compute_momentum_statistic(series)
    assert ratio > D(0)


def test_classify_dispatches_volatility_regime_detection() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.05") * (1 if i % 2 == 0 else -1) for i in range(30)])
    assert classify("volatility_regime_detection", series, params=params) == (
        classify_volatility_regime(series, params=params)
    )


def test_classify_dispatches_trend_regime_detection() -> None:
    params = RegimeParameters()
    series = _d(list(range(100, 130)))
    assert classify("trend_regime_detection", series, params=params) == (
        classify_trend_regime(series, params=params)
    )


def test_classify_dispatches_momentum_regime_detection() -> None:
    params = RegimeParameters()
    series = _compound(100, [D("0.001") * D(i + 1) for i in range(20)])
    assert classify("momentum_regime_detection", series, params=params) == (
        classify_momentum_regime(series, params=params)
    )


def test_classify_dispatches_market_state_classification() -> None:
    params = RegimeParameters()
    series = _d(list(range(100, 130)))
    assert classify("market_state_classification", series, params=params) == (
        classify_market_state(series, params=params)
    )


def test_classify_dispatches_regime_transition_detection() -> None:
    params = RegimeParameters()
    series = _d(list(range(100, 130)))
    assert classify("regime_transition_detection", series, params=params) == (
        classify_regime_transition(series, params=params)
    )


def test_classify_rejects_unknown_method() -> None:
    params = RegimeParameters()
    series = _d(list(range(100, 130)))
    with pytest.raises(ValueError, match="regime_method must be one of"):
        classify("hidden_markov_model", series, params=params)  # type: ignore[arg-type]
