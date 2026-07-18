"""`analytics.lifecycle` tests -- pure, no database required."""

import pytest

from aurum_core.analytics.lifecycle import (
    ALL_ANALYSIS_STATUSES,
    ALL_EVENT_KINDS,
    ALL_EXECUTION_STATUSES,
    ALL_RESULT_STATUSES,
    LifecycleError,
    assert_legal_analysis_transition,
    assert_legal_execution_transition,
    is_valid_analysis_status,
    is_valid_execution_status,
    is_valid_result_status,
)


def test_all_five_analysis_statuses_registered() -> None:
    assert {
        "created",
        "registered",
        "active",
        "deprecated",
        "archived",
    } == ALL_ANALYSIS_STATUSES


def test_all_five_execution_statuses_registered() -> None:
    assert {
        "created",
        "running",
        "completed",
        "failed",
        "archived",
    } == ALL_EXECUTION_STATUSES


def test_all_one_result_statuses_registered() -> None:
    assert {"recorded"} == ALL_RESULT_STATUSES


def test_all_nine_event_kinds_registered() -> None:
    assert {
        "CREATED",
        "REGISTERED",
        "ACTIVATED",
        "EXECUTION_STARTED",
        "EXECUTION_COMPLETED",
        "EXECUTION_FAILED",
        "RESULT_RECORDED",
        "DEPRECATED",
        "ARCHIVED",
    } == ALL_EVENT_KINDS


def test_is_valid_analysis_status() -> None:
    assert is_valid_analysis_status("created")
    assert not is_valid_analysis_status("not_a_real_status")


def test_is_valid_execution_status() -> None:
    assert is_valid_execution_status("running")
    assert not is_valid_execution_status("not_a_real_status")


def test_is_valid_result_status() -> None:
    assert is_valid_result_status("recorded")
    assert not is_valid_result_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "registered"),
        ("created", "archived"),
        ("registered", "active"),
        ("registered", "archived"),
        ("active", "deprecated"),
        ("active", "archived"),
        ("deprecated", "archived"),
    ],
)
def test_legal_analysis_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_analysis_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "active"),
        ("created", "deprecated"),
        ("registered", "created"),
        ("registered", "deprecated"),
        ("active", "created"),
        ("active", "registered"),
        ("deprecated", "created"),
        ("deprecated", "registered"),
        ("deprecated", "active"),
        ("archived", "created"),
        ("archived", "registered"),
        ("archived", "active"),
        ("archived", "deprecated"),
    ],
)
def test_illegal_analysis_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_analysis_transition(current, target)  # type: ignore[arg-type]


def test_analysis_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_analysis_transition("archived", "created")


def test_analysis_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("created", "registered", "active", "deprecated"):
        assert_legal_analysis_transition(status, "archived")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "running"),
        ("created", "archived"),
        ("running", "completed"),
        ("running", "failed"),
        ("running", "archived"),
        ("completed", "archived"),
        ("failed", "archived"),
    ],
)
def test_legal_execution_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_execution_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "completed"),
        ("created", "failed"),
        ("running", "created"),
        ("completed", "created"),
        ("completed", "running"),
        ("completed", "failed"),
        ("failed", "created"),
        ("failed", "running"),
        ("failed", "completed"),
        ("archived", "created"),
        ("archived", "running"),
        ("archived", "completed"),
        ("archived", "failed"),
    ],
)
def test_illegal_execution_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_execution_transition(current, target)  # type: ignore[arg-type]


def test_execution_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_execution_transition("archived", "created")


def test_execution_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("created", "running", "completed", "failed"):
        assert_legal_execution_transition(status, "archived")
