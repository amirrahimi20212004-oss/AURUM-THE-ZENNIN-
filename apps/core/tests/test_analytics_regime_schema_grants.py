"""T-SCHEMA: proves the *existing* `aurum_analytics` role is genuinely
insert-only against the four new regime tables too (docs/02 P-06/
P-10). No new role/schema this milestone -- mirrors
`test_analytics_lead_lag_schema_grants.py`. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_regime_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.regime_analyses "
                "(regime_analysis_id, analysis_id, regime_method, "
                "dataset_reference, created_at) "
                "VALUES (:id, 'an-1', 'market_state_classification', 'ref-a', :now)"
            ),
            {"id": regime_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT regime_method FROM analytics.regime_analyses "
                "WHERE regime_analysis_id = :id"
            ),
            {"id": regime_analysis_id},
        ).one()
        assert row.regime_method == "market_state_classification"
    engine.dispose()


def test_role_cannot_update_regime_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.regime_analyses "
                "(regime_analysis_id, analysis_id, regime_method, "
                "dataset_reference, created_at) "
                "VALUES (:id, 'an-1', 'market_state_classification', 'ref-a', :now)"
            ),
            {"id": regime_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.regime_analyses SET regime_method = "
                    "'trend_regime_detection' WHERE regime_analysis_id = :id"
                ),
                {"id": regime_analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_regime_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.regime_analyses"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_regime_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.regime_events "
                "(regime_analysis_id, kind, payload, recorded_at) "
                "VALUES (:id, 'REGIME_ANALYSIS_CREATED', '{}', :now)"
            ),
            {"id": regime_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.regime_events SET kind = 'other' "
                    "WHERE regime_analysis_id = :id"
                ),
                {"id": regime_analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_regime_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.regime_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_regime_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.regime_results "
                "(regime_result_id, regime_analysis_id, analysis_method, "
                "regime_classification, confidence, transition_detected, "
                "transition_strength, sample_size, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'ra-1', 'market_state_classification', 'trending', "
                "0.9, false, 0, 20, '1.0.0', 'exe-1', :now)"
            ),
            {"id": regime_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT regime_classification, transition_detected "
                "FROM analytics.regime_results WHERE regime_result_id = :id"
            ),
            {"id": regime_result_id},
        ).one()
        assert row.regime_classification == "trending"
        assert row.transition_detected is False
    engine.dispose()


def test_role_can_insert_regime_results_with_transition_detected_true() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.regime_results "
                "(regime_result_id, regime_analysis_id, analysis_method, "
                "regime_classification, confidence, transition_detected, "
                "transition_strength, sample_size, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'ra-1', 'market_state_classification', "
                "'range_bound', 0.4, true, 0.3, 20, '1.0.0', 'exe-1', :now)"
            ),
            {"id": regime_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT transition_detected, transition_strength "
                "FROM analytics.regime_results WHERE regime_result_id = :id"
            ),
            {"id": regime_result_id},
        ).one()
        assert row.transition_detected is True
        assert row.transition_strength == Decimal("0.3")
    engine.dispose()


def test_role_cannot_update_regime_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    regime_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.regime_results "
                "(regime_result_id, regime_analysis_id, analysis_method, "
                "regime_classification, confidence, transition_detected, "
                "transition_strength, sample_size, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'ra-1', 'market_state_classification', 'trending', "
                "0.9, false, 0, 20, '1.0.0', 'exe-1', :now)"
            ),
            {"id": regime_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.regime_results SET regime_classification = "
                    "'range_bound' WHERE regime_result_id = :id"
                ),
                {"id": regime_result_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_regime_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.regime_results"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_regime_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.regime_history "
                "(history_id, regime_analysis_id, previous_result_id, "
                "new_result_id, previous_regime_classification, "
                "new_regime_classification, previous_confidence, "
                "new_confidence, superseded_at) "
                "VALUES (:id, 'ra-1', 'res-1', 'res-2', 'trending', "
                "'range_bound', 0.9, 0.4, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT new_regime_classification, new_confidence "
                "FROM analytics.regime_history WHERE history_id = :id"
            ),
            {"id": history_id},
        ).one()
        assert row.new_regime_classification == "range_bound"
        assert row.new_confidence == Decimal("0.4")
    engine.dispose()


def test_role_cannot_update_regime_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.regime_history "
                "(history_id, regime_analysis_id, previous_result_id, "
                "new_result_id, previous_regime_classification, "
                "new_regime_classification, previous_confidence, "
                "new_confidence, superseded_at) "
                "VALUES (:id, 'ra-1', 'res-1', 'res-2', 'trending', "
                "'range_bound', 0.9, 0.4, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.regime_history "
                    "SET new_confidence = 0.9 WHERE history_id = :id"
                ),
                {"id": history_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_regime_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.regime_history"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_decision_engine_schema() -> None:
    """Unchanged from Milestone 39/40/41/42 -- the `aurum_analytics`
    role's own schema-isolation boundary is untouched by this
    milestone."""
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM decision_engine.decisions"))
    engine.dispose()


def test_other_roles_cannot_read_regime_tables() -> None:
    """The reverse boundary: `decision_engine`'s own role must not gain
    access to the new regime tables either -- schema isolation is
    bidirectional and this milestone adds no new exception."""
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM analytics.regime_analyses"))
    engine.dispose()
