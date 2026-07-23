"""`portfolio.risk_governance.decision` tests -- pure, no database."""

from decimal import Decimal

import pytest

from aurum_core.portfolio.risk_governance.constraints import ViolationRecord
from aurum_core.portfolio.risk_governance.decision import (
    determine_governance_decision,
)
from aurum_core.portfolio.risk_governance.scoring import RiskGovernanceParameters

D = Decimal
_PARAMS = RiskGovernanceParameters(
    approval_score_floor=D("0.70"), rejection_score_floor=D("0.40")
)


def _violation(
    *, constraint_type: str = "max_position_size", severity: str
) -> ViolationRecord:
    return ViolationRecord(
        constraint_type=constraint_type,
        observed_value=D("0.5"),
        threshold=D("0.4"),
        severity=severity,
        recommendation="Reduce it.",
    )


def test_no_violations_high_score_is_approved() -> None:
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.90"), violations=(), parameters=_PARAMS
    )
    assert outcome == "approved"
    assert "Approved:" in reasoning
    assert "0.90" in reasoning


def test_no_violations_score_exactly_at_approval_floor_is_approved() -> None:
    outcome, _ = determine_governance_decision(
        overall_governance_score=D("0.70"), violations=(), parameters=_PARAMS
    )
    assert outcome == "approved"


def test_no_violations_score_just_below_approval_floor_is_approved_with_warnings() -> (
    None
):
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.69"), violations=(), parameters=_PARAMS
    )
    assert outcome == "approved_with_warnings"
    assert "Approved with warnings:" in reasoning


def test_low_severity_violation_with_high_score_is_approved_with_warnings() -> None:
    violations = (_violation(severity="low"),)
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.95"), violations=violations, parameters=_PARAMS
    )
    assert outcome == "approved_with_warnings"
    assert "1 violation(s)" in reasoning


def test_medium_and_high_severity_violations_do_not_force_rejection() -> None:
    for severity in ("medium", "high"):
        violations = (_violation(severity=severity),)
        outcome, _ = determine_governance_decision(
            overall_governance_score=D("0.90"),
            violations=violations,
            parameters=_PARAMS,
        )
        assert outcome == "approved_with_warnings"


def test_score_exactly_at_rejection_floor_is_not_rejected_by_score_alone() -> None:
    outcome, _ = determine_governance_decision(
        overall_governance_score=D("0.40"), violations=(), parameters=_PARAMS
    )
    assert outcome == "approved_with_warnings"


def test_score_just_below_rejection_floor_is_rejected() -> None:
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.39"), violations=(), parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "below the rejection floor" in reasoning


def test_score_just_below_rejection_floor_rejected_even_with_no_violations() -> None:
    outcome, _ = determine_governance_decision(
        overall_governance_score=D("0"), violations=(), parameters=_PARAMS
    )
    assert outcome == "rejected"


def test_single_critical_violation_forces_rejection_regardless_of_score() -> None:
    violations = (_violation(severity="critical"),)
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.99"), violations=violations, parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "critical violation(s)" in reasoning
    assert "max_position_size" in reasoning


def test_critical_violation_overrides_a_perfect_score() -> None:
    violations = (_violation(severity="critical"),)
    outcome, _ = determine_governance_decision(
        overall_governance_score=D("1"), violations=violations, parameters=_PARAMS
    )
    assert outcome == "rejected"


def test_critical_violation_takes_priority_over_low_score_rejection_message() -> None:
    violations = (_violation(severity="critical"),)
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.10"), violations=violations, parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "capital preservation overrides expected return" in reasoning


def test_multiple_critical_violations_are_all_named_in_reasoning() -> None:
    violations = (
        _violation(constraint_type="max_position_size", severity="critical"),
        _violation(constraint_type="cash_reserve_requirement", severity="critical"),
    )
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.90"), violations=violations, parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "2 critical violation(s)" in reasoning
    assert "max_position_size" in reasoning
    assert "cash_reserve_requirement" in reasoning


