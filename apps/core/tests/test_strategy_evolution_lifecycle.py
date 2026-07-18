"""`strategy_evolution.lifecycle` tests -- pure, no database required."""

import pytest

from aurum_core.strategy_evolution.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_STRATEGY_STATUSES,
    LifecycleError,
    assert_legal_transition,
    is_valid_strategy_status,
)


def test_all_seven_strategy_statuses_registered() -> None:
    assert {
        "candidate",
        "draft",
        "under_review",
        "validated",
        "promoted",
        "rejected",
        "archived",
    } == ALL_STRATEGY_STATUSES


def test_all_nine_event_kinds_registered() -> None:
    assert {
        "CREATED",
        "REVISED",
        "SUBMITTED",
        "VALIDATED",
        "PROMOTED",
        "REJECTED",
        "ARCHIVED",
        "EVALUATION_RECORDED",
        "EVIDENCE_ATTACHED",
    } == ALL_EVENT_KINDS


def test_is_valid_strategy_status() -> None:
    assert is_valid_strategy_status("candidate")
    assert not is_valid_strategy_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("candidate", "draft"),
        ("candidate", "archived"),
        ("draft", "under_review"),
        ("draft", "archived"),
        ("under_review", "validated"),
        ("under_review", "archived"),
        ("validated", "promoted"),
        ("validated", "rejected"),
        ("validated", "archived"),
        ("promoted", "archived"),
        ("rejected", "archived"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("candidate", "under_review"),
        ("candidate", "validated"),
        ("candidate", "promoted"),
        ("candidate", "rejected"),
        ("draft", "candidate"),
        ("draft", "validated"),
        ("draft", "promoted"),
        ("draft", "rejected"),
        ("under_review", "candidate"),
        ("under_review", "draft"),
        ("under_review", "promoted"),
        ("under_review", "rejected"),
        ("validated", "candidate"),
        ("validated", "draft"),
        ("validated", "under_review"),
        ("promoted", "candidate"),
        ("promoted", "draft"),
        ("promoted", "under_review"),
        ("promoted", "validated"),
        ("promoted", "rejected"),
        ("rejected", "candidate"),
        ("rejected", "draft"),
        ("rejected", "under_review"),
        ("rejected", "validated"),
        ("rejected", "promoted"),
        ("archived", "candidate"),
        ("archived", "draft"),
        ("archived", "under_review"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_transition("archived", "candidate")


def test_archived_reachable_from_every_non_terminal_status() -> None:
    for status in (
        "candidate",
        "draft",
        "under_review",
        "validated",
        "promoted",
        "rejected",
    ):
        assert_legal_transition(status, "archived")
