"""`research_scheduler.scheduler` (`ResearchScheduler.run_once`) tests.
Requires a real Postgres with migrations applied.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from aurum_core.common.clock import SimulatedClock
from aurum_core.research_scheduler.executor import ResearchJobOutcome
from aurum_core.research_scheduler.queue import cancel, enqueue, schedule
from aurum_core.research_scheduler.repository import ResearchJob
from aurum_core.research_scheduler.scheduler import ResearchScheduler, SchedulerConfig
from aurum_core.research_scheduler.vocabulary import ResearchDomain

_NOW = datetime.now(UTC)


def _job_id() -> str:
    return f"rs-sched-test-{uuid4().hex[:12]}"


@dataclass(frozen=True, slots=True, kw_only=True)
class _EchoExecutor:
    def execute(self, job: ResearchJob) -> ResearchJobOutcome:
        return ResearchJobOutcome(result_summary=f"echo {job.job_id}")


def _make_clock() -> SimulatedClock:
    clock = SimulatedClock()
    clock.advance_to(_NOW)
    return clock


def test_scheduler_config_rejects_invalid_values() -> None:
    import pytest

    with pytest.raises(ValueError, match="max_concurrent_jobs"):
        SchedulerConfig(max_concurrent_jobs=0)
    with pytest.raises(ValueError, match="retry_limit"):
        SchedulerConfig(retry_limit=-1)


def test_run_once_with_no_executors_returns_empty() -> None:
    scheduler = ResearchScheduler(config=SchedulerConfig(), clock=_make_clock())
    assert scheduler.run_once(executor_by_domain={}) == ()


def test_run_once_runs_a_due_scheduled_job() -> None:
    domain: ResearchDomain = "intraday_research"
    job = enqueue(
        research_domain=domain,
        manual_priority=Decimal("100"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    schedule(job_id=job.job_id, scheduled_execution_time=_NOW, at=_NOW)

    scheduler = ResearchScheduler(
        config=SchedulerConfig(max_concurrent_jobs=10), clock=_make_clock()
    )
    results = scheduler.run_once(executor_by_domain={domain: _EchoExecutor()})
    completed_ids = {r.job_id for r in results}
    assert job.job_id in completed_ids
    matching = next(r for r in results if r.job_id == job.job_id)
    assert matching.status == "completed"
    assert matching.result_summary == f"echo {job.job_id}"


def test_run_once_never_touches_a_domain_with_no_registered_executor() -> None:
    domain: ResearchDomain = "relationship_discovery"
    job = enqueue(
        research_domain=domain,
        manual_priority=Decimal("999999"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    schedule(job_id=job.job_id, scheduled_execution_time=_NOW, at=_NOW)

    scheduler = ResearchScheduler(config=SchedulerConfig(), clock=_make_clock())
    results = scheduler.run_once(
        executor_by_domain={"intraday_research": _EchoExecutor()}
    )
    assert job.job_id not in {r.job_id for r in results}

    from aurum_core.research_scheduler.repository import assemble_research_job

    # Never dequeued into "running" with nothing able to finish it.
    assert assemble_research_job(job.job_id).status == "scheduled"
    # Left permanently "scheduled" at priority 999999, this job would
    # outrank every other job in this domain in later runs against this
    # persistent DB.
    cancel(job_id=job.job_id, reason="test cleanup", at=_NOW)


def test_run_once_processes_ready_jobs_sequentially_even_with_a_tight_cap() -> None:
    """`max_concurrent_jobs` is admission control on how many jobs may
    simultaneously hold `running` status (ADR-0028 Consequences item 1)
    -- since `run_once` executes synchronously, one job always finishes
    (freeing the one slot) before the next is dequeued, so a cap of 1
    still drains every ready job in the same tick, one at a time, never
    two truly in parallel."""
    domain: ResearchDomain = "systematic_macro_research"
    job_a = enqueue(
        research_domain=domain,
        manual_priority=Decimal("999999"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    job_b = enqueue(
        research_domain=domain,
        manual_priority=Decimal("999998"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    schedule(job_id=job_a.job_id, scheduled_execution_time=_NOW, at=_NOW)
    schedule(job_id=job_b.job_id, scheduled_execution_time=_NOW, at=_NOW)

    scheduler = ResearchScheduler(
        config=SchedulerConfig(max_concurrent_jobs=1), clock=_make_clock()
    )
    results = scheduler.run_once(executor_by_domain={domain: _EchoExecutor()})
    ran_ids = {r.job_id for r in results}
    assert {job_a.job_id, job_b.job_id} <= ran_ids
    assert all(r.status == "completed" for r in results if r.job_id in ran_ids)
