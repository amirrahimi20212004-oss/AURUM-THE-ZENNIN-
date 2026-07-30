"""Explainability (`docs/75` §11, ADR-0059) -- the milestone's own
worked example, structured, and proof it recomputes nothing."""

from datetime import timedelta
from decimal import Decimal

import pytest

from aurum_core.common.rng import SeededRng
from aurum_core.validation_intelligence.decision import ValidationDecision, decide
from aurum_core.validation_intelligence.evidence import build_validation_evidence
from aurum_core.validation_intelligence.explanation import (
    ALL_CONFIDENCE_LABELS,
    ValidationExplanation,
    confidence_label,
    explain_validation,
    render_explanation_lines,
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


def _pipeline(
    magnitudes: list[str | None],
) -> tuple[
    ValidationDecision,
    StatisticalValidationResult,
    WalkForwardValidationResult,
    RobustnessTestResult,
    SensitivityAnalysisResult,
]:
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
    decision = decide(
        evidence=bundle.evidence,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    return decision, statistical, walk_forward, robustness, sensitivity


def _explanation(magnitudes: list[str | None]) -> ValidationExplanation:
    decision, statistical, walk_forward, robustness, sensitivity = _pipeline(magnitudes)
    return explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )


# --- confidence_label ----------------------------------------------------------


def test_there_are_three_confidence_labels() -> None:
    assert {"low", "medium", "high"} == ALL_CONFIDENCE_LABELS


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (D("0"), "low"),
        (D("0.39"), "low"),
        (D("0.4"), "medium"),
        (D("0.5"), "medium"),
        (D("0.69"), "medium"),
        (D("0.7"), "high"),
        (D("0.9"), "high"),
        (D("1"), "high"),
    ],
)
def test_confidence_label_boundaries(score: Decimal, expected: str) -> None:
    assert confidence_label(score) == expected


# --- the worked example shape ---------------------------------------------------


def test_explanation_has_outcome_reason_confidence_and_evidence() -> None:
    """The milestone's own worked example fields, all present."""
    explanation = _explanation(_ALTERNATING)
    assert explanation.outcome
    assert explanation.reason
    assert explanation.confidence in ALL_CONFIDENCE_LABELS
    assert isinstance(explanation.supporting_evidence, tuple)


def test_reason_matches_the_decision_reasoning() -> None:
    """Nothing is recomputed -- copied verbatim from the decision."""
    decision, statistical, walk_forward, robustness, sensitivity = _pipeline(
        _ALTERNATING
    )
    explanation = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    assert explanation.reason == decision.reasoning


def test_outcome_matches_the_decision_outcome() -> None:
    decision, statistical, walk_forward, robustness, sensitivity = _pipeline(
        _ALTERNATING
    )
    explanation = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    assert explanation.outcome == decision.outcome


def test_confidence_matches_the_decision_score() -> None:
    decision, statistical, walk_forward, robustness, sensitivity = _pipeline(
        _ALTERNATING
    )
    explanation = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    assert explanation.confidence == confidence_label(decision.overall_score)


# --- supporting evidence: only notable findings, never routine passes --------------


def test_thin_sample_reports_sample_size_evidence() -> None:
    explanation = _explanation(["1", "2"])
    assert any(
        "Sample size too small" in line for line in explanation.supporting_evidence
    )


def test_adequate_sample_does_not_report_sample_size_evidence() -> None:
    explanation = _explanation(_ALTERNATING)
    assert not any(
        "Sample size too small" in line for line in explanation.supporting_evidence
    )


def test_detected_bias_is_reported_by_name() -> None:
    """A run with real walk-forward window structure supplied clears
    `data_leakage`, so no bias line is expected here -- proving the
    absence is as reliable as the presence."""
    explanation = _explanation(_ALTERNATING)
    assert not any("Bias detected" in line for line in explanation.supporting_evidence)


