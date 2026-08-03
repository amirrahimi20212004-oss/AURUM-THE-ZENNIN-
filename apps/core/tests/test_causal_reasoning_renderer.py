"""`ExplanationRenderer`/`PlainTextExplanationRenderer` (`docs/80` §22,
ADR-0064)."""

import pytest

from aurum_core.causal_reasoning.assumptions import Assumption
from aurum_core.causal_reasoning.entities import Cause, as_effect
from aurum_core.causal_reasoning.explanation import generate_explanation
from aurum_core.causal_reasoning.interventions import build_intervention
from aurum_core.causal_reasoning.model import CausalModel, build_causal_model
from aurum_core.causal_reasoning.relations import build_causal_relation
from aurum_core.causal_reasoning.renderer import (
    PlainTextExplanationRenderer,
    build_plain_text_renderer,
)

A = Cause(id="a", label="A")
B = Cause(id="b", label="B")
ASM = Assumption(id="asm-1", description="the mechanism holds")


def _model() -> CausalModel:
    relation = build_causal_relation(
        id="r_ab",
        cause=A,
        effect=as_effect(B),
        mechanism="m",
        assumption_ids=("asm-1",),
    )
    return build_causal_model(
        entities=(A, B), relations=(relation,), assumptions=(ASM,)
    )


def test_render_includes_the_narrative() -> None:
    renderer = build_plain_text_renderer()
    explanation = generate_explanation(_model(), "b")
    rendered = renderer.render(explanation)
    assert explanation.narrative in rendered


def test_render_includes_the_reasoning_trace_header() -> None:
    renderer = build_plain_text_renderer()
    explanation = generate_explanation(_model(), "b")
    rendered = renderer.render(explanation)
    assert "Reasoning trace:" in rendered


def test_render_includes_every_reasoning_trace_line() -> None:
    renderer = build_plain_text_renderer()
    explanation = generate_explanation(_model(), "b")
    rendered = renderer.render(explanation)
    for line in explanation.reasoning_trace:
        assert line in rendered


def test_render_includes_supporting_assumptions() -> None:
    renderer = build_plain_text_renderer()
    explanation = generate_explanation(_model(), "b")
    rendered = renderer.render(explanation)
    assert "Supporting assumptions:" in rendered
    assert "the mechanism holds" in rendered


def test_render_omits_supporting_assumptions_section_when_empty() -> None:
    renderer = build_plain_text_renderer()
    model = build_causal_model(entities=(A,))
    explanation = generate_explanation(model, "a")
    rendered = renderer.render(explanation)
    assert "Supporting assumptions:" not in rendered


def test_render_includes_the_causal_chain() -> None:
    renderer = build_plain_text_renderer()
    explanation = generate_explanation(_model(), "b")
    rendered = renderer.render(explanation)
    assert "Causal chain:" in rendered
    assert "A -> B (m)" in rendered


def test_render_omits_causal_chain_section_when_empty() -> None:
    renderer = build_plain_text_renderer()
    model = build_causal_model(entities=(A,))
    explanation = generate_explanation(model, "a")
    rendered = renderer.render(explanation)
    assert "Causal chain:" not in rendered


def test_render_includes_intervention_history_when_present() -> None:
    renderer = build_plain_text_renderer()
    intervention = build_intervention(
        id="i1", kind="remove_entity", description="removed x", target_id="x"
    )
    explanation = generate_explanation(
        _model(), "b", intervention_history=(intervention,)
    )
    rendered = renderer.render(explanation)
    assert "Intervention history:" in rendered
    assert "removed x" in rendered


def test_render_omits_intervention_history_section_when_empty() -> None:
    renderer = build_plain_text_renderer()
    explanation = generate_explanation(_model(), "b")
    rendered = renderer.render(explanation)
    assert "Intervention history:" not in rendered


def test_render_includes_affected_entities() -> None:
    renderer = build_plain_text_renderer()
    explanation = generate_explanation(_model(), "b")
    rendered = renderer.render(explanation)
    assert "Affected entities: a, b" in rendered


def test_render_is_deterministic() -> None:
    renderer = build_plain_text_renderer()
    explanation = generate_explanation(_model(), "b")
    assert renderer.render(explanation) == renderer.render(explanation)


def test_render_returns_a_string() -> None:
    renderer = build_plain_text_renderer()
    explanation = generate_explanation(_model(), "b")
    assert isinstance(renderer.render(explanation), str)


def test_renderer_is_a_plain_text_explanation_renderer_instance() -> None:
    renderer = build_plain_text_renderer()
    assert isinstance(renderer, PlainTextExplanationRenderer)


def test_renderer_satisfies_the_explanation_renderer_protocol_shape() -> None:
    renderer = build_plain_text_renderer()
    assert hasattr(renderer, "render")
    assert callable(renderer.render)


def test_renderer_is_frozen() -> None:
    """`PlainTextExplanationRenderer` has no dataclass fields at all,
    so `render` (an existing class-level method, not a slot) is not
    one of `__slots__`'s own names -- frozen's generated `__setattr__`
    still refuses the assignment, but the interaction with `slots=True`
    surfaces it as `TypeError` here rather than the usual
    `FrozenInstanceError`/`AttributeError`."""
    renderer = build_plain_text_renderer()
    with pytest.raises(TypeError):
        renderer.render = None  # type: ignore[assignment]
