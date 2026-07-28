"""`operator.daily_planning.priority` tests -- pure, no database. Every
`DailyPlanningFacts` here is hand-built via `support
.daily_planning_fixtures` -- no DB round-trip is needed to exercise the
priority engine's own closed-form logic.
"""

import itertools
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest

from aurum_core.operator.daily_planning.facts import DailyPlanningEvidenceInput
from aurum_core.operator.daily_planning.priority import (
    ALL_PRIORITY_LEVELS,
    compute_priority_assessment,
    compute_priority_assessments,
)
from support.daily_planning_fixtures import (
    NOW,
    make_daily_planning_facts,
    make_macro_event,
    with_operator_facts,
)

D = Decimal


def test_all_five_priority_levels_registered() -> None:
    assert {"critical", "high", "medium", "low", "watch"} == ALL_PRIORITY_LEVELS


# --- validation tier -------------------------------------------------


@pytest.mark.parametrize(
    "validation_outcome,expected_tier",
    [
        ("validated", 0),
        ("conditionally_validated", 1),
        ("rejected", 3),
    ],
)
def test_validation_tier_by_outcome(
    validation_outcome: str, expected_tier: int
) -> None:
    facts = make_daily_planning_facts(validation_outcome=validation_outcome)
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert assessment.validation_tier == expected_tier


def test_validation_tier_missing_is_two() -> None:
    facts = make_daily_planning_facts(include_validation=False)
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert assessment.validation_tier == 2


# --- edge health tier -------------------------------------------------


@pytest.mark.parametrize(
    "health_score,expected_tier",
    [
        (D("1.0"), 0),
        (D("0.8"), 0),
        (D("0.79"), 1),
        (D("0.5"), 1),
        (D("0.49"), 2),
        (D("0.0"), 2),
    ],
)
def test_edge_health_tier_boundary(health_score: Decimal, expected_tier: int) -> None:
    facts = make_daily_planning_facts()
    edge_id = facts.operator_snapshot.facts.allocations[0].edge_id
    old_health = facts.operator_snapshot.facts.edge_health[edge_id]
    new_health = {edge_id: replace(old_health, health_score=health_score)}
    facts = with_operator_facts(facts, edge_health=new_health)
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert assessment.edge_health_tier == expected_tier


def test_edge_health_tier_unknown_when_missing() -> None:
    facts = make_daily_planning_facts()
    facts = with_operator_facts(facts, edge_health={})
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert assessment.edge_health_tier == 3


# --- macro relevance / time sensitivity -------------------------------------------------


@pytest.mark.parametrize(
    "hours_from_now,expected_macro_tier,expected_time_sensitivity",
    [
        (1, 0, "immediate"),
        (24, 0, "immediate"),
        (25, 1, "this_week"),
        (24 * 7, 1, "this_week"),
        (24 * 8, 1, "none"),
    ],
)
def test_macro_relevance_and_time_sensitivity_boundary(
    hours_from_now: int, expected_macro_tier: int, expected_time_sensitivity: str
) -> None:
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    event = make_macro_event(
        scheduled_at=NOW + timedelta(hours=hours_from_now),
        relevant_assets=("XAU/USD",),
    )
    evidence = DailyPlanningEvidenceInput(
        macro_events=(event,),
        opportunity_assets={opportunity_id: "XAU/USD"},
    )
    facts = replace(facts, evidence=evidence)
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert assessment.macro_relevance_tier == expected_macro_tier
    assert assessment.time_sensitivity == expected_time_sensitivity


def test_macro_relevance_tier_far_when_no_asset_classified() -> None:
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    event = make_macro_event(scheduled_at=NOW, relevant_assets=("XAU/USD",))
    evidence = DailyPlanningEvidenceInput(macro_events=(event,))
    facts = replace(facts, evidence=evidence)
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert assessment.macro_relevance_tier == 2
    assert assessment.time_sensitivity == "none"


def test_macro_relevance_tier_far_when_asset_not_referenced_by_any_event() -> None:
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    event = make_macro_event(scheduled_at=NOW, relevant_assets=("EUR/USD",))
    evidence = DailyPlanningEvidenceInput(
        macro_events=(event,), opportunity_assets={opportunity_id: "XAU/USD"}
    )
    facts = replace(facts, evidence=evidence)
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert assessment.macro_relevance_tier == 2


