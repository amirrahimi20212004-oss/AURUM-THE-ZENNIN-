"""Serialization (`docs/80` §21-23, ADR-0064) -- every public type in
this package is a plain, frozen `dataclass` over already-serializable
fields (strings, tuples, nested dataclasses of the same), so Python's
own `pickle` protocol round-trips every one of them without any custom
`__reduce__`/`__getstate__`. This file proves that end-to-end for
every core type the milestone names, plus the composite results
(`Explanation`, `ExplanationTree`, `CounterfactualScenario`) actual
reasoning produces.
"""

import pickle

from aurum_core.causal_reasoning.assumptions import Assumption
from aurum_core.causal_reasoning.context import build_reasoning_context
from aurum_core.causal_reasoning.counterfactuals import (
    build_counterfactual,
    counterfactual_evaluation,
)
from aurum_core.causal_reasoning.engine import build_causal_engine
from aurum_core.causal_reasoning.entities import Cause, Effect, as_effect
from aurum_core.causal_reasoning.explanation import (
    Explanation,
    ExplanationTree,
    generate_explanation,
)
from aurum_core.causal_reasoning.impact import impact_analysis
from aurum_core.causal_reasoning.interventions import build_intervention
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.relations import (
    CausalRelation,
    Dependency,
    build_causal_relation,
    dependency_from_relation,
)
from aurum_core.causal_reasoning.session import (
    ReasoningSession,
    build_reasoning_session,
    build_single_session_source,
)
from aurum_core.causal_reasoning.store import build_causal_model_store
from aurum_core.causal_reasoning.trace import causal_trace_reconstruction

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")
ASM = Assumption(id="asm-1", description="d")


def _round_trip[T](value: T) -> T:
    result: T = pickle.loads(pickle.dumps(value))
    return result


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


# --- atomic vocabulary --------------------------------------------------------------------


def test_cause_round_trips() -> None:
    assert _round_trip(A) == A


def test_effect_round_trips() -> None:
    effect = as_effect(A)
    assert _round_trip(effect) == effect
    assert isinstance(_round_trip(effect), Effect)


def test_assumption_round_trips() -> None:
    assert _round_trip(ASM) == ASM


def test_causal_relation_round_trips() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    assert _round_trip(relation) == relation
    assert isinstance(_round_trip(relation), CausalRelation)


def test_dependency_round_trips() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    dependency = dependency_from_relation(relation)
    assert _round_trip(dependency) == dependency
    assert isinstance(_round_trip(dependency), Dependency)


# --- model ----------------------------------------------------------------------------------


def test_causal_model_round_trips() -> None:
    model = _model()
    restored = _round_trip(model)
    assert restored == model
    assert isinstance(restored, CausalModel)
    assert restored.entities == model.entities


def test_empty_causal_model_round_trips() -> None:
    model = build_causal_model()
    assert _round_trip(model) == model


# --- interventions / counterfactuals -------------------------------------------------------


def test_intervention_round_trips() -> None:
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="a"
    )
    assert _round_trip(intervention) == intervention


def test_counterfactual_round_trips() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    assert _round_trip(counterfactual) == counterfactual


def test_counterfactual_scenario_round_trips() -> None:
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    scenario = counterfactual_evaluation(_model(), counterfactual, "a")
    restored = _round_trip(scenario)
    assert restored == scenario
    assert restored.newly_unreachable_ids == scenario.newly_unreachable_ids


# --- propagation / influence / trace / impact -----------------------------------------------


def test_impact_analysis_round_trips() -> None:
    impact = impact_analysis(_model(), "a")
    restored = _round_trip(impact)
    assert restored == impact
    assert restored.affected_ids == impact.affected_ids


def test_causal_trace_round_trips() -> None:
    trace = causal_trace_reconstruction(_model(), "a", "c")
    assert trace is not None
    restored = _round_trip(trace)
    assert restored == trace


# --- explanations -----------------------------------------------------------------------------


def test_explanation_round_trips() -> None:
    explanation = generate_explanation(_model(), "c")
    restored = _round_trip(explanation)
    assert restored == explanation
    assert isinstance(restored, Explanation)
    assert restored.narrative == explanation.narrative


def test_explanation_tree_round_trips_with_nested_children() -> None:
    explanation = generate_explanation(_model(), "c")
    restored_tree = _round_trip(explanation.tree)
    assert restored_tree == explanation.tree
    assert isinstance(restored_tree, ExplanationTree)
    assert restored_tree.root.children == explanation.tree.root.children


# --- context / session ------------------------------------------------------------------------


def test_reasoning_context_round_trips() -> None:
    context = build_reasoning_context(
        id="ctx-1", description="d", active_assumption_ids=("asm-1",)
    )
    assert _round_trip(context) == context


def test_reasoning_session_round_trips() -> None:
    context = build_reasoning_context(id="ctx-1", description="d")
    session = build_reasoning_session(id="s1", model=_model(), context=context)
    restored = _round_trip(session)
    assert restored == session
    assert isinstance(restored, ReasoningSession)


def test_reasoning_session_with_intervention_history_round_trips() -> None:
    from aurum_core.causal_reasoning.session import apply_intervention_to_session

    context = build_reasoning_context(id="ctx-1", description="d")
    session = build_reasoning_session(id="s1", model=_model(), context=context)
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="c"
    )
    updated = apply_intervention_to_session(session, intervention)
    restored = _round_trip(updated)
    assert restored == updated
    assert restored.intervention_history == updated.intervention_history


# --- store / concrete Protocol implementations ------------------------------------------------


def test_causal_model_store_round_trips() -> None:
    store = build_causal_model_store(_model())
    restored = _round_trip(store)
    assert restored == store
    assert restored.current_model() == store.current_model()


def test_single_session_source_round_trips() -> None:
    context = build_reasoning_context(id="ctx-1", description="d")
    session = build_reasoning_session(id="s1", model=_model(), context=context)
    source = build_single_session_source(session)
    restored = _round_trip(source)
    assert restored == source
    assert restored.current_session() == source.current_session()


# --- round-tripped values are usable, not just equal ------------------------------------------


def test_round_tripped_model_can_still_be_reasoned_over() -> None:
    model = _model()
    restored_model = _round_trip(model)
    original_explanation = generate_explanation(model, "c")
    restored_explanation = generate_explanation(restored_model, "c")
    assert original_explanation == restored_explanation


def test_round_tripped_cause_is_usable_as_a_dict_key() -> None:
    restored = _round_trip(A)
    assert {restored: "value"}[A] == "value"


def test_round_tripped_session_still_works_via_engine() -> None:
    context = build_reasoning_context(id="ctx-1", description="d")
    session = build_reasoning_session(id="s1", model=_model(), context=context)
    restored_session = _round_trip(session)
    source = build_single_session_source(restored_session)
    engine = build_causal_engine(source)
    explanation = engine.explain("c")
    assert explanation.affected_entities == ("a", "b", "c")


def test_round_tripped_relation_and_dependency_are_distinguishable_types() -> None:
    relation = build_causal_relation(
        id="r1", cause=A, effect=as_effect(B), mechanism="m"
    )
    dependency = dependency_from_relation(relation)
    restored_relation = _round_trip(relation)
    restored_dependency = _round_trip(dependency)
    assert isinstance(restored_relation, CausalRelation)
    assert isinstance(restored_dependency, Dependency)
