"""Queue operations (`docs/44` §6): enqueue, schedule, dequeue, cancel,
reprioritise, retry, inspect. FIFO within equal effective priority.
`research_freshness_days`/`time_since_last_execution_days` are derived
here from this package's own job history -- no external input needed
for either.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from aurum_core.common.clock import Clock
from aurum_core.common.identifiers import new_id
from aurum_core.common.time import require_utc
from aurum_core.research_scheduler.events import record_event
from aurum_core.research_scheduler.priorities import (
    PriorityFactors,
    PriorityWeights,
    compute_effective_priority,
)
from aurum_core.research_scheduler.repository import (
    ResearchJob,
    assemble_research_job,
    insert_job,
    list_job_rows_by_domain,
)
from aurum_core.research_scheduler.vocabulary import (
    JobStatus,
    LifecycleError,
    ResearchDomain,
    assert_legal_transition,
)

_QUEUED_STATUSES: tuple[JobStatus, ...] = ("pending", "scheduled")
_DEFAULT_WEIGHTS = PriorityWeights()

_ALL_DOMAINS: tuple[ResearchDomain, ...] = (
    "intraday_research",
    "systematic_macro_research",
    "statistical_arbitrage_research",
    "behavioural_finance_research",
    "relationship_discovery",
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ExternalSignals:
    """Optional, caller-supplied market-facing signals -- never fetched
    by this package itself (ADR-0028 Decision: "no market-specific
    assumptions", satisfied by having no import path to any
    market-facing module at all)."""

    edge_decay_detected: bool = False
    regime_changed: bool = False


_NO_SIGNALS = ExternalSignals()


def enqueue(
    *,
    research_domain: ResearchDomain,
    manual_priority: Decimal,
    created_at: datetime,
    dependencies: tuple[str, ...] = (),
    job_id: str | None = None,
) -> ResearchJob:
    """`docs/44` §6. Creates a job in `pending` status."""
    resolved_job_id = job_id or new_id()
    insert_job(
        job_id=resolved_job_id,
        research_domain=research_domain,
        manual_priority=manual_priority,
        created_at=created_at,
        dependencies=dependencies,
    )
    return assemble_research_job(resolved_job_id)


def schedule(
    *, job_id: str, scheduled_execution_time: datetime, at: datetime
) -> ResearchJob:
    """`docs/44` §6: `pending -> scheduled`. Records `ResearchJobScheduled`."""
    require_utc(scheduled_execution_time, field_name="scheduled_execution_time")
    require_utc(at, field_name="at")
    job = assemble_research_job(job_id)
    assert_legal_transition(job.status, "scheduled")
    record_event(
        job_id=job_id,
        kind="SCHEDULED",
        payload={"scheduled_execution_time": scheduled_execution_time.isoformat()},
        recorded_at=at,
    )
    return assemble_research_job(job_id)


def cancel(*, job_id: str, reason: str, at: datetime) -> ResearchJob:
    """`docs/44` §6: any non-terminal status -> `cancelled`. Records
    `ResearchJobCancelled`."""
    require_utc(at, field_name="at")
    job = assemble_research_job(job_id)
    assert_legal_transition(job.status, "cancelled")
    record_event(
        job_id=job_id, kind="CANCELLED", payload={"reason": reason}, recorded_at=at
    )
    return assemble_research_job(job_id)


def reprioritise(
    *, job_id: str, new_manual_priority: Decimal, at: datetime
) -> ResearchJob:
    """`docs/44` §6: changes only the stored `manual_priority` component
    -- never a status change. Records a `REPRIORITIZED` event."""
    require_utc(at, field_name="at")
    assemble_research_job(job_id)  # raises LookupError if unknown
    record_event(
        job_id=job_id,
        kind="REPRIORITIZED",
        payload={"manual_priority": str(new_manual_priority)},
        recorded_at=at,
    )
    return assemble_research_job(job_id)


def retry(
    *, job_id: str, scheduled_execution_time: datetime, at: datetime
) -> ResearchJob:
    """`docs/44` §6: `failed -> scheduled`, increments `retry_count`.
    Caller is responsible for checking `SchedulerConfig.retry_limit`
    before calling this (mirrors `risk`'s "explicit caller-supplied
    snapshot" discipline -- this function does not itself know about
    `SchedulerConfig`)."""
    require_utc(scheduled_execution_time, field_name="scheduled_execution_time")
    require_utc(at, field_name="at")
    job = assemble_research_job(job_id)
    # `assert_legal_transition` alone is not enough here: "scheduled" is
    # reachable from both "pending" (via `schedule`) and "failed" (via
    # `retry`), and the shared transition table cannot disambiguate by
    # event kind -- only `retry` from a genuinely failed job is legal.
    if job.status != "failed":
        raise LifecycleError(
            f"illegal job-status transition: {job.status!r} -> 'scheduled' via "
            "retry is not permitted (retry is only legal from 'failed')"
        )
    assert_legal_transition(job.status, "scheduled")
    record_event(
        job_id=job_id,
        kind="RETRIED",
        payload={"scheduled_execution_time": scheduled_execution_time.isoformat()},
        recorded_at=at,
    )
    return assemble_research_job(job_id)


def start(*, job_id: str, at: datetime) -> ResearchJob:
    """`docs/44` §6: `scheduled -> running`. Records `ResearchJobStarted`.
    Called by `dequeue` -- exposed separately for direct use by tests
    and by a future executor that dequeues its own way."""
    require_utc(at, field_name="at")
    job = assemble_research_job(job_id)
    assert_legal_transition(job.status, "running")
    record_event(job_id=job_id, kind="STARTED", payload={}, recorded_at=at)
    return assemble_research_job(job_id)


def _domain_signals(
    research_domain: ResearchDomain, *, as_of: datetime
) -> tuple[Decimal, Decimal | None]:
    """`research_freshness_days` (days since this domain last had *any*
    job created) and `time_since_last_execution_days` (days since this
    domain last *completed* a job, `None` if never)."""
    rows = list_job_rows_by_domain(research_domain)
    if not rows:
        return Decimal(0), None
    latest_created = max(row.created_at for row in rows)
    freshness_days = Decimal(str((as_of - latest_created).total_seconds() / 86400))

    completed_ats = [
        assemble_research_job(row.job_id).created_at
        for row in rows
        if assemble_research_job(row.job_id).status == "completed"
    ]
    if not completed_ats:
        return freshness_days, None
    staleness_days = Decimal(str((as_of - max(completed_ats)).total_seconds() / 86400))
    return freshness_days, staleness_days


def _effective_priority(
    job: ResearchJob,
    *,
    as_of: datetime,
    signals: ExternalSignals,
    weights: PriorityWeights,
) -> Decimal:
    freshness_days, staleness_days = _domain_signals(job.research_domain, as_of=as_of)
    factors = PriorityFactors(
        manual_priority=job.manual_priority,
        research_freshness_days=freshness_days,
        time_since_last_execution_days=staleness_days,
        edge_decay_detected=signals.edge_decay_detected,
        regime_changed=signals.regime_changed,
    )
    return compute_effective_priority(factors, weights=weights)


def inspect_queue(
    *,
    as_of: datetime,
    statuses: tuple[JobStatus, ...] = _QUEUED_STATUSES,
    eligible_domains: frozenset[ResearchDomain] | None = None,
    external_signals: Mapping[ResearchDomain, ExternalSignals] | None = None,
    weights: PriorityWeights = _DEFAULT_WEIGHTS,
) -> tuple[ResearchJob, ...]:
    """`docs/44` §6. Every job in one of `statuses` (optionally
    restricted to `eligible_domains`), ordered by effective priority
    desc, `created_at` asc (FIFO within equal priority)."""
    signals_map = external_signals or {}
    domains = (
        eligible_domains if eligible_domains is not None else frozenset(_ALL_DOMAINS)
    )
    all_rows = [row for domain in domains for row in list_job_rows_by_domain(domain)]
    jobs = [assemble_research_job(row.job_id) for row in all_rows]
    matching = [job for job in jobs if job.status in statuses]

    def sort_key(job: ResearchJob) -> tuple[Decimal, datetime]:
        signals = signals_map.get(job.research_domain, _NO_SIGNALS)
        priority = _effective_priority(
            job, as_of=as_of, signals=signals, weights=weights
        )
        return (-priority, job.created_at)

    return tuple(sorted(matching, key=sort_key))


def dequeue(
    *,
    clock: Clock,
    max_concurrent_jobs: int,
    eligible_domains: frozenset[ResearchDomain] | None = None,
    external_signals: Mapping[ResearchDomain, ExternalSignals] | None = None,
    weights: PriorityWeights = _DEFAULT_WEIGHTS,
) -> ResearchJob | None:
    """`docs/44` §6. Admits the highest-effective-priority job that is
    `scheduled`, due (`scheduled_execution_time <= clock.now()`), has
    every dependency `completed`, belongs to one of `eligible_domains`
    (all five, if omitted), and fits under `max_concurrent_jobs` --
    transitions it to `running`. Returns `None` if nothing is admissible
    right now (never raises for "nothing to do"). Restricting
    `eligible_domains` to only the domains a caller can actually serve
    (e.g. `ResearchScheduler.run_once`'s registered executors) is what
    keeps a job from ever being dequeued into `running` with nothing
    able to finish it."""
    if max_concurrent_jobs < 1:
        raise ValueError("max_concurrent_jobs must be >= 1")
    now = clock.now()

    # Admission control is global -- every domain shares one
    # `max_concurrent_jobs` cap, never a separate allowance per caller.
    running_count = len(inspect_queue(as_of=now, statuses=("running",)))
    if running_count >= max_concurrent_jobs:
        return None

    candidates = inspect_queue(
        as_of=now,
        statuses=("scheduled",),
        eligible_domains=eligible_domains,
        external_signals=external_signals,
        weights=weights,
    )
    for job in candidates:
        if job.scheduled_execution_time is None or job.scheduled_execution_time > now:
            continue
        if not _dependencies_met(job):
            continue
        return start(job_id=job.job_id, at=now)
    return None


def _dependencies_met(job: ResearchJob) -> bool:
    for dependency_id in job.dependencies:
        try:
            dependency = assemble_research_job(dependency_id)
        except LookupError:
            return False
        if dependency.status != "completed":
            return False
    return True
