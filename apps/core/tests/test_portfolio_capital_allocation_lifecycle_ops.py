"""`portfolio.capital_allocation.lifecycle_ops` tests. Requires a real
Postgres with migrations applied. `rank_opportunities()` is called
exactly once for this whole file.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.portfolio.capital_allocation.events import (
    list_events_for_allocation_set,
)
from aurum_core.portfolio.capital_allocation.generation import (
    AllocationCycleResult,
    register_allocation_set,
)
from aurum_core.portfolio.capital_allocation.lifecycle import AllocationLifecycleError
from aurum_core.portfolio.capital_allocation.lifecycle_ops import (
    archive_allocation_set,
    publish_allocation_set,
)
from aurum_core.portfolio.capital_allocation.repository import assemble_allocation_set
from aurum_core.research.edge_lifecycle import record_health_evaluation, register_edge
from aurum_core.research.opportunity_ranking import (
    evaluate_opportunity,
    rank_opportunities,
    register_opportunity,
)

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "lcops-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _build_pool(n: int = 3) -> tuple[str, ...]:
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


_POOL_IDS = _build_pool(3)


def _new_calculated_set(
    opportunity_ids: tuple[str, ...] = _POOL_IDS[:1], at: datetime = _NOW
) -> AllocationCycleResult:
    return register_allocation_set(at=at, opportunity_ids=opportunity_ids)


# --- publish_allocation_set -------------------------------------------------


def test_publish_allocation_set_from_calculated_succeeds() -> None:
    result = _new_calculated_set()
    published = publish_allocation_set(
        allocation_set_id=result.allocation_set.allocation_set_id,
        at=_NOW + timedelta(seconds=1),
    )
    assert published.status == "published"


def test_publish_allocation_set_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        publish_allocation_set(allocation_set_id=_id("unknown"), at=_NOW)


def test_publish_allocation_set_rejects_already_published() -> None:
    result = _new_calculated_set()
    set_id = result.allocation_set.allocation_set_id
    publish_allocation_set(allocation_set_id=set_id, at=_NOW + timedelta(seconds=1))
    with pytest.raises(AllocationLifecycleError):
        publish_allocation_set(allocation_set_id=set_id, at=_NOW + timedelta(seconds=2))


def test_publish_allocation_set_rejects_archived() -> None:
    result = _new_calculated_set()
    set_id = result.allocation_set.allocation_set_id
    archive_allocation_set(
        allocation_set_id=set_id, at=_NOW + timedelta(seconds=1), reason="test"
    )
    with pytest.raises(AllocationLifecycleError):
        publish_allocation_set(allocation_set_id=set_id, at=_NOW + timedelta(seconds=2))


def test_publish_allocation_set_rejects_superseded() -> None:
    first = _new_calculated_set(opportunity_ids=_POOL_IDS[1:2])
    register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=_POOL_IDS[1:2]
    )
    with pytest.raises(AllocationLifecycleError):
        publish_allocation_set(
            allocation_set_id=first.allocation_set.allocation_set_id,
            at=_NOW + timedelta(seconds=2),
        )


def test_publish_allocation_set_does_not_change_version() -> None:
    result = _new_calculated_set()
    set_id = result.allocation_set.allocation_set_id
    before_version = result.allocation_set.version
    published = publish_allocation_set(
        allocation_set_id=set_id, at=_NOW + timedelta(seconds=1)
    )
    assert published.version == before_version


# --- archive_allocation_set -------------------------------------------------


def test_archive_allocation_set_from_calculated_succeeds() -> None:
    result = _new_calculated_set()
    archived = archive_allocation_set(
        allocation_set_id=result.allocation_set.allocation_set_id,
        at=_NOW + timedelta(seconds=1),
        reason="rebalance",
    )
    assert archived.status == "archived"


def test_archive_allocation_set_from_published_succeeds() -> None:
    result = _new_calculated_set()
    set_id = result.allocation_set.allocation_set_id
    publish_allocation_set(allocation_set_id=set_id, at=_NOW + timedelta(seconds=1))
    archived = archive_allocation_set(
        allocation_set_id=set_id, at=_NOW + timedelta(seconds=2), reason="done"
    )
    assert archived.status == "archived"


def test_archive_allocation_set_from_superseded_succeeds() -> None:
    first = _new_calculated_set(opportunity_ids=_POOL_IDS[2:3])
    register_allocation_set(
        at=_NOW + timedelta(seconds=1), opportunity_ids=_POOL_IDS[2:3]
    )
    archived = archive_allocation_set(
        allocation_set_id=first.allocation_set.allocation_set_id,
        at=_NOW + timedelta(seconds=2),
        reason="stale",
    )
    assert archived.status == "archived"


def test_archive_allocation_set_rejects_already_archived() -> None:
    result = _new_calculated_set()
    set_id = result.allocation_set.allocation_set_id
    archive_allocation_set(
        allocation_set_id=set_id, at=_NOW + timedelta(seconds=1), reason="r1"
    )
    with pytest.raises(AllocationLifecycleError):
        archive_allocation_set(
            allocation_set_id=set_id, at=_NOW + timedelta(seconds=2), reason="r2"
        )


def test_archive_allocation_set_rejects_blank_reason() -> None:
    result = _new_calculated_set()
    with pytest.raises(ValueError, match="reason"):
        archive_allocation_set(
            allocation_set_id=result.allocation_set.allocation_set_id,
            at=_NOW + timedelta(seconds=1),
            reason="   ",
        )


def test_archive_allocation_set_raises_lookup_error_for_unknown_id() -> None:
    with pytest.raises(LookupError):
        archive_allocation_set(
            allocation_set_id=_id("unknown"), at=_NOW, reason="whatever"
        )


def test_archive_allocation_set_reason_is_recorded_verbatim() -> None:
    result = _new_calculated_set()
    set_id = result.allocation_set.allocation_set_id
    archive_allocation_set(
        allocation_set_id=set_id,
        at=_NOW + timedelta(seconds=1),
        reason="verbatim-reason",
    )
    events = list_events_for_allocation_set(set_id)
    archived_events = [e for e in events if e.kind == "AllocationArchived"]
    assert archived_events[0].payload["reason"] == "verbatim-reason"


def test_publish_then_archive_full_flow() -> None:
    result = _new_calculated_set(opportunity_ids=_POOL_IDS[:2])
    set_id = result.allocation_set.allocation_set_id
    publish_allocation_set(allocation_set_id=set_id, at=_NOW + timedelta(seconds=1))
    archived = archive_allocation_set(
        allocation_set_id=set_id,
        at=_NOW + timedelta(seconds=2),
        reason="cycle-complete",
    )
    assert archived.status == "archived"
    final = assemble_allocation_set(set_id)
    assert final.status == "archived"


# --- additional coverage (reusing the shared pool, no new ranking pass) -------------------------------------------------


def test_publish_allocation_set_fires_allocation_published_event() -> None:
    result = _new_calculated_set()
    set_id = result.allocation_set.allocation_set_id
    publish_allocation_set(allocation_set_id=set_id, at=_NOW + timedelta(seconds=1))
    events = list_events_for_allocation_set(set_id)
    assert any(e.kind == "AllocationPublished" for e in events)


def test_archive_allocation_set_fires_allocation_archived_event() -> None:
    result = _new_calculated_set()
    set_id = result.allocation_set.allocation_set_id
    archive_allocation_set(
        allocation_set_id=set_id, at=_NOW + timedelta(seconds=1), reason="test"
    )
    events = list_events_for_allocation_set(set_id)
    assert any(e.kind == "AllocationArchived" for e in events)


def test_archive_allocation_set_from_draft_via_low_level_insert_succeeds() -> None:
    """The state machine genuinely supports an isolated `draft` --
    exercised via the low-level `repository.insert_allocation_set`
    primitive, not through `register_allocation_set` (which always
    completes both `draft` and `calculated` atomically, ADR-0050
    Context)."""
    from aurum_core.portfolio.capital_allocation.repository import (
        insert_allocation_set,
    )

    set_id = _id("draft-only")
    insert_allocation_set(
        allocation_set_id=set_id,
        version=999_001,
        parameters_version="v1",
        cash_reserve_weight=D("0.1"),
        total_opportunities_considered=1,
        total_opportunities_allocated=1,
        created_at=_NOW,
    )
    assert assemble_allocation_set(set_id).status == "draft"
    archived = archive_allocation_set(
        allocation_set_id=set_id,
        at=_NOW + timedelta(seconds=1),
        reason="never calculated",
    )
    assert archived.status == "archived"


def test_publish_allocation_set_rejects_draft_status() -> None:
    from aurum_core.portfolio.capital_allocation.repository import (
        insert_allocation_set,
    )

    set_id = _id("draft-only")
    insert_allocation_set(
        allocation_set_id=set_id,
        version=999_002,
        parameters_version="v1",
        cash_reserve_weight=D("0.1"),
        total_opportunities_considered=1,
        total_opportunities_allocated=1,
        created_at=_NOW,
    )
    with pytest.raises(AllocationLifecycleError):
        publish_allocation_set(allocation_set_id=set_id, at=_NOW + timedelta(seconds=1))