def test_mix_of_critical_and_non_critical_violations_still_rejects() -> None:
    violations = (
        _violation(constraint_type="max_position_size", severity="low"),
        _violation(constraint_type="max_leverage", severity="critical"),
    )
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.90"), violations=violations, parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "1 critical violation(s)" in reasoning
    assert "max_leverage" in reasoning
    assert "max_position_size" not in reasoning


def test_approved_reasoning_mentions_no_constraint_violations() -> None:
    _, reasoning = determine_governance_decision(
        overall_governance_score=D("0.85"), violations=(), parameters=_PARAMS
    )
    assert "no constraint violations" in reasoning


def test_custom_floors_shift_the_decision_boundary() -> None:
    params = RiskGovernanceParameters(
        approval_score_floor=D("0.95"), rejection_score_floor=D("0.90")
    )
    outcome, _ = determine_governance_decision(
        overall_governance_score=D("0.92"), violations=(), parameters=params
    )
    assert outcome == "approved_with_warnings"


def test_zero_score_with_default_floors_is_rejected() -> None:
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0"), violations=(), parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "0" in reasoning


def test_both_floors_at_zero_never_rejects_on_score_alone() -> None:
    params = RiskGovernanceParameters(
        approval_score_floor=D("0"), rejection_score_floor=D("0")
    )
    outcome, _ = determine_governance_decision(
        overall_governance_score=D("0"), violations=(), parameters=params
    )
    assert outcome == "approved"


def test_multiple_low_severity_violations_counted_correctly_in_reasoning() -> None:
    violations = (
        _violation(constraint_type="max_position_size", severity="low"),
        _violation(constraint_type="max_leverage", severity="low"),
        _violation(constraint_type="risk_budget", severity="low"),
    )
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.9"), violations=violations, parameters=_PARAMS
    )
    assert outcome == "approved_with_warnings"
    assert "3 violation(s)" in reasoning


def test_reasoning_for_approved_with_warnings_mentions_the_score() -> None:
    _, reasoning = determine_governance_decision(
        overall_governance_score=D("0.55"), violations=(), parameters=_PARAMS
    )
    assert "0.55" in reasoning


def test_reasoning_for_score_based_rejection_mentions_the_actual_score() -> None:
    _, reasoning = determine_governance_decision(
        overall_governance_score=D("0.12"), violations=(), parameters=_PARAMS
    )
    assert "0.12" in reasoning


def test_critical_violation_reasoning_takes_priority_over_score_based_wording() -> None:
    """When both a critical violation and a below-rejection-floor score
    are present, the reasoning must still cite the critical violation
    (capital preservation overrides expected return), never the score-
    based wording -- the two rejection paths are mutually exclusive by
    construction (`decision.py`'s own ordering)."""
    violations = (_violation(severity="critical"),)
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=D("0.01"), violations=violations, parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "capital preservation overrides expected return" in reasoning
    assert "below the rejection floor" not in reasoning


@pytest.mark.parametrize(
    "score,violations,expected",
    [
        (D("1"), (), "approved"),
        (D("0.70"), (), "approved"),
        (D("0.69"), (), "approved_with_warnings"),
        (D("0.40"), (), "approved_with_warnings"),
        (D("0.39"), (), "rejected"),
        (D("0"), (), "rejected"),
    ],
)
def test_outcome_is_one_of_three_known_values_across_score_boundaries(
    score: Decimal, violations: tuple[ViolationRecord, ...], expected: str
) -> None:
    outcome, reasoning = determine_governance_decision(
        overall_governance_score=score, violations=violations, parameters=_PARAMS
    )
    assert outcome == expected
    assert outcome in ("approved", "approved_with_warnings", "rejected")
    assert reasoning


def test_custom_floors_reject_below_custom_rejection_floor() -> None:
    params = RiskGovernanceParameters(
        approval_score_floor=D("0.95"), rejection_score_floor=D("0.90")
    )
    outcome, _ = determine_governance_decision(
        overall_governance_score=D("0.89"), violations=(), parameters=params
    )
    assert outcome == "rejected"
