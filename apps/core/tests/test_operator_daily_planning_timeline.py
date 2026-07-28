"""`operator.daily_planning.timeline` tests -- DB-dependent. Requires a
real Postgres with migrations applied.

**`DailyPlanVersion` is a global singleton** -- every chain/plan here is
built fresh, inline, within the one test function that checks it
immediately afterward.
"""

from datetime import UTC, date, datetime

import pytest

from aurum_core.operator.daily_planning.generation import generate_daily_plan
from aurum_core.operator.daily_planning.lifecycle_ops import (
    acknowledge_daily_plan,
    archive_daily_plan,
    publish_daily_plan,
)
from aurum_core.operator.daily_planning.timeline import (
    list_daily_plan_history_for_date_range,
    reconstruct_daily_planning_timeline,
)
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_reconstruct_daily_planning_timeline_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- every lifecycle
    event (creation, generation, publication, acknowledgement, archival)
    is recorded in real, immutable, chronological order."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    version_id = result.daily_plan_version.daily_plan_version_id

    publish_daily_plan(daily_plan_version_id=version_id, at=at)
    acknowledge_daily_plan(
        daily_plan_version_id=version_id, at=at, acknowledged_by="op-1"
    )
    archive_daily_plan(daily_plan_version_id=version_id, at=at, reason="test")

    timeline = reconstruct_daily_planning_timeline(version_id)
    assert timeline.daily_plan_version_id == version_id
    kinds = [e.kind for e in timeline.events]
    assert kinds == [
        "DailyPlanCreated",
        "DailyPlanGenerated",
        "DailyPlanPublished",
        "DailyPlanAcknowledged",
        "DailyPlanArchived",
    ]
    acknowledged_event = next(
        e for e in timeline.events if e.kind == "DailyPlanAcknowledged"
    )
    assert acknowledged_event.payload["acknowledged_by"] == "op-1"

    with pytest.raises(LookupError):
        reconstruct_daily_planning_timeline("does-not-exist")


def test_reconstruct_daily_planning_timeline_draft_only_has_two_events() -> None:
    at = datetime.now(UTC)
    build_real_governance_chain(at=at, validate=False, publish=False)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    timeline = reconstruct_daily_planning_timeline(
        result.daily_plan_version.daily_plan_version_id
    )
    assert [e.kind for e in timeline.events] == [
        "DailyPlanCreated",
        "DailyPlanGenerated",
    ]


def test_list_daily_plan_history_for_date_range_scoped_to_marker_date() -> None:
    at = datetime.now(UTC)
    marker_date = date(2031, 6, 1)
    build_real_governance_chain(at=at, validate=False, publish=False)
    result = generate_daily_plan(plan_date=marker_date, at=at)

    history = list_daily_plan_history_for_date_range(
        start_date=marker_date, end_date=marker_date
    )
    assert result.daily_plan_version.daily_plan_version_id in {
        v.daily_plan_version_id for v in history
    }
    assert all(v.plan_date == marker_date for v in history)

    empty_history = list_daily_plan_history_for_date_range(
        start_date=date(2031, 6, 2), end_date=date(2031, 6, 2)
    )
    assert result.daily_plan_version.daily_plan_version_id not in {
        v.daily_plan_version_id for v in empty_history
    }


def test_list_daily_plan_history_raises_for_end_before_start() -> None:
    with pytest.raises(ValueError, match="end_date must not be before start_date"):
        list_daily_plan_history_for_date_range(
            start_date=date(2031, 1, 2), end_date=date(2031, 1, 1)
        )


def test_list_daily_plan_history_raises_for_range_exceeding_cap() -> None:
    with pytest.raises(ValueError, match="exceeding the"):
        list_daily_plan_history_for_date_range(
            start_date=date(2020, 1, 1), end_date=date(2025, 1, 1)
        )
