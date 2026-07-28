"""Renderer-equivalence tests (`docs/72` §16, ADR-0056).

Milestone 54 requires that "all renderers must produce equivalent
information with deterministic ordering". These tests assert that
properly: each rendered artefact is **parsed back** into the canonical
`(section, item, kind, label, values)` form
(`support.daily_briefing_parsers`) and the three forms are compared to
one another and to the IR they all came from. Substring checks live in
`test_operator_daily_briefing_renderers.py`; equivalence is proved here.

The plans exercised below deliberately span the interesting shapes -- a
full plan, an empty plan, a two-opportunity plan, plans with macro
events, plans with no prior comparison, plans in every lifecycle state
-- because a renderer can only diverge on a branch that is actually
taken.
"""

from datetime import timedelta

import pytest

from aurum_core.operator.daily_briefing.document import (
    BriefingDocument,
    build_briefing_document,
)
from aurum_core.operator.daily_briefing.model import DailyBriefing
from aurum_core.operator.daily_briefing.render_json import render_json
from aurum_core.operator.daily_briefing.render_markdown import render_markdown
from aurum_core.operator.daily_briefing.render_text import render_text
from aurum_core.operator.daily_planning.comparison import WatchlistPriorityDelta
from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from support.daily_briefing_fixtures import (
    NOW,
    make_briefing,
    make_briefing_inputs,
    make_comparison,
    make_daily_plan,
    make_daily_planning_facts,
    make_explanation,
    make_macro_event,
)
from support.daily_briefing_parsers import (
    AUDIT_SECTION_KEY,
    FIELD_KIND,
    LIST_KIND,
    ParsedEntry,
    parse_json,
    parse_markdown,
    parse_text,
    section_key_for_title,
    section_key_for_upper_title,
)


def _document_entries(document: BriefingDocument) -> tuple[ParsedEntry, ...]:
    """The canonical form derived straight from the IR -- the reference
    every renderer is measured against."""
    entries: list[ParsedEntry] = []
    for field in document.audit_fields:
        entries.append(
            (AUDIT_SECTION_KEY, None, FIELD_KIND, field.label, (field.value,))
        )
    for item in document.audit_items:
        for field in item.fields:
            entries.append(
                (AUDIT_SECTION_KEY, item.title, FIELD_KIND, field.label, (field.value,))
            )
        for entry in item.lists:
            entries.append(
                (AUDIT_SECTION_KEY, item.title, LIST_KIND, entry.label, entry.values)
            )
    for section in document.sections:
        for field in section.fields:
            entries.append((section.key, None, FIELD_KIND, field.label, (field.value,)))
        for entry in section.lists:
            entries.append((section.key, None, LIST_KIND, entry.label, entry.values))
        for item in section.items:
            for field in item.fields:
                entries.append(
                    (section.key, item.title, FIELD_KIND, field.label, (field.value,))
                )
            for entry in item.lists:
                entries.append(
                    (section.key, item.title, LIST_KIND, entry.label, entry.values)
                )
    return tuple(entries)


# --- the briefing shapes every equivalence test is run against ---------------------


def _full() -> DailyBriefing:
    facts = make_daily_planning_facts(
        evidence=DailyPlanningEvidenceInput(
            macro_events=(
                make_macro_event(macro_event_id="m-1"),
                make_macro_event(
                    macro_event_id="m-2",
                    event_type="market_holiday",
                    importance="low",
                    scheduled_at=NOW + timedelta(hours=4),
                ),
                make_macro_event(
                    macro_event_id="m-3",
                    event_type="volatility_window",
                    importance="medium",
                    scheduled_at=NOW + timedelta(hours=8),
                    historical_context="prior context",
                    supporting_evidence="ev-1",
                ),
            ),
            opportunity_assets={"opp-1": "XAU/USD"},
            opportunity_directions={"opp-1": "long"},
            trigger_zones={"opp-1": "2380-2395"},
            market_data_freshness_minutes=12,
        )
    )
    return make_briefing(
        inputs=make_briefing_inputs(
            plan=make_daily_plan(facts=facts),
            operator_snapshot=facts.operator_snapshot,
        )
    )


