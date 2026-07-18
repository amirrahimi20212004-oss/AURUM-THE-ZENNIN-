"""T-SCHEMA: proves the `aurum_market_universe` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_behavioural_finance_schema_grants.py`. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_markets() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    market_id = f"grant-test-{uuid4().hex[:12]}"
    symbol = f"GT{uuid4().hex[:10].upper()}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO market_universe.markets "
                "(market_id, symbol, name, asset_class, exchange, currency, "
                "country, sector, industry, created_at) "
                "VALUES (:id, :symbol, 'n', 'fx', 'FOREX', 'USD', 'Global', "
                "NULL, NULL, :now)"
            ),
            {"id": market_id, "symbol": symbol, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text("SELECT symbol FROM market_universe.markets WHERE market_id = :id"),
            {"id": market_id},
        ).one()
        assert row.symbol == symbol
    engine.dispose()


def test_role_cannot_update_markets() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    market_id = f"grant-test-{uuid4().hex[:12]}"
    symbol = f"GT{uuid4().hex[:10].upper()}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO market_universe.markets "
                "(market_id, symbol, name, asset_class, exchange, currency, "
                "country, sector, industry, created_at) "
                "VALUES (:id, :symbol, 'n', 'fx', 'FOREX', 'USD', 'Global', "
                "NULL, NULL, :now)"
            ),
            {"id": market_id, "symbol": symbol, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE market_universe.markets SET name = 'other' "
                    "WHERE market_id = :id"
                ),
                {"id": market_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_markets() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM market_universe.markets"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_market_events() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    market_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO market_universe.market_events "
                "(market_id, kind, payload, recorded_at) "
                "VALUES (:id, 'REGISTERED', '{}', :now)"
            ),
            {"id": market_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE market_universe.market_events SET kind = 'other' "
                    "WHERE market_id = :id"
                ),
                {"id": market_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_market_events() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM market_universe.market_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_relationships() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    relationship_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO market_universe.relationships "
                "(relationship_id, market_a_id, market_b_id, relationship_type, "
                "discovered_at, notes) "
                "VALUES (:id, 'mkt-a', 'mkt-b', 'correlation', :now, NULL)"
            ),
            {"id": relationship_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT relationship_type FROM market_universe.relationships "
                "WHERE relationship_id = :id"
            ),
            {"id": relationship_id},
        ).one()
        assert row.relationship_type == "correlation"
    engine.dispose()


def test_role_cannot_update_relationships() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    relationship_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO market_universe.relationships "
                "(relationship_id, market_a_id, market_b_id, relationship_type, "
                "discovered_at, notes) "
                "VALUES (:id, 'mkt-a', 'mkt-b', 'correlation', :now, NULL)"
            ),
            {"id": relationship_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE market_universe.relationships SET relationship_type = 'other' "
                    "WHERE relationship_id = :id"
                ),
                {"id": relationship_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_relationships() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM market_universe.relationships"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_relationship_events() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    relationship_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO market_universe.relationship_events "
                "(relationship_id, kind, payload, recorded_at) "
                "VALUES (:id, 'DISCOVERED', '{}', :now)"
            ),
            {"id": relationship_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE market_universe.relationship_events SET kind = 'other' "
                    "WHERE relationship_id = :id"
                ),
                {"id": relationship_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_relationship_events() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM market_universe.relationship_events"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_hypothesis_engine_schema() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM hypothesis_engine.hypotheses"))
    engine.dispose()


def test_other_roles_cannot_read_market_universe_schema() -> None:
    """The reverse boundary: `hypothesis_engine`'s own role must not
    gain access to `market_universe`'s tables -- schema isolation is
    bidirectional."""
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM market_universe.markets"))
    engine.dispose()
