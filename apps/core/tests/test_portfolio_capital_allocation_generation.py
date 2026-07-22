"""`portfolio.capital_allocation.generation.register_allocation_set`
tests. Requires a real Postgres with migrations applied.
`rank_opportunities()` is called exactly once for this whole file
(`[[aurum-test-isolation-pattern]]`) -- a single, varied, module-level
pool of eight ranked opportunities is reused across every test via
`opportunity_ids=` scoping.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.portfolio.capital_allocation.facts import OpportunityClassification
from aurum_core.portfolio.capital_allocation.generation import (
    NoEligibleOpportunitiesError,
    register_allocation_set,
)
from aurum_core.portfolio.capital_allocation.repository import (
    DuplicateAllocationSetError,
    assemble_allocation_set,
    list_allocation_history_for_opportunity,
)
from aurum_core.portfolio.capital_allocation.scoring import (
    KNOWN_ALLOCATION_INPUTS,
    AllocationParameters,
)
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)
from aurum_core.risk import OpenExposure

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "gen-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _build_pool(n: int = 8) -> tuple[tuple[str, str], ...]:
    edge_types = ("correlation", "cointegration", "lead_lag", "regime")
    pairs: list[tuple[str, str]] = []
    for i in range(n):
        edge_id = _id("edge")
        register_edge(
            edge_id=edge_id, edge_type=edge_types[i % len(edge_types)], at=_NOW
        )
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
        pairs.append((edge_id, opportunity_id))
    rank_opportunities(at=_NOW)
    return tuple(pairs)


_POOL = _build_pool(8)
_POOL_OPPORTUNITY_IDS = tuple(opportunity_id for _, opportunity_id in _POOL)


def _new_pending_opportunity() -> str:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    return opportunity_id


# --- input validation -------------------------------------------------


def test_register_allocation_set_raises_when_scope_is_empty() -> None:
    with pytest.raises(NoEligibleOpportunitiesError):
        register_allocation_set(at=_NOW, opportunity_ids=())


def test_register_allocation_set_raises_when_scope_is_all_pending() -> None:
    pending_id = _new_pending_opportunity()
    with pytest.raises(NoEligibleOpportunitiesError):
        register_allocation_set(at=_NOW, opportunity_ids=(pending_id,))


def test_register_allocation_set_rejects_duplicate_allocation_set_id() -> None:
    fixed_id = _id("dup-set")
    register_allocation_set(
        at=_NOW,
        opportunity_ids=_POOL_OPPORTUNITY_IDS[:2],
        allocation_set_id=fixed_id,
    )
    with pytest.raises(DuplicateAllocationSetError):
        register_allocation_set(
            at=_NOW + timedelta(seconds=1),
            opportunity_ids=_POOL_OPPORTUNITY_IDS[:2],
            allocation_set_id=fixed_id,
        )


# --- basic successful generation -------------------------------------------------


def test_register_allocation_set_status_is_calculated() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:3])
    assert result.allocation_set.status == "calculated"


def test_register_allocation_set_considers_exactly_the_scoped_pool() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:4])
    assert result.allocation_set.total_opportunities_considered == 4
    assert len(result.allocations) == 4
    assert {a.opportunity_id for a in result.allocations} == set(
        _POOL_OPPORTUNITY_IDS[:4]
    )


def test_register_allocation_set_allocations_reference_correct_edges() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:2])
    by_opportunity = {a.opportunity_id: a for a in result.allocations}
    for edge_id, opportunity_id in _POOL[:2]:
        assert by_opportunity[opportunity_id].edge_id == edge_id


def test_register_allocation_set_components_have_seven_keys() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:2])
    for allocation in result.allocations:
        assert set(allocation.components) == KNOWN_ALLOCATION_INPUTS


def test_register_allocation_set_ranks_are_contiguous_from_one() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:5])
    ranks = sorted(a.rank for a in result.allocations)
    assert ranks == list(range(1, 6))


def test_register_allocation_set_ranks_ordered_by_normalized_weight_descending() -> (
    None
):
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:5])
    by_rank = sorted(result.allocations, key=lambda a: a.rank)
    weights = [a.normalized_weight for a in by_rank]
    assert weights == sorted(weights, reverse=True)


# --- weight normalization -------------------------------------------------


def test_register_allocation_set_weights_sum_to_one_including_cash_reserve() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:6])
    total_weight = sum((a.normalized_weight for a in result.allocations), D(0))
    assert total_weight + result.allocation_set.cash_reserve_weight == D(1)


def test_register_allocation_set_snapshot_total_matches_sum_of_allocations() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:3])
    total_weight = sum((a.normalized_weight for a in result.allocations), D(0))
    assert result.snapshot.total_allocated_weight == total_weight
    assert (
        result.snapshot.total_allocated_weight + result.snapshot.cash_reserve_weight
        == D(1)
    )


def test_register_allocation_set_default_cash_reserve_is_at_least_minimum() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:2])
    params = AllocationParameters()
    assert result.allocation_set.cash_reserve_weight >= params.min_cash_reserve_weight


def test_register_allocation_set_raises_cash_reserve_below_configured_minimum() -> None:
    params = AllocationParameters(min_cash_reserve_weight=D("0.3"))
    result = register_allocation_set(
        at=_NOW,
        opportunity_ids=_POOL_OPPORTUNITY_IDS[:2],
        parameters=params,
        cash_reserve_weight=D("0.05"),
    )
    assert result.allocation_set.cash_reserve_weight >= D("0.3")
    cash_records = [
        c for c in result.constraints if c.constraint_type == "cash_reserve"
    ]
    assert cash_records[0].breached is True
    assert cash_records[0].action_taken == "raised"


# --- constraints end-to-end -------------------------------------------------


def test_register_allocation_set_records_max_allocation_breach_when_concentrated() -> (
    None
):
    params = AllocationParameters(max_allocation_weight=D("0.2"))
    result = register_allocation_set(
        at=_NOW,
        opportunity_ids=_POOL_OPPORTUNITY_IDS[:1],
        parameters=params,
    )
    assert result.allocations[0].normalized_weight <= D("0.2")
    max_records = [
        c for c in result.constraints if c.constraint_type == "max_allocation"
    ]
    assert len(max_records) == 1
    assert max_records[0].breached is True


def test_register_allocation_set_applies_caller_classifications() -> None:
    target = _POOL_OPPORTUNITY_IDS[0]
    result = register_allocation_set(
        at=_NOW,
        opportunity_ids=(target,),
        classifications={target: OpportunityClassification(asset_class="metal")},
    )
    assert result.snapshot.exposure_by_asset.get("metal", D(0)) > D(0)


def test_register_allocation_set_unclassified_bucket_by_default() -> None:
    target = _POOL_OPPORTUNITY_IDS[1]
    result = register_allocation_set(at=_NOW, opportunity_ids=(target,))
    assert "unclassified" in result.snapshot.exposure_by_asset


def test_register_allocation_set_existing_positions_reduce_headroom_score() -> None:
    target = _POOL_OPPORTUNITY_IDS[2]
    classification = {target: OpportunityClassification(instrument="XAU/USD")}
    baseline = register_allocation_set(
        at=_NOW, opportunity_ids=(target,), classifications=classification
    )
    existing = (
        OpenExposure(
            strategy_id="s1",
            direction="long",
            instrument="XAU/USD",
            approved_cash_risk=DecimalValue.from_decimal(D("10"), scale=2),
            opened_at=_NOW,
        ),
    )
    with_exposure = register_allocation_set(
        at=_NOW + timedelta(seconds=1),
        opportunity_ids=(target,),
        classifications=classification,
        existing_positions=existing,
    )
    baseline_allocation = baseline.allocations[0]
    exposed_allocation = with_exposure.allocations[0]
    assert (
        exposed_allocation.components["exposure_headroom_score"]
        < baseline_allocation.components["exposure_headroom_score"]
    )


# --- supersession and history -------------------------------------------------


def test_register_allocation_set_second_call_supersedes_the_first() -> None:
    first = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:2])
    register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=_POOL_OPPORTUNITY_IDS[:2]
    )
    superseded = assemble_allocation_set(first.allocation_set.allocation_set_id)
    assert superseded.status == "superseded"


def test_register_allocation_set_version_increments_across_calls() -> None:
    first = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:2])
    second = register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=_POOL_OPPORTUNITY_IDS[:2]
    )
    assert second.allocation_set.version > first.allocation_set.version


def test_register_allocation_set_produces_history_for_repeated_opportunity() -> None:
    shared_id = _POOL_OPPORTUNITY_IDS[3]
    register_allocation_set(at=_NOW, opportunity_ids=(shared_id,))
    register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=(shared_id,)
    )
    history = list_allocation_history_for_opportunity(shared_id)
    assert len(history) >= 1


def test_register_allocation_set_no_history_on_first_appearance() -> None:
    fresh_id = _POOL_OPPORTUNITY_IDS[4]
    before = len(list_allocation_history_for_opportunity(fresh_id))
    register_allocation_set(at=_NOW, opportunity_ids=(fresh_id,))
    after = len(list_allocation_history_for_opportunity(fresh_id))
    assert after == before


# --- determinism and configuration -------------------------------------------------


def test_register_allocation_set_is_reproducible_given_same_inputs() -> None:
    scope = _POOL_OPPORTUNITY_IDS[:3]
    first = register_allocation_set(at=_NOW, opportunity_ids=scope)
    second = register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=scope
    )
    first_scores = {a.opportunity_id: a.allocation_score for a in first.allocations}
    second_scores = {a.opportunity_id: a.allocation_score for a in second.allocations}
    assert first_scores == second_scores


def test_register_allocation_set_respects_custom_parameters() -> None:
    """`opportunity_confidence` is fully controlled by this file's own
    `_build_pool` (pool[5]'s edge was recorded with `confidence=0.75`)
    -- unlike `opportunity_rank_score`, whose value depends on this
    opportunity's rank among the entire platform-wide leaderboard."""
    params = AllocationParameters(weights={"opportunity_confidence": D(1)})
    target = _POOL_OPPORTUNITY_IDS[5]
    result = register_allocation_set(
        at=_NOW, opportunity_ids=(target,), parameters=params
    )
    assert result.allocations[0].allocation_score == D("0.75")


def test_register_allocation_set_caller_supplied_id_is_used() -> None:
    fixed_id = _id("caller-set")
    result = register_allocation_set(
        at=_NOW,
        opportunity_ids=_POOL_OPPORTUNITY_IDS[:1],
        allocation_set_id=fixed_id,
    )
    assert result.allocation_set.allocation_set_id == fixed_id


def test_register_allocation_set_excludes_opportunity_below_min_allocation() -> None:
    """`opportunity_confidence` is the one score component this test's
    own `_build_pool` fully controls (`0.50` for pool[0], `0.85` for
    pool[7]) -- weighting on it alone guarantees a reproducible,
    global-rank-independent split (`0.50/1.35 ≈ 0.37`), unlike weighting
    on `opportunity_rank_score`, whose value depends on this opportunity's
    rank among the entire platform-wide accumulated leaderboard."""
    params = AllocationParameters(
        weights={"opportunity_confidence": D(1)},
        max_allocation_weight=D("1"),
        min_allocation_weight=D("0.40"),
    )
    weaker_id = _POOL_OPPORTUNITY_IDS[0]
    stronger_id = _POOL_OPPORTUNITY_IDS[7]
    result = register_allocation_set(
        at=_NOW,
        opportunity_ids=(weaker_id, stronger_id),
        parameters=params,
        cash_reserve_weight=D("0"),
    )
    by_opportunity = {a.opportunity_id: a for a in result.allocations}
    assert by_opportunity[weaker_id].normalized_weight == D(0)
    assert by_opportunity[stronger_id].normalized_weight > D(0)
    assert (
        result.allocation_set.total_opportunities_allocated
        < result.allocation_set.total_opportunities_considered
    )


# --- additional coverage (reusing the shared pool, no new ranking pass) -------------------------------------------------


def test_register_allocation_set_single_opportunity_gets_full_investable_weight() -> (
    None
):
    target = _POOL_OPPORTUNITY_IDS[0]
    params = AllocationParameters(
        max_allocation_weight=D("1"),
        max_exposure_by_asset=D("1"),
        max_exposure_by_sector=D("1"),
        max_exposure_by_strategy=D("1"),
    )
    result = register_allocation_set(
        at=_NOW,
        opportunity_ids=(target,),
        parameters=params,
        cash_reserve_weight=D("0.2"),
    )
    assert result.allocations[0].normalized_weight == D("0.8")


def test_register_allocation_set_supporting_explanation_id_none_by_default() -> None:
    target = _POOL_OPPORTUNITY_IDS[1]
    result = register_allocation_set(at=_NOW, opportunity_ids=(target,))
    assert result.allocations[0].supporting_explanation_id is None


def test_register_allocation_set_snapshot_opportunity_count_matches_pool_size() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:4])
    assert result.snapshot.opportunity_count == 4


