"""`operator.daily_planning.read_models` tests -- pure, no database."""

import itertools
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.read_models import (
    build_macro_agenda,
    build_operator_checklist,
    build_portfolio_summary,
    build_risk_outlook,
)
from aurum_core.operator.daily_planning.watchlist import build_watchlist_entry_drafts
from support.daily_planning_fixtures import (
    NOW,
    make_daily_planning_facts,
    make_macro_event,
    with_operator_facts,
)
from support.operator_intelligence_fixtures import make_risk_violation

D = Decimal


# --- build_macro_agenda -------------------------------------------------


def test_macro_agenda_empty_by_default() -> None:
    facts = make_daily_planning_facts()
    agenda = build_macro_agenda(facts)
    assert agenda.events == ()
    assert agenda.high_importance_count == 0
    assert agenda.volatility_window_events == ()
    assert agenda.market_holiday_events == ()


def test_macro_agenda_sorted_chronologically() -> None:
    facts = make_daily_planning_facts()
    later = make_macro_event(
        macro_event_id="later", scheduled_at=NOW + timedelta(days=2)
    )
    earlier = make_macro_event(
        macro_event_id="earlier", scheduled_at=NOW + timedelta(hours=1)
    )
    facts = replace(
        facts, evidence=DailyPlanningEvidenceInput(macro_events=(later, earlier))
    )
    agenda = build_macro_agenda(facts)
    assert [e.macro_event_id for e in agenda.events] == ["earlier", "later"]


def test_macro_agenda_high_importance_count() -> None:
    facts = make_daily_planning_facts()
    high = make_macro_event(macro_event_id="h", importance="high")
    low = make_macro_event(macro_event_id="l", importance="low")
    facts = replace(
        facts, evidence=DailyPlanningEvidenceInput(macro_events=(high, low))
    )
    agenda = build_macro_agenda(facts)
    assert agenda.high_importance_count == 1


def test_macro_agenda_volatility_window_events_filtered() -> None:
    facts = make_daily_planning_facts()
    vol = make_macro_event(macro_event_id="v", event_type="volatility_window")
    other = make_macro_event(macro_event_id="o", event_type="economic_release")
    facts = replace(
        facts, evidence=DailyPlanningEvidenceInput(macro_events=(vol, other))
    )
    agenda = build_macro_agenda(facts)
    assert [e.macro_event_id for e in agenda.volatility_window_events] == ["v"]


def test_macro_agenda_market_holiday_events_filtered() -> None:
    facts = make_daily_planning_facts()
    holiday = make_macro_event(macro_event_id="hol", event_type="market_holiday")
    other = make_macro_event(macro_event_id="o", event_type="economic_release")
    facts = replace(
        facts, evidence=DailyPlanningEvidenceInput(macro_events=(holiday, other))
    )
    agenda = build_macro_agenda(facts)
    assert [e.macro_event_id for e in agenda.market_holiday_events] == ["hol"]


# --- build_risk_outlook -------------------------------------------------


def test_risk_outlook_review_missing() -> None:
    facts = make_daily_planning_facts()
    facts = with_operator_facts(facts, risk_review=None, risk_decision=None)
    outlook = build_risk_outlook(facts)
    assert outlook.review_exists is False
    assert outlook.outcome is None
    assert outlook.overall_governance_score is None


def test_risk_outlook_review_present() -> None:
    facts = make_daily_planning_facts(risk_outcome="approved")
    outlook = build_risk_outlook(facts)
    assert outlook.review_exists is True
    assert outlook.outcome == "approved"
    assert outlook.overall_governance_score == D("0.8")


def test_risk_outlook_no_violations_by_default() -> None:
    facts = make_daily_planning_facts()
    outlook = build_risk_outlook(facts)
    assert outlook.violation_count == 0
    assert outlook.critical_violation_count == 0
    assert outlook.outstanding_constraints == ()
    assert (
        outlook.volatility_expectations
        == "no risk-derived volatility signal outstanding"
    )


