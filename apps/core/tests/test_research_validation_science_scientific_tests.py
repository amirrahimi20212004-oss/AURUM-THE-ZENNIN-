"""`research.validation_science.scientific_tests` tests -- pure, no
database.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.research.validation_science.scientific_tests import (
    KNOWN_SCIENTIFIC_TEST_TYPES,
    run_bootstrap_resampling,
    run_cross_validation,
    run_edge_decay_estimation,
    run_monte_carlo_equity_simulation,
    run_parameter_perturbation,
    run_regime_segmentation,
    run_rolling_window_validation,
    run_structural_break_detection,
    run_walk_forward_optimisation,
)

D = Decimal
_START = datetime(2020, 1, 1, tzinfo=UTC)
_END = datetime(2021, 1, 1, tzinfo=UTC)
_RETURNS = tuple(D(v) for v in ["1", "-0.5", "2", "-1", "0.5", "1.5", "-0.3", "0.8"])


def test_known_scientific_test_types_has_nine_entries() -> None:
    assert len(KNOWN_SCIENTIFIC_TEST_TYPES) == 9


def test_known_scientific_test_types_content() -> None:
    assert {
        "walk_forward_optimisation",
        "rolling_window_validation",
        "monte_carlo_equity_simulation",
        "bootstrap_resampling",
        "parameter_perturbation",
        "cross_validation",
        "regime_segmentation",
        "structural_break_detection",
        "edge_decay_estimation",
    } == KNOWN_SCIENTIFIC_TEST_TYPES


# --- 1. walk-forward optimisation -------------------------------------------------


def test_walk_forward_optimisation_generates_windows() -> None:
    result = run_walk_forward_optimisation(
        start=_START,
        end=_END,
        train_span=timedelta(days=90),
        test_span=timedelta(days=30),
    )
    assert result.window_count > 0
    assert result.consistency_score == D("1")


def test_walk_forward_optimisation_none_score_for_no_windows() -> None:
    result = run_walk_forward_optimisation(
        start=_START,
        end=_START + timedelta(days=1),
        train_span=timedelta(days=90),
        test_span=timedelta(days=30),
    )
    assert result.window_count == 0
    assert result.consistency_score is None


def test_walk_forward_optimisation_windows_are_train_test_separated() -> None:
    result = run_walk_forward_optimisation(
        start=_START,
        end=_END,
        train_span=timedelta(days=90),
        test_span=timedelta(days=30),
    )
    for window in result.windows:
        assert window.test_start == window.train_end


# --- 2. rolling window validation -------------------------------------------------


def test_rolling_window_validation_raises_for_nonpositive_window_size() -> None:
    with pytest.raises(ValueError, match="window_size"):
        run_rolling_window_validation(_RETURNS, window_size=0)


def test_rolling_window_validation_none_stability_below_two_windows() -> None:
    result = run_rolling_window_validation(_RETURNS, window_size=len(_RETURNS))
    assert result.stability_score is None


def test_rolling_window_validation_defined_stability_with_enough_windows() -> None:
    result = run_rolling_window_validation(_RETURNS, window_size=2)
    assert result.stability_score is not None
    assert D("0") <= result.stability_score <= D("1")


def test_rolling_window_validation_empty_returns_yields_no_windows() -> None:
    result = run_rolling_window_validation((), window_size=1)
    assert result.window_means == ()
    assert result.stability_score is None


# --- 3. monte carlo equity simulation -------------------------------------------------


def test_monte_carlo_equity_simulation_raises_for_empty_returns() -> None:
    with pytest.raises(ValueError):
        run_monte_carlo_equity_simulation((), rng=SeededRng(seed=1))


def test_monte_carlo_equity_simulation_deterministic_for_fixed_seed() -> None:
    result_a = run_monte_carlo_equity_simulation(
        _RETURNS, rng=SeededRng(seed=7), trial_count=50
    )
    result_b = run_monte_carlo_equity_simulation(
        _RETURNS, rng=SeededRng(seed=7), trial_count=50
    )
    assert result_a.worst_case_drawdown_r == result_b.worst_case_drawdown_r


def test_monte_carlo_equity_simulation_returns_requested_trial_count() -> None:
    result = run_monte_carlo_equity_simulation(
        _RETURNS, rng=SeededRng(seed=1), trial_count=25
    )
    assert result.trial_count == 25
    assert len(result.resampled_max_drawdowns) == 25


# --- 4. bootstrap resampling -------------------------------------------------


def test_bootstrap_resampling_raises_for_empty_values() -> None:
    with pytest.raises(ValueError):
        run_bootstrap_resampling((), rng=SeededRng(seed=1))


def test_bootstrap_resampling_deterministic_for_fixed_seed() -> None:
    interval_a = run_bootstrap_resampling(
        _RETURNS, rng=SeededRng(seed=3), resample_count=50
    )
    interval_b = run_bootstrap_resampling(
        _RETURNS, rng=SeededRng(seed=3), resample_count=50
    )
    assert interval_a.lower == interval_b.lower
    assert interval_a.upper == interval_b.upper


def test_bootstrap_resampling_interval_brackets_point_estimate_order() -> None:
    interval = run_bootstrap_resampling(
        _RETURNS, rng=SeededRng(seed=5), resample_count=200
    )
    assert interval.lower <= interval.upper


# --- 5. parameter perturbation -------------------------------------------------


def test_parameter_perturbation_empty_for_no_parameters() -> None:
    result = run_parameter_perturbation(
        (), max_fraction=D("0.1"), rng=SeededRng(seed=1)
    )
    assert result == ()


def test_parameter_perturbation_one_result_per_parameter() -> None:
    values = (D("1"), D("2"), D("3"))
    result = run_parameter_perturbation(
        values, max_fraction=D("0.1"), rng=SeededRng(seed=1)
    )
    assert len(result) == 3
    for original, perturbed in zip(values, result, strict=True):
        assert perturbed.base_value == original


def test_parameter_perturbation_deterministic_for_fixed_seed() -> None:
    values = (D("1"), D("2"))
    result_a = run_parameter_perturbation(
        values, max_fraction=D("0.2"), rng=SeededRng(seed=9)
    )
    result_b = run_parameter_perturbation(
        values, max_fraction=D("0.2"), rng=SeededRng(seed=9)
    )
    assert [r.perturbed_value for r in result_a] == [
        r.perturbed_value for r in result_b
    ]


# --- 6. cross validation -------------------------------------------------


def test_cross_validation_raises_for_nonpositive_fold_count() -> None:
    with pytest.raises(ValueError, match="fold_count"):
        run_cross_validation(_RETURNS, fold_count=0)


def test_cross_validation_empty_returns_yields_none_consistency() -> None:
    result = run_cross_validation((), fold_count=4)
    assert result.fold_means == ()
    assert result.consistency_score is None


def test_cross_validation_defined_with_enough_folds() -> None:
    result = run_cross_validation(_RETURNS, fold_count=4)
    assert result.consistency_score is not None
    assert D("0") <= result.consistency_score <= D("1")


def test_cross_validation_single_observation_returns_none_consistency() -> None:
    result = run_cross_validation((D("1"),), fold_count=4)
    assert len(result.fold_means) == 1
    assert result.consistency_score is None


# --- 7. regime segmentation -------------------------------------------------


def test_regime_segmentation_empty_for_no_returns() -> None:
    result = run_regime_segmentation((), regime_labels=())
    assert result.regime_means == {}
    assert result.robustness_score is None


def test_regime_segmentation_groups_unlabelled_as_unknown() -> None:
    result = run_regime_segmentation((D("1"), D("2")), regime_labels=())
    assert result.regime_counts == {"unknown": 2}


def test_regime_segmentation_groups_by_supplied_labels() -> None:
    result = run_regime_segmentation(
        (D("1"), D("-1"), D("2")), regime_labels=("trend", "trend", "range")
    )
    assert result.regime_counts == {"trend": 2, "range": 1}
    assert result.regime_means["range"] == D("2")


def test_regime_segmentation_robustness_is_fraction_of_positive_regimes() -> None:
    result = run_regime_segmentation(
        (D("1"), D("1"), D("-1")), regime_labels=("a", "a", "b")
    )
    assert result.robustness_score == D("2") / D("3")


# --- 8. structural break detection -------------------------------------------------


def test_structural_break_detection_none_below_four_observations() -> None:
    result = run_structural_break_detection((D("1"), D("2"), D("3")))
    assert result.normalized_shift is None
    assert result.break_detected is False


def test_structural_break_detection_zero_shift_for_zero_variance() -> None:
    result = run_structural_break_detection((D("1"), D("1"), D("1"), D("1")))
    assert result.normalized_shift == D("0")
    assert result.break_detected is False


def test_structural_break_detection_detects_large_shift() -> None:
    result = run_structural_break_detection(
        (D("0"), D("0.01"), D("-0.01"), D("100"), D("100.01"), D("99.99"))
    )
    assert result.break_detected is True
    assert result.normalized_shift is not None
    assert result.normalized_shift > D("1.0")


def test_structural_break_detection_no_break_for_stable_series() -> None:
    result = run_structural_break_detection(
        (D("1"), D("1.01"), D("0.99"), D("1"), D("1.02"), D("0.98"))
    )
    assert result.break_detected is False


# --- 9. edge decay estimation -------------------------------------------------


def test_edge_decay_estimation_none_when_baseline_missing() -> None:
    result = run_edge_decay_estimation(
        baseline_health_score=None, current_health_score=D("0.5"), edge_age_days=10
    )
    assert result.decay_rate_per_day is None


def test_edge_decay_estimation_none_when_current_missing() -> None:
    result = run_edge_decay_estimation(
        baseline_health_score=D("0.9"), current_health_score=None, edge_age_days=10
    )
    assert result.decay_rate_per_day is None


def test_edge_decay_estimation_none_when_age_not_positive() -> None:
    result = run_edge_decay_estimation(
        baseline_health_score=D("0.9"), current_health_score=D("0.5"), edge_age_days=0
    )
    assert result.decay_rate_per_day is None


def test_edge_decay_estimation_positive_for_declining_health() -> None:
    result = run_edge_decay_estimation(
        baseline_health_score=D("0.9"), current_health_score=D("0.5"), edge_age_days=10
    )
    assert result.decay_rate_per_day == D("0.04")


def test_edge_decay_estimation_negative_for_improving_health() -> None:
    result = run_edge_decay_estimation(
        baseline_health_score=D("0.5"), current_health_score=D("0.9"), edge_age_days=10
    )
    assert result.decay_rate_per_day is not None
    assert result.decay_rate_per_day < 0
