"""Six named validation-type interfaces (`docs/47` §6), each a
`Protocol` with **zero concrete implementations** -- per the
instruction's own "Implement interfaces only where calculations belong
to future milestones" (ADR-0031 Context). Each is a substantial
algorithmic procedure this platform already has real, working
implementations of elsewhere (`research.walkforward`,
`research.robustness`, `research.validation` itself) that this
common-only foundation has no import path to and should not duplicate.
This module only needs to accept whichever validator's already-computed
output a caller supplies -- the identical "inject an evaluator, ship
the seam without the engine" shape `research_scheduler.executor.
ResearchJobExecutor`/`relationship_discovery.statistics.
CointegrationTest` already established.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol, runtime_checkable


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationOutcome:
    passed: bool
    statistical_score: Decimal | None = None
    robustness_score: Decimal | None = None
    confidence_score: Decimal | None = None
    sample_size: int | None = None
    notes: str = ""


@runtime_checkable
class StatisticalValidator(Protocol):
    def validate(self, sample: Sequence[Decimal]) -> ValidationOutcome: ...


@runtime_checkable
class RobustnessValidator(Protocol):
    def validate(self, sample: Sequence[Decimal]) -> ValidationOutcome: ...


@runtime_checkable
class WalkForwardValidator(Protocol):
    def validate(self, window_results: Sequence[Decimal]) -> ValidationOutcome: ...


@runtime_checkable
class CrossValidator(Protocol):
    def validate(self, fold_results: Sequence[Decimal]) -> ValidationOutcome: ...


@runtime_checkable
class OutOfSampleValidator(Protocol):
    def validate(
        self, in_sample: Sequence[Decimal], out_of_sample: Sequence[Decimal]
    ) -> ValidationOutcome: ...


@runtime_checkable
class StabilityValidator(Protocol):
    def validate(self, history: Sequence[Decimal]) -> ValidationOutcome: ...
