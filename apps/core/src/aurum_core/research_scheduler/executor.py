"""The executor seam future research engines plug into (`docs/44` §7).
`ResearchJobExecutor` is a `Protocol` -- the identical "inject an
evaluator, never hardcode one" shape `risk.protocol.RiskEvaluator`
already established. This module implements zero concrete executors --
no Hypothesis Engine, no Behavioural Finance Engine, nothing that
generates a hypothesis or touches strategy logic.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol, runtime_checkable

from aurum_core.common.clock import Clock
from aurum_core.research_scheduler.events import record_event
from aurum_core.research_scheduler.repository import ResearchJob, assemble_research_job
from aurum_core.research_scheduler.vocabulary import LifecycleError

_SECONDS_SCALE = 6


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchJobOutcome:
    result_summary: str


class ResearchJobExecutionError(Exception):
    """Raised by a concrete executor (or by `run_job` itself, on
    timeout) to signal a failed execution -- carries the human-readable
    reason recorded as the job's `failure_reason`."""


@runtime_checkable
class ResearchJobExecutor(Protocol):
    """The one Protocol every future research engine implements
    (`docs/44` §7) -- never generates a hypothesis, never touches
    strategy logic; this module only orchestrates the call and the
    resulting state transition."""

    def execute(self, job: ResearchJob) -> ResearchJobOutcome: ...


def _record_completion(
    *, job_id: str, result_summary: str, duration_seconds: Decimal, at: datetime
) -> None:
    record_event(
        job_id=job_id,
        kind="COMPLETED",
        payload={
            "result_summary": result_summary,
            "execution_duration_seconds": str(duration_seconds),
        },
        recorded_at=at,
    )


def _record_failure(*, job_id: str, failure_reason: str, at: datetime) -> None:
    record_event(
        job_id=job_id,
        kind="FAILED",
        payload={"failure_reason": failure_reason},
        recorded_at=at,
    )


def run_job(
    job_id: str,
    *,
    executor: ResearchJobExecutor,
    clock: Clock,
    execution_timeout_seconds: int,
) -> ResearchJob:
    """`docs/44` §7. `job_id` must already be `running` (via
    `queue.dequeue`/`queue.start`) -- this function performs only the
    execute -> complete/fail step, timed by the injected `Clock` (never
    a direct wall-clock call). The timeout check is a **soft, post-hoc**
    check, not preemptive cancellation (ADR-0028 Consequences item 2)."""
    job = assemble_research_job(job_id)
    if job.status != "running":
        raise LifecycleError(
            f"run_job requires job {job_id!r} to already be 'running', got {job.status!r}"
        )

    started_at = clock.now()
    try:
        outcome = executor.execute(job)
    except ResearchJobExecutionError as exc:
        _record_failure(job_id=job_id, failure_reason=str(exc), at=clock.now())
        return assemble_research_job(job_id)
    except Exception as exc:
        _record_failure(
            job_id=job_id, failure_reason=f"unhandled exception: {exc}", at=clock.now()
        )
        return assemble_research_job(job_id)

    finished_at = clock.now()
    duration = Decimal(str((finished_at - started_at).total_seconds())).quantize(
        Decimal(1).scaleb(-_SECONDS_SCALE)
    )
    if duration > Decimal(execution_timeout_seconds):
        _record_failure(
            job_id=job_id,
            failure_reason=(
                f"execution exceeded timeout of {execution_timeout_seconds}s (took {duration}s)"
            ),
            at=finished_at,
        )
        return assemble_research_job(job_id)

    _record_completion(
        job_id=job_id,
        result_summary=outcome.result_summary,
        duration_seconds=duration,
        at=finished_at,
    )
    return assemble_research_job(job_id)
