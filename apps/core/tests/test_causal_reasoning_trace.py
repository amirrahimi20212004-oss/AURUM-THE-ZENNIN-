"""`CausalTrace`/`causal_trace_reconstruction`/`backward_cause_tracing`
(`docs/80` §10, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.propagation import UnknownEntityError
from aurum_core.causal_reasoning.relations import build_causal_relation
from aurum_core.causal_reasoning.trace import (
    CausalTrace,
    backward_cause_tracing,
    causal_trace_reconstruction,
    trace_sort_key,
)

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")
D = Cause(id="d", label="D")
E = Cause(id="e", label="E")


def _chain() -> CausalModel:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    r_cd = build_causal_relation(id="r_cd", cause=C, effect=as_effect(D), mechanism="m")
    return build_causal_model(entities=(A, B, C, D, E), relations=(r_ab, r_bc, r_cd))


def _diamond() -> CausalModel:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_ac = build_causal_relation(id="r_ac", cause=A, effect=as_effect(C), mechanism="m")
    r_bd = build_causal_relation(id="r_bd", cause=B, effect=as_effect(D), mechanism="m")
    r_cd = build_causal_relation(id="r_cd", cause=C, effect=as_effect(D), mechanism="m")
    return build_causal_model(entities=(A, B, C, D), relations=(r_ab, r_ac, r_bd, r_cd))


def _two_roots_merge() -> CausalModel:
    """a -> c, b -> c: two independent originating causes for c."""
    r_ac = build_causal_relation(id="r_ac", cause=A, effect=as_effect(C), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    return build_causal_model(entities=(A, B, C), relations=(r_ac, r_bc))


def _three_cycle() -> CausalModel:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    r_ca = build_causal_relation(id="r_ca", cause=C, effect=as_effect(A), mechanism="m")
    return build_causal_model(entities=(A, B, C), relations=(r_ab, r_bc, r_ca))


def _self_loop() -> CausalModel:
    relation = build_causal_relation(
        id="r_xx", cause=A, effect=as_effect(A), mechanism="m"
    )
    return build_causal_model(entities=(A,), relations=(relation,))


# --- causal_trace_reconstruction -----------------------------------------------------------


def test_trace_reconstruction_on_a_chain_finds_the_path() -> None:
    trace = causal_trace_reconstruction(_chain(), "a", "d")
    assert trace is not None
    assert [s.effect_id for s in trace.path.steps] == ["b", "c", "d"]


def test_trace_reconstruction_returns_none_when_unreachable() -> None:
    assert causal_trace_reconstruction(_chain(), "d", "a") is None


def test_trace_reconstruction_returns_none_for_disconnected_entity() -> None:
    assert causal_trace_reconstruction(_chain(), "a", "e") is None


def test_trace_reconstruction_source_equals_target_is_trivial() -> None:
    trace = causal_trace_reconstruction(_chain(), "a", "a")
    assert trace is not None
    assert trace.path.steps == ()


def test_trace_reconstruction_source_equals_target_raises_for_unknown_entity() -> None:
    with pytest.raises(UnknownEntityError):
        causal_trace_reconstruction(_chain(), "nope", "nope")


def test_trace_reconstruction_raises_for_unknown_target() -> None:
    with pytest.raises(UnknownEntityError):
        causal_trace_reconstruction(_chain(), "a", "nope")


def test_trace_reconstruction_raises_for_unknown_source() -> None:
    with pytest.raises(UnknownEntityError):
        causal_trace_reconstruction(_chain(), "nope", "a")


def test_trace_reconstruction_records_source_and_target() -> None:
    trace = causal_trace_reconstruction(_chain(), "a", "d")
    assert trace is not None
    assert trace.source_id == "a"
    assert trace.target_id == "d"


def test_trace_reconstruction_on_a_self_loop() -> None:
    trace = causal_trace_reconstruction(_self_loop(), "a", "a")
    assert trace is not None
    assert trace.path.steps == ()


def test_trace_reconstruction_on_a_three_cycle_finds_a_path_back_to_start() -> None:
    """a can reach a via the cycle a->b->c->a, but the direct trivial
    case (source==target) short-circuits before ever walking the
    cycle, so this exercises reaching a genuinely *different* target
    within the cycle instead."""
    trace = causal_trace_reconstruction(_three_cycle(), "a", "c")
    assert trace is not None
    assert [s.effect_id for s in trace.path.steps] == ["b", "c"]


def test_trace_reconstruction_is_deterministic() -> None:
    assert causal_trace_reconstruction(
        _diamond(), "a", "d"
    ) == causal_trace_reconstruction(_diamond(), "a", "d")


def test_trace_reconstruction_returns_a_causal_trace_instance() -> None:
    trace = causal_trace_reconstruction(_chain(), "a", "d")
    assert isinstance(trace, CausalTrace)


# --- backward_cause_tracing ------------------------------------------------------------------


def test_backward_cause_tracing_on_a_chain_finds_the_sole_root() -> None:
    traces = backward_cause_tracing(_chain(), "d")
    assert [t.source_id for t in traces] == ["a"]


def test_backward_cause_tracing_of_a_root_itself_is_empty() -> None:
    """`a` has no incoming relations, so no *other* originating cause
    reaches it, and `a` cannot be its own originating cause under this
    algorithm's own definition."""
    assert backward_cause_tracing(_chain(), "a") == ()


