"""T-SCHEMA: proves the `aurum_portfolio` role is genuinely insert-only
and schema-isolated at the database level (docs/02 P-06/P-10). Mirrors
`test_discovery_schema_grants.py` exactly. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_portfolio_role_can_insert_and_select_portfolio_events() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    subject_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.portfolio_events "
                "(subject_id, kind, payload, recorded_at) "
                "VALUES (:subject_id, 'HEALTH_REPORT', '{}', :now)"
            ),
            {"subject_id": subject_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM portfolio.portfolio_events WHERE subject_id = :subject_id"
            ),
            {"subject_id": subject_id},
        ).one()
        assert row.kind == "HEALTH_REPORT"
    engine.dispose()


def test_portfolio_role_cannot_update_portfolio_events() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    subject_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.portfolio_events "
                "(subject_id, kind, payload, recorded_at) "
                "VALUES (:subject_id, 'HEALTH_REPORT', '{}', :now)"
            ),
            {"subject_id": subject_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.portfolio_events SET kind = 'other' "
                    "WHERE subject_id = :subject_id"
                ),
                {"subject_id": subject_id},
            )
            connection.commit()
    engine.dispose()


def test_portfolio_role_cannot_delete_portfolio_events() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.portfolio_events"))
        connection.commit()
    engine.dispose()


def test_portfolio_role_cannot_update_portfolio_registrations() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    strategy_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO portfolio.portfolio_registrations "
                "(strategy_id, registered_at, instrument, asset_class, registered_by) "
                "VALUES (:strategy_id, :now, 'XAU/USD', 'metals', 'test-suite')"
            ),
            {"strategy_id": strategy_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE portfolio.portfolio_registrations SET instrument = 'other' "
                    "WHERE strategy_id = :strategy_id"
                ),
                {"strategy_id": strategy_id},
            )
            connection.commit()
    engine.dispose()


def test_portfolio_role_cannot_delete_portfolio_registrations() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM portfolio.portfolio_registrations"))
        connection.commit()
    engine.dispose()


def test_portfolio_role_cannot_read_risk_schema() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM risk.risk_decisions"))
    engine.dispose()


def test_portfolio_role_cannot_read_edge_schema() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM edge.edge_observations"))
    engine.dispose()


def test_other_roles_cannot_read_portfolio_schema() -> None:
    """The reverse boundary: `risk`'s own role must not gain access to
    `portfolio`'s tables -- schema isolation is bidirectional."""
    engine = create_engine(get_settings().risk_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM portfolio.portfolio_events"))
    engine.dispose()
