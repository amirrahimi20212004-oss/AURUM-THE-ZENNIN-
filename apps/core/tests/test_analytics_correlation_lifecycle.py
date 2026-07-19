"""`analytics.correlation.lifecycle` tests -- pure, no database
required.
"""

import pytest

from aurum_core.analytics.correlation.lifecycle import (
    ALL_CORRELATION_ANALYSIS_STATUSES,
    ALL_CORRELATION_EVENT_KINDS,
    CorrelationLifecycleError,
    assert_legal_correlation_analysis_transition,
    is_valid_correlation_analysis_status,
)


def test_all_five_correlation_analysis_statuses_registered() -> None:
    assert {
        "pending",
        "running",
        "completed",
        "superseded",
        "archived",
    } == ALL_CORRELATION_ANALYSIS_STATUSES


def test_all_five_correlation_event_kinds_registered() -> None:
    assert {
        "CORRELATION_ANALYSIS_CREATED",
        "CORRELATION_RUN_STARTED",
        "CORRELATION_RUN_COMPLETED",
        "CORRELATION_SUPERSEDED",
        "CORRELATION_ANALYSIS_ARCHIVED",
    } == ALL_CORRELATION_EVENT_KINDS


def test_is_valid_correlation_analysis_status() -> None:
    assert is_valid_correlation_analysis_status("pending")
    assert not is_valid_correlation_analysis_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "running"),
        ("pending", "archived"),
        ("running", "completed"),
        ("running", "archived"),
        ("completed", "superseded"),
        ("completed", "archived"),
        ("superseded", "archived"),
    ],
)
def test_legal_correlation_analysis_transitions_are_permitted(
    current: str, target: str
) -> None:
    assert_legal_correlation_analysis_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "completed"),
        ("pending", "superseded"),
        ("running", "pending"),
        ("running", "superseded"),
        ("completed", "pending"),
        ("completed", "running"),
        ("superseded", "pending"),
        ("superseded", "running"),
        ("superseded", "completed"),
        ("archived", "pending"),
        ("archived", "running"),
        ("archived", "completed"),
        ("archived", "superseded"),
    ],
)
def test_illegal_correlation_analysis_transitions_raise(
    current: str, target: str
) -> None:
    with pytest.raises(CorrelationLifecycleError):
        assert_legal_correlation_analysis_transition(current, target)  # type: ignore[arg-type]


def test_correlation_analysis_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(CorrelationLifecycleError, match="none — terminal"):
        assert_legal_correlation_analysis_transition("archived", "pending")


def test_correlation_analysis_archived_reachable_from_every_non_terminal_status() -> (
    None
):
    for status in ("pending", "running", "completed", "superseded"):
        assert_legal_correlation_analysis_transition(status, "archived")
