"""`validation_evidence_engine.lifecycle` tests -- pure, no database
required.
"""

import pytest

from aurum_core.validation_evidence_engine.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_EVIDENCE_GRADES,
    ALL_VALIDATION_STATUSES,
    ALL_VALIDATION_TYPES,
    LifecycleError,
    assert_legal_transition,
    is_valid_evidence_grade,
    is_valid_validation_type,
)


def test_all_six_validation_types_registered() -> None:
    assert {
        "statistical",
        "robustness",
        "walk_forward",
        "cross_validation",
        "out_of_sample",
        "stability",
    } == ALL_VALIDATION_TYPES


def test_all_six_validation_statuses_registered() -> None:
    assert {
        "pending",
        "running",
        "passed",
        "failed",
        "rejected",
        "archived",
    } == ALL_VALIDATION_STATUSES


def test_all_five_evidence_grades_registered() -> None:
    assert {
        "grade_a",
        "grade_b",
        "grade_c",
        "grade_d",
        "rejected",
    } == ALL_EVIDENCE_GRADES


def test_all_seven_event_kinds_registered() -> None:
    assert {
        "CREATED",
        "STARTED",
        "PASSED",
        "FAILED",
        "REJECTED",
        "EVIDENCE_GRADE_ASSIGNED",
        "ARCHIVED",
    } == ALL_EVENT_KINDS


def test_is_valid_validation_type() -> None:
    assert is_valid_validation_type("statistical")
    assert not is_valid_validation_type("not_a_real_type")


def test_is_valid_evidence_grade() -> None:
    assert is_valid_evidence_grade("grade_a")
    assert not is_valid_evidence_grade("not_a_real_grade")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "running"),
        ("pending", "archived"),
        ("running", "passed"),
        ("running", "failed"),
        ("running", "archived"),
        ("passed", "rejected"),
        ("passed", "archived"),
        ("failed", "rejected"),
        ("failed", "archived"),
        ("rejected", "archived"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "passed"),
        ("pending", "failed"),
        ("pending", "rejected"),
        ("running", "pending"),
        ("running", "rejected"),
        ("passed", "pending"),
        ("passed", "running"),
        ("passed", "failed"),
        ("failed", "pending"),
        ("failed", "running"),
        ("failed", "passed"),
        ("rejected", "pending"),
        ("rejected", "running"),
        ("rejected", "passed"),
        ("archived", "pending"),
        ("archived", "running"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_transition("archived", "pending")
