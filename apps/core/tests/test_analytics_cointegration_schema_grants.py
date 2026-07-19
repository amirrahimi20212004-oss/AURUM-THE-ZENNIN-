"""T-SCHEMA: proves the *existing* `aurum_analytics` role is genuinely
insert-only against the four new cointegration tables too (docs/02 P-06/
P-10). No new role/schema this milestone -- mirrors
`test_analytics_correlation_schema_grants.py`. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_cointegration_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.cointegration_analyses "
                "(cointegration_analysis_id, analysis_id, cointegration_method, "
                "dataset_reference_a, dataset_reference_b, created_at) "
                "VALUES (:id, 'an-1', 'engle_granger', 'ref-a', 'ref-b', :now)"
            ),
            {"id": cointegration_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT cointegration_method FROM analytics.cointegration_analyses "
                "WHERE cointegration_analysis_id = :id"
            ),
            {"id": cointegration_analysis_id},
        ).one()
        assert row.cointegration_method == "engle_granger"
    engine.dispose()


def test_role_can_insert_cointegration_analyses_with_null_dataset_reference_b() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.cointegration_analyses "
                "(cointegration_analysis_id, analysis_id, cointegration_method, "
                "dataset_reference_a, dataset_reference_b, created_at) "
                "VALUES (:id, 'an-1', 'residual_stationarity', 'ref-a', NULL, :now)"
            ),
            {"id": cointegration_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT dataset_reference_b FROM analytics.cointegration_analyses "
                "WHERE cointegration_analysis_id = :id"
            ),
            {"id": cointegration_analysis_id},
        ).one()
        assert row.dataset_reference_b is None
    engine.dispose()


def test_role_cannot_update_cointegration_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.cointegration_analyses "
                "(cointegration_analysis_id, analysis_id, cointegration_method, "
                "dataset_reference_a, dataset_reference_b, created_at) "
                "VALUES (:id, 'an-1', 'engle_granger', 'ref-a', 'ref-b', :now)"
            ),
            {"id": cointegration_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.cointegration_analyses "
                    "SET cointegration_method = 'residual_stationarity' "
                    "WHERE cointegration_analysis_id = :id"
                ),
                {"id": cointegration_analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_cointegration_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.cointegration_analyses"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_cointegration_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.cointegration_events "
                "(cointegration_analysis_id, kind, payload, recorded_at) "
                "VALUES (:id, 'COINTEGRATION_ANALYSIS_CREATED', '{}', :now)"
            ),
            {"id": cointegration_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.cointegration_events SET kind = 'other' "
                    "WHERE cointegration_analysis_id = :id"
                ),
                {"id": cointegration_analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_cointegration_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.cointegration_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_cointegration_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.cointegration_results "
                "(cointegration_result_id, cointegration_analysis_id, test_method, "
                "test_statistic, p_value, critical_value_1pct, critical_value_5pct, "
                "critical_value_10pct, cointegration_detected, "
                "confidence_interval_lower, confidence_interval_upper, "
                "confidence_level, sample_size, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'ca-1', 'engle_granger', -5.0, 0.01, -3.5, -3.0, -2.7, "
                "true, 0.6, 0.9, 0.95, 20, '1.0.0', 'exe-1', :now)"
            ),
            {"id": cointegration_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT test_method, cointegration_detected "
                "FROM analytics.cointegration_results "
                "WHERE cointegration_result_id = :id"
            ),
            {"id": cointegration_result_id},
        ).one()
        assert row.test_method == "engle_granger"
        assert row.cointegration_detected is True
    engine.dispose()


def test_role_can_insert_cointegration_results_with_null_confidence_interval() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.cointegration_results "
                "(cointegration_result_id, cointegration_analysis_id, test_method, "
                "test_statistic, p_value, critical_value_1pct, critical_value_5pct, "
                "critical_value_10pct, cointegration_detected, "
                "confidence_interval_lower, confidence_interval_upper, "
                "confidence_level, sample_size, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'ca-1', 'residual_stationarity', -4.0, 0.02, -3.5, "
                "-3.0, -2.7, false, NULL, NULL, NULL, 20, '1.0.0', 'exe-1', :now)"
            ),
            {"id": cointegration_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT confidence_interval_lower, confidence_interval_upper, "
                "confidence_level FROM analytics.cointegration_results "
                "WHERE cointegration_result_id = :id"
            ),
            {"id": cointegration_result_id},
        ).one()
        assert row.confidence_interval_lower is None
        assert row.confidence_interval_upper is None
        assert row.confidence_level is None
    engine.dispose()


def test_role_cannot_update_cointegration_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.cointegration_results "
                "(cointegration_result_id, cointegration_analysis_id, test_method, "
                "test_statistic, p_value, critical_value_1pct, critical_value_5pct, "
                "critical_value_10pct, cointegration_detected, "
                "confidence_interval_lower, confidence_interval_upper, "
                "confidence_level, sample_size, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'ca-1', 'engle_granger', -5.0, 0.01, -3.5, -3.0, -2.7, "
                "true, 0.6, 0.9, 0.95, 20, '1.0.0', 'exe-1', :now)"
            ),
            {"id": cointegration_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.cointegration_results "
                    "SET test_method = 'residual_stationarity' "
                    "WHERE cointegration_result_id = :id"
                ),
                {"id": cointegration_result_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_cointegration_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.cointegration_results"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_cointegration_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.cointegration_history "
                "(history_id, cointegration_analysis_id, previous_result_id, "
                "new_result_id, previous_test_statistic, new_test_statistic, "
                "previous_cointegration_detected, new_cointegration_detected, "
                "superseded_at) "
                "VALUES (:id, 'ca-1', 'res-1', 'res-2', -5.0, -6.0, true, false, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT new_test_statistic, new_cointegration_detected "
                "FROM analytics.cointegration_history WHERE history_id = :id"
            ),
            {"id": history_id},
        ).one()
        assert row.new_test_statistic == Decimal("-6.0")
        assert row.new_cointegration_detected is False
    engine.dispose()


def test_role_cannot_update_cointegration_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.cointegration_history "
                "(history_id, cointegration_analysis_id, previous_result_id, "
                "new_result_id, previous_test_statistic, new_test_statistic, "
                "previous_cointegration_detected, new_cointegration_detected, "
                "superseded_at) "
                "VALUES (:id, 'ca-1', 'res-1', 'res-2', -5.0, -6.0, true, false, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.cointegration_history "
                    "SET new_test_statistic = -9.0 WHERE history_id = :id"
                ),
                {"id": history_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_cointegration_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.cointegration_history"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_decision_engine_schema() -> None:
    """Unchanged from Milestone 39/40 -- the `aurum_analytics` role's own
    schema-isolation boundary is untouched by this milestone."""
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM decision_engine.decisions"))
    engine.dispose()


def test_other_roles_cannot_read_cointegration_tables() -> None:
    """The reverse boundary: `decision_engine`'s own role must not gain
    access to the new cointegration tables either -- schema isolation is
    bidirectional and this milestone adds no new exception."""
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM analytics.cointegration_analyses"))
    engine.dispose()
