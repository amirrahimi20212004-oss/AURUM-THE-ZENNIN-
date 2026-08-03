"""`CausalEngine` (`docs/80` §23, ADR-0064) -- the top-level façade."""

import pytest

from aurum_core.causal_reasoning.assumptions import Assumption
from aurum_core.causal_reasoning.context import build_reasoning_context
from aurum_core.causal_reasoning.counterfactuals import build_counterfactual
from aurum_core.causal_reasoning.engine import CausalEngine, build_causal_engine
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.interventions import build_intervention
from aurum_core.causal_reasoning.model import build_causal_model
from aurum_core.causal_reasoning.relations import build_causal_relation
from aurum_core.causal_reasoning.session import (
    build_reasoning_session,
    build_single_session_source,
)

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")
ASM = Assumption(id="asm-1", description="d")


def _engine() -> CausalEngine:
    r_ab = build_causal_relation(
        id="r_ab",
        cause=A,
        effect=as_effect(B),
        mechanism="m",
        assumption_ids=("asm-1",),
    )
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    model = build_causal_model(
        entities=(A, B, C), relations=(r_ab, r_bc), assumptions=(ASM,)
    )
    context = build_reasoning_context(
        id="ctx-1", description="d", active_assumption_ids=("asm-1",)
    )
    session = build_reasoning_session(id="s1", model=model, context=context)
    source = build_single_session_source(session)
    return build_causal_engine(source)


def test_engine_explain_returns_a_full_explanation() -> None:
    engine = _engine()
    explanation = engine.explain("c")
    assert explanation.affected_entities == ("a", "b", "c")


def test_engine_trace_finds_the_path() -> None:
    engine = _engine()
    trace = engine.trace("a", "c")
    assert trace is not None
    assert trace.source_id == "a"
    assert trace.target_id == "c"


def test_engine_trace_returns_none_when_unreachable() -> None:
    engine = _engine()
    assert engine.trace("c", "a") is None


def test_engine_impact_returns_the_full_forward_impact() -> None:
    engine = _engine()
    impact = engine.impact("a")
    assert impact.affected_ids == ("b", "c")


def test_engine_apply_returns_a_new_session_with_the_intervention_applied() -> None:
    engine = _engine()
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="c"
    )
    new_session = engine.apply(intervention)
    assert not new_session.model.has_entity("c")
    assert new_session.intervention_history == (intervention,)


def test_engine_apply_does_not_mutate_the_sources_current_session() -> None:
    engine = _engine()
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="c"
    )
    engine.apply(intervention)
    assert engine.source.current_session().model.has_entity("c")


def test_engine_evaluate_counterfactual_reports_structural_consequences() -> None:
    engine = _engine()
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    scenario = engine.evaluate_counterfactual(counterfactual, "a")
    assert scenario.newly_unreachable_ids == ("c",)


def test_engine_evaluate_counterfactual_does_not_mutate_the_current_session() -> None:
    engine = _engine()
    counterfactual = build_counterfactual(
        id="cf1", kind="remove_relation", description="d", target_id="r_bc"
    )
    engine.evaluate_counterfactual(counterfactual, "a")
    assert engine.source.current_session().model.has_relation("r_bc")


def test_engine_validate_assumptions_valid_when_active() -> None:
    engine = _engine()
    result = engine.validate_assumptions()
    assert result.valid


def test_engine_validate_assumptions_invalid_when_context_deactivates_it() -> None:
    model = build_causal_model(
        entities=(A, B),
        relations=(
            build_causal_relation(
                id="r_ab",
                cause=A,
                effect=as_effect(B),
                mechanism="m",
                assumption_ids=("asm-1",),
            ),
        ),
        assumptions=(ASM,),
    )
    context = build_reasoning_context(
        id="ctx-1", description="d", active_assumption_ids=()
    )
    session = build_reasoning_session(id="s1", model=model, context=context)
    engine = build_causal_engine(build_single_session_source(session))
    result = engine.validate_assumptions()
    assert not result.valid


def test_engine_is_a_causal_engine_instance() -> None:
    assert isinstance(_engine(), CausalEngine)


def test_engine_is_frozen() -> None:
    engine = _engine()
    with pytest.raises(AttributeError):
        engine.source = None  # type: ignore[misc, assignment]


def test_engine_depends_only_on_the_source_field() -> None:
    """`docs/80` §23. `source` is the only field -- proves the
    "depend only on Protocol interfaces wherever practical"
    instruction is honoured structurally, not just by convention."""
    field_names = {f.name for f in CausalEngine.__dataclass_fields__.values()}
    assert field_names == {"source"}


def test_full_workflow_apply_then_explain_via_updated_source() -> None:
    """Threading an updated session forward through a fresh source is
    the caller's own responsibility -- exercised end to end here."""
    engine = _engine()
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="c"
    )
    new_session = engine.apply(intervention)
    new_source = build_single_session_source(new_session)
    new_engine = build_causal_engine(new_source)
    explanation = new_engine.explain("b")
    assert explanation.affected_entities == ("a", "b")
