"""T-SCHEMA: proves the `aurum_research_orchestrator` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_alpha_discovery_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_workflows() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    workflow_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_orchestrator.workflows "
                "(workflow_id, name, workflow_type, priority, notes, created_at) "
                "VALUES (:id, 'n', 'x', 1, NULL, :now)"
            ),
            {"id": workflow_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT workflow_type FROM research_orchestrator.workflows "
                "WHERE workflow_id = :id"
            ),
            {"id": workflow_id},
        ).one()
        assert row.workflow_type == "x"
    engine.dispose()


def test_role_cannot_update_workflows() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    workflow_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_orchestrator.workflows "
                "(workflow_id, name, workflow_type, priority, notes, created_at) "
                "VALUES (:id, 'n', 'x', 1, NULL, :now)"
            ),
            {"id": workflow_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research_orchestrator.workflows SET name = 'other' "
                    "WHERE workflow_id = :id"
                ),
                {"id": workflow_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_workflows() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research_orchestrator.workflows"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_workflow_events() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    workflow_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_orchestrator.workflow_events "
                "(workflow_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CREATED', '{}', :now)"
            ),
            {"id": workflow_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research_orchestrator.workflow_events SET kind = 'other' "
                    "WHERE workflow_id = :id"
                ),
                {"id": workflow_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_workflow_events() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research_orchestrator.workflow_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_workflow_steps() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    step_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_orchestrator.workflow_steps "
                "(step_id, workflow_id, step_name, step_order, source_module, "
                "created_at) "
                "VALUES (:id, 'wf-1', 's', 1, 'hypothesis_engine', :now)"
            ),
            {"id": step_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT step_name FROM research_orchestrator.workflow_steps "
                "WHERE step_id = :id"
            ),
            {"id": step_id},
        ).one()
        assert row.step_name == "s"
    engine.dispose()


def test_role_cannot_update_workflow_steps() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    step_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_orchestrator.workflow_steps "
                "(step_id, workflow_id, step_name, step_order, source_module, "
                "created_at) "
                "VALUES (:id, 'wf-1', 's', 1, 'hypothesis_engine', :now)"
            ),
            {"id": step_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research_orchestrator.workflow_steps SET step_name = 'other' "
                    "WHERE step_id = :id"
                ),
                {"id": step_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_workflow_steps() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research_orchestrator.workflow_steps"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_workflow_dependencies() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    dependency_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_orchestrator.workflow_dependencies "
                "(dependency_id, workflow_id, depends_on_step, required_status, "
                "created_at) "
                "VALUES (:id, 'wf-1', 'step-1', 'completed', :now)"
            ),
            {"id": dependency_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT required_status FROM research_orchestrator.workflow_dependencies "
                "WHERE dependency_id = :id"
            ),
            {"id": dependency_id},
        ).one()
        assert row.required_status == "completed"
    engine.dispose()


def test_role_cannot_update_workflow_dependencies() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    dependency_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_orchestrator.workflow_dependencies "
                "(dependency_id, workflow_id, depends_on_step, required_status, "
                "created_at) "
                "VALUES (:id, 'wf-1', 'step-1', 'completed', :now)"
            ),
            {"id": dependency_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research_orchestrator.workflow_dependencies "
                    "SET required_status = 'pending' WHERE dependency_id = :id"
                ),
                {"id": dependency_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_workflow_dependencies() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("DELETE FROM research_orchestrator.workflow_dependencies")
        )
        connection.commit()
    engine.dispose()


def test_role_cannot_read_hypothesis_engine_schema() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM hypothesis_engine.hypotheses"))
    engine.dispose()


def test_other_roles_cannot_read_research_orchestrator_schema() -> None:
    """The reverse boundary: `hypothesis_engine`'s own role must not
    gain access to `research_orchestrator`'s tables -- schema isolation
    is bidirectional."""
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research_orchestrator.workflows"))
    engine.dispose()