def test_risk_outlook_critical_violation_counted() -> None:
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    violation = make_risk_violation(
        risk_review_id=review.risk_review_id, severity="critical"
    )
    facts = with_operator_facts(facts, risk_violations=(violation,))
    outlook = build_risk_outlook(facts)
    assert outlook.violation_count == 1
    assert outlook.critical_violation_count == 1
    assert (
        outlook.volatility_expectations
        == "elevated -- unresolved risk violations recorded"
    )


def test_risk_outlook_asset_concentration_violation_classified() -> None:
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    violation = make_risk_violation(risk_review_id=review.risk_review_id)
    violation = replace(violation, constraint_type="max_asset_exposure")
    facts = with_operator_facts(facts, risk_violations=(violation,))
    outlook = build_risk_outlook(facts)
    assert outlook.asset_concentration_violations == ("max_asset_exposure",)
    assert outlook.sector_concentration_violations == ()
    assert outlook.correlation_violations == ()


def test_risk_outlook_sector_concentration_violation_classified() -> None:
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    violation = make_risk_violation(risk_review_id=review.risk_review_id)
    violation = replace(violation, constraint_type="max_sector_exposure")
    facts = with_operator_facts(facts, risk_violations=(violation,))
    outlook = build_risk_outlook(facts)
    assert outlook.sector_concentration_violations == ("max_sector_exposure",)


def test_risk_outlook_correlation_violation_classified() -> None:
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    violation = make_risk_violation(risk_review_id=review.risk_review_id)
    violation = replace(violation, constraint_type="max_correlated_exposure")
    facts = with_operator_facts(facts, risk_violations=(violation,))
    outlook = build_risk_outlook(facts)
    assert outlook.correlation_violations == ("max_correlated_exposure",)


def test_risk_outlook_outstanding_constraints_narrative() -> None:
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    violation = make_risk_violation(risk_review_id=review.risk_review_id)
    facts = with_operator_facts(facts, risk_violations=(violation,))
    outlook = build_risk_outlook(facts)
    assert len(outlook.outstanding_constraints) == 1
    assert violation.constraint_type in outlook.outstanding_constraints[0]
    assert violation.recommendation in outlook.outstanding_constraints[0]


# --- build_portfolio_summary -------------------------------------------------


def test_portfolio_summary_no_allocation_set() -> None:
    facts = make_daily_planning_facts(empty=True)
    summary = build_portfolio_summary(facts)
    assert summary.allocation_set_exists is False
    assert summary.allocation_set_status is None
    assert summary.total_opportunities_considered == 0
    assert summary.total_opportunities_allocated == 0
    assert summary.cash_reserve_weight is None
    assert summary.allocation_count == 0


def test_portfolio_summary_with_allocation_set() -> None:
    facts = make_daily_planning_facts(allocation_status="published")
    summary = build_portfolio_summary(facts)
    assert summary.allocation_set_exists is True
    assert summary.allocation_set_status == "published"
    assert summary.total_opportunities_considered == 1
    assert summary.total_opportunities_allocated == 1
    assert summary.cash_reserve_weight == D("0.2")
    assert summary.allocation_count == 1


# --- build_operator_checklist -------------------------------------------------


def test_checklist_markets_to_monitor_from_classified_assets() -> None:
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    evidence = DailyPlanningEvidenceInput(
        opportunity_assets={opportunity_id: "XAU/USD"}
    )
    facts = replace(facts, evidence=evidence)
    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )
    assert checklist.markets_to_monitor == ("XAU/USD",)


def test_checklist_markets_to_monitor_excludes_unclassified() -> None:
    facts = make_daily_planning_facts()
    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )
    assert checklist.markets_to_monitor == ()


def test_checklist_key_price_levels_from_trigger_zones() -> None:
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    evidence = DailyPlanningEvidenceInput(trigger_zones={opportunity_id: "1900-1920"})
    facts = replace(facts, evidence=evidence)
    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )
    assert len(checklist.key_price_levels) == 1
    assert "1900-1920" in checklist.key_price_levels[0]
    assert len(checklist.expected_trigger_zones) == 1


def test_checklist_upcoming_macro_events_formatted() -> None:
    facts = make_daily_planning_facts()
    event = make_macro_event(description="FOMC decision")
    facts = replace(facts, evidence=DailyPlanningEvidenceInput(macro_events=(event,)))
    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )
    assert len(checklist.upcoming_macro_events) == 1
    assert "FOMC decision" in checklist.upcoming_macro_events[0]


