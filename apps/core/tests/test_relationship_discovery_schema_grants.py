"""T-SCHEMA: proves the `aurum_relationship_discovery` role is
genuinely insert-only and schema-isolated at the database level
(docs/02 P-06/P-10). Mirrors `test_research_scheduler_schema_grants.py`.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_relationships() -> None:
    engine = create_engine(get_settings().relationship_discovery_database_url)
    relationship_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO relationship_discovery.relationships "
                "(relationship_id, asset_a, asset_b, relationship_type, discovered_at, notes) "
                "VALUES (:id, 'XAUUSD', 'XAGUSD', 'correlation', :now, NULL)"
            ),
            {"id": relationship_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT relationship_type FROM relationship_discovery.relationships "
                "WHERE relationship_id = :id"
            ),
            {"id": relationship_id},
        ).one()
        assert row.relationship_type == "correlation"
    engine.dispose()


def test_role_cannot_update_relationships() -> None:
    engine = create_engine(get_settings().relationship_discovery_database_url)
    relationship_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO relationship_discovery.relationships "
                "(relationship_id, asset_a, asset_b, relationship_type, discovered_at, notes) "
                "VALUES (:id, 'XAUUSD', 'XAGUSD', 'correlation', :now, NULL)"
            ),
            {"id": relationship_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE relationship_discovery.relationships SET asset_a = 'other' "
                    "WHERE relationship_id = :id"
                ),
                {"id": relationship_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_relationships() -> None:
    engine = create_engine(get_settings().relationship_discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM relationship_discovery.relationships"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_relationship_events() -> None:
    engine = create_engine(get_settings().relationship_discovery_database_url)
    relationship_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO relationship_discovery.relationship_events "
                "(relationship_id, kind, payload, recorded_at) "
                "VALUES (:id, 'DISCOVERED', '{}', :now)"
            ),
            {"id": relationship_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE relationship_discovery.relationship_events SET kind = 'other' "
                    "WHERE relationship_id = :id"
                ),
                {"id": relationship_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_relationship_events() -> None:
    engine = create_engine(get_settings().relationship_discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("DELETE FROM relationship_discovery.relationship_events")
        )
        connection.commit()
    engine.dispose()


def test_role_cannot_read_research_scheduler_schema() -> None:
    engine = create_engine(get_settings().relationship_discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research_scheduler.research_jobs"))
    engine.dispose()


def test_other_roles_cannot_read_relationship_discovery_schema() -> None:
    """The reverse boundary: `research_scheduler`'s own role must not
    gain access to `relationship_discovery`'s tables -- schema
    isolation is bidirectional."""
    engine = create_engine(get_settings().research_scheduler_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM relationship_discovery.relationships"))
    engine.dispose()
