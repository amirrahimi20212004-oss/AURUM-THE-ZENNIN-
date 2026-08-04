"""`ExecutionPlan` (`docs/81` §6, "Immutable Plan", ADR-0065)."""

import pytest

from aurum_core.decision_graph.plan import (
    ExecutionPlan,
    InvalidExecutionPlanError,
    build_execution_plan,
)
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    Timeout,
    build_state_definition,
)


def _state(name: str) -> StateDefinition:
    return build_state_definition(
        name=name,
        description="d",
        success_criteria="ok",
        failure_criteria="not ok",
        retry_policy=RetryPolicy(max_attempts=3),
        timeout=Timeout(seconds=5.0),
    )


A, B, C = _state("a"), _state("b"), _state("c")


# --- construction ----------------------------------------------------------------------


def test_build_execution_plan_constructs() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(A, B))
    assert plan.plan_id == "p1"
    assert plan.version == "1"
    assert plan.states == (A, B)


def test_build_execution_plan_preserves_caller_order() -> None:
    """Unlike `CausalModel`, plan order is meaningful and never
    re-sorted."""
    plan = build_execution_plan(plan_id="p1", version="1", states=(C, A, B))
    assert [s.name for s in plan.states] == ["c", "a", "b"]


def test_build_execution_plan_computes_a_real_hash() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(A,))
    assert plan.plan_hash.startswith("plan-")


def test_two_plans_with_identical_states_have_identical_hashes_regardless_of_id() -> (
    None
):
    plan1 = build_execution_plan(plan_id="p1", version="1", states=(A, B))
    plan2 = build_execution_plan(plan_id="p2", version="2", states=(A, B))
    assert plan1.plan_hash == plan2.plan_hash


def test_plan_rejects_empty_plan_id() -> None:
    with pytest.raises(InvalidExecutionPlanError):
        build_execution_plan(plan_id="", version="1", states=(A,))


def test_plan_rejects_blank_plan_id() -> None:
    with pytest.raises(InvalidExecutionPlanError):
        build_execution_plan(plan_id="   ", version="1", states=(A,))


def test_plan_rejects_empty_version() -> None:
    with pytest.raises(InvalidExecutionPlanError):
        build_execution_plan(plan_id="p1", version="", states=(A,))


def test_plan_rejects_no_states() -> None:
    with pytest.raises(InvalidExecutionPlanError):
        build_execution_plan(plan_id="p1", version="1", states=())


def test_plan_rejects_duplicate_state_names() -> None:
    duplicate = _state("a")
    with pytest.raises(InvalidExecutionPlanError):
        build_execution_plan(plan_id="p1", version="1", states=(A, duplicate))


def test_plan_error_message_names_the_plan() -> None:
    with pytest.raises(InvalidExecutionPlanError, match="p1"):
        build_execution_plan(plan_id="p1", version="", states=(A,))


# --- lookups -----------------------------------------------------------------------------


def test_state_by_name_finds_a_known_state() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(A, B))
    assert plan.state_by_name("a") == A


def test_state_by_name_returns_none_for_unknown() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(A,))
    assert plan.state_by_name("nope") is None


def test_has_state_true_for_known() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(A,))
    assert plan.has_state("a")


def test_has_state_false_for_unknown() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(A,))
    assert not plan.has_state("nope")


def test_index_of_finds_the_position() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(A, B, C))
    assert plan.index_of("b") == 1


def test_index_of_returns_none_for_unknown() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(A,))
    assert plan.index_of("nope") is None


def test_sorted_states_does_not_change_the_plans_own_order() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(C, A, B))
    assert [s.name for s in plan.sorted_states()] == ["a", "b", "c"]
    assert [s.name for s in plan.states] == ["c", "a", "b"]


# --- immutability: no mutator exists at all ------------------------------------------------


def test_plan_is_frozen() -> None:
    plan = build_execution_plan(plan_id="p1", version="1", states=(A,))
    with pytest.raises(AttributeError):
        plan.states = (B,)  # type: ignore[misc]


def test_plan_has_no_mutator_method() -> None:
    """`docs/81` §6's own "never silently rewrite execution" -- unlike
    every other value type in this package, `ExecutionPlan` exposes no
    `with_*` method at all."""
    plan = build_execution_plan(plan_id="p1", version="1", states=(A,))
    assert not hasattr(plan, "with_state")
    assert not any(name.startswith("with_") for name in dir(plan))


def test_plan_equality_is_structural() -> None:
    first = build_execution_plan(plan_id="p1", version="1", states=(A, B))
    second = build_execution_plan(plan_id="p1", version="1", states=(A, B))
    assert first == second


def test_plan_is_an_execution_plan_instance() -> None:
    assert isinstance(
        build_execution_plan(plan_id="p1", version="1", states=(A,)), ExecutionPlan
    )
