"""`operator.daily_planning.scenarios` tests -- pure, no database."""

import itertools
from dataclasses import replace
from datetime import timedelta

import pytest

from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.scenarios import (
    ALL_SCENARIO_LIKELIHOODS,
    ALL_SCENARIO_TYPES,
    build_scenario_assessments,
)
from support.daily_planning_fixtures import (
    NOW,
    make_daily_planning_facts,
    make_macro_event,
    with_operator_facts,
)


def test_all_five_scenario_types_registered() -> None:
    assert {
        "base_case",
        "bullish_extension",
        "bearish_reversal",
        "high_volatility",
        "low_liquidity",
    } == ALL_SCENARIO_TYPES


def test_all_three_likelihoods_registered() -> None:
    assert {"primary", "plausible", "unlikely"} == ALL_SCENARIO_LIKELIHOODS


def test_build_scenario_assessments_always_produces_exactly_five() -> None:
    facts = make_daily_planning_facts()
    scenarios = build_scenario_assessments(facts)
    assert len(scenarios) == 5


def test_build_scenario_assessments_empty_facts_still_produces_five() -> None:
    facts = make_daily_planning_facts(empty=True)
    scenarios = build_scenario_assessments(facts)
    assert len(scenarios) == 5


def test_scenario_order_matches_instruction_list() -> None:
    facts = make_daily_planning_facts()
    scenarios = build_scenario_assessments(facts)
    assert [s.scenario_type for s in scenarios] == [
        "base_case",
        "bullish_extension",
        "bearish_reversal",
        "high_volatility",
        "low_liquidity",
    ]


def test_base_case_likelihood_always_primary() -> None:
    facts = make_daily_planning_facts()
    scenarios = build_scenario_assessments(facts)
    base_case = next(s for s in scenarios if s.scenario_type == "base_case")
    assert base_case.likelihood == "primary"


def test_base_case_likelihood_primary_even_for_empty_facts() -> None:
    facts = make_daily_planning_facts(empty=True)
    scenarios = build_scenario_assessments(facts)
    base_case = next(s for s in scenarios if s.scenario_type == "base_case")
    assert base_case.likelihood == "primary"


def test_bullish_extension_plausible_when_trending_regime() -> None:
    facts = make_daily_planning_facts()
    opportunity = next(iter(facts.operator_snapshot.facts.opportunities.values()))
    updated = replace(opportunity, regime_context="trend")
    facts = with_operator_facts(
        facts, opportunities={opportunity.opportunity_id: updated}
    )
    scenarios = build_scenario_assessments(facts)
    bullish = next(s for s in scenarios if s.scenario_type == "bullish_extension")
    assert bullish.likelihood == "plausible"


def test_bullish_extension_unlikely_when_no_regime() -> None:
    facts = make_daily_planning_facts(empty=True)
    scenarios = build_scenario_assessments(facts)
    bullish = next(s for s in scenarios if s.scenario_type == "bullish_extension")
    assert bullish.likelihood == "unlikely"


def test_bearish_reversal_plausible_when_reversal_regime() -> None:
    facts = make_daily_planning_facts()
    opportunity = next(iter(facts.operator_snapshot.facts.opportunities.values()))
    updated = replace(opportunity, regime_context="reversal")
    facts = with_operator_facts(
        facts, opportunities={opportunity.opportunity_id: updated}
    )
    scenarios = build_scenario_assessments(facts)
    bearish = next(s for s in scenarios if s.scenario_type == "bearish_reversal")
    assert bearish.likelihood == "plausible"


def test_bearish_reversal_unlikely_when_trending_regime() -> None:
    facts = make_daily_planning_facts()
    opportunity = next(iter(facts.operator_snapshot.facts.opportunities.values()))
    updated = replace(opportunity, regime_context="trend")
    facts = with_operator_facts(
        facts, opportunities={opportunity.opportunity_id: updated}
    )
    scenarios = build_scenario_assessments(facts)
    bearish = next(s for s in scenarios if s.scenario_type == "bearish_reversal")
    assert bearish.likelihood == "unlikely"


def test_high_volatility_plausible_when_near_term_high_importance_macro_event() -> None:
    facts = make_daily_planning_facts()
    event = make_macro_event(importance="high", scheduled_at=NOW + timedelta(hours=1))
    facts = replace(facts, evidence=DailyPlanningEvidenceInput(macro_events=(event,)))
    scenarios = build_scenario_assessments(facts)
    high_vol = next(s for s in scenarios if s.scenario_type == "high_volatility")
    assert high_vol.likelihood == "plausible"


def test_high_volatility_unlikely_when_no_near_term_macro_event() -> None:
    facts = make_daily_planning_facts()
    scenarios = build_scenario_assessments(facts)
    high_vol = next(s for s in scenarios if s.scenario_type == "high_volatility")
    assert high_vol.likelihood == "unlikely"


def test_high_volatility_unlikely_when_macro_event_is_low_importance() -> None:
    facts = make_daily_planning_facts()
    event = make_macro_event(importance="low", scheduled_at=NOW + timedelta(hours=1))
    facts = replace(facts, evidence=DailyPlanningEvidenceInput(macro_events=(event,)))
    scenarios = build_scenario_assessments(facts)
    high_vol = next(s for s in scenarios if s.scenario_type == "high_volatility")
    assert high_vol.likelihood == "unlikely"


