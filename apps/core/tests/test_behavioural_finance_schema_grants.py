"""T-SCHEMA: proves the `aurum_behavioural_finance` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_monte_carlo_scenario_engine_schema_grants.py`.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_observations() -> None:
    engine = create_engine(get_settings().behavioural_finance_database_url)
    observation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO behavioural_finance.observations "
                "(observation_id, observation_type, description, related_assets, "
                "market_regime, related_relationships, related_hypotheses, "
                "observed_at, notes) "
                "VALUES (:id, 'panic_selling', 'd', '[]', NULL, '[]', '[]', :now, NULL)"
            ),
            {"id": observation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT observation_type FROM behavioural_finance.observations "
                "WHERE observation_id = :id"
            ),
            {"id": observation_id},
        ).one()
        assert row.observation_type == "panic_selling"
    engine.dispose()


def test_role_cannot_update_observations() -> None:
    engine = create_engine(get_settings().behavioural_finance_database_url)
    observation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO behavioural_finance.observations "
                "(observation_id, observation_type, description, related_assets, "
                "market_regime, related_relationships, related_hypotheses, "
                "observed_at, notes) "
                "VALUES (:id, 'panic_selling', 'd', '[]', NULL, '[]', '[]', :now, NULL)"
            ),
            {"id": observation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE behavioural_finance.observations SET observation_type = 'other' "
                    "WHERE observation_id = :id"
                ),
                {"id": observation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_observations() -> None:
    engine = create_engine(get_settings().behavioural_finance_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM behavioural_finance.observations"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_observation_events() -> None:
    engine = create_engine(get_settings().behavioural_finance_database_url)
    observation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO behavioural_finance.observation_events "
                "(observation_id, kind, payload, recorded_at) "
                "VALUES (:id, 'OBSERVED', '{}', :now)"
            ),
            {"id": observation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE behavioural_finance.observation_events SET kind = 'other' "
                    "WHERE observation_id = :id"
                ),
                {"id": observation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_observation_events() -> None:
    engine = create_engine(get_settings().behavioural_finance_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM behavioural_finance.observation_events"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_hypothesis_engine_schema() -> None:
    engine = create_engine(get_settings().behavioural_finance_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM hypothesis_engine.hypotheses"))
    engine.dispose()


def test_other_roles_cannot_read_behavioural_finance_schema() -> None:
    """The reverse boundary: `hypothesis_engine`'s own role must not
    gain access to `behavioural_finance`'s tables -- schema isolation
    is bidirectional."""
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM behavioural_finance.observations"))
    engine.dispose()
