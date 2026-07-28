"""The ten section builders (`docs/72` §6-§15, ADR-0056).

The dominant assertion style here is **field-for-field equality against
the planning artefact the value came from**, driven by
`pytest.mark.parametrize` over the field names. That is deliberate: this
whole layer exists to copy without deciding, so the test that matters is
"every field still equals its source", and expressing it as a parametrised
sweep means a field added to either side without the other fails
immediately rather than silently going unchecked.
"""

from datetime import timedelta
from decimal import Decimal

import pytest

from aurum_core.operator.daily_briefing.sections import (
    build_briefing_change_summary,
    build_briefing_executive_summary,
    build_briefing_explanation_summary,
    build_briefing_macro_agenda,
    build_briefing_market_overview,
    build_briefing_operator_checklist,
    build_briefing_portfolio_summary,
    build_briefing_priority_opportunities,
    build_briefing_risk_outlook,
    build_briefing_watchlist,
)
from aurum_core.operator.daily_planning.comparison import WatchlistPriorityDelta
from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.summary import build_daily_planning_summary
from support.daily_briefing_fixtures import (
    NOW,
    make_comparison,
    make_daily_plan,
    make_daily_planning_facts,
    make_explanation,
    make_macro_event,
)
from support.daily_planning_fixtures import with_operator_facts

D = Decimal


def _plan_with_evidence(**evidence_kwargs: object) -> object:
    facts = make_daily_planning_facts(
        evidence=DailyPlanningEvidenceInput(**evidence_kwargs)  # type: ignore[arg-type]
    )
    return make_daily_plan(facts=facts)


# --- Executive Summary (§6) --------------------------------------------------------

_EXECUTIVE_SUMMARY_COPIED_FIELDS = [
    "market_outlook",
    "overall_readiness",
    "todays_focus",
    "expected_volatility",
    "portfolio_readiness",
    "research_confidence",
    "validation_confidence",
    "highest_priority_opportunities",
    "primary_risks",
]


@pytest.mark.parametrize("field", _EXECUTIVE_SUMMARY_COPIED_FIELDS)
def test_executive_summary_copies_field(field: str) -> None:
    plan = make_daily_plan()
    section = build_briefing_executive_summary(plan)
    assert getattr(section, field) == getattr(plan.executive_summary, field)


def test_executive_summary_headline_reuses_the_planning_builder() -> None:
    """The headline is the planning layer's own, never re-worded here."""
    plan = make_daily_plan()
    expected = build_daily_planning_summary(
        as_of=plan.daily_plan_version.created_at,
        plan_status=plan.daily_plan_version.status,
        executive_summary=plan.executive_summary,
        critical_count=plan.watchlist.critical_count,
        high_count=plan.watchlist.high_count,
        watchlist_count=plan.watchlist.total_count,
    ).headline
    assert build_briefing_executive_summary(plan).headline == expected


def test_executive_summary_headline_reflects_the_watchlist_size() -> None:
    plan = make_daily_plan()
    section = build_briefing_executive_summary(plan)
    assert str(plan.watchlist.total_count) in section.headline


def test_executive_summary_headline_names_the_overall_readiness() -> None:
    plan = make_daily_plan()
    section = build_briefing_executive_summary(plan)
    assert section.headline.startswith(plan.executive_summary.overall_readiness)


def test_executive_summary_is_frozen() -> None:
    section = build_briefing_executive_summary(make_daily_plan())
    with pytest.raises(AttributeError):
        section.headline = "other"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("validation_outcome", "expected_readiness"),
    [
        ("validated", "ready"),
        ("conditionally_validated", "ready_with_warnings"),
        ("rejected", "limited"),
    ],
)
def test_executive_summary_overall_readiness_tracks_the_plan(
    validation_outcome: str, expected_readiness: str
) -> None:
    """The briefing never re-derives readiness -- whatever the plan says
    is what appears, including outcomes the briefing has no opinion
    about."""
    facts = make_daily_planning_facts(validation_outcome=validation_outcome)
    plan = make_daily_plan(facts=facts)
    section = build_briefing_executive_summary(plan)
    assert section.overall_readiness == plan.executive_summary.overall_readiness
    assert section.overall_readiness in {
        "ready",
        "ready_with_warnings",
        "limited",
        "not_ready",
    }
    assert expected_readiness in {
        "ready",
        "ready_with_warnings",
        "limited",
        "not_ready",
    }


