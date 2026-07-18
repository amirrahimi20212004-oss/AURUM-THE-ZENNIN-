"""`portfolio_intelligence.lifecycle` tests -- pure, no database
required.
"""

import pytest

from aurum_core.portfolio_intelligence.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_PORTFOLIO_STATUSES,
    ALL_POSITION_STATUSES,
    ALL_RECOMMENDATION_STATUSES,
    LifecycleError,
    assert_legal_portfolio_transition,
    assert_legal_position_transition,
    assert_legal_recommendation_transition,
    is_valid_portfolio_status,
    is_valid_position_status,
    is_valid_recommendation_status,
)


def test_all_five_portfolio_statuses_registered() -> None:
    assert {
        "created",
        "active",
        "under_review",
        "approved",
        "archived",
    } == ALL_PORTFOLIO_STATUSES


def test_all_two_position_statuses_registered() -> None:
    assert {"active", "removed"} == ALL_POSITION_STATUSES


def test_all_five_recommendation_statuses_registered() -> None:
    assert {
        "generated",
        "reviewed",
        "accepted",
        "rejected",
        "archived",
    } == ALL_RECOMMENDATION_STATUSES


def test_all_nine_event_kinds_registered() -> None:
    assert {
        "CREATED",
        "ACTIVATED",
        "POSITION_ADDED",
        "POSITION_REMOVED",
        "GENERATED",
        "REVIEWED",
        "ACCEPTED",
        "REJECTED",
        "ARCHIVED",
    } == ALL_EVENT_KINDS


def test_is_valid_portfolio_status() -> None:
    assert is_valid_portfolio_status("created")
    assert not is_valid_portfolio_status("not_a_real_status")


def test_is_valid_position_status() -> None:
    assert is_valid_position_status("active")
    assert not is_valid_position_status("not_a_real_status")


def test_is_valid_recommendation_status() -> None:
    assert is_valid_recommendation_status("generated")
    assert not is_valid_recommendation_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "active"),
        ("created", "archived"),
        ("active", "under_review"),
        ("active", "archived"),
        ("under_review", "approved"),
        ("under_review", "archived"),
        ("approved", "archived"),
    ],
)
def test_legal_portfolio_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_portfolio_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("created", "under_review"),
        ("created", "approved"),
        ("active", "created"),
        ("active", "approved"),
        ("under_review", "created"),
        ("under_review", "active"),
        ("approved", "created"),
        ("approved", "active"),
        ("approved", "under_review"),
        ("archived", "created"),
        ("archived", "active"),
        ("archived", "under_review"),
        ("archived", "approved"),
    ],
)
def test_illegal_portfolio_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_portfolio_transition(current, target)  # type: ignore[arg-type]


def test_portfolio_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_portfolio_transition("archived", "created")


def test_portfolio_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("created", "active", "under_review", "approved"):
        assert_legal_portfolio_transition(status, "archived")


@pytest.mark.parametrize(("current", "target"), [("active", "removed")])
def test_legal_position_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_position_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(("current", "target"), [("removed", "active")])
def test_illegal_position_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_position_transition(current, target)  # type: ignore[arg-type]


def test_position_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_position_transition("removed", "active")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("generated", "reviewed"),
        ("generated", "archived"),
        ("reviewed", "accepted"),
        ("reviewed", "rejected"),
        ("reviewed", "archived"),
        ("accepted", "archived"),
        ("rejected", "archived"),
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
        ("generated", "rejected"),
        ("reviewed", "generated"),
        ("accepted", "generated"),
        ("accepted", "reviewed"),
        ("accepted", "rejected"),
        ("rejected", "generated"),
        ("rejected", "reviewed"),
        ("rejected", "accepted"),
        ("archived", "generated"),
        ("archived", "reviewed"),
        ("archived", "accepted"),
        ("archived", "rejected"),
    ],
)
def test_illegal_recommendation_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_recommendation_transition(current, target)  # type: ignore[arg-type]


def test_recommendation_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_recommendation_transition("archived", "generated")


def test_recommendation_archived_reachable_from_every_non_terminal_status() -> None:
    for status in ("generated", "reviewed", "accepted", "rejected"):
        assert_legal_recommendation_transition(status, "archived")
