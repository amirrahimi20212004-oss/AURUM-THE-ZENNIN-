"""`market_universe.lifecycle` tests -- pure, no database required."""

import pytest

from aurum_core.market_universe.lifecycle import (
    ALL_MARKET_EVENT_KINDS,
    ALL_MARKET_STATUSES,
    ALL_RELATIONSHIP_EVENT_KINDS,
    ALL_RELATIONSHIP_STATUSES,
    LifecycleError,
    assert_legal_transition,
    is_valid_market_status,
    is_valid_relationship_status,
)


def test_all_four_market_statuses_registered() -> None:
    assert {"active", "inactive", "suspended", "delisted"} == ALL_MARKET_STATUSES


def test_all_six_relationship_statuses_registered() -> None:
    assert {
        "discovered",
        "validated",
        "active",
        "weakening",
        "decayed",
        "retired",
    } == ALL_RELATIONSHIP_STATUSES


def test_market_has_a_single_event_kind() -> None:
    assert {"REGISTERED"} == ALL_MARKET_EVENT_KINDS


def test_all_eight_relationship_event_kinds_registered() -> None:
    assert {
        "DISCOVERED",
        "VALIDATED",
        "ACTIVATED",
        "WEAKENED",
        "DECAYED",
        "RETIRED",
        "EVIDENCE_ATTACHED",
        "REVIEWED",
    } == ALL_RELATIONSHIP_EVENT_KINDS


def test_is_valid_market_status() -> None:
    assert is_valid_market_status("active")
    assert not is_valid_market_status("not_a_real_status")


def test_is_valid_relationship_status() -> None:
    assert is_valid_relationship_status("discovered")
    assert not is_valid_relationship_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("discovered", "validated"),
        ("discovered", "retired"),
        ("validated", "active"),
        ("validated", "retired"),
        ("active", "weakening"),
        ("active", "retired"),
        ("weakening", "decayed"),
        ("weakening", "retired"),
        ("decayed", "retired"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("discovered", "active"),
        ("discovered", "weakening"),
        ("discovered", "decayed"),
        ("validated", "discovered"),
        ("validated", "weakening"),
        ("validated", "decayed"),
        ("active", "discovered"),
        ("active", "validated"),
        ("active", "decayed"),
        ("weakening", "discovered"),
        ("weakening", "validated"),
        ("weakening", "active"),
        ("decayed", "discovered"),
        ("decayed", "validated"),
        ("decayed", "active"),
        ("decayed", "weakening"),
        ("retired", "discovered"),
        ("retired", "validated"),
        ("retired", "active"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_transition("retired", "discovered")


def test_weakening_and_decayed_have_no_recovery_path() -> None:
    """Deliberately one-directional -- mirrors
    `relationship_discovery.lifecycle`'s identical precedent."""
    with pytest.raises(LifecycleError):
        assert_legal_transition("weakening", "active")
    with pytest.raises(LifecycleError):
        assert_legal_transition("decayed", "weakening")
