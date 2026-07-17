"""`relationship_discovery.lifecycle` tests -- pure, no database
required.
"""

import pytest

from aurum_core.relationship_discovery.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_RELATIONSHIP_STATUSES,
    ALL_RELATIONSHIP_TYPES,
    LifecycleError,
    assert_legal_transition,
    is_valid_relationship_status,
    is_valid_relationship_type,
)


def test_all_seven_relationship_types_registered() -> None:
    assert {
        "correlation",
        "rolling_correlation",
        "cointegration",
        "lead_lag",
        "relative_strength",
        "spread",
        "distance",
    } == ALL_RELATIONSHIP_TYPES


def test_all_six_relationship_statuses_registered() -> None:
    assert {
        "candidate",
        "validated",
        "active",
        "weakening",
        "decayed",
        "retired",
    } == ALL_RELATIONSHIP_STATUSES


def test_all_eight_event_kinds_registered() -> None:
    assert {
        "DISCOVERED",
        "VALIDATED",
        "REVALIDATED",
        "VALIDATION_FAILED",
        "ACTIVATED",
        "WEAKENED",
        "DECAYED",
        "RETIRED",
    } == ALL_EVENT_KINDS


def test_is_valid_relationship_type() -> None:
    assert is_valid_relationship_type("correlation")
    assert not is_valid_relationship_type("not_a_real_type")


def test_is_valid_relationship_status() -> None:
    assert is_valid_relationship_status("active")
    assert not is_valid_relationship_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("candidate", "validated"),
        ("candidate", "retired"),
        ("validated", "active"),
        ("validated", "retired"),
        ("active", "weakening"),
        ("active", "retired"),
        ("weakening", "decayed"),
        ("weakening", "retired"),
        ("decayed", "retired"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("candidate", "active"),
        ("candidate", "weakening"),
        ("candidate", "decayed"),
        ("validated", "candidate"),
        ("validated", "weakening"),
        ("validated", "decayed"),
        ("active", "candidate"),
        ("active", "validated"),
        ("active", "decayed"),
        ("weakening", "candidate"),
        ("weakening", "validated"),
        ("weakening", "active"),
        ("decayed", "active"),
        ("decayed", "weakening"),
        ("decayed", "validated"),
        ("retired", "candidate"),
        ("retired", "active"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_transition("retired", "candidate")
