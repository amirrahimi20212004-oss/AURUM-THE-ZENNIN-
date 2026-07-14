"""T-SCHEMA: proves the `aurum_edge` role is genuinely insert-only and
schema-isolated at the database level (docs/02 P-06/P-10). Mirrors
`test_challenger_schema_grants.py` exactly. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings

_INSERT = text(
    "INSERT INTO edge.edge_observations "
    "(observation_id, source_reference, recorded_at, strategy_id, setup_type, "
    "direction, session, entry_time, day_of_week, time_of_day_seconds, outcome) "
    "VALUES (:observation_id, 'src', :now, 'strat', 'setup', 'long', 'london', "
    ":now, 1, 0, 'unresolved')"
)


def test_edge_role_can_insert_and_select_observations() -> None:
    engine = create_engine(get_settings().edge_database_url)
    observation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            _INSERT, {"observation_id": observation_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT strategy_id FROM edge.edge_observations "
                "WHERE observation_id = :observation_id"
            ),
            {"observation_id": observation_id},
        ).one()
        assert row.strategy_id == "strat"
    engine.dispose()


def test_edge_role_cannot_update_observations() -> None:
    engine = create_engine(get_settings().edge_database_url)
    observation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            _INSERT, {"observation_id": observation_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE edge.edge_observations SET strategy_id = 'tampered' "
                    "WHERE observation_id = :observation_id"
                ),
                {"observation_id": observation_id},
            )
            connection.commit()
    engine.dispose()


def test_edge_role_cannot_delete_observations() -> None:
    engine = create_engine(get_settings().edge_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM edge.edge_observations"))
        connection.commit()
    engine.dispose()


def test_edge_role_cannot_read_research_schema() -> None:
    engine = create_engine(get_settings().edge_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research.experiments"))
    engine.dispose()


def test_edge_role_cannot_read_risk_schema() -> None:
    engine = create_engine(get_settings().edge_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM risk.risk_decisions"))
    engine.dispose()


def test_other_roles_cannot_read_edge_schema() -> None:
    """The reverse boundary: `research`'s own role must not gain access
    to `edge`'s tables — schema isolation is bidirectional."""
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM edge.edge_observations"))
    engine.dispose()
