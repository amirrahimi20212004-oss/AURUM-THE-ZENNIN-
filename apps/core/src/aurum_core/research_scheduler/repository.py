"""The assembled `ResearchJob` read model (`docs/44` §4.3) -- mirrors
`discovery.research_unit.ResearchUnit`'s "immutable row + fields
resolved fresh from the event log" assembly exactly. Every derived
field (`status`, `retry_count`, `scheduled_execution_time`,
`execution_duration_seconds`, `result_summary`, `failure_reason`,
`manual_priority`) is recomputed from `research_scheduler_events` at
read time -- never cached, never a mutable column (P-06).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.research_scheduler.db import session_scope
from aurum_core.research_scheduler.events import list_events_for_job, record_event
from aurum_core.research_scheduler.models import ResearchJobRow
from aurum_core.research_scheduler.vocabulary import (
    JobStatus,
    ResearchDomain,
    is_valid_research_domain,
)

_STATUS_BY_KIND: dict[str, JobStatus] = {
    "JOB_CREATED": "pending",
    "SCHEDULED": "scheduled",
    "STARTED": "running",
    "COMPLETED": "completed",
    "FAILED": "failed",
    "CANCELLED": "cancelled",
    "RETRIED": "scheduled",
}
"""`REPRIORITIZED` is deliberately absent -- it never changes status."""


class DuplicateJobError(ValueError):
    """Raised when `insert_job` is asked to create a `job_id` that
    already exists -- a research job is a fact, never silently
    overwritten (docs/02 P-06, mirrors `portfolio.registry`'s identical
    "conflicting re-registration raises" discipline)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchJob:
    job_id: str
    research_domain: ResearchDomain
    manual_priority: Decimal
    created_at: datetime
    dependencies: tuple[str, ...]
    status: JobStatus
    scheduled_execution_time: datetime | None
    retry_count: int
    execution_duration_seconds: Decimal | None
    result_summary: str | None
    failure_reason: str | None


def insert_job(
    *,
    job_id: str,
    research_domain: ResearchDomain,
    manual_priority: Decimal,
    created_at: datetime,
    dependencies: tuple[str, ...],
) -> None:
    if not job_id.strip():
        raise ValueError("job_id must be a non-empty string")
    if not is_valid_research_domain(research_domain):
        raise ValueError(f"unknown research_domain {research_domain!r}")
    require_utc(created_at, field_name="created_at")
    with session_scope() as session:
        if session.get(ResearchJobRow, job_id) is not None:
            raise DuplicateJobError(f"job_id {job_id!r} already exists")
        session.add(
            ResearchJobRow(
                job_id=job_id,
                research_domain=research_domain,
                manual_priority=str(manual_priority),
                created_at=created_at,
                dependencies=list(dependencies),
            )
        )
    record_event(
        job_id=job_id,
        kind="JOB_CREATED",
        payload={"research_domain": research_domain},
        recorded_at=created_at,
    )


def get_job_row(job_id: str) -> ResearchJobRow | None:
    with session_scope() as session:
        return session.get(ResearchJobRow, job_id)


def list_job_rows_by_domain(
    research_domain: ResearchDomain,
) -> tuple[ResearchJobRow, ...]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(ResearchJobRow)
                .where(ResearchJobRow.research_domain == research_domain)
                .order_by(ResearchJobRow.created_at)
            )
            .scalars()
            .all()
        )
        return tuple(rows)


def assemble_research_job(job_id: str) -> ResearchJob:
    row = get_job_row(job_id)
    if row is None:
        raise LookupError(f"no research job {job_id!r}")
    events = list_events_for_job(job_id)

    status: JobStatus = "pending"
    manual_priority = Decimal(row.manual_priority)
    scheduled_execution_time: datetime | None = None
    retry_count = 0
    execution_duration_seconds: Decimal | None = None
    result_summary: str | None = None
    failure_reason: str | None = None

    for event in events:
        if event.kind in _STATUS_BY_KIND:
            status = _STATUS_BY_KIND[event.kind]
        if event.kind in ("SCHEDULED", "RETRIED"):
            raw = event.payload.get("scheduled_execution_time")
            scheduled_execution_time = datetime.fromisoformat(raw) if raw else None
        if event.kind == "RETRIED":
            retry_count += 1
        if event.kind == "REPRIORITIZED":
            manual_priority = Decimal(event.payload["manual_priority"])
        if event.kind == "COMPLETED":
            result_summary = event.payload.get("result_summary")
            duration = event.payload.get("execution_duration_seconds")
            execution_duration_seconds = (
                Decimal(duration) if duration is not None else None
            )
            failure_reason = None
        if event.kind == "FAILED":
            failure_reason = event.payload.get("failure_reason")
        if event.kind in ("STARTED", "SCHEDULED", "RETRIED"):
            # A fresh run (after a retry) clears any stale result/
            # failure detail from a prior attempt -- never let a
            # previous attempt's failure reason linger on a job that
            # has since been rescheduled or is running again. A
            # cancellation deliberately does *not* clear these -- the
            # last known outcome detail stays visible for audit.
            failure_reason = None
            result_summary = None
            execution_duration_seconds = None

    return ResearchJob(
        job_id=row.job_id,
        research_domain=row.research_domain,  # type: ignore[arg-type]
        manual_priority=manual_priority,
        created_at=row.created_at,
        dependencies=tuple(row.dependencies),
        status=status,
        scheduled_execution_time=scheduled_execution_time,
        retry_count=retry_count,
        execution_duration_seconds=execution_duration_seconds,
        result_summary=result_summary,
        failure_reason=failure_reason,
    )
