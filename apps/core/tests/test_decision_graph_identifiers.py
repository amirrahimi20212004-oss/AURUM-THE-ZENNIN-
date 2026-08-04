"""`derive_plan_hash` (`docs/81` §6/§20, ADR-0065)."""

from aurum_core.decision_graph.identifiers import derive_plan_hash
from aurum_core.decision_graph.states import (
    RetryPolicy,
    StateDefinition,
    Timeout,
    build_state_definition,
)


def _state(name: str, **overrides: object) -> StateDefinition:
    defaults: dict[str, object] = {
        "name": name,
        "description": "d",
        "success_criteria": "ok",
        "failure_criteria": "not ok",
        "retry_policy": RetryPolicy(max_attempts=3),
        "timeout": Timeout(seconds=5.0),
    }
    defaults.update(overrides)
    return build_state_definition(**defaults)  # type: ignore[arg-type]


def test_derive_plan_hash_is_deterministic() -> None:
    states = (_state("a"), _state("b"))
    assert derive_plan_hash(states) == derive_plan_hash(states)


def test_derive_plan_hash_differs_for_different_names() -> None:
    assert derive_plan_hash((_state("a"),)) != derive_plan_hash((_state("b"),))


def test_derive_plan_hash_differs_for_different_description() -> None:
    first = _state("a", description="d1")
    second = _state("a", description="d2")
    assert derive_plan_hash((first,)) != derive_plan_hash((second,))


def test_derive_plan_hash_differs_for_different_order() -> None:
    a, b = _state("a"), _state("b")
    assert derive_plan_hash((a, b)) != derive_plan_hash((b, a))


def test_derive_plan_hash_differs_for_different_retry_policy() -> None:
    first = _state("a", retry_policy=RetryPolicy(max_attempts=1))
    second = _state("a", retry_policy=RetryPolicy(max_attempts=2))
    assert derive_plan_hash((first,)) != derive_plan_hash((second,))


def test_derive_plan_hash_differs_for_different_timeout() -> None:
    first = _state("a", timeout=Timeout(seconds=1.0))
    second = _state("a", timeout=Timeout(seconds=2.0))
    assert derive_plan_hash((first,)) != derive_plan_hash((second,))


def test_derive_plan_hash_differs_for_different_inputs() -> None:
    first = _state("a", inputs=("x",))
    second = _state("a", inputs=("y",))
    assert derive_plan_hash((first,)) != derive_plan_hash((second,))


def test_derive_plan_hash_inputs_outputs_do_not_collide_across_the_boundary() -> None:
    """`("a","b")` inputs / `("c",)` outputs must not hash identically
    to `("a",)` inputs / `("b","c")` outputs -- the sentinel markers
    are load-bearing."""
    first = _state("x", inputs=("a", "b"), outputs=("c",))
    second = _state("x", inputs=("a",), outputs=("b", "c"))
    assert derive_plan_hash((first,)) != derive_plan_hash((second,))


def test_derive_plan_hash_has_the_plan_prefix() -> None:
    assert derive_plan_hash((_state("a"),)).startswith("plan-")


def test_derive_plan_hash_of_empty_states_is_still_deterministic() -> None:
    assert derive_plan_hash(()) == derive_plan_hash(())