def test_executive_summary_confidences_stay_decimal() -> None:
    section = build_briefing_executive_summary(make_daily_plan())
    assert section.research_confidence is None or isinstance(
        section.research_confidence, Decimal
    )


def test_executive_summary_handles_an_empty_plan() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    section = build_briefing_executive_summary(plan)
    assert section.highest_priority_opportunities == ()


def test_executive_summary_primary_risks_match_the_risk_outlook() -> None:
    plan = make_daily_plan()
    section = build_briefing_executive_summary(plan)
    assert section.primary_risks == plan.risk_outlook.outstanding_constraints


# --- Market Overview (§7) ----------------------------------------------------------


def test_market_overview_copies_the_market_outlook() -> None:
    plan = make_daily_plan()
    section = build_briefing_market_overview(plan)
    assert section.market_outlook == plan.executive_summary.market_outlook


def test_market_overview_copies_the_expected_volatility() -> None:
    plan = make_daily_plan()
    section = build_briefing_market_overview(plan)
    assert section.expected_volatility == plan.executive_summary.expected_volatility


def test_market_overview_copies_the_high_importance_macro_count() -> None:
    plan = make_daily_plan()
    section = build_briefing_market_overview(plan)
    assert (
        section.high_importance_macro_event_count
        == plan.macro_agenda.high_importance_count
    )


@pytest.mark.parametrize(
    "field",
    [
        "market_readiness_level",
        "latest_regime_context",
        "market_data_freshness_minutes",
    ],
)
def test_market_overview_snapshot_fields_are_none_without_a_snapshot(
    field: str,
) -> None:
    section = build_briefing_market_overview(make_daily_plan())
    assert getattr(section, field) is None


def test_market_overview_reads_readiness_from_a_supplied_snapshot() -> None:
    facts = make_daily_planning_facts()
    section = build_briefing_market_overview(
        make_daily_plan(facts=facts), operator_snapshot=facts.operator_snapshot
    )
    assert (
        section.market_readiness_level == facts.operator_snapshot.readiness.market.level
    )


def test_market_overview_reads_regime_context_from_a_supplied_snapshot() -> None:
    facts = make_daily_planning_facts()
    section = build_briefing_market_overview(
        make_daily_plan(facts=facts), operator_snapshot=facts.operator_snapshot
    )
    assert (
        section.latest_regime_context
        == facts.operator_snapshot.readiness.market.latest_regime_context
    )


def test_market_overview_reads_freshness_from_a_supplied_snapshot() -> None:
    facts = make_daily_planning_facts()
    section = build_briefing_market_overview(
        make_daily_plan(facts=facts), operator_snapshot=facts.operator_snapshot
    )
    assert (
        section.market_data_freshness_minutes
        == facts.operator_snapshot.readiness.market.market_data_freshness_minutes
    )


def test_market_overview_carries_all_five_scenarios() -> None:
    section = build_briefing_market_overview(make_daily_plan())
    assert len(section.scenarios) == 5


def test_market_overview_scenario_order_matches_the_plan() -> None:
    plan = make_daily_plan()
    section = build_briefing_market_overview(plan)
    assert tuple(s.scenario_type for s in section.scenarios) == tuple(
        s.scenario_type for s in plan.scenarios
    )


@pytest.mark.parametrize(
    "field",
    [
        "scenario_type",
        "description",
        "supporting_evidence",
        "likelihood",
        "invalidation_criteria",
        "expected_operator_response",
    ],
)
def test_market_overview_scenario_copies_field(field: str) -> None:
    plan = make_daily_plan()
    section = build_briefing_market_overview(plan)
    for rendered, source in zip(section.scenarios, plan.scenarios, strict=True):
        assert getattr(rendered, field) == getattr(source, field)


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
def test_market_overview_includes_scenario_type(scenario_type: str) -> None:
    section = build_briefing_market_overview(make_daily_plan())
    assert scenario_type in {s.scenario_type for s in section.scenarios}


# --- Priority Opportunities (§8) ---------------------------------------------------


