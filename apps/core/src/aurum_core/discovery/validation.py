"""The Validation Framework (Milestone 20 task brief "Validation
Framework"): Training, Validation, Walk-forward, Holdout, Permutation
testing, Bootstrap analysis, Cross-regime testing, Cross-instrument
testing, Cross-timeframe testing. "If any validation method cannot be
performed, the framework must explicitly report why" -- every method
below returns a `ValidationMethodResult` with `verdict=
"insufficient_evidence"` and an explicit reason rather than being
omitted or silently skipped, exactly `research.validation`'s own
per-stage discipline (`StageResult`/`Verdict`), whose four-value
vocabulary this module reuses directly rather than inventing a parallel
one.

Walk-forward window generation reuses `research.walkforward.
generate_walk_forward_windows` directly (no reimplementation -- pure
timestamp arithmetic, nothing about it is specific to `research`'s own
experiment shape). Bootstrap analysis reuses `research.robustness.
bootstrap_confidence_interval` directly for the identical reason.
Permutation testing has no equivalent elsewhere in this platform (
`research.robustness`'s own Monte Carlo tooling reshuffles trade *order*
for a drawdown statistic, never sample *labels* for a significance
test) and is implemented here, seeded via `common.rng.SeededRng` --
"deterministic" in this platform's own sense (docs/02 P-01: reproducible
given a recorded seed), not "zero randomness".
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Literal

from aurum_core.common.rng import SeededRng
from aurum_core.discovery.feature_experiments import FeatureExperiment, FeatureSample
from aurum_core.discovery.feature_importance import (
    compute_cross_instrument_stability,
    compute_information_coefficient,
    compute_information_coefficient_over_samples,
    compute_regime_dependence,
    group_samples_by,
)
from aurum_core.research.robustness import (
    ConfidenceInterval,
    bootstrap_confidence_interval,
)
from aurum_core.research.walkforward import WindowScheme, generate_walk_forward_windows

Verdict = Literal["proceed", "revise", "reject", "insufficient_evidence"]

ValidationMethod = Literal[
    "training",
    "validation",
    "walk_forward",
    "holdout",
    "permutation_testing",
    "bootstrap_analysis",
    "cross_regime",
    "cross_instrument",
    "cross_timeframe",
]

MIN_TRAINING_SAMPLES = 30
"""[RESEARCH DEFAULT — UNVALIDATED]. Mirrors `edge.metrics.
MIN_SAMPLE_SIZE_FOR_EDGE_METRICS`'s own conventional rule-of-thumb, not
derived from this platform's own trade data."""

MIN_VALIDATION_SAMPLES = 20
MIN_HOLDOUT_SAMPLES = 20


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationMethodResult:
    method: ValidationMethod
    verdict: Verdict
    reasons: tuple[str, ...]


def split_train_validation(
    samples: Sequence[FeatureSample], *, train_fraction: Decimal = Decimal("0.7")
) -> tuple[tuple[FeatureSample, ...], tuple[FeatureSample, ...]]:
    """A single chronological train/validation split (`observed_at`
    order) -- deliberately distinct from `check_walk_forward`'s multiple
    rolling windows: "Training" and "Validation" are the task brief's
    own separately-named methods, one split each, not a walk-forward
    scheme under another name. No randomness anywhere (docs/02 P-01)."""
    if not (Decimal(0) < train_fraction < Decimal(1)):
        raise ValueError("train_fraction must be strictly between 0 and 1")
    ordered = sorted(samples, key=lambda s: s.observed_at)
    split_index = int(Decimal(len(ordered)) * train_fraction)
    return tuple(ordered[:split_index]), tuple(ordered[split_index:])


def check_training(train_samples: Sequence[FeatureSample]) -> ValidationMethodResult:
    if len(train_samples) < MIN_TRAINING_SAMPLES:
        return ValidationMethodResult(
            method="training",
            verdict="insufficient_evidence",
            reasons=(
                f"train sample_count={len(train_samples)} below minimum "
                f"{MIN_TRAINING_SAMPLES}",
            ),
        )
    return ValidationMethodResult(
        method="training",
        verdict="proceed",
        reasons=(f"train sample_count={len(train_samples)} meets minimum",),
    )


def check_validation(
    validation_samples: Sequence[FeatureSample],
) -> ValidationMethodResult:
    if len(validation_samples) < MIN_VALIDATION_SAMPLES:
        return ValidationMethodResult(
            method="validation",
            verdict="insufficient_evidence",
            reasons=(
                f"validation sample_count={len(validation_samples)} below minimum "
                f"{MIN_VALIDATION_SAMPLES}",
            ),
        )
    return ValidationMethodResult(
        method="validation",
        verdict="proceed",
        reasons=(f"validation sample_count={len(validation_samples)} meets minimum",),
    )


