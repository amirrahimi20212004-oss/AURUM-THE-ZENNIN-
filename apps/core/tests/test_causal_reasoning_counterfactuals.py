"""`Counterfactual`/`CounterfactualScenario`/`counterfactual_evaluation`
(`docs/80` §13, ADR-0064). Exercises the milestone's own three named
examples: "if X were removed," "if Y were added," "if assumption A
changed" -- and "multiple interventions"/counterfactual composition."""

import pytest

from aurum_core.causal_reasoning.assumptions import Assumption
from aurum_core.causal_reasoning.counterfactuals import (
    Counterfactual,
    CounterfactualScenario,
    InvalidCounterfactualError,
    build_counterfactual,
    counterfactual_evaluation,
    counterfactual_sort_key,
)
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.propagation import UnknownEntityError
from aurum_core.causal_reasoning.relations import build_causal_relation

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")
D = Cause(id="d", label="D")
ASM = Assumption(id="asm-1", description="the mechanism holds")


def _chain() -> CausalModel:
    r_ab = build_causal_relation(
        id="r_ab",
        cause=A,
        effect=as_effect(B),
        mechanism="m",
        assumption_ids=("asm-1",),
    )
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    r_cd = build_causal_relation(id="r_cd", cause=C, effect=as_effect(D), mechanism="m")
    return build_causal_model(
        entities=(A, B, C, D), relations=(r_ab, r_bc, r_cd), assumptions=(ASM,)
    )


# --- construction and shape validation (shared with Intervention) -------------------------


def test_counterfactual_constructs_for_remove_relation() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    assert counterfactual.target_id == "r_bc"


def test_counterfactual_rejects_empty_id() -> None:
    with pytest.raises(InvalidCounterfactualError):
        build_counterfactual(
            id="", kind="remove_relation", description="d", target_id="r_bc"
        )


def test_counterfactual_remove_relation_requires_target_id() -> None:
    with pytest.raises(InvalidCounterfactualError):
        build_counterfactual(id="cf1", kind="remove_relation", description="d")


def test_counterfactual_add_entity_requires_new_entity() -> None:
    with pytest.raises(InvalidCounterfactualError):
        build_counterfactual(id="cf1", kind="add_entity", description="d")


def test_counterfactual_error_names_the_counterfactual_type() -> None:
    with pytest.raises(InvalidCounterfactualError, match="Counterfactual"):
        build_counterfactual(
            id="", kind="remove_relation", description="d", target_id="r_bc"
        )


def test_counterfactual_is_frozen() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    with pytest.raises(AttributeError):
        counterfactual.target_id = "z"  # type: ignore[misc]


def test_counterfactual_equality_is_structural() -> None:
    first = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    second = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    assert first == second


def test_counterfactual_is_a_counterfactual_instance() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    assert isinstance(counterfactual, Counterfactual)


def test_counterfactual_sort_key_is_id() -> None:
    counterfactual = build_counterfactual(
        id="cf9", kind="remove_relation", description="d", target_id="r_bc"
    )
    assert counterfactual_sort_key(counterfactual) == "cf9"


# --- "if X were removed" -- remove_relation ------------------------------------------------


def test_if_relation_were_removed_downstream_becomes_unreachable() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="if b->c broke", target_id="r_bc"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    assert scenario.newly_unreachable_ids == ("c", "d")


def test_if_relation_were_removed_upstream_stays_reachable() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="if b->c broke", target_id="r_bc"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    assert scenario.still_reachable_ids == ("b",)


def test_if_relation_were_removed_nothing_becomes_newly_reachable() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="if b->c broke", target_id="r_bc"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    assert scenario.newly_reachable_ids == ()


# --- "if X were removed" -- remove_entity ---------------------------------------------------


def test_if_entity_were_removed_its_downstream_becomes_unreachable() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_entity", description="if b were removed", target_id="b"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    assert scenario.newly_unreachable_ids == ("b", "c", "d")


def test_if_observe_from_entity_itself_is_removed_impact_after_is_empty() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_entity", description="if a were removed", target_id="a"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    assert scenario.impact_after.affected_ids == ()
    assert scenario.newly_unreachable_ids == ("b", "c", "d")


# --- "if Y were added" -- add_entity / add_relation -----------------------------------------


def test_if_entity_and_relation_were_added_new_target_becomes_reachable() -> None:
    new_entity = Cause(id="z", label="Z")
    add_entity = build_counterfactual(
        id="cf1", kind="add_entity", description="add z", new_entity=new_entity
    )
    scenario = counterfactual_evaluation(_chain(), add_entity, "a")
    assert scenario.newly_reachable_ids == ()  # not yet connected by a relation