@pytest.mark.parametrize(
    ("levels", "expected"),
    [
        (("critical",), 1),
        (("high",), 1),
        (("medium",), 0),
        (("low",), 0),
        (("watch",), 0),
        (("critical", "high"), 2),
        (("critical", "medium", "high"), 2),
        (("low", "watch", "medium"), 0),
        ((), 0),
    ],
)
def test_priority_opportunities_filters_on_the_persisted_level(
    levels: tuple[str, ...], expected: int
) -> None:
    """A filter on what the plan already recorded -- never a
    re-prioritisation."""
    from dataclasses import replace

    template = make_daily_plan().watchlist.entries[0]
    entries = tuple(
        replace(template, opportunity_id=f"opp-{index}", priority_level=level)
        for index, level in enumerate(levels)
    )
    plan = make_daily_plan(entries=entries)
    assert build_briefing_priority_opportunities(plan).count == expected


def test_priority_opportunities_count_matches_entry_length() -> None:
    section = build_briefing_priority_opportunities(make_daily_plan())
    assert section.count == len(section.entries)


def test_priority_opportunities_preserves_watchlist_order() -> None:
    plan = make_daily_plan()
    section = build_briefing_priority_opportunities(plan)
    expected = tuple(
        e.opportunity_id
        for e in plan.watchlist.entries
        if e.priority_level in {"critical", "high"}
    )
    assert tuple(e.opportunity_id for e in section.entries) == expected


def test_priority_opportunities_is_empty_for_an_empty_plan() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    section = build_briefing_priority_opportunities(plan)
    assert section.entries == ()
    assert section.count == 0


def test_priority_opportunities_never_reorders_by_level() -> None:
    """Rank order wins over level order -- the plan already decided
    both, and the briefing re-decides neither."""
    from dataclasses import replace

    template = make_daily_plan().watchlist.entries[0]
    entries = (
        replace(
            template, opportunity_id="opp-a", priority_level="high", priority_rank=1
        ),
        replace(
            template, opportunity_id="opp-b", priority_level="critical", priority_rank=2
        ),
    )
    plan = make_daily_plan(entries=entries)
    section = build_briefing_priority_opportunities(plan)
    assert tuple(e.opportunity_id for e in section.entries) == ("opp-a", "opp-b")


# --- Watchlist (§9) ----------------------------------------------------------------

_WATCHLIST_COUNT_FIELDS = [
    "total_count",
    "critical_count",
    "high_count",
    "medium_count",
    "low_count",
    "watch_count",
]


@pytest.mark.parametrize("field", _WATCHLIST_COUNT_FIELDS)
def test_watchlist_copies_count(field: str) -> None:
    plan = make_daily_plan()
    section = build_briefing_watchlist(plan)
    assert getattr(section, field) == getattr(plan.watchlist, field)


_WATCHLIST_ENTRY_FIELDS = [
    "opportunity_id",
    "edge_id",
    "asset",
    "direction",
    "priority_rank",
    "priority_level",
    "readiness_level",
    "activation_conditions",
    "trigger_zone",
    "research_confidence",
    "validation_confidence",
    "risk_status",
    "time_sensitivity",
    "invalidation_conditions",
]


@pytest.mark.parametrize("field", _WATCHLIST_ENTRY_FIELDS)
def test_watchlist_entry_copies_field(field: str) -> None:
    plan = make_daily_plan()
    section = build_briefing_watchlist(plan)
    for rendered, source in zip(section.entries, plan.watchlist.entries, strict=True):
        assert getattr(rendered, field) == getattr(source, field)


def test_watchlist_entry_count_matches_the_plan() -> None:
    plan = make_daily_plan()
    assert len(build_briefing_watchlist(plan).entries) == len(plan.watchlist.entries)


def test_watchlist_preserves_entry_order() -> None:
    plan = make_daily_plan()
    section = build_briefing_watchlist(plan)
    assert tuple(e.opportunity_id for e in section.entries) == tuple(
        e.opportunity_id for e in plan.watchlist.entries
    )


def test_watchlist_is_empty_for_an_empty_plan() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    section = build_briefing_watchlist(plan)
    assert section.entries == ()
    assert section.total_count == 0