def test_backward_cause_tracing_on_a_diamond_finds_the_sole_root() -> None:
    traces = backward_cause_tracing(_diamond(), "d")
    assert [t.source_id for t in traces] == ["a"]


def test_backward_cause_tracing_finds_multiple_independent_roots() -> None:
    traces = backward_cause_tracing(_two_roots_merge(), "c")
    assert [t.source_id for t in traces] == ["a", "b"]


def test_backward_cause_tracing_is_canonically_sorted() -> None:
    traces = backward_cause_tracing(_two_roots_merge(), "c")
    assert traces == tuple(sorted(traces, key=trace_sort_key))


def test_backward_cause_tracing_on_a_three_cycle_has_no_originating_cause() -> None:
    """Every entity in a pure cycle has some incoming relation, so
    there is no "originating" (no-incoming-relation) cause at all."""
    assert backward_cause_tracing(_three_cycle(), "a") == ()


def test_backward_cause_tracing_on_a_self_loop_has_no_originating_cause() -> None:
    assert backward_cause_tracing(_self_loop(), "a") == ()


def test_backward_cause_tracing_raises_for_unknown_effect() -> None:
    with pytest.raises(UnknownEntityError):
        backward_cause_tracing(_chain(), "nope")


def test_backward_cause_tracing_every_trace_targets_the_queried_effect() -> None:
    traces = backward_cause_tracing(_two_roots_merge(), "c")
    assert all(t.target_id == "c" for t in traces)


def test_backward_cause_tracing_is_deterministic() -> None:
    assert backward_cause_tracing(_diamond(), "d") == backward_cause_tracing(
        _diamond(), "d"
    )


def test_backward_cause_tracing_returns_causal_trace_instances() -> None:
    traces = backward_cause_tracing(_chain(), "d")
    assert all(isinstance(t, CausalTrace) for t in traces)


# --- trace_sort_key --------------------------------------------------------------------------


def test_trace_sort_key_is_source_then_target() -> None:
    trace = causal_trace_reconstruction(_chain(), "a", "d")
    assert trace is not None
    assert trace_sort_key(trace) == ("a", "d")


def test_trace_sort_key_sorts_a_sequence() -> None:
    trace_ac = causal_trace_reconstruction(_two_roots_merge(), "a", "c")
    trace_bc = causal_trace_reconstruction(_two_roots_merge(), "b", "c")
    assert trace_ac is not None and trace_bc is not None
    ordered = sorted([trace_bc, trace_ac], key=trace_sort_key)
    assert [t.source_id for t in ordered] == ["a", "b"]


# --- dataclass shape -------------------------------------------------------------------------


def test_causal_trace_is_frozen() -> None:
    trace = causal_trace_reconstruction(_chain(), "a", "d")
    assert trace is not None
    with pytest.raises(AttributeError):
        trace.source_id = "z"  # type: ignore[misc]


def test_causal_trace_equality_is_structural() -> None:
    first = causal_trace_reconstruction(_chain(), "a", "d")
    second = causal_trace_reconstruction(_chain(), "a", "d")
    assert first == second
