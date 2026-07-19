"""`analytics.regime.lifecycle` tests -- pure, no database required."""

import pytest

from aurum_core.analytics.regime.lifecycle import (
    ALL_REGIME_ANALYSIS_STATUSES,
    ALL_REGIME_EVENT_KINDS,
    RegimeLifecycleError,
    assert_legal_regime_analysis_transition,
    is_valid_regime_analysis_status,
)


def test_all_five_regime_analysis_statuses_registered() -> None:
    assert {
        "pending",
        "running",
        "completed",
        "superseded",
        "archived",
    } == ALL_REGIME_ANALYSIS_STATUSES


def test_all_five_regime_event_kinds_registered() -> None:
    assert {
        "REGIME_ANALYSIS_CREATED",
        "REGIME_RUN_STARTED",
        "REGIME_RUN_COMPLETED",
        "REGIME_SUPERSEDED",
        "REGIME_ANALYSIS_ARCHIVED",
    } == ALL_REGIME_EVENT_KINDS


def test_is_valid_regime_analysis_status() -> None:
    assert is_valid_regime_analysis_status("pending")
    assert not is_valid_regime_analysis_status("not_a_real_status")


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
def test_legal_regime_analysis_transitions_are_permitted(
    current: str, target: str
) -> None:
    assert_legal_regime_analysis_transition(current, target)  # type: ignore[arg-type]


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
def test_illegal_regime_analysis_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(RegimeLifecycleError):
        assert_legal_regime_analysis_transition(current, target)  # type: ignore[arg-type]


def test_regime_analysis_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(RegimeLifecycleError, match="none — terminal"):
        assert_legal_regime_analysis_transition("archived", "pending")


def test_regime_analysis_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("pending", "running", "completed", "superseded"):
        assert_legal_regime_analysis_transition(status, "archived")
