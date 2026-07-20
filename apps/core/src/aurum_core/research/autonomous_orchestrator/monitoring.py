"""Autonomous-research-orchestrator monitoring queries (`docs/64` §8,
ADR-0048). All queries here read already-persisted `ResearchTask`/
`ResearchQueue`/`ResearchExecution` rows -- no new statistics, no ML,
no optimisation, purely deterministic aggregation.
"""

from decimal import Decimal

from aurum_core.research.autonomous_orchestrator import repository
from aurum_core.research.autonomous_orchestrator.scheduling import compute_age_in_days

_COMPLETED_OR_LATER_STATUSES = frozenset({"completed", "superseded", "archived"})


def compute_queue_depth() -> int:
    """`docs/64` §8: the count of currently `queued` tasks."""
    return len(repository.list_tasks_by_status("queued"))


def get_oldest_queued_task() -> repository.ResearchTask | None:
    """`docs/64` §8: the `queued` task with the earliest `created_at` --
    `None` when nothing is queued."""
    queued = repository.list_tasks_by_status("queued")
    if not queued:
        return None
    return min(queued, key=lambda t: t.created_at)


def get_highest_priority_task() -> repository.ResearchTask | None:
    """`docs/64` §8: the top of the current queue pass -- `None` when no
    queue pass has ever run."""
    current = repository.list_current_queue()
    if not current:
        return None
    top = min(current, key=lambda e: e.queue_position)
    return repository.assemble_research_task(top.research_task_id)


def compute_completed_task_count() -> int:
    """`docs/64` §8: tasks whose own status index reached at least
    `completed` -- includes `completed`/`superseded`/`archived`, since
    all three mean the task's own execution finished at some point
    (ADR-0048 Context)."""
    return sum(
        1
        for t in repository.list_all_research_tasks()
        if t.status in _COMPLETED_OR_LATER_STATUSES
    )


def compute_failed_task_count() -> int:
    """`docs/64` §8: the count of `ResearchExecution` rows with
    `outcome == "failure"`."""
    return sum(1 for e in repository.list_all_executions() if e.outcome == "failure")


def compute_average_execution_duration() -> Decimal | None:
    """`docs/64` §8: the mean `duration_seconds` across all recorded
    executions -- `None` when none have ever run."""
    executions = repository.list_all_executions()
    if not executions:
        return None
    total = sum((e.duration_seconds for e in executions), Decimal(0))
    return total / Decimal(len(executions))


def _backlog_count(task_types: frozenset[str]) -> int:
    return sum(
        1
        for t in repository.list_all_research_tasks()
        if t.task_type in task_types and t.status in ("queued", "scheduled")
    )


def compute_validation_backlog() -> int:
    """`docs/64` §8: queued/scheduled tasks of type `validation` or
    `revalidation`."""
    return _backlog_count(frozenset({"validation", "revalidation"}))


def compute_opportunity_backlog() -> int:
    """`docs/64` §8: queued/scheduled tasks of type
    `opportunity_review`."""
    return _backlog_count(frozenset({"opportunity_review"}))


def compute_edge_review_backlog() -> int:
    """`docs/64` §8: queued/scheduled tasks of type `edge_review`."""
    return _backlog_count(frozenset({"edge_review"}))


def compute_research_throughput() -> Decimal | None:
    """`docs/64` §8: executions per elapsed day, measured against the
    *latest* execution's own timestamp (never wall-clock `now()`,
    keeping this deterministic) -- `None` when no execution has ever
    run, or when the earliest and latest execution share the same
    timestamp (zero elapsed days, an undefined rate)."""
    executions = repository.list_all_executions()
    if not executions:
        return None
    earliest_at = min(e.created_at for e in executions)
    latest_at = max(e.created_at for e in executions)
    age_days = compute_age_in_days(start=earliest_at, at=latest_at)
    if age_days <= 0:
        return None
    return Decimal(len(executions)) / age_days
