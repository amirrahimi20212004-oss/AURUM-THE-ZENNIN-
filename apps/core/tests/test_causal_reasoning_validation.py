"""`validate_assumptions`/`validate_dependency_consistency`
(`docs/80` §14, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.assumptions import Assumption
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.relations import (
    build_causal_relation,
    dependency_from_relation,
)
from aurum_core.causal_reasoning.validation import (
    AssumptionValidationResult,
    DependencyConsistencyResult,
    validate_assumptions,
    validate_dependency_consistency,
)

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")
ASM1 = Assumption(id="asm-1", description="d1")
ASM2 = Assumption(id="asm-2", description="d2")


def _model() -> CausalModel:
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
        assumption_ids=("asm-2",),
    )
    return build_causal_model(
        entities=(A, B, C), relations=(r_ab, r_bc), assumptions=(ASM1, ASM2)
    )


# --- validate_assumptions ------------------------------------------------------------------


def test_validate_assumptions_valid_when_all_active() -> None:
    result = validate_assumptions(_model(), ("asm-1", "asm-2"))
    assert result.valid
    assert result.invalid_relation_ids == ()
    assert result.inactive_assumption_ids == ()


def test_validate_assumptions_invalid_when_one_is_inactive() -> None:
    result = validate_assumptions(_model(), ("asm-1",))
    assert not result.valid
    assert result.invalid_relation_ids == ("r_bc",)
    assert result.inactive_assumption_ids == ("asm-2",)


def test_validate_assumptions_invalid_when_none_are_active() -> None:
    result = validate_assumptions(_model(), ())
    assert not result.valid
    assert result.invalid_relation_ids == ("r_ab", "r_bc")
    assert result.inactive_assumption_ids == ("asm-1", "asm-2")


def test_validate_assumptions_valid_for_a_model_with_no_assumption_dependent_relations() -> (
    None
):
    model = build_causal_model(
        entities=(A, B),
        relations=(
            build_causal_relation(id="r1", cause=A, effect=as_effect(B), mechanism="m"),
        ),
    )
    result = validate_assumptions(model, ())
    assert result.valid


def test_validate_assumptions_ignores_extra_active_ids_not_referenced_by_any_relation() -> (
    None
):
    result = validate_assumptions(_model(), ("asm-1", "asm-2", "asm-unrelated"))
    assert result.valid


def test_validate_assumptions_result_is_frozen() -> None:
    result = validate_assumptions(_model(), ())
    with pytest.raises(AttributeError):
        result.valid = True  # type: ignore[misc]


def test_validate_assumptions_result_is_an_assumption_validation_result_instance() -> (
    None
):
    result = validate_assumptions(_model(), ())
    assert isinstance(result, AssumptionValidationResult)


def test_validate_assumptions_is_deterministic() -> None:
    assert validate_assumptions(_model(), ("asm-1",)) == validate_assumptions(
        _model(), ("asm-1",)
    )


def test_validate_assumptions_invalid_relation_ids_are_sorted() -> None:
    result = validate_assumptions(_model(), ())
    assert result.invalid_relation_ids == tuple(sorted(result.invalid_relation_ids))


def test_validate_assumptions_does_not_evaluate_truth() -> None:
    """The function only checks *reference* consistency -- it never
    inspects `Assumption.description` at all, so a nonsensical
    description is just as "valid" as a sensible one, provided the id
    is in the active set."""
    nonsense = Assumption(id="asm-1", description="the sky is a triangle")
    model = build_causal_model(
        entities=(A, B),
        relations=(
            build_causal_relation(
                id="r1",
                cause=A,
                effect=as_effect(B),
                mechanism="m",
                assumption_ids=("asm-1",),
            ),
        ),
        assumptions=(nonsense,),
    )
    result = validate_assumptions(model, ("asm-1",))
    assert result.valid


# --- validate_dependency_consistency ---------------------------------------------------------


def test_validate_dependency_consistency_valid_for_the_models_own_dependencies() -> (
    None
):
    model = _model()
    result = validate_dependency_consistency(model, model.dependencies())
    assert result.valid
    assert result.inconsistent_dependencies == ()


def test_validate_dependency_consistency_invalid_for_an_unknown_relation_id() -> None:
    relation = build_causal_relation(
        id="r_ghost", cause=A, effect=as_effect(B), mechanism="m"
    )
    fake_dependency = dependency_from_relation(relation)
    result = validate_dependency_consistency(_model(), (fake_dependency,))
    assert not result.valid
    assert fake_dependency in result.inconsistent_dependencies


def test_validate_dependency_consistency_invalid_when_depends_on_mismatches() -> None:
    model = _model()
    real_relation = model.relation_by_id("r_ab")
    assert real_relation is not None
    mismatched = build_causal_relation(
        id="r_ab", cause=B, effect=as_effect(B), mechanism="different"
    )
    fake_dependency = dependency_from_relation(mismatched)
    result = validate_dependency_consistency(model, (fake_dependency,))
    assert not result.valid


def test_validate_dependency_consistency_invalid_when_dependent_mismatches() -> None:
    model = _model()
    mismatched = build_causal_relation(
        id="r_ab", cause=A, effect=as_effect(C), mechanism="different"
    )
    fake_dependency = dependency_from_relation(mismatched)
    result = validate_dependency_consistency(model, (fake_dependency,))
    assert not result.valid


def test_validate_dependency_consistency_of_empty_dependencies_is_valid() -> None:
    result = validate_dependency_consistency(_model(), ())
    assert result.valid


def test_validate_dependency_consistency_reports_every_inconsistent_entry() -> None:
    ghost_1 = dependency_from_relation(
        build_causal_relation(
            id="r_ghost1", cause=A, effect=as_effect(B), mechanism="m"
        )
    )
    ghost_2 = dependency_from_relation(
        build_causal_relation(
            id="r_ghost2", cause=A, effect=as_effect(C), mechanism="m"
        )
    )
    result = validate_dependency_consistency(_model(), (ghost_1, ghost_2))
    assert len(result.inconsistent_dependencies) == 2


def test_validate_dependency_consistency_result_is_frozen() -> None:
    result = validate_dependency_consistency(_model(), ())
    with pytest.raises(AttributeError):
        result.valid = False  # type: ignore[misc]


def test_validate_dependency_consistency_result_is_a_dependency_consistency_result_instance() -> (
    None
):
    result = validate_dependency_consistency(_model(), ())
    assert isinstance(result, DependencyConsistencyResult)


def test_validate_dependency_consistency_is_deterministic() -> None:
    model = _model()
    dependencies = model.dependencies()
    assert validate_dependency_consistency(
        model, dependencies
    ) == validate_dependency_consistency(model, dependencies)


def test_validate_dependency_consistency_never_evaluates_truth() -> None:
    """Only cross-checks references against the model's own relations
    -- never whether the underlying claim is true."""
    model = _model()
    result = validate_dependency_consistency(model, model.dependencies())
    assert result.valid
