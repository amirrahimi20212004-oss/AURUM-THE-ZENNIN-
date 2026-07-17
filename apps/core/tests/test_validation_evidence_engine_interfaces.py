"""`validation_evidence_engine.interfaces` tests -- pure, no database
required. Proves each of the six validation-type `Protocol`s is a
usable, injectable seam even though this module ships zero concrete
implementations (ADR-0031 Context).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.validation_evidence_engine.interfaces import (
    CrossValidator,
    OutOfSampleValidator,
    RobustnessValidator,
    StabilityValidator,
    StatisticalValidator,
    ValidationOutcome,
    WalkForwardValidator,
)


def test_validation_outcome_defaults() -> None:
    outcome = ValidationOutcome(passed=True)
    assert outcome.statistical_score is None
    assert outcome.robustness_score is None
    assert outcome.confidence_score is None
    assert outcome.sample_size is None
    assert outcome.notes == ""


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubStatisticalValidator:
    def validate(self, sample: Sequence[Decimal]) -> ValidationOutcome:
        return ValidationOutcome(passed=True, statistical_score=Decimal("0.9"))


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubRobustnessValidator:
    def validate(self, sample: Sequence[Decimal]) -> ValidationOutcome:
        return ValidationOutcome(passed=True, robustness_score=Decimal("0.9"))


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubWalkForwardValidator:
    def validate(self, window_results: Sequence[Decimal]) -> ValidationOutcome:
        return ValidationOutcome(passed=True)


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubCrossValidator:
    def validate(self, fold_results: Sequence[Decimal]) -> ValidationOutcome:
        return ValidationOutcome(passed=True)


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubOutOfSampleValidator:
    def validate(
        self, in_sample: Sequence[Decimal], out_of_sample: Sequence[Decimal]
    ) -> ValidationOutcome:
        return ValidationOutcome(passed=True)


@dataclass(frozen=True, slots=True, kw_only=True)
class _StubStabilityValidator:
    def validate(self, history: Sequence[Decimal]) -> ValidationOutcome:
        return ValidationOutcome(passed=True)


def test_statistical_validator_protocol_is_structurally_satisfiable() -> None:
    stub: StatisticalValidator = _StubStatisticalValidator()
    assert isinstance(stub, StatisticalValidator)
    assert stub.validate((Decimal("1"),)).statistical_score == Decimal("0.9")


def test_robustness_validator_protocol_is_structurally_satisfiable() -> None:
    stub: RobustnessValidator = _StubRobustnessValidator()
    assert isinstance(stub, RobustnessValidator)


def test_walk_forward_validator_protocol_is_structurally_satisfiable() -> None:
    stub: WalkForwardValidator = _StubWalkForwardValidator()
    assert isinstance(stub, WalkForwardValidator)


def test_cross_validator_protocol_is_structurally_satisfiable() -> None:
    stub: CrossValidator = _StubCrossValidator()
    assert isinstance(stub, CrossValidator)


def test_out_of_sample_validator_protocol_is_structurally_satisfiable() -> None:
    stub: OutOfSampleValidator = _StubOutOfSampleValidator()
    assert isinstance(stub, OutOfSampleValidator)
    outcome = stub.validate((Decimal("1"),), (Decimal("2"),))
    assert outcome.passed


def test_stability_validator_protocol_is_structurally_satisfiable() -> None:
    stub: StabilityValidator = _StubStabilityValidator()
    assert isinstance(stub, StabilityValidator)
