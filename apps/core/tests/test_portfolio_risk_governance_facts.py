"""`portfolio.risk_governance.facts.gather_allocation_set_facts` tests.
Requires a real Postgres with migrations applied. `rank_opportunities()`
and `register_allocation_set()` are each called exactly once for this
whole file (`[[aurum-test-isolation-pattern]]`) -- a single module-level
allocation set is reused across every test.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import register_allocation_set
from aurum_core.portfolio.risk_governance.facts import gather_allocation_set_facts
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "facts-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _build_pool(n: int = 4) -> tuple[str, ...]:
    opportunity_ids: list[str] = []
    for i in range(n):
        edge_id = _id("edge")
        register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.5") + D(str(i)) * D("0.05"),
            stability=D("0.5"),
            regime_consistency=D("0.6"),
            at=_NOW,
        )
        opportunity_id = _id("opp")
        register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
        evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
        opportunity_ids.append(opportunity_id)
    rank_opportunities(at=_NOW)
    return tuple(opportunity_ids)


_POOL_OPPORTUNITY_IDS = _build_pool(4)
_CYCLE = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS)
_ALLOCATION_SET_ID = _CYCLE.allocation_set.allocation_set_id


def test_gather_facts_raises_lookup_error_for_unknown_allocation_set() -> None:
    with pytest.raises(LookupError):
        gather_allocation_set_facts(f"nonexistent-{uuid4().hex[:12]}")


def test_gather_facts_returns_the_matching_allocation_set() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    assert facts.allocation_set.allocation_set_id == _ALLOCATION_SET_ID


def test_gather_facts_one_context_per_allocation_row() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    assert len(facts.allocation_contexts) == len(_CYCLE.allocations)


def test_gather_facts_each_context_opportunity_matches_its_allocation() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    for context in facts.allocation_contexts:
        assert context.opportunity.opportunity_id == context.allocation.opportunity_id


def test_gather_facts_snapshot_matches_the_allocation_sets_own_snapshot() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    assert facts.snapshot is not None
    assert (
        facts.snapshot.allocation_snapshot_id == _CYCLE.snapshot.allocation_snapshot_id
    )


def test_gather_facts_rankings_are_present_for_every_ranked_opportunity() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    for context in facts.allocation_contexts:
        assert context.ranking is not None
        assert context.ranking.opportunity_id == context.allocation.opportunity_id


def test_gather_facts_supporting_explanation_is_none_when_none_was_generated() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    for context in facts.allocation_contexts:
        assert context.allocation.supporting_explanation_id is None
        assert context.supporting_explanation is None


def test_gather_facts_allocation_context_weight_matches_allocation_row() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    by_id = {a.allocation_id: a for a in _CYCLE.allocations}
    for context in facts.allocation_contexts:
        original = by_id[context.allocation.allocation_id]
        assert context.allocation.normalized_weight == original.normalized_weight


def test_gather_facts_context_edge_id_matches_allocation_edge_id() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    for context in facts.allocation_contexts:
        assert context.ranking is not None
        assert context.ranking.edge_id == context.allocation.edge_id


def test_gather_facts_allocation_set_cash_reserve_weight_matches_original() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    assert (
        facts.allocation_set.cash_reserve_weight
        == _CYCLE.allocation_set.cash_reserve_weight
    )


def test_gather_facts_opportunity_status_is_populated() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    for context in facts.allocation_contexts:
        assert context.opportunity.status


def test_gather_facts_context_order_matches_list_allocations_for_set() -> None:
    from aurum_core.portfolio.capital_allocation import list_allocations_for_set

    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    expected_ids = [
        a.allocation_id for a in list_allocations_for_set(_ALLOCATION_SET_ID)
    ]
    actual_ids = [c.allocation.allocation_id for c in facts.allocation_contexts]
    assert actual_ids == expected_ids


def test_gather_facts_ranking_confidence_is_in_unit_range() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    for context in facts.allocation_contexts:
        assert context.ranking is not None
        assert D("0") <= context.ranking.confidence <= D("1")


def test_gather_facts_context_count_matches_total_opportunities_considered() -> None:
    facts = gather_allocation_set_facts(_ALLOCATION_SET_ID)
    assert len(facts.allocation_contexts) == len(_POOL_OPPORTUNITY_IDS)


def test_gather_facts_raises_for_empty_string_allocation_set_id() -> None:
    with pytest.raises(LookupError):
        gather_allocation_set_facts("")
