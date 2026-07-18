"""`alpha_discovery.lifecycle` tests -- pure, no database required."""

import pytest

from aurum_core.alpha_discovery.lifecycle import (
    ALL_ALPHA_STATUSES,
    ALL_EVENT_KINDS,
    LifecycleError,
    assert_legal_transition,
    is_valid_alpha_status,
)


def test_all_seven_alpha_statuses_registered() -> None:
    assert {
        "discovered",
        "candidate",
        "under_review",
        "validated",
        "approved",
        "rejected",
        "archived",
    } == ALL_ALPHA_STATUSES


def test_all_nine_event_kinds_registered() -> None:
    assert {
        "DISCOVERED",
        "REVIEWED",
        "SUBMITTED",
        "VALIDATED",
        "APPROVED",
        "REJECTED",
        "ARCHIVED",
        "ASSESSMENT_RECORDED",
        "EVIDENCE_ATTACHED",
    } == ALL_EVENT_KINDS


def test_is_valid_alpha_status() -> None:
    assert is_valid_alpha_status("discovered")
    assert not is_valid_alpha_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("discovered", "candidate"),
        ("discovered", "archived"),
        ("candidate", "under_review"),
        ("candidate", "archived"),
        ("under_review", "validated"),
        ("under_review", "archived"),
        ("validated", "approved"),
        ("validated", "rejected"),
        ("validated", "archived"),
        ("approved", "archived"),
        ("rejected", "archived"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("discovered", "under_review"),
        ("discovered", "validated"),
        ("discovered", "approved"),
        ("discovered", "rejected"),
        ("candidate", "discovered"),
        ("candidate", "validated"),
        ("candidate", "approved"),
        ("candidate", "rejected"),
        ("under_review", "discovered"),
        ("under_review", "candidate"),
        ("under_review", "approved"),
        ("under_review", "rejected"),
        ("validated", "discovered"),
        ("validated", "candidate"),
        ("validated", "under_review"),
        ("approved", "discovered"),
        ("approved", "candidate"),
        ("approved", "under_review"),
        ("approved", "validated"),
        ("approved", "rejected"),
        ("rejected", "discovered"),
        ("rejected", "candidate"),
        ("rejected", "under_review"),
        ("rejected", "validated"),
        ("rejected", "approved"),
        ("archived", "discovered"),
        ("archived", "candidate"),
        ("archived", "under_review"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_transition("archived", "discovered")


def test_archived_reachable_from_every_non_terminal_status() -> None:
    for status in (
        "discovered",
        "candidate",
        "under_review",
        "validated",
        "approved",
        "rejected",
    ):
        assert_legal_transition(status, "archived")