def test_high_volatility_unlikely_when_macro_event_is_far_in_future() -> None:
    facts = make_daily_planning_facts()
    event = make_macro_event(importance="high", scheduled_at=NOW + timedelta(days=30))
    facts = replace(facts, evidence=DailyPlanningEvidenceInput(macro_events=(event,)))
    scenarios = build_scenario_assessments(facts)
    high_vol = next(s for s in scenarios if s.scenario_type == "high_volatility")
    assert high_vol.likelihood == "unlikely"


def test_low_liquidity_plausible_when_market_holiday_recorded() -> None:
    facts = make_daily_planning_facts()
    event = make_macro_event(event_type="market_holiday")
    facts = replace(facts, evidence=DailyPlanningEvidenceInput(macro_events=(event,)))
    scenarios = build_scenario_assessments(facts)
    low_liquidity = next(s for s in scenarios if s.scenario_type == "low_liquidity")
    assert low_liquidity.likelihood == "plausible"


def test_low_liquidity_unlikely_when_no_market_holiday() -> None:
    facts = make_daily_planning_facts()
    scenarios = build_scenario_assessments(facts)
    low_liquidity = next(s for s in scenarios if s.scenario_type == "low_liquidity")
    assert low_liquidity.likelihood == "unlikely"


def test_every_scenario_has_all_five_required_fields_nonempty() -> None:
    facts = make_daily_planning_facts()
    scenarios = build_scenario_assessments(facts)
    for scenario in scenarios:
        assert scenario.description
        assert scenario.supporting_evidence
        assert scenario.likelihood in ALL_SCENARIO_LIKELIHOODS
        assert scenario.invalidation_criteria
        assert scenario.expected_operator_response


def test_scenarios_reproducible_across_calls() -> None:
    facts = make_daily_planning_facts()
    first = build_scenario_assessments(facts)
    second = build_scenario_assessments(facts)
    assert first == second


# --- full cross-product: regime x macro-event x market-holiday ------------------------------

_REGIME_CONTEXTS = (
    "trend",
    "trending",
    "breakout",
    "reversal",
    "ranging",
    "uncertain",
    "volatile",
    "news_driven",
    None,
)


@pytest.mark.parametrize("regime_context", _REGIME_CONTEXTS)
def test_bullish_extension_likelihood_across_every_known_regime(
    regime_context: str | None,
) -> None:
    facts = make_daily_planning_facts()
    opportunity = next(iter(facts.operator_snapshot.facts.opportunities.values()))
    updated = replace(opportunity, regime_context=regime_context)
    facts = with_operator_facts(
        facts, opportunities={opportunity.opportunity_id: updated}
    )
    scenarios = build_scenario_assessments(facts)
    bullish = next(s for s in scenarios if s.scenario_type == "bullish_extension")
    expected = (
        "plausible"
        if regime_context in ("trend", "trending", "breakout")
        else "unlikely"
    )
    assert bullish.likelihood == expected


@pytest.mark.parametrize("regime_context", _REGIME_CONTEXTS)
def test_bearish_reversal_likelihood_across_every_known_regime(
    regime_context: str | None,
) -> None:
    facts = make_daily_planning_facts()
    opportunity = next(iter(facts.operator_snapshot.facts.opportunities.values()))
    updated = replace(opportunity, regime_context=regime_context)
    facts = with_operator_facts(
        facts, opportunities={opportunity.opportunity_id: updated}
    )
    scenarios = build_scenario_assessments(facts)
    bearish = next(s for s in scenarios if s.scenario_type == "bearish_reversal")
    expected = (
        "plausible"
        if regime_context in ("reversal", "ranging", "uncertain")
        else "unlikely"
    )
    assert bearish.likelihood == expected


@pytest.mark.parametrize(
    "importance,hours_from_now",
    list(itertools.product(("high", "medium", "low"), (1, 24, 25, 24 * 30))),
)
def test_high_volatility_likelihood_cross_product(
    importance: str, hours_from_now: int
) -> None:
    facts = make_daily_planning_facts()
    event = make_macro_event(
        importance=importance, scheduled_at=NOW + timedelta(hours=hours_from_now)
    )
    facts = replace(facts, evidence=DailyPlanningEvidenceInput(macro_events=(event,)))
    scenarios = build_scenario_assessments(facts)
    high_vol = next(s for s in scenarios if s.scenario_type == "high_volatility")
    expected = (
        "plausible" if importance == "high" and hours_from_now <= 24 else "unlikely"
    )
    assert high_vol.likelihood == expected


@pytest.mark.parametrize(
    "event_type",
    [
        "economic_release",
        "central_bank_event",
        "options_expiry",
        "major_earnings",
        "market_holiday",
        "volatility_window",
    ],
)
def test_low_liquidity_likelihood_across_every_known_event_type(
    event_type: str,
) -> None:
    facts = make_daily_planning_facts()
    event = make_macro_event(event_type=event_type)
    facts = replace(facts, evidence=DailyPlanningEvidenceInput(macro_events=(event,)))
    scenarios = build_scenario_assessments(facts)
    low_liquidity = next(s for s in scenarios if s.scenario_type == "low_liquidity")
    expected = "plausible" if event_type == "market_holiday" else "unlikely"
    assert low_liquidity.likelihood == expected


@pytest.mark.parametrize("include_second_opportunity", [False, True])
def test_dominant_regime_with_one_or_two_opportunities(
    include_second_opportunity: bool,
) -> None:
    facts = make_daily_planning_facts(
        include_second_opportunity=include_second_opportunity
    )
    scenarios = build_scenario_assessments(facts)
    assert len(scenarios) == 5
