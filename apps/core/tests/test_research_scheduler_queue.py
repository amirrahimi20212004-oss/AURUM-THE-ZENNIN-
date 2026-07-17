"""`research_scheduler.queue` tests. Requires a real Postgres with
migrations applied. The shared test database is persistent (other test
files leave jobs behind in the same five domains) -- every assertion
here filters results down to the specific `job_id`s this test created
before checking relative order, never asserting on a queue's full
contents.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.common.clock import SimulatedClock
from aurum_core.research_scheduler.queue import (
    cancel,
    dequeue,
    enqueue,
    inspect_queue,
    reprioritise,
    retry,
    schedule,
)
from aurum_core.research_scheduler.repository import assemble_research_job
from aurum_core.research_scheduler.vocabulary import LifecycleError, ResearchDomain

_NOW = datetime.now(UTC)


def _job_id() -> str:
    return f"rs-queue-test-{uuid4().hex[:12]}"


def test_enqueue_creates_pending_job() -> None:
    job = enqueue(
        research_domain="intraday_research",
        manual_priority=Decimal("10"),
        created_at=_NOW,
    )
    assert job.status == "pending"


def test_schedule_transitions_to_scheduled_with_the_given_time() -> None:
    job = enqueue(
        research_domain="intraday_research",
        manual_priority=Decimal("10"),
        created_at=_NOW,
    )
    scheduled_time = _NOW + timedelta(hours=1)
    updated = schedule(
        job_id=job.job_id, scheduled_execution_time=scheduled_time, at=_NOW
    )
    assert updated.status == "scheduled"
    assert updated.scheduled_execution_time == scheduled_time
    # A job left permanently "scheduled" would become "due" and pollute
    # domain-priority ordering for other tests once real time moves
    # past `scheduled_time` in a later run against this persistent DB.
    cancel(job_id=job.job_id, reason="test cleanup", at=_NOW)


def test_schedule_twice_raises_lifecycle_error() -> None:
    job = enqueue(
        research_domain="intraday_research",
        manual_priority=Decimal("10"),
        created_at=_NOW,
    )
    schedule(job_id=job.job_id, scheduled_execution_time=_NOW, at=_NOW)
    with pytest.raises(LifecycleError):
        schedule(job_id=job.job_id, scheduled_execution_time=_NOW, at=_NOW)
    cancel(job_id=job.job_id, reason="test cleanup", at=_NOW)


def test_cancel_from_pending() -> None:
    job = enqueue(
        research_domain="intraday_research",
        manual_priority=Decimal("10"),
        created_at=_NOW,
    )
    cancelled = cancel(job_id=job.job_id, reason="no longer needed", at=_NOW)
    assert cancelled.status == "cancelled"


def test_cancel_terminal_job_raises_lifecycle_error() -> None:
    job = enqueue(
        research_domain="intraday_research",
        manual_priority=Decimal("10"),
        created_at=_NOW,
    )
    cancel(job_id=job.job_id, reason="first", at=_NOW)
    with pytest.raises(LifecycleError):
        cancel(job_id=job.job_id, reason="second", at=_NOW)


def test_reprioritise_updates_manual_priority_only() -> None:
    job = enqueue(
        research_domain="intraday_research",
        manual_priority=Decimal("10"),
        created_at=_NOW,
    )
    updated = reprioritise(
        job_id=job.job_id, new_manual_priority=Decimal("77"), at=_NOW
    )
    assert updated.manual_priority == Decimal("77")
    assert updated.status == "pending"


def test_retry_requires_failed_status() -> None:
    job = enqueue(
        research_domain="intraday_research",
        manual_priority=Decimal("10"),
        created_at=_NOW,
    )
    with pytest.raises(LifecycleError):
        retry(job_id=job.job_id, scheduled_execution_time=_NOW, at=_NOW)


def test_fifo_within_equal_priority() -> None:
    domain: ResearchDomain = "systematic_macro_research"
    first = enqueue(
        research_domain=domain,
        manual_priority=Decimal("30"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    second = enqueue(
        research_domain=domain,
        manual_priority=Decimal("30"),
        created_at=_NOW + timedelta(seconds=1),
        job_id=_job_id(),
    )
    schedule(job_id=first.job_id, scheduled_execution_time=_NOW, at=_NOW)
    schedule(job_id=second.job_id, scheduled_execution_time=_NOW, at=_NOW)

    queue = inspect_queue(as_of=_NOW, statuses=("scheduled",))
    mine = [j for j in queue if j.job_id in (first.job_id, second.job_id)]
    assert [j.job_id for j in mine] == [first.job_id, second.job_id]
    # A pair left permanently "scheduled" at a fixed high priority would
    # keep winning dequeue admission over other tests' jobs in this
    # domain in every future run against this persistent DB.
    cancel(job_id=first.job_id, reason="test cleanup", at=_NOW)
    cancel(job_id=second.job_id, reason="test cleanup", at=_NOW)


def test_higher_manual_priority_sorts_first() -> None:
    domain: ResearchDomain = "statistical_arbitrage_research"
    low = enqueue(
        research_domain=domain,
        manual_priority=Decimal("5"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    high = enqueue(
        research_domain=domain,
        manual_priority=Decimal("500"),
        created_at=_NOW + timedelta(seconds=1),
        job_id=_job_id(),
    )
    schedule(job_id=low.job_id, scheduled_execution_time=_NOW, at=_NOW)
    schedule(job_id=high.job_id, scheduled_execution_time=_NOW, at=_NOW)

    queue = inspect_queue(as_of=_NOW, statuses=("scheduled",))
    mine = [j for j in queue if j.job_id in (low.job_id, high.job_id)]
    assert [j.job_id for j in mine] == [high.job_id, low.job_id]
    cancel(job_id=low.job_id, reason="test cleanup", at=_NOW)
    cancel(job_id=high.job_id, reason="test cleanup", at=_NOW)


def test_dequeue_skips_not_yet_due_job() -> None:
    domain: ResearchDomain = "behavioural_finance_research"
    job = enqueue(
        research_domain=domain,
        manual_priority=Decimal("1000"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    future = _NOW + timedelta(hours=1)
    schedule(job_id=job.job_id, scheduled_execution_time=future, at=_NOW)

    clock = SimulatedClock()
    clock.advance_to(_NOW)
    picked = dequeue(
        clock=clock, max_concurrent_jobs=100, eligible_domains=frozenset({domain})
    )
    assert picked is None or picked.job_id != job.job_id
    # Left "scheduled" 1 hour in the future, this job would become due
    # (and outrank other tests' jobs in this domain at its priority of
    # 1000) once real wall-clock time passes that mark in a later run.
    cancel(job_id=job.job_id, reason="test cleanup", at=_NOW)


def test_dequeue_admits_due_job_and_transitions_to_running() -> None:
    domain: ResearchDomain = "relationship_discovery"
    job = enqueue(
        research_domain=domain,
        manual_priority=Decimal("1000"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    schedule(job_id=job.job_id, scheduled_execution_time=_NOW, at=_NOW)

    clock = SimulatedClock()
    clock.advance_to(_NOW)
    picked = dequeue(
        clock=clock, max_concurrent_jobs=100, eligible_domains=frozenset({domain})
    )
    assert picked is not None
    assert picked.job_id == job.job_id
    assert picked.status == "running"
    # Clean up: a job left "running" forever would inflate every future
    # test's global `max_concurrent_jobs` admission count in this
    # shared, persistent test database.
    cancel(job_id=job.job_id, reason="test cleanup", at=_NOW)


def test_dequeue_respects_dependencies() -> None:
    domain: ResearchDomain = "intraday_research"
    dependency = enqueue(
        research_domain=domain,
        manual_priority=Decimal("1"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    dependent = enqueue(
        research_domain=domain,
        manual_priority=Decimal("999999"),
        created_at=_NOW,
        dependencies=(dependency.job_id,),
        job_id=_job_id(),
    )
    schedule(job_id=dependent.job_id, scheduled_execution_time=_NOW, at=_NOW)

    clock = SimulatedClock()
    clock.advance_to(_NOW)
    picked = dequeue(
        clock=clock, max_concurrent_jobs=100, eligible_domains=frozenset({domain})
    )
    # The dependency itself was never scheduled, so it can never be
    # dequeued -- and the dependent must never be admitted ahead of it.
    assert picked is None or picked.job_id != dependent.job_id
    # `dependent` is left permanently "scheduled" at priority 999999 --
    # without cleanup it would outrank every other job in this domain
    # for the rest of this persistent test DB's lifetime.
    cancel(job_id=dependency.job_id, reason="test cleanup", at=_NOW)
    cancel(job_id=dependent.job_id, reason="test cleanup", at=_NOW)


def test_dequeue_respects_max_concurrent_jobs() -> None:
    domain: ResearchDomain = "intraday_research"
    job = enqueue(
        research_domain=domain,
        manual_priority=Decimal("1"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    schedule(job_id=job.job_id, scheduled_execution_time=_NOW, at=_NOW)

    clock = SimulatedClock()
    clock.advance_to(_NOW)
    # With a cap of 0 concurrent jobs already illegal; use a real
    # already-running job count check instead: run one job, then ask
    # for a cap of 1 -- the second dequeue attempt must refuse.
    first = dequeue(
        clock=clock, max_concurrent_jobs=1, eligible_domains=frozenset({domain})
    )
    assert first is not None
    second_job = enqueue(
        research_domain=domain,
        manual_priority=Decimal("999999"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    schedule(job_id=second_job.job_id, scheduled_execution_time=_NOW, at=_NOW)
    second = dequeue(
        clock=clock, max_concurrent_jobs=1, eligible_domains=frozenset({domain})
    )
    assert second is None
    # Clean up: leaving `first` "running" forever would inflate every
    # future test's global `max_concurrent_jobs` admission count in
    # this shared, persistent test database.
    cancel(job_id=first.job_id, reason="test cleanup", at=_NOW)
    cancel(job_id=second_job.job_id, reason="test cleanup", at=_NOW)


def test_dequeue_ignores_domains_outside_eligible_domains() -> None:
    domain: ResearchDomain = "relationship_discovery"
    job = enqueue(
        research_domain=domain,
        manual_priority=Decimal("999999"),
        created_at=_NOW,
        job_id=_job_id(),
    )
    schedule(job_id=job.job_id, scheduled_execution_time=_NOW, at=_NOW)

    clock = SimulatedClock()
    clock.advance_to(_NOW)
    picked = dequeue(
        clock=clock,
        max_concurrent_jobs=100,
        eligible_domains=frozenset({"intraday_research"}),
    )
    assert picked is None or picked.job_id != job.job_id
    # The job remains untouched -- never dequeued into a domain it
    # doesn't belong to, never stuck.
    assert assemble_research_job(job.job_id).status == "scheduled"
    # Left permanently "scheduled" at priority 999999, this job would
    # outrank every other job in this domain in later runs against this
    # persistent DB.
    cancel(job_id=job.job_id, reason="test cleanup", at=_NOW)
