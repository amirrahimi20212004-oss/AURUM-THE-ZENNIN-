"""`operator.operator_intelligence.opportunities` tests -- pure, no
database.
"""

import itertools
from dataclasses import replace
from decimal import Decimal

import pytest

from aurum_core.operator.operator_intelligence.facts import OperatorFacts
from aurum_core.operator.operator_intelligence.opportunities import (
    build_opportunity_overview,
    build_published_opportunity_view,
    build_published_opportunity_views,
)
from support.operator_intelligence_fixtures import (
    make_edge_health,
    make_empty_facts,
    make_full_facts,
    make_ranking,
)

D = Decimal


def test_build_published_opportunity_view_raises_for_unknown_allocation_id() -> None:
    facts = make_full_facts()
    with pytest.raises(LookupError):
        build_published_opportunity_view(facts, allocation_id="not-a-real-id")


def test_build_published_opportunity_view_returns_matching_fields() -> None:
    facts = make_full_facts()
    allocation = facts.allocations[0]
    view = build_published_opportunity_view(
        facts, allocation_id=allocation.allocation_id
    )
    assert view.opportunity_id == allocation.opportunity_id
    assert view.edge_id == allocation.edge_id
    assert view.rank == allocation.rank
    assert view.allocation_score == allocation.allocation_score
    assert view.recommended_weight == allocation.recommended_weight
    assert view.normalized_weight == allocation.normalized_weight


def test_build_published_opportunity_view_edge_fields_populated() -> None:
    facts = make_full_facts()
    allocation = facts.allocations[0]
    view = build_published_opportunity_view(
        facts, allocation_id=allocation.allocation_id
    )
    assert view.edge_type == "correlation"
    assert view.regime_context == "trend"


def test_build_published_opportunity_view_ranking_confidence_present() -> None:
    facts = make_full_facts(include_ranking=True)
    allocation = facts.allocations[0]
    view = build_published_opportunity_view(
        facts, allocation_id=allocation.allocation_id
    )
    assert view.ranking_confidence == D("0.7")


def test_build_published_opportunity_view_ranking_confidence_none_when_missing() -> (
    None
):
    facts = make_full_facts(include_ranking=False)
    allocation = facts.allocations[0]
    view = build_published_opportunity_view(
        facts, allocation_id=allocation.allocation_id
    )
    assert view.ranking_confidence is None


def test_build_published_opportunity_view_edge_health_score_present() -> None:
    facts = make_full_facts()
    allocation = facts.allocations[0]
    view = build_published_opportunity_view(
        facts, allocation_id=allocation.allocation_id
    )
    assert view.edge_health_score == D("0.7")


def test_build_published_opportunity_view_validation_outcome_present() -> None:
    facts = make_full_facts(validation_outcome="validated")
    allocation = facts.allocations[0]
    view = build_published_opportunity_view(
        facts, allocation_id=allocation.allocation_id
    )
    assert view.validation_outcome == "validated"
    assert view.validation_study_id is not None


def test_build_published_opportunity_view_validation_none_when_missing() -> None:
    facts = make_full_facts(include_validation=False)
    allocation = facts.allocations[0]
    view = build_published_opportunity_view(
        facts, allocation_id=allocation.allocation_id
    )
    assert view.validation_outcome is None
    assert view.validation_study_id is None


def test_build_published_opportunity_view_edge_type_unknown_when_missing_edge() -> None:
    facts = make_full_facts()
    allocation = facts.allocations[0]
    stripped_facts = OperatorFacts(
        as_of=facts.as_of,
        allocation_set=facts.allocation_set,
        allocations=facts.allocations,
        allocation_constraints=facts.allocation_constraints,
        risk_review=facts.risk_review,
        risk_violations=facts.risk_violations,
        risk_decision=facts.risk_decision,
        decision=facts.decision,
        opportunities=facts.opportunities,
        opportunity_rankings=facts.opportunity_rankings,
        edges={},
        edge_health={},
        opportunity_validations=facts.opportunity_validations,
        evidence=facts.evidence,
    )
    view = build_published_opportunity_view(
        stripped_facts, allocation_id=allocation.allocation_id
    )
    assert view.edge_type == "unknown"
    assert view.regime_context is None


