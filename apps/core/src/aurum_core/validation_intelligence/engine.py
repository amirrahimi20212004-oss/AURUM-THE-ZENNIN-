"""The Validation Engine (`docs/75` §4, ADR-0059) -- one deterministic
pass from a hypothesis to published evidence.

`validate_hypothesis` is **pure**: every input is supplied by the
caller (the hypothesis, its observations, every threshold, and every
seed), no clock is read, no database is touched, nothing is written.
Calling it twice with the same inputs returns two equal results,
including every derived identifier -- the same reproducibility guarantee
`edge_intelligence.engine.analyse_edge` and `hypothesis_generation
.engine.analyse` already provide one layer down.

The pipeline composes every module in this package in the fixed order
`lifecycle.VALIDATION_STAGE_ORDER` names: evidence construction,
statistical validation, walk-forward validation, robustness testing,
sensitivity analysis, decision, explanation, report, publication. Each
stage's own module owns its computation; this module only wires them
together, mirroring `hypothesis_generation.engine`'s identical
"composes, does not compute" discipline.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from aurum_core.common.rng import SeededRng
from aurum_core.hypothesis_generation.hypotheses import CandidateHypothesis
from aurum_core.hypothesis_generation.observations import MarketObservation
from aurum_core.research.validation_science.scoring import ValidationParameters
from aurum_core.validation_intelligence.decision import ValidationDecision, decide
from aurum_core.validation_intelligence.evidence import (
    EvidenceBundle,
    build_validation_evidence,
)
from aurum_core.validation_intelligence.explanation import (
    ValidationExplanation,
    explain_validation,
)
from aurum_core.validation_intelligence.identifiers import (
    derive_validation_id,
    fingerprint_observations,
)
from aurum_core.validation_intelligence.publishing import (
    PublishedValidationEvidence,
    publish_validation_evidence,
)
from aurum_core.validation_intelligence.reports import (
    ValidationReport,
    build_validation_report,
)
from aurum_core.validation_intelligence.robustness import (
    RobustnessTestResult,
    run_robustness_testing,
)
from aurum_core.validation_intelligence.sensitivity import (
    SensitivityAnalysisResult,
    run_sensitivity_analysis,
)
from aurum_core.validation_intelligence.statistical import (
    DEFAULT_MINIMUM_SAMPLE_SIZE,
    StatisticalValidationResult,
    run_statistical_validation,
)
from aurum_core.validation_intelligence.walkforward import (
    WalkForwardValidationResult,
    run_walk_forward_validation,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationInputs:
    """Everything one validation run reads. Bundled so the pure entry
    point and every test construct the identical shape."""

    hypothesis: CandidateHypothesis
    in_sample_observations: tuple[MarketObservation, ...]
    out_of_sample_observations: tuple[MarketObservation, ...] = ()
    parameter_values: tuple[Decimal, ...] = ()
    trial_count: int = 1
    edge_age_days: int = 0
    baseline_health_score: Decimal | None = None
    current_health_score: Decimal | None = None
    seed: int = 0
    minimum_sample_size: int = DEFAULT_MINIMUM_SAMPLE_SIZE
    walk_forward_start: datetime | None = None
    walk_forward_end: datetime | None = None
    walk_forward_train_span: timedelta = timedelta(days=90)
    walk_forward_test_span: timedelta = timedelta(days=30)
    rolling_window_size: int = 5
    fold_count: int = 5
    monte_carlo_trial_count: int = 1000
    max_perturbation_fraction: Decimal = Decimal("0.1")
    target_sharpe_ratio: Decimal = Decimal("1.0")
    parameters: ValidationParameters | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationResult:
    """`docs/75` §4. Every stage's output, retained -- so the chain
    from raw evidence to published outcome is inspectable end to end,
    mirroring `hypothesis_generation.engine.GenerationResult`'s
    identical discipline."""

    validation_id: str
    evidence: EvidenceBundle
    statistical: StatisticalValidationResult
    walk_forward: WalkForwardValidationResult
    robustness: RobustnessTestResult
    sensitivity: SensitivityAnalysisResult
    decision: ValidationDecision
    explanation: ValidationExplanation
    report: ValidationReport
    publication: PublishedValidationEvidence


def _resolve_walk_forward_bounds(
    inputs: ValidationInputs,
) -> tuple[datetime, datetime]:
    """`docs/75` §4/§6. A single source of truth for the walk-forward
    window bounds, resolved once and threaded into both the evidence
    (so `bias.detect_data_leakage` sees the same window
    `walkforward.run_walk_forward_validation` tests against) and the
    walk-forward runner itself -- never two independently-supplied
    pairs that could disagree.

    Defaults to a window spanning the supplied observations' own
    recorded instants, never `datetime.now()` -- deriving a window
    boundary from the caller's own data is not a clock read.
    """
    all_observed = inputs.in_sample_observations + inputs.out_of_sample_observations
    instants = tuple(o.observed_at for o in all_observed)
    if inputs.walk_forward_start is not None:
        start = inputs.walk_forward_start
    elif instants:
        start = min(instants)
    else:
        raise ValueError(
            "walk_forward_start must be supplied explicitly when no observations "
            "are present to derive it from -- never guessed"
        )
    if inputs.walk_forward_end is not None:
        end = inputs.walk_forward_end
    elif instants:
        end = max(instants)
    else:
        raise ValueError(
            "walk_forward_end must be supplied explicitly when no observations "
            "are present to derive it from -- never guessed"
        )
    return start, end


def validate_hypothesis(inputs: ValidationInputs) -> ValidationResult:
    """`docs/75` §4. Pure -- no clock, no database, no writes (module
    docstring)."""
    walk_forward_start, walk_forward_end = _resolve_walk_forward_bounds(inputs)

    bundle = build_validation_evidence(
        inputs.hypothesis,
        in_sample_observations=inputs.in_sample_observations,
        out_of_sample_observations=inputs.out_of_sample_observations,
        parameter_values=inputs.parameter_values,
        trial_count=inputs.trial_count,
        edge_age_days=inputs.edge_age_days,
        baseline_health_score=inputs.baseline_health_score,
        current_health_score=inputs.current_health_score,
        walk_forward_start=walk_forward_start,
        walk_forward_end=walk_forward_end,
        walk_forward_train_span_days=inputs.walk_forward_train_span.days,
        walk_forward_test_span_days=inputs.walk_forward_test_span.days,
    )
    rng = SeededRng(seed=inputs.seed)

    statistical = run_statistical_validation(
        bundle.evidence, rng=rng, minimum_sample_size=inputs.minimum_sample_size
    )

    walk_forward = run_walk_forward_validation(
        bundle.evidence,
        start=walk_forward_start,
        end=walk_forward_end,
        train_span=inputs.walk_forward_train_span,
        test_span=inputs.walk_forward_test_span,
        rolling_window_size=inputs.rolling_window_size,
        fold_count=inputs.fold_count,
        target_sharpe_ratio=inputs.target_sharpe_ratio,
    )

    robustness = run_robustness_testing(
        bundle.evidence, rng=rng, trial_count=inputs.monte_carlo_trial_count
    )
    sensitivity = run_sensitivity_analysis(
        bundle.evidence,
        rng=rng,
        max_perturbation_fraction=inputs.max_perturbation_fraction,
    )
    decision = decide(
        evidence=bundle.evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
        parameters=inputs.parameters,
    )
    explanation = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    validation_id = derive_validation_id(
        hypothesis_id=inputs.hypothesis.hypothesis_id,
        in_sample_fingerprint=fingerprint_observations(bundle.in_sample_references),
        out_of_sample_fingerprint=fingerprint_observations(
            bundle.out_of_sample_references
        ),
    )
    report = build_validation_report(
        validation_id=validation_id,
        hypothesis_id=inputs.hypothesis.hypothesis_id,
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
        explanation=explanation,
    )
    publication = publish_validation_evidence(
        hypothesis=inputs.hypothesis,
        regime_labels=bundle.evidence.regime_labels,
        report=report,
    )
    return ValidationResult(
        validation_id=validation_id,
        evidence=bundle,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
        decision=decision,
        explanation=explanation,
        report=report,
        publication=publication,
    )


def validate_hypotheses(
    inputs: tuple[ValidationInputs, ...],
) -> tuple[ValidationResult, ...]:
    """`docs/75` §4. Sorted by `validation_id` so a batch result is
    stable regardless of input order -- the milestone's mandatory stable
    ordering. Each input's own `trial_count` should reflect the batch
    size when the caller intends multiple-testing awareness across the
    whole batch; this function does not adjust it automatically, since
    doing so would be a guess about the caller's own intent."""
    return tuple(
        sorted(
            (validate_hypothesis(i) for i in inputs),
            key=lambda result: result.validation_id,
        )
    )


def summarise(results: tuple[ValidationResult, ...]) -> dict[str, int]:
    """`docs/75` §4. Outcome counts, in a fixed key order."""
    return {
        "total": len(results),
        "validated": sum(1 for r in results if r.decision.outcome == "validated"),
        "conditionally_validated": sum(
            1 for r in results if r.decision.outcome == "conditionally_validated"
        ),
        "rejected": sum(1 for r in results if r.decision.outcome == "rejected"),
    }


def average_score(results: tuple[ValidationResult, ...]) -> Decimal | None:
    """`docs/75` §4. `None` for an empty batch -- never a fabricated
    zero."""
    if not results:
        return None
    total = sum((r.decision.overall_score for r in results), Decimal(0))
    return total / Decimal(len(results))
