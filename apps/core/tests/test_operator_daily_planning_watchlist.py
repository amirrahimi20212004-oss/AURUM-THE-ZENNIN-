"""`operator.daily_planning.watchlist` tests -- pure, no database."""

import itertools
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.repository import WatchlistEntry
from aurum_core.operator.daily_planning.watchlist import (
    build_watchlist,
    build_watchlist_entry_drafts,
)
from support.daily_planning_fixtures import (
    make_daily_planning_facts,
    with_operator_facts,
)

D = Decimal


def test_build_watchlist_entry_drafts_single_opportunity() -> None:
    facts = make_daily_planning_facts()
    drafts = build_watchlist_entry_drafts(facts)
    assert len(drafts) == 1


def test_build_watchlist_entry_drafts_empty_when_no_opportunities() -> None:
    facts = make_daily_planning_facts(empty=True)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts == ()


def test_draft_asset_defaults_to_unclassified() -> None:
    facts = make_daily_planning_facts()
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].asset == "unclassified"


def test_draft_direction_defaults_to_unclassified() -> None:
    facts = make_daily_planning_facts()
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].direction == "unclassified"


def test_draft_asset_reflects_caller_supplied_evidence() -> None:
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    evidence = DailyPlanningEvidenceInput(
        opportunity_assets={opportunity_id: "XAU/USD"},
        opportunity_directions={opportunity_id: "long"},
    )
    facts = replace(facts, evidence=evidence)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].asset == "XAU/USD"
    assert drafts[0].direction == "long"


def test_draft_trigger_zone_none_by_default() -> None:
    facts = make_daily_planning_facts()
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].trigger_zone is None


def test_draft_trigger_zone_reflects_caller_supplied_evidence() -> None:
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    evidence = DailyPlanningEvidenceInput(trigger_zones={opportunity_id: "1900-1920"})
    facts = replace(facts, evidence=evidence)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].trigger_zone == "1900-1920"


def test_draft_edge_id_matches_allocation() -> None:
    facts = make_daily_planning_facts()
    allocation = facts.operator_snapshot.facts.allocations[0]
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].edge_id == allocation.edge_id


def test_draft_research_confidence_matches_ranking() -> None:
    facts = make_daily_planning_facts(include_ranking=True)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].research_confidence == D("0.7")


def test_draft_research_confidence_none_when_no_ranking() -> None:
    facts = make_daily_planning_facts(include_ranking=False)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].research_confidence is None


def test_draft_validation_confidence_matches_validation_study() -> None:
    facts = make_daily_planning_facts(include_validation=True)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].validation_confidence == D("0.8")


def test_draft_validation_confidence_none_when_no_validation() -> None:
    facts = make_daily_planning_facts(include_validation=False)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].validation_confidence is None


@pytest.mark.parametrize(
    "risk_outcome,expected_risk_status",
    [
        ("approved", "clear"),
        ("approved_with_warnings", "clear"),
    ],
)
def test_draft_risk_status_clear_when_no_violations(
    risk_outcome: str, expected_risk_status: str
) -> None:
    facts = make_daily_planning_facts(risk_outcome=risk_outcome)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].risk_status == expected_risk_status


def test_draft_risk_status_elevated_when_review_missing() -> None:
    facts = make_daily_planning_facts()
    facts = with_operator_facts(facts, risk_review=None, risk_decision=None)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].risk_status == "elevated"


def test_draft_activation_conditions_mentions_ranking_position() -> None:
    facts = make_daily_planning_facts()
    drafts = build_watchlist_entry_drafts(facts)
    assert "Ranked #1" in drafts[0].activation_conditions


def test_draft_invalidation_conditions_nonempty() -> None:
    facts = make_daily_planning_facts()
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].invalidation_conditions


@pytest.mark.parametrize(
    "validation_tier_outcome,expected_readiness",
    [
        # Default fixture edge health (0.7) falls in the "moderate"
        # tier (1, not 0 -- the strong floor is 0.8), so even a clean
        # "validated" outcome tops out at "ready_with_warnings" here,
        # never "ready" (that requires edge_health_tier == 0 too).
        ("validated", "ready_with_warnings"),
        ("conditionally_validated", "ready_with_warnings"),
        # validation_tier == 3 (rejected) hits the `not_ready` branch
        # directly -- it never reaches the `limited` branch at all.
        ("rejected", "not_ready"),
    ],
)
def test_draft_readiness_level_by_validation_outcome(
    validation_tier_outcome: str, expected_readiness: str
) -> None:
    facts = make_daily_planning_facts(validation_outcome=validation_tier_outcome)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].readiness_level == expected_readiness


def test_draft_readiness_level_ready_when_edge_health_also_strong() -> None:
    facts = make_daily_planning_facts(validation_outcome="validated")
    edge_id = facts.operator_snapshot.facts.allocations[0].edge_id
    old_health = facts.operator_snapshot.facts.edge_health[edge_id]
    facts = with_operator_facts(
        facts, edge_health={edge_id: replace(old_health, health_score=D("0.9"))}
    )
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].readiness_level == "ready"


def test_draft_readiness_level_not_ready_when_risk_elevated() -> None:
    facts = make_daily_planning_facts()
    facts = with_operator_facts(facts, risk_review=None, risk_decision=None)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].readiness_level == "not_ready"


def test_draft_readiness_level_limited_when_validation_missing() -> None:
    facts = make_daily_planning_facts(include_validation=False)
    drafts = build_watchlist_entry_drafts(facts)
    assert drafts[0].readiness_level == "limited"


# --- build_watchlist (the aggregate) -------------------------------------------------