def test_nearest_relevant_macro_event_chosen_when_multiple_exist() -> None:
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    near_event = make_macro_event(
        macro_event_id="near", scheduled_at=NOW + timedelta(hours=1)
    )
    far_event = make_macro_event(
        macro_event_id="far", scheduled_at=NOW + timedelta(days=30)
    )
    evidence = DailyPlanningEvidenceInput(
        macro_events=(far_event, near_event),
        opportunity_assets={opportunity_id: "XAU/USD"},
    )
    facts = replace(facts, evidence=evidence)
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert assessment.time_sensitivity == "immediate"


# --- priority level decision tree -------------------------------------------------


@pytest.mark.parametrize(
    "validation_tier,risk_tier,edge_health_tier,expected_level",
    [
        (0, 0, 0, "critical"),
        (0, 0, 1, "high"),
        (1, 0, 0, "high"),
        (1, 0, 1, "high"),
        (2, 0, 0, "watch"),
        (2, 0, 2, "watch"),
        (0, 0, 2, "medium"),
        (1, 0, 2, "medium"),
        (3, 0, 0, "low"),
        (0, 1, 0, "low"),
        (1, 1, 0, "low"),
        (2, 1, 0, "low"),
    ],
)
def test_priority_level_decision_tree(
    validation_tier: int, risk_tier: int, edge_health_tier: int, expected_level: str
) -> None:
    from aurum_core.operator.daily_planning.priority import _priority_level

    assert (
        _priority_level(
            validation_tier=validation_tier,
            risk_tier=risk_tier,
            edge_health_tier=edge_health_tier,
        )
        == expected_level
    )


def test_priority_level_never_uses_a_weighted_sum() -> None:
    """A regression guard against ever reintroducing weighted scoring:
    two facts combinations with the *same sum* of tiers but different
    individual tiers must not be guaranteed the same level (proving the
    decision is not `sum(tiers) < threshold`)."""
    from aurum_core.operator.daily_planning.priority import _priority_level

    # validation_tier=0, edge_health_tier=2 -> sum 2 -> "medium"
    level_a = _priority_level(validation_tier=0, risk_tier=0, edge_health_tier=2)
    # validation_tier=1, edge_health_tier=1 -> sum 2 -> "high"
    level_b = _priority_level(validation_tier=1, risk_tier=0, edge_health_tier=1)
    assert level_a != level_b


# --- compute_priority_assessments (the full engine) -------------------------------------------------


def test_compute_priority_assessments_single_opportunity_rank_one() -> None:
    facts = make_daily_planning_facts()
    assessments = compute_priority_assessments(facts)
    assert len(assessments) == 1
    assert assessments[0].priority_rank == 1


def test_compute_priority_assessments_empty_when_no_opportunities() -> None:
    facts = make_daily_planning_facts(empty=True)
    assessments = compute_priority_assessments(facts)
    assert assessments == ()


def test_compute_priority_assessments_risk_tier_zero_when_no_violations() -> None:
    facts = make_daily_planning_facts()
    assessments = compute_priority_assessments(facts)
    assert assessments[0].risk_tier == 0


def test_compute_priority_assessments_risk_tier_one_when_review_missing() -> None:
    facts = make_daily_planning_facts()
    facts = with_operator_facts(facts, risk_review=None, risk_decision=None)
    assessments = compute_priority_assessments(facts)
    assert assessments[0].risk_tier == 1


def test_compute_priority_assessments_risk_tier_one_when_violations_present() -> None:
    from support.operator_intelligence_fixtures import make_risk_violation

    facts = make_daily_planning_facts()
    risk_review = facts.operator_snapshot.facts.risk_review
    assert risk_review is not None
    violation = make_risk_violation(risk_review_id=risk_review.risk_review_id)
    facts = with_operator_facts(facts, risk_violations=(violation,))
    assessments = compute_priority_assessments(facts)
    assert assessments[0].risk_tier == 1


