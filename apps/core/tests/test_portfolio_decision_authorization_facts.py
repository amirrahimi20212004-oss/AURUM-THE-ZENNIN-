"""`portfolio.decision_authorization.facts.gather_decision_facts` tests.
Requires a real Postgres with migrations applied. `rank_opportunities()`
is called exactly once for this whole file
(`[[aurum-test-isolation-pattern]]`) -- a single module-level allocation
set and risk review are reused across every test.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation import register_allocation_set
from aurum_core.portfolio.decision_authorization.facts import gather_decision_facts
from aurum_core.portfolio.risk_governance import register_risk_review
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


def _new_opportunity(i: int) -> str:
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
    return opportunity_id


_POOL_OPPORTUNITY_IDS = tuple(_new_opportunity(i) for i in range(4))
_OTHER_POOL_OPPORTUNITY_IDS = tuple(_new_opportunity(i) for i in range(4, 6))

rank_opportunities(at=_NOW)

_CYCLE = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS)
_ALLOCATION_SET_ID = _CYCLE.allocation_set.allocation_set_id

_REVIEW = register_risk_review(allocation_set_id=_ALLOCATION_SET_ID, at=_NOW)
_RISK_REVIEW_ID = _REVIEW.risk_review.risk_review_id

_OTHER_CYCLE = register_allocation_set(
    at=_NOW, opportunity_ids=_OTHER_POOL_OPPORTUNITY_IDS
)
_OTHER_ALLOCATION_SET_ID = _OTHER_CYCLE.allocation_set.allocation_set_id


def test_gather_facts_raises_lookup_error_for_unknown_allocation_set() -> None:
    with pytest.raises(LookupError):
        gather_decision_facts(
            allocation_set_id=f"nonexistent-{uuid4().hex[:12]}",
            risk_review_id=_RISK_REVIEW_ID,
        )


def test_gather_facts_raises_lookup_error_for_unknown_risk_review() -> None:
    with pytest.raises(LookupError):
        gather_decision_facts(
            allocation_set_id=_ALLOCATION_SET_ID,
            risk_review_id=f"nonexistent-{uuid4().hex[:12]}",
        )


def test_gather_facts_raises_value_error_for_mismatched_risk_review() -> None:
    with pytest.raises(ValueError, match="targets allocation set"):
        gather_decision_facts(
            allocation_set_id=_OTHER_ALLOCATION_SET_ID,
            risk_review_id=_RISK_REVIEW_ID,
        )


def test_gather_facts_returns_the_matching_allocation_set() -> None:
    facts = gather_decision_facts(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID
    )
    assert facts.allocation_set.allocation_set_id == _ALLOCATION_SET_ID


def test_gather_facts_returns_the_matching_risk_review() -> None:
    facts = gather_decision_facts(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID
    )
    assert facts.risk_review.risk_review_id == _RISK_REVIEW_ID


def test_gather_facts_risk_decision_is_rendered() -> None:
    facts = gather_decision_facts(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID
    )
    assert facts.risk_decision is not None
    assert facts.risk_decision.risk_review_id == _RISK_REVIEW_ID


def test_gather_facts_snapshot_matches_the_allocation_sets_own_snapshot() -> None:
    facts = gather_decision_facts(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID
    )
    assert facts.snapshot is not None
    assert (
        facts.snapshot.allocation_snapshot_id == _CYCLE.snapshot.allocation_snapshot_id
    )


def test_gather_facts_one_context_per_allocation_row() -> None:
    facts = gather_decision_facts(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID
    )
    assert len(facts.allocation_contexts) == len(_CYCLE.allocations)


def test_gather_facts_each_context_opportunity_matches_its_allocation() -> None:
    facts = gather_decision_facts(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID
    )
    for context in facts.allocation_contexts:
        assert context.opportunity.opportunity_id == context.allocation.opportunity_id


def test_gather_facts_rankings_are_present_for_every_ranked_opportunity() -> None:
    facts = gather_decision_facts(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID
    )
    for context in facts.allocation_contexts:
        assert context.ranking is not None
        assert context.ranking.opportunity_id == context.allocation.opportunity_id


def test_gather_facts_risk_violations_is_a_tuple() -> None:
    facts = gather_decision_facts(
        allocation_set_id=_ALLOCATION_SET_ID, risk_review_id=_RISK_REVIEW_ID
    )
    assert isinstance(facts.risk_violations, tuple)
