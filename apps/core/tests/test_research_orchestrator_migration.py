"""Migration `0038` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_alpha_discovery_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_workflows_rejects_duplicate_workflow_id() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    workflow_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research_orchestrator.workflows "
        "(workflow_id, name, workflow_type, priority, notes, created_at) "
        "VALUES (:id, 'n', 'x', 1, NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": workflow_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": workflow_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_workflow_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    workflow_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research_orchestrator.workflow_events "
        "(workflow_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": workflow_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": workflow_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_workflow_steps_rejects_duplicate_step_id() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    step_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research_orchestrator.workflow_steps "
        "(step_id, workflow_id, step_name, step_order, source_module, created_at) "
        "VALUES (:id, 'wf-1', 's', 1, 'hypothesis_engine', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": step_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": step_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_workflow_dependencies_rejects_duplicate_dependency_id() -> None:
    engine = create_engine(get_settings().research_orchestrator_database_url)
    dependency_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research_orchestrator.workflow_dependencies "
        "(dependency_id, workflow_id, depends_on_step, required_status, created_at) "
        "VALUES (:id, 'wf-1', 'step-1', 'completed', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": dependency_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": dependency_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()
