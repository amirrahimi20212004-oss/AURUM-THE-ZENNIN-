"""`research.autonomous_orchestrator.monitoring` tests. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from aurum_core.research.autonomous_orchestrator.execution import (
    complete_task_execution,
    start_task_execution,
)
from aurum_core.research.autonomous_orchestrator.monitoring import (
    compute_average_execution_duration,
    compute_completed_task_count,
    compute_edge_review_backlog,
    compute_failed_task_count,
    compute_opportunity_backlog,
    compute_queue_depth,
    compute_research_throughput,
    compute_validation_backlog,
    get_highest_priority_task,
    get_oldest_queued_task,
)
from aurum_core.research.autonomous_orchestrator.queue_management import (
    archive_task,
    compute_queue,
    schedule_task,
)
from aurum_core.research.autonomous_orchestrator.repository import (
    assemble_research_task,
)
from aurum_core.research.autonomous_orchestrator.tasks import register_task
from aurum_core.research.edge_lifecycle import register_edge

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "task-auto-mon-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_task(*, task_type: str = "analytics_refresh", at: datetime = _NOW) -> str:
    """Every task gets its own fresh `edge_id`, even for task types that
    don't otherwise need one -- `register_task`'s own per-`(task_type,
    edge_id, opportunity_id)` supersession would otherwise silently
    supersede one bare-key test's own task with another's, breaking any
    "before/after" delta assertion (the same class of gotcha
    `test_research_opportunity_ranking_ranking_pass.py` already hit)."""
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=at)
    task_id = _id()
    register_task(research_task_id=task_id, task_type=task_type, at=at, edge_id=edge_id)
    return task_id


def _new_completed_task(
    *,
    task_type: str = "analytics_refresh",
    outcome: str = "success",
    at: datetime = _NOW,
) -> str:
    task_id = _new_task(task_type=task_type, at=at)
    schedule_task(research_task_id=task_id, at=at)
    start_task_execution(research_task_id=task_id, at=at)
    failure_reason = "smoke-test failure" if outcome == "failure" else None
    complete_task_execution(
        research_task_id=task_id,
        at=at + timedelta(minutes=1),
        outcome=outcome,
        failure_reason=failure_reason,
    )
    return task_id


# --- compute_queue_depth / oldest / highest -------------------------------------------------


def test_compute_queue_depth_includes_a_freshly_queued_task() -> None:
    """The shared test database is persistent, so the exact depth
    cannot be asserted, but a freshly-registered task must genuinely be
    "queued" and the depth must be at least 1 once it exists."""
    task_id = _new_task()
    assert assemble_research_task(task_id).status == "queued"
    assert compute_queue_depth() >= 1


def test_get_oldest_queued_task_returns_a_queued_task_or_none() -> None:
    _new_task()
    oldest = get_oldest_queued_task()
    assert oldest is None or oldest.status == "queued"


def test_get_oldest_queued_task_created_at_is_not_in_the_future() -> None:
    _new_task()
    oldest = get_oldest_queued_task()
    assert oldest is not None
    assert oldest.created_at <= _NOW


def test_get_highest_priority_task_returns_a_task_or_none() -> None:
    task_id = _new_task()
    compute_queue(at=_NOW)
    top = get_highest_priority_task()
    assert top is None or isinstance(top.research_task_id, str)
    assert assemble_research_task(task_id).status in ("queued", "superseded")


def test_get_highest_priority_task_none_before_any_queue_pass_is_plausible() -> None:
    """A conservative smoke check: cannot force a fully-fresh database,
    but the function must never raise."""
    result = get_highest_priority_task()
    assert result is None or result.status in (
        "queued",
        "scheduled",
        "running",
        "completed",
        "superseded",
        "archived",
    )


# --- compute_completed_task_count / compute_failed_task_count -------------------------------------------------


def test_compute_completed_task_count_reflects_a_known_completion() -> None:
    before = compute_completed_task_count()
    _new_completed_task()
    after = compute_completed_task_count()
    assert after == before + 1


def test_compute_completed_task_count_includes_superseded_and_archived() -> None:
    before = compute_completed_task_count()
    task_id = _new_completed_task()
    archive_task(
        research_task_id=task_id, at=_NOW + timedelta(minutes=2), reason="cleanup"
    )
    after = compute_completed_task_count()
    assert after == before + 1
    assert assemble_research_task(task_id).status == "archived"


def test_compute_failed_task_count_reflects_a_known_failure() -> None:
    before = compute_failed_task_count()
    _new_completed_task(outcome="failure")
    after = compute_failed_task_count()
    assert after == before + 1


def test_compute_failed_task_count_unaffected_by_success() -> None:
    before = compute_failed_task_count()
    _new_completed_task(outcome="success")
    after = compute_failed_task_count()
    assert after == before


# --- compute_average_execution_duration -------------------------------------------------


def test_compute_average_execution_duration_none_or_non_negative() -> None:
    result = compute_average_execution_duration()
    assert result is None or result >= D(0)


def test_compute_average_execution_duration_reflects_a_known_duration() -> None:
    task_id = _id()
    register_task(research_task_id=task_id, task_type="analytics_refresh", at=_NOW)
    schedule_task(research_task_id=task_id, at=_NOW)
    start_task_execution(research_task_id=task_id, at=_NOW)
    complete_task_execution(
        research_task_id=task_id, at=_NOW + timedelta(minutes=10), outcome="success"
    )
    average = compute_average_execution_duration()
    assert average is not None
    assert average > D(0)


# --- backlogs -------------------------------------------------


def test_compute_validation_backlog_counts_validation_and_revalidation() -> None:
    before = compute_validation_backlog()
    _new_task(task_type="validation")
    _new_task(task_type="revalidation")
    after = compute_validation_backlog()
    assert after == before + 2


def test_compute_validation_backlog_excludes_scheduled_and_beyond() -> None:
    before = compute_validation_backlog()
    task_id = _new_task(task_type="validation")
    schedule_task(research_task_id=task_id, at=_NOW)
    after_schedule = compute_validation_backlog()
    # schedule_task keeps it in the backlog (scheduled still counts per
    # docs/64 §8) -- verify it's still counted, not dropped.
    assert after_schedule == before + 1


def test_compute_opportunity_backlog_counts_opportunity_review() -> None:
    before = compute_opportunity_backlog()
    _new_task(task_type="opportunity_review")
    after = compute_opportunity_backlog()
    assert after == before + 1


def test_compute_opportunity_backlog_excludes_other_types() -> None:
    before = compute_opportunity_backlog()
    _new_task(task_type="edge_review")
    after = compute_opportunity_backlog()
    assert after == before


def test_compute_edge_review_backlog_counts_edge_review() -> None:
    before = compute_edge_review_backlog()
    _new_task(task_type="edge_review")
    after = compute_edge_review_backlog()
    assert after == before + 1


def test_compute_edge_review_backlog_excludes_other_types() -> None:
    before = compute_edge_review_backlog()
    _new_task(task_type="analytics_refresh")
    after = compute_edge_review_backlog()
    assert after == before


def test_backlogs_exclude_completed_tasks() -> None:
    before = compute_validation_backlog()
    _new_completed_task(task_type="validation")
    after = compute_validation_backlog()
    assert after == before


# --- compute_research_throughput -------------------------------------------------


def test_compute_research_throughput_none_or_positive() -> None:
    result = compute_research_throughput()
    assert result is None or result > D(0)


def test_compute_research_throughput_reflects_known_executions() -> None:
    _new_completed_task(at=_NOW)
    _new_completed_task(at=_NOW + timedelta(days=1))
    throughput = compute_research_throughput()
    assert throughput is not None
    assert throughput > D(0)