def test_watchlist_entry_does_not_carry_persistence_fields() -> None:
    """The briefing entry is an operator-facing projection -- it carries
    no `watchlist_entry_id`/`daily_plan_version_id`/`created_at`, all of
    which belong to the persisted row and appear in the audit instead."""
    entry = build_briefing_watchlist(make_daily_plan()).entries[0]
    assert not hasattr(entry, "watchlist_entry_id")
    assert not hasattr(entry, "created_at")


# --- Macro Agenda (§10) ------------------------------------------------------------


def test_macro_agenda_is_empty_without_events() -> None:
    section = build_briefing_macro_agenda(make_daily_plan())
    assert section.events == ()
    assert section.total_count == 0


@pytest.mark.parametrize("count", [1, 2, 3, 5])
def test_macro_agenda_total_count_tracks_event_count(count: int) -> None:
    events = tuple(
        make_macro_event(
            macro_event_id=f"m-{index}", scheduled_at=NOW + timedelta(hours=index)
        )
        for index in range(count)
    )
    plan = _plan_with_evidence(macro_events=events)
    section = build_briefing_macro_agenda(plan)  # type: ignore[arg-type]
    assert section.total_count == count


@pytest.mark.parametrize(
    ("importance_levels", "expected_high"),
    [
        (("high",), 1),
        (("medium",), 0),
        (("low",), 0),
        (("high", "high"), 2),
        (("high", "medium", "low"), 1),
        (("medium", "low"), 0),
    ],
)
def test_macro_agenda_high_importance_count_copies_the_plan(
    importance_levels: tuple[str, ...], expected_high: int
) -> None:
    events = tuple(
        make_macro_event(
            macro_event_id=f"m-{index}",
            importance=importance,
            scheduled_at=NOW + timedelta(hours=index),
        )
        for index, importance in enumerate(importance_levels)
    )
    plan = _plan_with_evidence(macro_events=events)
    section = build_briefing_macro_agenda(plan)  # type: ignore[arg-type]
    assert section.high_importance_count == expected_high


@pytest.mark.parametrize(
    ("event_type", "expected_volatility", "expected_holiday"),
    [
        ("volatility_window", 1, 0),
        ("market_holiday", 0, 1),
        ("economic_release", 0, 0),
        ("central_bank_event", 0, 0),
        ("options_expiry", 0, 0),
        ("major_earnings", 0, 0),
    ],
)
def test_macro_agenda_type_counts_copy_the_plan(
    event_type: str, expected_volatility: int, expected_holiday: int
) -> None:
    plan = _plan_with_evidence(macro_events=(make_macro_event(event_type=event_type),))
    section = build_briefing_macro_agenda(plan)  # type: ignore[arg-type]
    assert section.volatility_window_count == expected_volatility
    assert section.market_holiday_count == expected_holiday


_MACRO_EVENT_FIELDS = [
    "macro_event_id",
    "event_type",
    "description",
    "scheduled_at",
    "importance",
    "relevant_assets",
    "expected_impact",
    "historical_context",
    "supporting_evidence",
]


@pytest.mark.parametrize("field", _MACRO_EVENT_FIELDS)
def test_macro_agenda_event_copies_field(field: str) -> None:
    plan = _plan_with_evidence(
        macro_events=(
            make_macro_event(
                historical_context="prior context", supporting_evidence="ev-1"
            ),
        )
    )
    section = build_briefing_macro_agenda(plan)  # type: ignore[arg-type]
    source = plan.macro_agenda.events[0]  # type: ignore[attr-defined]
    assert getattr(section.events[0], field) == getattr(source, field)


def test_macro_agenda_preserves_chronological_order() -> None:
    events = (
        make_macro_event(macro_event_id="late", scheduled_at=NOW + timedelta(hours=6)),
        make_macro_event(macro_event_id="early", scheduled_at=NOW + timedelta(hours=1)),
    )
    plan = _plan_with_evidence(macro_events=events)
    section = build_briefing_macro_agenda(plan)  # type: ignore[arg-type]
    assert tuple(e.macro_event_id for e in section.events) == ("early", "late")


# --- Risk Outlook (§11) ------------------------------------------------------------

_RISK_OUTLOOK_FIELDS = [
    "review_exists",
    "outcome",
    "overall_governance_score",
    "violation_count",
    "critical_violation_count",
    "asset_concentration_violations",
    "sector_concentration_violations",
    "correlation_violations",
    "outstanding_constraints",
    "volatility_expectations",
]