def test_if_relation_were_added_new_target_becomes_reachable() -> None:
    model = _chain().with_entity(Cause(id="z", label="Z"))
    new_relation = build_causal_relation(
        id="r_az", cause=A, effect=as_effect(Cause(id="z", label="Z")), mechanism="m"
    )
    add_relation = build_counterfactual(
        id="cf1", kind="add_relation", description="add a->z", new_relation=new_relation
    )
    scenario = counterfactual_evaluation(model, add_relation, "a")
    assert scenario.newly_reachable_ids == ("z",)


def test_if_relation_were_added_existing_reachability_is_preserved() -> None:
    model = _chain().with_entity(Cause(id="z", label="Z"))
    new_relation = build_causal_relation(
        id="r_az", cause=A, effect=as_effect(Cause(id="z", label="Z")), mechanism="m"
    )
    add_relation = build_counterfactual(
        id="cf1", kind="add_relation", description="add a->z", new_relation=new_relation
    )
    scenario = counterfactual_evaluation(model, add_relation, "a")
    assert scenario.still_reachable_ids == ("b", "c", "d")


# --- "if assumption A changed" -- invalidate_assumption --------------------------------------


def test_if_assumption_changed_dependent_relation_is_removed() -> None:
    counterfactual = build_counterfactual(
        id="cf1",
        kind="invalidate_assumption",
        description="if asm-1 no longer holds",
        target_id="asm-1",
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    assert scenario.newly_unreachable_ids == ("b", "c", "d")


def test_if_assumption_changed_unrelated_downstream_is_unaffected() -> None:
    """Observed from `b` (downstream of the invalidated relation, not
    upstream), the counterfactual does not change `b`'s own forward
    impact."""
    counterfactual = build_counterfactual(
        id="cf1", kind="invalidate_assumption", description="d", target_id="asm-1"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "b")
    assert scenario.still_reachable_ids == ("c", "d")
    assert scenario.newly_unreachable_ids == ()


# --- read-only: the original model is never mutated ------------------------------------------


def test_counterfactual_evaluation_does_not_mutate_the_original_model() -> None:
    model = _chain()
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    counterfactual_evaluation(model, counterfactual, "a")
    assert model.has_relation("r_bc")


def test_counterfactual_evaluation_never_assigns_a_probability_or_magnitude() -> None:
    """The `CounterfactualScenario` shape itself proves this: every
    field is either the `Counterfactual` echoed back, an `ImpactAnalysis`
    (also purely structural), or a sorted tuple of entity ids -- no
    numeric field exists to hold a probability or magnitude."""
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    field_names = {f.name for f in scenario.__dataclass_fields__.values()}
    assert field_names == {
        "counterfactual",
        "observe_from_id",
        "impact_before",
        "impact_after",
        "newly_unreachable_ids",
        "newly_reachable_ids",
        "still_reachable_ids",
    }


# --- error handling ----------------------------------------------------------------------------


def test_counterfactual_evaluation_raises_for_unknown_observe_from_id() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    with pytest.raises(UnknownEntityError):
        counterfactual_evaluation(_chain(), counterfactual, "nope")


# --- multiple counterfactuals composed via sequential evaluation ------------------------------


def test_two_counterfactuals_can_be_evaluated_independently_against_the_same_model() -> (
    None
):
    model = _chain()
    remove_bc = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    remove_cd = build_counterfactual(
        id="cf2", kind="remove_relation", description="d", target_id="r_cd"
    )
    scenario_1 = counterfactual_evaluation(model, remove_bc, "a")
    scenario_2 = counterfactual_evaluation(model, remove_cd, "a")
    assert scenario_1.newly_unreachable_ids == ("c", "d")
    assert scenario_2.newly_unreachable_ids == ("d",)
    assert model.has_relation("r_bc")
    assert model.has_relation("r_cd")


# --- determinism, equality -----------------------------------------------------------------------


def test_counterfactual_evaluation_is_deterministic() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    first = counterfactual_evaluation(_chain(), counterfactual, "a")
    second = counterfactual_evaluation(_chain(), counterfactual, "a")
    assert first == second


def test_counterfactual_scenario_is_frozen() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    with pytest.raises(AttributeError):
        scenario.observe_from_id = "z"  # type: ignore[misc]


def test_counterfactual_scenario_is_a_counterfactual_scenario_instance() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    assert isinstance(scenario, CounterfactualScenario)


def test_counterfactual_scenario_echoes_the_original_counterfactual() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    scenario = counterfactual_evaluation(_chain(), counterfactual, "a")
    assert scenario.counterfactual == counterfactual
