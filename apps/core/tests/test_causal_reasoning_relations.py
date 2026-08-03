"""`CausalRelation`/`Dependency` (`docs/80` §6, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.relations import (
    CausalRelation,
    Dependency,
    InvalidCausalRelationError,
    build_causal_relation,
    dependency_from_relation,
    dependency_sort_key,
    relation_sort_key,
)

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")

# --- construction and validation ------------------------------------------------------


def test_relation_constructs_with_required_fields() -> None:
    relation = CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="m")
    assert relation.id == "r1"
    assert relation.cause == A
    assert relation.effect == as_effect(B)
    assert relation.mechanism == "m"
    assert relation.assumption_ids == ()


def test_relation_accepts_assumption_ids() -> None:
    relation = CausalRelation(
        id="r1",
        cause=A,
        effect=as_effect(B),
        mechanism="m",
        assumption_ids=("asm-1", "asm-2"),
    )
    assert relation.assumption_ids == ("asm-1", "asm-2")


def test_relation_rejects_empty_id() -> None:
    with pytest.raises(InvalidCausalRelationError):
        CausalRelation(id="", cause=A, effect=as_effect(B), mechanism="m")


def test_relation_rejects_blank_id() -> None:
    with pytest.raises(InvalidCausalRelationError):
        CausalRelation(id="   ", cause=A, effect=as_effect(B), mechanism="m")


def test_relation_rejects_empty_mechanism() -> None:
    with pytest.raises(InvalidCausalRelationError):
        CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="")


def test_relation_rejects_blank_mechanism() -> None:
    with pytest.raises(InvalidCausalRelationError):
        CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="   ")


def test_relation_error_message_names_the_id() -> None:
    with pytest.raises(InvalidCausalRelationError, match="r1"):
        CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="")


# --- self-loops are structurally legal -------------------------------------------------


def test_relation_permits_a_self_loop() -> None:
    relation = CausalRelation(id="r_self", cause=A, effect=as_effect(A), mechanism="m")
    assert relation.cause.id == relation.effect.id


def test_self_loop_relation_still_validates_mechanism() -> None:
    with pytest.raises(InvalidCausalRelationError):
        CausalRelation(id="r_self", cause=A, effect=as_effect(A), mechanism="")


# --- immutability ------------------------------------------------------------------------


def test_relation_is_frozen() -> None:
    relation = CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="m")
    with pytest.raises(AttributeError):
        relation.id = "z"  # type: ignore[misc]


# --- equality --------------------------------------------------------------------------


def test_relation_equality_is_structural() -> None:
    first = CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="m")
    second = CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="m")
    assert first == second


def test_relation_inequality_on_different_mechanism() -> None:
    first = CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="m1")
    second = CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="m2")
    assert first != second


def test_relation_is_hashable() -> None:
    relation = CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="m")
    assert {relation} == {relation}


# --- build_causal_relation ---------------------------------------------------------------


def test_build_causal_relation_constructs_equivalent_value() -> None:
    built = build_causal_relation(id="r1", cause=A, effect=as_effect(B), mechanism="m")
    assert built == CausalRelation(id="r1", cause=A, effect=as_effect(B), mechanism="m")


def test_build_causal_relation_validates_like_direct_construction() -> None:
    with pytest.raises(InvalidCausalRelationError):
        build_causal_relation(id="", cause=A, effect=as_effect(B), mechanism="m")


def test_build_causal_relation_defaults_assumption_ids_to_empty() -> None:
    built = build_causal_relation(id="r1", cause=A, effect=as_effect(B), mechanism="m")
    assert built.assumption_ids == ()


# --- relation_sort_key -----------------------------------------------------------------


def test_relation_sort_key_is_id() -> None:
    relation = build_causal_relation(
        id="r9", cause=A, effect=as_effect(B), mechanism="m"
    )
    assert relation_sort_key(relation) == "r9"


def test_relation_sort_key_sorts_a_sequence() -> None:
    relations = [
        build_causal_relation(id="r3", cause=A, effect=as_effect(B), mechanism="m"),
        build_causal_relation(id="r1", cause=A, effect=as_effect(B), mechanism="m"),
        build_causal_relation(id="r2", cause=A, effect=as_effect(B), mechanism="m"),
    ]
    assert [r.id for r in sorted(relations, key=relation_sort_key)] == [
        "r1",
        "r2",
        "r3",
    ]


# --- Dependency / dependency_from_relation -----------------------------------------------


def test_dependency_from_relation_derives_dependent_and_depends_on() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    dependency = dependency_from_relation(relation)
    assert dependency.dependent == as_effect(B)
    assert dependency.depends_on == A
    assert dependency.relation_id == "r1"


def test_dependency_from_relation_on_a_self_loop() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(A), mechanism="m"
    )
    dependency = dependency_from_relation(relation)
    assert dependency.dependent.id == dependency.depends_on.id == "a"


def test_dependency_is_frozen() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    dependency = dependency_from_relation(relation)
    with pytest.raises(AttributeError):
        dependency.relation_id = "z"  # type: ignore[misc]


def test_dependency_equality_is_structural() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    first = dependency_from_relation(relation)
    second = dependency_from_relation(relation)
    assert first == second


def test_dependency_is_hashable() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    dependency = dependency_from_relation(relation)
    assert {dependency} == {dependency}


def test_two_relations_with_the_same_endpoints_produce_distinct_dependency_relation_ids() -> (
    None
):
    r1 = build_causal_relation(id="r1", cause=A, effect=as_effect(B), mechanism="m1")
    r2 = build_causal_relation(id="r2", cause=A, effect=as_effect(B), mechanism="m2")
    d1 = dependency_from_relation(r1)
    d2 = dependency_from_relation(r2)
    assert d1.relation_id != d2.relation_id
    assert d1.dependent == d2.dependent
    assert d1.depends_on == d2.depends_on


# --- dependency_sort_key ------------------------------------------------------------------


def test_dependency_sort_key_is_dependent_then_depends_on() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    dependency = dependency_from_relation(relation)
    assert dependency_sort_key(dependency) == ("b", "a")


def test_dependency_sort_key_sorts_a_sequence() -> None:
    c = Cause(id="c", label="C")
    r_ac = build_causal_relation(id="r_ac", cause=A, effect=as_effect(c), mechanism="m")
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    dependencies = [dependency_from_relation(r_ac), dependency_from_relation(r_ab)]
    ordered = sorted(dependencies, key=dependency_sort_key)
    assert [d.dependent.id for d in ordered] == ["b", "c"]


def test_dependency_type_is_a_dataclass_instance() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    assert isinstance(dependency_from_relation(relation), Dependency)
