"""`ReasoningSession`/`ReasoningSource`/`SingleSessionSource`
(`docs/80` §18, ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.context import (
    ReasoningContext,
    build_reasoning_context,
)
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.interventions import build_intervention
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.relations import build_causal_relation
from aurum_core.causal_reasoning.session import (
    InvalidReasoningSessionError,
    ReasoningSession,
    SingleSessionSource,
    apply_intervention_to_session,
    build_reasoning_session,
    build_single_session_source,
    explain_in_session,
)

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")


def _model() -> CausalModel:
    relation = build_causal_relation(
        id="r_ab", cause=A, effect=as_effect(B), mechanism="m"
    )
    return build_causal_model(entities=(A, B), relations=(relation,))


def _context() -> ReasoningContext:
    return build_reasoning_context(id="ctx-1", description="default")


# --- ReasoningSession construction ----------------------------------------------------------


def test_build_reasoning_session_starts_with_empty_history() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    assert session.intervention_history == ()


def test_build_reasoning_session_carries_the_model_and_context() -> None:
    model = _model()
    context = _context()
    session = build_reasoning_session(id="s1", model=model, context=context)
    assert session.model == model
    assert session.context == context


def test_session_rejects_empty_id() -> None:
    with pytest.raises(InvalidReasoningSessionError):
        ReasoningSession(id="", model=_model(), context=_context())


def test_session_is_frozen() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    with pytest.raises(AttributeError):
        session.id = "z"  # type: ignore[misc]


def test_session_equality_is_structural() -> None:
    model = _model()
    context = _context()
    first = build_reasoning_session(id="s1", model=model, context=context)
    second = build_reasoning_session(id="s1", model=model, context=context)
    assert first == second


# --- apply_intervention_to_session -----------------------------------------------------------


def test_apply_intervention_to_session_updates_the_model() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="b"
    )
    updated = apply_intervention_to_session(session, intervention)
    assert not updated.model.has_entity("b")


def test_apply_intervention_to_session_appends_to_history() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="b"
    )
    updated = apply_intervention_to_session(session, intervention)
    assert updated.intervention_history == (intervention,)


def test_apply_intervention_to_session_does_not_mutate_the_original() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="b"
    )
    apply_intervention_to_session(session, intervention)
    assert session.model.has_entity("b")
    assert session.intervention_history == ()


def test_apply_intervention_to_session_preserves_id_and_context() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="d", target_id="b"
    )
    updated = apply_intervention_to_session(session, intervention)
    assert updated.id == "s1"
    assert updated.context == session.context


def test_multiple_interventions_accumulate_in_order() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    i1 = build_intervention(
        id="i1", kind="add_entity", description="d", new_entity=Cause(id="c", label="C")
    )
    i2 = build_intervention(
        id="i2", kind="remove_entity", description="d", target_id="c"
    )
    after_first = apply_intervention_to_session(session, i1)
    after_second = apply_intervention_to_session(after_first, i2)
    assert after_second.intervention_history == (i1, i2)


# --- explain_in_session -----------------------------------------------------------------------


def test_explain_in_session_produces_an_explanation() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    explanation = explain_in_session(session, "b")
    assert explanation.affected_entities == ("a", "b")


def test_explain_in_session_carries_intervention_history() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    intervention = build_intervention(
        id="i1", kind="add_entity", description="d", new_entity=Cause(id="c", label="C")
    )
    updated = apply_intervention_to_session(session, intervention)
    explanation = explain_in_session(updated, "b")
    assert explanation.intervention_history == (intervention,)


def test_explain_in_session_against_a_fresh_session_has_no_intervention_history() -> (
    None
):
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    explanation = explain_in_session(session, "b")
    assert explanation.intervention_history == ()


# --- ReasoningSource / SingleSessionSource ----------------------------------------------------


def test_single_session_source_current_session_returns_the_wrapped_session() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    source = build_single_session_source(session)
    assert source.current_session() == session


def test_single_session_source_with_session_returns_a_new_source() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    other_session = build_reasoning_session(id="s2", model=_model(), context=_context())
    source = build_single_session_source(session)
    updated_source = source.with_session(other_session)
    assert updated_source.current_session() == other_session


def test_single_session_source_with_session_does_not_mutate_the_original() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    other_session = build_reasoning_session(id="s2", model=_model(), context=_context())
    source = build_single_session_source(session)
    source.with_session(other_session)
    assert source.current_session() == session


def test_single_session_source_is_frozen() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    source = build_single_session_source(session)
    with pytest.raises(AttributeError):
        source.session = session  # type: ignore[misc]


def test_single_session_source_is_a_single_session_source_instance() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    source = build_single_session_source(session)
    assert isinstance(source, SingleSessionSource)


def test_single_session_source_satisfies_the_reasoning_source_protocol_shape() -> None:
    session = build_reasoning_session(id="s1", model=_model(), context=_context())
    source = build_single_session_source(session)
    assert hasattr(source, "current_session")
    assert callable(source.current_session)