def test_checklist_portfolio_constraints_empty_by_default() -> None:
    facts = make_daily_planning_facts()
    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )
    assert checklist.portfolio_constraints == ()


def test_checklist_risk_reminders_matches_risk_outlook() -> None:
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    violation = make_risk_violation(risk_review_id=review.risk_review_id)
    facts = with_operator_facts(facts, risk_violations=(violation,))
    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )
    assert checklist.risk_reminders == risk_outlook.outstanding_constraints


def test_checklist_evidence_requiring_confirmation_when_validation_missing() -> None:
    facts = make_daily_planning_facts(include_validation=False)
    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )
    assert len(checklist.evidence_requiring_confirmation) == 1


def test_checklist_evidence_requiring_confirmation_empty_when_validated() -> None:
    facts = make_daily_planning_facts(include_validation=True)
    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )
    assert checklist.evidence_requiring_confirmation == ()


# --- full cross-product: risk violation constraint-type classification --------------------

_ALL_CONSTRAINT_TYPES = (
    "max_asset_exposure",
    "max_position_size",
    "max_sector_exposure",
    "max_correlated_exposure",
    "capital_preservation",
    "max_portfolio_drawdown",
    "max_leverage",
)
_ALL_SEVERITIES = ("warning", "critical")


@pytest.mark.parametrize(
    "constraint_type,severity",
    list(itertools.product(_ALL_CONSTRAINT_TYPES, _ALL_SEVERITIES)),
)
def test_risk_outlook_violation_classification_cross_product(
    constraint_type: str, severity: str
) -> None:
    """Every named constraint type, at every severity, must classify
    correctly and always appear in `outstanding_constraints` -- proves
    the three concentration-category buckets and the severity-count
    logic are fully independent of one another."""
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    violation = make_risk_violation(
        risk_review_id=review.risk_review_id, severity=severity
    )
    violation = replace(violation, constraint_type=constraint_type)
    facts = with_operator_facts(facts, risk_violations=(violation,))
    outlook = build_risk_outlook(facts)

    assert outlook.violation_count == 1
    assert outlook.critical_violation_count == (1 if severity == "critical" else 0)
    assert len(outlook.outstanding_constraints) == 1

    is_asset = constraint_type in ("max_asset_exposure", "max_position_size")
    is_sector = constraint_type == "max_sector_exposure"
    is_correlation = constraint_type == "max_correlated_exposure"
    assert (constraint_type in outlook.asset_concentration_violations) is is_asset
    assert (constraint_type in outlook.sector_concentration_violations) is is_sector
    assert (constraint_type in outlook.correlation_violations) is is_correlation


@pytest.mark.parametrize("include_second_opportunity", [False, True])
def test_checklist_markets_to_monitor_deduplicated(
    include_second_opportunity: bool,
) -> None:
    facts = make_daily_planning_facts(
        include_second_opportunity=include_second_opportunity
    )
    opportunity_ids = list(facts.operator_snapshot.facts.opportunities.keys())
    evidence = DailyPlanningEvidenceInput(
        opportunity_assets=dict.fromkeys(opportunity_ids, "XAU/USD")
    )
    facts = replace(facts, evidence=evidence)
    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )
    assert checklist.markets_to_monitor == ("XAU/USD",)


@pytest.mark.parametrize(
    "include_ranking,include_validation",
    list(itertools.product([False, True], repeat=2)),
)
def test_portfolio_summary_allocation_count_independent_of_ranking_validation(
    include_ranking: bool, include_validation: bool
) -> None:
    facts = make_daily_planning_facts(
        include_ranking=include_ranking, include_validation=include_validation
    )
    summary = build_portfolio_summary(facts)
    assert summary.allocation_count == 1


