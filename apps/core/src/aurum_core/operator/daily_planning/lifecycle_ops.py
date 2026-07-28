"""`publish_daily_plan`/`supersede_daily_plan`/`archive_daily_plan`/
`acknowledge_daily_plan` -- the four lifecycle operations beyond
`generation.generate_daily_plan` itself (`docs/71` §3, ADR-0055).
Mirrors `decision_authorization.lifecycle_ops`'s identical shape:
publication/supersession/archival are distinct, separately-invoked
acts, `archive_daily_plan` is the universal escape hatch legal from any
non-terminal status, and `acknowledge_daily_plan` records a fact
without changing `status` at all (`lifecycle.py` Context).
"""

from datetime import datetime

from aurum_core.common.time import require_utc
from aurum_core.operator.daily_planning import events, repository
from aurum_core.operator.daily_planning.lifecycle import (
    assert_legal_daily_plan_transition,
)


def publish_daily_plan(
    *, daily_plan_version_id: str, at: datetime
) -> repository.DailyPlanVersion:
    """`docs/71` §3. Requires the plan version to exist and be in status
    `generated`."""
    require_utc(at, field_name="at")
    version = repository.assemble_daily_plan_version(daily_plan_version_id)
    assert_legal_daily_plan_transition(version.status, "published")
    events.record_event(
        daily_plan_version_id=daily_plan_version_id,
        kind="DailyPlanPublished",
        payload={},
        recorded_at=at,
    )
    return repository.assemble_daily_plan_version(daily_plan_version_id)


def supersede_daily_plan(
    *,
    daily_plan_version_id: str,
    superseded_by_daily_plan_version_id: str,
    at: datetime,
) -> repository.DailyPlanVersion:
    """`docs/71` §3. Legal from `generated` or `published` (a plan can
    be regenerated before it is ever published, or superseded after)."""
    require_utc(at, field_name="at")
    version = repository.assemble_daily_plan_version(daily_plan_version_id)
    assert_legal_daily_plan_transition(version.status, "superseded")
    events.record_event(
        daily_plan_version_id=daily_plan_version_id,
        kind="DailyPlanSuperseded",
        payload={
            "superseded_by_daily_plan_version_id": superseded_by_daily_plan_version_id
        },
        recorded_at=at,
    )
    return repository.assemble_daily_plan_version(daily_plan_version_id)


def archive_daily_plan(
    *, daily_plan_version_id: str, at: datetime, reason: str
) -> repository.DailyPlanVersion:
    """`docs/71` §3. Legal from any non-terminal status. Requires a
    non-blank `reason`."""
    if not reason.strip():
        raise ValueError("reason must be a non-empty string")
    require_utc(at, field_name="at")
    version = repository.assemble_daily_plan_version(daily_plan_version_id)
    assert_legal_daily_plan_transition(version.status, "archived")
    events.record_event(
        daily_plan_version_id=daily_plan_version_id,
        kind="DailyPlanArchived",
        payload={"reason": reason},
        recorded_at=at,
    )
    return repository.assemble_daily_plan_version(daily_plan_version_id)


def acknowledge_daily_plan(
    *, daily_plan_version_id: str, at: datetime, acknowledged_by: str
) -> None:
    """`docs/71` §14's own "Operator acknowledgement" -- a fact recorded
    for `DailyPlanningTimeline`, never a status transition
    (`lifecycle.py` Context). Requires a non-blank `acknowledged_by` and
    that the plan version genuinely exist (raises `LookupError`
    otherwise, via `assemble_daily_plan_version`)."""
    if not acknowledged_by.strip():
        raise ValueError("acknowledged_by must be a non-empty string")
    require_utc(at, field_name="at")
    repository.assemble_daily_plan_version(daily_plan_version_id)
    events.record_event(
        daily_plan_version_id=daily_plan_version_id,
        kind="DailyPlanAcknowledged",
        payload={"acknowledged_by": acknowledged_by},
        recorded_at=at,
    )
