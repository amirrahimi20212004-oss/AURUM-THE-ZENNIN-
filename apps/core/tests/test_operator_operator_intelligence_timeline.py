"""`operator.operator_intelligence.timeline` tests. Requires a real
Postgres with migrations applied.

**`AllocationSet` is a global singleton** (ADR-0050 Context) -- the one
chain this file needs is built fresh, inline, within the one test
function that checks it immediately afterward, never a module-level
fixture (`[[aurum-test-isolation-pattern]]` Milestone 50 addendum,
extended cross-file).
"""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.operator.operator_intelligence.timeline import (
    reconstruct_operator_snapshot_for_date,
    reconstruct_operator_timeline,
)
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_reconstruct_snapshot_for_date_raises_for_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        reconstruct_operator_snapshot_for_date(as_of=datetime(2024, 1, 1))


def test_reconstruct_snapshot_for_date_far_past_is_empty() -> None:
    far_past = datetime(2000, 1, 1, tzinfo=UTC)
    snapshot = reconstruct_operator_snapshot_for_date(as_of=far_past)
    assert snapshot.facts.allocation_set is None
    assert snapshot.readiness.level == "not_ready"


def test_reconstruct_operator_timeline_raises_for_naive_start() -> None:
    now = datetime.now(UTC)
    with pytest.raises(ValueError, match="timezone-aware"):
        reconstruct_operator_timeline(
            start=datetime(2024, 1, 1), end=now, step=timedelta(days=1)
        )


def test_reconstruct_operator_timeline_raises_for_naive_end() -> None:
    now = datetime.now(UTC)
    with pytest.raises(ValueError, match="timezone-aware"):
        reconstruct_operator_timeline(
            start=now - timedelta(days=1),
            end=datetime(2024, 1, 1),
            step=timedelta(days=1),
        )


def test_reconstruct_operator_timeline_raises_for_end_before_start() -> None:
    now = datetime.now(UTC)
    with pytest.raises(ValueError, match="end must be"):
        reconstruct_operator_timeline(
            start=now, end=now - timedelta(days=1), step=timedelta(days=1)
        )


def test_reconstruct_operator_timeline_raises_for_nonpositive_step() -> None:
    now = datetime.now(UTC)
    with pytest.raises(ValueError, match="step must be positive"):
        reconstruct_operator_timeline(start=now, end=now, step=timedelta(0))


def test_reconstruct_operator_timeline_raises_for_negative_step() -> None:
    now = datetime.now(UTC)
    with pytest.raises(ValueError, match="step must be positive"):
        reconstruct_operator_timeline(start=now, end=now, step=timedelta(days=-1))


def test_reconstruct_operator_timeline_raises_when_exceeding_cap() -> None:
    now = datetime.now(UTC)
    with pytest.raises(ValueError, match="more than"):
        reconstruct_operator_timeline(
            start=now - timedelta(days=500), end=now, step=timedelta(days=1)
        )


def test_reconstruct_operator_timeline_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- single-point
    reconstruction, multi-point reconstruction, chronological ordering,
    start/end/step recording, and the fresh-chain-only-visible-at-its-
    own-instant boundary, all checked in a single pass."""
    at = datetime.now(UTC)
    chain = build_real_governance_chain(at=at)

    single_point = reconstruct_operator_timeline(
        start=at, end=at, step=timedelta(days=1)
    )
    assert len(single_point.snapshots) == 1
    assert single_point.snapshots[0].as_of == at
    assert single_point.snapshots[0].facts.allocation_set is not None
    assert (
        single_point.snapshots[0].facts.allocation_set.allocation_set_id
        == chain["allocation_set_id"]
    )

    start = at - timedelta(days=2)
    multi = reconstruct_operator_timeline(start=start, end=at, step=timedelta(days=1))
    assert len(multi.snapshots) == 3
    assert multi.snapshots[0].as_of == start
    assert multi.snapshots[-1].as_of == at
    timestamps = [s.as_of for s in multi.snapshots]
    assert timestamps == sorted(timestamps)
    assert multi.start == start
    assert multi.end == at
    assert multi.step == timedelta(days=1)

    latest = multi.snapshots[-1]
    assert latest.facts.allocation_set is not None
    assert latest.facts.allocation_set.allocation_set_id == chain["allocation_set_id"]

    earliest = multi.snapshots[0]
    assert (
        earliest.facts.allocation_set is None
        or earliest.facts.allocation_set.allocation_set_id != chain["allocation_set_id"]
    )