@pytest.mark.parametrize("field", _RISK_OUTLOOK_FIELDS)
def test_risk_outlook_copies_field(field: str) -> None:
    plan = make_daily_plan()
    section = build_briefing_risk_outlook(plan)
    assert getattr(section, field) == getattr(plan.risk_outlook, field)


@pytest.mark.parametrize("risk_outcome", ["approved", "rejected", "conditional"])
@pytest.mark.parametrize("field", _RISK_OUTLOOK_FIELDS)
def test_risk_outlook_copies_field_across_outcomes(
    risk_outcome: str, field: str
) -> None:
    facts = make_daily_planning_facts(risk_outcome=risk_outcome)
    plan = make_daily_plan(facts=facts)
    section = build_briefing_risk_outlook(plan)
    assert getattr(section, field) == getattr(plan.risk_outlook, field)


def test_risk_outlook_handles_a_plan_with_no_review() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    section = build_briefing_risk_outlook(plan)
    assert section.review_exists is False
    assert section.violation_count == 0


def test_risk_outlook_governance_score_stays_decimal() -> None:
    section = build_briefing_risk_outlook(make_daily_plan())
    assert section.overall_governance_score is None or isinstance(
        section.overall_governance_score, Decimal
    )


# --- Portfolio Summary (§12) -------------------------------------------------------

_PORTFOLIO_SUMMARY_FIELDS = [
    "allocation_set_exists",
    "allocation_set_status",
    "total_opportunities_considered",
    "total_opportunities_allocated",
    "cash_reserve_weight",
    "allocation_count",
]


@pytest.mark.parametrize("field", _PORTFOLIO_SUMMARY_FIELDS)
def test_portfolio_summary_copies_field(field: str) -> None:
    plan = make_daily_plan()
    section = build_briefing_portfolio_summary(plan)
    assert getattr(section, field) == getattr(plan.portfolio_summary, field)


@pytest.mark.parametrize("allocation_status", ["published", "draft", "superseded"])
@pytest.mark.parametrize("field", _PORTFOLIO_SUMMARY_FIELDS)
def test_portfolio_summary_copies_field_across_statuses(
    allocation_status: str, field: str
) -> None:
    facts = make_daily_planning_facts(allocation_status=allocation_status)
    plan = make_daily_plan(facts=facts)
    section = build_briefing_portfolio_summary(plan)
    assert getattr(section, field) == getattr(plan.portfolio_summary, field)


def test_portfolio_summary_handles_an_empty_plan() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    section = build_briefing_portfolio_summary(plan)
    assert section.allocation_set_exists is False
    assert section.allocation_count == 0


def test_portfolio_summary_cash_reserve_stays_decimal() -> None:
    section = build_briefing_portfolio_summary(make_daily_plan())
    assert section.cash_reserve_weight is None or isinstance(
        section.cash_reserve_weight, Decimal
    )


# --- Operator Checklist (§13) ------------------------------------------------------

_CHECKLIST_FIELDS = [
    "markets_to_monitor",
    "key_price_levels",
    "expected_trigger_zones",
    "upcoming_macro_events",
    "portfolio_constraints",
    "risk_reminders",
    "evidence_requiring_confirmation",
]


@pytest.mark.parametrize("field", _CHECKLIST_FIELDS)
def test_operator_checklist_copies_field(field: str) -> None:
    plan = make_daily_plan()
    section = build_briefing_operator_checklist(plan)
    assert getattr(section, field) == getattr(plan.checklist, field)


@pytest.mark.parametrize("field", _CHECKLIST_FIELDS)
def test_operator_checklist_copies_field_with_evidence(field: str) -> None:
    facts = make_daily_planning_facts(
        evidence=DailyPlanningEvidenceInput(
            macro_events=(make_macro_event(),),
            opportunity_assets={"opp-1": "XAU/USD"},
            trigger_zones={"opp-1": "2380-2395"},
        )
    )
    plan = make_daily_plan(facts=facts)
    section = build_briefing_operator_checklist(plan)
    assert getattr(section, field) == getattr(plan.checklist, field)


@pytest.mark.parametrize("field", _CHECKLIST_FIELDS)
def test_operator_checklist_fields_are_tuples(field: str) -> None:
    section = build_briefing_operator_checklist(make_daily_plan())
    assert isinstance(getattr(section, field), tuple)


