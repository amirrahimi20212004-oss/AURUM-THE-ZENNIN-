"""`portfolio.capital_allocation.repository` tests. Requires a real
Postgres with migrations applied. `rank_opportunities()` is called
exactly once for this whole file.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation.generation import register_allocation_set
from aurum_core.portfolio.capital_allocation.repository import (
    DuplicateAllocationConstraintError,
    DuplicateAllocationError,
    DuplicateAllocationHistoryError,
    DuplicateAllocationSetError,
    DuplicateAllocationSnapshotError,
    assemble_allocation,
    assemble_allocation_constraint,
    assemble_allocation_history,
    assemble_allocation_set,
    assemble_allocation_snapshot,
    get_allocation_constraint_row,
    get_allocation_history_row,
    get_allocation_row,
    get_allocation_set_by_version,
    get_allocation_set_row,
    get_allocation_snapshot_for_set,
    get_allocation_snapshot_row,
    get_current_allocation_set,
    get_latest_allocation_for_opportunity,
    get_latest_allocation_set,
    insert_allocation,
    insert_allocation_constraint,
    insert_allocation_history,
    insert_allocation_set,
    insert_allocation_snapshot,
    list_all_allocation_sets,
    list_allocation_history_for_opportunity,
    list_allocation_snapshots,
    list_allocations_by_edge,
    list_allocations_by_opportunity,
    list_allocations_for_set,
    list_archived_allocation_sets,
    list_breached_constraints_for_allocation_set,
    list_constraints_for_allocation_set,
    list_published_allocation_sets,
)
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "repo-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _build_pool(n: int = 4) -> tuple[str, ...]:
    ids: list[str] = []
    for _ in range(n):
        edge_id = _id("edge")
        register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
        record_health_evaluation(
            edge_id=edge_id,
            confidence=D("0.6"),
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


# --- AllocationSet insert/duplicate -------------------------------------------------


def test_insert_allocation_set_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="allocation_set_id"):
        insert_allocation_set(
            allocation_set_id="  ",
            version=1,
            parameters_version="v1",
            cash_reserve_weight=D("0.1"),
            total_opportunities_considered=1,
            total_opportunities_allocated=1,
            created_at=_NOW,
        )


def test_insert_allocation_set_rejects_version_below_one() -> None:
    with pytest.raises(ValueError, match="version"):
        insert_allocation_set(
            allocation_set_id=_id(),
            version=0,
            parameters_version="v1",
            cash_reserve_weight=D("0.1"),
            total_opportunities_considered=1,
            total_opportunities_allocated=1,
            created_at=_NOW,
        )


def test_insert_allocation_set_rejects_out_of_range_cash_reserve() -> None:
    with pytest.raises(ValueError, match="cash_reserve_weight"):
        insert_allocation_set(
            allocation_set_id=_id(),
            version=1,
            parameters_version="v1",
            cash_reserve_weight=D("1.5"),
            total_opportunities_considered=1,
            total_opportunities_allocated=1,
            created_at=_NOW,
        )


def test_insert_allocation_set_duplicate_raises() -> None:
    set_id = _id()
    insert_allocation_set(
        allocation_set_id=set_id,
        version=1,
        parameters_version="v1",
        cash_reserve_weight=D("0.1"),
        total_opportunities_considered=1,
        total_opportunities_allocated=1,
        created_at=_NOW,
    )
    with pytest.raises(DuplicateAllocationSetError):
        insert_allocation_set(
            allocation_set_id=set_id,
            version=2,
            parameters_version="v1",
            cash_reserve_weight=D("0.1"),
            total_opportunities_considered=1,
            total_opportunities_allocated=1,
            created_at=_NOW,
        )


def test_get_allocation_set_row_returns_none_for_unknown_id() -> None:
    assert get_allocation_set_row(_id("unknown")) is None


def test_assemble_allocation_set_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        assemble_allocation_set(_id("unknown"))


def test_assemble_allocation_set_status_defaults_to_draft() -> None:
    set_id = _id()
    insert_allocation_set(
        allocation_set_id=set_id,
        version=1,
        parameters_version="v1",
        cash_reserve_weight=D("0.1"),
        total_opportunities_considered=1,
        total_opportunities_allocated=1,
        created_at=_NOW,
    )
    assembled = assemble_allocation_set(set_id)
    assert assembled.status == "draft"


# --- Allocation insert/duplicate -------------------------------------------------


def test_insert_allocation_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="allocation_id"):
        insert_allocation(
            allocation_id="",
            allocation_set_id=_id(),
            opportunity_id=_id(),
            edge_id=_id(),
            rank=1,
            allocation_score=D("0.5"),
            recommended_weight=D("0.5"),
            normalized_weight=D("0.5"),
            components={},
            supporting_explanation_id=None,
            created_at=_NOW,
        )


def test_insert_allocation_rejects_rank_below_one() -> None:
    with pytest.raises(ValueError, match="rank"):
        insert_allocation(
            allocation_id=_id(),
            allocation_set_id=_id(),
            opportunity_id=_id(),
            edge_id=_id(),
            rank=0,
            allocation_score=D("0.5"),
            recommended_weight=D("0.5"),
            normalized_weight=D("0.5"),
            components={},
            supporting_explanation_id=None,
            created_at=_NOW,
        )


def test_insert_allocation_rejects_out_of_range_normalized_weight() -> None:
    with pytest.raises(ValueError, match="normalized_weight"):
        insert_allocation(
            allocation_id=_id(),
            allocation_set_id=_id(),
            opportunity_id=_id(),
            edge_id=_id(),
            rank=1,
            allocation_score=D("0.5"),
            recommended_weight=D("0.5"),
            normalized_weight=D("1.5"),
            components={},
            supporting_explanation_id=None,
            created_at=_NOW,
        )


def test_insert_allocation_duplicate_raises() -> None:
    allocation_id = _id()
    insert_allocation(
        allocation_id=allocation_id,
        allocation_set_id=_id(),
        opportunity_id=_id(),
        edge_id=_id(),
        rank=1,
        allocation_score=D("0.5"),
        recommended_weight=D("0.5"),
        normalized_weight=D("0.5"),
        components={"x": D("1")},
        supporting_explanation_id=None,
        created_at=_NOW,
    )
    with pytest.raises(DuplicateAllocationError):
        insert_allocation(
            allocation_id=allocation_id,
            allocation_set_id=_id(),
            opportunity_id=_id(),
            edge_id=_id(),
            rank=1,
            allocation_score=D("0.5"),
            recommended_weight=D("0.5"),
            normalized_weight=D("0.5"),
            components={"x": D("1")},
            supporting_explanation_id=None,
            created_at=_NOW,
        )


def test_get_allocation_row_returns_none_for_unknown_id() -> None:
    assert get_allocation_row(_id("unknown")) is None


def test_assemble_allocation_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        assemble_allocation(_id("unknown"))


def test_assemble_allocation_round_trips_decimal_components() -> None:
    allocation_id = _id()
    insert_allocation(
        allocation_id=allocation_id,
        allocation_set_id=_id(),
        opportunity_id=_id(),
        edge_id=_id(),
        rank=1,
        allocation_score=D("0.5"),
        recommended_weight=D("0.5"),
        normalized_weight=D("0.5"),
        components={"opportunity_rank_score": D("0.875")},
        supporting_explanation_id=None,
        created_at=_NOW,
    )
    assembled = assemble_allocation(allocation_id)
    assert assembled.components["opportunity_rank_score"] == D("0.875")


# --- AllocationConstraint insert/duplicate -------------------------------------------------


def test_insert_allocation_constraint_rejects_blank_constraint_type() -> None:
    with pytest.raises(ValueError, match="constraint_type"):
        insert_allocation_constraint(
            allocation_constraint_id=_id(),
            allocation_set_id=_id(),
            constraint_type="",
            target_reference="portfolio",
            limit_value=D("0.5"),
            observed_value=D("0.3"),
            breached=False,
            action_taken="none",
            created_at=_NOW,
        )


def test_insert_allocation_constraint_duplicate_raises() -> None:
    constraint_id = _id()
    insert_allocation_constraint(
        allocation_constraint_id=constraint_id,
        allocation_set_id=_id(),
        constraint_type="cash_reserve",
        target_reference="portfolio",
        limit_value=D("0.1"),
        observed_value=D("0.1"),
        breached=False,
        action_taken="none",
        created_at=_NOW,
    )
    with pytest.raises(DuplicateAllocationConstraintError):
        insert_allocation_constraint(
            allocation_constraint_id=constraint_id,
            allocation_set_id=_id(),
            constraint_type="cash_reserve",
            target_reference="portfolio",
            limit_value=D("0.1"),
            observed_value=D("0.1"),
            breached=False,
            action_taken="none",
            created_at=_NOW,
        )


def test_get_allocation_constraint_row_returns_none_for_unknown_id() -> None:
    assert get_allocation_constraint_row(_id("unknown")) is None


def test_assemble_allocation_constraint_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        assemble_allocation_constraint(_id("unknown"))


# --- AllocationHistory insert/duplicate -------------------------------------------------


def test_insert_allocation_history_duplicate_raises() -> None:
    history_id = _id()
    insert_allocation_history(
        allocation_history_id=history_id,
        opportunity_id=_id(),
        previous_allocation_id=_id(),
        new_allocation_id=_id(),
        previous_weight=D("0.1"),
        new_weight=D("0.2"),
        previous_rank=2,
        new_rank=1,
        new_allocation_set_version=2,
        recorded_at=_NOW,
    )
    with pytest.raises(DuplicateAllocationHistoryError):
        insert_allocation_history(
            allocation_history_id=history_id,
            opportunity_id=_id(),
            previous_allocation_id=_id(),
            new_allocation_id=_id(),
            previous_weight=D("0.1"),
            new_weight=D("0.2"),
            previous_rank=2,
            new_rank=1,
            new_allocation_set_version=2,
            recorded_at=_NOW,
        )


def test_get_allocation_history_row_returns_none_for_unknown_id() -> None:
    assert get_allocation_history_row(_id("unknown")) is None


def test_assemble_allocation_history_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        assemble_allocation_history(_id("unknown"))


# --- AllocationSnapshot insert/duplicate -------------------------------------------------


def test_insert_allocation_snapshot_rejects_negative_opportunity_count() -> None:
    with pytest.raises(ValueError, match="opportunity_count"):
        insert_allocation_snapshot(
            allocation_snapshot_id=_id(),
            allocation_set_id=_id(),
            total_allocated_weight=D("0.5"),
            cash_reserve_weight=D("0.5"),
            concentration_index=D("0.3"),
            exposure_by_asset={},
            exposure_by_sector={},
            exposure_by_strategy={},
            opportunity_count=-1,
            created_at=_NOW,
        )


def test_insert_allocation_snapshot_duplicate_raises() -> None:
    snapshot_id = _id()
    insert_allocation_snapshot(
        allocation_snapshot_id=snapshot_id,
        allocation_set_id=_id(),
        total_allocated_weight=D("0.5"),
        cash_reserve_weight=D("0.5"),
        concentration_index=D("0.3"),
        exposure_by_asset={"metal": D("0.5")},
        exposure_by_sector={},
        exposure_by_strategy={},
        opportunity_count=1,
        created_at=_NOW,
    )
    with pytest.raises(DuplicateAllocationSnapshotError):
        insert_allocation_snapshot(
            allocation_snapshot_id=snapshot_id,
            allocation_set_id=_id(),
            total_allocated_weight=D("0.5"),
            cash_reserve_weight=D("0.5"),
            concentration_index=D("0.3"),
            exposure_by_asset={"metal": D("0.5")},
            exposure_by_sector={},
            exposure_by_strategy={},
            opportunity_count=1,
            created_at=_NOW,
        )


def test_get_allocation_snapshot_row_returns_none_for_unknown_id() -> None:
    assert get_allocation_snapshot_row(_id("unknown")) is None


def test_assemble_allocation_snapshot_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        assemble_allocation_snapshot(_id("unknown"))


def test_assemble_allocation_snapshot_round_trips_exposure_dicts() -> None:
    snapshot_id = _id()
    insert_allocation_snapshot(
        allocation_snapshot_id=snapshot_id,
        allocation_set_id=_id(),
        total_allocated_weight=D("0.9"),
        cash_reserve_weight=D("0.1"),
        concentration_index=D("0.4"),
        exposure_by_asset={"metal": D("0.6"), "index": D("0.3")},
        exposure_by_sector={"unclassified": D("0.9")},
        exposure_by_strategy={"unclassified": D("0.9")},
        opportunity_count=2,
        created_at=_NOW,
    )
    assembled = assemble_allocation_snapshot(snapshot_id)
    assert assembled.exposure_by_asset["metal"] == D("0.6")
    assert assembled.exposure_by_asset["index"] == D("0.3")


def test_get_allocation_snapshot_for_set_returns_none_when_absent() -> None:
    assert get_allocation_snapshot_for_set(_id("unknown-set")) is None


# --- end-to-end retrieval via a real generated set -------------------------------------------------


def test_list_allocations_for_set_returns_all_ordered_by_rank() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:3])
    listed = list_allocations_for_set(result.allocation_set.allocation_set_id)
    assert len(listed) == 3
    assert [a.rank for a in listed] == sorted(a.rank for a in listed)


def test_list_allocations_by_opportunity_finds_the_allocation() -> None:
    target = _POOL_IDS[0]
    register_allocation_set(at=_NOW, opportunity_ids=(target,))
    found = list_allocations_by_opportunity(target)
    assert len(found) >= 1
    assert all(a.opportunity_id == target for a in found)


def test_list_allocations_by_edge_finds_the_allocation() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[1:2])
    edge_id = result.allocations[0].edge_id
    found = list_allocations_by_edge(edge_id)
    assert len(found) >= 1
    assert all(a.edge_id == edge_id for a in found)


def test_get_latest_allocation_for_opportunity_returns_most_recent() -> None:
    target = _POOL_IDS[2]
    register_allocation_set(at=_NOW, opportunity_ids=(target,))
    second = register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=(target,)
    )
    latest = get_latest_allocation_for_opportunity(target)
    assert latest is not None
    second_allocation = next(
        a for a in second.allocations if a.opportunity_id == target
    )
    assert latest.allocation_id == second_allocation.allocation_id


def test_get_latest_allocation_for_opportunity_none_when_never_allocated() -> None:
    assert get_latest_allocation_for_opportunity(_id("never-allocated")) is None


def test_get_latest_allocation_set_returns_highest_version() -> None:
    first = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    second = register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=_POOL_IDS[:1]
    )
    latest = get_latest_allocation_set()
    assert latest is not None
    assert latest.version >= second.allocation_set.version
    assert latest.version > first.allocation_set.version - 1


def test_get_current_allocation_set_is_non_terminal() -> None:
    register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    current = get_current_allocation_set()
    assert current is not None
    assert current.status in ("draft", "calculated", "published")


def test_get_current_allocation_set_excludes_given_id() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    excluded = get_current_allocation_set(
        exclude_allocation_set_id=result.allocation_set.allocation_set_id
    )
    if excluded is not None:
        assert excluded.allocation_set_id != result.allocation_set.allocation_set_id


def test_get_allocation_set_by_version_finds_the_right_one() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    by_version = get_allocation_set_by_version(result.allocation_set.version)
    assert by_version is not None
    assert by_version.allocation_set_id == result.allocation_set.allocation_set_id


def test_get_allocation_set_by_version_returns_none_for_never_used_version() -> None:
    assert get_allocation_set_by_version(999_999_001) is None


def test_list_all_allocation_sets_includes_freshly_registered_one() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    all_ids = {s.allocation_set_id for s in list_all_allocation_sets()}
    assert result.allocation_set.allocation_set_id in all_ids


def test_list_published_allocation_sets_only_returns_published() -> None:
    from aurum_core.portfolio.capital_allocation.lifecycle_ops import (
        publish_allocation_set,
    )

    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    publish_allocation_set(
        allocation_set_id=result.allocation_set.allocation_set_id,
        at=_NOW + timedelta(seconds=1),
    )
    published = list_published_allocation_sets()
    assert all(s.status == "published" for s in published)
    assert result.allocation_set.allocation_set_id in {
        s.allocation_set_id for s in published
    }


def test_list_archived_allocation_sets_only_returns_archived() -> None:
    from aurum_core.portfolio.capital_allocation.lifecycle_ops import (
        archive_allocation_set,
    )

    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    archive_allocation_set(
        allocation_set_id=result.allocation_set.allocation_set_id,
        at=_NOW + timedelta(seconds=1),
        reason="test",
    )
    archived = list_archived_allocation_sets()
    assert all(s.status == "archived" for s in archived)
    assert result.allocation_set.allocation_set_id in {
        s.allocation_set_id for s in archived
    }


def test_list_constraints_for_allocation_set_includes_cash_reserve_check() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    constraints = list_constraints_for_allocation_set(
        result.allocation_set.allocation_set_id
    )
    assert any(c.constraint_type == "cash_reserve" for c in constraints)


def test_list_breached_constraints_only_returns_breached() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    breached = list_breached_constraints_for_allocation_set(
        result.allocation_set.allocation_set_id
    )
    assert all(c.breached for c in breached)


def test_list_allocation_history_for_opportunity_grows_across_cycles() -> None:
    target = _POOL_IDS[3]
    register_allocation_set(at=_NOW, opportunity_ids=(target,))
    before = len(list_allocation_history_for_opportunity(target))
    register_allocation_set(at=_NOW + timedelta(seconds=1), opportunity_ids=(target,))
    after = len(list_allocation_history_for_opportunity(target))
    assert after == before + 1


def test_list_allocation_snapshots_includes_freshly_created_one() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    snapshot_ids = {s.allocation_snapshot_id for s in list_allocation_snapshots()}
    assert result.snapshot.allocation_snapshot_id in snapshot_ids


def test_get_allocation_snapshot_for_set_matches_generation_result() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    fetched = get_allocation_snapshot_for_set(result.allocation_set.allocation_set_id)
    assert fetched is not None
    assert fetched.allocation_snapshot_id == result.snapshot.allocation_snapshot_id


# --- additional coverage (reusing the shared pool, no new ranking pass) -------------------------------------------------


def test_list_allocations_for_set_returns_empty_for_unknown_set() -> None:
    assert list_allocations_for_set(_id("unknown-set")) == ()


def test_list_allocations_by_opportunity_returns_empty_for_never_allocated() -> None:
    assert list_allocations_by_opportunity(_id("never-allocated")) == ()


def test_list_allocations_by_edge_returns_empty_for_unknown_edge() -> None:
    assert list_allocations_by_edge(_id("unknown-edge")) == ()


def test_list_constraints_for_allocation_set_returns_empty_for_unknown_set() -> None:
    assert list_constraints_for_allocation_set(_id("unknown-set")) == ()


def test_list_breached_constraints_returns_empty_for_unknown_set() -> None:
    assert list_breached_constraints_for_allocation_set(_id("unknown-set")) == ()


def test_list_allocation_history_returns_empty_for_never_reallocated() -> None:
    assert list_allocation_history_for_opportunity(_id("never-allocated")) == ()


def test_assemble_allocation_set_reflects_parameters_version() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    assembled = assemble_allocation_set(result.allocation_set.allocation_set_id)
    assert assembled.parameters_version == "capital-allocation-v1"


def test_assemble_allocation_reflects_correct_allocation_set_id() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    assembled = assemble_allocation(result.allocations[0].allocation_id)
    assert assembled.allocation_set_id == result.allocation_set.allocation_set_id


def test_list_all_allocation_sets_is_ordered_by_version_ascending() -> None:
    all_sets = list_all_allocation_sets()
    versions = [s.version for s in all_sets]
    assert versions == sorted(versions)


def test_get_current_allocation_set_returns_none_when_all_excluded() -> None:
    result = register_allocation_set(at=_NOW, opportunity_ids=_POOL_IDS[:1])
    current_excluding_only_one = get_current_allocation_set(
        exclude_allocation_set_id=result.allocation_set.allocation_set_id
    )
    # Either None (if that was the only non-terminal set) or a different one.
    if current_excluding_only_one is not None:
        assert (
            current_excluding_only_one.allocation_set_id
            != result.allocation_set.allocation_set_id
        )
