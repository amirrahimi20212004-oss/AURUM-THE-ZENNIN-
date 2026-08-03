"""`Intervention`/`apply_intervention`/`validate_modification_shape`
(`docs/80` §11, ADR-0064). Exercises "multiple interventions" (the
milestone's own testing category) via sequential application."""

import pytest

from aurum_core.causal_reasoning.assumptions import Assumption
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.interventions import (
    KNOWN_MODIFICATION_KINDS,
    Intervention,
    InvalidInterventionError,
    apply_intervention,
    build_intervention,
    intervention_sort_key,
    validate_modification_shape,
)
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


def _model() -> CausalModel:
    r_ab = build_causal_relation(
        id="r_ab",
        cause=A,
        effect=as_effect(B),
        mechanism="m",
        assumption_ids=("asm-1",),
    )
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    return build_causal_model(
        entities=(A, B, C), relations=(r_ab, r_bc), assumptions=(ASM,)
    )


# --- KNOWN_MODIFICATION_KINDS ------------------------------------------------------------


def test_known_modification_kinds_has_five_entries() -> None:
    assert len(KNOWN_MODIFICATION_KINDS) == 5


def test_known_modification_kinds_contains_every_named_kind() -> None:
    assert set(KNOWN_MODIFICATION_KINDS) == {
        "add_entity",
        "remove_entity",
        "add_relation",
        "remove_relation",
        "invalidate_assumption",
    }


# --- construction and shape validation --------------------------------------------------


def test_intervention_constructs_for_remove_entity() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="a"
    )
    assert intervention.target_id == "a"


def test_intervention_constructs_for_add_entity() -> None:
    intervention = build_intervention(
        id="i1", kind="add_entity", description="d", new_entity=A
    )
    assert intervention.new_entity == A


def test_intervention_constructs_for_add_relation() -> None:
    relation = build_causal_relation(
        id="r_new", cause=A, effect=as_effect(B), mechanism="m"
    )
    intervention = build_intervention(
        id="i1", kind="add_relation", description="d", new_relation=relation
    )
    assert intervention.new_relation == relation


def test_intervention_rejects_empty_id() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(id="", kind="remove_entity", description="d", target_id="a")


def test_intervention_rejects_empty_kind() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(id="i1", kind="", description="d", target_id="a")


def test_intervention_rejects_empty_description() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(id="i1", kind="remove_entity", description="", target_id="a")


def test_intervention_remove_entity_requires_target_id() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(id="i1", kind="remove_entity", description="d")


def test_intervention_remove_relation_requires_target_id() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(id="i1", kind="remove_relation", description="d")


def test_intervention_invalidate_assumption_requires_target_id() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(id="i1", kind="invalidate_assumption", description="d")


def test_intervention_remove_kind_rejects_new_entity() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(
            id="i1", kind="remove_entity", description="d", target_id="a", new_entity=A
        )


def test_intervention_remove_kind_rejects_new_relation() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    with pytest.raises(InvalidInterventionError):
        build_intervention(
            id="i1",
            kind="remove_entity",
            description="d",
            target_id="a",
            new_relation=relation,
        )


def test_intervention_add_entity_requires_new_entity() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(id="i1", kind="add_entity", description="d")


def test_intervention_add_entity_rejects_target_id() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(
            id="i1", kind="add_entity", description="d", new_entity=A, target_id="a"
        )


def test_intervention_add_relation_requires_new_relation() -> None:
    with pytest.raises(InvalidInterventionError):
        build_intervention(id="i1", kind="add_relation", description="d")


def test_intervention_add_relation_rejects_new_entity() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    with pytest.raises(InvalidInterventionError):
        build_intervention(
            id="i1",
            kind="add_relation",
            description="d",
            new_relation=relation,
            new_entity=A,
        )


def test_intervention_unknown_kind_skips_shape_validation() -> None:
    """`kind` is an open string -- an unrecognised kind is legal to
    *construct* (it simply skips the extra field-presence checks);
    `apply_intervention` is what rejects it."""
    intervention = build_intervention(id="i1", kind="freeze_time", description="d")
    assert intervention.kind == "freeze_time"


# --- validate_modification_shape (shared function) ----------------------------------------


def test_validate_modification_shape_raises_the_given_error_type() -> None:
    class _CustomError(ValueError):
        pass

    with pytest.raises(_CustomError):
        validate_modification_shape(
            type_name="Custom",
            id="",
            kind="remove_entity",
            description="d",
            target_id="a",
            new_entity=None,
            new_relation=None,
            error_type=_CustomError,
        )