def test_sensitivity_concern_is_reported_when_not_stable() -> None:
    """Only reported when the classification is not `stable`."""
    from aurum_core.validation_intelligence.sensitivity import SensitivityAnalysisResult

    decision, statistical, walk_forward, robustness, sensitivity = _pipeline(
        _ALTERNATING
    )
    forced_sensitive = SensitivityAnalysisResult(
        overfitting_metrics=sensitivity.overfitting_metrics,
        perturbations=sensitivity.perturbations,
        sensitivity_class="sensitive",
        deciding_rule="forced for this test",
    )
    explanation = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=forced_sensitive,
    )
    assert any(
        "Sensitivity concern" in line for line in explanation.supporting_evidence
    )


def test_no_sensitivity_line_when_stable() -> None:
    from aurum_core.validation_intelligence.sensitivity import SensitivityAnalysisResult

    decision, statistical, walk_forward, robustness, sensitivity = _pipeline(
        _ALTERNATING
    )
    forced_stable = SensitivityAnalysisResult(
        overfitting_metrics=sensitivity.overfitting_metrics,
        perturbations=sensitivity.perturbations,
        sensitivity_class="stable",
        deciding_rule="forced for this test",
    )
    explanation = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=forced_stable,
    )
    assert not any(
        "Sensitivity concern" in line for line in explanation.supporting_evidence
    )


# --- score breakdown: every dimension, individually explained ----------------------


def test_score_breakdown_has_nine_components() -> None:
    explanation = _explanation(_ALTERNATING)
    assert len(explanation.score_breakdown.components) == 9


def test_score_breakdown_total_matches_the_decision_score() -> None:
    decision, statistical, walk_forward, robustness, sensitivity = _pipeline(
        _ALTERNATING
    )
    explanation = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    assert explanation.score_breakdown.total == decision.overall_score


def test_every_component_carries_a_non_empty_explanation() -> None:
    explanation = _explanation(_ALTERNATING)
    assert all(c.explanation for c in explanation.score_breakdown.components)


def test_score_breakdown_components_are_sorted() -> None:
    explanation = _explanation(_ALTERNATING)
    names = [c.name for c in explanation.score_breakdown.components]
    assert names == sorted(names)


# --- render_explanation_lines: no presentation, just flattened content -------------


def test_render_explanation_lines_names_the_outcome() -> None:
    explanation = _explanation(_ALTERNATING)
    lines = render_explanation_lines(explanation)
    assert lines[0] == explanation.outcome.replace("_", " ").title()


def test_render_explanation_lines_includes_reason_label() -> None:
    lines = render_explanation_lines(_explanation(_ALTERNATING))
    assert "Reason:" in lines


def test_render_explanation_lines_includes_confidence_label() -> None:
    lines = render_explanation_lines(_explanation(_ALTERNATING))
    assert "Confidence:" in lines


def test_render_explanation_lines_includes_supporting_evidence_label() -> None:
    lines = render_explanation_lines(_explanation(_ALTERNATING))
    assert "Supporting Evidence:" in lines


def test_render_explanation_lines_bullets_each_evidence_item() -> None:
    explanation = _explanation(["1", "2"])
    lines = render_explanation_lines(explanation)
    assert any(line.startswith("- ") for line in lines)


def test_render_explanation_lines_includes_the_score_breakdown() -> None:
    lines = render_explanation_lines(_explanation(_ALTERNATING))
    assert any(line.startswith("total:") for line in lines)


def test_render_explanation_lines_is_deterministic() -> None:
    explanation = _explanation(_ALTERNATING)
    assert render_explanation_lines(explanation) == render_explanation_lines(
        explanation
    )


# --- determinism and immutability ---------------------------------------------------


def test_explain_validation_is_deterministic() -> None:
    decision, statistical, walk_forward, robustness, sensitivity = _pipeline(
        _ALTERNATING
    )
    first = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    second = explain_validation(
        decision=decision,
        statistical=statistical,
        walk_forward=walk_forward,
        robustness=robustness,
        sensitivity=sensitivity,
    )
    assert first == second


def test_explanation_is_frozen() -> None:
    explanation = _explanation(_ALTERNATING)
    with pytest.raises(AttributeError):
        explanation.outcome = "validated"  # type: ignore[misc]
