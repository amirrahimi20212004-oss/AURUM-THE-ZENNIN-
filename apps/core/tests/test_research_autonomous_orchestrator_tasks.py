"""`research.autonomous_orchestrator.tasks.register_task` tests.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from aurum_core.research.autonomous_orchestrator.repository import (
    DuplicateResearchTaskError,
    list_research_task_history,
)
from aurum_core.research.autonomous_orchestrator.tasks import register_task
from aurum_core.research.edge_lifecycle import register_edge

_NOW = datetime.now(UTC)


def _id(prefix: str = "task-auto-tasks-test") -> str:
    return f"{prefix}-{uuid4().hex[:12]}"


def _new_edge() -> str:
    edge_id = _id("edge")
    register_edge(edge_id=edge_id, edge_type="correlation", at=_NOW)
    return edge_id


def test_register_task_creates_row_in_queued_status() -> None:
    research_task_id = _id()
    task = register_task(
        research_task_id=research_task_id, task_type="validation", at=_NOW
    )
    assert task.research_task_id == research_task_id
    assert task.status == "queued"
    assert task.task_type == "validation"
    assert task.edge_id is None
    assert task.opportunity_id is None
    assert task.created_at == _NOW


def test_register_task_accepts_edge_id() -> None:
    edge_id = _new_edge()
    task = register_task(task_type="edge_review", at=_NOW, edge_id=edge_id)
    assert task.edge_id == edge_id


def test_register_task_accepts_opportunity_id() -> None:
    from aurum_core.research.opportunity_ranking import register_opportunity

    edge_id = _new_edge()
    opportunity_id = _id("opp")
    register_opportunity(opportunity_id=opportunity_id, edge_id=edge_id, at=_NOW)
    task = register_task(
        task_type="opportunity_review", at=_NOW, opportunity_id=opportunity_id
    )
    assert task.opportunity_id == opportunity_id


def test_register_task_accepts_no_task_type_specific_references() -> None:
    task = register_task(task_type="analytics_refresh", at=_NOW)
    assert task.edge_id is None
    assert task.opportunity_id is None


def test_register_task_generates_id_when_none_supplied() -> None:
    task = register_task(task_type="validation", at=_NOW)
    assert task.research_task_id
    assert task.status == "queued"


def test_register_task_fires_research_task_created_event() -> None:
    research_task_id = _id()
    register_task(research_task_id=research_task_id, task_type="validation", at=_NOW)
    history = list_research_task_history(research_task_id)
    assert len(history) == 1
    assert history[0].kind == "ResearchTaskCreated"
    assert history[0].payload == {"task_type": "validation"}
    assert history[0].recorded_at == _NOW


def test_register_task_rejects_duplicate_research_task_id() -> None:
    research_task_id = _id()
    register_task(research_task_id=research_task_id, task_type="validation", at=_NOW)
    with pytest.raises(DuplicateResearchTaskError):
        register_task(
            research_task_id=research_task_id, task_type="validation", at=_NOW
        )


def test_register_task_raises_lookup_error_for_unknown_edge() -> None:
    with pytest.raises(LookupError):
        register_task(task_type="edge_review", at=_NOW, edge_id=_id("unknown-edge"))


def test_register_task_raises_lookup_error_for_unknown_opportunity() -> None:
    with pytest.raises(LookupError):
        register_task(
            task_type="opportunity_review", at=_NOW, opportunity_id=_id("unknown-opp")
        )


def test_register_task_accepts_open_future_task_type() -> None:
    """`task_type` is deliberately not validated against a closed set --
    "must support additional task types without schema modification"
    (ADR-0048 Context)."""
    task = register_task(task_type="a_future_task_type", at=_NOW)
    assert task.task_type == "a_future_task_type"


def test_register_task_rejects_blank_task_type() -> None:
    with pytest.raises(ValueError, match="task_type"):
        register_task(task_type=" ", at=_NOW)


# --- supersession -------------------------------------------------


def test_register_task_supersedes_prior_queued_task_for_same_key() -> None:
    edge_id = _new_edge()
    first_id = _id()
    register_task(
        research_task_id=first_id, task_type="validation", at=_NOW, edge_id=edge_id
    )
    second_id = _id()
    register_task(
        research_task_id=second_id,
        task_type="validation",
        at=_NOW + timedelta(seconds=1),
        edge_id=edge_id,
    )
    from aurum_core.research.autonomous_orchestrator.repository import (
        assemble_research_task,
    )

    assert assemble_research_task(first_id).status == "superseded"
    assert assemble_research_task(second_id).status == "queued"


def test_register_task_fires_research_task_superseded_with_new_id_in_payload() -> None:
    edge_id = _new_edge()
    first_id = _id()
    register_task(
        research_task_id=first_id, task_type="validation", at=_NOW, edge_id=edge_id
    )
    second_id = _id()
    register_task(
        research_task_id=second_id,
        task_type="validation",
        at=_NOW + timedelta(seconds=1),
        edge_id=edge_id,
    )
    history = list_research_task_history(first_id)
    superseded_events = [h for h in history if h.kind == "ResearchTaskSuperseded"]
    assert len(superseded_events) == 1
    assert superseded_events[0].payload == {"superseded_by_research_task_id": second_id}


def test_register_task_does_not_supersede_different_task_type_same_edge() -> None:
    from aurum_core.research.autonomous_orchestrator.repository import (
        assemble_research_task,
    )

    edge_id = _new_edge()
    first_id = _id()
    register_task(
        research_task_id=first_id, task_type="validation", at=_NOW, edge_id=edge_id
    )
    second_id = _id()
    register_task(
        research_task_id=second_id,
        task_type="edge_review",
        at=_NOW + timedelta(seconds=1),
        edge_id=edge_id,
    )
    assert assemble_research_task(first_id).status == "queued"


def test_register_task_does_not_supersede_same_type_different_edge() -> None:
    from aurum_core.research.autonomous_orchestrator.repository import (
        assemble_research_task,
    )

    edge_a = _new_edge()
    edge_b = _new_edge()
    first_id = _id()
    register_task(
        research_task_id=first_id, task_type="validation", at=_NOW, edge_id=edge_a
    )
    second_id = _id()
    register_task(
        research_task_id=second_id,
        task_type="validation",
        at=_NOW + timedelta(seconds=1),
        edge_id=edge_b,
    )
    assert assemble_research_task(first_id).status == "queued"


def test_register_task_no_supersession_when_no_prior_current_exists() -> None:
    research_task_id = _id()
    register_task(research_task_id=research_task_id, task_type="validation", at=_NOW)
    history = list_research_task_history(research_task_id)
    assert not any(h.kind == "ResearchTaskSuperseded" for h in history)


def test_register_task_two_tasks_with_no_edge_or_opportunity_share_key() -> None:
    """Two tasks with `edge_id=None`/`opportunity_id=None` and the same
    `task_type` share the same key -- the newer supersedes the older,
    same as any other key match."""
    from aurum_core.research.autonomous_orchestrator.repository import (
        assemble_research_task,
    )

    first_id = _id()
    register_task(research_task_id=first_id, task_type="analytics_refresh", at=_NOW)
    second_id = _id()
    register_task(
        research_task_id=second_id,
        task_type="analytics_refresh",
        at=_NOW + timedelta(seconds=1),
    )
    assert assemble_research_task(first_id).status == "superseded"