def test_compute_priority_assessments_two_opportunities_ranked_by_validation() -> None:
    facts = make_daily_planning_facts(
        include_second_opportunity=True, validation_outcome="validated"
    )
    opportunity_ids = list(facts.operator_snapshot.facts.opportunities.keys())
    validations = dict(facts.operator_snapshot.facts.opportunity_validations)
    from support.operator_intelligence_fixtures import make_validation_study

    validations[opportunity_ids[1]] = make_validation_study(
        target_id=opportunity_ids[1], outcome="rejected"
    )
    facts = with_operator_facts(facts, opportunity_validations=validations)

    assessments = compute_priority_assessments(facts)
    assert len(assessments) == 2
    assert assessments[0].opportunity_id == opportunity_ids[0]
    assert assessments[1].opportunity_id == opportunity_ids[1]
    assert assessments[0].priority_rank == 1
    assert assessments[1].priority_rank == 2


def test_compute_priority_assessments_ranks_are_1_based_and_contiguous() -> None:
    facts = make_daily_planning_facts(include_second_opportunity=True)
    assessments = compute_priority_assessments(facts)
    ranks = sorted(a.priority_rank for a in assessments)
    assert ranks == list(range(1, len(assessments) + 1))


def test_compute_priority_assessments_sort_key_matches_priority_rank_order() -> None:
    facts = make_daily_planning_facts(include_second_opportunity=True)
    assessments = compute_priority_assessments(facts)
    sort_keys = [a.sort_key for a in assessments]
    assert sort_keys == sorted(sort_keys)


def test_compute_priority_assessments_opportunity_id_is_final_tiebreaker() -> None:
    """Two opportunities with *identical* facts (same validation/risk/
    edge-health/ranking/macro tiers) must still resolve to a strict,
    deterministic order via the final `opportunity_id` tuple component,
    never an arbitrary/insertion-order tie -- since every tier is equal
    here, the order must be exactly alphabetical by `opportunity_id`."""
    facts = make_daily_planning_facts(include_second_opportunity=True)
    assessments = compute_priority_assessments(facts)
    ids = [a.opportunity_id for a in assessments]
    assert ids == sorted(ids)


def test_compute_priority_assessments_reproducible_across_calls() -> None:
    facts = make_daily_planning_facts(include_second_opportunity=True)
    first = compute_priority_assessments(facts)
    second = compute_priority_assessments(facts)
    assert first == second


def test_reasoning_string_contains_every_tier_component() -> None:
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert "validation=" in assessment.reasoning
    assert "risk_tier=" in assessment.reasoning
    assert "edge_health_tier=" in assessment.reasoning
    assert "ranking_position=" in assessment.reasoning
    assert "macro_relevance_tier=" in assessment.reasoning
    assert "time_sensitivity=" in assessment.reasoning


@pytest.mark.parametrize(
    "validation_outcome,risk_review_missing,health_score",
    list(
        itertools.product(
            ("validated", "conditionally_validated", "rejected"),
            (False, True),
            (D("0.9"), D("0.3")),
        )
    ),
)
def test_priority_assessment_cross_product_never_raises(
    validation_outcome: str, risk_review_missing: bool, health_score: Decimal
) -> None:
    """A broad cross-product smoke test across the three most
    governance-critical inputs -- every combination must resolve to a
    valid, registered `PriorityLevel`, never raise."""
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
    assessments = compute_priority_assessments(facts)
    assert len(assessments) == 1
    assert assessments[0].priority_level in ALL_PRIORITY_LEVELS


# --- full cross-product: independently re-derived priority_level and sort_key ------------------

_VALIDATION_TIER_BY_OUTCOME = {
    "validated": 0,
    "conditionally_validated": 1,
    "rejected": 3,
}
_HEALTH_TIER_BY_SCORE = {
    D("0.9"): 0,
    D("0.6"): 1,
    D("0.2"): 2,
}


def _expected_priority_level(
    validation_tier: int, risk_tier: int, edge_health_tier: int
) -> str:
    if risk_tier > 0 or validation_tier == 3:
        return "low"
    if validation_tier == 0 and edge_health_tier == 0:
        return "critical"
    if validation_tier <= 1 and edge_health_tier <= 1:
        return "high"
    if validation_tier == 2:
        return "watch"
    return "medium"


