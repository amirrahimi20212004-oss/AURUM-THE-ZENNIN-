"""`analytics.cointegration.lifecycle` tests -- pure, no database
required.
"""

import pytest

from aurum_core.analytics.cointegration.lifecycle import (
    ALL_COINTEGRATION_ANALYSIS_STATUSES,
    ALL_COINTEGRATION_EVENT_KINDS,
    CointegrationLifecycleError,
    assert_legal_cointegration_analysis_transition,
    is_valid_cointegration_analysis_status,
)


def test_all_five_cointegration_analysis_statuses_registered() -> None:
    assert {
        "pending",
        "running",
        "completed",
        "superseded",
        "archived",
    } == ALL_COINTEGRATION_ANALYSIS_STATUSES


def test_all_five_cointegration_event_kinds_registered() -> None:
    assert {
        "COINTEGRATION_ANALYSIS_CREATED",
        "COINTEGRATION_RUN_STARTED",
        "COINTEGRATION_RUN_COMPLETED",
        "COINTEGRATION_SUPERSEDED",
        "COINTEGRATION_ANALYSIS_ARCHIVED",
    } == ALL_COINTEGRATION_EVENT_KINDS


def test_is_valid_cointegration_analysis_status() -> None:
    assert is_valid_cointegration_analysis_status("pending")
    assert not is_valid_cointegration_analysis_status("not_a_real_status")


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
def test_legal_cointegration_analysis_transitions_are_permitted(
    current: str, target: str
) -> None:
    assert_legal_cointegration_analysis_transition(current, target)  # type: ignore[arg-type]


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
def test_illegal_cointegration_analysis_transitions_raise(
    current: str, target: str
) -> None:
    with pytest.raises(CointegrationLifecycleError):
        assert_legal_cointegration_analysis_transition(current, target)  # type: ignore[arg-type]


def test_cointegration_analysis_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(CointegrationLifecycleError, match="none — terminal"):
        assert_legal_cointegration_analysis_transition("archived", "pending")


def test_cointegration_analysis_archived_reachable_from_every_non_terminal_status() -> (
    None
):
    for status in ("pending", "running", "completed", "superseded"):
        assert_legal_cointegration_analysis_transition(status, "archived")
