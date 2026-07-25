"""`research.validation_science.scoring` tests -- pure, no database."""

from decimal import Decimal

import pytest

from aurum_core.research.validation_science.bias import BiasFinding
from aurum_core.research.validation_science.facts import ValidationEvidenceInput
from aurum_core.research.validation_science.robustness import RobustnessAssessment
from aurum_core.research.validation_science.scientific_tests import (
    EdgeDecayResult,
    WalkForwardConsistencyResult,
)
from aurum_core.research.validation_science.scoring import (
    KNOWN_VALIDATION_ASSESSMENT_DIMENSIONS,
    ValidationParameters,
    compute_base_assessment_scores,
    compute_bias_integrity,
    compute_cross_regime_robustness,
    compute_edge_persistence,
    compute_historical_robustness,
    compute_out_of_sample_performance,
    compute_overall_validation_score,
    compute_overfitting_control,
    compute_parameter_stability,
    compute_statistical_significance,
    compute_walk_forward_stability,
    default_validation_parameters,
)

D = Decimal
_RETURNS = tuple(D(v) for v in ["1", "0.5", "1.2", "0.8", "1.5", "0.9", "1.1", "1.3"])


def _finding(
    bias_type: str, *, detected: bool, value: Decimal | None = None
) -> BiasFinding:
    return BiasFinding(
        bias_type=bias_type, detected=detected, value=value, narrative="test finding"
    )


_CLEAN_FINDINGS = (
    _finding("look_ahead_bias", detected=False),
    _finding("survivorship_bias", detected=False),
    _finding("selection_bias", detected=False),
    _finding("data_leakage", detected=False),
    _finding("multiple_testing", detected=False, value=D("0.95")),
    _finding("optimisation_bias", detected=False),
    _finding("publication_bias", detected=False),
)

_EMPTY_ROBUSTNESS = RobustnessAssessment(
    market=None,
    time=None,
    instrument=None,
    volatility=None,
    liquidity=None,
    regime=None,
    execution=None,
    overall=None,
)
_EMPTY_OVERFITTING: dict[str, Decimal | None] = {
    "probability_of_backtest_overfitting": None,
    "deflated_sharpe_ratio": None,
    "whites_reality_check": None,
    "edge_stability_index": None,
    "parameter_stability_score": None,
}
_EMPTY_WALK_FORWARD = WalkForwardConsistencyResult(
    windows=(), window_count=0, consistency_score=None
)
_EMPTY_EDGE_DECAY = EdgeDecayResult(
    baseline_health_score=None,
    current_health_score=None,
    edge_age_days=0,
    decay_rate_per_day=None,
)


def test_known_validation_assessment_dimensions_has_nine_entries() -> None:
    assert len(KNOWN_VALIDATION_ASSESSMENT_DIMENSIONS) == 9


# --- ValidationParameters -------------------------------------------------


def test_default_validation_parameters_weights_sum_to_one() -> None:
    params = default_validation_parameters()
    assert sum(params.assessment_weights.values(), D("0")) == D("1")


def test_validation_parameters_raises_for_empty_weights() -> None:
    with pytest.raises(ValueError, match="assessment_weights"):
        ValidationParameters(assessment_weights={})


def test_validation_parameters_raises_for_negative_weight() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        ValidationParameters(assessment_weights={"a": D("-0.1"), "b": D("1.1")})


def test_validation_parameters_raises_when_weights_do_not_sum_to_one() -> None:
    with pytest.raises(ValueError, match="sum to exactly 1"):
        ValidationParameters(assessment_weights={"a": D("0.5")})


def test_validation_parameters_raises_for_nonpositive_target_sharpe() -> None:
    with pytest.raises(ValueError, match="target_sharpe_ratio"):
        ValidationParameters(target_sharpe_ratio=D("0"))


def test_validation_parameters_raises_when_rejection_floor_exceeds_validated_floor() -> (
    None
):
    with pytest.raises(ValueError, match="rejection_score_floor"):
        ValidationParameters(
            rejection_score_floor=D("0.9"), validated_score_floor=D("0.5")
        )


def test_validation_parameters_raises_when_validated_floor_above_one() -> None:
    with pytest.raises(ValueError, match="validated_score_floor"):
        ValidationParameters(
            validated_score_floor=D("1.5"), rejection_score_floor=D("0.1")
        )


def test_validation_parameters_raises_for_pbo_ceiling_out_of_range() -> None:
    with pytest.raises(ValueError, match="overfitting_pbo_ceiling"):
        ValidationParameters(overfitting_pbo_ceiling=D("1.5"))


# --- individual dimension functions -------------------------------------------------


def test_historical_robustness_zero_when_undefined() -> None:
    evidence = ValidationEvidenceInput()
    assert compute_historical_robustness(evidence, target_sharpe_ratio=D("1")) == D("0")


def test_historical_robustness_clamped_to_one() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=_RETURNS)
    result = compute_historical_robustness(evidence, target_sharpe_ratio=D("0.001"))
    assert result == D("1")


def test_out_of_sample_performance_zero_when_undefined() -> None:
    evidence = ValidationEvidenceInput()
    result = compute_out_of_sample_performance(evidence, target_sharpe_ratio=D("1"))
    assert result == D("0")


