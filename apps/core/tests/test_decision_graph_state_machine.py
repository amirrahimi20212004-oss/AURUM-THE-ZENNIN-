"""`RunState`/`StateMachine` (`docs/81` §8, "State Machine", ADR-0065)."""

from datetime import UTC, datetime

import pytest

from aurum_core.decision_graph.state_machine import (
    ALL_RUN_STATES,
    IllegalRunTransitionError,
    StateMachine,
    assert_legal_run_transition,
    is_terminal,
    transition_record_sort_key,
)

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_all_run_states_has_the_seven_required_statuses() -> None:
    assert {
        "pending",
        "running",
        "completed",
        "failed",
        "recovered",
        "escalated",
        "cancelled",
    } == ALL_RUN_STATES


def test_fresh_state_machine_is_pending() -> None:
    assert StateMachine().current == "pending"


def test_transition_appends_a_record() -> None:
    machine = StateMachine().transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    assert len(machine.records) == 1
    assert machine.current == "running"


def test_transition_does_not_mutate_the_original() -> None:
    machine = StateMachine()
    machine.transition(to="running", state_name=None, at=_NOW, duration_seconds=None)
    assert machine.current == "pending"


def test_transition_returns_a_new_machine() -> None:
    machine = StateMachine()
    updated = machine.transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    assert updated is not machine


# --- legal transitions -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "running"),
        ("pending", "cancelled"),
        ("running", "running"),
        ("running", "completed"),
        ("running", "failed"),
        ("running", "cancelled"),
        ("failed", "recovered"),
        ("failed", "running"),
        ("failed", "escalated"),
        ("failed", "cancelled"),
        ("recovered", "running"),
        ("recovered", "cancelled"),
    ],
)
def test_legal_transitions_do_not_raise(current: str, target: str) -> None:
    assert_legal_run_transition(current, target)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("current", "target"),
    [
        ("pending", "completed"),
        ("pending", "failed"),
        ("running", "recovered"),
        ("running", "escalated"),
        ("failed", "completed"),
        ("recovered", "completed"),
        ("recovered", "failed"),
        ("completed", "running"),
        ("escalated", "running"),
        ("cancelled", "running"),
    ],
)
def test_illegal_transitions_raise(current: str, target: str) -> None:
    with pytest.raises(IllegalRunTransitionError):
        assert_legal_run_transition(current, target)  # type: ignore[arg-type]


def test_transition_raises_for_an_illegal_target() -> None:
    machine = StateMachine()
    with pytest.raises(IllegalRunTransitionError):
        machine.transition(
            to="completed", state_name=None, at=_NOW, duration_seconds=None
        )


# --- the recovery loop: failed -> recovered -> running -> failed -> escalated ----------------


def test_failed_can_transition_directly_to_running_bypassing_recovered() -> None:
    """Covers a caller-declared `TransitionRule` that routes a failure
    straight to a different regular state, skipping the recovery
    ladder entirely -- the run resumes without ever passing through
    `recovered` (`engine._route_after_failure`'s own final branch)."""
    machine = StateMachine()
    machine = machine.transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    machine = machine.transition(
        to="failed", state_name="a", at=_NOW, duration_seconds=1.0
    )
    machine = machine.transition(
        to="running", state_name="a", at=_NOW, duration_seconds=None
    )
    assert machine.current == "running"


def test_full_recovery_then_escalation_sequence() -> None:
    machine = StateMachine()
    machine = machine.transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    machine = machine.transition(
        to="failed", state_name="x", at=_NOW, duration_seconds=1.0
    )
    machine = machine.transition(
        to="recovered", state_name="x", at=_NOW, duration_seconds=None
    )
    machine = machine.transition(
        to="running", state_name="x", at=_NOW, duration_seconds=None
    )
    machine = machine.transition(
        to="failed", state_name="x", at=_NOW, duration_seconds=1.0
    )
    machine = machine.transition(
        to="escalated", state_name="x", at=_NOW, duration_seconds=None
    )
    assert machine.current == "escalated"
    assert len(machine.records) == 6


# --- is_terminal --------------------------------------------------------------------------


@pytest.mark.parametrize("state", ["completed", "failed", "escalated", "cancelled"])
def test_is_terminal_true(state: str) -> None:
    assert is_terminal(state)  # type: ignore[arg-type]


@pytest.mark.parametrize("state", ["pending", "running", "recovered"])
def test_is_terminal_false(state: str) -> None:
    assert not is_terminal(state)  # type: ignore[arg-type]


# --- retry_count_for ------------------------------------------------------------------------


def test_retry_count_for_unknown_state_is_zero() -> None:
    machine = StateMachine()
    assert machine.retry_count_for("nope") == 0


def test_retry_count_for_returns_the_most_recent_value() -> None:
    machine = StateMachine()
    machine = machine.transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    machine = machine.transition(
        to="failed", state_name="x", at=_NOW, duration_seconds=1.0, retry_count=0
    )
    machine = machine.transition(
        to="recovered", state_name="x", at=_NOW, duration_seconds=None, retry_count=1
    )
    assert machine.retry_count_for("x") == 1


def test_retry_count_for_ignores_records_for_other_states() -> None:
    machine = StateMachine()
    machine = machine.transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    machine = machine.transition(
        to="running", state_name="y", at=_NOW, duration_seconds=1.0, retry_count=5
    )
    assert machine.retry_count_for("x") == 0


# --- transition_record_sort_key --------------------------------------------------------------


def test_transition_record_sort_key_is_at_then_to_state() -> None:
    machine = StateMachine().transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    record = machine.records[0]
    assert transition_record_sort_key(record) == (_NOW, "running")


# --- immutability, equality ------------------------------------------------------------------


def test_state_machine_is_frozen() -> None:
    machine = StateMachine()
    with pytest.raises(AttributeError):
        machine.records = ()  # type: ignore[misc]


def test_state_machine_equality_is_structural() -> None:
    first = StateMachine().transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    second = StateMachine().transition(
        to="running", state_name=None, at=_NOW, duration_seconds=None
    )
    assert first == second
