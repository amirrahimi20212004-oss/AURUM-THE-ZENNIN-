"""`CausalModel` (`docs/80` §7, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.assumptions import Assumption
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.model import (
    CausalModel,
    InvalidCausalModelError,
    build_causal_model,
)
from aurum_core.causal_reasoning.relations import build_causal_relation

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")
ASM = Assumption(id="asm-1", description="d")


# --- construction and canonical ordering ------------------------------------------------


def test_build_causal_model_with_no_arguments_is_empty() -> None:
    model = build_causal_model()
    assert model.entities == ()
    assert model.relations == ()
    assert model.assumptions == ()


def test_build_causal_model_canonically_sorts_entities() -> None:
    model = build_causal_model(entities=(C, A, B))
    assert [e.id for e in model.entities] == ["a", "b", "c"]


def test_build_causal_model_canonically_sorts_relations() -> None:
    r1 = build_causal_relation(id="r2", cause=A, effect=as_effect(B), mechanism="m")
    r2 = build_causal_relation(id="r1", cause=A, effect=as_effect(B), mechanism="m")
    model = build_causal_model(entities=(A, B), relations=(r1, r2))
    assert [r.id for r in model.relations] == ["r1", "r2"]


def test_build_causal_model_canonically_sorts_assumptions() -> None:
    asm2 = Assumption(id="asm-2", description="d")
    model = build_causal_model(assumptions=(asm2, ASM))
    assert [a.id for a in model.assumptions] == ["asm-1", "asm-2"]


def test_build_causal_model_is_independent_of_construction_order() -> None:
    forward = build_causal_model(entities=(A, B))
    backward = build_causal_model(entities=(B, A))
    assert forward == backward


# --- referential integrity ---------------------------------------------------------------


def test_model_rejects_duplicate_entity_ids() -> None:
    duplicate = Cause(id="a", label="Different label")
    with pytest.raises(InvalidCausalModelError):
        build_causal_model(entities=(A, duplicate))


def test_model_rejects_duplicate_relation_ids() -> None:
    r1 = build_causal_relation(id="r1", cause=A, effect=as_effect(B), mechanism="m1")
    r2 = build_causal_relation(id="r1", cause=A, effect=as_effect(B), mechanism="m2")
    with pytest.raises(InvalidCausalModelError):
        build_causal_model(entities=(A, B), relations=(r1, r2))


def test_model_rejects_duplicate_assumption_ids() -> None:
    duplicate = Assumption(id="asm-1", description="different")
    with pytest.raises(InvalidCausalModelError):
        build_causal_model(assumptions=(ASM, duplicate))


def test_model_rejects_a_relation_with_an_unknown_cause() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    with pytest.raises(InvalidCausalModelError):
        build_causal_model(entities=(B,), relations=(relation,))


def test_model_rejects_a_relation_with_an_unknown_effect() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    with pytest.raises(InvalidCausalModelError):
        build_causal_model(entities=(A,), relations=(relation,))


def test_model_rejects_a_relation_naming_an_unknown_assumption() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m", assumption_ids=("nope",)
    )
    with pytest.raises(InvalidCausalModelError):
        build_causal_model(entities=(A, B), relations=(relation,))


def test_model_accepts_a_relation_naming_a_known_assumption() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m", assumption_ids=("asm-1",)
    )
    model = build_causal_model(
        entities=(A, B), relations=(relation,), assumptions=(ASM,)
    )
    assert model.relation_by_id("r1") is not None


def test_model_accepts_a_self_loop_relation() -> None:
    relation = build_causal_relation(
        id="r_self", cause=A, effect=as_effect(A), mechanism="m"
    )
    model = build_causal_model(entities=(A,), relations=(relation,))
    assert model.relation_by_id("r_self") is not None


# --- lookups -------------------------------------------------------------------------------


def test_entity_by_id_finds_a_known_entity() -> None:
    model = build_causal_model(entities=(A, B))
    assert model.entity_by_id("a") == A


def test_entity_by_id_returns_none_for_unknown_entity() -> None:
    model = build_causal_model(entities=(A,))
    assert model.entity_by_id("nope") is None


def test_relation_by_id_finds_a_known_relation() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    model = build_causal_model(entities=(A, B), relations=(relation,))
    assert model.relation_by_id("r1") == relation


def test_relation_by_id_returns_none_for_unknown_relation() -> None:
    model = build_causal_model(entities=(A, B))
    assert model.relation_by_id("nope") is None


def test_assumption_by_id_finds_a_known_assumption() -> None:
    model = build_causal_model(assumptions=(ASM,))
    assert model.assumption_by_id("asm-1") == ASM


def test_assumption_by_id_returns_none_for_unknown_assumption() -> None:
    model = build_causal_model()
    assert model.assumption_by_id("nope") is None


def test_has_entity_true_for_known_entity() -> None:
    model = build_causal_model(entities=(A,))
    assert model.has_entity("a")


def test_has_entity_false_for_unknown_entity() -> None:
    model = build_causal_model(entities=(A,))
    assert not model.has_entity("nope")


def test_has_relation_true_for_known_relation() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    model = build_causal_model(entities=(A, B), relations=(relation,))
    assert model.has_relation("r1")


def test_has_relation_false_for_unknown_relation() -> None:
    model = build_causal_model(entities=(A, B))
    assert not model.has_relation("nope")


# --- relations_from / relations_to ----------------------------------------------------------


def test_relations_from_returns_outgoing_relations_only() -> None:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_ac = build_causal_relation(id="r_ac", cause=A, effect=as_effect(C), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    model = build_causal_model(entities=(A, B, C), relations=(r_ab, r_ac, r_bc))
    assert [r.id for r in model.relations_from("a")] == ["r_ab", "r_ac"]


def test_relations_from_is_empty_for_a_sink() -> None:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    model = build_causal_model(entities=(A, B), relations=(r_ab,))
    assert model.relations_from("b") == ()


def test_relations_to_returns_incoming_relations_only() -> None:
    r_ac = build_causal_relation(id="r_ac", cause=A, effect=as_effect(C), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    model = build_causal_model(entities=(A, B, C), relations=(r_ac, r_bc))
    assert [r.id for r in model.relations_to("c")] == ["r_ac", "r_bc"]


def test_relations_to_is_empty_for_a_source() -> None:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    model = build_causal_model(entities=(A, B), relations=(r_ab,))
    assert model.relations_to("a") == ()


def test_relations_from_and_to_are_canonically_sorted() -> None:
    r_z = build_causal_relation(id="r_z", cause=A, effect=as_effect(B), mechanism="m")
    r_a = build_causal_relation(id="r_a", cause=A, effect=as_effect(B), mechanism="m")
    model = build_causal_model(entities=(A, B), relations=(r_z, r_a))
    assert [r.id for r in model.relations_from("a")] == ["r_a", "r_z"]
    assert [r.id for r in model.relations_to("b")] == ["r_a", "r_z"]


# --- dependencies() ------------------------------------------------------------------------


def test_dependencies_returns_one_per_relation() -> None:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    model = build_causal_model(entities=(A, B, C), relations=(r_ab, r_bc))
    dependencies = model.dependencies()
    assert len(dependencies) == 2


def test_dependencies_is_canonically_sorted() -> None:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_ac = build_causal_relation(id="r_ac", cause=A, effect=as_effect(C), mechanism="m")
    model = build_causal_model(entities=(A, B, C), relations=(r_ac, r_ab))
    dependencies = model.dependencies()
    assert [d.dependent.id for d in dependencies] == ["b", "c"]


def test_dependencies_is_empty_for_a_relationless_model() -> None:
    model = build_causal_model(entities=(A,))
    assert model.dependencies() == ()


# --- with_entity / with_relation / with_assumption -----------------------------------------


def test_with_entity_adds_a_new_entity() -> None:
    model = build_causal_model(entities=(A,))
    updated = model.with_entity(B)
    assert updated.has_entity("b")


def test_with_entity_replaces_an_existing_entity_of_the_same_id() -> None:
    model = build_causal_model(entities=(A,))
    replacement = Cause(id="a", label="Replacement")
    updated = model.with_entity(replacement)
    assert updated.entity_by_id("a") == replacement


def test_with_entity_does_not_mutate_the_original() -> None:
    model = build_causal_model(entities=(A,))
    model.with_entity(B)
    assert not model.has_entity("b")


def test_with_relation_adds_a_new_relation() -> None:
    model = build_causal_model(entities=(A, B))
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    updated = model.with_relation(relation)
    assert updated.has_relation("r1")


def test_with_relation_replaces_an_existing_relation_of_the_same_id() -> None:
    r1 = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="original"
    )
    model = build_causal_model(entities=(A, B), relations=(r1,))
    replacement = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="replaced"
    )
    updated = model.with_relation(replacement)
    result = updated.relation_by_id("r1")
    assert result is not None
    assert result.mechanism == "replaced"


def test_with_relation_rejects_a_relation_referencing_an_unknown_entity() -> None:
    model = build_causal_model(entities=(A,))
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    with pytest.raises(InvalidCausalModelError):
        model.with_relation(relation)


def test_with_relation_does_not_mutate_the_original() -> None:
    model = build_causal_model(entities=(A, B))
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    model.with_relation(relation)
    assert not model.has_relation("r1")


def test_with_assumption_adds_a_new_assumption() -> None:
    model = build_causal_model()
    updated = model.with_assumption(ASM)
    assert updated.assumption_by_id("asm-1") == ASM


def test_with_assumption_replaces_an_existing_assumption_of_the_same_id() -> None:
    model = build_causal_model(assumptions=(ASM,))
    replacement = Assumption(id="asm-1", description="replaced")
    updated = model.with_assumption(replacement)
    assert updated.assumption_by_id("asm-1") == replacement


def test_with_assumption_does_not_mutate_the_original() -> None:
    model = build_causal_model()
    model.with_assumption(ASM)
    assert model.assumption_by_id("asm-1") is None


# --- without_entity / without_relation -------------------------------------------------------


def test_without_entity_removes_the_entity() -> None:
    model = build_causal_model(entities=(A, B))
    updated = model.without_entity("a")
    assert not updated.has_entity("a")


def test_without_entity_cascades_to_referencing_relations() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    model = build_causal_model(entities=(A, B), relations=(relation,))
    updated = model.without_entity("a")
    assert not updated.has_relation("r1")


def test_without_entity_cascades_when_entity_is_the_effect() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    model = build_causal_model(entities=(A, B), relations=(relation,))
    updated = model.without_entity("b")
    assert not updated.has_relation("r1")


def test_without_entity_leaves_unrelated_relations_intact() -> None:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    model = build_causal_model(entities=(A, B, C), relations=(r_ab, r_bc))
    updated = model.without_entity("a")
    assert updated.has_relation("r_bc")
    assert not updated.has_relation("r_ab")


def test_without_entity_does_not_mutate_the_original() -> None:
    model = build_causal_model(entities=(A, B))
    model.without_entity("a")
    assert model.has_entity("a")


def test_without_entity_of_an_unknown_id_is_a_no_op() -> None:
    model = build_causal_model(entities=(A,))
    updated = model.without_entity("nope")
    assert updated == model


def test_without_relation_removes_the_relation() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    model = build_causal_model(entities=(A, B), relations=(relation,))
    updated = model.without_relation("r1")
    assert not updated.has_relation("r1")


def test_without_relation_leaves_entities_intact() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    model = build_causal_model(entities=(A, B), relations=(relation,))
    updated = model.without_relation("r1")
    assert updated.has_entity("a")
    assert updated.has_entity("b")


def test_without_relation_does_not_mutate_the_original() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    model = build_causal_model(entities=(A, B), relations=(relation,))
    model.without_relation("r1")
    assert model.has_relation("r1")


def test_without_relation_of_an_unknown_id_is_a_no_op() -> None:
    model = build_causal_model(entities=(A, B))
    updated = model.without_relation("nope")
    assert updated == model


# --- immutability and equality -------------------------------------------------------------


def test_model_is_frozen() -> None:
    model = build_causal_model(entities=(A,))
    with pytest.raises(AttributeError):
        model.entities = ()  # type: ignore[misc]


def test_model_equality_is_structural() -> None:
    first = build_causal_model(entities=(A, B))
    second = build_causal_model(entities=(B, A))
    assert first == second


def test_model_is_a_causal_model_instance() -> None:
    assert isinstance(build_causal_model(), CausalModel)
