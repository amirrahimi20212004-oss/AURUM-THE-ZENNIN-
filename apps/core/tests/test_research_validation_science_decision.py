"""`research.validation_science.decision` tests -- pure, no database."""

from decimal import Decimal

from aurum_core.research.validation_science.bias import BiasFinding
from aurum_core.research.validation_science.decision import determine_validation_outcome
from aurum_core.research.validation_science.scoring import (
    ValidationParameters,
    default_validation_parameters,
)

D = Decimal


def _finding(bias_type: str, *, detected: bool) -> BiasFinding:
    return BiasFinding(
        bias_type=bias_type, detected=detected, value=None, narrative="x"
    )


_NO_FINDINGS: tuple[BiasFinding, ...] = ()
_NO_OVERFITTING: dict[str, Decimal | None] = {
    "probability_of_backtest_overfitting": None
}


def test_high_score_no_bias_is_validated() -> None:
    params = default_validation_parameters()
    outcome, reasoning = determine_validation_outcome(
        overall_validation_score=D("0.95"),
        bias_findings=_NO_FINDINGS,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "validated"
    assert "Validated" in reasoning


def test_critical_bias_forces_rejection_regardless_of_score() -> None:
    params = default_validation_parameters()
    findings = (_finding("look_ahead_bias", detected=True),)
    outcome, reasoning = determine_validation_outcome(
        overall_validation_score=D("0.99"),
        bias_findings=findings,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "rejected"
    assert "critical bias" in reasoning
    assert "look_ahead_bias" in reasoning


def test_second_critical_bias_type_also_forces_rejection() -> None:
    params = default_validation_parameters()
    findings = (_finding("data_leakage", detected=True),)
    outcome, _ = determine_validation_outcome(
        overall_validation_score=D("0.99"),
        bias_findings=findings,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "rejected"


def test_pbo_above_ceiling_forces_rejection_regardless_of_score() -> None:
    params = default_validation_parameters()
    overfitting: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": D("0.9")
    }
    outcome, reasoning = determine_validation_outcome(
        overall_validation_score=D("0.99"),
        bias_findings=_NO_FINDINGS,
        overfitting_metrics=overfitting,
        parameters=params,
    )
    assert outcome == "rejected"
    assert "overfitting" in reasoning


def test_pbo_at_ceiling_boundary_does_not_reject() -> None:
    params = default_validation_parameters()
    overfitting: dict[str, Decimal | None] = {
        "probability_of_backtest_overfitting": params.overfitting_pbo_ceiling
    }
    outcome, _ = determine_validation_outcome(
        overall_validation_score=D("0.95"),
        bias_findings=_NO_FINDINGS,
        overfitting_metrics=overfitting,
        parameters=params,
    )
    assert outcome == "validated"


def test_score_below_rejection_floor_is_rejected() -> None:
    params = default_validation_parameters()
    outcome, reasoning = determine_validation_outcome(
        overall_validation_score=params.rejection_score_floor - D("0.01"),
        bias_findings=_NO_FINDINGS,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "rejected"
    assert "rejection floor" in reasoning


def test_score_between_floors_with_no_bias_is_conditionally_validated() -> None:
    params = default_validation_parameters()
    mid_score = (params.rejection_score_floor + params.validated_score_floor) / D("2")
    outcome, reasoning = determine_validation_outcome(
        overall_validation_score=mid_score,
        bias_findings=_NO_FINDINGS,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "conditionally_validated"
    assert "Conditionally validated" in reasoning


def test_non_critical_bias_forces_conditionally_validated_even_at_high_score() -> None:
    params = default_validation_parameters()
    findings = (_finding("survivorship_bias", detected=True),)
    outcome, reasoning = determine_validation_outcome(
        overall_validation_score=D("0.95"),
        bias_findings=findings,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "conditionally_validated"
    assert "survivorship_bias" in reasoning


def test_multiple_non_critical_biases_all_named_in_reasoning() -> None:
    params = default_validation_parameters()
    findings = (
        _finding("survivorship_bias", detected=True),
        _finding("selection_bias", detected=True),
    )
    outcome, reasoning = determine_validation_outcome(
        overall_validation_score=D("0.95"),
        bias_findings=findings,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "conditionally_validated"
    assert "survivorship_bias" in reasoning
    assert "selection_bias" in reasoning


def test_score_at_validated_floor_boundary_is_validated() -> None:
    params = default_validation_parameters()
    outcome, _ = determine_validation_outcome(
        overall_validation_score=params.validated_score_floor,
        bias_findings=_NO_FINDINGS,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "validated"


def test_score_at_rejection_floor_boundary_is_not_rejected() -> None:
    params = default_validation_parameters()
    outcome, _ = determine_validation_outcome(
        overall_validation_score=params.rejection_score_floor,
        bias_findings=_NO_FINDINGS,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome != "rejected"


def test_undetected_findings_do_not_affect_outcome() -> None:
    params = default_validation_parameters()
    findings = tuple(
        _finding(bias_type, detected=False)
        for bias_type in (
            "look_ahead_bias",
            "survivorship_bias",
            "selection_bias",
            "data_leakage",
            "multiple_testing",
            "optimisation_bias",
            "publication_bias",
        )
    )
    outcome, _ = determine_validation_outcome(
        overall_validation_score=D("0.95"),
        bias_findings=findings,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "validated"


def test_custom_critical_bias_types_change_which_bias_is_fatal() -> None:
    params = ValidationParameters(critical_bias_types=frozenset({"selection_bias"}))
    findings = (_finding("selection_bias", detected=True),)
    outcome, _ = determine_validation_outcome(
        overall_validation_score=D("0.99"),
        bias_findings=findings,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "rejected"


def test_default_critical_types_no_longer_fatal_when_overridden() -> None:
    params = ValidationParameters(critical_bias_types=frozenset({"selection_bias"}))
    findings = (_finding("look_ahead_bias", detected=True),)
    outcome, _ = determine_validation_outcome(
        overall_validation_score=D("0.95"),
        bias_findings=findings,
        overfitting_metrics=_NO_OVERFITTING,
        parameters=params,
    )
    assert outcome == "conditionally_validated"
