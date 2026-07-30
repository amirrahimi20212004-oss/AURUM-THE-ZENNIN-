"""Concrete implementations of `validation_evidence_engine.interfaces`'s
six named `Protocol`s (`docs/75` §10, ADR-0059).

Milestone 29 built these six interfaces -- `StatisticalValidator`,
`RobustnessValidator`, `WalkForwardValidator`, `CrossValidator`,
`OutOfSampleValidator`, `StabilityValidator` -- with **zero concrete
implementations**, explicitly deferred: "Each is a substantial
algorithmic procedure this platform already has real, working
implementations of elsewhere (`research.walkforward`, `research
.robustness`, `research.validation` itself) that this common-only
foundation has no import path to and should not duplicate"
(`validation_evidence_engine.interfaces` module docstring, ADR-0031).
This module is that future milestone: it does not touch
`validation_evidence_engine` itself (which remains `common`-only, as
Milestone 29 fixed it), it only *fulfils* the seam from this side, the
same "inject an evaluator, ship the seam without the engine" shape that
docstring itself names.

Each adapter below wraps the identical pure functions the rest of this
module already uses -- no computation is duplicated a third time. A
`Sequence[Decimal]` arriving with fewer observations than any
downstream function requires degrades to `ValidationOutcome(passed=False,
...)` with an explanatory note, never an exception a caller must guard
against -- these adapters are meant to be handed a raw sample by code
that has never seen this module's own richer `ValidationEvidenceInput`.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.common.rng import SeededRng
from aurum_core.research.robustness import bootstrap_confidence_interval
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.metrics import compute_sharpe_ratio
from aurum_core.research.validation_science.robustness import (
    compute_all_robustness_scores,
)
from aurum_core.research.validation_science.scientific_tests import run_cross_validation
from aurum_core.validation_evidence_engine.interfaces import ValidationOutcome
from aurum_core.validation_intelligence.statistical import (
    DEFAULT_MINIMUM_SAMPLE_SIZE,
    check_sample_size,
)


def _evidence_from_sample(sample: Sequence[Decimal]) -> ValidationEvidenceInput:
    return ValidationEvidenceInput(in_sample_returns=tuple(sample))


@dataclass(frozen=True, slots=True, kw_only=True)
class StatisticalValidatorImpl:
    """Fulfils `validation_evidence_engine.interfaces.StatisticalValidator`."""

    minimum_sample_size: int = DEFAULT_MINIMUM_SAMPLE_SIZE

    def validate(self, sample: Sequence[Decimal]) -> ValidationOutcome:
        check = check_sample_size(
            _evidence_from_sample(sample), minimum=self.minimum_sample_size
        )
        sharpe = compute_sharpe_ratio(tuple(sample))
        return ValidationOutcome(
            passed=check.passed,
            statistical_score=sharpe,
            sample_size=check.sample_size,
            notes=(
                f"sample_size={check.sample_size} against a floor of "
                f"{check.minimum_required}"
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class RobustnessValidatorImpl:
    """Fulfils `validation_evidence_engine.interfaces.RobustnessValidator`."""

    def validate(self, sample: Sequence[Decimal]) -> ValidationOutcome:
        assessment = compute_all_robustness_scores(_evidence_from_sample(sample))
        return ValidationOutcome(
            passed=assessment.overall is not None
            and assessment.overall > Decimal("0.5"),
            robustness_score=assessment.overall,
            sample_size=len(sample),
            notes=f"overall robustness {assessment.overall}",
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WalkForwardValidatorImpl:
    """Fulfils `validation_evidence_engine.interfaces.WalkForwardValidator`.

    `window_results` is treated as the out-of-sample return series of
    an already-generated walk-forward split -- this adapter does not
    itself generate windows (that needs timestamps, which a bare
    `Sequence[Decimal]` does not carry); see `walkforward.py` for the
    full, timestamp-aware walk-forward pipeline.
    """

    def validate(self, window_results: Sequence[Decimal]) -> ValidationOutcome:
        sharpe = compute_sharpe_ratio(tuple(window_results))
        return ValidationOutcome(
            passed=sharpe is not None and sharpe > 0,
            statistical_score=sharpe,
            sample_size=len(window_results),
            notes=f"out-of-sample sharpe {sharpe}",
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class CrossValidatorImpl:
    """Fulfils `validation_evidence_engine.interfaces.CrossValidator`."""

    fold_count: int = 5

    def validate(self, fold_results: Sequence[Decimal]) -> ValidationOutcome:
        result = run_cross_validation(tuple(fold_results), fold_count=self.fold_count)
        return ValidationOutcome(
            passed=result.consistency_score is not None
            and result.consistency_score > Decimal("0.5"),
            robustness_score=result.consistency_score,
            sample_size=len(fold_results),
            notes=f"{result.fold_count}-fold consistency {result.consistency_score}",
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class OutOfSampleValidatorImpl:
    """Fulfils `validation_evidence_engine.interfaces.OutOfSampleValidator`."""

    def validate(
        self, in_sample: Sequence[Decimal], out_of_sample: Sequence[Decimal]
    ) -> ValidationOutcome:
        in_sharpe = compute_sharpe_ratio(tuple(in_sample))
        out_sharpe = compute_sharpe_ratio(tuple(out_of_sample))
        degraded = (
            in_sharpe is not None and out_sharpe is not None and out_sharpe < in_sharpe
        )
        return ValidationOutcome(
            passed=out_sharpe is not None and out_sharpe > 0,
            statistical_score=out_sharpe,
            sample_size=len(in_sample) + len(out_of_sample),
            notes=(
                f"in-sample sharpe {in_sharpe}, out-of-sample {out_sharpe}"
                f"{' (degraded)' if degraded else ''}"
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class StabilityValidatorImpl:
    """Fulfils `validation_evidence_engine.interfaces.StabilityValidator`.

    `rng` is a required field, not a default-constructed one: the M29
    Protocol's own `validate(self, history)` signature carries no seed
    parameter, so the only place left to receive a caller-supplied,
    persisted seed is at construction time. A default-seeded `SeededRng`
    baked into this class would be a silent, un-chosen constant -- the
    same "must never guess" violation a bare `random` import would be,
    just one level removed.
    """

    rng: SeededRng

    def validate(self, history: Sequence[Decimal]) -> ValidationOutcome:
        if not history:
            return ValidationOutcome(
                passed=False, sample_size=0, notes="no history supplied"
            )
        interval = bootstrap_confidence_interval(
            history, rng=self.rng, resample_count=200
        )
        width = interval.upper - interval.lower
        return ValidationOutcome(
            passed=width < abs(interval.point_estimate) + Decimal("1"),
            confidence_score=interval.confidence_level,
            sample_size=len(history),
            notes=f"bootstrap interval [{interval.lower}, {interval.upper}]",
        )
