"""`operator.daily_planning.lifecycle_ops` tests -- DB-dependent.
Requires a real Postgres with migrations applied.

**`DailyPlanVersion` is a global singleton** -- the one governance
chain/plan this file needs is built fresh, inline, within the one test
function that checks it immediately afterward.
"""

from datetime import UTC, datetime

import pytest

from aurum_core.operator.daily_planning.generation import generate_daily_plan
from aurum_core.operator.daily_planning.lifecycle import DailyPlanLifecycleError
from aurum_core.operator.daily_planning.lifecycle_ops import (
    acknowledge_daily_plan,
    archive_daily_plan,
    publish_daily_plan,
    supersede_daily_plan,
)
from aurum_core.operator.daily_planning.repository import assemble_daily_plan_version
from aurum_core.operator.daily_planning.timeline import (
    reconstruct_daily_planning_timeline,
)
from support.operator_intelligence_fixtures import build_real_governance_chain


def test_lifecycle_ops_full_chain_end_to_end() -> None:
    """One comprehensive test, one fresh inline chain -- publish,
    acknowledge, and archive all succeed in the legal order, each event
    is recorded, and illegal transitions/blank inputs are rejected."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    version_id = result.daily_plan_version.daily_plan_version_id
    assert result.daily_plan_version.status == "generated"

    published = publish_daily_plan(daily_plan_version_id=version_id, at=at)
    assert published.status == "published"

    acknowledge_daily_plan(
        daily_plan_version_id=version_id, at=at, acknowledged_by="operator-1"
    )

    with pytest.raises(ValueError, match="non-empty"):
        acknowledge_daily_plan(
            daily_plan_version_id=version_id, at=at, acknowledged_by=""
        )

    archived = archive_daily_plan(
        daily_plan_version_id=version_id, at=at, reason="test archival"
    )
    assert archived.status == "archived"

    with pytest.raises(DailyPlanLifecycleError):
        publish_daily_plan(daily_plan_version_id=version_id, at=at)

    with pytest.raises(ValueError, match="non-empty"):
        archive_daily_plan(daily_plan_version_id=version_id, at=at, reason="")

    timeline = reconstruct_daily_planning_timeline(version_id)
    kinds = [e.kind for e in timeline.events]
    assert kinds == [
        "DailyPlanCreated",
        "DailyPlanGenerated",
        "DailyPlanPublished",
        "DailyPlanAcknowledged",
        "DailyPlanArchived",
    ]

    final = assemble_daily_plan_version(version_id)
    assert final.status == "archived"


def test_supersede_daily_plan_legal_from_generated() -> None:
    """A second, distinct fresh inline chain -- `generated -> superseded`
    is a legal direct skip, never reaching `published`."""
    at = datetime.now(UTC)
    build_real_governance_chain(at=at, validate=False, publish=False)
    result = generate_daily_plan(plan_date=at.date(), at=at)
    version_id = result.daily_plan_version.daily_plan_version_id

    superseded = supersede_daily_plan(
        daily_plan_version_id=version_id,
        superseded_by_daily_plan_version_id="some-other-version",
        at=at,
    )
    assert superseded.status == "superseded"

    with pytest.raises(DailyPlanLifecycleError):
        publish_daily_plan(daily_plan_version_id=version_id, at=at)


def test_publish_daily_plan_raises_for_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        publish_daily_plan(daily_plan_version_id="whatever", at=datetime(2024, 1, 1))


def test_acknowledge_daily_plan_raises_for_unknown_plan() -> None:
    at = datetime.now(UTC)
    with pytest.raises(LookupError):
        acknowledge_daily_plan(
            daily_plan_version_id="does-not-exist", at=at, acknowledged_by="operator-1"
        )
