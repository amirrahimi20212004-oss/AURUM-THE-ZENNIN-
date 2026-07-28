"""The three serialised renderers and the format registry (`docs/72`
§16-§19, ADR-0056): dispatch, byte-stable output, and the snapshot
rendering tests Milestone 54 requires."""

import json
from datetime import timedelta

import pytest

from aurum_core.operator.daily_briefing.document import (
    EMPTY_LIST_VALUE,
    build_briefing_document,
)
from aurum_core.operator.daily_briefing.model import BRIEFING_SECTION_TITLES
from aurum_core.operator.daily_briefing.render_json import (
    render_document_json,
    render_document_json_object,
    render_json,
    render_json_object,
)
from aurum_core.operator.daily_briefing.render_markdown import (
    render_document_markdown,
    render_markdown,
)
from aurum_core.operator.daily_briefing.render_text import (
    render_document_text,
    render_text,
)
from aurum_core.operator.daily_briefing.renderers import (
    BRIEFING_RENDER_TARGETS,
    KNOWN_BRIEFING_FORMATS,
    RENDERER_VERSION,
    UnknownBriefingFormatError,
    render,
    render_all,
)
from support.daily_briefing_fixtures import (
    NOW,
    make_briefing,
    make_briefing_inputs,
    make_daily_plan,
    make_daily_planning_facts,
    make_explanation,
)

_RENDERERS = [render_markdown, render_text, render_json]


# --- registry ----------------------------------------------------------------------


def test_known_formats_are_exactly_three() -> None:
    assert KNOWN_BRIEFING_FORMATS == ("markdown", "text", "json")


def test_render_targets_include_the_domain_model() -> None:
    """Milestone 54 names four targets; the Python domain model is the
    non-serialised one."""
    assert BRIEFING_RENDER_TARGETS == ("domain", "markdown", "text", "json")


def test_render_targets_has_exactly_four_entries() -> None:
    assert len(BRIEFING_RENDER_TARGETS) == 4


def test_renderer_version_is_set() -> None:
    assert RENDERER_VERSION


@pytest.mark.parametrize("fmt", KNOWN_BRIEFING_FORMATS)
def test_render_dispatches_every_known_format(fmt: str) -> None:
    assert render(make_briefing(), fmt=fmt)


@pytest.mark.parametrize(
    ("fmt", "renderer"),
    [("markdown", render_markdown), ("text", render_text), ("json", render_json)],
)
def test_render_matches_the_direct_renderer(fmt: str, renderer: object) -> None:
    briefing = make_briefing()
    assert render(briefing, fmt=fmt) == renderer(briefing)  # type: ignore[operator]


@pytest.mark.parametrize(
    "fmt", ["", "domain", "html", "MARKDOWN", "Text", "yaml", "csv", "pdf"]
)
def test_render_rejects_an_unknown_format(fmt: str) -> None:
    """Never silently defaulted -- including `"domain"`, which is a
    render target but not a string format."""
    with pytest.raises(UnknownBriefingFormatError):
        render(make_briefing(), fmt=fmt)


def test_unknown_format_error_names_the_known_formats() -> None:
    with pytest.raises(UnknownBriefingFormatError, match="markdown"):
        render(make_briefing(), fmt="html")


def test_unknown_format_error_is_a_value_error() -> None:
    assert issubclass(UnknownBriefingFormatError, ValueError)


def test_render_all_returns_every_known_format() -> None:
    assert tuple(render_all(make_briefing())) == KNOWN_BRIEFING_FORMATS


@pytest.mark.parametrize("fmt", KNOWN_BRIEFING_FORMATS)
def test_render_all_matches_render(fmt: str) -> None:
    briefing = make_briefing()
    assert render_all(briefing)[fmt] == render(briefing, fmt=fmt)


