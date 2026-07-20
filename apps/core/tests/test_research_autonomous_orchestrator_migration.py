"""Migration `0048` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_research_opportunity_ranking_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_research_tasks_rejects_duplicate_research_task_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    task_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.research_tasks (research_task_id, task_type, "
        "edge_id, opportunity_id, created_at) VALUES (:id, 'validation', NULL, "
        "NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": task_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": task_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_research_task_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().research_database_url)
    task_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.research_task_events (research_task_id, kind, "
        "payload, recorded_at) VALUES (:id, 'ResearchTaskCreated', '{}', :now) "
        "RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(insert, {"id": task_id, "now": now}).scalar_one()
        second_id = connection.execute(insert, {"id": task_id, "now": now}).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_research_queue_entries_rejects_duplicate_research_queue_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    queue_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.research_queue_entries (research_queue_id, "
        "research_task_id, task_type, priority_score, queue_position, "
        "queue_version, computed_at, created_at) "
        "VALUES (:id, 't-1', 'validation', 0.5, 1, 1, :now, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": queue_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": queue_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_research_schedules_rejects_duplicate_research_schedule_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    schedule_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.research_schedules (research_schedule_id, "
        "research_task_id, priority_score, queue_position, scheduled_at, "
        "created_at) VALUES (:id, 't-1', 0.5, NULL, :now, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": schedule_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": schedule_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_research_executions_rejects_duplicate_research_execution_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    execution_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.research_executions (research_execution_id, "
        "research_task_id, started_at, completed_at, duration_seconds, "
        "outcome, failure_reason, created_at) "
        "VALUES (:id, 't-1', :now, :now, 60, 'success', NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": execution_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": execution_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_research_tasks_accepts_null_edge_and_opportunity_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    task_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_tasks (research_task_id, "
                "task_type, edge_id, opportunity_id, created_at) "
                "VALUES (:id, 'analytics_refresh', NULL, NULL, :now)"
            ),
            {"id": task_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT edge_id, opportunity_id FROM research.research_tasks "
                "WHERE research_task_id = :id"
            ),
            {"id": task_id},
        ).one()
        assert row.edge_id is None
        assert row.opportunity_id is None
    engine.dispose()


def test_research_executions_accepts_null_failure_reason_on_success() -> None:
    engine = create_engine(get_settings().research_database_url)
    execution_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_executions "
                "(research_execution_id, research_task_id, started_at, "
                "completed_at, duration_seconds, outcome, failure_reason, "
                "created_at) VALUES (:id, 't-1', :now, :now, 30, 'success', "
                "NULL, :now)"
            ),
            {"id": execution_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT outcome, failure_reason FROM research.research_executions "
                "WHERE research_execution_id = :id"
            ),
            {"id": execution_id},
        ).one()
        assert row.outcome == "success"
        assert row.failure_reason is None
    engine.dispose()