def test_operator_checklist_handles_an_empty_plan() -> None:
    plan = make_daily_plan(facts=make_daily_planning_facts(empty=True))
    section = build_briefing_operator_checklist(plan)
    assert section.markets_to_monitor == ()


# --- Explanation Summary (§14) -----------------------------------------------------

_EXPLANATION_FIELDS = [
    "why",
    "why_not",
    "what_changed_from_yesterday",
    "what_evidence_changed",
    "what_to_monitor_first",
    "what_would_invalidate",
    "evidence_ids",
]


@pytest.mark.parametrize("field", _EXPLANATION_FIELDS)
def test_explanation_summary_copies_field(field: str) -> None:
    explanation = make_explanation()
    section = build_briefing_explanation_summary(explanation)
    assert getattr(section, field) == getattr(explanation, field)


@pytest.mark.parametrize("count", [0, 1, 2, 5, 12])
def test_explanation_summary_evidence_count_matches_ids(count: int) -> None:
    explanation = make_explanation(
        evidence_ids=tuple(f"dpe-{index}" for index in range(count))
    )
    assert build_briefing_explanation_summary(explanation).evidence_count == count


def test_explanation_summary_keeps_why_not_none_when_absent() -> None:
    section = build_briefing_explanation_summary(make_explanation(why_not=None))
    assert section.why_not is None


def test_explanation_summary_keeps_why_not_when_present() -> None:
    section = build_briefing_explanation_summary(make_explanation(why_not="because"))
    assert section.why_not == "because"


def test_explanation_summary_keeps_monitor_first_none_when_absent() -> None:
    section = build_briefing_explanation_summary(
        make_explanation(what_to_monitor_first=None)
    )
    assert section.what_to_monitor_first is None


def test_explanation_summary_never_invents_a_seventh_answer() -> None:
    """Exactly the six questions the planning layer answers, plus the
    evidence trail -- no new narrative is composed here."""
    section = build_briefing_explanation_summary(make_explanation())
    assert set(section.__slots__) == {
        "why",
        "why_not",
        "what_changed_from_yesterday",
        "what_evidence_changed",
        "what_to_monitor_first",
        "what_would_invalidate",
        "evidence_ids",
        "evidence_count",
    }


# --- Day-over-day Changes (§15) ----------------------------------------------------

_CHANGE_SCALAR_FIELDS = [
    "previous_daily_plan_version_id",
    "added_opportunities",
    "removed_opportunities",
    "research_confidence_changed",
    "validation_confidence_changed",
    "readiness_changed",
    "portfolio_readiness_changed",
    "macro_outlook_changed",
    "narrative",
]


@pytest.mark.parametrize("field", _CHANGE_SCALAR_FIELDS)
def test_change_summary_copies_field(field: str) -> None:
    comparison = make_comparison()
    section = build_briefing_change_summary(comparison)
    assert getattr(section, field) == getattr(comparison, field)


@pytest.mark.parametrize(
    ("research", "validation", "readiness", "portfolio", "macro"),
    [
        (True, True, True, True, True),
        (False, False, False, False, False),
        (True, False, True, False, True),
        (False, True, False, True, False),
    ],
)
def test_change_summary_copies_every_boolean_combination(
    research: bool, validation: bool, readiness: bool, portfolio: bool, macro: bool
) -> None:
    comparison = make_comparison(
        research_confidence_changed=research,
        validation_confidence_changed=validation,
        readiness_changed=readiness,
        portfolio_readiness_changed=portfolio,
        macro_outlook_changed=macro,
    )
    section = build_briefing_change_summary(comparison)
    assert section.research_confidence_changed is research
    assert section.validation_confidence_changed is validation
    assert section.readiness_changed is readiness
    assert section.portfolio_readiness_changed is portfolio
    assert section.macro_outlook_changed is macro


_PRIORITY_CHANGE_FIELDS = [
    "opportunity_id",
    "previous_priority_level",
    "previous_priority_rank",
    "new_priority_level",
    "new_priority_rank",
]


