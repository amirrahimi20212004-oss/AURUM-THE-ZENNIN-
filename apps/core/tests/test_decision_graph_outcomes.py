"""`StateOutcome` (`docs/81` §4/§5, ADR-0065)."""

import pytest

from aurum_core.decision_graph.outcomes import (
    InvalidStateOutcomeError,
    StateOutcome,
    build_failure_outcome,
    build_success_outcome,
)


def test_build_success_outcome_defaults() -> None:
    outcome = build_success_outcome()
    assert outcome.success is True
    assert outcome.outputs == {}
    assert outcome.metrics == {}
    assert outcome.error is None


def test_build_success_outcome_with_outputs_and_metrics() -> None:
    outcome = build_success_outcome(outputs={"a": 1}, metrics={"duration": 0.5})
    assert outcome.outputs == {"a": 1}
    assert outcome.metrics == {"duration": 0.5}


def test_build_failure_outcome_requires_error() -> None:
    outcome = build_failure_outcome(error="boom")
    assert outcome.success is False
    assert outcome.error == "boom"


def test_build_failure_outcome_with_partial_outputs() -> None:
    outcome = build_failure_outcome(error="boom", outputs={"partial": 1})
    assert outcome.outputs == {"partial": 1}


def test_successful_outcome_rejects_an_error() -> None:
    with pytest.raises(InvalidStateOutcomeError):
        StateOutcome(success=True, error="should not be here")


def test_failed_outcome_requires_a_nonempty_error() -> None:
    with pytest.raises(InvalidStateOutcomeError):
        StateOutcome(success=False, error=None)


def test_failed_outcome_rejects_blank_error() -> None:
    with pytest.raises(InvalidStateOutcomeError):
        StateOutcome(success=False, error="   ")


def test_failed_outcome_rejects_empty_string_error() -> None:
    with pytest.raises(InvalidStateOutcomeError):
        StateOutcome(success=False, error="")


def test_outcome_is_frozen() -> None:
    outcome = build_success_outcome()
    with pytest.raises(AttributeError):
        outcome.success = False  # type: ignore[misc]


def test_outcome_equality_is_structural() -> None:
    assert build_success_outcome(outputs={"a": 1}) == build_success_outcome(
        outputs={"a": 1}
    )


def test_outcome_is_a_state_outcome_instance() -> None:
    assert isinstance(build_success_outcome(), StateOutcome)


def test_failure_outcome_is_a_state_outcome_instance() -> None:
    assert isinstance(build_failure_outcome(error="x"), StateOutcome)


def test_success_and_failure_outcomes_are_distinguishable() -> None:
    success = build_success_outcome()
    failure = build_failure_outcome(error="x")
    assert success != failure


def test_outcome_outputs_default_is_independent_per_call() -> None:
    """A `dataclasses.field(default_factory=dict)` must never share
    one mutable dict across instances."""
    first = build_success_outcome()
    second = build_success_outcome()
    assert first.outputs is not second.outputs
