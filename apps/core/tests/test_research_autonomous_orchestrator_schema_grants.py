"""T-SCHEMA: proves the *existing* `aurum_research` role is genuinely
insert-only against the five new autonomous-research-orchestrator
tables too (docs/02 P-06/P-10). No new role/schema this milestone -- a
third `research` subpackage alongside `edge_lifecycle`/
`opportunity_ranking`. Mirrors
`test_research_opportunity_ranking_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_research_tasks() -> None:
    engine = create_engine(get_settings().research_database_url)
    task_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_tasks (research_task_id, "
                "task_type, edge_id, opportunity_id, created_at) "
                "VALUES (:id, 'validation', NULL, NULL, :now)"
            ),
            {"id": task_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT task_type FROM research.research_tasks WHERE "
                "research_task_id = :id"
            ),
            {"id": task_id},
        ).one()
        assert row.task_type == "validation"
    engine.dispose()


def test_role_cannot_update_research_tasks() -> None:
    engine = create_engine(get_settings().research_database_url)
    task_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_tasks (research_task_id, "
                "task_type, edge_id, opportunity_id, created_at) "
                "VALUES (:id, 'validation', NULL, NULL, :now)"
            ),
            {"id": task_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.research_tasks SET task_type = 'edge_review' "
                    "WHERE research_task_id = :id"
                ),
                {"id": task_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_research_tasks() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.research_tasks"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_research_task_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    task_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_task_events (research_task_id, "
                "kind, payload, recorded_at) VALUES (:id, 'ResearchTaskCreated', "
                "'{}', :now)"
            ),
            {"id": task_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM research.research_task_events WHERE "
                "research_task_id = :id"
            ),
            {"id": task_id},
        ).one()
        assert row.kind == "ResearchTaskCreated"
    engine.dispose()


def test_role_cannot_update_research_task_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    task_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_task_events (research_task_id, "
                "kind, payload, recorded_at) VALUES (:id, 'ResearchTaskCreated', "
                "'{}', :now)"
            ),
            {"id": task_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.research_task_events SET kind = 'other' "
                    "WHERE research_task_id = :id"
                ),
                {"id": task_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_research_task_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.research_task_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_research_queue_entries() -> None:
    engine = create_engine(get_settings().research_database_url)
    queue_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_queue_entries (research_queue_id, "
                "research_task_id, task_type, priority_score, queue_position, "
                "queue_version, computed_at, created_at) "
                "VALUES (:id, 't-1', 'validation', 0.5, 1, 1, :now, :now)"
            ),
            {"id": queue_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT queue_position FROM research.research_queue_entries "
                "WHERE research_queue_id = :id"
            ),
            {"id": queue_id},
        ).one()
        assert row.queue_position == 1
    engine.dispose()


def test_role_cannot_update_research_queue_entries() -> None:
    engine = create_engine(get_settings().research_database_url)
    queue_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_queue_entries (research_queue_id, "
                "research_task_id, task_type, priority_score, queue_position, "
                "queue_version, computed_at, created_at) "
                "VALUES (:id, 't-1', 'validation', 0.5, 1, 1, :now, :now)"
            ),
            {"id": queue_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.research_queue_entries SET queue_position = 2 "
                    "WHERE research_queue_id = :id"
                ),
                {"id": queue_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_research_queue_entries() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.research_queue_entries"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_research_schedules() -> None:
    engine = create_engine(get_settings().research_database_url)
    schedule_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_schedules (research_schedule_id, "
                "research_task_id, priority_score, queue_position, "
                "scheduled_at, created_at) VALUES (:id, 't-1', 0.5, NULL, :now, "
                ":now)"
            ),
            {"id": schedule_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT priority_score FROM research.research_schedules WHERE "
                "research_schedule_id = :id"
            ),
            {"id": schedule_id},
        ).one()
        assert row.priority_score == 0.5
    engine.dispose()


def test_role_cannot_update_research_schedules() -> None:
    engine = create_engine(get_settings().research_database_url)
    schedule_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_schedules (research_schedule_id, "
                "research_task_id, priority_score, queue_position, "
                "scheduled_at, created_at) VALUES (:id, 't-1', 0.5, NULL, :now, "
                ":now)"
            ),
            {"id": schedule_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.research_schedules SET priority_score = 0.9 "
                    "WHERE research_schedule_id = :id"
                ),
                {"id": schedule_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_research_schedules() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.research_schedules"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_research_executions() -> None:
    engine = create_engine(get_settings().research_database_url)
    execution_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_executions "
                "(research_execution_id, research_task_id, started_at, "
                "completed_at, duration_seconds, outcome, failure_reason, "
                "created_at) VALUES (:id, 't-1', :now, :now, 60, 'success', "
                "NULL, :now)"
            ),
            {"id": execution_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT outcome FROM research.research_executions WHERE "
                "research_execution_id = :id"
            ),
            {"id": execution_id},
        ).one()
        assert row.outcome == "success"
    engine.dispose()


def test_role_cannot_update_research_executions() -> None:
    engine = create_engine(get_settings().research_database_url)
    execution_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.research_executions "
                "(research_execution_id, research_task_id, started_at, "
                "completed_at, duration_seconds, outcome, failure_reason, "
                "created_at) VALUES (:id, 't-1', :now, :now, 60, 'success', "
                "NULL, :now)"
            ),
            {"id": execution_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.research_executions SET outcome = 'failure' "
                    "WHERE research_execution_id = :id"
                ),
                {"id": execution_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_research_executions() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.research_executions"))
        connection.commit()
    engine.dispose()


# --- Cross-schema isolation -------------------------------------------------


def test_research_role_cannot_read_edge_schema() -> None:
    """Unchanged from Milestone 44/45 -- `aurum_research` genuinely has
    no access to the pre-existing `edge` schema (Milestone 16/17)."""
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM edge.edge_observations"))
    engine.dispose()


def test_research_role_cannot_read_decision_engine_schema() -> None:
    """Unchanged from every prior milestone extending an existing
    schema -- the `aurum_research` role's own schema-isolation boundary
    is untouched."""
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM decision_engine.decisions"))
    engine.dispose()


def test_decision_engine_role_cannot_read_research_tasks_table() -> None:
    """The reverse boundary: `decision_engine`'s own role must not gain
    access to the new `research_tasks` table either -- schema isolation
    is bidirectional and this milestone adds no new exception."""
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research.research_tasks"))
    engine.dispose()
