"""`operator.daily_planning.facts` tests -- pure aspects only (the
`DailyPlanningEvidenceInput`/`MacroEvent` dataclasses and the known-
vocabulary constants). `gather_daily_planning_facts` itself is
DB-dependent and covered by `test_operator_daily_planning_generation.py`
/`test_operator_daily_planning_snapshot.py`'s own end-to-end tests.
"""

from datetime import UTC, datetime

from aurum_core.operator.daily_planning.facts import (
    KNOWN_MACRO_EVENT_TYPES,
    MACRO_EVENT_IMPORTANCE_LEVELS,
    DailyPlanningEvidenceInput,
    MacroEvent,
)


def test_known_macro_event_types_registered() -> None:
    assert {
        "economic_release",
        "central_bank_event",
        "options_expiry",
        "major_earnings",
        "market_holiday",
        "volatility_window",
    } == KNOWN_MACRO_EVENT_TYPES


def test_macro_event_importance_levels_registered() -> None:
    assert {"high", "medium", "low"} == MACRO_EVENT_IMPORTANCE_LEVELS


def test_daily_planning_evidence_input_defaults_are_empty() -> None:
    evidence = DailyPlanningEvidenceInput()
    assert evidence.macro_events == ()
    assert evidence.opportunity_assets == {}
    assert evidence.opportunity_directions == {}
    assert evidence.trigger_zones == {}
    assert evidence.market_data_freshness_minutes is None


def test_daily_planning_evidence_input_defaults_are_independent_instances() -> None:
    """A regression guard against a shared-mutable-default bug -- two
    separately constructed defaults must never be the same dict object,
    since mutating one must never affect the other."""
    first = DailyPlanningEvidenceInput()
    second = DailyPlanningEvidenceInput()
    assert first.opportunity_assets is not second.opportunity_assets
    assert first.opportunity_directions is not second.opportunity_directions
    assert first.trigger_zones is not second.trigger_zones


def test_daily_planning_evidence_input_fields_populated() -> None:
    event = MacroEvent(
        macro_event_id="m1",
        event_type="central_bank_event",
        description="test",
        scheduled_at=datetime.now(UTC),
        importance="high",
        relevant_assets=("XAU/USD",),
        expected_impact="impact",
    )
    evidence = DailyPlanningEvidenceInput(
        macro_events=(event,),
        opportunity_assets={"opp-1": "XAU/USD"},
        opportunity_directions={"opp-1": "long"},
        trigger_zones={"opp-1": "1900-1920"},
        market_data_freshness_minutes=5,
    )
    assert evidence.macro_events == (event,)
    assert evidence.opportunity_assets == {"opp-1": "XAU/USD"}
    assert evidence.opportunity_directions == {"opp-1": "long"}
    assert evidence.trigger_zones == {"opp-1": "1900-1920"}
    assert evidence.market_data_freshness_minutes == 5


def test_macro_event_optional_fields_default_to_none() -> None:
    event = MacroEvent(
        macro_event_id="m1",
        event_type="market_holiday",
        description="test",
        scheduled_at=datetime.now(UTC),
        importance="low",
        relevant_assets=(),
        expected_impact="none",
    )
    assert event.historical_context is None
    assert event.supporting_evidence is None


def test_macro_event_frozen_and_hashable_fields_equal() -> None:
    at = datetime.now(UTC)
    first = MacroEvent(
        macro_event_id="m1",
        event_type="market_holiday",
        description="test",
        scheduled_at=at,
        importance="low",
        relevant_assets=("XAU/USD",),
        expected_impact="none",
    )
    second = MacroEvent(
        macro_event_id="m1",
        event_type="market_holiday",
        description="test",
        scheduled_at=at,
        importance="low",
        relevant_assets=("XAU/USD",),
        expected_impact="none",
    )
    assert first == second
