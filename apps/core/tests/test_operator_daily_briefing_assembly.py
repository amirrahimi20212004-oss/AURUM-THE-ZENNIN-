"""`build_daily_briefing` -- the pure assembly entry point (`docs/72`
§4, ADR-0056): section wiring, plan identity, snapshot optionality, and
the `require_utc` contract inherited from the planning layer."""

from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from aurum_core.operator.daily_briefing.briefing import (
    BriefingInputs,
    build_daily_briefing,
)
from aurum_core.operator.daily_briefing.model import (
    BRIEFING_SECTION_KEYS,
    BRIEFING_SECTION_TITLES,
    DailyBriefing,
)
from aurum_core.operator.daily_briefing.renderers import RENDERER_VERSION
from aurum_core.operator.daily_briefing.sections import (
    build_briefing_change_summary,
    build_briefing_executive_summary,
    build_briefing_explanation_summary,
    build_briefing_macro_agenda,
    build_briefing_operator_checklist,
    build_briefing_portfolio_summary,
    build_briefing_priority_opportunities,
    build_briefing_risk_outlook,
    build_briefing_watchlist,
)
from support.daily_briefing_fixtures import (
    NOW,
    make_briefing,
    make_briefing_inputs,
    make_comparison,
    make_daily_plan,
    make_daily_planning_facts,
    make_explanation,
)

D = Decimal


# --- section wiring ----------------------------------------------------------------


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_briefing_carries_every_section(section_key: str) -> None:
    assert hasattr(make_briefing(), section_key)


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_briefing_section_is_never_none(section_key: str) -> None:
    assert getattr(make_briefing(), section_key) is not None


def test_briefing_section_keys_has_exactly_ten_entries() -> None:
    """The ten outputs Milestone 54's own instruction names."""
    assert len(BRIEFING_SECTION_KEYS) == 10


def test_briefing_section_keys_are_unique() -> None:
    assert len(set(BRIEFING_SECTION_KEYS)) == len(BRIEFING_SECTION_KEYS)


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_every_section_key_has_a_title(section_key: str) -> None:
    assert BRIEFING_SECTION_TITLES[section_key]


def test_section_titles_has_no_extra_entries() -> None:
    assert set(BRIEFING_SECTION_TITLES) == set(BRIEFING_SECTION_KEYS)


def test_section_titles_are_unique() -> None:
    assert len(set(BRIEFING_SECTION_TITLES.values())) == len(BRIEFING_SECTION_TITLES)


@pytest.mark.parametrize(
    ("section_key", "builder"),
    [
        ("executive_summary", build_briefing_executive_summary),
        ("priority_opportunities", build_briefing_priority_opportunities),
        ("watchlist", build_briefing_watchlist),
        ("macro_agenda", build_briefing_macro_agenda),
        ("risk_outlook", build_briefing_risk_outlook),
        ("portfolio_summary", build_briefing_portfolio_summary),
        ("operator_checklist", build_briefing_operator_checklist),
    ],
)
def test_briefing_section_equals_its_own_builder_output(
    section_key: str, builder: object
) -> None:
    """Assembly wires each section to the builder that owns it -- no
    second, divergent computation path."""
    plan = make_daily_plan()
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert getattr(briefing, section_key) == builder(plan)  # type: ignore[operator]


def test_explanation_section_equals_its_own_builder_output() -> None:
    explanation = make_explanation()
    briefing = make_briefing(inputs=make_briefing_inputs(explanation=explanation))
    assert briefing.explanation_summary == build_briefing_explanation_summary(
        explanation
    )


def test_changes_section_equals_its_own_builder_output() -> None:
    comparison = make_comparison()
    briefing = make_briefing(inputs=make_briefing_inputs(comparison=comparison))
    assert briefing.changes == build_briefing_change_summary(comparison)


# --- plan identity -----------------------------------------------------------------


def test_briefing_copies_the_plan_date() -> None:
    plan = make_daily_plan()
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert briefing.plan_date == plan.daily_plan_version.plan_date


@pytest.mark.parametrize(
    "status", ["draft", "generated", "published", "superseded", "archived"]
)
def test_briefing_copies_the_plan_status(status: str) -> None:
    """Every lifecycle state the planning layer can be in is reported
    verbatim -- the briefing never filters on status, and never refuses
    to render a plan."""
    plan = make_daily_plan(status=status)
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert briefing.plan_status == status


@pytest.mark.parametrize("version", [1, 2, 17, 400])
def test_briefing_copies_the_plan_version(version: int) -> None:
    plan = make_daily_plan(version=version)
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert briefing.plan_version == version


# --- generated_at contract ---------------------------------------------------------


def test_build_daily_briefing_rejects_a_naive_generated_at() -> None:
    with pytest.raises(ValueError, match="generated_at"):
        build_daily_briefing(
            make_briefing_inputs(),
            generated_at=datetime(2026, 7, 28, 9, 0, 0),
            renderer_version=RENDERER_VERSION,
        )


def test_build_daily_briefing_accepts_an_aware_generated_at() -> None:
    assert isinstance(make_briefing(generated_at=NOW), DailyBriefing)


