"""Domain events for `DailyPlan` (`docs/71` §5, ADR-0055) -- eight kinds
(`lifecycle.DailyPlanEventKind`), five status-bearing plus three purely
informational (`DailyPlanAcknowledged`/`WatchlistPriorityChanged`/
`DailyPlanningEvidenceRecorded`, per `lifecycle.py`'s own Context).
`record_event`/`list_events_for_plan` are the low-level append-only
primitives every other function in this subpackage writes/reads through
-- mirrors `decision_authorization.events`'/`risk_governance.events`'
identical shape.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select

from aurum_core.operator.daily_planning.lifecycle import (
    ALL_DAILY_PLAN_EVENT_KINDS,
    DailyPlanEventKind,
)
from aurum_core.operator.daily_planning.models import DailyPlanEventRow
from aurum_core.operator.db import session_scope


def record_event(
    *,
    daily_plan_version_id: str,
    kind: DailyPlanEventKind,
    payload: dict[str, Any],
    recorded_at: datetime,
) -> None:
    if kind not in ALL_DAILY_PLAN_EVENT_KINDS:
        raise ValueError(
            f"kind must be one of {sorted(ALL_DAILY_PLAN_EVENT_KINDS)}, got {kind!r}"
        )
    with session_scope() as session:
        session.add(
            DailyPlanEventRow(
                daily_plan_version_id=daily_plan_version_id,
                kind=kind,
                payload=payload,
                recorded_at=recorded_at,
            )
        )


def list_events_for_plan(daily_plan_version_id: str) -> tuple[DailyPlanEventRow, ...]:
    """Every event ever recorded for `daily_plan_version_id`, in `id`
    (insertion) order -- the same "append order is the natural, honest
    order" convention every other module's `list_events_for_*` already
    uses."""
    with session_scope() as session:
        rows = (
            session.execute(
                select(DailyPlanEventRow)
                .where(DailyPlanEventRow.daily_plan_version_id == daily_plan_version_id)
                .order_by(DailyPlanEventRow.id)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanCreated:
    daily_plan_version_id: str
    plan_date: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanGenerated:
    daily_plan_version_id: str
    watchlist_entry_count: int
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanPublished:
    daily_plan_version_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanSuperseded:
    daily_plan_version_id: str
    superseded_by_daily_plan_version_id: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanArchived:
    daily_plan_version_id: str
    reason: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanAcknowledged:
    daily_plan_version_id: str
    acknowledged_by: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class WatchlistPriorityChanged:
    daily_plan_version_id: str
    opportunity_id: str
    previous_priority_level: str
    new_priority_level: str
    at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanningEvidenceRecorded:
    daily_plan_version_id: str
    daily_planning_evidence_id: str
    evidence_type: str
    at: datetime
