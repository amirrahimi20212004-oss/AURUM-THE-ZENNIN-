"""`propagation.py` (`docs/80` §8-10, ADR-0064) -- the shared cycle-safe
BFS primitive, and `cause_propagation`/`dependency_expansion`/
`transitive_causal_closure` built on it. Exercises chain, diamond,
disconnected, self-loop, and multi-entity-cycle graph shapes -- the
milestone's own "cycle detection"/"causal loops" testing categories.
"""

import pytest

from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.propagation import (
    PropagationPath,
    PropagationStep,
    UnknownEntityError,
    cause_propagation,
    dependency_expansion,
    propagate_with_predecessors,
    reconstruct_path,
    transitive_causal_closure,
)
from aurum_core.causal_reasoning.relations import build_causal_relation

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")
D = Cause(id="d", label="D")
E = Cause(id="e", label="E")


def _chain() -> CausalModel:
    """a -> b -> c -> d, plus an unconnected e."""
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    r_cd = build_causal_relation(id="r_cd", cause=C, effect=as_effect(D), mechanism="m")
    return build_causal_model(entities=(A, B, C, D, E), relations=(r_ab, r_bc, r_cd))


def _diamond() -> CausalModel:
    """a -> b -> d, a -> c -> d (two paths converge at d)."""
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_ac = build_causal_relation(id="r_ac", cause=A, effect=as_effect(C), mechanism="m")
    r_bd = build_causal_relation(id="r_bd", cause=B, effect=as_effect(D), mechanism="m")
    r_cd = build_causal_relation(id="r_cd", cause=C, effect=as_effect(D), mechanism="m")
    return build_causal_model(entities=(A, B, C, D), relations=(r_ab, r_ac, r_bd, r_cd))


def _self_loop() -> CausalModel:
    relation = build_causal_relation(
        id="r_xx", cause=A, effect=as_effect(A), mechanism="m"
    )
    return build_causal_model(entities=(A,), relations=(relation,))


def _three_cycle() -> CausalModel:
    """a -> b -> c -> a."""
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    r_ca = build_causal_relation(id="r_ca", cause=C, effect=as_effect(A), mechanism="m")
    return build_causal_model(entities=(A, B, C), relations=(r_ab, r_bc, r_ca))


# --- cause_propagation -----------------------------------------------------------------


def test_cause_propagation_on_a_chain_returns_every_downstream_step() -> None:
    steps = cause_propagation(_chain(), "a")
    assert [s.relation_id for s in steps] == ["r_ab", "r_bc", "r_cd"]


def test_cause_propagation_steps_carry_the_relations_own_cause_and_effect() -> None:
    steps = cause_propagation(_chain(), "a")
    pairs = {(s.cause_id, s.effect_id) for s in steps}
    assert pairs == {("a", "b"), ("b", "c"), ("c", "d")}


def test_cause_propagation_from_a_sink_is_empty() -> None:
    assert cause_propagation(_chain(), "d") == ()


def test_cause_propagation_from_an_isolated_entity_is_empty() -> None:
    assert cause_propagation(_chain(), "e") == ()


def test_cause_propagation_on_a_diamond_reaches_d_via_both_paths() -> None:
    steps = cause_propagation(_diamond(), "a")
    effect_ids = {s.effect_id for s in steps}
    assert effect_ids == {"b", "c", "d"}


def test_cause_propagation_lists_every_edge_including_both_into_d_on_a_diamond() -> (
    None
):
    """`cause_propagation` is the low-level flat-edge-listing primitive
    -- it records every relation examined during the BFS, including
    both edges converging on `d` (`forward_influence_tracing` is the
    richer, deduplicated, per-target view built on top of this)."""
    steps = cause_propagation(_diamond(), "a")
    d_steps = [s for s in steps if s.effect_id == "d"]
    assert len(d_steps) == 2
    assert {s.relation_id for s in d_steps} == {"r_bd", "r_cd"}


