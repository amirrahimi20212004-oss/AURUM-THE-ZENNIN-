"""`behavioural_finance.lifecycle` tests -- pure, no database required.
"""

import pytest

from aurum_core.behavioural_finance.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_OBSERVATION_STATUSES,
    LifecycleError,
    assert_legal_transition,
    is_valid_observation_status,
)


def test_all_five_observation_statuses_registered() -> None:
    assert {
        "observed",
        "reviewed",
        "accepted",
        "rejected",
        "archived",
    } == ALL_OBSERVATION_STATUSES


def test_all_six_event_kinds_registered() -> None:
    assert {
        "OBSERVED",
        "REVIEWED",
        "ACCEPTED",
        "REJECTED",
        "EVIDENCE_ASSOCIATED",
        "ARCHIVED",
    } == ALL_EVENT_KINDS


def test_is_valid_observation_status() -> None:
    assert is_valid_observation_status("observed")
    assert not is_valid_observation_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("observed", "reviewed"),
        ("observed", "archived"),
        ("reviewed", "accepted"),
        ("reviewed", "rejected"),
        ("reviewed", "archived"),
        ("accepted", "archived"),
        ("rejected", "archived"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("observed", "accepted"),
        ("observed", "rejected"),
        ("reviewed", "observed"),
        ("accepted", "observed"),
        ("accepted", "reviewed"),
        ("accepted", "rejected"),
        ("rejected", "observed"),
        ("rejected", "reviewed"),
        ("rejected", "accepted"),
        ("archived", "observed"),
        ("archived", "reviewed"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_transition("archived", "observed")