# --- output shape ------------------------------------------------------------------


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_returns_a_string(renderer: object) -> None:
    assert isinstance(renderer(make_briefing()), str)  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_output_ends_with_exactly_one_newline(renderer: object) -> None:
    rendered: str = renderer(make_briefing())  # type: ignore[operator]
    assert rendered.endswith("\n")
    assert not rendered.endswith("\n\n")


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_output_is_non_empty(renderer: object) -> None:
    assert len(renderer(make_briefing())) > 100  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_is_deterministic(renderer: object) -> None:
    """Byte-identical output for the same briefing -- the property the
    whole layer's reproducibility claim rests on."""
    briefing = make_briefing()
    assert renderer(briefing) == renderer(briefing)  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_is_deterministic_across_rebuilt_briefings(renderer: object) -> None:
    inputs = make_briefing_inputs()
    first = make_briefing(inputs=inputs)
    second = make_briefing(inputs=inputs)
    assert renderer(first) == renderer(second)  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_output_changes_with_the_briefing(renderer: object) -> None:
    left = make_briefing(
        inputs=make_briefing_inputs(plan=make_daily_plan(daily_plan_version_id="dpv-a"))
    )
    right = make_briefing(
        inputs=make_briefing_inputs(plan=make_daily_plan(daily_plan_version_id="dpv-b"))
    )
    assert renderer(left) != renderer(right)  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_handles_an_empty_plan(renderer: object) -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert renderer(briefing)  # type: ignore[operator]


@pytest.mark.parametrize(
    ("renderer", "document_renderer"),
    [
        (render_markdown, render_document_markdown),
        (render_text, render_document_text),
        (render_json, render_document_json),
    ],
)
def test_each_renderer_is_its_document_renderer_applied_to_the_ir(
    renderer: object, document_renderer: object
) -> None:
    """Each `render_*` is exactly its `render_document_*` applied to the
    IR -- no renderer reads the model directly."""
    briefing = make_briefing()
    document = build_briefing_document(briefing)
    assert renderer(briefing) == document_renderer(document)  # type: ignore[operator]


# --- Markdown ----------------------------------------------------------------------


def test_markdown_starts_with_the_title_heading() -> None:
    assert render_markdown(make_briefing()).startswith("# Daily Briefing")


def test_markdown_includes_the_audit_heading() -> None:
    assert "\n## Audit\n" in render_markdown(make_briefing())


@pytest.mark.parametrize("title", list(BRIEFING_SECTION_TITLES.values()))
def test_markdown_includes_section_heading(title: str) -> None:
    assert f"\n## {title}\n" in render_markdown(make_briefing())


def test_markdown_renders_fields_as_bold_bullets() -> None:
    assert "- **Renderer version**: " in render_markdown(make_briefing())


def test_markdown_renders_an_empty_list_placeholder() -> None:
    explanation = make_explanation(evidence_ids=())
    briefing = make_briefing(inputs=make_briefing_inputs(explanation=explanation))
    assert f"- {EMPTY_LIST_VALUE}" in render_markdown(briefing)


def test_markdown_uses_item_subheadings() -> None:
    assert "\n### " in render_markdown(make_briefing())


def test_markdown_has_no_trailing_whitespace_on_any_line() -> None:
    rendered = render_markdown(make_briefing())
    assert all(line == line.rstrip() for line in rendered.split("\n"))


# --- plain text --------------------------------------------------------------------


def test_text_starts_with_an_upper_case_title() -> None:
    assert render_text(make_briefing()).startswith("DAILY BRIEFING")


def test_text_underlines_the_title() -> None:
    lines = render_text(make_briefing()).split("\n")
    assert set(lines[1]) == {"="}
    assert len(lines[1]) == len(lines[0])


@pytest.mark.parametrize("title", list(BRIEFING_SECTION_TITLES.values()))
def test_text_includes_section_heading(title: str) -> None:
    assert f"\n{title.upper()}\n" in render_text(make_briefing())


def test_text_renders_fields_as_label_colon_value() -> None:
    assert "\nRenderer version: " in render_text(make_briefing())


def test_text_renders_items_in_brackets() -> None:
    assert "\n  [" in render_text(make_briefing())


def test_text_renders_an_empty_list_placeholder() -> None:
    explanation = make_explanation(evidence_ids=())
    briefing = make_briefing(inputs=make_briefing_inputs(explanation=explanation))
    assert f"- {EMPTY_LIST_VALUE}" in render_text(briefing)


def test_text_has_no_markdown_syntax() -> None:
    rendered = render_text(make_briefing())
    assert "**" not in rendered
    assert not any(line.startswith("#") for line in rendered.split("\n"))