def _empty() -> DailyBriefing:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    return make_briefing(
        inputs=make_briefing_inputs(
            plan=plan,
            comparison=make_comparison(
                added_opportunities=(),
                removed_opportunities=(),
                priority_changes=(),
                narrative="No differences detected relative to the previous plan.",
            ),
            explanation=make_explanation(evidence_ids=(), what_to_monitor_first=None),
        )
    )


def _two_opportunities() -> DailyBriefing:
    facts = make_daily_planning_facts(include_second_opportunity=True)
    return make_briefing(inputs=make_briefing_inputs(plan=make_daily_plan(facts=facts)))


def _no_prior_plan() -> DailyBriefing:
    return make_briefing(
        inputs=make_briefing_inputs(
            comparison=make_comparison(
                previous_daily_plan_version_id=None,
                removed_opportunities=(),
                priority_changes=(),
            )
        )
    )


def _many_priority_changes() -> DailyBriefing:
    changes = tuple(
        WatchlistPriorityDelta(
            opportunity_id=f"opp-{index}",
            previous_priority_level="medium",
            previous_priority_rank=index + 4,
            new_priority_level="critical",
            new_priority_rank=index + 1,
        )
        for index in range(4)
    )
    return make_briefing(
        inputs=make_briefing_inputs(
            comparison=make_comparison(priority_changes=changes)
        )
    )


def _rejected_validation() -> DailyBriefing:
    facts = make_daily_planning_facts(validation_outcome="rejected")
    return make_briefing(inputs=make_briefing_inputs(plan=make_daily_plan(facts=facts)))


def _no_ranking() -> DailyBriefing:
    facts = make_daily_planning_facts(include_ranking=False, include_validation=False)
    return make_briefing(inputs=make_briefing_inputs(plan=make_daily_plan(facts=facts)))


def _archived() -> DailyBriefing:
    return make_briefing(
        inputs=make_briefing_inputs(plan=make_daily_plan(status="archived"))
    )


_BRIEFING_SHAPES = {
    "full": _full,
    "empty": _empty,
    "two_opportunities": _two_opportunities,
    "no_prior_plan": _no_prior_plan,
    "many_priority_changes": _many_priority_changes,
    "rejected_validation": _rejected_validation,
    "no_ranking": _no_ranking,
    "archived": _archived,
}

_SHAPE_NAMES = list(_BRIEFING_SHAPES)


