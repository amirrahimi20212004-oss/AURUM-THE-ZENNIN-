"""`discovery.feature_experiments` tests. Pure functions -- no database
required.
"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.discovery.feature_experiments import (
    FeatureExperiment,
    FeatureExperimentError,
    FeatureSample,
    create_feature_experiment,
)

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _sample(index: int, **overrides: object) -> FeatureSample:
    base: dict[str, object] = {
        "feature_values": {"entropy": Decimal(index)},
        "outcome_r": Decimal("1"),
        "observed_at": _T0,
    }
    base.update(overrides)
    return FeatureSample(**base)  # type: ignore[arg-type]


def test_feature_sample_requires_at_least_one_feature_value() -> None:
    with pytest.raises(FeatureExperimentError):
        FeatureSample(feature_values={}, outcome_r=Decimal("1"), observed_at=_T0)


def test_feature_sample_rejects_out_of_scope_instrument_class() -> None:
    with pytest.raises(FeatureExperimentError):
        _sample(0, instrument_class="crypto")


def test_feature_sample_accepts_in_scope_instrument_class() -> None:
    sample = _sample(0, instrument_class="forex")
    assert sample.instrument_class == "forex"


def test_single_feature_experiment_requires_exactly_one_feature_id() -> None:
    with pytest.raises(FeatureExperimentError):
        create_feature_experiment(
            experiment_id="exp-1",
            kind="single_feature",
            feature_ids=("entropy", "hawkes"),
            description="test",
            samples=(),
        )


def test_feature_pair_experiment_requires_exactly_two_feature_ids() -> None:
    with pytest.raises(FeatureExperimentError):
        create_feature_experiment(
            experiment_id="exp-2",
            kind="feature_pair",
            feature_ids=("entropy",),
            description="test",
            samples=(),
        )


def test_feature_ids_must_not_contain_duplicates() -> None:
    with pytest.raises(FeatureExperimentError):
        create_feature_experiment(
            experiment_id="exp-3",
            kind="feature_pair",
            feature_ids=("entropy", "entropy"),
            description="test",
            samples=(),
        )


def test_unknown_kind_is_rejected() -> None:
    with pytest.raises(FeatureExperimentError):
        FeatureExperiment(
            experiment_id="exp-4",
            kind="not_a_real_kind",  # type: ignore[arg-type]
            feature_ids=("entropy",),
            description="test",
            samples=(),
        )


def test_sample_missing_a_required_feature_value_is_rejected() -> None:
    samples = (_sample(0, feature_values={"other_feature": Decimal("1")}),)
    with pytest.raises(FeatureExperimentError):
        create_feature_experiment(
            experiment_id="exp-5",
            kind="single_feature",
            feature_ids=("entropy",),
            description="test",
            samples=samples,
        )


def test_empty_experiment_id_is_rejected() -> None:
    with pytest.raises(FeatureExperimentError):
        create_feature_experiment(
            experiment_id="  ",
            kind="single_feature",
            feature_ids=("entropy",),
            description="test",
            samples=(),
        )


def test_valid_single_feature_experiment_constructs() -> None:
    experiment = create_feature_experiment(
        experiment_id="exp-ok",
        kind="single_feature",
        feature_ids=("entropy",),
        description="Does entropy predict anything?",
        samples=(_sample(0), _sample(1)),
    )
    assert experiment.kind == "single_feature"
    assert len(experiment.samples) == 2


def test_valid_feature_interaction_experiment_constructs() -> None:
    samples = (
        FeatureSample(
            feature_values={"entropy": Decimal("1"), "hawkes": Decimal("2")},
            outcome_r=Decimal("0.5"),
            observed_at=_T0,
        ),
    )
    experiment = create_feature_experiment(
        experiment_id="exp-interaction",
        kind="feature_interaction",
        feature_ids=("entropy", "hawkes"),
        description="Do entropy and hawkes volatility interact?",
        samples=samples,
    )
    assert experiment.feature_ids == ("entropy", "hawkes")
