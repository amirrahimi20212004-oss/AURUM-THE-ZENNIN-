"""Migration `0030` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_relationship_discovery_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_hypotheses_rejects_duplicate_hypothesis_id() -> None:
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    hypothesis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO hypothesis_engine.hypotheses "
        "(hypothesis_id, title, description, research_domain, origin, "
        "related_assets, related_relationships, created_at, notes) "
        "VALUES (:id, 'title', 'description', 'cross_asset_relationships', "
        "'manual_research', '[]', '[]', :now, NULL)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": hypothesis_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": hypothesis_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_hypothesis_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    hypothesis_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO hypothesis_engine.hypothesis_events "
        "(hypothesis_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": hypothesis_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": hypothesis_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
