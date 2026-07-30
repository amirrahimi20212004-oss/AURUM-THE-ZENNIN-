"""Concrete implementations of `validation_evidence_engine.interfaces`'s
six named `Protocol`s (`docs/75` §10, ADR-0059) -- Milestone 29's
deliberately deferred seam, fulfilled here."""

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.validation_evidence_engine.interfaces import (
    CrossValidator,
    OutOfSampleValidator,
    RobustnessValidator,
    StabilityValidator,
    StatisticalValidator,
    ValidationOutcome,
    WalkForwardValidator,
)
from aurum_core.validation_intelligence.protocols import (
    CrossValidatorImpl,
    OutOfSampleValidatorImpl,
    RobustnessValidatorImpl,
    StabilityValidatorImpl,
    StatisticalValidatorImpl,
    WalkForwardValidatorImpl,
)
from support.validation_intelligence_fixtures import D

_ALTERNATING = tuple(D(str(v)) for v in ([2, -1] * 20))


# --- structural conformance: each Impl genuinely satisfies its Protocol -------------


def test_statistical_validator_impl_satisfies_the_protocol() -> None:
    assert isinstance(StatisticalValidatorImpl(), StatisticalValidator)


def test_robustness_validator_impl_satisfies_the_protocol() -> None:
    assert isinstance(RobustnessValidatorImpl(), RobustnessValidator)


def test_walk_forward_validator_impl_satisfies_the_protocol() -> None:
    assert isinstance(WalkForwardValidatorImpl(), WalkForwardValidator)


def test_cross_validator_impl_satisfies_the_protocol() -> None:
    assert isinstance(CrossValidatorImpl(), CrossValidator)


def test_out_of_sample_validator_impl_satisfies_the_protocol() -> None:
    assert isinstance(OutOfSampleValidatorImpl(), OutOfSampleValidator)


def test_stability_validator_impl_satisfies_the_protocol() -> None:
    assert isinstance(StabilityValidatorImpl(rng=SeededRng(seed=1)), StabilityValidator)


# --- StatisticalValidatorImpl --------------------------------------------------


def test_statistical_validator_returns_a_validation_outcome() -> None:
    outcome = StatisticalValidatorImpl().validate(_ALTERNATING)
    assert isinstance(outcome, ValidationOutcome)


def test_statistical_validator_fails_a_thin_sample() -> None:
    outcome = StatisticalValidatorImpl().validate((D("1"), D("2")))
    assert not outcome.passed


def test_statistical_validator_passes_an_adequate_sample() -> None:
    outcome = StatisticalValidatorImpl(minimum_sample_size=5).validate(_ALTERNATING)
    assert outcome.passed


def test_statistical_validator_reports_sample_size() -> None:
    outcome = StatisticalValidatorImpl().validate(_ALTERNATING)
    assert outcome.sample_size == len(_ALTERNATING)


def test_statistical_validator_custom_floor_is_honoured() -> None:
    outcome = StatisticalValidatorImpl(minimum_sample_size=100).validate(_ALTERNATING)
    assert not outcome.passed


# --- RobustnessValidatorImpl ----------------------------------------------------


def test_robustness_validator_returns_a_validation_outcome() -> None:
    outcome = RobustnessValidatorImpl().validate(_ALTERNATING)
    assert isinstance(outcome, ValidationOutcome)


def test_robustness_validator_reports_sample_size() -> None:
    outcome = RobustnessValidatorImpl().validate(_ALTERNATING)
    assert outcome.sample_size == len(_ALTERNATING)


def test_robustness_validator_handles_empty_sample() -> None:
    outcome = RobustnessValidatorImpl().validate(())
    assert not outcome.passed


# --- WalkForwardValidatorImpl ----------------------------------------------------


def test_walk_forward_validator_returns_a_validation_outcome() -> None:
    outcome = WalkForwardValidatorImpl().validate(_ALTERNATING)
    assert isinstance(outcome, ValidationOutcome)


def test_walk_forward_validator_passes_on_positive_sharpe() -> None:
    positive = tuple(D(str(v)) for v in [1, 2, 1, 2] * 10)
    outcome = WalkForwardValidatorImpl().validate(positive)
    assert outcome.passed


def test_walk_forward_validator_fails_on_negative_sharpe() -> None:
    negative = tuple(D(str(v)) for v in [-1, -2, -1, -2] * 10)
    outcome = WalkForwardValidatorImpl().validate(negative)
    assert not outcome.passed


# --- CrossValidatorImpl -----------------------------------------------------------


def test_cross_validator_returns_a_validation_outcome() -> None:
    outcome = CrossValidatorImpl().validate(_ALTERNATING)
    assert isinstance(outcome, ValidationOutcome)


