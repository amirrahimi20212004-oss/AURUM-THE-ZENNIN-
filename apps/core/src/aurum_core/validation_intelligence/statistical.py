"""Statistical Validation (`docs/75` §5, ADR-0059).

Every genuinely statistical computation here is reused directly from
`research.validation_science` (Milestone 51) or `research.robustness`
(Monte Carlo/bootstrap era) -- fourteen already-shipped metrics, seven
already-shipped bias detectors, and a seeded bootstrap confidence
interval, none recomputed. **The one thing this module adds is the
sample-size floor check**, because nothing upstream expresses "was
there enough evidence to trust the rest of this at all" as its own
named, explainable gate -- `validation_science`'s own metrics degrade
gracefully to `None` on a thin sample, but never refuse to proceed.

"The engine must never guess" is why the bootstrap confidence interval
takes an explicit, caller-supplied `SeededRng` rather than constructing
one -- the same "seed persisted by the caller" discipline every seeded
procedure on this platform already follows (docs/02 P-01).
"""

from dataclasses import dataclass
from decimal import Decimal

from aurum_core.common.rng import SeededRng
from aurum_core.research.robustness import (
    ConfidenceInterval,
    bootstrap_confidence_interval,
)
from aurum_core.research.validation_science.bias import BiasFinding, detect_all_biases
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.metrics import (
    compute_all_validation_metrics,
)

DEFAULT_MINIMUM_SAMPLE_SIZE = 30
"""A named, overridable default -- not hidden inside a function body.
Below this, a bootstrap confidence interval and every metric derived
from it are technically computable but not trustworthy; the milestone's
own "sample size checks" bullet exists to say so explicitly rather than
let a thin sample pass silently."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SampleSizeCheck:
    """`docs/75` §5. A named gate, not a side effect of some other
    computation."""

    sample_size: int
    minimum_required: int
    passed: bool


def check_sample_size(
    evidence: ValidationEvidenceInput, *, minimum: int = DEFAULT_MINIMUM_SAMPLE_SIZE
) -> SampleSizeCheck:
    """`docs/75` §5. Checked against `in_sample_returns` -- the series
    every other statistical computation in this module also reads."""
    if minimum < 1:
        raise ValueError("minimum must be a positive integer")
    sample_size = len(evidence.in_sample_returns)
    return SampleSizeCheck(
        sample_size=sample_size, minimum_required=minimum, passed=sample_size >= minimum
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class StatisticalValidationResult:
    """`docs/75` §5. Every named example the milestone lists: sample
    size, confidence intervals, statistical significance (via bias
    detection's own multiple-testing correction), and the fourteen
    underlying metrics that ground all of it."""

    sample_size_check: SampleSizeCheck
    metrics: dict[str, Decimal | None]
    bias_findings: tuple[BiasFinding, ...]
    confidence_interval: ConfidenceInterval | None


def run_statistical_validation(
    evidence: ValidationEvidenceInput,
    *,
    rng: SeededRng,
    minimum_sample_size: int = DEFAULT_MINIMUM_SAMPLE_SIZE,
    resample_count: int = 1000,
    confidence_level: Decimal = Decimal("0.95"),
) -> StatisticalValidationResult:
    """`docs/75` §5. The confidence interval is `None` when
    `in_sample_returns` is empty -- `bootstrap_confidence_interval`
    itself raises on an empty sequence, and refusing to compute an
    interval over no evidence is the honest outcome, not a caught
    exception papering over one."""
    sample_size_check = check_sample_size(evidence, minimum=minimum_sample_size)
    metrics = compute_all_validation_metrics(evidence)
    bias_findings = detect_all_biases(evidence)
    confidence_interval = (
        bootstrap_confidence_interval(
            evidence.in_sample_returns,
            rng=rng,
            resample_count=resample_count,
            confidence_level=confidence_level,
        )
        if evidence.in_sample_returns
        else None
    )
    return StatisticalValidationResult(
        sample_size_check=sample_size_check,
        metrics=metrics,
        bias_findings=bias_findings,
        confidence_interval=confidence_interval,
    )
