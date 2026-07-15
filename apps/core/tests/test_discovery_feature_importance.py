"""`discovery.feature_importance` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.discovery.feature_experiments import (
    FeatureExperiment,
    FeatureSample,
    create_feature_experiment,
)
from aurum_core.discovery.feature_importance import (
    compute_bin_analysis,
    compute_conditional_expectancy,
    compute_cross_instrument_stability,
    compute_feature_stability,
    compute_information_coefficient,
    compute_mutual_information_bits,
    compute_regime_dependence,
    compute_time_stability,
    group_samples_by,
)

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _experiment(
    samples: tuple[FeatureSample, ...], *, feature_id: str = "entropy"
) -> FeatureExperiment:
    return create_feature_experiment(
        experiment_id="exp",
        kind="single_feature",
        feature_ids=(feature_id,),
        description="test experiment",
        samples=samples,
    )


def _monotonic_samples(n: int, *, sign: int = 1) -> tuple[FeatureSample, ...]:
    return tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=Decimal(sign * i),
            observed_at=_T0 + timedelta(days=i),
        )
        for i in range(n)
    )


# --- Information Coefficient -------------------------------------------------------


def test_information_coefficient_perfect_positive_correlation() -> None:
    experiment = _experiment(_monotonic_samples(10, sign=1))
    ic = compute_information_coefficient(experiment, feature_id="entropy")
    assert ic == Decimal("1")


def test_information_coefficient_perfect_negative_correlation() -> None:
    experiment = _experiment(_monotonic_samples(10, sign=-1))
    ic = compute_information_coefficient(experiment, feature_id="entropy")
    assert ic == Decimal("-1")


def test_information_coefficient_none_below_two_samples() -> None:
    experiment = _experiment(_monotonic_samples(1))
    assert compute_information_coefficient(experiment, feature_id="entropy") is None


def test_information_coefficient_none_with_zero_feature_variance() -> None:
    samples = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal("5")},
            outcome_r=Decimal(i),
            observed_at=_T0 + timedelta(days=i),
        )
        for i in range(5)
    )
    experiment = _experiment(samples)
    assert compute_information_coefficient(experiment, feature_id="entropy") is None


def test_information_coefficient_rejects_unknown_feature_id() -> None:
    experiment = _experiment(_monotonic_samples(5))
    with pytest.raises(ValueError, match="feature_id"):
        compute_information_coefficient(experiment, feature_id="not_in_experiment")


# --- Mutual Information -------------------------------------------------------------


def test_mutual_information_is_zero_for_independent_variables() -> None:
    samples = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(x)},
            outcome_r=Decimal(y),
            observed_at=_T0 + timedelta(days=index),
        )
        for index, (x, y) in enumerate([(0, 0), (0, 1), (1, 0), (1, 1)])
    )
    experiment = _experiment(samples)
    mi = compute_mutual_information_bits(
        experiment,
        feature_id="entropy",
        feature_bucket_width=Decimal("1"),
        outcome_bucket_width=Decimal("1"),
    )
    assert mi is not None
    assert abs(mi) < Decimal("1e-20")


def test_mutual_information_is_one_bit_for_fully_determined_mapping() -> None:
    samples = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(x)},
            outcome_r=Decimal(y),
            observed_at=_T0 + timedelta(days=index),
        )
        for index, (x, y) in enumerate([(0, 0), (0, 0), (1, 5), (1, 5)])
    )
    experiment = _experiment(samples)
    mi = compute_mutual_information_bits(
        experiment,
        feature_id="entropy",
        feature_bucket_width=Decimal("1"),
        outcome_bucket_width=Decimal("1"),
    )
    assert mi is not None
    assert abs(mi - Decimal("1")) < Decimal("1e-20")


def test_mutual_information_none_with_fewer_than_two_buckets() -> None:
    samples = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal("1")},
            outcome_r=Decimal(i),
            observed_at=_T0 + timedelta(days=i),
        )
        for i in range(4)
    )
    experiment = _experiment(samples)
    assert compute_mutual_information_bits(experiment, feature_id="entropy") is None


# --- Conditional Expectancy / Bin Analysis ------------------------------------------


def test_bin_analysis_groups_by_fixed_width_bucket() -> None:
    samples = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i) / Decimal(10)},
            outcome_r=Decimal("1") if i % 2 == 0 else Decimal("-1"),
            observed_at=_T0 + timedelta(days=i),
        )
        for i in range(4)
    )
    experiment = _experiment(samples)
    bins = compute_bin_analysis(
        experiment, feature_id="entropy", bucket_width=Decimal("1")
    )
    assert len(bins) == 1
    assert bins[0].sample_count == 4


def test_conditional_expectancy_derived_from_bin_analysis() -> None:
    samples = (
        FeatureSample(
            feature_values={"entropy": Decimal("0")},
            outcome_r=Decimal("2"),
            observed_at=_T0,
        ),
        FeatureSample(
            feature_values={"entropy": Decimal("1")},
            outcome_r=Decimal("-2"),
            observed_at=_T0 + timedelta(days=1),
        ),
    )
    experiment = _experiment(samples)
    conditional = compute_conditional_expectancy(
        experiment, feature_id="entropy", bucket_width=Decimal("1")
    )
    assert conditional["0"] == Decimal("2")
    assert conditional["1"] == Decimal("-2")


def test_bin_analysis_rejects_non_positive_bucket_width() -> None:
    experiment = _experiment(_monotonic_samples(5))
    with pytest.raises(ValueError, match="bucket_width"):
        compute_bin_analysis(
            experiment, feature_id="entropy", bucket_width=Decimal("0")
        )


# --- Feature Stability / Time Stability ---------------------------------------------


def test_feature_stability_is_high_for_a_consistently_predictive_feature() -> None:
    experiment = _experiment(_monotonic_samples(20, sign=1))
    stability = compute_feature_stability(experiment, feature_id="entropy")
    assert stability is not None
    assert stability == Decimal("1")


def test_feature_stability_none_with_too_few_samples() -> None:
    experiment = _experiment(_monotonic_samples(2))
    assert compute_feature_stability(experiment, feature_id="entropy") is None


def test_time_stability_rejects_fold_count_below_two() -> None:
    experiment = _experiment(_monotonic_samples(10))
    with pytest.raises(ValueError, match="fold_count"):
        compute_time_stability(experiment, feature_id="entropy", fold_count=1)


def test_time_stability_is_high_for_a_consistently_predictive_feature() -> None:
    experiment = _experiment(_monotonic_samples(30, sign=1))
    stability = compute_time_stability(experiment, feature_id="entropy", fold_count=3)
    assert stability is not None
    assert stability == Decimal("1")


# --- Regime Dependence / Cross-Instrument Stability ---------------------------------


def test_regime_dependence_groups_unknown_separately() -> None:
    samples = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=Decimal(i),
            observed_at=_T0 + timedelta(days=i),
            regime=("bull_trend" if i < 5 else None),
        )
        for i in range(10)
    )
    experiment = _experiment(samples)
    dependence = compute_regime_dependence(experiment, feature_id="entropy")
    assert set(dependence) == {"bull_trend", "unknown"}


def test_cross_instrument_stability_groups_by_instrument_class() -> None:
    samples = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=Decimal(i),
            observed_at=_T0 + timedelta(days=i),
            instrument_class=("forex" if i < 5 else "metals"),
        )
        for i in range(10)
    )
    experiment = _experiment(samples)
    stability = compute_cross_instrument_stability(experiment, feature_id="entropy")
    assert set(stability) == {"forex", "metals"}
    assert stability["forex"] == Decimal("1")
    assert stability["metals"] == Decimal("1")


def test_group_samples_by_defaults_none_to_unknown() -> None:
    samples = tuple(
        FeatureSample(
            feature_values={"entropy": Decimal(i)},
            outcome_r=Decimal(i),
            observed_at=_T0 + timedelta(days=i),
            timeframe=None,
        )
        for i in range(3)
    )
    experiment = _experiment(samples)
    groups = group_samples_by(experiment, key="timeframe")
    assert set(groups) == {"unknown"}
    assert len(groups["unknown"]) == 3
