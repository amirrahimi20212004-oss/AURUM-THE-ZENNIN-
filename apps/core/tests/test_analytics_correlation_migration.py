"""Migration `0042` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_analytics_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_correlation_analyses_rejects_duplicate_correlation_analysis_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    correlation_analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.correlation_analyses "
        "(correlation_analysis_id, analysis_id, correlation_method, "
        "dataset_reference_a, dataset_reference_b, created_at) "
        "VALUES (:id, 'an-1', 'pearson', 'ref-a', 'ref-b', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"id": correlation_analysis_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": correlation_analysis_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_correlation_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    correlation_analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.correlation_events "
        "(correlation_analysis_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CORRELATION_ANALYSIS_CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": correlation_analysis_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": correlation_analysis_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_correlation_results_rejects_duplicate_correlation_result_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    correlation_result_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.correlation_results "
        "(correlation_result_id, correlation_analysis_id, correlation_method, "
        "correlation_coefficient, p_value, sample_size, "
        "confidence_interval_lower, confidence_interval_upper, "
        "confidence_level, analysis_version, execution_reference, created_at) "
        "VALUES (:id, 'ca-1', 'pearson', 0.5, 0.05, 10, 0.2, 0.8, 0.95, "
        "'1.0.0', 'exe-1', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"id": correlation_result_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": correlation_result_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_correlation_history_rejects_duplicate_history_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.correlation_history "
        "(history_id, correlation_analysis_id, previous_result_id, new_result_id, "
        "previous_coefficient, new_coefficient, superseded_at) "
        "VALUES (:id, 'ca-1', 'res-1', 'res-2', 0.5, 0.6, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()