def test_text_has_no_trailing_whitespace_on_any_line() -> None:
    rendered = render_text(make_briefing())
    assert all(line == line.rstrip() for line in rendered.split("\n"))


# --- JSON --------------------------------------------------------------------------


def test_json_is_parseable() -> None:
    assert json.loads(render_json(make_briefing()))


def test_json_object_matches_the_serialised_form() -> None:
    briefing = make_briefing()
    assert json.loads(render_json(briefing)) == render_json_object(briefing)


def test_json_document_object_matches_the_briefing_object() -> None:
    briefing = make_briefing()
    document = build_briefing_document(briefing)
    assert render_document_json_object(document) == render_json_object(briefing)


@pytest.mark.parametrize("key", ["title", "audit", "sections"])
def test_json_top_level_key(key: str) -> None:
    assert key in json.loads(render_json(make_briefing()))


@pytest.mark.parametrize("key", ["fields", "source_artefacts"])
def test_json_audit_key(key: str) -> None:
    assert key in json.loads(render_json(make_briefing()))["audit"]


@pytest.mark.parametrize("key", ["key", "title", "fields", "lists", "items"])
def test_json_section_key(key: str) -> None:
    sections = json.loads(render_json(make_briefing()))["sections"]
    assert all(key in section for section in sections)


def test_json_has_ten_sections() -> None:
    assert len(json.loads(render_json(make_briefing()))["sections"]) == 10


def test_json_preserves_section_order() -> None:
    document = build_briefing_document(make_briefing())
    parsed = json.loads(render_json(make_briefing()))
    assert [s["key"] for s in parsed["sections"]] == [s.key for s in document.sections]


def test_json_renders_an_empty_list_as_an_empty_array() -> None:
    """The one encoding difference between JSON and the text-shaped
    renderers -- never an information difference."""
    explanation = make_explanation(evidence_ids=())
    briefing = make_briefing(inputs=make_briefing_inputs(explanation=explanation))
    parsed = json.loads(render_json(briefing))
    section = next(s for s in parsed["sections"] if s["key"] == "explanation_summary")
    evidence = next(entry for entry in section["lists"] if entry["label"] == "Evidence")
    assert evidence["values"] == []


def test_json_does_not_sort_keys() -> None:
    """Key order comes from the IR's own hand-written order; sorting
    would destroy it."""
    parsed = json.loads(render_json(make_briefing()))
    section = parsed["sections"][0]
    labels = [f["label"] for f in section["fields"]]
    assert labels != sorted(labels)


def test_json_values_are_all_strings() -> None:
    parsed = json.loads(render_json(make_briefing()))
    for section in parsed["sections"]:
        assert all(isinstance(f["value"], str) for f in section["fields"])


def test_json_is_indented() -> None:
    assert "\n  " in render_json(make_briefing())


# --- audit metadata reaches every renderer -----------------------------------------


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_includes_the_briefing_id(renderer: object) -> None:
    briefing = make_briefing(briefing_id="brf-visible-in-output")
    assert "brf-visible-in-output" in renderer(briefing)  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_includes_the_plan_version_id(renderer: object) -> None:
    plan = make_daily_plan(daily_plan_version_id="dpv-visible")
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert "dpv-visible" in renderer(briefing)  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_includes_the_renderer_version(renderer: object) -> None:
    briefing = make_briefing(renderer_version="v-marker")
    assert "v-marker" in renderer(briefing)  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_includes_the_generation_timestamp(renderer: object) -> None:
    at = NOW + timedelta(days=1)
    briefing = make_briefing(generated_at=at)
    assert at.isoformat() in renderer(briefing)  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_includes_the_snapshot_id(renderer: object) -> None:
    assert "operator-snapshot:" in renderer(make_briefing())  # type: ignore[operator]


@pytest.mark.parametrize("renderer", _RENDERERS)
def test_renderer_includes_every_evidence_id(renderer: object) -> None:
    explanation = make_explanation(evidence_ids=("dpe-x", "dpe-y"))
    briefing = make_briefing(inputs=make_briefing_inputs(explanation=explanation))
    rendered: str = renderer(briefing)  # type: ignore[operator]
    assert "dpe-x" in rendered
    assert "dpe-y" in rendered