def test_validate_modification_shape_error_message_includes_type_name() -> None:
    with pytest.raises(InvalidInterventionError, match="MyType"):
        validate_modification_shape(
            type_name="MyType",
            id="",
            kind="remove_entity",
            description="d",
            target_id="a",
            new_entity=None,
            new_relation=None,
            error_type=InvalidInterventionError,
        )


def test_validate_modification_shape_accepts_a_valid_remove_entity_shape() -> None:
    validate_modification_shape(
        type_name="Intervention",
        id="i1",
        kind="remove_entity",
        description="d",
        target_id="a",
        new_entity=None,
        new_relation=None,
        error_type=InvalidInterventionError,
    )


# --- immutability, equality ------------------------------------------------------------------


def test_intervention_is_frozen() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="a"
    )
    with pytest.raises(AttributeError):
        intervention.target_id = "z"  # type: ignore[misc]


def test_intervention_equality_is_structural() -> None:
    first = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="a"
    )
    second = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="a"
    )
    assert first == second


def test_intervention_is_hashable() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="a"
    )
    assert {intervention} == {intervention}


def test_intervention_is_an_intervention_instance() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="a"
    )
    assert isinstance(intervention, Intervention)


# --- intervention_sort_key --------------------------------------------------------------------


def test_intervention_sort_key_is_id() -> None:
    intervention = build_intervention(
        id="i9", kind="remove_entity", description="d", target_id="a"
    )
    assert intervention_sort_key(intervention) == "i9"


# --- apply_intervention: remove_entity ---------------------------------------------------


def test_apply_intervention_remove_entity_removes_it() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="c"
    )
    updated = apply_intervention(_model(), intervention)
    assert not updated.has_entity("c")


def test_apply_intervention_remove_entity_cascades_relations() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="b"
    )
    updated = apply_intervention(_model(), intervention)
    assert not updated.has_relation("r_ab")
    assert not updated.has_relation("r_bc")


def test_apply_intervention_remove_entity_does_not_mutate_the_original() -> None:
    model = _model()
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="c"
    )
    apply_intervention(model, intervention)
    assert model.has_entity("c")


# --- apply_intervention: remove_relation --------------------------------------------------


def test_apply_intervention_remove_relation_removes_it() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_relation", description="d", target_id="r_bc"
    )
    updated = apply_intervention(_model(), intervention)
    assert not updated.has_relation("r_bc")


def test_apply_intervention_remove_relation_leaves_entities_intact() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_relation", description="d", target_id="r_bc"
    )
    updated = apply_intervention(_model(), intervention)
    assert updated.has_entity("b")
    assert updated.has_entity("c")


# --- apply_intervention: add_entity ---------------------------------------------------------


def test_apply_intervention_add_entity_adds_it() -> None:
    new_entity = Cause(id="z", label="Z")
    intervention = build_intervention(
        id="i1", kind="add_entity", description="d", new_entity=new_entity
    )
    updated = apply_intervention(_model(), intervention)
    assert updated.has_entity("z")


def test_apply_intervention_add_entity_does_not_mutate_the_original() -> None:
    model = _model()
    new_entity = Cause(id="z", label="Z")
    intervention = build_intervention(
        id="i1", kind="add_entity", description="d", new_entity=new_entity
    )
    apply_intervention(model, intervention)
    assert not model.has_entity("z")


# --- apply_intervention: add_relation --------------------------------------------------------


def test_apply_intervention_add_relation_adds_it() -> None:
    new_relation = build_causal_relation(
        id="r_new", cause=A, effect=as_effect(C), mechanism="m"
    )
    intervention = build_intervention(
        id="i1", kind="add_relation", description="d", new_relation=new_relation
    )
    updated = apply_intervention(_model(), intervention)
    assert updated.has_relation("r_new")


def test_apply_intervention_add_relation_referencing_unknown_entity_raises() -> None:
    unknown_effect = as_effect(Cause(id="z", label="Z"))
    new_relation = build_causal_relation(
        id="r_new", cause=A, effect=unknown_effect, mechanism="m"
    )
    intervention = build_intervention(
        id="i1", kind="add_relation", description="d", new_relation=new_relation
    )
    with pytest.raises(InvalidCausalModelError):
        apply_intervention(_model(), intervention)


