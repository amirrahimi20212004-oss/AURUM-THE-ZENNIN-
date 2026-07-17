"""`hypothesis_engine.lifecycle` tests -- pure, no database required."""

import pytest

from aurum_core.hypothesis_engine.lifecycle import (
    ALL_EVENT_KINDS,
    ALL_HYPOTHESIS_STATUSES,
    ALL_ORIGINS,
    KNOWN_RESEARCH_DOMAINS,
    LifecycleError,
    assert_legal_transition,
    is_valid_hypothesis_status,
    is_valid_origin,
)


def test_known_research_domains_documented_only() -> None:
    assert {
        "intraday",
        "systematic_macro",
        "statistical_arbitrage",
        "behavioural_finance",
        "cross_asset_relationships",
    } == KNOWN_RESEARCH_DOMAINS


def test_all_five_origins_registered() -> None:
    assert {
        "relationship_discovery",
        "behavioural_observation",
        "statistical_observation",
        "manual_research",
        "knowledge_graph",
    } == ALL_ORIGINS


def test_all_six_hypothesis_statuses_registered() -> None:
    assert {
        "proposed",
        "accepted",
        "under_validation",
        "confirmed",
        "rejected",
        "archived",
    } == ALL_HYPOTHESIS_STATUSES


def test_all_ten_event_kinds_registered() -> None:
    assert {
        "CREATED",
        "ACCEPTED",
        "VALIDATION_STARTED",
        "CONFIRMED",
        "REJECTED",
        "ARCHIVED",
        "REVALIDATED",
        "REVALIDATION_FAILED",
        "EVIDENCE_ASSOCIATED",
        "PRIORITY_ASSIGNED",
    } == ALL_EVENT_KINDS


def test_is_valid_origin() -> None:
    assert is_valid_origin("relationship_discovery")
    assert not is_valid_origin("not_a_real_origin")


def test_is_valid_hypothesis_status() -> None:
    assert is_valid_hypothesis_status("confirmed")
    assert not is_valid_hypothesis_status("not_a_real_status")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("proposed", "accepted"),
        ("proposed", "rejected"),
        ("proposed", "archived"),
        ("accepted", "under_validation"),
        ("accepted", "rejected"),
        ("accepted", "archived"),
        ("under_validation", "confirmed"),
        ("under_validation", "rejected"),
        ("under_validation", "archived"),
        ("confirmed", "archived"),
        ("rejected", "archived"),
    ],
)
def test_legal_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("proposed", "under_validation"),
        ("proposed", "confirmed"),
        ("accepted", "proposed"),
        ("accepted", "confirmed"),
        ("under_validation", "proposed"),
        ("under_validation", "accepted"),
        ("confirmed", "proposed"),
        ("confirmed", "accepted"),
        ("confirmed", "under_validation"),
        ("confirmed", "rejected"),
        ("rejected", "proposed"),
        ("rejected", "confirmed"),
        ("archived", "proposed"),
        ("archived", "accepted"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_transition(current, target)  # type: ignore[arg-type]


def test_terminal_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_transition("archived", "proposed")
