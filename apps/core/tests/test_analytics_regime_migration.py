"""Migration `0045` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_analytics_lead_lag_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_regime_analyses_rejects_duplicate_regime_analysis_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.regime_analyses "
        "(regime_analysis_id, analysis_id, regime_method, dataset_reference, "
        "created_at) "
        "VALUES (:id, 'an-1', 'market_state_classification', 'ref-a', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": regime_analysis_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": regime_analysis_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_regime_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_analysis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.regime_events "
        "(regime_analysis_id, kind, payload, recorded_at) "
        "VALUES (:id, 'REGIME_ANALYSIS_CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": regime_analysis_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": regime_analysis_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_regime_results_rejects_duplicate_regime_result_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_result_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.regime_results "
        "(regime_result_id, regime_analysis_id, analysis_method, "
        "regime_classification, confidence, transition_detected, "
        "transition_strength, sample_size, analysis_version, "
        "execution_reference, created_at) "
        "VALUES (:id, 'ra-1', 'market_state_classification', 'trending', 0.9, "
        "false, 0, 20, '1.0.0', 'exe-1', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": regime_result_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": regime_result_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_regime_history_rejects_duplicate_history_id() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO analytics.regime_history "
        "(history_id, regime_analysis_id, previous_result_id, new_result_id, "
        "previous_regime_classification, new_regime_classification, "
        "previous_confidence, new_confidence, superseded_at) "
        "VALUES (:id, 'ra-1', 'res-1', 'res-2', 'trending', 'range_bound', 0.9, "
        "0.4, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": history_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_regime_results_accepts_transition_detected_true() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_result_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.regime_results "
                "(regime_result_id, regime_analysis_id, analysis_method, "
                "regime_classification, confidence, transition_detected, "
                "transition_strength, sample_size, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'ra-1', 'market_state_classification', "
                "'high_volatility', 1.0, true, 0.6, 20, '1.0.0', 'exe-1', :now)"
            ),
            {"id": regime_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
    engine.dispose()