def check_walk_forward(
    *,
    start: datetime,
    end: datetime,
    train_span: timedelta,
    test_span: timedelta,
    step: timedelta | None = None,
    scheme: WindowScheme = "rolling",
) -> ValidationMethodResult:
    windows = generate_walk_forward_windows(
        start=start,
        end=end,
        train_span=train_span,
        test_span=test_span,
        step=step,
        scheme=scheme,
    )
    if len(windows) == 0:
        return ValidationMethodResult(
            method="walk_forward",
            verdict="insufficient_evidence",
            reasons=("no walk-forward windows fit within [start, end] as configured",),
        )
    return ValidationMethodResult(
        method="walk_forward",
        verdict="proceed",
        reasons=(f"{len(windows)} walk-forward windows generated ({scheme})",),
    )


def check_holdout(
    holdout_samples: Sequence[FeatureSample] | None,
) -> ValidationMethodResult:
    """The single holdout read this framework permits must be supplied
    explicitly and separately from training/validation samples -- never
    autonomously carved out of a caller's own sample set (mirrors
    `research.validation.check_holdout`'s own "holdout not yet unlocked"
    honesty when no such read has been recorded)."""
    if not holdout_samples:
        return ValidationMethodResult(
            method="holdout",
            verdict="insufficient_evidence",
            reasons=("holdout not yet unlocked — no holdout_samples supplied",),
        )
    if len(holdout_samples) < MIN_HOLDOUT_SAMPLES:
        return ValidationMethodResult(
            method="holdout",
            verdict="insufficient_evidence",
            reasons=(
                f"holdout sample_count={len(holdout_samples)} below minimum "
                f"{MIN_HOLDOUT_SAMPLES}",
            ),
        )
    return ValidationMethodResult(
        method="holdout",
        verdict="proceed",
        reasons=(f"holdout sample_count={len(holdout_samples)} meets minimum",),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class PermutationTestResult:
    observed_information_coefficient: Decimal | None
    p_value: Decimal | None
    trial_count: int
    seed: int


def run_permutation_test(
    experiment: FeatureExperiment,
    *,
    feature_id: str,
    rng: SeededRng,
    trial_count: int = 200,
) -> PermutationTestResult:
    """Task brief "Permutation testing": reshuffles the *outcome* labels
    (never the feature values) `trial_count` times, recomputing the
    Information Coefficient each time to build a null distribution, then
    reports the fraction of shuffles at least as extreme as the observed
    IC -- a classical permutation-test p-value. Seeded via `SeededRng`
    (never the bare `random` module), so any two callers supplying the
    same seed and the same experiment get a bit-identical result."""
    observed = compute_information_coefficient(experiment, feature_id=feature_id)
    if observed is None:
        return PermutationTestResult(
            observed_information_coefficient=None,
            p_value=None,
            trial_count=trial_count,
            seed=rng.seed,
        )
    outcomes = [s.outcome_r for s in experiment.samples]
    extreme_count = 0
    for _ in range(trial_count):
        shuffled_outcomes = rng.shuffled(outcomes)
        shuffled_samples = tuple(
            FeatureSample(
                feature_values=sample.feature_values,
                outcome_r=shuffled_outcomes[index],
                observed_at=sample.observed_at,
                regime=sample.regime,
                instrument_class=sample.instrument_class,
                timeframe=sample.timeframe,
            )
            for index, sample in enumerate(experiment.samples)
        )
        null_ic = compute_information_coefficient_over_samples(
            shuffled_samples, feature_id=feature_id
        )
        if null_ic is not None and abs(null_ic) >= abs(observed):
            extreme_count += 1
    return PermutationTestResult(
        observed_information_coefficient=observed,
        p_value=Decimal(extreme_count) / Decimal(trial_count),
        trial_count=trial_count,
        seed=rng.seed,
    )


def check_permutation_testing(
    result: PermutationTestResult, *, significance_level: Decimal = Decimal("0.05")
) -> ValidationMethodResult:
    if result.p_value is None:
        return ValidationMethodResult(
            method="permutation_testing",
            verdict="insufficient_evidence",
            reasons=("observed Information Coefficient is undefined",),
        )
    if result.p_value <= significance_level:
        return ValidationMethodResult(
            method="permutation_testing",
            verdict="proceed",
            reasons=(
                f"p_value={result.p_value} <= significance_level={significance_level} "
                f"over {result.trial_count} shuffles (seed={result.seed})",
            ),
        )
    return ValidationMethodResult(
        method="permutation_testing",
        verdict="revise",
        reasons=(
            f"p_value={result.p_value} exceeds significance_level={significance_level} "
            f"over {result.trial_count} shuffles (seed={result.seed}) — observed effect "
            "is not distinguishable from a reshuffled null",
        ),
    )


def run_bootstrap_analysis(
    outcome_r_values: Sequence[Decimal],
    *,
    rng: SeededRng,
    resample_count: int = 1000,
    confidence_level: Decimal = Decimal("0.95"),
) -> ConfidenceInterval | None:
    """Task brief "Bootstrap analysis" -- direct reuse of `research.
    robustness.bootstrap_confidence_interval`, never reimplemented.
    `None` with no values supplied (that function itself refuses an
    empty sequence; this wrapper reports the same honestly rather than
    letting the `ValueError` propagate to a caller only checking
    method results)."""
    if len(outcome_r_values) == 0:
        return None
    return bootstrap_confidence_interval(
        outcome_r_values,
        rng=rng,
        resample_count=resample_count,
        confidence_level=confidence_level,
    )


def check_bootstrap_analysis(ci: ConfidenceInterval | None) -> ValidationMethodResult:
    if ci is None:
        return ValidationMethodResult(
            method="bootstrap_analysis",
            verdict="insufficient_evidence",
            reasons=("no outcome_r values supplied to bootstrap over",),
        )
    if ci.lower > 0:
        return ValidationMethodResult(
            method="bootstrap_analysis",
            verdict="proceed",
            reasons=(
                f"bootstrap CI [{ci.lower}, {ci.upper}] (seed={ci.seed}, "
                f"resamples={ci.resample_count}) clears zero",
            ),
        )
    return ValidationMethodResult(
        method="bootstrap_analysis",
        verdict="revise",
        reasons=(
            f"bootstrap CI [{ci.lower}, {ci.upper}] (seed={ci.seed}, "
            f"resamples={ci.resample_count}) does not clear zero",
        ),
    )


def _check_group_consistency(
    *, method: ValidationMethod, per_group_ic: dict[str, Decimal | None]
) -> ValidationMethodResult:
    computable = {label: ic for label, ic in per_group_ic.items() if ic is not None}
    if len(computable) < 2:
        return ValidationMethodResult(
            method=method,
            verdict="insufficient_evidence",
            reasons=(
                f"fewer than 2 groups produced a computable Information Coefficient "
                f"(groups present: {sorted(per_group_ic)})",
            ),
        )
    signs = {ic > 0 for ic in computable.values()}
    if len(signs) == 1:
        return ValidationMethodResult(
            method=method,
            verdict="proceed",
            reasons=(
                f"Information Coefficient sign is consistent across every group with "
                f"a computable value: {computable}",
            ),
        )
    return ValidationMethodResult(
        method=method,
        verdict="revise",
        reasons=(
            f"Information Coefficient sign disagrees across groups — not a universal "
            f"effect: {computable}",
        ),
    )


def check_cross_regime(
    experiment: FeatureExperiment, *, feature_id: str
) -> ValidationMethodResult:
    return _check_group_consistency(
        method="cross_regime",
        per_group_ic=compute_regime_dependence(experiment, feature_id=feature_id),
    )


def check_cross_instrument(
    experiment: FeatureExperiment, *, feature_id: str
) -> ValidationMethodResult:
    return _check_group_consistency(
        method="cross_instrument",
        per_group_ic=compute_cross_instrument_stability(
            experiment, feature_id=feature_id
        ),
    )


def check_cross_timeframe(
    experiment: FeatureExperiment, *, feature_id: str
) -> ValidationMethodResult:
    per_group_ic = {
        label: compute_information_coefficient_over_samples(
            group, feature_id=feature_id
        )
        for label, group in group_samples_by(experiment, key="timeframe").items()
    }
    return _check_group_consistency(method="cross_timeframe", per_group_ic=per_group_ic)


@dataclass(frozen=True, slots=True, kw_only=True)
class DiscoveryValidationReport:
    unit_id: str
    methods: tuple[ValidationMethodResult, ...]
    overall_verdict: Verdict


def _overall_verdict(methods: Sequence[ValidationMethodResult]) -> Verdict:
    verdicts = {m.verdict for m in methods}
    if "reject" in verdicts:
        return "reject"
    if "revise" in verdicts:
        return "revise"
    if "insufficient_evidence" in verdicts:
        return "insufficient_evidence"
    return "proceed"


def run_discovery_validation(
    *, unit_id: str, methods: Sequence[ValidationMethodResult]
) -> DiscoveryValidationReport:
    """Assembles every method result the caller ran into one report --
    never fabricates a method it was not given (a method the caller
    genuinely could not run at all, e.g. no walk-forward window
    parameters available, is simply absent from `methods`, not silently
    marked `proceed`)."""
    return DiscoveryValidationReport(
        unit_id=unit_id,
        methods=tuple(methods),
        overall_verdict=_overall_verdict(methods),
    )
