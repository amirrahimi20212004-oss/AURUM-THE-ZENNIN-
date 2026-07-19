"""Migration `0044` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_analytics_cointegration_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_lead_lag_analyses_rejects_duplicate_lead_lag_analysis_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.lead_lag_analyses "
        "(lead_lag_analysis_id, analysis_id, lead_lag_method, "
        "dataset_reference_a, dataset_reference_b, created_at) "
        "VALUES (:id, 'an-1', 'cross_correlation', 'ref-a', 'ref-b', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"id": lead_lag_analysis_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": lead_lag_analysis_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_lead_lag_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.lead_lag_events "
        "(lead_lag_analysis_id, kind, payload, recorded_at) "
        "VALUES (:id, 'LEAD_LAG_ANALYSIS_CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": lead_lag_analysis_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": lead_lag_analysis_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_lead_lag_results_rejects_duplicate_lead_lag_result_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_result_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.lead_lag_results "
        "(lead_lag_result_id, lead_lag_analysis_id, analysis_method, "
        "lead_asset, lag_asset, best_lag, correlation_at_best_lag, p_value, "
        "sample_size, confidence_interval_lower, confidence_interval_upper, "
        "confidence_level, analysis_version, execution_reference, created_at) "
        "VALUES (:id, 'll-1', 'cross_correlation', 'ref-a', 'ref-b', 3, 0.9, "
        "0.01, 20, 0.6, 0.95, 0.95, '1.0.0', 'exe-1', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": lead_lag_result_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": lead_lag_result_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_lead_lag_history_rejects_duplicate_history_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.lead_lag_history "
        "(history_id, lead_lag_analysis_id, previous_result_id, new_result_id, "
        "previous_best_lag, new_best_lag, previous_correlation_at_best_lag, "
        "new_correlation_at_best_lag, superseded_at) "
        "VALUES (:id, 'll-1', 'res-1', 'res-2', 3, 4, 0.5, 0.6, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_lead_lag_results_accepts_negative_best_lag() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_result_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.lead_lag_results "
                "(lead_lag_result_id, lead_lag_analysis_id, analysis_method, "
                "lead_asset, lag_asset, best_lag, correlation_at_best_lag, "
                "p_value, sample_size, confidence_interval_lower, "
                "confidence_interval_upper, confidence_level, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'll-1', 'cross_correlation', 'ref-b', 'ref-a', -7, "
                "0.8, 0.03, 20, 0.4, 0.9, 0.95, '1.0.0', 'exe-1', :now)"
            ),
            {"id": lead_lag_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
    engine.dispose()
