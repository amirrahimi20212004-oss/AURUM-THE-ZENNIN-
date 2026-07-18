"""T-SCHEMA: proves the `aurum_analytics` role is genuinely insert-only
and schema-isolated at the database level (docs/02 P-06/P-10). Mirrors
`test_decision_engine_schema_grants.py`. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.analyses "
                "(analysis_id, analysis_name, analysis_type, version, notes, "
                "created_at) "
                "VALUES (:id, 'n', 'x', '1.0.0', NULL, :now)"
            ),
            {"id": analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT analysis_type FROM analytics.analyses "
                "WHERE analysis_id = :id"
            ),
            {"id": analysis_id},
        ).one()
        assert row.analysis_type == "x"
    engine.dispose()


def test_role_cannot_update_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.analyses "
                "(analysis_id, analysis_name, analysis_type, version, notes, "
                "created_at) "
                "VALUES (:id, 'n', 'x', '1.0.0', NULL, :now)"
            ),
            {"id": analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.analyses SET analysis_name = 'other' "
                    "WHERE analysis_id = :id"
                ),
                {"id": analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.analyses"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_analysis_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.analysis_events "
                "(analysis_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CREATED', '{}', :now)"
            ),
            {"id": analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.analysis_events SET kind = 'other' "
                    "WHERE analysis_id = :id"
                ),
                {"id": analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_analysis_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.analysis_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_analysis_executions() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    execution_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.analysis_executions "
                "(execution_id, analysis_id, execution_identifier, "
                "dataset_reference, started_at) "
                "VALUES (:id, 'an-1', 'run-1', 'dataset-ref-1', :now)"
            ),
            {"id": execution_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT execution_identifier FROM analytics.analysis_executions "
                "WHERE execution_id = :id"
            ),
            {"id": execution_id},
        ).one()
        assert row.execution_identifier == "run-1"
    engine.dispose()


def test_role_cannot_update_analysis_executions() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    execution_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.analysis_executions "
                "(execution_id, analysis_id, execution_identifier, "
                "dataset_reference, started_at) "
                "VALUES (:id, 'an-1', 'run-1', 'dataset-ref-1', :now)"
            ),
            {"id": execution_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.analysis_executions "
                    "SET execution_identifier = 'other' WHERE execution_id = :id"
                ),
                {"id": execution_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_analysis_executions() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.analysis_executions"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_analysis_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.analysis_results "
                "(result_id, execution_id, result_type, result_reference, "
                "created_at) "
                "VALUES (:id, 'exe-1', 'correlation_matrix', 'result-ref-1', :now)"
            ),
            {"id": result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT result_type FROM analytics.analysis_results "
                "WHERE result_id = :id"
            ),
            {"id": result_id},
        ).one()
        assert row.result_type == "correlation_matrix"
    engine.dispose()


def test_role_cannot_update_analysis_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.analysis_results "
                "(result_id, execution_id, result_type, result_reference, "
                "created_at) "
                "VALUES (:id, 'exe-1', 'correlation_matrix', 'result-ref-1', :now)"
            ),
            {"id": result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.analysis_results "
                    "SET result_type = 'other' WHERE result_id = :id"
                ),
                {"id": result_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_analysis_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.analysis_results"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_decision_engine_schema() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM decision_engine.decisions"))
    engine.dispose()


def test_other_roles_cannot_read_analytics_schema() -> None:
    """The reverse boundary: `decision_engine`'s own role must not gain
    access to `analytics`'s tables -- schema isolation is
    bidirectional."""
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM analytics.analyses"))
    engine.dispose()