def test_cross_validator_reports_sample_size() -> None:
    outcome = CrossValidatorImpl().validate(_ALTERNATING)
    assert outcome.sample_size == len(_ALTERNATING)


@pytest.mark.parametrize("fold_count", [2, 4, 5])
def test_cross_validator_fold_count_is_honoured(fold_count: int) -> None:
    outcome = CrossValidatorImpl(fold_count=fold_count).validate(_ALTERNATING)
    assert str(fold_count) in outcome.notes


# --- OutOfSampleValidatorImpl ------------------------------------------------------


def test_out_of_sample_validator_returns_a_validation_outcome() -> None:
    positive = tuple(D(str(v)) for v in [1, 2] * 10)
    outcome = OutOfSampleValidatorImpl().validate(positive, positive)
    assert isinstance(outcome, ValidationOutcome)


def test_out_of_sample_validator_reports_the_combined_sample_size() -> None:
    in_sample = tuple(D(str(v)) for v in [1, 2] * 5)
    out_of_sample = tuple(D(str(v)) for v in [1, 2] * 3)
    outcome = OutOfSampleValidatorImpl().validate(in_sample, out_of_sample)
    assert outcome.sample_size == len(in_sample) + len(out_of_sample)


def test_out_of_sample_validator_notes_degradation() -> None:
    """A flat out-of-sample series has zero variance and an undefined
    Sharpe ratio (`None`), not a low one -- both legs must still vary
    for the comparison to be meaningful."""
    in_sample = tuple(D(str(v)) for v in [5, 6] * 10)
    out_of_sample = tuple(D(str(v)) for v in [1, 2] * 10)
    outcome = OutOfSampleValidatorImpl().validate(in_sample, out_of_sample)
    assert "degraded" in outcome.notes


def test_out_of_sample_validator_does_not_note_degradation_when_absent() -> None:
    flat = tuple(D(str(v)) for v in [1, 1] * 10)
    outcome = OutOfSampleValidatorImpl().validate(flat, flat)
    assert "degraded" not in outcome.notes


# --- StabilityValidatorImpl --------------------------------------------------------


def test_stability_validator_requires_an_explicit_rng() -> None:
    """The M29 Protocol's own `validate(self, history)` signature
    carries no seed parameter, so the caller-supplied, persisted seed
    must be supplied at construction time instead -- never a hidden
    default seed baked into the class."""
    import dataclasses

    fields = {f.name for f in dataclasses.fields(StabilityValidatorImpl)}
    assert "rng" in fields
    field = next(
        f for f in dataclasses.fields(StabilityValidatorImpl) if f.name == "rng"
    )
    assert field.default is dataclasses.MISSING


def test_stability_validator_returns_a_validation_outcome() -> None:
    outcome = StabilityValidatorImpl(rng=SeededRng(seed=1)).validate(_ALTERNATING)
    assert isinstance(outcome, ValidationOutcome)


def test_stability_validator_handles_empty_history() -> None:
    outcome = StabilityValidatorImpl(rng=SeededRng(seed=1)).validate(())
    assert not outcome.passed
    assert outcome.sample_size == 0


def test_stability_validator_is_deterministic_given_the_same_seed() -> None:
    first = StabilityValidatorImpl(rng=SeededRng(seed=7)).validate(_ALTERNATING)
    second = StabilityValidatorImpl(rng=SeededRng(seed=7)).validate(_ALTERNATING)
    assert first == second


def test_stability_validator_differs_across_seeds() -> None:
    first = StabilityValidatorImpl(rng=SeededRng(seed=1)).validate(_ALTERNATING)
    second = StabilityValidatorImpl(rng=SeededRng(seed=2)).validate(_ALTERNATING)
    assert first != second


def test_stability_validator_reports_sample_size() -> None:
    outcome = StabilityValidatorImpl(rng=SeededRng(seed=1)).validate(_ALTERNATING)
    assert outcome.sample_size == len(_ALTERNATING)


# --- outcome shape -----------------------------------------------------------------


@pytest.mark.parametrize(
    "impl_factory",
    [
        lambda: StatisticalValidatorImpl(),
        lambda: RobustnessValidatorImpl(),
        lambda: WalkForwardValidatorImpl(),
        lambda: CrossValidatorImpl(),
    ],
)
def test_single_sequence_validators_never_raise_on_a_thin_sample(
    impl_factory: object,
) -> None:
    impl = impl_factory()  # type: ignore[operator]
    outcome = impl.validate((D("1"),))
    assert isinstance(outcome, ValidationOutcome)


def test_impls_are_frozen() -> None:
    impl = StatisticalValidatorImpl()
    with pytest.raises(AttributeError):
        impl.minimum_sample_size = 1  # type: ignore[misc]
