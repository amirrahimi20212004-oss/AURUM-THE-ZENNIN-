"""`operator.daily_planning.summary` tests -- pure, no database."""

import itertools
from dataclasses import replace
from decimal import Decimal

import pytest

from aurum_core.operator.daily_planning.facts import DailyPlanningFacts
from aurum_core.operator.daily_planning.read_models import build_risk_outlook
from aurum_core.operator.daily_planning.summary import (
    ExecutiveSummary,
    build_daily_planning_summary,
    build_executive_summary,
)
from aurum_core.operator.daily_planning.watchlist import build_watchlist_entry_drafts
from support.daily_planning_fixtures import (
    make_daily_planning_facts,
    with_operator_facts,
)
from support.operator_intelligence_fixtures import make_risk_violation

D = Decimal


def _summary_for(facts: DailyPlanningFacts) -> ExecutiveSummary:
    drafts = build_watchlist_entry_drafts(facts)
    risk_outlook = build_risk_outlook(facts)
    return build_executive_summary(facts, drafts=drafts, risk_outlook=risk_outlook)


def test_overall_readiness_matches_operator_snapshot_readiness() -> None:
    facts = make_daily_planning_facts()
    summary = _summary_for(facts)
    assert summary.overall_readiness == facts.operator_snapshot.readiness.level


def test_portfolio_readiness_matches_operator_snapshot_portfolio_readiness() -> None:
    facts = make_daily_planning_facts()
    summary = _summary_for(facts)
    assert (
        summary.portfolio_readiness == facts.operator_snapshot.readiness.portfolio.level
    )


def test_market_outlook_mentions_market_readiness_level() -> None:
    facts = make_daily_planning_facts()
    summary = _summary_for(facts)
    assert facts.operator_snapshot.readiness.market.level in summary.market_outlook


def test_highest_priority_opportunities_includes_critical_and_high() -> None:
    facts = make_daily_planning_facts(validation_outcome="validated")
    edge_id = facts.operator_snapshot.facts.allocations[0].edge_id
    old_health = facts.operator_snapshot.facts.edge_health[edge_id]
    facts = with_operator_facts(
        facts, edge_health={edge_id: replace(old_health, health_score=D("0.9"))}
    )
    summary = _summary_for(facts)
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    assert opportunity_id in summary.highest_priority_opportunities


def test_highest_priority_opportunities_excludes_low_priority() -> None:
    facts = make_daily_planning_facts(validation_outcome="rejected")
    summary = _summary_for(facts)
    assert summary.highest_priority_opportunities == ()


def test_primary_risks_empty_when_no_violations() -> None:
    facts = make_daily_planning_facts()
    summary = _summary_for(facts)
    assert summary.primary_risks == ()


def test_primary_risks_populated_when_violations_exist() -> None:
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    violation = make_risk_violation(risk_review_id=review.risk_review_id)
    facts = with_operator_facts(facts, risk_violations=(violation,))
    summary = _summary_for(facts)
    assert len(summary.primary_risks) == 1


def test_todays_focus_mentions_watchlist_count() -> None:
    facts = make_daily_planning_facts()
    summary = _summary_for(facts)
    assert "1" in summary.todays_focus


def test_expected_volatility_elevated_when_violations_exist() -> None:
    facts = make_daily_planning_facts()
    review = facts.operator_snapshot.facts.risk_review
    assert review is not None
    violation = make_risk_violation(risk_review_id=review.risk_review_id)
    facts = with_operator_facts(facts, risk_violations=(violation,))
    summary = _summary_for(facts)
    assert summary.expected_volatility == "elevated"


def test_expected_volatility_normal_when_everything_clean() -> None:
    facts = make_daily_planning_facts()
    summary = _summary_for(facts)
    assert summary.expected_volatility == "normal"


def test_research_confidence_averages_ranking_confidence() -> None:
    facts = make_daily_planning_facts(include_ranking=True)
    summary = _summary_for(facts)
    assert summary.research_confidence == D("0.7")


def test_research_confidence_none_when_no_ranking() -> None:
    facts = make_daily_planning_facts(include_ranking=False)
    summary = _summary_for(facts)
    assert summary.research_confidence is None


