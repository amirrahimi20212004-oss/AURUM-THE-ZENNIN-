"""Migration `0034` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_behavioural_finance_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_markets_rejects_duplicate_market_id() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    market_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO market_universe.markets "
        "(market_id, symbol, name, asset_class, exchange, currency, country, "
        "sector, industry, created_at) "
        "VALUES (:id, :symbol, 'n', 'fx', 'FOREX', 'USD', 'Global', NULL, NULL, :now)"
    )
    symbol = f"MIG{uuid4().hex[:10].upper()}"
    with engine.connect() as connection:
        connection.execute(
            insert, {"id": market_id, "symbol": symbol, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": market_id,
                    "symbol": f"OTHER{uuid4().hex[:8]}",
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_markets_rejects_duplicate_symbol() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    symbol = f"MIG{uuid4().hex[:10].upper()}"
    insert = text(
        "INSERT INTO market_universe.markets "
        "(market_id, symbol, name, asset_class, exchange, currency, country, "
        "sector, industry, created_at) "
        "VALUES (:id, :symbol, 'n', 'fx', 'FOREX', 'USD', 'Global', NULL, NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert,
            {
                "id": f"migration-test-{uuid4().hex[:12]}",
                "symbol": symbol,
                "now": datetime.now(UTC),
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert,
                {
                    "id": f"migration-test-{uuid4().hex[:12]}",
                    "symbol": symbol,
                    "now": datetime.now(UTC),
                },
            )
            connection.commit()
    engine.dispose()


def test_market_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    market_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO market_universe.market_events "
        "(market_id, kind, payload, recorded_at) "
        "VALUES (:id, 'REGISTERED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": market_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": market_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_relationships_rejects_duplicate_relationship_id() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    relationship_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO market_universe.relationships "
        "(relationship_id, market_a_id, market_b_id, relationship_type, "
        "discovered_at, notes) "
        "VALUES (:id, 'mkt-a', 'mkt-b', 'correlation', :now, NULL)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": relationship_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": relationship_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_relationship_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().market_universe_database_url)
    relationship_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO market_universe.relationship_events "
        "(relationship_id, kind, payload, recorded_at) "
        "VALUES (:id, 'DISCOVERED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": relationship_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": relationship_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
