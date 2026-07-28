"""Historical Audit Support (`docs/71` §16, ADR-0055). Unlike
`operator_intelligence.timeline`'s own disclosed "status is not a full
historical replay" limitation (that module persists nothing of its own,
ADR-0054 Context), `DailyPlanningTimeline` reconstructs a genuinely
**complete** audit trail -- every event this subpackage's own
`DailyPlanEventRow` ever recorded for a plan version (`DailyPlanCreated`
/`DailyPlanGenerated`/`DailyPlanPublished`/`DailyPlanSuperseded`/
`DailyPlanArchived`/`DailyPlanAcknowledged`, plus the two per-entry
informational kinds) is real, immutable, and read back verbatim -- no
recomputation, no disclosed simplification.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from aurum_core.operator.daily_planning import events, repository

_MAX_HISTORY_VERSIONS = 400
"""Mirrors `operator_intelligence.timeline`'s own 400-snapshot cap --
a fixed, disclosed limit protecting against an accidentally enormous
query, never silently truncated."""


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanningEvent:
    kind: str
    payload: dict[str, Any]
    recorded_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyPlanningTimeline:
    daily_plan_version_id: str
    events: tuple[DailyPlanningEvent, ...]


def reconstruct_daily_planning_timeline(
    daily_plan_version_id: str,
) -> DailyPlanningTimeline:
    """`docs/71` §16. Every event ever recorded for one plan version, in
    the order it was recorded -- covers plan creation, evidence updates,
    priority changes, publication, supersession, and operator
    acknowledgement, per the instruction's own list. Raises
    `LookupError` if the plan version does not exist."""
    repository.assemble_daily_plan_version(daily_plan_version_id)
    rows = events.list_events_for_plan(daily_plan_version_id)
    return DailyPlanningTimeline(
        daily_plan_version_id=daily_plan_version_id,
        events=tuple(
            DailyPlanningEvent(
                kind=r.kind, payload=r.payload, recorded_at=r.recorded_at
            )
            for r in rows
        ),
    )


def list_daily_plan_history_for_date_range(
    *, start_date: date, end_date: date
) -> tuple[repository.DailyPlanVersion, ...]:
    """`docs/71` §16. Every plan version ever generated whose own
    `plan_date` falls within `[start_date, end_date]`, chronologically
    -- reconstructs "what Aurum recommended" for any historical trading
    day directly from real persisted rows, never a live recomputation.
    Raises `ValueError` if `end_date < start_date` or the range would
    require enumerating more than `_MAX_HISTORY_VERSIONS` plan-dates."""
    if end_date < start_date:
        raise ValueError("end_date must not be before start_date")
    span_days = (end_date - start_date).days + 1
    if span_days > _MAX_HISTORY_VERSIONS:
        raise ValueError(
            f"date range spans {span_days} days, exceeding the "
            f"{_MAX_HISTORY_VERSIONS}-day cap"
        )
    versions: list[repository.DailyPlanVersion] = []
    current = start_date
    while current <= end_date:
        versions.extend(repository.list_daily_plan_versions_by_date(current))
        current = current + timedelta(days=1)
    return tuple(sorted(versions, key=lambda v: v.version))
