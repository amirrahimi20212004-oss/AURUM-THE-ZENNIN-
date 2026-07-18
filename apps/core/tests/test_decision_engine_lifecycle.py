"""`decision_engine.lifecycle` tests -- pure, no database required."""

import pytest

from aurum_core.decision_engine.lifecycle import (
    ALL_DECISION_STATUSES,
    ALL_EVENT_KINDS,
    ALL_EVIDENCE_STATUSES,
    ALL_RECOMMENDATION_STATUSES,
    LifecycleError,
    assert_legal_decision_transition,
    assert_legal_recommendation_transition,
    is_valid_decision_status,
    is_valid_evidence_status,
    is_valid_recommendation_status,
)


def test_all_six_decision_statuses_registered() -> None:
    assert {
        "created",
        "evaluating",
        "recommended",
        "approved",
        "rejected",
        "archived",
    } == ALL_DECISION_STATUSES


def test_all_one_evidence_statuses_registered() -> None:
    assert {"attached"} == ALL_EVIDENCE_STATUSES


def test_all_five_recommendation_statuses_registered() -> None:
    assert {
        "generated",
        "reviewed",
        "accepted",
        "declined",
        "archived",
    } == ALL_RECOMMENDATION_STATUSES


def test_all_ten_event_kinds_registered() -> None:
    assert {
        "CREATED",
        "EVALUATION_STARTED",
        "EVIDENCE_ATTACHED",
        "GENERATED",
        "REVIEWED",
        "ACCEPTED",
        "DECLINED",
        "APPROVED",
        "REJECTED",
        "ARCHIVED",
    } == ALL_EVENT_KINDS


def test_is_valid_decision_status() -> None:
    assert is_valid_decision_status("created")
    assert not is_valid_decision_status("not_a_real_status")


def test_is_valid_evidence_status() -> None:
    assert is_valid_evidence_status("attached")
    assert not is_valid_evidence_status("not_a_real_status")


def test_is_valid_recommendation_status() -> None:
    assert is_valid_recommendation_status("generated")
    assert not is_valid_recommendation_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "evaluating"),
        ("created", "archived"),
        ("evaluating", "recommended"),
        ("evaluating", "archived"),
        ("recommended", "approved"),
        ("recommended", "rejected"),
        ("recommended", "archived"),
        ("approved", "archived"),
        ("rejected", "archived"),
    ],
)
def test_legal_decision_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_decision_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "recommended"),
        ("created", "approved"),
        ("created", "rejected"),
        ("evaluating", "created"),
        ("evaluating", "approved"),
        ("evaluating", "rejected"),
        ("recommended", "created"),
        ("recommended", "evaluating"),
        ("approved", "created"),
        ("approved", "evaluating"),
        ("approved", "recommended"),
        ("approved", "rejected"),
        ("rejected", "created"),
        ("rejected", "evaluating"),
        ("rejected", "recommended"),
        ("rejected", "approved"),
        ("archived", "created"),
        ("archived", "evaluating"),
        ("archived", "recommended"),
        ("archived", "approved"),
        ("archived", "rejected"),
    ],
)
def test_illegal_decision_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_decision_transition(current, target)  # type: ignore[arg-type]


def test_decision_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_decision_transition("archived", "created")


def test_decision_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("created", "evaluating", "recommended", "approved", "rejected"):
        assert_legal_decision_transition(status, "archived")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("generated", "reviewed"),
        ("generated", "archived"),
        ("reviewed", "accepted"),
        ("reviewed", "declined"),
        ("reviewed", "archived"),
        ("accepted", "archived"),
        ("declined", "archived"),
    ],
)
def test_legal_recommendation_transitions_are_permitted(
    current: str, target: str
) -> None:
    assert_legal_recommendation_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("generated", "accepted"),
        ("generated", "declined"),
        ("reviewed", "generated"),
        ("accepted", "generated"),
        ("accepted", "reviewed"),
        ("accepted", "declined"),
        ("declined", "generated"),
        ("declined", "reviewed"),
        ("declined", "accepted"),
        ("archived", "generated"),
        ("archived", "reviewed"),
        ("archived", "accepted"),
        ("archived", "declined"),
    ],
)
def test_illegal_recommendation_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_recommendation_transition(current, target)  # type: ignore[arg-type]


def test_recommendation_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_recommendation_transition("archived", "generated")


def test_recommendation_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("generated", "reviewed", "accepted", "declined"):
        assert_legal_recommendation_transition(status, "archived")