def test_cause_propagation_on_a_self_loop_terminates() -> None:
    steps = cause_propagation(_self_loop(), "a")
    assert steps == (PropagationStep(relation_id="r_xx", cause_id="a", effect_id="a"),)


def test_cause_propagation_on_a_three_cycle_terminates_and_visits_everyone() -> None:
    steps = cause_propagation(_three_cycle(), "a")
    effect_ids = {s.effect_id for s in steps}
    assert effect_ids == {"a", "b", "c"}


def test_cause_propagation_raises_for_unknown_entity() -> None:
    with pytest.raises(UnknownEntityError):
        cause_propagation(_chain(), "nope")


def test_cause_propagation_is_deterministic() -> None:
    assert cause_propagation(_diamond(), "a") == cause_propagation(_diamond(), "a")


def test_cause_propagation_returns_propagation_steps() -> None:
    steps = cause_propagation(_chain(), "a")
    assert all(isinstance(s, PropagationStep) for s in steps)


# --- dependency_expansion ----------------------------------------------------------------


def test_dependency_expansion_on_a_chain_returns_every_upstream_entity() -> None:
    assert dependency_expansion(_chain(), "d") == ("a", "b", "c")


def test_dependency_expansion_from_a_source_is_empty() -> None:
    assert dependency_expansion(_chain(), "a") == ()


def test_dependency_expansion_on_a_diamond_includes_both_intermediate_causes() -> None:
    assert dependency_expansion(_diamond(), "d") == ("a", "b", "c")


def test_dependency_expansion_raises_for_unknown_entity() -> None:
    with pytest.raises(UnknownEntityError):
        dependency_expansion(_chain(), "nope")


def test_dependency_expansion_on_a_self_loop_includes_itself() -> None:
    assert dependency_expansion(_self_loop(), "a") == ("a",)


def test_dependency_expansion_on_a_three_cycle_includes_everyone() -> None:
    assert dependency_expansion(_three_cycle(), "a") == ("a", "b", "c")


def test_dependency_expansion_is_sorted() -> None:
    result = dependency_expansion(_chain(), "d")
    assert result == tuple(sorted(result))


# --- transitive_causal_closure -----------------------------------------------------------


def test_transitive_closure_on_a_chain() -> None:
    closure = transitive_causal_closure(_chain())
    expected = {("a", "b"), ("a", "c"), ("a", "d"), ("b", "c"), ("b", "d"), ("c", "d")}
    assert set(closure) == expected


def test_transitive_closure_excludes_the_isolated_entity() -> None:
    closure = transitive_causal_closure(_chain())
    assert not any(pair[0] == "e" or pair[1] == "e" for pair in closure)


def test_transitive_closure_on_a_diamond() -> None:
    closure = transitive_causal_closure(_diamond())
    expected = {("a", "b"), ("a", "c"), ("a", "d"), ("b", "d"), ("c", "d")}
    assert set(closure) == expected


def test_transitive_closure_includes_a_genuine_self_pair_on_a_self_loop() -> None:
    closure = transitive_causal_closure(_self_loop())
    assert ("a", "a") in closure


def test_transitive_closure_on_a_three_cycle_includes_every_self_pair() -> None:
    closure = transitive_causal_closure(_three_cycle())
    for entity_id in ("a", "b", "c"):
        assert (entity_id, entity_id) in closure


def test_transitive_closure_on_a_three_cycle_includes_every_ordered_pair() -> None:
    closure = transitive_causal_closure(_three_cycle())
    expected = {(x, y) for x in "abc" for y in "abc"}
    assert set(closure) == expected


def test_transitive_closure_of_an_empty_model_is_empty() -> None:
    assert transitive_causal_closure(build_causal_model()) == ()


def test_transitive_closure_is_sorted() -> None:
    closure = transitive_causal_closure(_chain())
    assert closure == tuple(sorted(closure))


def test_transitive_closure_is_deterministic() -> None:
    assert transitive_causal_closure(_diamond()) == transitive_causal_closure(
        _diamond()
    )


# --- propagate_with_predecessors (shared primitive) ---------------------------------------


