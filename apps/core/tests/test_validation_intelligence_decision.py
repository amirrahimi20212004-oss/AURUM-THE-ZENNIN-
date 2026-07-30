"""The validation decision (`docs/75` §9, ADR-0059) -- proof the
outcome, score, and reasoning are entirely `research.validation_science
.decision`/`.scoring`'s own computation, never a second decision logic
layered on top."""

from decimal import Decimal

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.research.validation_science.decision import determine_validation_outcome
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.scoring import (
    compute_base_assessment_scores,
    compute_overall_validation_score,
    default_validation_parameters,
)
from aurum_core.validation_intelligence.decision import ValidationDecision, decide
from aurum_core.validation_intelligence.evidence import build_validation_evidence
from aurum_core.validation_intelligence.robustness import (
    RobustnessTestResult,
    run_robustness_testing,
)
from aurum_core.validation_intelligence.sensitivity import (
    SensitivityAnalysisResult,
    run_sensitivity_analysis,
)
from aurum_core.validation_intelligence.statistical import (
    StatisticalValidationResult,
    run_statistical_validation,
)
from aurum_core.validation_intelligence.walkforward import (
    WalkForwardValidationResult,
    run_walk_forward_validation,
)
from support.validation_intelligence_fixtures import (
    NOW,
    D,
    make_hypothesis,
    make_series,
)

_HYP = make_hypothesis()
_ALTERNATING: list[str | None] = [str(v) for v in ([1, -1] * 20)]


def _full_pipeline(
    magnitudes: list[str | None],
) -> tuple[
    ValidationEvidenceInput,
    StatisticalValidationResult,
    WalkForwardValidationResult,
    RobustnessTestResult,
    SensitivityAnalysisResult,
]:
    from datetime import timedelta

    bundle = build_validation_evidence(
        _HYP,
        in_sample_observations=make_series(magnitudes),
        walk_forward_start=NOW,
        walk_forward_end=NOW + timedelta(days=365),
    )
    rng = SeededRng(seed=1)
    statistical = run_statistical_validation(bundle.evidence, rng=rng)
    walk_forward = run_walk_forward_validation(
        bundle.evidence,
        start=NOW,
        end=NOW + timedelta(days=365),
        train_span=timedelta(days=90),
        test_span=timedelta(days=30),
        rolling_window_size=3,
        fold_count=4,
    )
    robustness = run_robustness_testing(bundle.evidence, rng=rng)
    sensitivity = run_sensitivity_analysis(bundle.evidence, rng=rng)
    return bundle.evidence, statistical, walk_forward, robustness, sensitivity


def _decision(magnitudes: list[str | None]) -> ValidationDecision:
    evidence, statistical, walk_forward, robustness, sensitivity = _full_pipeline(
        magnitudes
    )
    return decide(
        evidence=evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )


# --- reuse proof: the decision equals validation_science's own computation ---------


def test_decision_equals_the_shipped_computation() -> None:
    evidence, statistical, walk_forward, robustness, sensitivity = _full_pipeline(
        _ALTERNATING
    )
    decision = decide(
        evidence=evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    parameters = default_validation_parameters()
    expected_assessments = compute_base_assessment_scores(
        evidence=evidence,
        robustness=robustness.assessment,
        overfitting_metrics=sensitivity.overfitting_metrics,
        bias_findings=statistical.bias_findings,
        edge_decay=robustness.edge_decay,
        walk_forward=walk_forward.walk_forward,
        parameters=parameters,
    )
    expected_score = compute_overall_validation_score(
        assessments=expected_assessments, parameters=parameters
    )
    expected_outcome, expected_reasoning = determine_validation_outcome(
        overall_validation_score=expected_score,
        bias_findings=statistical.bias_findings,
        overfitting_metrics=sensitivity.overfitting_metrics,
        parameters=parameters,
    )
    assert decision.assessments == expected_assessments
    assert decision.overall_score == expected_score
    assert decision.outcome == expected_outcome
    assert decision.reasoning == expected_reasoning


# --- outcome vocabulary ----------------------------------------------------------


def test_outcome_is_one_of_the_three_named_values() -> None:
    decision = _decision(_ALTERNATING)
    assert decision.outcome in {"validated", "conditionally_validated", "rejected"}


def test_clean_evidence_over_the_floor_validates() -> None:
    """A long, consistent, positive series with clean bias flags."""
    clean_series: list[str | None] = [str(v) for v in [2, 1, 3, 2, 1] * 10]
    decision = _decision(clean_series)
    assert decision.outcome in {"validated", "conditionally_validated"}


def test_empty_evidence_is_rejected() -> None:
    decision = _decision([])
    assert decision.outcome == "rejected"


# --- default parameters -----------------------------------------------------------


def test_default_parameters_are_used_when_none_supplied() -> None:
    decision = _decision(_ALTERNATING)
    assert decision.parameters == default_validation_parameters()


def test_custom_parameters_are_honoured() -> None:
    from aurum_core.research.validation_science.scoring import ValidationParameters

    evidence, statistical, walk_forward, robustness, sensitivity = _full_pipeline(
        _ALTERNATING
    )
    custom = ValidationParameters(validated_score_floor=D("0.99"))
    decision = decide(
        evidence=evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
        parameters=custom,
    )
    assert decision.parameters is custom


def test_impossibly_high_validated_floor_forces_a_lower_outcome() -> None:
    from aurum_core.research.validation_science.scoring import ValidationParameters

    evidence, statistical, walk_forward, robustness, sensitivity = _full_pipeline(
        _ALTERNATING
    )
    custom = ValidationParameters(validated_score_floor=D("0.999999"))
    decision = decide(
        evidence=evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
        parameters=custom,
    )
    assert decision.outcome != "validated"


# --- assessments -------------------------------------------------------------------


def test_there_are_nine_assessment_dimensions() -> None:
    decision = _decision(_ALTERNATING)
    assert len(decision.assessments) == 9


@pytest.mark.parametrize(
    "dimension",
    [
        "historical_robustness",
        "out_of_sample_performance",
        "walk_forward_stability",
        "cross_regime_robustness",
        "parameter_stability",
        "statistical_significance",
        "edge_persistence",
        "overfitting_control",
        "bias_integrity",
    ],
)
def test_assessment_dimension_present(dimension: str) -> None:
    decision = _decision(_ALTERNATING)
    assert dimension in decision.assessments


def test_overall_score_is_the_weighted_sum_of_assessments() -> None:
    decision = _decision(_ALTERNATING)
    expected = sum(
        (
            decision.assessments[name] * weight
            for name, weight in decision.parameters.assessment_weights.items()
        ),
        Decimal(0),
    )
    assert decision.overall_score == expected


# --- determinism and immutability ---------------------------------------------------


def test_decide_is_deterministic() -> None:
    evidence, statistical, walk_forward, robustness, sensitivity = _full_pipeline(
        _ALTERNATING
    )
    first = decide(
        evidence=evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    second = decide(
        evidence=evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    assert first == second


def test_decision_is_frozen() -> None:
    decision = _decision(_ALTERNATING)
    with pytest.raises(AttributeError):
        decision.outcome = "validated"  # type: ignore[misc]


def test_reasoning_is_never_empty() -> None:
    cases: tuple[list[str | None], list[str | None], list[str | None]] = (
        _ALTERNATING,
        [],
        ["1"],
    )
    for magnitudes in cases:
        decision = _decision(magnitudes)
        assert decision.reasoning