def test_build_published_opportunity_views_empty_for_empty_facts() -> None:
    views = build_published_opportunity_views(make_empty_facts())
    assert views == ()


def test_build_published_opportunity_views_sorted_by_rank() -> None:
    facts = make_full_facts(include_second_opportunity=True)
    views = build_published_opportunity_views(facts)
    assert len(views) == 2
    ranks = [v.rank for v in views]
    assert ranks == sorted(ranks)


def test_build_opportunity_overview_totals_from_allocation_set() -> None:
    facts = make_full_facts()
    assert facts.allocation_set is not None
    overview = build_opportunity_overview(facts)
    assert (
        overview.total_considered == facts.allocation_set.total_opportunities_considered
    )
    assert (
        overview.total_allocated == facts.allocation_set.total_opportunities_allocated
    )


def test_build_opportunity_overview_totals_zero_when_no_allocation_set() -> None:
    overview = build_opportunity_overview(make_empty_facts())
    assert overview.total_considered == 0
    assert overview.total_allocated == 0


def test_build_opportunity_overview_published_opportunities_populated() -> None:
    facts = make_full_facts()
    overview = build_opportunity_overview(facts)
    assert len(overview.published_opportunities) == 1


def test_build_opportunity_overview_average_allocation_score_computed() -> None:
    facts = make_full_facts()
    overview = build_opportunity_overview(facts)
    assert overview.average_allocation_score == D("0.8")


def test_build_opportunity_overview_average_none_when_no_opportunities() -> None:
    overview = build_opportunity_overview(make_empty_facts())
    assert overview.average_allocation_score is None
    assert overview.average_ranking_confidence is None


def test_build_opportunity_overview_average_ranking_confidence_none_when_missing() -> (
    None
):
    facts = make_full_facts(include_ranking=False)
    overview = build_opportunity_overview(facts)
    assert overview.average_ranking_confidence is None


def test_build_opportunity_overview_average_ranking_confidence_computed() -> None:
    facts = make_full_facts(include_ranking=True)
    overview = build_opportunity_overview(facts)
    assert overview.average_ranking_confidence == D("0.7")


# --- extended boundary / combinatorial coverage -------------------------------------------------


def test_build_published_opportunity_view_raises_message_contains_id() -> None:
    facts = make_full_facts()
    with pytest.raises(LookupError, match="bogus-id"):
        build_published_opportunity_view(facts, allocation_id="bogus-id")


def test_build_published_opportunity_views_two_opportunities_true_rank_order() -> None:
    facts = make_full_facts(include_second_opportunity=True)
    allocations = list(facts.allocations)
    reordered = (
        replace(allocations[0], rank=2),
        replace(allocations[1], rank=1),
    )
    facts = replace(facts, allocations=reordered)
    views = build_published_opportunity_views(facts)
    assert [v.opportunity_id for v in views] == [
        reordered[1].opportunity_id,
        reordered[0].opportunity_id,
    ]
    assert [v.rank for v in views] == [1, 2]


@pytest.mark.parametrize(
    "validation_outcome", ["validated", "conditionally_validated", "rejected"]
)
def test_build_published_opportunity_view_validation_outcome_matches(
    validation_outcome: str,
) -> None:
    facts = make_full_facts(validation_outcome=validation_outcome)
    allocation = facts.allocations[0]
    view = build_published_opportunity_view(
        facts, allocation_id=allocation.allocation_id
    )
    assert view.validation_outcome == validation_outcome


def test_build_published_opportunity_view_edge_health_score_none_when_health_missing() -> (
    None
):
    facts = make_full_facts()
    allocation = facts.allocations[0]
    stripped = replace(facts, edge_health={})
    view = build_published_opportunity_view(
        stripped, allocation_id=allocation.allocation_id
    )
    assert view.edge_health_score is None


def test_build_opportunity_overview_average_allocation_score_over_distinct_scores() -> (
    None
):
    facts = make_full_facts(include_second_opportunity=True)
    allocations = list(facts.allocations)
    updated = (
        replace(allocations[0], allocation_score=D("1.0")),
        replace(allocations[1], allocation_score=D("0.4")),
    )
    facts = replace(facts, allocations=updated)
    overview = build_opportunity_overview(facts)
    assert overview.average_allocation_score == D("0.7")


