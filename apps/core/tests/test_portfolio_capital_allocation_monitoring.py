"""`portfolio.capital_allocation.monitoring` tests. Requires a real
Postgres with migrations applied. `rank_opportunities()` is called
exactly once for this whole file.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation.facts import OpportunityClassification
from aurum_core.portfolio.capital_allocation.generation import register_allocation_set
from aurum_core.portfolio.capital_allocation.monitoring import (
    compute_allocation_count,
    compute_allocation_history_depth,
    compute_average_allocation_weight,
    get_allocation_concentration,
    get_cash_allocation,
    get_exposure_distribution,
    get_largest_allocation,
    get_smallest_allocation,
    list_constraint_violations,
    list_most_reallocated_opportunities,
)
from aurum_core.portfolio.capital_allocation.scoring import AllocationParameters
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "mon-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _build_pool(n: int = 4) -> tuple[str, ...]:
    ids: list[str] = []
    for i in range(n):
        edge_id = _id("edge")
        register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.5") + D(str(i)) * D("0.1"),
            stability=D("0.5"),
            regime_consistency=D("0.6"),
            at=_NOW,
        )
        opportunity_id = _id("opp")
        register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
        evaluate_opportunity(opportunity_id=opportunity_id, at=_NOW)
        ids.append(opportunity_id)
    rank_opportunities(at=_NOW)
    return tuple(ids)


_POOL_IDS = _build_pool(4)


# --- compute_allocation_count -------------------------------------------------


def test_compute_allocation_count_never_decreases() -> None:
    before = compute_allocation_count()
    register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    after = compute_allocation_count()
    assert after >= before + 1


# --- compute_average_allocation_weight -------------------------------------------------


def test_compute_average_allocation_weight_none_for_unknown_set() -> None:
    assert compute_average_allocation_weight(_id("unknown-set")) is None


def test_compute_average_allocation_weight_matches_hand_computed_mean() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:3])
    nonzero = [
        a.normalized_weight for a in result.allocations if a.normalized_weight > D(0)
    ]
    expected = sum(nonzero, D(0)) / D(len(nonzero))
    assert (
        compute_average_allocation_weight(result.allocation_set.allocation_set_id)
        == expected
    )


def test_compute_average_allocation_weight_defaults_to_latest_set() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    assert compute_average_allocation_weight() == compute_average_allocation_weight(
        result.allocation_set.allocation_set_id
    )


# --- get_largest_allocation / get_smallest_allocation -------------------------------------------------


def test_get_largest_allocation_none_for_unknown_set() -> None:
    assert get_largest_allocation(_id("unknown-set")) is None


def test_get_largest_allocation_has_the_highest_weight() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:4])
    largest = get_largest_allocation(result.allocation_set.allocation_set_id)
    assert largest is not None
    assert all(
        largest.normalized_weight >= a.normalized_weight for a in result.allocations
    )


def test_get_smallest_allocation_none_for_unknown_set() -> None:
    assert get_smallest_allocation(_id("unknown-set")) is None


def test_get_smallest_allocation_has_the_lowest_nonzero_weight() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:4])
    smallest = get_smallest_allocation(result.allocation_set.allocation_set_id)
    assert smallest is not None
    nonzero = [a for a in result.allocations if a.normalized_weight > D(0)]
    assert all(smallest.normalized_weight <= a.normalized_weight for a in nonzero)


def test_get_smallest_allocation_none_when_everything_excluded() -> None:
    params = AllocationParameters(
        weights={"opportunity_confidence": D(1)},
        max_allocation_weight=D("1"),
        min_allocation_weight=D("0.99"),
    )
    target = _POOL_IDS[0]
    result = register_allocation_set(
        at=_NOW, opportunity_ids=(target,), parameters=params
    )
    assert result.allocations[0].normalized_weight == D(0)
    assert get_smallest_allocation(result.allocation_set.allocation_set_id) is None


# --- get_allocation_concentration -------------------------------------------------


def test_get_allocation_concentration_none_for_unknown_set() -> None:
    assert get_allocation_concentration(_id("unknown-set")) is None


def test_get_allocation_concentration_matches_snapshot() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:2])
    concentration = get_allocation_concentration(
        result.allocation_set.allocation_set_id
    )
    assert concentration == result.snapshot.concentration_index


# --- get_cash_allocation -------------------------------------------------


def test_get_cash_allocation_none_for_unknown_set() -> None:
    assert get_cash_allocation(_id("unknown-set")) is None


def test_get_cash_allocation_matches_allocation_set() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    assert (
        get_cash_allocation(result.allocation_set.allocation_set_id)
        == result.allocation_set.cash_reserve_weight
    )


# --- get_exposure_distribution -------------------------------------------------


def test_get_exposure_distribution_none_for_unknown_set() -> None:
    assert get_exposure_distribution(_id("unknown-set")) is None


def test_get_exposure_distribution_reflects_classification() -> None:
    target = _POOL_IDS[1]
    result = register_allocation_set(
        at=_NOW,
        opportunity_ids=(target,),
        classifications={target: OpportunityClassification(asset_class="metal")},
    )
    distribution = get_exposure_distribution(result.allocation_set.allocation_set_id)
    assert distribution is not None
    assert distribution.by_asset.get("metal", D(0)) > D(0)


def test_get_exposure_distribution_has_three_breakdowns() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    distribution = get_exposure_distribution(result.allocation_set.allocation_set_id)
    assert distribution is not None
    assert distribution.by_asset
    assert distribution.by_sector
    assert distribution.by_strategy


# --- list_constraint_violations -------------------------------------------------


def test_list_constraint_violations_none_for_unknown_set() -> None:
    assert list_constraint_violations(_id("unknown-set")) == ()


def test_list_constraint_violations_all_breached() -> None:
    params = AllocationParameters(max_allocation_weight=D("0.1"))
    result = register_allocation_set(
        at=_NOW, opportunity_ids=_POOL_IDS[:1], parameters=params
    )
    violations = list_constraint_violations(result.allocation_set.allocation_set_id)
    assert len(violations) >= 1
    assert all(v.breached for v in violations)


def test_list_constraint_violations_empty_when_nothing_breached() -> None:
    params = AllocationParameters(
        max_allocation_weight=D("1"),
        min_cash_reserve_weight=D("0"),
        max_exposure_by_asset=D("1"),
        max_exposure_by_sector=D("1"),
        max_exposure_by_strategy=D("1"),
        max_portfolio_concentration_hhi=D("1"),
    )
    result = register_allocation_set(
        at=_NOW,
        opportunity_ids=_POOL_IDS[:1],
        parameters=params,
        cash_reserve_weight=D("0.5"),
    )
    violations = list_constraint_violations(result.allocation_set.allocation_set_id)
    assert violations == ()


# --- compute_allocation_history_depth / list_most_reallocated_opportunities -------------------------------------------------


def test_compute_allocation_history_depth_zero_for_never_reallocated() -> None:
    assert compute_allocation_history_depth(_id("never-allocated")) == 0


def test_compute_allocation_history_depth_increases_across_cycles() -> None:
    target = _POOL_IDS[2]
    register_allocation_set(at=_NOW, opportunity_ids=(target,))
    before = compute_allocation_history_depth(target)
    register_allocation_set(at=_NOW + timedelta(seconds=1), opportunity_ids=(target,))
    after = compute_allocation_history_depth(target)
    assert after == before + 1


def test_list_most_reallocated_opportunities_rejects_non_positive_limit() -> None:
    with pytest.raises(ValueError, match="limit"):
        list_most_reallocated_opportunities(0)


def test_list_most_reallocated_opportunities_respects_limit() -> None:
    target = _POOL_IDS[3]
    register_allocation_set(at=_NOW, opportunity_ids=(target,))
    register_allocation_set(at=_NOW + timedelta(seconds=1), opportunity_ids=(target,))
    result = list_most_reallocated_opportunities(1)
    assert len(result) <= 1


def test_list_most_reallocated_opportunities_includes_a_repeated_target() -> None:
    target = _POOL_IDS[3]
    register_allocation_set(at=_NOW, opportunity_ids=(target,))
    register_allocation_set(at=_NOW + timedelta(seconds=2), opportunity_ids=(target,))
    result = list_most_reallocated_opportunities(100_000)
    found = [r for r in result if r.opportunity_id == target]
    assert len(found) == 1
    assert found[0].reallocation_count >= 1


def test_list_most_reallocated_opportunities_ordered_descending() -> None:
    result = list_most_reallocated_opportunities(100_000)
    counts = [r.reallocation_count for r in result]
    assert counts == sorted(counts, reverse=True)


# --- additional coverage (reusing the shared pool, no new ranking pass) -------------------------------------------------


def test_get_largest_allocation_defaults_to_latest_set() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:2])
    assert get_largest_allocation() == get_largest_allocation(
        result.allocation_set.allocation_set_id
    )


def test_get_smallest_allocation_defaults_to_latest_set() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:2])
    assert get_smallest_allocation() == get_smallest_allocation(
        result.allocation_set.allocation_set_id
    )


def test_get_allocation_concentration_defaults_to_latest_set() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:2])
    assert get_allocation_concentration() == get_allocation_concentration(
        result.allocation_set.allocation_set_id
    )


def test_get_exposure_distribution_defaults_to_latest_set() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:2])
    default = get_exposure_distribution()
    scoped = get_exposure_distribution(result.allocation_set.allocation_set_id)
    assert default is not None
    assert scoped is not None
    assert default.by_asset == scoped.by_asset


def test_list_constraint_violations_defaults_to_latest_set() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:2])
    assert list_constraint_violations() == list_constraint_violations(
        result.allocation_set.allocation_set_id
    )


def test_compute_average_allocation_weight_none_when_all_excluded() -> None:
    params = AllocationParameters(
        weights={"opportunity_confidence": D(1)},
        max_allocation_weight=D("1"),
        min_allocation_weight=D("0.99"),
    )
    target = _POOL_IDS[0]
    result = register_allocation_set(
        at=_NOW, opportunity_ids=(target,), parameters=params
    )
    assert (
        compute_average_allocation_weight(result.allocation_set.allocation_set_id)
        is None
    )