@pytest.mark.parametrize("offset_hours", [-48, -1, 0, 1, 48])
def test_build_daily_briefing_accepts_any_aware_instant(offset_hours: int) -> None:
    at = NOW + timedelta(hours=offset_hours)
    assert make_briefing(generated_at=at).audit.generated_at == at


# --- snapshot optionality ----------------------------------------------------------


def test_briefing_builds_without_a_snapshot() -> None:
    briefing = make_briefing(inputs=make_briefing_inputs(operator_snapshot=None))
    assert briefing.market_overview.market_readiness_level is None


def test_briefing_builds_with_a_snapshot() -> None:
    facts = make_daily_planning_facts()
    briefing = make_briefing(
        inputs=make_briefing_inputs(
            plan=make_daily_plan(facts=facts),
            operator_snapshot=facts.operator_snapshot,
        )
    )
    assert briefing.market_overview.market_readiness_level is not None


def test_snapshot_only_affects_the_market_overview() -> None:
    """The snapshot enriches exactly one section -- it never changes any
    value the plan already decided."""
    facts = make_daily_planning_facts()
    plan = make_daily_plan(facts=facts)
    without = make_briefing(inputs=make_briefing_inputs(plan=plan))
    with_snapshot = make_briefing(
        inputs=make_briefing_inputs(
            plan=plan, operator_snapshot=facts.operator_snapshot
        )
    )
    for section_key in BRIEFING_SECTION_KEYS:
        if section_key == "market_overview":
            continue
        assert getattr(without, section_key) == getattr(with_snapshot, section_key)


def test_briefing_inputs_defaults_the_snapshot_to_none() -> None:
    inputs = BriefingInputs(
        plan=make_daily_plan(),
        comparison=make_comparison(),
        explanation=make_explanation(),
    )
    assert inputs.operator_snapshot is None


def test_briefing_inputs_is_frozen() -> None:
    inputs = make_briefing_inputs()
    with pytest.raises(AttributeError):
        inputs.plan = make_daily_plan()  # type: ignore[misc]


# --- determinism -------------------------------------------------------------------


def test_build_daily_briefing_is_deterministic() -> None:
    inputs = make_briefing_inputs()
    assert build_daily_briefing(
        inputs, generated_at=NOW, renderer_version="v1"
    ) == build_daily_briefing(inputs, generated_at=NOW, renderer_version="v1")


def test_build_daily_briefing_never_mutates_its_inputs() -> None:
    inputs = make_briefing_inputs()
    before = (inputs.plan, inputs.comparison, inputs.explanation)
    build_daily_briefing(inputs, generated_at=NOW, renderer_version="v1")
    assert (inputs.plan, inputs.comparison, inputs.explanation) == before


def test_daily_briefing_is_frozen() -> None:
    briefing = make_briefing()
    with pytest.raises(AttributeError):
        briefing.plan_version = 99  # type: ignore[misc]


def test_briefing_renderer_version_is_recorded_from_the_argument() -> None:
    assert make_briefing(renderer_version="v7").audit.renderer_version == "v7"


def test_briefing_uses_the_registry_renderer_version_by_default() -> None:
    assert make_briefing().audit.renderer_version == RENDERER_VERSION


# --- empty-plan handling -----------------------------------------------------------


@pytest.mark.parametrize("section_key", BRIEFING_SECTION_KEYS)
def test_every_section_survives_an_empty_plan(section_key: str) -> None:
    """An operator with nothing on the watchlist still gets all ten
    sections -- never a partial briefing."""
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert getattr(briefing, section_key) is not None


def test_empty_plan_has_an_empty_watchlist() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert briefing.watchlist.total_count == 0


def test_empty_plan_still_carries_five_scenarios() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert len(briefing.market_overview.scenarios) == 5


def test_empty_plan_still_carries_audit_metadata() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert briefing.audit.briefing_id


# --- multi-opportunity plans -------------------------------------------------------


def test_briefing_handles_a_two_opportunity_plan() -> None:
    facts = make_daily_planning_facts(include_second_opportunity=True)
    plan = make_daily_plan(facts=facts)
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert briefing.watchlist.total_count == plan.watchlist.total_count


def test_two_opportunity_plan_lists_both_in_the_audit() -> None:
    facts = make_daily_planning_facts(include_second_opportunity=True)
    plan = make_daily_plan(facts=facts)
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    entries = [
        a for a in briefing.audit.source_artefacts if a.kind == "watchlist_entry"
    ]
    assert len(entries) == plan.watchlist.total_count


@pytest.mark.parametrize(
    ("validation_outcome", "decision_status"),
    [
        ("validated", "published"),
        ("validated", "draft"),
        ("conditionally_validated", "published"),
        ("rejected", "published"),
    ],
)
def test_briefing_builds_across_upstream_states(
    validation_outcome: str, decision_status: str
) -> None:
    facts = make_daily_planning_facts(
        validation_outcome=validation_outcome, decision_status=decision_status
    )
    plan = make_daily_plan(facts=facts)
    briefing = make_briefing(inputs=make_briefing_inputs(plan=plan))
    assert briefing.watchlist.total_count == plan.watchlist.total_count
    assert briefing.executive_summary.overall_readiness == (
        plan.executive_summary.overall_readiness
    )
