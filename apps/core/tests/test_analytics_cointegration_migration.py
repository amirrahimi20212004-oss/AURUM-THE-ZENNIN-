"""Migration `0043` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_analytics_correlation_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_cointegration_analyses_rejects_duplicate_cointegration_analysis_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.cointegration_analyses "
        "(cointegration_analysis_id, analysis_id, cointegration_method, "
        "dataset_reference_a, dataset_reference_b, created_at) "
        "VALUES (:id, 'an-1', 'engle_granger', 'ref-a', 'ref-b', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"id": cointegration_analysis_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": cointegration_analysis_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_cointegration_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.cointegration_events "
        "(cointegration_analysis_id, kind, payload, recorded_at) "
        "VALUES (:id, 'COINTEGRATION_ANALYSIS_CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": cointegration_analysis_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": cointegration_analysis_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_cointegration_results_rejects_duplicate_cointegration_result_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_result_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.cointegration_results "
        "(cointegration_result_id, cointegration_analysis_id, test_method, "
        "test_statistic, p_value, critical_value_1pct, critical_value_5pct, "
        "critical_value_10pct, cointegration_detected, confidence_interval_lower, "
        "confidence_interval_upper, confidence_level, sample_size, "
        "analysis_version, execution_reference, created_at) "
        "VALUES (:id, 'ca-1', 'engle_granger', -5.0, 0.01, -3.5, -3.0, -2.7, true, "
        "0.6, 0.9, 0.95, 20, '1.0.0', 'exe-1', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"id": cointegration_result_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": cointegration_result_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_cointegration_history_rejects_duplicate_history_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.cointegration_history "
        "(history_id, cointegration_analysis_id, previous_result_id, new_result_id, "
        "previous_test_statistic, new_test_statistic, "
        "previous_cointegration_detected, new_cointegration_detected, "
        "superseded_at) "
        "VALUES (:id, 'ca-1', 'res-1', 'res-2', -5.0, -6.0, true, false, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_cointegration_analyses_accepts_null_dataset_reference_b() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    cointegration_analysis_id = f"migration-test-{uuid4().hex[:12]}"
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
    engine.dispose()
