"""T-SCHEMA: proves the *existing* `aurum_analytics` role is genuinely
insert-only against the four new lead/lag tables too (docs/02 P-06/
P-10). No new role/schema this milestone -- mirrors
`test_analytics_cointegration_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_lead_lag_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.lead_lag_analyses "
                "(lead_lag_analysis_id, analysis_id, lead_lag_method, "
                "dataset_reference_a, dataset_reference_b, created_at) "
                "VALUES (:id, 'an-1', 'cross_correlation', 'ref-a', 'ref-b', :now)"
            ),
            {"id": lead_lag_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT lead_lag_method FROM analytics.lead_lag_analyses "
                "WHERE lead_lag_analysis_id = :id"
            ),
            {"id": lead_lag_analysis_id},
        ).one()
        assert row.lead_lag_method == "cross_correlation"
    engine.dispose()


def test_role_cannot_update_lead_lag_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.lead_lag_analyses "
                "(lead_lag_analysis_id, analysis_id, lead_lag_method, "
                "dataset_reference_a, dataset_reference_b, created_at) "
                "VALUES (:id, 'an-1', 'cross_correlation', 'ref-a', 'ref-b', :now)"
            ),
            {"id": lead_lag_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.lead_lag_analyses SET lead_lag_method = "
                    "'lag_sweep' WHERE lead_lag_analysis_id = :id"
                ),
                {"id": lead_lag_analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_lead_lag_analyses() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.lead_lag_analyses"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_lead_lag_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_analysis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.lead_lag_events "
                "(lead_lag_analysis_id, kind, payload, recorded_at) "
                "VALUES (:id, 'LEAD_LAG_ANALYSIS_CREATED', '{}', :now)"
            ),
            {"id": lead_lag_analysis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.lead_lag_events SET kind = 'other' "
                    "WHERE lead_lag_analysis_id = :id"
                ),
                {"id": lead_lag_analysis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_lead_lag_events() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.lead_lag_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_lead_lag_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.lead_lag_results "
                "(lead_lag_result_id, lead_lag_analysis_id, analysis_method, "
                "lead_asset, lag_asset, best_lag, correlation_at_best_lag, "
                "p_value, sample_size, confidence_interval_lower, "
                "confidence_interval_upper, confidence_level, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'll-1', 'cross_correlation', 'ref-a', 'ref-b', 3, "
                "0.9, 0.01, 20, 0.6, 0.95, 0.95, '1.0.0', 'exe-1', :now)"
            ),
            {"id": lead_lag_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT analysis_method, best_lag FROM analytics.lead_lag_results "
                "WHERE lead_lag_result_id = :id"
            ),
            {"id": lead_lag_result_id},
        ).one()
        assert row.analysis_method == "cross_correlation"
        assert row.best_lag == 3
    engine.dispose()


def test_role_can_insert_lead_lag_results_with_negative_best_lag() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.lead_lag_results "
                "(lead_lag_result_id, lead_lag_analysis_id, analysis_method, "
                "lead_asset, lag_asset, best_lag, correlation_at_best_lag, "
                "p_value, sample_size, confidence_interval_lower, "
                "confidence_interval_upper, confidence_level, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'll-1', 'cross_correlation', 'ref-b', 'ref-a', -4, "
                "0.7, 0.02, 20, 0.5, 0.9, 0.95, '1.0.0', 'exe-1', :now)"
            ),
            {"id": lead_lag_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT best_lag FROM analytics.lead_lag_results "
                "WHERE lead_lag_result_id = :id"
            ),
            {"id": lead_lag_result_id},
        ).one()
        assert row.best_lag == -4
    engine.dispose()


def test_role_cannot_update_lead_lag_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    lead_lag_result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.lead_lag_results "
                "(lead_lag_result_id, lead_lag_analysis_id, analysis_method, "
                "lead_asset, lag_asset, best_lag, correlation_at_best_lag, "
                "p_value, sample_size, confidence_interval_lower, "
                "confidence_interval_upper, confidence_level, analysis_version, "
                "execution_reference, created_at) "
                "VALUES (:id, 'll-1', 'cross_correlation', 'ref-a', 'ref-b', 3, "
                "0.9, 0.01, 20, 0.6, 0.95, 0.95, '1.0.0', 'exe-1', :now)"
            ),
            {"id": lead_lag_result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.lead_lag_results SET analysis_method = "
                    "'lag_sweep' WHERE lead_lag_result_id = :id"
                ),
                {"id": lead_lag_result_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_lead_lag_results() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.lead_lag_results"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_lead_lag_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.lead_lag_history "
                "(history_id, lead_lag_analysis_id, previous_result_id, "
                "new_result_id, previous_best_lag, new_best_lag, "
                "previous_correlation_at_best_lag, new_correlation_at_best_lag, "
                "superseded_at) "
                "VALUES (:id, 'll-1', 'res-1', 'res-2', 3, 4, 0.5, 0.6, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT new_best_lag, new_correlation_at_best_lag "
                "FROM analytics.lead_lag_history WHERE history_id = :id"
            ),
            {"id": history_id},
        ).one()
        assert row.new_best_lag == 4
        assert row.new_correlation_at_best_lag == Decimal("0.6")
    engine.dispose()


def test_role_cannot_update_lead_lag_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    history_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO analytics.lead_lag_history "
                "(history_id, lead_lag_analysis_id, previous_result_id, "
                "new_result_id, previous_best_lag, new_best_lag, "
                "previous_correlation_at_best_lag, new_correlation_at_best_lag, "
                "superseded_at) "
                "VALUES (:id, 'll-1', 'res-1', 'res-2', 3, 4, 0.5, 0.6, :now)"
            ),
            {"id": history_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE analytics.lead_lag_history "
                    "SET new_best_lag = 9 WHERE history_id = :id"
                ),
                {"id": history_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_lead_lag_history() -> None:
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM analytics.lead_lag_history"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_decision_engine_schema() -> None:
    """Unchanged from Milestone 39/40/41 -- the `aurum_analytics` role's
    own schema-isolation boundary is untouched by this milestone."""
    engine = create_engine(get_settings().analytics_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM decision_engine.decisions"))
    engine.dispose()


def test_other_roles_cannot_read_lead_lag_tables() -> None:
    """The reverse boundary: `decision_engine`'s own role must not gain
    access to the new lead/lag tables either -- schema isolation is
    bidirectional and this milestone adds no new exception."""
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM analytics.lead_lag_analyses"))
    engine.dispose()
