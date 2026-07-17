"""`SchedulerConfig` and `ResearchScheduler.run_once()` (`docs/44` §6/§9)
-- the deterministic single *tick* a future continuous-worker loop
would call repeatedly. This module never loops itself; there is no
continuous worker/daemon this milestone (ADR-0028 Consequences item 3).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal

from aurum_core.common.clock import Clock, RealClock
from aurum_core.research_scheduler.executor import ResearchJobExecutor, run_job
from aurum_core.research_scheduler.priorities import PriorityWeights
from aurum_core.research_scheduler.queue import ExternalSignals, dequeue
from aurum_core.research_scheduler.repository import ResearchJob
from aurum_core.research_scheduler.vocabulary import ResearchDomain


@dataclass(frozen=True, slots=True, kw_only=True)
class SchedulerConfig:
    max_concurrent_jobs: int = 4
    retry_limit: int = 3
    default_manual_priority: Decimal = Decimal("50")
    scheduling_interval_seconds: int = 60
    execution_timeout_seconds: int = 300

    def __post_init__(self) -> None:
        if self.max_concurrent_jobs < 1:
            raise ValueError("max_concurrent_jobs must be >= 1")
        if self.retry_limit < 0:
            raise ValueError("retry_limit must be >= 0")
        if self.scheduling_interval_seconds < 1:
            raise ValueError("scheduling_interval_seconds must be >= 1")
        if self.execution_timeout_seconds < 1:
            raise ValueError("execution_timeout_seconds must be >= 1")


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchScheduler:
    """Ties `queue`/`executor`/`SchedulerConfig` together into one
    deterministic tick. `clock` defaults to `RealClock()` for real
    callers; tests inject `SimulatedClock` for reproducibility."""

    config: SchedulerConfig = field(default_factory=SchedulerConfig)
    clock: Clock = field(default_factory=RealClock)
    weights: PriorityWeights = field(default_factory=PriorityWeights)

    def run_once(
        self,
        *,
        executor_by_domain: Mapping[ResearchDomain, ResearchJobExecutor],
        external_signals: Mapping[ResearchDomain, ExternalSignals] | None = None,
    ) -> tuple[ResearchJob, ...]:
        """`docs/44` §9: dequeues and runs as many admissible jobs as
        `max_concurrent_jobs` allows for right now, one at a time,
        synchronously (no thread pool, no async runtime -- ADR-0028
        Consequences item 1). Returns every job this tick actually ran,
        each already `completed`/`failed`. `dequeue` is restricted to
        `executor_by_domain`'s own registered domains, so a domain with
        no registered executor is never dequeued into `running` with
        nothing able to finish it."""
        eligible_domains = frozenset(executor_by_domain.keys())
        results: list[ResearchJob] = []
        if not eligible_domains:
            return ()
        while True:
            job = dequeue(
                clock=self.clock,
                max_concurrent_jobs=self.config.max_concurrent_jobs,
                eligible_domains=eligible_domains,
                external_signals=external_signals,
                weights=self.weights,
            )
            if job is None:
                break
            executor = executor_by_domain[job.research_domain]
            results.append(
                run_job(
                    job.job_id,
                    executor=executor,
                    clock=self.clock,
                    execution_timeout_seconds=self.config.execution_timeout_seconds,
                )
            )
        return tuple(results)