def test_walk_forward_stability_zero_when_none() -> None:
    assert compute_walk_forward_stability(_EMPTY_WALK_FORWARD) == D("0")


def test_walk_forward_stability_reflects_consistency_score() -> None:
    result = WalkForwardConsistencyResult(
        windows=(), window_count=3, consistency_score=D("1")
    )
    assert compute_walk_forward_stability(result) == D("1")


def test_cross_regime_robustness_zero_when_none() -> None:
    assert compute_cross_regime_robustness(_EMPTY_ROBUSTNESS) == D("0")


def test_cross_regime_robustness_reflects_regime_value() -> None:
    robustness = RobustnessAssessment(
        market=None,
        time=None,
        instrument=None,
        volatility=None,
        liquidity=None,
        regime=D("0.6"),
        execution=None,
        overall=None,
    )
    assert compute_cross_regime_robustness(robustness) == D("0.6")


def test_parameter_stability_zero_when_missing_key() -> None:
    assert compute_parameter_stability(_EMPTY_OVERFITTING) == D("0")


def test_parameter_stability_reflects_value() -> None:
    overfitting = dict(_EMPTY_OVERFITTING)
    overfitting["parameter_stability_score"] = D("0.8")
    assert compute_parameter_stability(overfitting) == D("0.8")


def test_statistical_significance_zero_when_no_multiple_testing_finding() -> None:
    assert compute_statistical_significance(()) == D("0")


def test_statistical_significance_reflects_finding_value() -> None:
    findings = (_finding("multiple_testing", detected=False, value=D("0.99")),)
    assert compute_statistical_significance(findings) == D("0.99")


def test_edge_persistence_zero_when_decay_rate_none() -> None:
    assert compute_edge_persistence(_EMPTY_EDGE_DECAY) == D("0")


def test_edge_persistence_high_for_low_decay() -> None:
    decay = EdgeDecayResult(
        baseline_health_score=D("0.9"),
        current_health_score=D("0.89"),
        edge_age_days=10,
        decay_rate_per_day=D("0.001"),
    )
    result = compute_edge_persistence(decay)
    assert result == D("0.999")


def test_edge_persistence_clamped_to_one_for_negative_decay() -> None:
    decay = EdgeDecayResult(
        baseline_health_score=D("0.5"),
        current_health_score=D("0.9"),
        edge_age_days=10,
        decay_rate_per_day=D("-0.04"),
    )
    assert compute_edge_persistence(decay) == D("1")


def test_overfitting_control_zero_when_pbo_missing() -> None:
    assert compute_overfitting_control(_EMPTY_OVERFITTING) == D("0")


def test_overfitting_control_inverts_pbo() -> None:
    overfitting = dict(_EMPTY_OVERFITTING)
    overfitting["probability_of_backtest_overfitting"] = D("0.3")
    assert compute_overfitting_control(overfitting) == D("0.7")


def test_bias_integrity_zero_for_empty_findings() -> None:
    assert compute_bias_integrity(()) == D("0")


def test_bias_integrity_one_when_nothing_detected() -> None:
    assert compute_bias_integrity(_CLEAN_FINDINGS) == D("1")


def test_bias_integrity_fraction_clean() -> None:
    findings = (*_CLEAN_FINDINGS[:-1], _finding("publication_bias", detected=True))
    assert compute_bias_integrity(findings) == D("6") / D("7")


# --- compute_base_assessment_scores / compute_overall_validation_score -------------------------------------------------


def test_compute_base_assessment_scores_returns_all_nine_dimensions() -> None:
    evidence = ValidationEvidenceInput(in_sample_returns=_RETURNS)
    result = compute_base_assessment_scores(
        evidence=evidence,
        robustness=_EMPTY_ROBUSTNESS,
        overfitting_metrics=_EMPTY_OVERFITTING,
        bias_findings=_CLEAN_FINDINGS,
        edge_decay=_EMPTY_EDGE_DECAY,
        walk_forward=_EMPTY_WALK_FORWARD,
        parameters=default_validation_parameters(),
    )
    assert set(result.keys()) == KNOWN_VALIDATION_ASSESSMENT_DIMENSIONS


def test_compute_overall_validation_score_zero_when_all_assessments_zero() -> None:
    params = default_validation_parameters()
    assessments = {name: D("0") for name in params.assessment_weights}
    assert compute_overall_validation_score(
        assessments=assessments, parameters=params
    ) == D("0")


def test_compute_overall_validation_score_one_when_all_assessments_one() -> None:
    params = default_validation_parameters()
    assessments = {name: D("1") for name in params.assessment_weights}
    assert compute_overall_validation_score(
        assessments=assessments, parameters=params
    ) == D("1")


def test_compute_overall_validation_score_ignores_unweighted_keys() -> None:
    params = ValidationParameters(assessment_weights={"historical_robustness": D("1")})
    assessments = {"historical_robustness": D("0.5"), "unused_dimension": D("999")}
    assert compute_overall_validation_score(
        assessments=assessments, parameters=params
    ) == D("0.5")