@pytest.mark.parametrize(
    "has_asset,has_trigger_zone,include_validation,has_macro_event",
    list(itertools.product([False, True], repeat=4)),
)
def test_checklist_full_cross_product_categories_independent(
    has_asset: bool,
    has_trigger_zone: bool,
    include_validation: bool,
    has_macro_event: bool,
) -> None:
    """A full 16-point cross-product over the four independent inputs
    each checklist category reacts to -- proves `markets_to_monitor`/
    `key_price_levels`/`expected_trigger_zones`/`upcoming_macro_events`/
    `evidence_requiring_confirmation` never leak into each other."""
    facts = make_daily_planning_facts(include_validation=include_validation)
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    macro_events = (make_macro_event(),) if has_macro_event else ()
    evidence = DailyPlanningEvidenceInput(
        macro_events=macro_events,
        opportunity_assets={opportunity_id: "XAU/USD"} if has_asset else {},
        trigger_zones={opportunity_id: "1900-1920"} if has_trigger_zone else {},
    )
    facts = replace(facts, evidence=evidence)

    drafts = build_watchlist_entry_drafts(facts)
    macro_agenda = build_macro_agenda(facts)
    risk_outlook = build_risk_outlook(facts)
    checklist = build_operator_checklist(
        facts, drafts=drafts, macro_agenda=macro_agenda, risk_outlook=risk_outlook
    )

    assert (len(checklist.markets_to_monitor) == 1) is has_asset
    assert (len(checklist.key_price_levels) == 1) is has_trigger_zone
    assert (len(checklist.expected_trigger_zones) == 1) is has_trigger_zone
    assert (len(checklist.upcoming_macro_events) == 1) is has_macro_event
    assert (
        len(checklist.evidence_requiring_confirmation) == 1
    ) is not include_validation


def test_risk_outlook_multiple_violations_mixed_severity_and_type() -> None:
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    critical_asset = replace(
        make_risk_violation(risk_review_id=review.risk_review_id, severity="critical"),
        constraint_type="max_asset_exposure",
    )
    warning_sector = replace(
        make_risk_violation(risk_review_id=review.risk_review_id, severity="warning"),
        constraint_type="max_sector_exposure",
    )
    warning_correlation = replace(
        make_risk_violation(risk_review_id=review.risk_review_id, severity="warning"),
        constraint_type="max_correlated_exposure",
    )
    facts = with_operator_facts(
        facts,
        risk_violations=(critical_asset, warning_sector, warning_correlation),
    )
    outlook = build_risk_outlook(facts)
    assert outlook.violation_count == 3
    assert outlook.critical_violation_count == 1
    assert outlook.asset_concentration_violations == ("max_asset_exposure",)
    assert outlook.sector_concentration_violations == ("max_sector_exposure",)
    assert outlook.correlation_violations == ("max_correlated_exposure",)
    assert len(outlook.outstanding_constraints) == 3


def test_macro_agenda_high_importance_count_with_multiple_events() -> None:
    facts = make_daily_planning_facts()
    events = tuple(
        make_macro_event(macro_event_id=f"e{i}", importance=importance)
        for i, importance in enumerate(["high", "high", "medium", "low", "high"])
    )
    facts = replace(facts, evidence=DailyPlanningEvidenceInput(macro_events=events))
    agenda = build_macro_agenda(facts)
    assert agenda.high_importance_count == 3
    assert len(agenda.events) == 5


def test_macro_agenda_events_of_every_known_type_classified_independently() -> None:
    facts = make_daily_planning_facts()
    events = tuple(
        make_macro_event(macro_event_id=f"e{i}", event_type=event_type)
        for i, event_type in enumerate(
            [
                "economic_release",
                "central_bank_event",
                "options_expiry",
                "major_earnings",
                "market_holiday",
                "volatility_window",
            ]
        )
    )
    facts = replace(facts, evidence=DailyPlanningEvidenceInput(macro_events=events))
    agenda = build_macro_agenda(facts)
    assert len(agenda.events) == 6
    assert len(agenda.market_holiday_events) == 1
    assert len(agenda.volatility_window_events) == 1


@pytest.mark.parametrize(
    "allocation_status",
    ["draft", "calculated", "published", "superseded", "archived"],
)
def test_portfolio_summary_status_reflects_every_known_allocation_status(
    allocation_status: str,
) -> None:
    facts = make_daily_planning_facts(allocation_status=allocation_status)
    summary = build_portfolio_summary(facts)
    assert summary.allocation_set_status == allocation_status
    assert summary.allocation_set_exists is True
