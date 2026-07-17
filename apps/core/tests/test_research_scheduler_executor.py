"""`research_scheduler.executor` tests. Requires a real Postgres with
migrations applied.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.common.clock import SimulatedClock
from aurum_core.research_scheduler.executor import (
    ResearchJobExecutionError,
    ResearchJobOutcome,
    run_job,
)
from aurum_core.research_scheduler.queue import dequeue, enqueue, schedule
from aurum_core.research_scheduler.repository import ResearchJob
from aurum_core.research_scheduler.vocabulary import LifecycleError, ResearchDomain

_NOW = datetime.now(UTC)


def _job_id() -> str:
    return f"rs-exec-test-{uuid4().hex[:12]}"


@dataclass(frozen=True, slots=True, kw_only=True)
class _SucceedingExecutor:
    def execute(self, job: ResearchJob) -> ResearchJobOutcome:
        return ResearchJobOutcome(result_summary=f"processed {job.job_id}")


@dataclass(frozen=True, slots=True, kw_only=True)
class _FailingExecutor:
    def execute(self, job: ResearchJob) -> ResearchJobOutcome:
        raise ResearchJobExecutionError("deliberate test failure")


@dataclass(frozen=True, slots=True, kw_only=True)
class _CrashingExecutor:
    def execute(self, job: ResearchJob) -> ResearchJobOutcome:
        raise RuntimeError("unexpected crash")


@dataclass(frozen=True, slots=True, kw_only=True)
class _SlowExecutor:
    clock: SimulatedClock
    advance: timedelta

    def execute(self, job: ResearchJob) -> ResearchJobOutcome:
        self.clock.advance_to(self.clock.now() + self.advance)
        return ResearchJobOutcome(result_summary="eventually finished")


def _running_job(domain: ResearchDomain = "intraday_research") -> ResearchJob:
    job = enqueue(
        research_domain=domain,
        manual_priority=Decimal("1"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    schedule(job_id=job.job_id, scheduled_execution_time=_NOW, at=_NOW)
    clock = SimulatedClock()
    clock.advance_to(_NOW)
    started = dequeue(
        clock=clock, max_concurrent_jobs=1000, eligible_domains=frozenset({domain})
    )
    assert started is not None
    assert started.job_id == job.job_id
    return started


def test_run_job_requires_running_status() -> None:
    job = enqueue(
        research_domain="intraday_research",
        manual_priority=Decimal("1"),
        created_at=_NOW,
    )
    clock = SimulatedClock()
    clock.advance_to(_NOW)
    with pytest.raises(LifecycleError):
        run_job(
            job.job_id,
            executor=_SucceedingExecutor(),
            clock=clock,
            execution_timeout_seconds=60,
        )


def test_run_job_success_records_completion() -> None:
    job = _running_job()
    clock = SimulatedClock()
    clock.advance_to(_NOW)
    result = run_job(
        job.job_id,
        executor=_SucceedingExecutor(),
        clock=clock,
        execution_timeout_seconds=60,
    )
    assert result.status == "completed"
    assert result.result_summary == f"processed {job.job_id}"
    assert result.execution_duration_seconds == Decimal("0")


def test_run_job_failure_records_failure_reason() -> None:
    job = _running_job()
    clock = SimulatedClock()
    clock.advance_to(_NOW)
    result = run_job(
        job.job_id,
        executor=_FailingExecutor(),
        clock=clock,
        execution_timeout_seconds=60,
    )
    assert result.status == "failed"
    assert result.failure_reason == "deliberate test failure"


def test_run_job_unhandled_exception_becomes_a_failure_not_a_crash() -> None:
    job = _running_job()
    clock = SimulatedClock()
    clock.advance_to(_NOW)
    result = run_job(
        job.job_id,
        executor=_CrashingExecutor(),
        clock=clock,
        execution_timeout_seconds=60,
    )
    assert result.status == "failed"
    assert "unexpected crash" in (result.failure_reason or "")


def test_run_job_exceeding_timeout_becomes_a_failure() -> None:
    job = _running_job()
    clock = SimulatedClock()
    clock.advance_to(_NOW)
    slow = _SlowExecutor(clock=clock, advance=timedelta(seconds=120))
    result = run_job(
        job.job_id, executor=slow, clock=clock, execution_timeout_seconds=60
    )
    assert result.status == "failed"
    assert "timeout" in (result.failure_reason or "")


def test_run_job_within_timeout_completes() -> None:
    job = _running_job()
    clock = SimulatedClock()
    clock.advance_to(_NOW)
    slow = _SlowExecutor(clock=clock, advance=timedelta(seconds=5))
    result = run_job(
        job.job_id, executor=slow, clock=clock, execution_timeout_seconds=60
    )
    assert result.status == "completed"
    assert result.execution_duration_seconds == Decimal("5")
