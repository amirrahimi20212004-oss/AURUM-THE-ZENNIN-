"""Migration `0029` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_research_scheduler_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_relationships_rejects_duplicate_relationship_id() -> None:
    engine = create_engine(get_settings().relationship_discovery_database_url)
    relationship_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO relationship_discovery.relationships "
        "(relationship_id, asset_a, asset_b, relationship_type, discovered_at, notes) "
        "VALUES (:id, 'XAUUSD', 'XAGUSD', 'correlation', :now, NULL)"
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
    engine = create_engine(get_settings().relationship_discovery_database_url)
    relationship_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO relationship_discovery.relationship_events "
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
