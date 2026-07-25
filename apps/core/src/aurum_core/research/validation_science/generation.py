"""`register_validation_study` -- the sole creation entry point this
milestone's own Repositories list names "Register Validation Study"
(`docs/69` §5.2/§14, ADR-0053). Carries a `ValidationStudy` from
`draft` through its final `validated`/`conditionally_validated`/
`rejected` status atomically, in one deterministic pass over the
caller's own `ValidationEvidenceInput` -- mirrors `decision_authorization
.register_decision`'s identical single-call shape one level over in the
governance stack, but this milestone's own instruction names no
separate "publish" step, so (unlike `decision_authorization`) this
function's own final status *is* the terminal governance status.

A single caller-supplied `SeededRng` is threaded through every seeded
computation this call makes (`overfitting.compute_all_overfitting_metrics`'s
own White's Reality Check, then `scientific_tests.run_monte_carlo_equity
_simulation`/`run_bootstrap_resampling`/`run_parameter_perturbation`, in
that fixed order) -- reproducibility for a given seed depends on this
call order never changing, mirrors `portfolio.stress
.run_portfolio_stress_test`'s identical "one rng, fixed call order"
discipline.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from aurum_core.common.identifiers import new_id
from aurum_core.common.rng import SeededRng
from aurum_core.common.time import require_utc
from aurum_core.research.validation_science import events, repository
from aurum_core.research.validation_science.bias import detect_all_biases
from aurum_core.research.validation_science.decision import determine_validation_outcome
from aurum_core.research.validation_science.facts import (
    ValidationEvidenceInput,
    gather_validation_target_context,
)
from aurum_core.research.validation_science.metrics import (
    compute_all_validation_metrics,
)
from aurum_core.research.validation_science.overfitting import (
    compute_all_overfitting_metrics,
)
from aurum_core.research.validation_science.robustness import (
    compute_all_robustness_scores,
)
from aurum_core.research.validation_science.scientific_tests import (
    WalkForwardConsistencyResult,
    run_bootstrap_resampling,
    run_cross_validation,
    run_edge_decay_estimation,
    run_monte_carlo_equity_simulation,
    run_parameter_perturbation,
    run_regime_segmentation,
    run_rolling_window_validation,
    run_structural_break_detection,
    run_walk_forward_optimisation,
)
from aurum_core.research.validation_science.scoring import (
    ValidationParameters,
    compute_base_assessment_scores,
    compute_overall_validation_score,
    default_validation_parameters,
)

_ROLLING_WINDOW_FRACTION = Decimal("0.25")
_CROSS_VALIDATION_FOLD_COUNT = 4
_PARAMETER_PERTURBATION_MAX_FRACTION = Decimal("0.10")


@dataclass(frozen=True, slots=True, kw_only=True)
class _ScientificTestEvidence:
    evidence_type: str
    value: Decimal | None
    detected: bool | None
    narrative: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationStudyResult:
    study: repository.ValidationStudy
    results: tuple[repository.ValidationResult, ...]
    scores: tuple[repository.ValidationScore, ...]
    evidence: tuple[repository.ValidationEvidence, ...]
    snapshot: repository.ValidationSnapshot
    report: repository.ValidationReport


def _run_walk_forward(
    evidence: ValidationEvidenceInput,
) -> WalkForwardConsistencyResult:
    if evidence.walk_forward_start is None or evidence.walk_forward_end is None:
        return WalkForwardConsistencyResult(
            windows=(), window_count=0, consistency_score=None
        )
    return run_walk_forward_optimisation(
        start=evidence.walk_forward_start,
        end=evidence.walk_forward_end,
        train_span=timedelta(days=evidence.walk_forward_train_span_days),
        test_span=timedelta(days=evidence.walk_forward_test_span_days),
    )


def _run_all_scientific_tests(
    evidence: ValidationEvidenceInput,
    *,
    rng: SeededRng,
    walk_forward: WalkForwardConsistencyResult,
) -> tuple[_ScientificTestEvidence, ...]:
    """`docs/69` §6. Always all nine named scientific tests, regardless
    of outcome."""
    returns = evidence.in_sample_returns

    rolling_window_size = max(1, int(len(returns) * _ROLLING_WINDOW_FRACTION))
    rolling = run_rolling_window_validation(returns, window_size=rolling_window_size)
    monte_carlo = (
        run_monte_carlo_equity_simulation(returns, rng=rng) if returns else None
    )
    bootstrap = run_bootstrap_resampling(returns, rng=rng) if returns else None
    perturbations = run_parameter_perturbation(
        evidence.parameter_values,
        max_fraction=_PARAMETER_PERTURBATION_MAX_FRACTION,
        rng=rng,
    )
    cross_validation = run_cross_validation(
        returns, fold_count=_CROSS_VALIDATION_FOLD_COUNT
    )
    regime = run_regime_segmentation(returns, regime_labels=evidence.regime_labels)
    structural_break = run_structural_break_detection(returns)
    edge_decay = run_edge_decay_estimation(
        baseline_health_score=evidence.baseline_health_score,
        current_health_score=evidence.current_health_score,
        edge_age_days=evidence.edge_age_days,
    )

    perturbation_fractions = tuple(abs(p.perturbation_fraction) for p in perturbations)
    average_perturbation = (
        sum(perturbation_fractions, Decimal(0)) / Decimal(len(perturbation_fractions))
        if perturbation_fractions
        else None
    )

    return (
        _ScientificTestEvidence(
            evidence_type="walk_forward_optimisation",
            value=walk_forward.consistency_score,
            detected=None,
            narrative=f"{walk_forward.window_count} walk-forward window(s) generated",
        ),
        _ScientificTestEvidence(
            evidence_type="rolling_window_validation",
            value=rolling.stability_score,
            detected=None,
            narrative=(
                f"{len(rolling.window_means)} rolling window(s) of size "
                f"{rolling.window_size}"
            ),
        ),
        _ScientificTestEvidence(
            evidence_type="monte_carlo_equity_simulation",
            value=(
                monte_carlo.worst_case_drawdown_r if monte_carlo is not None else None
            ),
            detected=None,
            narrative=(
                f"{monte_carlo.trial_count} trial(s), worst-case drawdown "
                f"{monte_carlo.worst_case_drawdown_r}"
                if monte_carlo is not None
                else "no in-sample returns supplied"
            ),
        ),
        _ScientificTestEvidence(
            evidence_type="bootstrap_resampling",
            value=bootstrap.point_estimate if bootstrap is not None else None,
            detected=None,
            narrative=(
                f"{bootstrap.resample_count} resample(s), "
                f"{bootstrap.confidence_level} CI [{bootstrap.lower}, {bootstrap.upper}]"
                if bootstrap is not None
                else "no in-sample returns supplied"
            ),
        ),
        _ScientificTestEvidence(
            evidence_type="parameter_perturbation",
            value=average_perturbation,
            detected=None,
            narrative=(
                f"{len(perturbations)} parameter(s) perturbed, average absolute "
                f"fraction {average_perturbation}"
                if average_perturbation is not None
                else "no parameter values supplied"
            ),
        ),
        _ScientificTestEvidence(
            evidence_type="cross_validation",
            value=cross_validation.consistency_score,
            detected=None,
            narrative=(
                f"{len(cross_validation.fold_means)} fold(s) of "
                f"{cross_validation.fold_count} requested"
            ),
        ),
        _ScientificTestEvidence(
            evidence_type="regime_segmentation",
            value=regime.robustness_score,
            detected=None,
            narrative=f"{len(regime.regime_counts)} regime(s) observed",
        ),
        _ScientificTestEvidence(
            evidence_type="structural_break_detection",
            value=structural_break.normalized_shift,
            detected=structural_break.break_detected,
            narrative=(
                f"normalized shift {structural_break.normalized_shift}"
                if structural_break.normalized_shift is not None
                else "fewer than four observations supplied"
            ),
        ),
        _ScientificTestEvidence(
            evidence_type="edge_decay_estimation",
            value=edge_decay.decay_rate_per_day,
            detected=None,
            narrative=(
                f"decay rate {edge_decay.decay_rate_per_day} per day over "
                f"{edge_decay.edge_age_days} day(s)"
                if edge_decay.decay_rate_per_day is not None
                else "insufficient health-score evidence supplied"
            ),
        ),
    )


def register_validation_study(
    *,
    target_type: str,
    target_id: str,
    evidence: ValidationEvidenceInput,
    rng: SeededRng,
    at: datetime,
    parameters: ValidationParameters | None = None,
    validation_study_id: str | None = None,
) -> ValidationStudyResult:
    """`docs/69` §5.2. Raises `ValueError` for an unrecognised
    `target_type`, or `LookupError` if a governed target (`edge`/
    `opportunity`) does not itself exist (`facts
    .gather_validation_target_context`). Creates a new `ValidationStudy`
    (status `validated`/`conditionally_validated`/`rejected` by the
    time it returns), fires `ValidationCreated` then
    `ValidationCompleted`, writes all fourteen `ValidationResult` rows,
    all eight `ValidationScore` rows, all twenty-one `ValidationEvidence`
    rows (seven bias findings, five overfitting metrics, nine scientific
    test outcomes), exactly one `ValidationSnapshot`, exactly one
    `ValidationReport`, one `ValidationHistory` row if a prior
    supersedable study exists for this target, and supersedes that prior
    study, if any."""
    require_utc(at, field_name="at")
    params = parameters or default_validation_parameters()

    gather_validation_target_context(target_type=target_type, target_id=target_id)

    metrics = compute_all_validation_metrics(evidence)
    robustness = compute_all_robustness_scores(evidence)
    overfitting_metrics = compute_all_overfitting_metrics(evidence, rng=rng)
    bias_findings = detect_all_biases(evidence)
    walk_forward = _run_walk_forward(evidence)
    edge_decay = run_edge_decay_estimation(
        baseline_health_score=evidence.baseline_health_score,
        current_health_score=evidence.current_health_score,
        edge_age_days=evidence.edge_age_days,
    )

    assessments = compute_base_assessment_scores(
        evidence=evidence,
        robustness=robustness,
        overfitting_metrics=overfitting_metrics,
        bias_findings=bias_findings,
        edge_decay=edge_decay,
        walk_forward=walk_forward,
        parameters=params,
    )
    overall_validation_score = compute_overall_validation_score(
        assessments=assessments, parameters=params
    )
    outcome, reasoning = determine_validation_outcome(
        overall_validation_score=overall_validation_score,
        bias_findings=bias_findings,
        overfitting_metrics=overfitting_metrics,
        parameters=params,
    )

    scientific_test_evidence = _run_all_scientific_tests(
        evidence, rng=rng, walk_forward=walk_forward
    )

    latest = repository.get_latest_validation_study_for_target(
        target_type=target_type, target_id=target_id
    )
    version = 1 if latest is None else latest.version + 1
    prior = repository.get_current_validation_study_for_target(
        target_type=target_type, target_id=target_id
    )

    resolved_id = validation_study_id or new_id()

    repository.insert_validation_study(
        validation_study_id=resolved_id,
        target_type=target_type,
        target_id=target_id,
        version=version,
        parameters_version=params.version,
        overall_validation_score=overall_validation_score,
        assessments=assessments,
        outcome=outcome,
        reasoning=reasoning,
        created_at=at,
    )
    events.record_event(
        validation_study_id=resolved_id,
        kind="ValidationCreated",
        payload={
            "target_type": target_type,
            "target_id": target_id,
            "version": version,
        },
        recorded_at=at,
    )
    events.record_event(
        validation_study_id=resolved_id,
        kind="ValidationCompleted",
        payload={"overall_validation_score": str(overall_validation_score)},
        recorded_at=at,
    )

    result_rows: list[repository.ValidationResult] = []
    for metric_type, value in metrics.items():
        result_id = new_id()
        repository.insert_validation_result(
            validation_result_id=result_id,
            validation_study_id=resolved_id,
            metric_type=metric_type,
            value=value,
            narrative=(
                f"{metric_type} = {value}"
                if value is not None
                else f"{metric_type} is undefined for the supplied evidence"
            ),
            created_at=at,
        )
        result_rows.append(repository.assemble_validation_result(result_id))

    score_rows: list[repository.ValidationScore] = []
    for dimension_type, value in robustness.as_dict().items():
        score_id = new_id()
        repository.insert_validation_score(
            validation_score_id=score_id,
            validation_study_id=resolved_id,
            dimension_type=dimension_type,
            value=value if value is not None else Decimal(0),
            narrative=(
                f"{dimension_type} robustness = {value}"
                if value is not None
                else f"{dimension_type} robustness is undefined for the supplied evidence"
            ),
            created_at=at,
        )
        score_rows.append(repository.assemble_validation_score(score_id))

    evidence_rows: list[repository.ValidationEvidence] = []
    for finding in bias_findings:
        evidence_id = new_id()
        repository.insert_validation_evidence(
            validation_evidence_id=evidence_id,
            validation_study_id=resolved_id,
            category="bias",
            evidence_type=finding.bias_type,
            value=finding.value,
            detected=finding.detected,
            narrative=finding.narrative,
            created_at=at,
        )
        evidence_rows.append(repository.assemble_validation_evidence(evidence_id))

    for metric_type, value in overfitting_metrics.items():
        evidence_id = new_id()
        repository.insert_validation_evidence(
            validation_evidence_id=evidence_id,
            validation_study_id=resolved_id,
            category="overfitting",
            evidence_type=metric_type,
            value=value,
            detected=None,
            narrative=(
                f"{metric_type} = {value}"
                if value is not None
                else f"{metric_type} is undefined for the supplied evidence"
            ),
            created_at=at,
        )
        evidence_rows.append(repository.assemble_validation_evidence(evidence_id))

    for test_evidence in scientific_test_evidence:
        evidence_id = new_id()
        repository.insert_validation_evidence(
            validation_evidence_id=evidence_id,
            validation_study_id=resolved_id,
            category="scientific_test",
            evidence_type=test_evidence.evidence_type,
            value=test_evidence.value,
            detected=test_evidence.detected,
            narrative=test_evidence.narrative,
            created_at=at,
        )
        evidence_rows.append(repository.assemble_validation_evidence(evidence_id))

    if outcome == "validated":
        events.record_event(
            validation_study_id=resolved_id,
            kind="ValidationPassed",
            payload={},
            recorded_at=at,
        )
    elif outcome == "conditionally_validated":
        unmet_count = sum(1 for finding in bias_findings if finding.detected)
        events.record_event(
            validation_study_id=resolved_id,
            kind="ValidationConditionallyPassed",
            payload={"unmet_condition_count": unmet_count},
            recorded_at=at,
        )
    else:
        events.record_event(
            validation_study_id=resolved_id,
            kind="ValidationRejected",
            payload={"reason": reasoning},
            recorded_at=at,
        )

    study_row = repository.assemble_validation_study(resolved_id)

    detected_biases = tuple(finding for finding in bias_findings if finding.detected)
    summary = (
        f"Validation study {resolved_id} for {target_type} {target_id} "
        f"(version {version}): {outcome} -- overall validation score "
        f"{overall_validation_score}."
    )
    statistical_findings = (
        f"Sharpe ratio (in-sample) {metrics['sharpe_ratio']}, out-of-sample "
        f"performance score {assessments['out_of_sample_performance']}, "
        f"{walk_forward.window_count} walk-forward window(s) generated."
    )
    bias_findings_text = ", ".join(
        f"{finding.bias_type}: {'detected' if finding.detected else 'clear'}"
        for finding in bias_findings
    )
    robustness_findings_text = ", ".join(
        f"{dimension}: {value}" for dimension, value in robustness.as_dict().items()
    )
    failure_conditions = (
        reasoning
        if outcome == "rejected"
        else (
            "non-critical bias(es) present: "
            + ", ".join(finding.bias_type for finding in detected_biases)
            if detected_biases
            else "no failure conditions detected"
        )
    )
    confidence_assessment = (
        f"overall validation score {overall_validation_score} against a validated "
        f"floor of {params.validated_score_floor} and rejection floor of "
        f"{params.rejection_score_floor}; statistical significance assessment "
        f"{assessments['statistical_significance']}."
    )
    recommendation = {
        "validated": (
            "This target is scientifically validated and may proceed to "
            "downstream lifecycle management."
        ),
        "conditionally_validated": (
            "This target is conditionally validated; address the flagged "
            "bias(es) before full reliance."
        ),
        "rejected": (
            "This target is rejected; do not proceed to downstream lifecycle "
            "management without new evidence."
        ),
    }[outcome]

    report_text = (
        f"{summary}\n\n"
        f"Statistical Findings: {statistical_findings}\n"
        f"Bias Findings: {bias_findings_text}\n"
        f"Robustness Findings: {robustness_findings_text}\n"
        f"Failure Conditions: {failure_conditions}\n"
        f"Confidence Assessment: {confidence_assessment}\n"
        f"Recommendation: {recommendation}"
    )

    snapshot_id = new_id()
    repository.insert_validation_snapshot(
        validation_snapshot_id=snapshot_id,
        validation_study_id=resolved_id,
        summary=summary,
        statistical_findings=statistical_findings,
        bias_findings=bias_findings_text,
        robustness_findings=robustness_findings_text,
        failure_conditions=failure_conditions,
        confidence_assessment=confidence_assessment,
        recommendation=recommendation,
        created_at=at,
    )
    snapshot_row = repository.assemble_validation_snapshot(snapshot_id)

    evidence_summary = {
        "biases_detected": Decimal(len(detected_biases)),
        "biases_total": Decimal(len(bias_findings)),
        "scientific_tests_run": Decimal(len(scientific_test_evidence)),
    }
    report_id = new_id()
    repository.insert_validation_report(
        validation_report_id=report_id,
        validation_study_id=resolved_id,
        report_text=report_text,
        metrics_summary=metrics,
        scores_summary={
            k: (v if v is not None else Decimal(0))
            for k, v in robustness.as_dict().items()
        },
        evidence_summary=evidence_summary,
        created_at=at,
    )
    report_row = repository.assemble_validation_report(report_id)

    if prior is not None:
        repository.insert_validation_history(
            validation_history_id=new_id(),
            target_type=target_type,
            target_id=target_id,
            previous_validation_study_id=prior.validation_study_id,
            new_validation_study_id=resolved_id,
            previous_score=prior.overall_validation_score,
            new_score=overall_validation_score,
            previous_outcome=prior.outcome,
            new_outcome=outcome,
            new_version=version,
            recorded_at=at,
        )
        events.record_event(
            validation_study_id=prior.validation_study_id,
            kind="ValidationSuperseded",
            payload={"superseded_by_validation_study_id": resolved_id},
            recorded_at=at,
        )

    return ValidationStudyResult(
        study=study_row,
        results=tuple(result_rows),
        scores=tuple(score_rows),
        evidence=tuple(evidence_rows),
        snapshot=snapshot_row,
        report=report_row,
    )