def test_register_allocation_set_constraint_records_all_reference_the_set() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:2])
    for constraint in result.constraints:
        assert constraint.allocation_set_id == result.allocation_set.allocation_set_id


def test_register_allocation_set_allocation_score_matches_components_weighted_sum() -> (
    None
):
    params = AllocationParameters(weights={"opportunity_confidence": D(1)})
    target = _POOL_OPPORTUNITY_IDS[2]
    result = register_allocation_set(
        at=_NOW, opportunity_ids=(target,), parameters=params
    )
    allocation = result.allocations[0]
    assert (
        allocation.allocation_score == allocation.components["opportunity_confidence"]
    )


def test_register_allocation_set_two_disjoint_scopes_do_not_interfere() -> None:
    first = register_allocation_set(at=_NOW, opportunity_ids=_POOL_OPPORTUNITY_IDS[:1])
    second = register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=_POOL_OPPORTUNITY_IDS[1:2]
    )
    assert (
        first.allocation_set.allocation_set_id
        != second.allocation_set.allocation_set_id
    )
    assert first.allocations[0].opportunity_id != second.allocations[0].opportunity_id


def test_register_allocation_set_third_call_supersedes_the_second_not_the_first() -> (
    None
):
    scope = _POOL_OPPORTUNITY_IDS[:1]
    first = register_allocation_set(at=_NOW, opportunity_ids=scope)
    second = register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=scope
    )
    register_allocation_set(at=_NOW + timedelta(seconds=2), opportunity_ids=scope)
    assert assemble_allocation_set(first.allocation_set.allocation_set_id).status in (
        "superseded",
        "archived",
    )
    assert (
        assemble_allocation_set(second.allocation_set.allocation_set_id).status
        == "superseded"
    )