# --- apply_intervention: invalidate_assumption -------------------------------------------


def test_apply_intervention_invalidate_assumption_removes_dependent_relations() -> None:
    intervention = build_intervention(
        id="i1", kind="invalidate_assumption", description="d", target_id="asm-1"
    )
    updated = apply_intervention(_model(), intervention)
    assert not updated.has_relation("r_ab")


def test_apply_intervention_invalidate_assumption_leaves_unrelated_relations() -> None:
    intervention = build_intervention(
        id="i1", kind="invalidate_assumption", description="d", target_id="asm-1"
    )
    updated = apply_intervention(_model(), intervention)
    assert updated.has_relation("r_bc")


def test_apply_intervention_invalidate_assumption_leaves_entities_intact() -> None:
    intervention = build_intervention(
        id="i1", kind="invalidate_assumption", description="d", target_id="asm-1"
    )
    updated = apply_intervention(_model(), intervention)
    assert updated.has_entity("a")
    assert updated.has_entity("b")


def test_apply_intervention_invalidate_assumption_of_an_unused_assumption_is_a_no_op() -> (
    None
):
    other_asm = Assumption(id="asm-unused", description="d")
    model = build_causal_model(
        entities=_model().entities,
        relations=_model().relations,
        assumptions=(ASM, other_asm),
    )
    intervention = build_intervention(
        id="i1", kind="invalidate_assumption", description="d", target_id="asm-unused"
    )
    updated = apply_intervention(model, intervention)
    assert updated.relations == model.relations


def test_apply_intervention_invalidate_assumption_removes_every_dependent_relation() -> (
    None
):
    r_ab = build_causal_relation(
        id="r_ab",
        cause=A,
        effect=as_effect(B),
        mechanism="m",
        assumption_ids=("asm-1",),
    )
    r_bc = build_causal_relation(
        id="r_bc",
        cause=B,
        effect=as_effect(C),
        mechanism="m",
        assumption_ids=("asm-1",),
    )
    model = build_causal_model(
        entities=(A, B, C), relations=(r_ab, r_bc), assumptions=(ASM,)
    )
    intervention = build_intervention(
        id="i1", kind="invalidate_assumption", description="d", target_id="asm-1"
    )
    updated = apply_intervention(model, intervention)
    assert updated.relations == ()


# --- apply_intervention: unknown kind ---------------------------------------------------


def test_apply_intervention_unknown_kind_raises() -> None:
    intervention = build_intervention(id="i1", kind="freeze_time", description="d")
    with pytest.raises(InvalidInterventionError):
        apply_intervention(_model(), intervention)


# --- multiple interventions (sequential application) ---------------------------------------


def test_multiple_interventions_apply_sequentially() -> None:
    model = _model()
    remove_bc = build_intervention(
        id="i1", kind="remove_relation", description="d", target_id="r_bc"
    )
    add_z = build_intervention(
        id="i2", kind="add_entity", description="d", new_entity=Cause(id="z", label="Z")
    )
    after_first = apply_intervention(model, remove_bc)
    after_second = apply_intervention(after_first, add_z)
    assert not after_second.has_relation("r_bc")
    assert after_second.has_entity("z")


def test_multiple_interventions_each_step_leaves_earlier_models_untouched() -> None:
    model = _model()
    remove_bc = build_intervention(
        id="i1", kind="remove_relation", description="d", target_id="r_bc"
    )
    remove_c = build_intervention(
        id="i2", kind="remove_entity", description="d", target_id="c"
    )
    after_first = apply_intervention(model, remove_bc)
    after_second = apply_intervention(after_first, remove_c)
    assert model.has_relation("r_bc")
    assert after_first.has_entity("c")
    assert not after_second.has_entity("c")


def test_three_sequential_interventions_compose() -> None:
    model = _model()
    interventions = [
        build_intervention(
            id="i1", kind="remove_relation", description="d", target_id="r_bc"
        ),
        build_intervention(
            id="i2", kind="remove_entity", description="d", target_id="c"
        ),
        build_intervention(
            id="i3",
            kind="add_entity",
            description="d",
            new_entity=Cause(id="z", label="Z"),
        ),
    ]
    current = model
    for intervention in interventions:
        current = apply_intervention(current, intervention)
    assert not current.has_entity("c")
    assert current.has_entity("z")
    assert current.has_entity("a")
    assert current.has_entity("b")