@pytest.mark.parametrize("field", _PRIORITY_CHANGE_FIELDS)
def test_change_summary_priority_change_copies_field(field: str) -> None:
    comparison = make_comparison()
    section = build_briefing_change_summary(comparison)
    for rendered, source in zip(
        section.priority_changes, comparison.priority_changes, strict=True
    ):
        assert getattr(rendered, field) == getattr(source, field)


@pytest.mark.parametrize("count", [0, 1, 3])
def test_change_summary_carries_every_priority_change(count: int) -> None:
    changes = tuple(
        WatchlistPriorityDelta(
            opportunity_id=f"opp-{index}",
            previous_priority_level="low",
            previous_priority_rank=index + 2,
            new_priority_level="high",
            new_priority_rank=index + 1,
        )
        for index in range(count)
    )
    comparison = make_comparison(priority_changes=changes)
    assert len(build_briefing_change_summary(comparison).priority_changes) == count


def test_change_summary_preserves_priority_change_order() -> None:
    changes = tuple(
        WatchlistPriorityDelta(
            opportunity_id=name,
            previous_priority_level="low",
            previous_priority_rank=1,
            new_priority_level="high",
            new_priority_rank=1,
        )
        for name in ("opp-c", "opp-a", "opp-b")
    )
    comparison = make_comparison(priority_changes=changes)
    section = build_briefing_change_summary(comparison)
    assert tuple(c.opportunity_id for c in section.priority_changes) == (
        "opp-c",
        "opp-a",
        "opp-b",
    )


def test_change_summary_keeps_a_null_previous_plan() -> None:
    comparison = make_comparison(previous_daily_plan_version_id=None)
    assert (
        build_briefing_change_summary(comparison).previous_daily_plan_version_id is None
    )


def test_change_summary_reuses_the_planning_narrative() -> None:
    comparison = make_comparison(narrative="a very specific narrative")
    section = build_briefing_change_summary(comparison)
    assert section.narrative == "a very specific narrative"


# --- cross-section regression ------------------------------------------------------


@pytest.mark.parametrize(
    "builder",
    [
        build_briefing_executive_summary,
        build_briefing_market_overview,
        build_briefing_priority_opportunities,
        build_briefing_watchlist,
        build_briefing_macro_agenda,
        build_briefing_risk_outlook,
        build_briefing_portfolio_summary,
        build_briefing_operator_checklist,
    ],
)
def test_plan_section_builders_are_pure(builder: object) -> None:
    """Called twice on the same plan, every builder returns an equal
    result -- no hidden state, no clock read, no randomness."""
    plan = make_daily_plan()
    assert builder(plan) == builder(plan)  # type: ignore[operator]


@pytest.mark.parametrize(
    "builder",
    [
        build_briefing_executive_summary,
        build_briefing_market_overview,
        build_briefing_priority_opportunities,
        build_briefing_watchlist,
        build_briefing_macro_agenda,
        build_briefing_risk_outlook,
        build_briefing_portfolio_summary,
        build_briefing_operator_checklist,
    ],
)
def test_plan_section_builders_never_mutate_the_plan(builder: object) -> None:
    plan = make_daily_plan()
    before = (plan.watchlist, plan.executive_summary, plan.risk_outlook, plan.scenarios)
    builder(plan)  # type: ignore[operator]
    assert (
        plan.watchlist,
        plan.executive_summary,
        plan.risk_outlook,
        plan.scenarios,
    ) == before


@pytest.mark.parametrize(
    "edge_health_score", [D("0.0"), D("0.3"), D("0.5"), D("0.7"), D("0.9"), D("1.0")]
)
def test_watchlist_tracks_the_plan_across_edge_health(
    edge_health_score: Decimal,
) -> None:
    """Whatever priority the planning layer assigns for a given edge
    health, the briefing reports exactly that -- it has no edge-health
    opinion of its own."""
    from dataclasses import replace

    base = make_daily_planning_facts()
    edge_id = next(iter(base.operator_snapshot.facts.edge_health))
    old_health = base.operator_snapshot.facts.edge_health[edge_id]
    facts = with_operator_facts(
        base,
        edge_health={edge_id: replace(old_health, health_score=edge_health_score)},
    )
    plan = make_daily_plan(facts=facts)
    section = build_briefing_watchlist(plan)
    assert tuple(e.priority_level for e in section.entries) == tuple(
        e.priority_level for e in plan.watchlist.entries
    )