def test_propagate_with_predecessors_forward_reaches_downstream() -> None:
    steps, predecessors = propagate_with_predecessors(_chain(), "a", forward=True)
    assert {s.effect_id for s in steps} == {"b", "c", "d"}
    assert "d" in predecessors


def test_propagate_with_predecessors_backward_reaches_upstream() -> None:
    steps, predecessors = propagate_with_predecessors(_chain(), "d", forward=False)
    assert {s.cause_id for s in steps} == {"a", "b", "c"}
    assert "a" in predecessors


def test_propagate_with_predecessors_raises_for_unknown_start() -> None:
    with pytest.raises(UnknownEntityError):
        propagate_with_predecessors(_chain(), "nope", forward=True)


def test_propagate_with_predecessors_predecessor_steps_have_natural_direction() -> None:
    """Regardless of `forward`, a `PropagationStep`'s own `cause_id`/
    `effect_id` always reflect the relation's true semantic direction,
    never the traversal direction."""
    _, backward_predecessors = propagate_with_predecessors(_chain(), "d", forward=False)
    step_to_c = backward_predecessors["c"]
    assert step_to_c.cause_id == "c"
    assert step_to_c.effect_id == "d"


# --- reconstruct_path -----------------------------------------------------------------------


def test_reconstruct_path_forward_orders_source_to_target() -> None:
    _, predecessors = propagate_with_predecessors(_chain(), "a", forward=True)
    path = reconstruct_path(predecessors, "a", "d", forward=True)
    assert [s.cause_id for s in path.steps] == ["a", "b", "c"]
    assert [s.effect_id for s in path.steps] == ["b", "c", "d"]


def test_reconstruct_path_backward_orders_source_to_target() -> None:
    """A backward-BFS's own predecessor chain already moves *with*
    causal direction -- must not be reversed a second time."""
    _, predecessors = propagate_with_predecessors(_chain(), "d", forward=False)
    path = reconstruct_path(predecessors, "d", "a", forward=False)
    assert [s.cause_id for s in path.steps] == ["a", "b", "c"]
    assert [s.effect_id for s in path.steps] == ["b", "c", "d"]


def test_reconstruct_path_forward_and_backward_agree() -> None:
    _, fwd_predecessors = propagate_with_predecessors(_chain(), "a", forward=True)
    fwd_path = reconstruct_path(fwd_predecessors, "a", "d", forward=True)
    _, bwd_predecessors = propagate_with_predecessors(_chain(), "d", forward=False)
    bwd_path = reconstruct_path(bwd_predecessors, "d", "a", forward=False)
    assert fwd_path == bwd_path


def test_reconstruct_path_trivial_when_source_equals_target() -> None:
    _, predecessors = propagate_with_predecessors(_chain(), "a", forward=True)
    path = reconstruct_path(predecessors, "a", "a", forward=True)
    assert path.steps == ()


def test_reconstruct_path_returns_a_propagation_path() -> None:
    _, predecessors = propagate_with_predecessors(_chain(), "a", forward=True)
    path = reconstruct_path(predecessors, "a", "d", forward=True)
    assert isinstance(path, PropagationPath)


# --- PropagationPath / PropagationStep dataclass shape --------------------------------------


def test_propagation_step_is_frozen() -> None:
    step = PropagationStep(relation_id="r1", cause_id="a", effect_id="b")
    with pytest.raises(AttributeError):
        step.cause_id = "z"  # type: ignore[misc]


def test_propagation_path_is_frozen() -> None:
    path = PropagationPath(steps=())
    with pytest.raises(AttributeError):
        path.steps = ()  # type: ignore[misc]


def test_propagation_step_equality_is_structural() -> None:
    first = PropagationStep(relation_id="r1", cause_id="a", effect_id="b")
    second = PropagationStep(relation_id="r1", cause_id="a", effect_id="b")
    assert first == second


def test_propagation_path_equality_is_structural() -> None:
    step = PropagationStep(relation_id="r1", cause_id="a", effect_id="b")
    assert PropagationPath(steps=(step,)) == PropagationPath(steps=(step,))
