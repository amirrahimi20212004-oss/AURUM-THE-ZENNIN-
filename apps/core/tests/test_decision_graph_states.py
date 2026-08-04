"""`StateDefinition`/`RetryPolicy`/`Timeout`/`StateHandler`
(`docs/81` §5, ADR-0065)."""

import pytest

from aurum_core.decision_graph.context import ExecutionContext
from aurum_core.decision_graph.outcomes import StateOutcome, build_success_outcome
from aurum_core.decision_graph.states import (
    InvalidStateDefinitionError,
    RetryPolicy,
    StateDefinition,
    StateHandler,
    Timeout,
    build_state_definition,
    state_definition_sort_key,
)


def _def(**overrides: object) -> StateDefinition:
    defaults: dict[str, object] = {
        "name": "planning",
        "description": "d",
        "success_criteria": "ok",
        "failure_criteria": "not ok",
        "retry_policy": RetryPolicy(max_attempts=3),
        "timeout": Timeout(seconds=5.0),
    }
    defaults.update(overrides)
    return build_state_definition(**defaults)  # type: ignore[arg-type]


# --- RetryPolicy -------------------------------------------------------------------------


def test_retry_policy_accepts_positive_max_attempts() -> None:
    assert RetryPolicy(max_attempts=1).max_attempts == 1


def test_retry_policy_rejects_zero() -> None:
    with pytest.raises(InvalidStateDefinitionError):
        RetryPolicy(max_attempts=0)


def test_retry_policy_rejects_negative() -> None:
    with pytest.raises(InvalidStateDefinitionError):
        RetryPolicy(max_attempts=-1)


def test_retry_policy_is_frozen() -> None:
    policy = RetryPolicy(max_attempts=1)
    with pytest.raises(AttributeError):
        policy.max_attempts = 2  # type: ignore[misc]


# --- Timeout -----------------------------------------------------------------------------


def test_timeout_accepts_positive_seconds() -> None:
    assert Timeout(seconds=1.0).seconds == 1.0


def test_timeout_rejects_zero() -> None:
    with pytest.raises(InvalidStateDefinitionError):
        Timeout(seconds=0.0)


def test_timeout_rejects_negative() -> None:
    with pytest.raises(InvalidStateDefinitionError):
        Timeout(seconds=-1.0)


# --- StateDefinition -----------------------------------------------------------------------


def test_state_definition_constructs_with_required_fields() -> None:
    state = _def()
    assert state.name == "planning"
    assert state.inputs == ()
    assert state.outputs == ()


def test_state_definition_accepts_inputs_and_outputs() -> None:
    state = _def(inputs=("a", "b"), outputs=("c",))
    assert state.inputs == ("a", "b")
    assert state.outputs == ("c",)


def test_state_definition_rejects_empty_name() -> None:
    with pytest.raises(InvalidStateDefinitionError):
        _def(name="")


def test_state_definition_rejects_blank_name() -> None:
    with pytest.raises(InvalidStateDefinitionError):
        _def(name="   ")


def test_state_definition_rejects_empty_description() -> None:
    with pytest.raises(InvalidStateDefinitionError):
        _def(description="")


def test_state_definition_rejects_empty_success_criteria() -> None:
    with pytest.raises(InvalidStateDefinitionError):
        _def(success_criteria="")


def test_state_definition_rejects_empty_failure_criteria() -> None:
    with pytest.raises(InvalidStateDefinitionError):
        _def(failure_criteria="")


def test_state_definition_error_message_names_the_state() -> None:
    with pytest.raises(InvalidStateDefinitionError, match="planning"):
        _def(description="")


def test_state_definition_exposes_every_required_field() -> None:
    """`docs/81` §5's own required field list, verbatim."""
    state = _def()
    for field_name in (
        "name",
        "description",
        "inputs",
        "outputs",
        "success_criteria",
        "failure_criteria",
        "retry_policy",
        "timeout",
    ):
        assert hasattr(state, field_name)


# --- immutability, equality --------------------------------------------------------------


def test_state_definition_is_frozen() -> None:
    state = _def()
    with pytest.raises(AttributeError):
        state.name = "z"  # type: ignore[misc]


def test_state_definition_equality_is_structural() -> None:
    assert _def() == _def()


def test_state_definition_is_hashable() -> None:
    assert {_def()} == {_def()}


# --- state_definition_sort_key -------------------------------------------------------------


def test_state_definition_sort_key_is_name() -> None:
    assert state_definition_sort_key(_def(name="z")) == "z"


def test_state_definition_sort_key_sorts_a_sequence() -> None:
    states = [_def(name="c"), _def(name="a"), _def(name="b")]
    ordered = sorted(states, key=state_definition_sort_key)
    assert [s.name for s in ordered] == ["a", "b", "c"]


# --- StateHandler Protocol -----------------------------------------------------------------


def test_a_plain_function_satisfies_the_state_handler_protocol() -> None:
    def handler(context: ExecutionContext) -> StateOutcome:
        return build_success_outcome()

    checked: StateHandler = handler
    assert callable(checked)


def test_a_lambda_satisfies_the_state_handler_protocol() -> None:
    handler: StateHandler = lambda context: build_success_outcome()  # noqa: E731
    from aurum_core.decision_graph.context import build_execution_context

    outcome = handler(build_execution_context())
    assert outcome.success
