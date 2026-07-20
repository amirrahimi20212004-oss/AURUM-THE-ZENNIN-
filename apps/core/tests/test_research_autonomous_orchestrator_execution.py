"""`research.autonomous_orchestrator.execution` tests --
`start_task_execution`/`complete_task_execution`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.autonomous_orchestrator.execution import (
    complete_task_execution,
    start_task_execution,
)
from aurum_core.research.autonomous_orchestrator.lifecycle import (
    ResearchTaskLifecycleError,
)
from aurum_core.research.autonomous_orchestrator.queue_management import schedule_task
from aurum_core.research.autonomous_orchestrator.repository import (
    assemble_research_task,
    list_research_task_history,
)
from aurum_core.research.autonomous_orchestrator.tasks import register_task

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "task-auto-exec-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_scheduled_task(*, at: datetime = _NOW) -> str:
    task_id = _id()
    register_task(research_task_id=task_id, task_type="analytics_refresh", at=at)
    schedule_task(research_task_id=task_id, at=at)
    return task_id


def _new_running_task(*, at: datetime = _NOW) -> str:
    task_id = _new_scheduled_task(at=at)
    start_task_execution(research_task_id=task_id, at=at)
    return task_id


# --- start_task_execution -------------------------------------------------


def test_start_task_execution_advances_status_to_running() -> None:
    task_id = _new_scheduled_task()
    start_task_execution(research_task_id=task_id, at=_NOW)
    assert assemble_research_task(task_id).status == "running"


def test_start_task_execution_fires_research_task_started_event() -> None:
    task_id = _new_scheduled_task()
    start_task_execution(research_task_id=task_id, at=_NOW)
    history = list_research_task_history(task_id)
    started_events = [h for h in history if h.kind == "ResearchTaskStarted"]
    assert len(started_events) == 1
    assert started_events[0].recorded_at == _NOW


def test_start_task_execution_raises_lookup_error_for_unknown_task() -> None:
    with pytest.raises(LookupError):
        start_task_execution(research_task_id=_id("unknown"), at=_NOW)


def test_start_task_execution_rejects_non_scheduled_task() -> None:
    task_id = _id()
    register_task(research_task_id=task_id, task_type="analytics_refresh", at=_NOW)
    with pytest.raises(ResearchTaskLifecycleError):
        start_task_execution(research_task_id=task_id, at=_NOW)


def test_start_task_execution_rejects_already_running_task() -> None:
    task_id = _new_running_task()
    with pytest.raises(ResearchTaskLifecycleError):
        start_task_execution(research_task_id=task_id, at=_NOW + timedelta(seconds=1))


# --- complete_task_execution -------------------------------------------------


def test_complete_task_execution_advances_status_to_completed() -> None:
    task_id = _new_running_task()
    complete_task_execution(
        research_task_id=task_id, at=_NOW + timedelta(minutes=5), outcome="success"
    )
    assert assemble_research_task(task_id).status == "completed"


def test_complete_task_execution_fires_research_task_completed_event() -> None:
    task_id = _new_running_task()
    execution = complete_task_execution(
        research_task_id=task_id, at=_NOW + timedelta(minutes=5), outcome="success"
    )
    history = list_research_task_history(task_id)
    completed_events = [h for h in history if h.kind == "ResearchTaskCompleted"]
    assert len(completed_events) == 1
    assert completed_events[0].payload == {
        "research_execution_id": execution.research_execution_id,
        "outcome": "success",
    }


def test_complete_task_execution_computes_started_at_from_event_log() -> None:
    started_at = _NOW
    task_id = _new_running_task(at=started_at)
    execution = complete_task_execution(
        research_task_id=task_id,
        at=started_at + timedelta(minutes=5),
        outcome="success",
    )
    assert execution.started_at == started_at


def test_complete_task_execution_computes_exact_duration_seconds() -> None:
    started_at = _NOW
    task_id = _new_running_task(at=started_at)
    execution = complete_task_execution(
        research_task_id=task_id,
        at=started_at + timedelta(minutes=4),
        outcome="success",
    )
    assert execution.duration_seconds == D(240)


def test_complete_task_execution_success_outcome_no_failure_reason() -> None:
    task_id = _new_running_task()
    execution = complete_task_execution(
        research_task_id=task_id, at=_NOW + timedelta(minutes=1), outcome="success"
    )
    assert execution.outcome == "success"
    assert execution.failure_reason is None


def test_complete_task_execution_failure_outcome_requires_reason() -> None:
    task_id = _new_running_task()
    execution = complete_task_execution(
        research_task_id=task_id,
        at=_NOW + timedelta(minutes=1),
        outcome="failure",
        failure_reason="analysis crashed",
    )
    assert execution.outcome == "failure"
    assert execution.failure_reason == "analysis crashed"


def test_complete_task_execution_rejects_failure_without_reason() -> None:
    task_id = _new_running_task()
    with pytest.raises(ValueError, match="failure_reason"):
        complete_task_execution(
            research_task_id=task_id, at=_NOW + timedelta(minutes=1), outcome="failure"
        )


def test_complete_task_execution_rejects_success_with_reason() -> None:
    task_id = _new_running_task()
    with pytest.raises(ValueError, match="failure_reason"):
        complete_task_execution(
            research_task_id=task_id,
            at=_NOW + timedelta(minutes=1),
            outcome="success",
            failure_reason="should not be here",
        )


def test_complete_task_execution_rejects_invalid_outcome() -> None:
    task_id = _new_running_task()
    with pytest.raises(ValueError, match="outcome"):
        complete_task_execution(
            research_task_id=task_id, at=_NOW + timedelta(minutes=1), outcome="pending"
        )


def test_complete_task_execution_raises_lookup_error_for_unknown_task() -> None:
    with pytest.raises(LookupError):
        complete_task_execution(
            research_task_id=_id("unknown"), at=_NOW, outcome="success"
        )


def test_complete_task_execution_rejects_non_running_task() -> None:
    task_id = _new_scheduled_task()
    with pytest.raises(ResearchTaskLifecycleError):
        complete_task_execution(research_task_id=task_id, at=_NOW, outcome="success")


def test_complete_task_execution_rejects_already_completed_task() -> None:
    task_id = _new_running_task()
    complete_task_execution(
        research_task_id=task_id, at=_NOW + timedelta(minutes=1), outcome="success"
    )
    with pytest.raises(ResearchTaskLifecycleError):
        complete_task_execution(
            research_task_id=task_id, at=_NOW + timedelta(minutes=2), outcome="success"
        )


def test_complete_task_execution_generates_id_when_none_supplied() -> None:
    task_id = _new_running_task()
    execution = complete_task_execution(
        research_task_id=task_id, at=_NOW + timedelta(minutes=1), outcome="success"
    )
    assert execution.research_execution_id


# --- supersession on completion -------------------------------------------------


def test_complete_task_execution_supersedes_prior_completed_task_for_same_key() -> None:
    from aurum_core.research.edge_lifecycle import register_edge

    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)

    first_id = _id()
    register_task(
        research_task_id=first_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    schedule_task(research_task_id=first_id, at=_NOW)
    start_task_execution(research_task_id=first_id, at=_NOW)
    complete_task_execution(
        research_task_id=first_id, at=_NOW + timedelta(minutes=1), outcome="success"
    )
    assert assemble_research_task(first_id).status == "completed"

    second_id = _id()
    register_task(
        research_task_id=second_id,
        task_type="edge_review",
        at=_NOW + timedelta(minutes=2),
        edge_id=edge_id,
    )
    schedule_task(research_task_id=second_id, at=_NOW + timedelta(minutes=2))
    start_task_execution(research_task_id=second_id, at=_NOW + timedelta(minutes=2))
    complete_task_execution(
        research_task_id=second_id,
        at=_NOW + timedelta(minutes=3),
        outcome="success",
    )
    assert assemble_research_task(first_id).status == "superseded"
    assert assemble_research_task(second_id).status == "completed"


# --- historical failure integration -------------------------------------------------


def test_count_historical_failures_reflects_a_real_failed_execution() -> None:
    from aurum_core.research.autonomous_orchestrator.queue_management import (
        count_historical_failures,
    )
    from aurum_core.research.edge_lifecycle import register_edge

    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)

    task_id = _id()
    register_task(
        research_task_id=task_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    schedule_task(research_task_id=task_id, at=_NOW)
    start_task_execution(research_task_id=task_id, at=_NOW)
    complete_task_execution(
        research_task_id=task_id,
        at=_NOW + timedelta(minutes=1),
        outcome="failure",
        failure_reason="timed out",
    )

    count = count_historical_failures(
        edge_id=edge_id, exclude_research_task_id=_id("other")
    )
    assert count == 1


def test_complete_task_execution_rejects_empty_failure_reason() -> None:
    task_id = _new_running_task()
    with pytest.raises(ValueError, match="failure_reason"):
        complete_task_execution(
            research_task_id=task_id,
            at=_NOW + timedelta(minutes=1),
            outcome="failure",
            failure_reason=" ",
        )


def test_start_task_execution_returns_the_running_task() -> None:
    task_id = _new_scheduled_task()
    task = start_task_execution(research_task_id=task_id, at=_NOW)
    assert task.research_task_id == task_id
    assert task.status == "running"


def test_count_historical_failures_excludes_the_given_task() -> None:
    from aurum_core.research.autonomous_orchestrator.queue_management import (
        count_historical_failures,
    )
    from aurum_core.research.edge_lifecycle import register_edge

    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)

    task_id = _id()
    register_task(
        research_task_id=task_id, task_type="edge_review", at=_NOW, edge_id=edge_id
    )
    schedule_task(research_task_id=task_id, at=_NOW)
    start_task_execution(research_task_id=task_id, at=_NOW)
    complete_task_execution(
        research_task_id=task_id,
        at=_NOW + timedelta(minutes=1),
        outcome="failure",
        failure_reason="timed out",
    )

    count = count_historical_failures(edge_id=edge_id, exclude_research_task_id=task_id)
    assert count == 0
