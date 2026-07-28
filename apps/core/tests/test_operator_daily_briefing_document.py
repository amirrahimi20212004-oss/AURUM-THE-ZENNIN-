"""The renderer-neutral document IR (`docs/72` §16, ADR-0056) -- value
formatting, section/field/list/item structure, and the deterministic
ordering every renderer inherits from it."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.operator.daily_briefing.document import (
    EMPTY_LIST_VALUE,
    EMPTY_VALUE,
    FALSE_VALUE,
    TRUE_VALUE,
    BriefingDocument,
    BriefingDocumentSection,
    BriefingField,
    BriefingItem,
    BriefingList,
    _format_value,
    build_briefing_document,
)
from aurum_core.operator.daily_briefing.model import (
    BRIEFING_SECTION_KEYS,
    BRIEFING_SECTION_TITLES,
)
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

D = Decimal


def _document(**kwargs: object) -> BriefingDocument:
    return build_briefing_document(make_briefing(**kwargs))  # type: ignore[arg-type]


def _section(document: BriefingDocument, key: str) -> BriefingDocumentSection:
    return next(s for s in document.sections if s.key == key)


# --- _format_value -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, EMPTY_VALUE),
        ("", EMPTY_VALUE),
        ("   ", EMPTY_VALUE),
        ("plain", "plain"),
        (True, TRUE_VALUE),
        (False, FALSE_VALUE),
        (0, "0"),
        (1, "1"),
        (-3, "-3"),
        (D("0.7"), "0.7"),
        (D("0"), "0"),
        (D("1.000"), "1.000"),
        (date(2026, 7, 28), "2026-07-28"),
    ],
)
def test_format_value(value: object, expected: str) -> None:
    assert _format_value(value) == expected


def test_format_value_formats_datetime_as_isoformat() -> None:
    at = datetime(2026, 7, 28, 9, 30, tzinfo=UTC)
    assert _format_value(at) == at.isoformat()


def test_format_value_checks_bool_before_int() -> None:
    """`bool` is an `int` subclass -- the order of the isinstance chain
    matters, and a regression here would render `True` as `1`."""
    assert _format_value(True) == TRUE_VALUE
    assert _format_value(1) == "1"


def test_format_value_never_uses_float_for_decimal() -> None:
    assert _format_value(D("0.1")) == "0.1"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("a\nb", "a b"),
        ("a\n\nb", "a b"),
        ("a\tb", "a b"),
        ("  a  b  ", "a b"),
        ("a\r\nb", "a b"),
    ],
)
def test_format_value_collapses_to_a_single_line(value: str, expected: str) -> None:
    """Single-line values are what keep the text-shaped renderers
    parseable."""
    assert _format_value(value) == expected


@pytest.mark.parametrize(
    "value",
    ["a\nb", "multi\nline\nvalue", "trailing\n", "\nleading"],
)
def test_format_value_output_contains_no_newline(value: str) -> None:
    assert "\n" not in _format_value(value)


# --- document shape ----------------------------------------------------------------


def test_document_has_exactly_ten_sections() -> None:
    assert len(_document().sections) == 10


def test_document_sections_follow_the_canonical_order() -> None:
    assert tuple(s.key for s in _document().sections) == BRIEFING_SECTION_KEYS


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_document_section_uses_its_canonical_title(section_key: str) -> None:
    assert (
        _section(_document(), section_key).title == BRIEFING_SECTION_TITLES[section_key]
    )


def test_document_title_names_the_plan_date() -> None:
    document = _document()
    assert make_daily_plan().daily_plan_version.plan_date.isoformat() in document.title


def test_document_title_is_prefixed() -> None:
    assert _document().title.startswith("Daily Briefing")


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_every_section_is_present_even_when_empty(section_key: str) -> None:
    """All ten headings appear for an empty plan too -- an operator
    comparing two briefings finds the same structure in both."""
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    document = build_briefing_document(
        make_briefing(inputs=make_briefing_inputs(plan=plan))
    )
    assert any(s.key == section_key for s in document.sections)


def test_document_is_deterministic() -> None:
    inputs = make_briefing_inputs()
    briefing = make_briefing(inputs=inputs)
    assert build_briefing_document(briefing) == build_briefing_document(briefing)


# --- audit block -------------------------------------------------------------------


@pytest.mark.parametrize(
    "label",
    [
        "Briefing id",
        "Daily plan version id",
        "Operator snapshot id",
        "Generated at",
        "Renderer version",
        "Parameters version",
        "Plan date",
        "Plan status",
        "Plan version",
        "Source artefacts",
    ],
)
def test_audit_fields_include_label(label: str) -> None:
    assert label in {f.label for f in _document().audit_fields}


def test_audit_fields_have_exactly_ten_entries() -> None:
    assert len(_document().audit_fields) == 10


def test_audit_source_artefact_count_matches_the_items() -> None:
    document = _document()
    count_field = next(
        f for f in document.audit_fields if f.label == "Source artefacts"
    )
    assert count_field.value == str(len(document.audit_items))


@pytest.mark.parametrize("label", ["Kind", "Identifier", "Description"])
def test_audit_item_carries_label(label: str) -> None:
    assert label in {f.label for f in _document().audit_items[0].fields}


def test_audit_items_preserve_artefact_order() -> None:
    briefing = make_briefing()
    document = build_briefing_document(briefing)
    assert tuple(i.key for i in document.audit_items) == tuple(
        a.identifier for a in briefing.audit.source_artefacts
    )


# --- executive summary section -----------------------------------------------------


@pytest.mark.parametrize(
    "label",
    [
        "Headline",
        "Market outlook",
        "Overall readiness",
        "Today's focus",
        "Expected volatility",
        "Portfolio readiness",
        "Research confidence",
        "Validation confidence",
    ],
)
def test_executive_summary_section_field(label: str) -> None:
    section = _section(_document(), "executive_summary")
    assert label in {f.label for f in section.fields}


@pytest.mark.parametrize("label", ["Highest-priority opportunities", "Primary risks"])
def test_executive_summary_section_list(label: str) -> None:
    section = _section(_document(), "executive_summary")
    assert label in {entry.label for entry in section.lists}


# --- market overview section -------------------------------------------------------


@pytest.mark.parametrize(
    "label",
    [
        "Market outlook",
        "Expected volatility",
        "Market readiness",
        "Latest regime context",
        "Market data freshness (minutes)",
        "High-importance macro events",
    ],
)
def test_market_overview_section_field(label: str) -> None:
    section = _section(_document(), "market_overview")
    assert label in {f.label for f in section.fields}


def test_market_overview_section_has_five_scenario_items() -> None:
    assert len(_section(_document(), "market_overview").items) == 5


@pytest.mark.parametrize(
    "scenario_type",
    [
        "base_case",
        "bullish_extension",
        "bearish_reversal",
        "high_volatility",
        "low_liquidity",
    ],
)
def test_market_overview_scenario_item_key(scenario_type: str) -> None:
    section = _section(_document(), "market_overview")
    assert scenario_type in {item.key for item in section.items}


def test_market_overview_snapshot_fields_render_as_empty_without_a_snapshot() -> None:
    section = _section(_document(), "market_overview")
    readiness = next(f for f in section.fields if f.label == "Market readiness")
    assert readiness.value == EMPTY_VALUE


# --- watchlist section -------------------------------------------------------------


@pytest.mark.parametrize(
    "label", ["Total", "Critical", "High", "Medium", "Low", "Watch"]
)
def test_watchlist_section_count_field(label: str) -> None:
    section = _section(_document(), "watchlist")
    assert label in {f.label for f in section.fields}


@pytest.mark.parametrize(
    "label",
    [
        "Asset",
        "Direction",
        "Priority rank",
        "Priority level",
        "Readiness",
        "Risk status",
        "Time sensitivity",
        "Edge",
        "Trigger zone",
        "Research confidence",
        "Validation confidence",
        "Activation conditions",
        "Invalidation conditions",
    ],
)
def test_watchlist_item_field(label: str) -> None:
    section = _section(_document(), "watchlist")
    assert label in {f.label for f in section.items[0].fields}


def test_watchlist_item_title_leads_with_the_rank() -> None:
    section = _section(_document(), "watchlist")
    assert section.items[0].title.startswith("#")


def test_watchlist_item_count_matches_the_briefing() -> None:
    briefing = make_briefing()
    section = _section(build_briefing_document(briefing), "watchlist")
    assert len(section.items) == briefing.watchlist.total_count


def test_watchlist_section_has_no_items_for_an_empty_plan() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    document = build_briefing_document(
        make_briefing(inputs=make_briefing_inputs(plan=plan))
    )
    assert _section(document, "watchlist").items == ()


# --- macro agenda section ----------------------------------------------------------


@pytest.mark.parametrize(
    "label",
    ["Total events", "High importance", "Volatility windows", "Market holidays"],
)
def test_macro_agenda_section_field(label: str) -> None:
    section = _section(_document(), "macro_agenda")
    assert label in {f.label for f in section.fields}


def _macro_document(count: int = 2) -> BriefingDocument:
    events = tuple(
        make_macro_event(
            macro_event_id=f"m-{index}", scheduled_at=NOW + timedelta(hours=index)
        )
        for index in range(count)
    )
    facts = make_daily_planning_facts(
        evidence=DailyPlanningEvidenceInput(macro_events=events)
    )
    return build_briefing_document(
        make_briefing(inputs=make_briefing_inputs(plan=make_daily_plan(facts=facts)))
    )


@pytest.mark.parametrize(
    "label",
    [
        "Event id",
        "Event type",
        "Scheduled at",
        "Importance",
        "Expected impact",
        "Historical context",
        "Supporting evidence",
    ],
)
def test_macro_item_field(label: str) -> None:
    section = _section(_macro_document(), "macro_agenda")
    assert label in {f.label for f in section.items[0].fields}


def test_macro_item_carries_relevant_assets_as_a_list() -> None:
    section = _section(_macro_document(), "macro_agenda")
    assert "Relevant assets" in {entry.label for entry in section.items[0].lists}


@pytest.mark.parametrize("count", [1, 2, 4])
def test_macro_agenda_item_count(count: int) -> None:
    assert len(_section(_macro_document(count), "macro_agenda").items) == count


def test_macro_agenda_items_are_chronological() -> None:
    section = _section(_macro_document(3), "macro_agenda")
    assert tuple(item.key for item in section.items) == ("m-0", "m-1", "m-2")


# --- risk / portfolio / checklist sections -----------------------------------------


@pytest.mark.parametrize(
    "label",
    [
        "Review exists",
        "Outcome",
        "Overall governance score",
        "Violations",
        "Critical violations",
        "Volatility expectations",
    ],
)
def test_risk_outlook_section_field(label: str) -> None:
    section = _section(_document(), "risk_outlook")
    assert label in {f.label for f in section.fields}


@pytest.mark.parametrize(
    "label",
    [
        "Asset concentration violations",
        "Sector concentration violations",
        "Correlation violations",
        "Outstanding constraints",
    ],
)
def test_risk_outlook_section_list(label: str) -> None:
    section = _section(_document(), "risk_outlook")
    assert label in {entry.label for entry in section.lists}


@pytest.mark.parametrize(
    "label",
    [
        "Allocation set exists",
        "Allocation set status",
        "Opportunities considered",
        "Opportunities allocated",
        "Cash reserve weight",
        "Allocations",
    ],
)
def test_portfolio_summary_section_field(label: str) -> None:
    section = _section(_document(), "portfolio_summary")
    assert label in {f.label for f in section.fields}


@pytest.mark.parametrize(
    "label",
    [
        "Markets to monitor",
        "Key price levels",
        "Expected trigger zones",
        "Upcoming macro events",
        "Portfolio constraints",
        "Risk reminders",
        "Evidence requiring confirmation",
    ],
)
def test_operator_checklist_section_list(label: str) -> None:
    section = _section(_document(), "operator_checklist")
    assert label in {entry.label for entry in section.lists}


def test_operator_checklist_section_has_no_scalar_fields() -> None:
    """The checklist is seven lists and nothing else -- an operator's
    checklist should not be interleaved with scalars."""
    assert _section(_document(), "operator_checklist").fields == ()


# --- explanation / changes sections ------------------------------------------------


@pytest.mark.parametrize(
    "label",
    [
        "Why",
        "Why not",
        "What changed from yesterday",
        "What evidence changed",
        "What to monitor first",
        "What would invalidate",
        "Evidence count",
    ],
)
def test_explanation_summary_section_field(label: str) -> None:
    section = _section(_document(), "explanation_summary")
    assert label in {f.label for f in section.fields}


def test_explanation_summary_section_lists_evidence() -> None:
    section = _section(_document(), "explanation_summary")
    evidence = next(entry for entry in section.lists if entry.label == "Evidence")
    assert evidence.values == ("dpe-1", "dpe-2", "dpe-3")


@pytest.mark.parametrize(
    "label",
    [
        "Previous plan version",
        "Narrative",
        "Research confidence changed",
        "Validation confidence changed",
        "Readiness changed",
        "Portfolio readiness changed",
        "Macro outlook changed",
    ],
)
def test_changes_section_field(label: str) -> None:
    section = _section(_document(), "changes")
    assert label in {f.label for f in section.fields}


@pytest.mark.parametrize("label", ["Added opportunities", "Removed opportunities"])
def test_changes_section_list(label: str) -> None:
    section = _section(_document(), "changes")
    assert label in {entry.label for entry in section.lists}


@pytest.mark.parametrize(
    "label", ["Previous level", "Previous rank", "New level", "New rank"]
)
def test_changes_item_field(label: str) -> None:
    section = _section(_document(), "changes")
    assert label in {f.label for f in section.items[0].fields}


def test_changes_previous_plan_renders_as_empty_when_absent() -> None:
    comparison = make_comparison(previous_daily_plan_version_id=None)
    document = build_briefing_document(
        make_briefing(inputs=make_briefing_inputs(comparison=comparison))
    )
    section = _section(document, "changes")
    field = next(f for f in section.fields if f.label == "Previous plan version")
    assert field.value == EMPTY_VALUE


@pytest.mark.parametrize(
    ("flag", "expected"), [(True, TRUE_VALUE), (False, FALSE_VALUE)]
)
def test_changes_booleans_render_as_words(flag: bool, expected: str) -> None:
    comparison = make_comparison(readiness_changed=flag)
    document = build_briefing_document(
        make_briefing(inputs=make_briefing_inputs(comparison=comparison))
    )
    section = _section(document, "changes")
    field = next(f for f in section.fields if f.label == "Readiness changed")
    assert field.value == expected


def test_changes_empty_evidence_list_is_empty_not_placeholder() -> None:
    """The IR carries a genuinely empty tuple -- `EMPTY_LIST_VALUE` is a
    renderer concern, never baked into the model."""
    explanation = make_explanation(evidence_ids=())
    document = build_briefing_document(
        make_briefing(inputs=make_briefing_inputs(explanation=explanation))
    )
    section = _section(document, "explanation_summary")
    evidence = next(entry for entry in section.lists if entry.label == "Evidence")
    assert evidence.values == ()
    assert EMPTY_LIST_VALUE not in evidence.values


# --- IR dataclasses ----------------------------------------------------------------


def test_briefing_field_is_frozen() -> None:
    field = BriefingField(label="a", value="b")
    with pytest.raises(AttributeError):
        field.value = "c"  # type: ignore[misc]


def test_briefing_list_is_frozen() -> None:
    entry = BriefingList(label="a", values=("b",))
    with pytest.raises(AttributeError):
        entry.values = ()  # type: ignore[misc]


def test_briefing_item_defaults_to_no_fields_or_lists() -> None:
    item = BriefingItem(key="k", title="t")
    assert item.fields == ()
    assert item.lists == ()


def test_briefing_document_section_defaults_are_empty() -> None:
    section = BriefingDocumentSection(key="k", title="t")
    assert (section.fields, section.lists, section.items) == ((), (), ())


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_section_values_are_all_strings(section_key: str) -> None:
    """Every value reaching a renderer is already a formatted string --
    no renderer ever formats a `Decimal`/`datetime` itself."""
    section = _section(_document(), section_key)
    for field in section.fields:
        assert isinstance(field.value, str)
    for entry in section.lists:
        assert all(isinstance(value, str) for value in entry.values)
    for item in section.items:
        assert all(isinstance(f.value, str) for f in item.fields)


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_section_values_are_single_line(section_key: str) -> None:
    section = _section(_document(), section_key)
    for field in section.fields:
        assert "\n" not in field.value
    for entry in section.lists:
        assert all("\n" not in value for value in entry.values)


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_section_field_labels_never_contain_the_field_separator(
    section_key: str,
) -> None:
    """`": "` inside a label would make the plain-text grammar
    ambiguous -- the parse-back tests depend on this holding."""
    section = _section(_document(), section_key)
    assert all(": " not in f.label for f in section.fields)
    assert all(": " not in entry.label for entry in section.lists)
    for item in section.items:
        assert all(": " not in f.label for f in item.fields)
        assert all(": " not in entry.label for entry in item.lists)


def test_audit_field_labels_never_contain_the_field_separator() -> None:
    assert all(": " not in f.label for f in _document().audit_fields)
