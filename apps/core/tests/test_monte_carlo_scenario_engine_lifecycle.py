"""`monte_carlo_scenario_engine.lifecycle` tests -- pure, no database
required.
"""

import pytest

from aurum_core.monte_carlo_scenario_engine.lifecycle import (
    ALL_SCENARIO_EVENT_KINDS,
    ALL_SCENARIO_STATUSES,
    ALL_SCENARIO_TYPES,
    ALL_SIMULATION_EVENT_KINDS,
    ALL_SIMULATION_STATUSES,
    ALL_SIMULATION_TYPES,
    LifecycleError,
    assert_legal_scenario_transition,
    assert_legal_simulation_transition,
    is_valid_scenario_type,
    is_valid_simulation_type,
)


def test_all_seven_simulation_types_registered() -> None:
    assert {
        "monte_carlo",
        "historical_scenario_replay",
        "volatility_shock",
        "correlation_breakdown",
        "liquidity_stress",
        "gap_risk",
        "custom_scenario",
    } == ALL_SIMULATION_TYPES


def test_scenario_type_reuses_simulation_type_vocabulary() -> None:
    assert ALL_SCENARIO_TYPES == ALL_SIMULATION_TYPES


def test_all_five_simulation_statuses_registered() -> None:
    assert {
        "pending",
        "running",
        "completed",
        "failed",
        "archived",
    } == ALL_SIMULATION_STATUSES


def test_all_two_scenario_statuses_registered() -> None:
    assert {"active", "archived"} == ALL_SCENARIO_STATUSES


def test_all_six_simulation_event_kinds_registered() -> None:
    assert {
        "CREATED",
        "STARTED",
        "COMPLETED",
        "FAILED",
        "RISK_METRICS_CALCULATED",
        "ARCHIVED",
    } == ALL_SIMULATION_EVENT_KINDS


def test_all_three_scenario_event_kinds_registered() -> None:
    assert {"REGISTERED", "UPDATED", "ARCHIVED"} == ALL_SCENARIO_EVENT_KINDS


def test_is_valid_simulation_type() -> None:
    assert is_valid_simulation_type("monte_carlo")
    assert not is_valid_simulation_type("not_a_real_type")


def test_is_valid_scenario_type() -> None:
    assert is_valid_scenario_type("volatility_shock")
    assert not is_valid_scenario_type("not_a_real_type")


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "running"),
        ("pending", "archived"),
        ("running", "completed"),
        ("running", "failed"),
        ("running", "archived"),
        ("completed", "archived"),
        ("failed", "archived"),
    ],
)
def test_legal_simulation_transitions_are_permitted(current: str, target: str) -> None:
    assert_legal_simulation_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "completed"),
        ("pending", "failed"),
        ("running", "pending"),
        ("completed", "pending"),
        ("completed", "running"),
        ("completed", "failed"),
        ("failed", "pending"),
        ("failed", "running"),
        ("failed", "completed"),
        ("archived", "pending"),
        ("archived", "running"),
    ],
)
def test_illegal_simulation_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(LifecycleError):
        assert_legal_simulation_transition(current, target)  # type: ignore[arg-type]


def test_terminal_simulation_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_simulation_transition("archived", "pending")


def test_legal_scenario_transition_active_to_archived() -> None:
    assert_legal_scenario_transition("active", "archived")


def test_illegal_scenario_transition_archived_to_active() -> None:
    with pytest.raises(LifecycleError):
        assert_legal_scenario_transition("archived", "active")


def test_terminal_scenario_status_has_no_legal_next_state() -> None:
    with pytest.raises(LifecycleError, match="none — terminal"):
        assert_legal_scenario_transition("archived", "active")
