"""Migration `0041` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_decision_engine_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_analyses_rejects_duplicate_analysis_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.analyses "
        "(analysis_id, analysis_name, analysis_type, version, notes, created_at) "
        "VALUES (:id, 'n', 'x', '1.0.0', NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": analysis_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": analysis_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_analysis_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.analysis_events "
        "(analysis_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": analysis_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": analysis_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_analysis_executions_rejects_duplicate_execution_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    execution_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.analysis_executions "
        "(execution_id, analysis_id, execution_identifier, dataset_reference, "
        "started_at) "
        "VALUES (:id, 'an-1', 'run-1', 'dataset-ref-1', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": execution_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": execution_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_analysis_results_rejects_duplicate_result_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    result_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.analysis_results "
        "(result_id, execution_id, result_type, result_reference, created_at) "
        "VALUES (:id, 'exe-1', 'correlation_matrix', 'result-ref-1', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": result_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": result_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()
