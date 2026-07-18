"""`research_orchestrator.lifecycle` tests -- pure, no database
required.
"""

import pytest

from aurum_core.research_orchestrator.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_STEP_STATUSES,
    ALL_WORKFLOW_STATUSES,
    LifecycleError,
    assert_legal_transition,
    is_step_status_satisfied,
    is_valid_step_status,
    is_valid_workflow_status,
)


def test_all_seven_workflow_statuses_registered() -> None:
    assert {
        "created",
        "queued",
        "running",
        "paused",
        "completed",
        "failed",
        "archived",
    } == ALL_WORKFLOW_STATUSES


def test_all_three_step_statuses_registered() -> None:
    assert {"pending", "running", "completed"} == ALL_STEP_STATUSES


def test_all_nine_event_kinds_registered() -> None:
    assert {
        "CREATED",
        "QUEUED",
        "STARTED",
        "STEP_STARTED",
        "STEP_COMPLETED",
        "PAUSED",
        "COMPLETED",
        "FAILED",
        "ARCHIVED",
    } == ALL_EVENT_KINDS


def test_is_valid_workflow_status() -> None:
    assert is_valid_workflow_status("created")
    assert not is_valid_workflow_status("not_a_real_status")


def test_is_valid_step_status() -> None:
    assert is_valid_step_status("pending")
    assert not is_valid_step_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "queued"),
        ("created", "archived"),
        ("queued", "running"),
        ("queued", "archived"),
        ("running", "paused"),
        ("running", "completed"),
        ("running", "failed"),
        ("running", "archived"),
        ("paused", "running"),
        ("paused", "completed"),
        ("paused", "failed"),
        ("paused", "archived"),
        ("completed", "archived"),
        ("failed", "archived"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "running"),
        ("created", "paused"),
        ("created", "completed"),
        ("created", "failed"),
        ("queued", "created"),
        ("queued", "paused"),
        ("queued", "completed"),
        ("queued", "failed"),
        ("running", "created"),
        ("running", "queued"),
        ("paused", "created"),
        ("paused", "queued"),
        ("completed", "created"),
        ("completed", "queued"),
        ("completed", "running"),
        ("completed", "paused"),
        ("completed", "failed"),
        ("failed", "created"),
        ("failed", "queued"),
        ("failed", "running"),
        ("failed", "paused"),
        ("failed", "completed"),
        ("archived", "created"),
        ("archived", "queued"),
        ("archived", "running"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_transition("archived", "created")


def test_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("created", "queued", "running", "paused", "completed", "failed"):
        assert_legal_transition(status, "archived")


@pytest.mark.parametrize(
    ("actual", "required", "expected"),
    [
        ("pending", "pending", True),
        ("running", "pending", True),
        ("completed", "pending", True),
        ("pending", "running", False),
        ("running", "running", True),
        ("completed", "running", True),
        ("pending", "completed", False),
        ("running", "completed", False),
        ("completed", "completed", True),
    ],
)
def test_is_step_status_satisfied(actual: str, required: str, expected: bool) -> None:
    assert (
        is_step_status_satisfied(actual=actual, required=required)  # type: ignore[arg-type]
        == expected
    )
