"""`research_scheduler.repository` tests. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research_scheduler.events import record_event
from aurum_core.research_scheduler.repository import (
    DuplicateJobError,
    assemble_research_job,
    insert_job,
)

_NOW = datetime.now(UTC)


def _job_id() -> str:
    return f"rs-test-{uuid4().hex[:12]}"


def test_insert_job_creates_pending_status() -> None:
    job_id = _job_id()
    insert_job(
        job_id=job_id,
        research_domain="intraday_research",
        manual_priority=Decimal("42"),
        created_at=_NOW,
        dependencies=(),
    )
    job = assemble_research_job(job_id)
    assert job.status == "pending"
    assert job.manual_priority == Decimal("42")
    assert job.dependencies == ()
    assert job.retry_count == 0
    assert job.scheduled_execution_time is None


def test_insert_job_rejects_duplicate_job_id() -> None:
    job_id = _job_id()
    insert_job(
        job_id=job_id,
        research_domain="intraday_research",
        manual_priority=Decimal("1"),
        created_at=_NOW,
        dependencies=(),
    )
    with pytest.raises(DuplicateJobError):
        insert_job(
            job_id=job_id,
            research_domain="intraday_research",
            manual_priority=Decimal("2"),
            created_at=_NOW,
            dependencies=(),
        )


def test_insert_job_rejects_unknown_domain() -> None:
    with pytest.raises(ValueError, match="research_domain"):
        insert_job(
            job_id=_job_id(),
            research_domain="not_a_real_domain",  # type: ignore[arg-type]
            manual_priority=Decimal("1"),
            created_at=_NOW,
            dependencies=(),
        )


def test_assemble_research_job_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_research_job(_job_id())


def test_status_resolves_from_latest_event() -> None:
    job_id = _job_id()
    insert_job(
        job_id=job_id,
        research_domain="intraday_research",
        manual_priority=Decimal("1"),
        created_at=_NOW,
        dependencies=(),
    )
    record_event(
        job_id=job_id,
        kind="SCHEDULED",
        payload={"scheduled_execution_time": _NOW.isoformat()},
        recorded_at=_NOW,
    )
    assert assemble_research_job(job_id).status == "scheduled"

    record_event(job_id=job_id, kind="STARTED", payload={}, recorded_at=_NOW)
    assert assemble_research_job(job_id).status == "running"

    record_event(
        job_id=job_id,
        kind="COMPLETED",
        payload={"result_summary": "done", "execution_duration_seconds": "1.5"},
        recorded_at=_NOW,
    )
    job = assemble_research_job(job_id)
    assert job.status == "completed"
    assert job.result_summary == "done"
    assert job.execution_duration_seconds == Decimal("1.5")
    assert job.failure_reason is None


def test_retried_re_enters_scheduled_and_increments_retry_count() -> None:
    job_id = _job_id()
    insert_job(
        job_id=job_id,
        research_domain="intraday_research",
        manual_priority=Decimal("1"),
        created_at=_NOW,
        dependencies=(),
    )
    record_event(
        job_id=job_id,
        kind="FAILED",
        payload={"failure_reason": "boom"},
        recorded_at=_NOW,
    )
    assert assemble_research_job(job_id).failure_reason == "boom"

    record_event(
        job_id=job_id,
        kind="RETRIED",
        payload={"scheduled_execution_time": _NOW.isoformat()},
        recorded_at=_NOW,
    )
    job = assemble_research_job(job_id)
    assert job.status == "scheduled"
    assert job.retry_count == 1
    assert job.scheduled_execution_time == _NOW
    # The prior attempt's failure reason must not linger once rescheduled.
    assert job.failure_reason is None
    # Left permanently "scheduled" and due, this job would be eligible
    # for dequeue in every later test run against this persistent DB.
    record_event(job_id=job_id, kind="CANCELLED", payload={}, recorded_at=_NOW)


def test_reprioritized_changes_manual_priority_without_changing_status() -> None:
    job_id = _job_id()
    insert_job(
        job_id=job_id,
        research_domain="intraday_research",
        manual_priority=Decimal("10"),
        created_at=_NOW,
        dependencies=(),
    )
    record_event(
        job_id=job_id,
        kind="REPRIORITIZED",
        payload={"manual_priority": "99"},
        recorded_at=_NOW,
    )
    job = assemble_research_job(job_id)
    assert job.manual_priority == Decimal("99")
    assert job.status == "pending"


def test_cancelled_preserves_last_known_failure_reason() -> None:
    job_id = _job_id()
    insert_job(
        job_id=job_id,
        research_domain="intraday_research",
        manual_priority=Decimal("1"),
        created_at=_NOW,
        dependencies=(),
    )
    record_event(
        job_id=job_id,
        kind="FAILED",
        payload={"failure_reason": "boom"},
        recorded_at=_NOW,
    )
    record_event(
        job_id=job_id,
        kind="CANCELLED",
        payload={"reason": "abandoned"},
        recorded_at=_NOW,
    )
    job = assemble_research_job(job_id)
    assert job.status == "cancelled"
    assert job.failure_reason == "boom"


def test_dependencies_are_recorded_and_returned() -> None:
    job_id = _job_id()
    dep_a, dep_b = _job_id(), _job_id()
    insert_job(
        job_id=job_id,
        research_domain="intraday_research",
        manual_priority=Decimal("1"),
        created_at=_NOW,
        dependencies=(dep_a, dep_b),
    )
    job = assemble_research_job(job_id)
    assert job.dependencies == (dep_a, dep_b)