@pytest.mark.parametrize(
    "validation_outcome,risk_review_missing,health_score",
    list(
        itertools.product(
            _VALIDATION_TIER_BY_OUTCOME.keys(),
            (False, True),
            _HEALTH_TIER_BY_SCORE.keys(),
        )
    ),
)
def test_priority_level_full_cross_product_matches_independent_derivation(
    validation_outcome: str, risk_review_missing: bool, health_score: Decimal
) -> None:
    """Independently re-derives the expected `priority_level` from each
    dimension's own known tier mapping, covering all 18 points of the
    (validation x risk x edge-health) space in one pass -- catches any
    hidden coupling or drift between `priority.py`'s own internal tier
    computation and its decision tree that isolated tests would miss."""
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
    assessments = compute_priority_assessments(facts)
    assessment = assessments[0]

    expected_validation_tier = _VALIDATION_TIER_BY_OUTCOME[validation_outcome]
    expected_risk_tier = 1 if risk_review_missing else 0
    expected_health_tier = _HEALTH_TIER_BY_SCORE[health_score]

    assert assessment.validation_tier == expected_validation_tier
    assert assessment.risk_tier == expected_risk_tier
    assert assessment.edge_health_tier == expected_health_tier
    assert assessment.priority_level == _expected_priority_level(
        expected_validation_tier, expected_risk_tier, expected_health_tier
    )


@pytest.mark.parametrize(
    "validation_outcome,health_score,relevant",
    list(
        itertools.product(
            _VALIDATION_TIER_BY_OUTCOME.keys(),
            _HEALTH_TIER_BY_SCORE.keys(),
            (True, False),
        )
    ),
)
def test_priority_level_unaffected_by_macro_relevance_dimension(
    validation_outcome: str, health_score: Decimal, relevant: bool
) -> None:
    """`priority_level` is a fixed decision tree over validation/risk/
    edge-health only (`priority.py`'s own module docstring: "Portfolio
    constraints"/"Decision authorisation" are deliberately excluded,
    and macro relevance/time sensitivity feed `sort_key`/`WatchlistEntry
    .time_sensitivity` only, never `priority_level` itself) -- this
    18-point x 2 cross-product proves that exclusion holds for every
    validation/edge-health combination, whether or not a relevant macro
    event exists."""
    facts = make_daily_planning_facts(validation_outcome=validation_outcome)
    edge_id = facts.operator_snapshot.facts.allocations[0].edge_id
    old_health = facts.operator_snapshot.facts.edge_health[edge_id]
    facts = with_operator_facts(
        facts, edge_health={edge_id: replace(old_health, health_score=health_score)}
    )
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    event = make_macro_event(
        scheduled_at=NOW + timedelta(hours=1),
        relevant_assets=("XAU/USD",) if relevant else ("EUR/USD",),
    )
    evidence = DailyPlanningEvidenceInput(
        macro_events=(event,), opportunity_assets={opportunity_id: "XAU/USD"}
    )
    facts = replace(facts, evidence=evidence)

    with_event = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    without_event = compute_priority_assessment(
        replace(facts, evidence=DailyPlanningEvidenceInput()),
        opportunity_id=opportunity_id,
        risk_tier=0,
    )
    assert with_event.priority_level == without_event.priority_level


@pytest.mark.parametrize(
    "hours_from_now,relevant",
    list(
        itertools.product(
            (1, 12, 24, 25, 48, 24 * 7, 24 * 8, 24 * 30),
            (True, False),
        )
    ),
)
def test_macro_and_relevance_cross_product_never_raises(
    hours_from_now: int, relevant: bool
) -> None:
    """A broad cross-product over the macro-event timing/relevance
    space -- every combination must resolve to a registered macro tier
    and time-sensitivity value, never raise."""
    facts = make_daily_planning_facts()
    opportunity_id = next(iter(facts.operator_snapshot.facts.opportunities))
    event = make_macro_event(
        scheduled_at=NOW + timedelta(hours=hours_from_now),
        relevant_assets=("XAU/USD",) if relevant else ("EUR/USD",),
    )
    evidence = DailyPlanningEvidenceInput(
        macro_events=(event,),
        opportunity_assets={opportunity_id: "XAU/USD"},
    )
    facts = replace(facts, evidence=evidence)
    assessment = compute_priority_assessment(
        facts, opportunity_id=opportunity_id, risk_tier=0
    )
    assert assessment.macro_relevance_tier in (0, 1, 2)
    assert assessment.time_sensitivity in ("immediate", "this_week", "none")
    if not relevant:
        assert assessment.macro_relevance_tier == 2
        assert assessment.time_sensitivity == "none"