def _make_entry(
    *, priority_level: str, opportunity_id: str = "opp-1"
) -> WatchlistEntry:
    return WatchlistEntry(
        watchlist_entry_id=f"we-{opportunity_id}",
        daily_plan_version_id="plan-1",
        opportunity_id=opportunity_id,
        edge_id="edge-1",
        asset="XAU/USD",
        direction="long",
        priority_rank=1,
        priority_level=priority_level,
        readiness_level="ready",
        activation_conditions="conditions",
        trigger_zone=None,
        research_confidence=None,
        validation_confidence=None,
        risk_status="clear",
        time_sensitivity="none",
        invalidation_conditions="invalidation",
        created_at=datetime.now(UTC),
    )


def test_build_watchlist_empty() -> None:
    watchlist = build_watchlist(())
    assert watchlist.total_count == 0
    assert watchlist.critical_count == 0
    assert watchlist.high_count == 0
    assert watchlist.medium_count == 0
    assert watchlist.low_count == 0
    assert watchlist.watch_count == 0


def test_build_watchlist_counts_by_priority_level() -> None:
    entries = (
        _make_entry(priority_level="critical", opportunity_id="opp-1"),
        _make_entry(priority_level="critical", opportunity_id="opp-2"),
        _make_entry(priority_level="high", opportunity_id="opp-3"),
        _make_entry(priority_level="medium", opportunity_id="opp-4"),
        _make_entry(priority_level="low", opportunity_id="opp-5"),
        _make_entry(priority_level="watch", opportunity_id="opp-6"),
    )
    watchlist = build_watchlist(entries)
    assert watchlist.total_count == 6
    assert watchlist.critical_count == 2
    assert watchlist.high_count == 1
    assert watchlist.medium_count == 1
    assert watchlist.low_count == 1
    assert watchlist.watch_count == 1


def test_build_watchlist_entries_preserved_verbatim() -> None:
    entries = (_make_entry(priority_level="high"),)
    watchlist = build_watchlist(entries)
    assert watchlist.entries == entries


# --- full cross-product: draft field independence -------------------------------------------------


@pytest.mark.parametrize(
    "validation_outcome,risk_review_missing,has_asset,has_trigger_zone",
    list(
        itertools.product(
            ("validated", "conditionally_validated", "rejected"),
            (False, True),
            (False, True),
            (False, True),
        )
    ),
)
def test_draft_field_cross_product_never_raises(
    validation_outcome: str,
    risk_review_missing: bool,
    has_asset: bool,
    has_trigger_zone: bool,
) -> None:
    """A broad cross-product over validation outcome, risk-review
    presence, and caller-supplied evidence presence -- every combination
    must produce exactly one well-formed draft, never raise."""
    facts = make_daily_planning_facts(validation_outcome=validation_outcome)
    if risk_review_missing:
        facts = with_operator_facts(facts, risk_review=None, risk_decision=None)
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    evidence = DailyPlanningEvidenceInput(
        opportunity_assets={opportunity_id: "XAU/USD"} if has_asset else {},
        trigger_zones={opportunity_id: "1900-1920"} if has_trigger_zone else {},
    )
    facts = replace(facts, evidence=evidence)

    drafts = build_watchlist_entry_drafts(facts)
    assert len(drafts) == 1
    draft = drafts[0]
    assert (draft.asset != "unclassified") is has_asset
    assert (draft.trigger_zone is not None) is has_trigger_zone
    assert draft.risk_status == ("elevated" if risk_review_missing else "clear")
    assert draft.priority_rank == 1
    assert draft.invalidation_conditions
    assert draft.activation_conditions


def _expected_readiness_level(
    validation_tier: int, risk_tier: int, edge_health_tier: int
) -> str:
    if risk_tier > 0 or validation_tier == 3:
        return "not_ready"
    if validation_tier == 2 or edge_health_tier == 2:
        return "limited"
    if validation_tier == 0 and edge_health_tier == 0:
        return "ready"
    return "ready_with_warnings"


_VALIDATION_TIER_MAP = {
    "validated": 0,
    "conditionally_validated": 1,
    "rejected": 3,
}
_HEALTH_SCORE_TIER_MAP = {D("0.9"): 0, D("0.6"): 1, D("0.2"): 2}


@pytest.mark.parametrize(
    "validation_outcome,risk_review_missing,health_score",
    list(
        itertools.product(
            _VALIDATION_TIER_MAP.keys(), (False, True), _HEALTH_SCORE_TIER_MAP.keys()
        )
    ),
)
def test_readiness_level_full_cross_product_matches_independent_derivation(
    validation_outcome: str, risk_review_missing: bool, health_score: Decimal
) -> None:
    """Independently re-derives the expected `readiness_level` from
    each dimension's own known tier mapping, covering all 18 points of
    the (validation x risk x edge-health) space in one pass."""
    facts = make_daily_planning_facts(validation_outcome=validation_outcome)
    edge_id = facts.operator_snapshot.facts.allocations[0].edge_id
    old_health = facts.operator_snapshot.facts.edge_health[edge_id]
    overrides: dict[str, object] = {
        "edge_health": {edge_id: replace(old_health, health_score=health_score)}
    }
    if risk_review_missing:
        overrides["risk_review"] = None
        overrides["risk_decision"] = None
    facts = with_operator_facts(facts, **overrides)
    drafts = build_watchlist_entry_drafts(facts)

    expected_validation_tier = _VALIDATION_TIER_MAP[validation_outcome]
    expected_risk_tier = 1 if risk_review_missing else 0
    expected_health_tier = _HEALTH_SCORE_TIER_MAP[health_score]
    assert drafts[0].readiness_level == _expected_readiness_level(
        expected_validation_tier, expected_risk_tier, expected_health_tier
    )