# --- equivalence -------------------------------------------------------------------


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_markdown_and_text_carry_identical_information(shape: str) -> None:
    briefing = _BRIEFING_SHAPES[shape]()
    assert parse_markdown(render_markdown(briefing)) == parse_text(
        render_text(briefing)
    )


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_markdown_and_json_carry_identical_information(shape: str) -> None:
    briefing = _BRIEFING_SHAPES[shape]()
    assert parse_markdown(render_markdown(briefing)) == parse_json(
        render_json(briefing)
    )


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_text_and_json_carry_identical_information(shape: str) -> None:
    briefing = _BRIEFING_SHAPES[shape]()
    assert parse_text(render_text(briefing)) == parse_json(render_json(briefing))


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_every_renderer_matches_the_document_ir(shape: str) -> None:
    """The strongest form: not merely that the renderers agree with each
    other, but that all three agree with the single IR they were derived
    from -- so a field silently dropped by all three would still fail."""
    briefing = _BRIEFING_SHAPES[shape]()
    expected = _document_entries(build_briefing_document(briefing))
    assert parse_markdown(render_markdown(briefing)) == expected
    assert parse_text(render_text(briefing)) == expected
    assert parse_json(render_json(briefing)) == expected


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_renderers_agree_on_entry_count(shape: str) -> None:
    briefing = _BRIEFING_SHAPES[shape]()
    counts = {
        len(parse_markdown(render_markdown(briefing))),
        len(parse_text(render_text(briefing))),
        len(parse_json(render_json(briefing))),
    }
    assert len(counts) == 1


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_renderers_agree_on_section_order(shape: str) -> None:
    """Deterministic *ordering*, not merely deterministic content."""
    briefing = _BRIEFING_SHAPES[shape]()

    def sections(entries: tuple[ParsedEntry, ...]) -> list[str]:
        ordered: list[str] = []
        for section, *_ in entries:
            if not ordered or ordered[-1] != section:
                ordered.append(section)
        return ordered

    markdown = sections(parse_markdown(render_markdown(briefing)))
    text = sections(parse_text(render_text(briefing)))
    json_form = sections(parse_json(render_json(briefing)))
    assert markdown == text == json_form


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_renderers_agree_on_label_order_within_each_section(shape: str) -> None:
    briefing = _BRIEFING_SHAPES[shape]()
    markdown = [
        (s, i, label) for s, i, _, label, _ in parse_markdown(render_markdown(briefing))
    ]
    text = [(s, i, label) for s, i, _, label, _ in parse_text(render_text(briefing))]
    assert markdown == text


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_every_section_appears_in_every_renderer(shape: str) -> None:
    briefing = _BRIEFING_SHAPES[shape]()
    expected_sections = {s.key for s in build_briefing_document(briefing).sections}
    expected_sections.add(AUDIT_SECTION_KEY)
    for parsed in (
        parse_markdown(render_markdown(briefing)),
        parse_text(render_text(briefing)),
        parse_json(render_json(briefing)),
    ):
        assert {section for section, *_ in parsed} == expected_sections


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_no_renderer_drops_a_value(shape: str) -> None:
    briefing = _BRIEFING_SHAPES[shape]()
    expected = {
        (section, label, values)
        for section, _, _, label, values in _document_entries(
            build_briefing_document(briefing)
        )
    }
    for parsed in (
        parse_markdown(render_markdown(briefing)),
        parse_text(render_text(briefing)),
        parse_json(render_json(briefing)),
    ):
        assert {
            (section, label, values) for section, _, _, label, values in parsed
        } == expected


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_renderers_are_stable_across_repeated_renders(shape: str) -> None:
    briefing = _BRIEFING_SHAPES[shape]()
    assert render_markdown(briefing) == render_markdown(briefing)
    assert render_text(briefing) == render_text(briefing)
    assert render_json(briefing) == render_json(briefing)


# --- parser sanity -----------------------------------------------------------------


def test_section_key_for_title_round_trips_every_section() -> None:
    document = build_briefing_document(make_briefing())
    for section in document.sections:
        assert section_key_for_title(section.title) == section.key


def test_section_key_for_upper_title_round_trips_every_section() -> None:
    document = build_briefing_document(make_briefing())
    for section in document.sections:
        assert section_key_for_upper_title(section.title.upper()) == section.key


def test_section_key_for_title_rejects_an_unknown_heading() -> None:
    with pytest.raises(KeyError):
        section_key_for_title("Invented Section")


def test_parsers_recover_the_audit_section() -> None:
    briefing = make_briefing()
    for parsed in (
        parse_markdown(render_markdown(briefing)),
        parse_text(render_text(briefing)),
        parse_json(render_json(briefing)),
    ):
        assert any(section == AUDIT_SECTION_KEY for section, *_ in parsed)


def test_parsers_normalise_an_empty_list_identically() -> None:
    """Markdown/text emit a placeholder, JSON an empty array; both read
    back as an empty tuple."""
    explanation = make_explanation(evidence_ids=())
    briefing = make_briefing(inputs=make_briefing_inputs(explanation=explanation))

    def evidence(entries: tuple[ParsedEntry, ...]) -> tuple[str, ...]:
        return next(
            values
            for section, _, kind, label, values in entries
            if section == "explanation_summary"
            and kind == LIST_KIND
            and label == "Evidence"
        )

    assert (
        evidence(parse_markdown(render_markdown(briefing)))
        == evidence(parse_text(render_text(briefing)))
        == evidence(parse_json(render_json(briefing)))
        == ()
    )


@pytest.mark.parametrize("shape", _SHAPE_NAMES)
def test_parsed_entries_are_never_empty(shape: str) -> None:
    briefing = _BRIEFING_SHAPES[shape]()
    assert parse_markdown(render_markdown(briefing))
    assert parse_text(render_text(briefing))
    assert parse_json(render_json(briefing))