def test_validation_confidence_averages_validation_score() -> None:
    facts = make_daily_planning_facts(include_validation=True)
    summary = _summary_for(facts)
    assert summary.validation_confidence == D("0.8")


def test_validation_confidence_none_when_no_validation() -> None:
    facts = make_daily_planning_facts(include_validation=False)
    summary = _summary_for(facts)
    assert summary.validation_confidence is None


def test_executive_summary_reproducible() -> None:
    facts = make_daily_planning_facts()
    first = _summary_for(facts)
    second = _summary_for(facts)
    assert first == second


# --- build_daily_planning_summary -------------------------------------------------


def test_daily_planning_summary_headline_contains_readiness_and_counts() -> None:
    facts = make_daily_planning_facts()
    executive_summary = _summary_for(facts)
    summary = build_daily_planning_summary(
        as_of=facts.as_of,
        plan_status="generated",
        executive_summary=executive_summary,
        critical_count=0,
        high_count=1,
        watchlist_count=1,
    )
    assert executive_summary.overall_readiness in summary.headline
    assert "1 watchlist entry" in summary.headline
    assert "0 critical" in summary.headline
    assert "1 high priority" in summary.headline


def test_daily_planning_summary_pluralizes_entries() -> None:
    facts = make_daily_planning_facts()
    executive_summary = _summary_for(facts)
    summary = build_daily_planning_summary(
        as_of=facts.as_of,
        plan_status="generated",
        executive_summary=executive_summary,
        critical_count=0,
        high_count=0,
        watchlist_count=2,
    )
    assert "2 watchlist entries" in summary.headline


def test_daily_planning_summary_fields_match_input() -> None:
    facts = make_daily_planning_facts()
    executive_summary = _summary_for(facts)
    summary = build_daily_planning_summary(
        as_of=facts.as_of,
        plan_status="published",
        executive_summary=executive_summary,
        critical_count=2,
        high_count=3,
        watchlist_count=5,
    )
    assert summary.as_of == facts.as_of
    assert summary.plan_status == "published"
    assert summary.overall_readiness == executive_summary.overall_readiness
    assert summary.watchlist_count == 5
    assert summary.critical_count == 2
    assert summary.high_count == 3


# --- full cross-product: executive_summary.overall_readiness never diverges from the ------
# --- underlying OperatorSnapshot's own readiness engine ------------------------------------


@pytest.mark.parametrize(
    "risk_outcome,validation_outcome,allocation_status,decision_status",
    list(
        itertools.product(
            ("approved", "approved_with_warnings", "rejected"),
            ("validated", "conditionally_validated", "rejected"),
            ("draft", "published"),
            ("approved", "published"),
        )
    ),
)
def test_executive_summary_readiness_consistent_across_cross_product(
    risk_outcome: str,
    validation_outcome: str,
    allocation_status: str,
    decision_status: str,
) -> None:
    """A full 36-point cross-product over the same space M52's own
    readiness engine tests use -- `executive_summary.overall_readiness`/
    `.portfolio_readiness` must always match the underlying
    `OperatorSnapshot`'s own already-computed readiness verdict, never
    a second, independently-drifting computation."""
    facts = make_daily_planning_facts(
        risk_outcome=risk_outcome,
        validation_outcome=validation_outcome,
        allocation_status=allocation_status,
        decision_status=decision_status,
    )
    summary = _summary_for(facts)
    readiness = facts.operator_snapshot.readiness
    assert summary.overall_readiness == readiness.level
    assert summary.portfolio_readiness == readiness.portfolio.level


@pytest.mark.parametrize(
    "risk_outcome,validation_outcome",
    list(
        itertools.product(
            ("approved", "approved_with_warnings", "rejected"),
            ("validated", "conditionally_validated", "rejected"),
        )
    ),
)
def test_daily_planning_summary_readiness_matches_executive_summary_cross_product(
    risk_outcome: str, validation_outcome: str
) -> None:
    facts = make_daily_planning_facts(
        risk_outcome=risk_outcome, validation_outcome=validation_outcome
    )
    executive_summary = _summary_for(facts)
    summary = build_daily_planning_summary(
        as_of=facts.as_of,
        plan_status="generated",
        executive_summary=executive_summary,
        critical_count=0,
        high_count=0,
        watchlist_count=1,
    )
    assert summary.overall_readiness == executive_summary.overall_readiness
