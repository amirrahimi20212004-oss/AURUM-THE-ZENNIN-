"""Protocol conformance (`docs/80` §21-23, ADR-0064) -- "depend only on
Protocol interfaces wherever practical" (the milestone's own words).
`test_causal_reasoning_boundaries.py` proves this *statically*
(no reasoning module even mentions `CausalModelStore`/`SingleSessionSource`
by name); this file proves it *dynamically*: `CausalEngine` and every
core algorithm produce correct results against independent `CausalStore`
/`ReasoningSource`/`ExplanationRenderer` implementations that share no
code with this package's own concrete types at all.
"""

from collections.abc import Callable
from dataclasses import dataclass

from aurum_core.causal_reasoning.context import build_reasoning_context
from aurum_core.causal_reasoning.engine import build_causal_engine
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.explanation import Explanation, generate_explanation
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.relations import build_causal_relation
from aurum_core.causal_reasoning.renderer import ExplanationRenderer
from aurum_core.causal_reasoning.session import (
    ReasoningSession,
    build_reasoning_session,
)
from aurum_core.causal_reasoning.store import CausalModelStore, CausalStore

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
C = Cause(id="c", label="C")


def _model() -> CausalModel:
    r_ab = build_causal_relation(id="r_ab", cause=A, effect=as_effect(B), mechanism="m")
    r_bc = build_causal_relation(id="r_bc", cause=B, effect=as_effect(C), mechanism="m")
    return build_causal_model(entities=(A, B, C), relations=(r_ab, r_bc))


# --- an independent CausalStore implementation ----------------------------------------------


@dataclass(frozen=True, slots=True)
class _CallableCausalStore:
    """No shared base with `CausalModelStore`, no dataclass field named
    `model` -- a plain lambda-backed shape, proving `CausalStore` is
    satisfied by pure duck typing."""

    supplier: Callable[[], CausalModel]

    def current_model(self) -> CausalModel:
        return self.supplier()


def test_fake_store_is_not_a_causal_model_store() -> None:
    fake: CausalStore = _CallableCausalStore(supplier=_model)
    assert not isinstance(fake, CausalModelStore)


def test_fake_store_satisfies_the_causal_store_protocol_shape() -> None:
    fake: CausalStore = _CallableCausalStore(supplier=_model)
    assert isinstance(fake.current_model(), CausalModel)


def test_fake_store_current_model_matches_the_real_model() -> None:
    fake = _CallableCausalStore(supplier=_model)
    assert fake.current_model() == _model()


# --- an independent ReasoningSource implementation --------------------------------------------


class _FixedReasoningSource:
    """No dataclass, no shared base with `SingleSessionSource` at all
    -- pure duck typing, the minimal case."""

    def __init__(self, session: ReasoningSession) -> None:
        self._session = session

    def current_session(self) -> ReasoningSession:
        return self._session


def _fake_session() -> ReasoningSession:
    context = build_reasoning_context(id="ctx-1", description="d")
    return build_reasoning_session(id="s1", model=_model(), context=context)


def test_causal_engine_accepts_a_non_single_session_source() -> None:
    source = _FixedReasoningSource(_fake_session())
    engine = build_causal_engine(source)
    explanation = engine.explain("c")
    assert explanation.affected_entities == ("a", "b", "c")


def test_causal_engine_against_the_fake_source_matches_the_real_one() -> None:
    from aurum_core.causal_reasoning.session import build_single_session_source

    fake_source = _FixedReasoningSource(_fake_session())
    real_source = build_single_session_source(_fake_session())
    fake_engine = build_causal_engine(fake_source)
    real_engine = build_causal_engine(real_source)
    assert fake_engine.explain("c") == real_engine.explain("c")


def test_causal_engine_trace_works_against_the_fake_source() -> None:
    source = _FixedReasoningSource(_fake_session())
    engine = build_causal_engine(source)
    trace = engine.trace("a", "c")
    assert trace is not None


# --- an independent ExplanationRenderer implementation -----------------------------------------


@dataclass(frozen=True, slots=True)
class _NarrativeOnlyRenderer:
    """Deliberately shaped nothing like `PlainTextExplanationRenderer`
    -- renders only the narrative, none of the other fields."""

    def render(self, explanation: Explanation) -> str:
        return explanation.narrative


def test_fake_renderer_satisfies_the_explanation_renderer_protocol_shape() -> None:
    renderer: ExplanationRenderer = _NarrativeOnlyRenderer()
    explanation = generate_explanation(_model(), "c")
    rendered = renderer.render(explanation)
    assert isinstance(rendered, str)
    assert rendered == explanation.narrative


def test_two_different_renderer_implementations_produce_different_output_for_the_same_explanation() -> (
    None
):
    from aurum_core.causal_reasoning.renderer import build_plain_text_renderer

    explanation = generate_explanation(_model(), "c")
    narrative_only = _NarrativeOnlyRenderer().render(explanation)
    full_text = build_plain_text_renderer().render(explanation)
    assert narrative_only != full_text
    assert narrative_only in full_text
