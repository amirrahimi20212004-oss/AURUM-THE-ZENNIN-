"""`research_registry.lifecycle` tests -- pure, no database required."""

import pytest

from aurum_core.research_registry.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_EXPERIMENT_STATUSES,
    LifecycleError,
    assert_legal_transition,
    is_valid_experiment_status,
)


def test_all_seven_experiment_statuses_registered() -> None:
    assert {
        "created",
        "running",
        "completed",
        "reviewed",
        "approved",
        "rejected",
        "archived",
    } == ALL_EXPERIMENT_STATUSES


def test_all_nine_event_kinds_registered() -> None:
    assert {
        "CREATED",
        "STARTED",
        "COMPLETED",
        "REVIEWED",
        "APPROVED",
        "REJECTED",
        "ARCHIVED",
        "RESULT_RECORDED",
        "EVIDENCE_ATTACHED",
    } == ALL_EVENT_KINDS


def test_is_valid_experiment_status() -> None:
    assert is_valid_experiment_status("created")
    assert not is_valid_experiment_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "running"),
        ("created", "archived"),
        ("running", "completed"),
        ("running", "archived"),
        ("completed", "reviewed"),
        ("completed", "archived"),
        ("reviewed", "approved"),
        ("reviewed", "rejected"),
        ("reviewed", "archived"),
        ("approved", "archived"),
        ("rejected", "archived"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "completed"),
        ("created", "reviewed"),
        ("created", "approved"),
        ("created", "rejected"),
        ("running", "created"),
        ("running", "reviewed"),
        ("running", "approved"),
        ("running", "rejected"),
        ("completed", "created"),
        ("completed", "running"),
        ("completed", "approved"),
        ("completed", "rejected"),
        ("reviewed", "created"),
        ("reviewed", "running"),
        ("reviewed", "completed"),
        ("approved", "created"),
        ("approved", "running"),
        ("approved", "completed"),
        ("approved", "reviewed"),
        ("approved", "rejected"),
        ("rejected", "created"),
        ("rejected", "running"),
        ("rejected", "completed"),
        ("rejected", "reviewed"),
        ("rejected", "approved"),
        ("archived", "created"),
        ("archived", "running"),
        ("archived", "completed"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_transition("archived", "created")


def test_archived_reachable_from_every_non_terminal_status() -> None:
    for status in (
        "created",
        "running",
        "completed",
        "reviewed",
        "approved",
        "rejected",
    ):
        assert_legal_transition(status, "archived")
