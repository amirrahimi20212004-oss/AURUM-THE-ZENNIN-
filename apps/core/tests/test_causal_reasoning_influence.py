"""`Influence`/`forward_influence_tracing` (`docs/80` §9, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.influence import (
    Influence,
    forward_influence_tracing,
    influence_sort_key,
)
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.propagation import UnknownEntityError
from aurum_core.causal_reasoning.relations import build_causal_relation

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")
D = Cause(id="d", label="D")


def _chain() -> CausalModel:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    return build_causal_model(entities=(A, B, C), relations=(r_ab, r_bc))


def _diamond() -> CausalModel:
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


# --- forward_influence_tracing -------------------------------------------------------------


def test_forward_influence_tracing_on_a_chain_returns_one_influence_per_target() -> (
    None
):
    influences = forward_influence_tracing(_chain(), "a")
    assert {i.target.id for i in influences} == {"b", "c"}


def test_forward_influence_tracing_from_a_sink_is_empty() -> None:
    assert forward_influence_tracing(_chain(), "c") == ()


def test_forward_influence_tracing_source_is_always_the_query_entity() -> None:
    influences = forward_influence_tracing(_chain(), "a")
    assert all(i.source.id == "a" for i in influences)


def test_forward_influence_tracing_path_reaches_the_target() -> None:
    influences = forward_influence_tracing(_chain(), "a")
    by_target = {i.target.id: i for i in influences}
    path_to_c = by_target["c"].path
    assert [s.effect_id for s in path_to_c.steps] == ["b", "c"]


def test_forward_influence_tracing_on_a_diamond_returns_exactly_one_influence_per_target() -> (
    None
):
    """Unlike `cause_propagation`'s flat edge list, `Influence` is the
    deduplicated, one-per-target view -- `d` appears exactly once even
    though two paths reach it."""
    influences = forward_influence_tracing(_diamond(), "a")
    target_ids = [i.target.id for i in influences]
    assert target_ids.count("d") == 1


def test_forward_influence_tracing_on_a_diamond_picks_the_canonical_shortest_path() -> (
    None
):
    influences = forward_influence_tracing(_diamond(), "a")
    by_target = {i.target.id: i for i in influences}
    assert len(by_target["d"].path.steps) == 2


def test_forward_influence_tracing_on_a_self_loop_terminates() -> None:
    influences = forward_influence_tracing(_self_loop(), "a")
    assert influences == ()


def test_forward_influence_tracing_raises_for_unknown_entity() -> None:
    with pytest.raises(UnknownEntityError):
        forward_influence_tracing(_chain(), "nope")


def test_forward_influence_tracing_is_deterministic() -> None:
    assert forward_influence_tracing(_diamond(), "a") == forward_influence_tracing(
        _diamond(), "a"
    )


def test_forward_influence_tracing_is_canonically_sorted() -> None:
    influences = forward_influence_tracing(_chain(), "a")
    assert [i.target.id for i in influences] == sorted(i.target.id for i in influences)


def test_forward_influence_tracing_returns_influence_instances() -> None:
    influences = forward_influence_tracing(_chain(), "a")
    assert all(isinstance(i, Influence) for i in influences)


# --- Influence dataclass shape --------------------------------------------------------------


def test_influence_is_frozen() -> None:
    influences = forward_influence_tracing(_chain(), "a")
    with pytest.raises(AttributeError):
        influences[0].target = as_effect(B)  # type: ignore[misc]


def test_influence_equality_is_structural() -> None:
    assert forward_influence_tracing(_chain(), "a") == forward_influence_tracing(
        _chain(), "a"
    )


# --- influence_sort_key --------------------------------------------------------------------


def test_influence_sort_key_is_target_id() -> None:
    influences = forward_influence_tracing(_chain(), "a")
    for influence in influences:
        assert influence_sort_key(influence) == influence.target.id


def test_influence_sort_key_sorts_a_shuffled_sequence() -> None:
    influences = list(forward_influence_tracing(_chain(), "a"))
    influences.reverse()
    resorted = sorted(influences, key=influence_sort_key)
    assert [i.target.id for i in resorted] == sorted(i.target.id for i in influences)
