"""T-SCHEMA: proves the *existing* `aurum_analytics` role is genuinely
insert-only against the four new correlation tables too (docs/02 P-06/
P-10). No new role/schema this milestone -- mirrors
`test_analytics_schema_grants.py`. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_correlation_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    correlation_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.correlation_analyses "
                "(correlation_analysis_id, analysis_id, correlation_method, "
                "dataset_reference_a, dataset_reference_b, created_at) "
                "VALUES (:id, 'an-1', 'pearson', 'ref-a', 'ref-b', :now)"
            ),
            {"id": correlation_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT correlation_method FROM analytics.correlation_analyses "
                "WHERE correlation_analysis_id = :id"
            ),
            {"id": correlation_analysis_id},
        ).one()
        assert row.correlation_method == "pearson"
    engine.dispose()


def test_role_cannot_update_correlation_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    correlation_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.correlation_analyses "
                "(correlation_analysis_id, analysis_id, correlation_method, "
                "dataset_reference_a, dataset_reference_b, created_at) "
                "VALUES (:id, 'an-1', 'pearson', 'ref-a', 'ref-b', :now)"
            ),
            {"id": correlation_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.correlation_analyses SET correlation_method = 'spearman' "
                    "WHERE correlation_analysis_id = :id"
                ),
                {"id": correlation_analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_correlation_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.correlation_analyses"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_correlation_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    correlation_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.correlation_events "
                "(correlation_analysis_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CORRELATION_ANALYSIS_CREATED', '{}', :now)"
            ),
            {"id": correlation_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.correlation_events SET kind = 'other' "
                    "WHERE correlation_analysis_id = :id"
                ),
                {"id": correlation_analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_correlation_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.correlation_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_correlation_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    correlation_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.correlation_results "
                "(correlation_result_id, correlation_analysis_id, correlation_method, "
                "correlation_coefficient, p_value, sample_size, "
                "confidence_interval_lower, confidence_interval_upper, "
                "confidence_level, analysis_version, execution_reference, created_at) "
                "VALUES (:id, 'ca-1', 'pearson', 0.5, 0.05, 10, 0.2, 0.8, 0.95, "
                "'1.0.0', 'exe-1', :now)"
            ),
            {"id": correlation_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT correlation_method FROM analytics.correlation_results "
                "WHERE correlation_result_id = :id"
            ),
            {"id": correlation_result_id},
        ).one()
        assert row.correlation_method == "pearson"
    engine.dispose()


def test_role_cannot_update_correlation_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    correlation_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.correlation_results "
                "(correlation_result_id, correlation_analysis_id, correlation_method, "
                "correlation_coefficient, p_value, sample_size, "
                "confidence_interval_lower, confidence_interval_upper, "
                "confidence_level, analysis_version, execution_reference, created_at) "
                "VALUES (:id, 'ca-1', 'pearson', 0.5, 0.05, 10, 0.2, 0.8, 0.95, "
                "'1.0.0', 'exe-1', :now)"
            ),
            {"id": correlation_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.correlation_results "
                    "SET correlation_method = 'spearman' WHERE correlation_result_id = :id"
                ),
                {"id": correlation_result_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_correlation_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.correlation_results"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_correlation_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.correlation_history "
                "(history_id, correlation_analysis_id, previous_result_id, "
                "new_result_id, previous_coefficient, new_coefficient, superseded_at) "
                "VALUES (:id, 'ca-1', 'res-1', 'res-2', 0.5, 0.6, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT new_coefficient FROM analytics.correlation_history "
                "WHERE history_id = :id"
            ),
            {"id": history_id},
        ).one()
        assert row.new_coefficient == Decimal("0.6")
    engine.dispose()


def test_role_cannot_update_correlation_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.correlation_history "
                "(history_id, correlation_analysis_id, previous_result_id, "
                "new_result_id, previous_coefficient, new_coefficient, superseded_at) "
                "VALUES (:id, 'ca-1', 'res-1', 'res-2', 0.5, 0.6, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.correlation_history "
                    "SET new_coefficient = 0.9 WHERE history_id = :id"
                ),
                {"id": history_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_correlation_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.correlation_history"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_decision_engine_schema() -> None:
    """Unchanged from Milestone 39 -- the `aurum_analytics` role's own
    schema-isolation boundary is untouched by this milestone."""
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM decision_engine.decisions"))
    engine.dispose()


def test_other_roles_cannot_read_correlation_tables() -> None:
    """The reverse boundary: `decision_engine`'s own role must not gain
    access to the new correlation tables either -- schema isolation is
    bidirectional and this milestone adds no new exception."""
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM analytics.correlation_analyses"))
    engine.dispose()
