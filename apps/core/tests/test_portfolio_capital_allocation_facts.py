"""`portfolio.capital_allocation.facts` tests. Requires a real Postgres
with migrations applied. `rank_opportunities()` is a genuinely expensive,
platform-wide, pre-existing call (`[[aurum-test-isolation-pattern]]`) --
this file calls it exactly once, building a small, varied, module-level
pool reused across every test that needs a real `"ranked"` opportunity.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation.facts import (
    OpportunityClassification,
    gather_allocation_pool,
    gather_opportunity_allocation_facts,
)
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.explainability import generate_explanation
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)
from aurum_core.research.opportunity_ranking.events import (
    record_event as record_opportunity_event,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "facts-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _build_pool(n: int = 6) -> tuple[tuple[str, str], ...]:
    """Registers `n` edges/opportunities with varied properties,
    evaluates each, and ranks the whole batch in exactly one
    `rank_opportunities()` call."""
    edge_types = ("correlation", "cointegration", "lead_lag", "regime")
    pairs: list[tuple[str, str]] = []
    for i in range(n):
        edge_id = _id("edge")
        register_edge(
            edge_id=edge_id, edge_type=edge_types[i % len(edge_types)], at=_NOW
        )
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.7"),
            stability=D("0.6"),
            regime_consistency=D("0.7"),
            at=_NOW,
        )
        opportunity_id = _id("opp")
        register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
        evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
        pairs.append((edge_id, opportunity_id))
    rank_opportunities(at=_NOW)
    return tuple(pairs)


_POOL = _build_pool(6)


def _new_pending_opportunity() -> tuple[str, str]:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    return edge_id, opportunity_id


def _new_evaluated_but_unranked_opportunity() -> tuple[str, str]:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.7"),
        stability=D("0.6"),
        regime_consistency=D("0.7"),
        at=_NOW,
    )
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
    return edge_id, opportunity_id


# --- gather_opportunity_allocation_facts -------------------------------------------------


def test_gather_opportunity_allocation_facts_raises_lookup_error_for_unknown_id() -> (
    None
):
    with pytest.raises(LookupError):
        gather_opportunity_allocation_facts(_id("does-not-exist"))


def test_gather_opportunity_allocation_facts_returns_none_for_pending_opportunity() -> (
    None
):
    _, opportunity_id = _new_pending_opportunity()
    assert gather_opportunity_allocation_facts(opportunity_id) is None


def test_gather_opportunity_allocation_facts_returns_none_for_evaluated_unranked() -> (
    None
):
    _, opportunity_id = _new_evaluated_but_unranked_opportunity()
    assert gather_opportunity_allocation_facts(opportunity_id) is None


def test_gather_opportunity_allocation_facts_returns_none_for_malformed_ranked_no_score() -> (
    None
):
    """The identical class of pre-existing-out-of-band-data tolerance
    `rank_opportunities`'s own test suite exercises: a `"ranked"` status
    reached only via a raw event-log write, never via the real
    `evaluate_opportunity`/`rank_opportunities` path, so no
    `OpportunityScore` row exists."""
    edge_id, opportunity_id = _new_pending_opportunity()
    record_health_evaluation(
        edge_id=edge_id,
        confidence=D("0.7"),
        stability=D("0.6"),
        regime_consistency=D("0.7"),
        at=_NOW,
    )
    record_opportunity_event(
        opportunity_id=opportunity_id,
        kind="OpportunityRanked",
        payload={},
        recorded_at=_NOW,
    )
    assert gather_opportunity_allocation_facts(opportunity_id) is None


def test_gather_opportunity_allocation_facts_succeeds_for_ranked_opportunity() -> None:
    edge_id, opportunity_id = _POOL[0]
    facts = gather_opportunity_allocation_facts(opportunity_id)
    assert facts is not None
    assert facts.opportunity.opportunity_id == opportunity_id
    assert facts.edge.edge_id == edge_id
    assert facts.ranking.opportunity_id == opportunity_id
    assert facts.score.opportunity_id == opportunity_id
    assert facts.edge_health.edge_id == edge_id


def test_gather_opportunity_allocation_facts_default_classification_is_unclassified() -> (
    None
):
    _, opportunity_id = _POOL[1]
    facts = gather_opportunity_allocation_facts(opportunity_id)
    assert facts is not None
    assert facts.classification.instrument == "unclassified"
    assert facts.classification.asset_class == "unclassified"
    assert facts.classification.sector == "unclassified"
    assert facts.classification.strategy_id == "unclassified"


def test_gather_opportunity_allocation_facts_respects_supplied_classification() -> None:
    _, opportunity_id = _POOL[2]
    classification = OpportunityClassification(
        instrument="XAU/USD",
        asset_class="metal",
        sector="precious_metals",
        strategy_id="strat-1",
    )
    facts = gather_opportunity_allocation_facts(
        opportunity_id, classification=classification
    )
    assert facts is not None
    assert facts.classification == classification


def test_gather_opportunity_allocation_facts_supporting_explanation_is_none_by_default() -> (
    None
):
    _, opportunity_id = _POOL[3]
    facts = gather_opportunity_allocation_facts(opportunity_id)
    assert facts is not None
    assert facts.supporting_explanation is None


def test_gather_opportunity_allocation_facts_finds_supporting_explanation_when_present() -> (
    None
):
    _, opportunity_id = _POOL[4]
    explanation = generate_explanation(
        target_type="opportunity", target_id=opportunity_id, at=_NOW
    )
    facts = gather_opportunity_allocation_facts(opportunity_id)
    assert facts is not None
    assert facts.supporting_explanation is not None
    assert facts.supporting_explanation.explanation_id == explanation.explanation_id


# --- gather_allocation_pool -------------------------------------------------


def test_gather_allocation_pool_scoped_to_supplied_opportunity_ids() -> None:
    opportunity_ids = tuple(opportunity_id for _, opportunity_id in _POOL[:3])
    pool = gather_allocation_pool(opportunity_ids=opportunity_ids)
    assert {facts.opportunity.opportunity_id for facts in pool} == set(opportunity_ids)


def test_gather_allocation_pool_excludes_ids_not_in_scope() -> None:
    scoped_id = _POOL[0][1]
    excluded_id = _POOL[1][1]
    pool = gather_allocation_pool(opportunity_ids=(scoped_id,))
    found_ids = {facts.opportunity.opportunity_id for facts in pool}
    assert scoped_id in found_ids
    assert excluded_id not in found_ids


def test_gather_allocation_pool_empty_scope_returns_empty_pool() -> None:
    assert gather_allocation_pool(opportunity_ids=()) == ()


def test_gather_allocation_pool_unscoped_includes_platform_wide_ranked_opportunities() -> (
    None
):
    pool = gather_allocation_pool()
    pool_ids = {facts.opportunity.opportunity_id for facts in pool}
    for _, opportunity_id in _POOL:
        assert opportunity_id in pool_ids


def test_gather_allocation_pool_applies_classifications_by_opportunity_id() -> None:
    target_id = _POOL[0][1]
    classification = OpportunityClassification(asset_class="metal")
    pool = gather_allocation_pool(
        opportunity_ids=(target_id,), classifications={target_id: classification}
    )
    assert pool[0].classification.asset_class == "metal"


def test_gather_allocation_pool_scope_ignores_a_still_pending_opportunity() -> None:
    _, pending_id = _new_pending_opportunity()
    pool = gather_allocation_pool(opportunity_ids=(pending_id,))
    assert pool == ()


def test_gather_allocation_pool_scope_silently_ignores_unknown_id() -> None:
    """A scoped `opportunity_ids` filter is applied against `list_
    current_rankings()`'s own already-ranked set -- an id that was
    never even registered simply never appears there, so it is silently
    excluded rather than raising (mirrors `portfolio.allocation
    .compute_and_record_allocation`'s own caller-scoped `strategy_ids`
    tolerance)."""
    unknown_id = _id("never-registered")
    pool = gather_allocation_pool(opportunity_ids=(unknown_id,))
    assert pool == ()


# --- additional coverage (reusing the shared pool, no new ranking pass) -------------------------------------------------


def test_gather_opportunity_allocation_facts_edge_health_matches_recorded_value() -> (
    None
):
    _, opportunity_id = _POOL[5]
    facts = gather_opportunity_allocation_facts(opportunity_id)
    assert facts is not None
    assert facts.edge_health.confidence == D("0.7")


def test_gather_allocation_pool_preserves_ranking_order() -> None:
    scope = tuple(opportunity_id for _, opportunity_id in _POOL)
    pool = gather_allocation_pool(opportunity_ids=scope)
    ranks = [facts.ranking.rank for facts in pool]
    assert ranks == sorted(ranks)


def test_gather_allocation_pool_classification_missing_entries_default() -> None:
    target_a = _POOL[0][1]
    target_b = _POOL[1][1]
    pool = gather_allocation_pool(
        opportunity_ids=(target_a, target_b),
        classifications={target_a: OpportunityClassification(asset_class="metal")},
    )
    by_id = {facts.opportunity.opportunity_id: facts for facts in pool}
    assert by_id[target_a].classification.asset_class == "metal"
    assert by_id[target_b].classification.asset_class == "unclassified"
