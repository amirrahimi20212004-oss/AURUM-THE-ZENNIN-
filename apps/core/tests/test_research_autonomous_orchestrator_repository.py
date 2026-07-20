"""`research.autonomous_orchestrator.repository` tests. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from aurum_core.research.autonomous_orchestrator.events import record_event
from aurum_core.research.autonomous_orchestrator.repository import (
    DuplicateResearchExecutionError,
    DuplicateResearchQueueEntryError,
    DuplicateResearchScheduleError,
    DuplicateResearchTaskError,
    assemble_research_execution,
    assemble_research_queue_entry,
    assemble_research_schedule,
    assemble_research_task,
    get_current_task_for_key,
    get_execution_for_task,
    get_latest_queue_entry_for_task,
    get_latest_queue_version,
    get_research_execution_row,
    get_research_queue_entry_row,
    get_research_schedule_row,
    get_research_task_row,
    get_schedule_for_task,
    insert_research_execution,
    insert_research_queue_entry,
    insert_research_schedule,
    insert_research_task,
    list_all_research_tasks,
    list_current_queue,
    list_executions_by_edge,
    list_queue_snapshots_for_task,
    list_research_task_history,
    list_tasks_by_edge,
    list_tasks_by_opportunity,
    list_tasks_by_priority,
    list_tasks_by_status,
)
from aurum_core.research.edge_lifecycle import register_edge
from aurum_core.research.opportunity_ranking import register_opportunity

_NOW = datetime.now(UTC)
D = Decimal


def _id(prefix: str = "task-auto-repo-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_edge() -> str:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    return edge_id


def _insert(
    *,
    research_task_id: str,
    task_type: str = "validation",
    edge_id: str | None = None,
    opportunity_id: str | None = None,
    created_at: datetime | None = None,
) -> str:
    insert_research_task(
        research_task_id=research_task_id,
        task_type=task_type,
        edge_id=edge_id,
        opportunity_id=opportunity_id,
        created_at=created_at or _NOW,
    )
    return research_task_id


# --- ResearchTask -------------------------------------------------


def test_insert_research_task_creates_row_in_queued_status() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    task = assemble_research_task(task_id)
    assert task.status == "queued"
    assert task.task_type == "validation"
    assert task.edge_id is None
    assert task.opportunity_id is None


def test_insert_research_task_rejects_duplicate_id() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    with pytest.raises(DuplicateResearchTaskError):
        _insert(research_task_id=task_id)


def test_insert_research_task_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="research_task_id"):
        insert_research_task(
            research_task_id=" ",
            task_type="validation",
            edge_id=None,
            opportunity_id=None,
            created_at=_NOW,
        )


def test_insert_research_task_rejects_blank_task_type() -> None:
    with pytest.raises(ValueError, match="task_type"):
        insert_research_task(
            research_task_id=_id(),
            task_type=" ",
            edge_id=None,
            opportunity_id=None,
            created_at=_NOW,
        )


def test_insert_research_task_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_research_task(
            research_task_id=_id(),
            task_type="validation",
            edge_id=None,
            opportunity_id=None,
            created_at=datetime(2024, 1, 1),
        )


def test_assemble_research_task_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_research_task(_id())


def test_get_research_task_row_returns_none_for_unknown_id() -> None:
    assert get_research_task_row(_id()) is None


def test_research_task_status_resolves_from_full_event_sequence() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    assert assemble_research_task(task_id).status == "queued"

    record_event(
        research_task_id=task_id,
        kind="ResearchTaskScheduled",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_research_task(task_id).status == "scheduled"

    record_event(
        research_task_id=task_id,
        kind="ResearchTaskStarted",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_research_task(task_id).status == "running"

    record_event(
        research_task_id=task_id,
        kind="ResearchTaskCompleted",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_research_task(task_id).status == "completed"

    record_event(
        research_task_id=task_id,
        kind="ResearchTaskSuperseded",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_research_task(task_id).status == "superseded"

    record_event(
        research_task_id=task_id,
        kind="ResearchTaskArchived",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_research_task(task_id).status == "archived"


def test_research_task_status_is_monotonic_under_repeated_events() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    record_event(
        research_task_id=task_id,
        kind="ResearchTaskScheduled",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        research_task_id=task_id,
        kind="ResearchTaskArchived",
        payload={"reason": "done"},
        recorded_at=_NOW,
    )
    assert assemble_research_task(task_id).status == "archived"

    record_event(
        research_task_id=task_id,
        kind="ResearchTaskStarted",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_research_task(task_id).status == "archived"


def test_research_task_created_event_does_not_affect_status() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    record_event(
        research_task_id=task_id,
        kind="ResearchTaskCreated",
        payload={},
        recorded_at=_NOW,
    )
    assert assemble_research_task(task_id).status == "queued"


def test_list_all_research_tasks_orders_oldest_first() -> None:
    first_id = _id()
    _insert(research_task_id=first_id, created_at=_NOW)
    second_id = _id()
    _insert(research_task_id=second_id, created_at=_NOW + timedelta(seconds=1))
    found = [
        t
        for t in list_all_research_tasks()
        if t.research_task_id in (first_id, second_id)
    ]
    assert [t.research_task_id for t in found] == [first_id, second_id]


def test_list_tasks_by_status_filters_correctly() -> None:
    queued_id = _id()
    _insert(research_task_id=queued_id)
    scheduled_id = _id()
    _insert(research_task_id=scheduled_id)
    record_event(
        research_task_id=scheduled_id,
        kind="ResearchTaskScheduled",
        payload={},
        recorded_at=_NOW,
    )

    queued = [
        t
        for t in list_tasks_by_status("queued")
        if t.research_task_id in (queued_id, scheduled_id)
    ]
    scheduled = [
        t
        for t in list_tasks_by_status("scheduled")
        if t.research_task_id in (queued_id, scheduled_id)
    ]
    assert [t.research_task_id for t in queued] == [queued_id]
    assert [t.research_task_id for t in scheduled] == [scheduled_id]


def test_list_tasks_by_edge_filters_correctly() -> None:
    edge_a = _new_edge()
    edge_b = _new_edge()
    task_a = _id()
    _insert(research_task_id=task_a, edge_id=edge_a)
    task_b = _id()
    _insert(research_task_id=task_b, edge_id=edge_b)
    found = list_tasks_by_edge(edge_a)
    assert [t.research_task_id for t in found] == [task_a]


def test_list_tasks_by_edge_empty_when_none_match() -> None:
    assert list_tasks_by_edge(_id("unused-edge")) == ()


def test_list_tasks_by_edge_orders_oldest_first() -> None:
    edge_id = _new_edge()
    first_id = _id()
    _insert(research_task_id=first_id, edge_id=edge_id, created_at=_NOW)
    second_id = _id()
    _insert(
        research_task_id=second_id,
        edge_id=edge_id,
        created_at=_NOW + timedelta(seconds=1),
    )
    found = list_tasks_by_edge(edge_id)
    assert [t.research_task_id for t in found] == [first_id, second_id]


def test_list_tasks_by_opportunity_filters_correctly() -> None:
    edge_id = _new_edge()
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    task_id = _id()
    _insert(research_task_id=task_id, opportunity_id=opportunity_id)
    other_id = _id()
    _insert(research_task_id=other_id)
    found = list_tasks_by_opportunity(opportunity_id)
    assert [t.research_task_id for t in found] == [task_id]


def test_list_tasks_by_opportunity_empty_when_none_match() -> None:
    assert list_tasks_by_opportunity(_id("unused-opp")) == ()


def test_get_current_task_for_key_returns_none_when_none_current() -> None:
    marker_type = _id("marker-type")
    assert (
        get_current_task_for_key(
            task_type=marker_type, edge_id=None, opportunity_id=None
        )
        is None
    )


def test_get_current_task_for_key_returns_queued_task() -> None:
    marker_type = _id("marker-type")
    task_id = _id()
    _insert(research_task_id=task_id, task_type=marker_type)
    current = get_current_task_for_key(
        task_type=marker_type, edge_id=None, opportunity_id=None
    )
    assert current is not None
    assert current.research_task_id == task_id


def test_get_current_task_for_key_returns_most_recently_created() -> None:
    marker_type = _id("marker-type")
    older_id = _id()
    _insert(research_task_id=older_id, task_type=marker_type, created_at=_NOW)
    newer_id = _id()
    _insert(
        research_task_id=newer_id,
        task_type=marker_type,
        created_at=_NOW + timedelta(seconds=1),
    )
    current = get_current_task_for_key(
        task_type=marker_type, edge_id=None, opportunity_id=None
    )
    assert current is not None
    assert current.research_task_id == newer_id


def test_get_current_task_for_key_respects_exclude() -> None:
    marker_type = _id("marker-type")
    task_id = _id()
    _insert(research_task_id=task_id, task_type=marker_type)
    current = get_current_task_for_key(
        task_type=marker_type,
        edge_id=None,
        opportunity_id=None,
        exclude_research_task_id=task_id,
    )
    assert current is None


def test_get_current_task_for_key_excludes_running_superseded_archived() -> None:
    marker_type = _id("marker-type")
    running_id = _id()
    _insert(research_task_id=running_id, task_type=marker_type)
    record_event(
        research_task_id=running_id,
        kind="ResearchTaskScheduled",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        research_task_id=running_id,
        kind="ResearchTaskStarted",
        payload={},
        recorded_at=_NOW,
    )

    superseded_id = _id()
    _insert(research_task_id=superseded_id, task_type=marker_type)
    record_event(
        research_task_id=superseded_id,
        kind="ResearchTaskSuperseded",
        payload={},
        recorded_at=_NOW,
    )

    archived_id = _id()
    _insert(research_task_id=archived_id, task_type=marker_type)
    record_event(
        research_task_id=archived_id,
        kind="ResearchTaskArchived",
        payload={"reason": "x"},
        recorded_at=_NOW,
    )

    assert (
        get_current_task_for_key(
            task_type=marker_type, edge_id=None, opportunity_id=None
        )
        is None
    )


def test_get_current_task_for_key_completed_is_current() -> None:
    marker_type = _id("marker-type")
    completed_id = _id()
    _insert(research_task_id=completed_id, task_type=marker_type)
    record_event(
        research_task_id=completed_id,
        kind="ResearchTaskScheduled",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        research_task_id=completed_id,
        kind="ResearchTaskStarted",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        research_task_id=completed_id,
        kind="ResearchTaskCompleted",
        payload={},
        recorded_at=_NOW,
    )
    current = get_current_task_for_key(
        task_type=marker_type, edge_id=None, opportunity_id=None
    )
    assert current is not None
    assert current.research_task_id == completed_id


# --- ResearchExecutionHistory -------------------------------------------------


def test_list_research_task_history_orders_by_insertion() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    record_event(
        research_task_id=task_id,
        kind="ResearchTaskScheduled",
        payload={"i": 1},
        recorded_at=_NOW,
    )
    record_event(
        research_task_id=task_id,
        kind="ResearchTaskArchived",
        payload={"i": 2, "reason": "x"},
        recorded_at=_NOW,
    )
    history = list_research_task_history(task_id)
    assert [h.kind for h in history] == [
        "ResearchTaskScheduled",
        "ResearchTaskArchived",
    ]
    assert history[0].payload == {"i": 1}


def test_list_research_task_history_empty_for_task_with_no_events() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    assert list_research_task_history(task_id) == ()


# --- ResearchQueue -------------------------------------------------


def test_insert_research_queue_entry_creates_row() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    queue_id = _id("queue")
    insert_research_queue_entry(
        research_queue_id=queue_id,
        research_task_id=task_id,
        task_type="validation",
        priority_score=D("0.5"),
        queue_position=1,
        queue_version=1,
        computed_at=_NOW,
        created_at=_NOW,
    )
    entry = assemble_research_queue_entry(queue_id)
    assert entry.research_task_id == task_id
    assert entry.priority_score == D("0.5")
    assert entry.queue_position == 1
    assert entry.queue_version == 1


def test_insert_research_queue_entry_rejects_duplicate_id() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    queue_id = _id("queue")
    insert_research_queue_entry(
        research_queue_id=queue_id,
        research_task_id=task_id,
        task_type="validation",
        priority_score=D("0.5"),
        queue_position=1,
        queue_version=1,
        computed_at=_NOW,
        created_at=_NOW,
    )
    with pytest.raises(DuplicateResearchQueueEntryError):
        insert_research_queue_entry(
            research_queue_id=queue_id,
            research_task_id=task_id,
            task_type="validation",
            priority_score=D("0.6"),
            queue_position=2,
            queue_version=2,
            computed_at=_NOW,
            created_at=_NOW,
        )


def test_insert_research_queue_entry_rejects_queue_position_below_one() -> None:
    with pytest.raises(ValueError, match="queue_position"):
        insert_research_queue_entry(
            research_queue_id=_id("queue"),
            research_task_id="t-1",
            task_type="validation",
            priority_score=D("0.5"),
            queue_position=0,
            queue_version=1,
            computed_at=_NOW,
            created_at=_NOW,
        )


def test_insert_research_queue_entry_rejects_queue_version_below_one() -> None:
    with pytest.raises(ValueError, match="queue_version"):
        insert_research_queue_entry(
            research_queue_id=_id("queue"),
            research_task_id="t-1",
            task_type="validation",
            priority_score=D("0.5"),
            queue_position=1,
            queue_version=0,
            computed_at=_NOW,
            created_at=_NOW,
        )


def test_insert_research_queue_entry_rejects_naive_computed_at() -> None:
    with pytest.raises(ValueError, match="computed_at"):
        insert_research_queue_entry(
            research_queue_id=_id("queue"),
            research_task_id="t-1",
            task_type="validation",
            priority_score=D("0.5"),
            queue_position=1,
            queue_version=1,
            computed_at=datetime(2024, 1, 1),
            created_at=_NOW,
        )


def test_assemble_research_queue_entry_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_research_queue_entry(_id())


def test_get_research_queue_entry_row_returns_none_for_unknown_id() -> None:
    assert get_research_queue_entry_row(_id()) is None


def test_list_queue_snapshots_for_task_orders_by_queue_version() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    first_id = _id("queue")
    insert_research_queue_entry(
        research_queue_id=first_id,
        research_task_id=task_id,
        task_type="validation",
        priority_score=D("0.5"),
        queue_position=1,
        queue_version=1,
        computed_at=_NOW,
        created_at=_NOW,
    )
    second_id = _id("queue")
    insert_research_queue_entry(
        research_queue_id=second_id,
        research_task_id=task_id,
        task_type="validation",
        priority_score=D("0.6"),
        queue_position=1,
        queue_version=2,
        computed_at=_NOW,
        created_at=_NOW + timedelta(seconds=1),
    )
    found = list_queue_snapshots_for_task(task_id)
    assert [e.research_queue_id for e in found] == [first_id, second_id]


def test_list_queue_snapshots_for_task_empty_when_none_recorded() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    assert list_queue_snapshots_for_task(task_id) == ()


def test_get_latest_queue_entry_for_task_returns_highest_version() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    insert_research_queue_entry(
        research_queue_id=_id("queue"),
        research_task_id=task_id,
        task_type="validation",
        priority_score=D("0.5"),
        queue_position=1,
        queue_version=1,
        computed_at=_NOW,
        created_at=_NOW,
    )
    latest_id = _id("queue")
    insert_research_queue_entry(
        research_queue_id=latest_id,
        research_task_id=task_id,
        task_type="validation",
        priority_score=D("0.9"),
        queue_position=2,
        queue_version=2,
        computed_at=_NOW,
        created_at=_NOW + timedelta(seconds=1),
    )
    latest = get_latest_queue_entry_for_task(task_id)
    assert latest is not None
    assert latest.research_queue_id == latest_id


def test_get_latest_queue_entry_for_task_returns_none_when_no_history() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    assert get_latest_queue_entry_for_task(task_id) is None


def test_get_latest_queue_version_increases_with_new_entries() -> None:
    before = get_latest_queue_version()
    task_id = _id()
    _insert(research_task_id=task_id)
    insert_research_queue_entry(
        research_queue_id=_id("queue"),
        research_task_id=task_id,
        task_type="validation",
        priority_score=D("0.5"),
        queue_position=1,
        queue_version=before + 1,
        computed_at=_NOW,
        created_at=_NOW,
    )
    assert get_latest_queue_version() == before + 1


def test_list_current_queue_returns_only_latest_version() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    version = get_latest_queue_version() + 1
    queue_id = _id("queue")
    insert_research_queue_entry(
        research_queue_id=queue_id,
        research_task_id=task_id,
        task_type="validation",
        priority_score=D("0.9"),
        queue_position=1,
        queue_version=version,
        computed_at=_NOW,
        created_at=_NOW,
    )
    current = list_current_queue()
    assert queue_id in [e.research_queue_id for e in current]
    assert all(e.queue_version == version for e in current)


def test_list_tasks_by_priority_filters_and_sorts_descending() -> None:
    version = get_latest_queue_version() + 1
    low_task = _id()
    _insert(research_task_id=low_task)
    insert_research_queue_entry(
        research_queue_id=_id("queue"),
        research_task_id=low_task,
        task_type="validation",
        priority_score=D("0.2"),
        queue_position=1,
        queue_version=version,
        computed_at=_NOW,
        created_at=_NOW,
    )
    high_task = _id()
    _insert(research_task_id=high_task)
    insert_research_queue_entry(
        research_queue_id=_id("queue"),
        research_task_id=high_task,
        task_type="validation",
        priority_score=D("0.9"),
        queue_position=2,
        queue_version=version,
        computed_at=_NOW,
        created_at=_NOW,
    )
    found = [
        t
        for t in list_tasks_by_priority(D("0.5"))
        if t.research_task_id in (low_task, high_task)
    ]
    assert [t.research_task_id for t in found] == [high_task]


# --- ResearchSchedule -------------------------------------------------


def test_insert_research_schedule_creates_row() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    schedule_id = _id("schedule")
    insert_research_schedule(
        research_schedule_id=schedule_id,
        research_task_id=task_id,
        priority_score=D("0.5"),
        queue_position=1,
        scheduled_at=_NOW,
        created_at=_NOW,
    )
    schedule = assemble_research_schedule(schedule_id)
    assert schedule.research_task_id == task_id
    assert schedule.priority_score == D("0.5")
    assert schedule.queue_position == 1


def test_insert_research_schedule_accepts_null_queue_position() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    schedule_id = _id("schedule")
    insert_research_schedule(
        research_schedule_id=schedule_id,
        research_task_id=task_id,
        priority_score=D("0.5"),
        queue_position=None,
        scheduled_at=_NOW,
        created_at=_NOW,
    )
    schedule = assemble_research_schedule(schedule_id)
    assert schedule.queue_position is None


def test_insert_research_schedule_rejects_duplicate_id() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    schedule_id = _id("schedule")
    insert_research_schedule(
        research_schedule_id=schedule_id,
        research_task_id=task_id,
        priority_score=D("0.5"),
        queue_position=None,
        scheduled_at=_NOW,
        created_at=_NOW,
    )
    with pytest.raises(DuplicateResearchScheduleError):
        insert_research_schedule(
            research_schedule_id=schedule_id,
            research_task_id=task_id,
            priority_score=D("0.6"),
            queue_position=None,
            scheduled_at=_NOW,
            created_at=_NOW,
        )


def test_insert_research_schedule_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="research_schedule_id"):
        insert_research_schedule(
            research_schedule_id=" ",
            research_task_id="t-1",
            priority_score=D("0.5"),
            queue_position=None,
            scheduled_at=_NOW,
            created_at=_NOW,
        )


def test_insert_research_schedule_rejects_naive_scheduled_at() -> None:
    with pytest.raises(ValueError, match="scheduled_at"):
        insert_research_schedule(
            research_schedule_id=_id("schedule"),
            research_task_id="t-1",
            priority_score=D("0.5"),
            queue_position=None,
            scheduled_at=datetime(2024, 1, 1),
            created_at=_NOW,
        )


def test_assemble_research_schedule_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_research_schedule(_id())


def test_get_research_schedule_row_returns_none_for_unknown_id() -> None:
    assert get_research_schedule_row(_id()) is None


def test_get_schedule_for_task_returns_none_when_unscheduled() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    assert get_schedule_for_task(task_id) is None


def test_get_schedule_for_task_returns_the_one_schedule() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    schedule_id = _id("schedule")
    insert_research_schedule(
        research_schedule_id=schedule_id,
        research_task_id=task_id,
        priority_score=D("0.5"),
        queue_position=None,
        scheduled_at=_NOW,
        created_at=_NOW,
    )
    found = get_schedule_for_task(task_id)
    assert found is not None
    assert found.research_schedule_id == schedule_id


# --- ResearchExecution -------------------------------------------------


def test_insert_research_execution_creates_row() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    execution_id = _id("execution")
    insert_research_execution(
        research_execution_id=execution_id,
        research_task_id=task_id,
        started_at=_NOW,
        completed_at=_NOW + timedelta(minutes=1),
        duration_seconds=D(60),
        outcome="success",
        failure_reason=None,
        created_at=_NOW + timedelta(minutes=1),
    )
    execution = assemble_research_execution(execution_id)
    assert execution.research_task_id == task_id
    assert execution.outcome == "success"
    assert execution.duration_seconds == D(60)


def test_insert_research_execution_rejects_duplicate_id() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    execution_id = _id("execution")
    insert_research_execution(
        research_execution_id=execution_id,
        research_task_id=task_id,
        started_at=_NOW,
        completed_at=_NOW + timedelta(minutes=1),
        duration_seconds=D(60),
        outcome="success",
        failure_reason=None,
        created_at=_NOW + timedelta(minutes=1),
    )
    with pytest.raises(DuplicateResearchExecutionError):
        insert_research_execution(
            research_execution_id=execution_id,
            research_task_id=task_id,
            started_at=_NOW,
            completed_at=_NOW + timedelta(minutes=2),
            duration_seconds=D(120),
            outcome="success",
            failure_reason=None,
            created_at=_NOW + timedelta(minutes=2),
        )


def test_insert_research_execution_rejects_blank_id() -> None:
    with pytest.raises(ValueError, match="research_execution_id"):
        insert_research_execution(
            research_execution_id=" ",
            research_task_id="t-1",
            started_at=_NOW,
            completed_at=_NOW,
            duration_seconds=D(0),
            outcome="success",
            failure_reason=None,
            created_at=_NOW,
        )


def test_insert_research_execution_rejects_invalid_outcome() -> None:
    with pytest.raises(ValueError, match="outcome"):
        insert_research_execution(
            research_execution_id=_id("execution"),
            research_task_id="t-1",
            started_at=_NOW,
            completed_at=_NOW,
            duration_seconds=D(0),
            outcome="pending",
            failure_reason=None,
            created_at=_NOW,
        )


def test_insert_research_execution_rejects_failure_without_reason() -> None:
    with pytest.raises(ValueError, match="failure_reason"):
        insert_research_execution(
            research_execution_id=_id("execution"),
            research_task_id="t-1",
            started_at=_NOW,
            completed_at=_NOW,
            duration_seconds=D(0),
            outcome="failure",
            failure_reason=None,
            created_at=_NOW,
        )


def test_insert_research_execution_rejects_naive_started_at() -> None:
    with pytest.raises(ValueError, match="started_at"):
        insert_research_execution(
            research_execution_id=_id("execution"),
            research_task_id="t-1",
            started_at=datetime(2024, 1, 1),
            completed_at=_NOW,
            duration_seconds=D(0),
            outcome="success",
            failure_reason=None,
            created_at=_NOW,
        )


def test_assemble_research_execution_unknown_id_raises() -> None:
    with pytest.raises(LookupError):
        assemble_research_execution(_id())


def test_get_research_execution_row_returns_none_for_unknown_id() -> None:
    assert get_research_execution_row(_id()) is None


def test_get_execution_for_task_returns_none_when_none_recorded() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    assert get_execution_for_task(task_id) is None


def test_get_execution_for_task_returns_the_one_execution() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    execution_id = _id("execution")
    insert_research_execution(
        research_execution_id=execution_id,
        research_task_id=task_id,
        started_at=_NOW,
        completed_at=_NOW + timedelta(minutes=1),
        duration_seconds=D(60),
        outcome="success",
        failure_reason=None,
        created_at=_NOW + timedelta(minutes=1),
    )
    found = get_execution_for_task(task_id)
    assert found is not None
    assert found.research_execution_id == execution_id


def test_list_executions_by_edge_filters_correctly() -> None:
    edge_id = _new_edge()
    task_id = _id()
    _insert(research_task_id=task_id, edge_id=edge_id)
    execution_id = _id("execution")
    insert_research_execution(
        research_execution_id=execution_id,
        research_task_id=task_id,
        started_at=_NOW,
        completed_at=_NOW + timedelta(minutes=1),
        duration_seconds=D(60),
        outcome="success",
        failure_reason=None,
        created_at=_NOW + timedelta(minutes=1),
    )
    other_task_id = _id()
    _insert(research_task_id=other_task_id)
    insert_research_execution(
        research_execution_id=_id("execution"),
        research_task_id=other_task_id,
        started_at=_NOW,
        completed_at=_NOW + timedelta(minutes=1),
        duration_seconds=D(60),
        outcome="success",
        failure_reason=None,
        created_at=_NOW + timedelta(minutes=1),
    )
    found = list_executions_by_edge(edge_id)
    assert [e.research_execution_id for e in found] == [execution_id]


def test_list_executions_by_edge_empty_when_none_match() -> None:
    edge_id = _new_edge()
    assert list_executions_by_edge(edge_id) == ()


# --- additional coverage -------------------------------------------------


def test_insert_research_task_rejects_naive_created_at_specifically() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_research_task(
            research_task_id=_id(),
            task_type="validation",
            edge_id=None,
            opportunity_id=None,
            created_at=datetime(2024, 6, 1, 12, 0, 0),
        )


def test_list_all_research_tasks_includes_tasks_with_edge_and_opportunity() -> None:
    edge_id = _new_edge()
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    task_id = _id()
    _insert(research_task_id=task_id, edge_id=edge_id, opportunity_id=opportunity_id)
    found = [t for t in list_all_research_tasks() if t.research_task_id == task_id]
    assert len(found) == 1
    assert found[0].edge_id == edge_id
    assert found[0].opportunity_id == opportunity_id


def test_research_task_status_scheduled_then_running_then_completed_in_order() -> None:
    task_id = _id()
    _insert(research_task_id=task_id)
    record_event(
        research_task_id=task_id,
        kind="ResearchTaskScheduled",
        payload={},
        recorded_at=_NOW,
    )
    record_event(
        research_task_id=task_id,
        kind="ResearchTaskStarted",
        payload={},
        recorded_at=_NOW + timedelta(seconds=1),
    )
    assert assemble_research_task(task_id).status == "running"
    record_event(
        research_task_id=task_id,
        kind="ResearchTaskCompleted",
        payload={},
        recorded_at=_NOW + timedelta(seconds=2),
    )
    assert assemble_research_task(task_id).status == "completed"


def test_get_current_task_for_key_scoped_by_opportunity_id_too() -> None:
    edge_id = _new_edge()
    opportunity_a = _id("opp")
    opportunity_b = _id("opp")
    register_opportunity(opportunity_id=opportunity_a, edge_id=edge_id, at=_NOW)
    register_opportunity(opportunity_id=opportunity_b, edge_id=edge_id, at=_NOW)
    marker_type = _id("marker-type")
    task_a = _id()
    _insert(
        research_task_id=task_a,
        task_type=marker_type,
        edge_id=edge_id,
        opportunity_id=opportunity_a,
    )
    current = get_current_task_for_key(
        task_type=marker_type, edge_id=edge_id, opportunity_id=opportunity_b
    )
    assert current is None


def test_insert_research_queue_entry_rejects_blank_id_specifically() -> None:
    with pytest.raises(ValueError, match="research_queue_id"):
        insert_research_queue_entry(
            research_queue_id=" ",
            research_task_id="t-1",
            task_type="validation",
            priority_score=D("0.5"),
            queue_position=1,
            queue_version=1,
            computed_at=_NOW,
            created_at=_NOW,
        )


def test_insert_research_queue_entry_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_research_queue_entry(
            research_queue_id=_id("queue"),
            research_task_id="t-1",
            task_type="validation",
            priority_score=D("0.5"),
            queue_position=1,
            queue_version=1,
            computed_at=_NOW,
            created_at=datetime(2024, 1, 1),
        )


def test_insert_research_schedule_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_research_schedule(
            research_schedule_id=_id("schedule"),
            research_task_id="t-1",
            priority_score=D("0.5"),
            queue_position=None,
            scheduled_at=_NOW,
            created_at=datetime(2024, 1, 1),
        )


def test_insert_research_execution_rejects_naive_completed_at() -> None:
    with pytest.raises(ValueError, match="completed_at"):
        insert_research_execution(
            research_execution_id=_id("execution"),
            research_task_id="t-1",
            started_at=_NOW,
            completed_at=datetime(2024, 1, 1),
            duration_seconds=D(0),
            outcome="success",
            failure_reason=None,
            created_at=_NOW,
        )


def test_insert_research_execution_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError, match="created_at"):
        insert_research_execution(
            research_execution_id=_id("execution"),
            research_task_id="t-1",
            started_at=_NOW,
            completed_at=_NOW,
            duration_seconds=D(0),
            outcome="success",
            failure_reason=None,
            created_at=datetime(2024, 1, 1),
        )


def test_list_tasks_by_priority_empty_when_none_match_threshold() -> None:
    version = get_latest_queue_version() + 1
    task_id = _id()
    _insert(research_task_id=task_id)
    insert_research_queue_entry(
        research_queue_id=_id("queue"),
        research_task_id=task_id,
        task_type="validation",
        priority_score=D("0.1"),
        queue_position=1,
        queue_version=version,
        computed_at=_NOW,
        created_at=_NOW,
    )
    found = [
        t for t in list_tasks_by_priority(D("0.9")) if t.research_task_id == task_id
    ]
    assert found == []
