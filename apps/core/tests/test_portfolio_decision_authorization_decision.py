"""`portfolio.decision_authorization.decision` tests -- pure, no
database.
"""

from decimal import Decimal

import pytest

from aurum_core.portfolio.decision_authorization.conditions import (
    DecisionConditionResult,
)
from aurum_core.portfolio.decision_authorization.decision import (
    determine_decision_outcome,
)
from aurum_core.portfolio.decision_authorization.scoring import DecisionParameters

D = Decimal
_PARAMS = DecisionParameters(
    approval_score_floor=D("0.70"), rejection_score_floor=D("0.40")
)


def _condition(
    *, condition_type: str, satisfied: bool, detail: str = "detail"
) -> DecisionConditionResult:
    return DecisionConditionResult(
        condition_type=condition_type, satisfied=satisfied, detail=detail
    )


def _all_satisfied_conditions() -> tuple[DecisionConditionResult, ...]:
    return tuple(
        _condition(condition_type=name, satisfied=True)
        for name in (
            "risk_review_approved",
            "no_critical_violations",
            "allocation_published",
            "research_complete",
            "required_evidence_present",
            "governance_complete",
        )
    )


def _conditions_with(**overrides: bool) -> tuple[DecisionConditionResult, ...]:
    base = {
        "risk_review_approved": True,
        "no_critical_violations": True,
        "allocation_published": True,
        "research_complete": True,
        "required_evidence_present": True,
        "governance_complete": True,
    }
    base.update(overrides)
    return tuple(
        _condition(condition_type=name, satisfied=satisfied)
        for name, satisfied in base.items()
    )


def test_all_conditions_satisfied_high_score_is_approved() -> None:
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=D("0.90"),
        conditions=_all_satisfied_conditions(),
        parameters=_PARAMS,
    )
    assert outcome == "approved"
    assert "Approved:" in reasoning
    assert "0.90" in reasoning


def test_score_exactly_at_approval_floor_is_approved() -> None:
    outcome, _ = determine_decision_outcome(
        overall_decision_score=D("0.70"),
        conditions=_all_satisfied_conditions(),
        parameters=_PARAMS,
    )
    assert outcome == "approved"


def test_score_just_below_approval_floor_is_approved_with_conditions() -> None:
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=D("0.69"),
        conditions=_all_satisfied_conditions(),
        parameters=_PARAMS,
    )
    assert outcome == "approved_with_conditions"
    assert "Approved with conditions:" in reasoning


def test_one_unmet_condition_with_high_score_is_approved_with_conditions() -> None:
    conditions = _conditions_with(allocation_published=False)
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=D("0.95"), conditions=conditions, parameters=_PARAMS
    )
    assert outcome == "approved_with_conditions"
    assert "1 condition(s) unmet" in reasoning
    assert "allocation_published" in reasoning


def test_multiple_unmet_conditions_are_all_named_in_reasoning() -> None:
    conditions = _conditions_with(allocation_published=False, research_complete=False)
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=D("0.95"), conditions=conditions, parameters=_PARAMS
    )
    assert outcome == "approved_with_conditions"
    assert "2 condition(s) unmet" in reasoning
    assert "allocation_published" in reasoning
    assert "research_complete" in reasoning


def test_score_exactly_at_rejection_floor_is_not_rejected_by_score_alone() -> None:
    outcome, _ = determine_decision_outcome(
        overall_decision_score=D("0.40"),
        conditions=_all_satisfied_conditions(),
        parameters=_PARAMS,
    )
    assert outcome == "approved_with_conditions"


def test_score_just_below_rejection_floor_is_rejected() -> None:
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=D("0.39"),
        conditions=_all_satisfied_conditions(),
        parameters=_PARAMS,
    )
    assert outcome == "rejected"
    assert "below the rejection floor" in reasoning


def test_zero_score_rejected_even_with_all_conditions_satisfied() -> None:
    outcome, _ = determine_decision_outcome(
        overall_decision_score=D("0"),
        conditions=_all_satisfied_conditions(),
        parameters=_PARAMS,
    )
    assert outcome == "rejected"


def test_unapproved_risk_review_forces_rejection_regardless_of_score() -> None:
    conditions = _conditions_with(risk_review_approved=False)
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=D("0.99"), conditions=conditions, parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "Risk governs" in reasoning


def test_unapproved_risk_review_overrides_a_perfect_score() -> None:
    conditions = _conditions_with(risk_review_approved=False)
    outcome, _ = determine_decision_outcome(
        overall_decision_score=D("1"), conditions=conditions, parameters=_PARAMS
    )
    assert outcome == "rejected"


def test_critical_violations_force_rejection_regardless_of_score() -> None:
    conditions = _conditions_with(no_critical_violations=False)
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=D("0.99"), conditions=conditions, parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "capital preservation overrides expected return" in reasoning


def test_unapproved_risk_review_takes_priority_over_critical_violations_wording() -> (
    None
):
    conditions = _conditions_with(
        risk_review_approved=False, no_critical_violations=False
    )
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=D("0.1"), conditions=conditions, parameters=_PARAMS
    )
    assert outcome == "rejected"
    assert "Risk governs" in reasoning
    assert "capital preservation overrides" not in reasoning


def test_approved_reasoning_mentions_the_approval_floor() -> None:
    _, reasoning = determine_decision_outcome(
        overall_decision_score=D("0.85"),
        conditions=_all_satisfied_conditions(),
        parameters=_PARAMS,
    )
    assert "0.70" in reasoning


def test_custom_floors_shift_the_decision_boundary() -> None:
    params = DecisionParameters(
        approval_score_floor=D("0.95"), rejection_score_floor=D("0.90")
    )
    outcome, _ = determine_decision_outcome(
        overall_decision_score=D("0.92"),
        conditions=_all_satisfied_conditions(),
        parameters=params,
    )
    assert outcome == "approved_with_conditions"


def test_custom_floors_reject_below_custom_rejection_floor() -> None:
    params = DecisionParameters(
        approval_score_floor=D("0.95"), rejection_score_floor=D("0.90")
    )
    outcome, _ = determine_decision_outcome(
        overall_decision_score=D("0.89"),
        conditions=_all_satisfied_conditions(),
        parameters=params,
    )
    assert outcome == "rejected"


@pytest.mark.parametrize(
    "score,expected",
    [
        (D("1"), "approved"),
        (D("0.70"), "approved"),
        (D("0.69"), "approved_with_conditions"),
        (D("0.40"), "approved_with_conditions"),
        (D("0.39"), "rejected"),
        (D("0"), "rejected"),
    ],
)
def test_outcome_across_score_boundaries_with_all_conditions_satisfied(
    score: Decimal, expected: str
) -> None:
    outcome, reasoning = determine_decision_outcome(
        overall_decision_score=score,
        conditions=_all_satisfied_conditions(),
        parameters=_PARAMS,
    )
    assert outcome == expected
    assert outcome in ("approved", "approved_with_conditions", "rejected")
    assert reasoning