def test_build_opportunity_overview_average_ranking_confidence_ignores_missing_ranking() -> (
    None
):
    facts = make_full_facts(include_second_opportunity=True, include_ranking=True)
    opportunity_ids = list(facts.opportunities.keys())
    partial = dict(facts.opportunity_rankings)
    del partial[opportunity_ids[1]]
    facts = replace(facts, opportunity_rankings=partial)
    overview = build_opportunity_overview(facts)
    assert overview.average_ranking_confidence == D("0.7")


def test_build_opportunity_overview_published_opportunities_count_for_two() -> None:
    facts = make_full_facts(include_second_opportunity=True)
    overview = build_opportunity_overview(facts)
    assert len(overview.published_opportunities) == 2


def test_build_published_opportunity_view_edge_type_and_regime_for_second_opportunity() -> (
    None
):
    facts = make_full_facts(include_second_opportunity=True)
    second_allocation = facts.allocations[1]
    view = build_published_opportunity_view(
        facts, allocation_id=second_allocation.allocation_id
    )
    assert view.edge_type == "correlation"
    assert view.regime_context == "trend"


def test_build_published_opportunity_view_recommended_and_normalized_weight_distinct() -> (
    None
):
    facts = make_full_facts()
    allocation = facts.allocations[0]
    updated = replace(
        allocation, recommended_weight=D("0.5"), normalized_weight=D("0.45")
    )
    facts = replace(facts, allocations=(updated,))
    view = build_published_opportunity_view(facts, allocation_id=updated.allocation_id)
    assert view.recommended_weight == D("0.5")
    assert view.normalized_weight == D("0.45")


def test_build_opportunity_overview_total_considered_and_allocated_from_set() -> None:
    facts = make_full_facts()
    assert facts.allocation_set is not None
    updated_set = replace(
        facts.allocation_set,
        total_opportunities_considered=10,
        total_opportunities_allocated=3,
    )
    facts = replace(facts, allocation_set=updated_set)
    overview = build_opportunity_overview(facts)
    assert overview.total_considered == 10
    assert overview.total_allocated == 3


def test_build_published_opportunity_views_empty_when_allocations_empty_but_set_exists() -> (
    None
):
    facts = make_full_facts()
    stripped = replace(facts, allocations=())
    views = build_published_opportunity_views(stripped)
    assert views == ()


def test_build_published_opportunity_view_ranking_confidence_matches_custom_value() -> (
    None
):
    facts = make_full_facts()
    opportunity_id = next(iter(facts.opportunities))
    edge_id = facts.allocations[0].edge_id
    custom_ranking = make_ranking(
        opportunity_id=opportunity_id, edge_id=edge_id, confidence=D("0.42")
    )
    facts = replace(facts, opportunity_rankings={opportunity_id: custom_ranking})
    view = build_published_opportunity_view(
        facts, allocation_id=facts.allocations[0].allocation_id
    )
    assert view.ranking_confidence == D("0.42")


def test_build_published_opportunity_view_edge_health_score_matches_custom_value() -> (
    None
):
    facts = make_full_facts()
    edge_id = facts.allocations[0].edge_id
    custom_health = make_edge_health(edge_id=edge_id, health_score=D("0.33"))
    facts = replace(facts, edge_health={edge_id: custom_health})
    view = build_published_opportunity_view(
        facts, allocation_id=facts.allocations[0].allocation_id
    )
    assert view.edge_health_score == D("0.33")


@pytest.mark.parametrize(
    "include_ranking,include_validation",
    list(itertools.product([False, True], repeat=2)),
)
def test_published_opportunity_view_optional_fields_combinatorial(
    include_ranking: bool, include_validation: bool
) -> None:
    facts = make_full_facts(
        include_ranking=include_ranking, include_validation=include_validation
    )
    allocation = facts.allocations[0]
    view = build_published_opportunity_view(
        facts, allocation_id=allocation.allocation_id
    )
    assert (view.ranking_confidence is not None) is include_ranking
    assert (view.validation_outcome is not None) is include_validation
    assert (view.validation_study_id is not None) is include_validation
