"""`discovery.validation` tests. Pure functions -- no database required."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.discovery.feature_experiments import (
    FeatureExperiment,
    FeatureSample,
    create_feature_experiment,
)
from aurum_core.discovery.validation import (
    MIN_HOLDOUT_SAMPLES,
    MIN_TRAINING_SAMPLES,
    MIN_VALIDATION_SAMPLES,
    check_bootstrap_analysis,
    check_cross_instrument,
    check_cross_regime,
    check_cross_timeframe,
    check_holdout,
    check_permutation_testing,
    check_training,
    check_validation,
    check_walk_forward,
    run_bootstrap_analysis,
    run_discovery_validation,
    run_permutation_test,
    split_train_validation,
)

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _samples(
    n: int, *, sign: int = 1, **overrides: object
) -> tuple[FeatureSample, ...]:
    return tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=Decimal(sign * i),
            observed_at=_T0 + timedelta(days=i),
            **overrides,  # type: ignore[arg-type]
        )
        for i in range(n)
    )


def _experiment(samples: tuple[FeatureSample, ...]) -> FeatureExperiment:
    return create_feature_experiment(
        experiment_id="exp",
        kind="single_feature",
        feature_ids=("entropy",),
        description="test",
        samples=samples,
    )


# --- Training / Validation -----------------------------------------------------


def test_split_train_validation_is_chronological() -> None:
    samples = _samples(10)
    train, validation = split_train_validation(samples, train_fraction=Decimal("0.7"))
    assert len(train) == 7
    assert len(validation) == 3
    assert train[-1].observed_at < validation[0].observed_at


def test_split_train_validation_rejects_out_of_range_fraction() -> None:
    with pytest.raises(ValueError, match="train_fraction"):
        split_train_validation(_samples(5), train_fraction=Decimal("1"))


def test_check_training_insufficient_below_minimum() -> None:
    result = check_training(_samples(MIN_TRAINING_SAMPLES - 1))
    assert result.verdict == "insufficient_evidence"


def test_check_training_proceeds_at_minimum() -> None:
    result = check_training(_samples(MIN_TRAINING_SAMPLES))
    assert result.verdict == "proceed"


def test_check_validation_insufficient_below_minimum() -> None:
    result = check_validation(_samples(MIN_VALIDATION_SAMPLES - 1))
    assert result.verdict == "insufficient_evidence"


def test_check_validation_proceeds_at_minimum() -> None:
    result = check_validation(_samples(MIN_VALIDATION_SAMPLES))
    assert result.verdict == "proceed"


# --- Walk-forward ----------------------------------------------------------------


def test_check_walk_forward_insufficient_when_no_windows_fit() -> None:
    result = check_walk_forward(
        start=_T0,
        end=_T0 + timedelta(days=1),
        train_span=timedelta(days=30),
        test_span=timedelta(days=10),
    )
    assert result.verdict == "insufficient_evidence"


def test_check_walk_forward_proceeds_when_windows_generated() -> None:
    result = check_walk_forward(
        start=_T0,
        end=_T0 + timedelta(days=100),
        train_span=timedelta(days=30),
        test_span=timedelta(days=10),
    )
    assert result.verdict == "proceed"
    assert "windows generated" in result.reasons[0]


# --- Holdout -----------------------------------------------------------------------


def test_check_holdout_insufficient_when_not_supplied() -> None:
    result = check_holdout(None)
    assert result.verdict == "insufficient_evidence"
    assert "not yet unlocked" in result.reasons[0]


def test_check_holdout_insufficient_below_minimum() -> None:
    result = check_holdout(_samples(MIN_HOLDOUT_SAMPLES - 1))
    assert result.verdict == "insufficient_evidence"


def test_check_holdout_proceeds_at_minimum() -> None:
    result = check_holdout(_samples(MIN_HOLDOUT_SAMPLES))
    assert result.verdict == "proceed"


# --- Permutation testing ------------------------------------------------------------


def test_permutation_test_is_reproducible_given_the_same_seed() -> None:
    experiment = _experiment(_samples(20, sign=1))
    result_a = run_permutation_test(
        experiment, feature_id="entropy", rng=SeededRng(seed=42), trial_count=50
    )
    result_b = run_permutation_test(
        experiment, feature_id="entropy", rng=SeededRng(seed=42), trial_count=50
    )
    assert result_a == result_b


def test_permutation_test_detects_a_strong_monotonic_relationship() -> None:
    experiment = _experiment(_samples(20, sign=1))
    result = run_permutation_test(
        experiment, feature_id="entropy", rng=SeededRng(seed=7), trial_count=200
    )
    assert result.observed_information_coefficient is not None
    assert result.observed_information_coefficient > Decimal("0.99")
    check = check_permutation_testing(result)
    assert check.verdict == "proceed"


def test_permutation_test_none_ic_reports_insufficient_evidence() -> None:
    constant_samples = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal("1")},
            outcome_r=Decimal(i),
            observed_at=_T0 + timedelta(days=i),
        )
        for i in range(10)
    )
    experiment = _experiment(constant_samples)
    result = run_permutation_test(
        experiment, feature_id="entropy", rng=SeededRng(seed=1), trial_count=20
    )
    assert result.p_value is None
    check = check_permutation_testing(result)
    assert check.verdict == "insufficient_evidence"


# --- Bootstrap analysis --------------------------------------------------------------


def test_bootstrap_analysis_none_on_empty_input() -> None:
    ci = run_bootstrap_analysis([], rng=SeededRng(seed=1))
    assert ci is None
    assert check_bootstrap_analysis(ci).verdict == "insufficient_evidence"


def test_bootstrap_analysis_proceeds_when_ci_clears_zero() -> None:
    outcomes = [Decimal("1")] * 30
    ci = run_bootstrap_analysis(outcomes, rng=SeededRng(seed=1), resample_count=200)
    assert ci is not None
    result = check_bootstrap_analysis(ci)
    assert result.verdict == "proceed"


def test_bootstrap_analysis_is_reproducible_given_the_same_seed() -> None:
    outcomes = [Decimal("1"), Decimal("-1"), Decimal("2"), Decimal("-2")] * 5
    ci_a = run_bootstrap_analysis(outcomes, rng=SeededRng(seed=99), resample_count=100)
    ci_b = run_bootstrap_analysis(outcomes, rng=SeededRng(seed=99), resample_count=100)
    assert ci_a == ci_b


# --- Cross-regime / cross-instrument / cross-timeframe -------------------------------


def test_check_cross_regime_insufficient_with_one_regime() -> None:
    experiment = _experiment(_samples(10, regime="bull_trend"))
    result = check_cross_regime(experiment, feature_id="entropy")
    assert result.verdict == "insufficient_evidence"


def test_check_cross_regime_proceeds_when_signs_agree() -> None:
    first = _samples(10, sign=1, regime="bull_trend")
    second = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=Decimal(i),
            observed_at=_T0 + timedelta(days=10 + i),
            regime="bear_trend",
        )
        for i in range(10)
    )
    experiment = _experiment(first + second)
    result = check_cross_regime(experiment, feature_id="entropy")
    assert result.verdict == "proceed"


def test_check_cross_instrument_revises_when_signs_disagree() -> None:
    positive = _samples(10, sign=1, instrument_class="forex")
    negative = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=Decimal(-i),
            observed_at=_T0 + timedelta(days=10 + i),
            instrument_class="metals",
        )
        for i in range(10)
    )
    experiment = _experiment(positive + negative)
    result = check_cross_instrument(experiment, feature_id="entropy")
    assert result.verdict == "revise"


def test_check_cross_timeframe_insufficient_with_a_single_timeframe() -> None:
    experiment = _experiment(_samples(10, timeframe="H1"))
    result = check_cross_timeframe(experiment, feature_id="entropy")
    assert result.verdict == "insufficient_evidence"


# --- Report assembly ------------------------------------------------------------------


def test_run_discovery_validation_overall_verdict_is_worst_of_its_methods() -> None:
    methods = (
        check_training(_samples(MIN_TRAINING_SAMPLES)),
        check_validation(_samples(1)),
    )
    report = run_discovery_validation(unit_id="unit-1", methods=methods)
    assert report.overall_verdict == "insufficient_evidence"


def test_run_discovery_validation_all_proceed_is_proceed() -> None:
    methods = (
        check_training(_samples(MIN_TRAINING_SAMPLES)),
        check_validation(_samples(MIN_VALIDATION_SAMPLES)),
    )
    report = run_discovery_validation(unit_id="unit-2", methods=methods)
    assert report.overall_verdict == "proceed"
