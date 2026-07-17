"""T-SCHEMA: proves the `aurum_hypothesis_engine` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_relationship_discovery_schema_grants.py`. Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_hypotheses() -> None:
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    hypothesis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO hypothesis_engine.hypotheses "
                "(hypothesis_id, title, description, research_domain, origin, "
                "related_assets, related_relationships, created_at, notes) "
                "VALUES (:id, 'title', 'description', 'cross_asset_relationships', "
                "'manual_research', '[]', '[]', :now, NULL)"
            ),
            {"id": hypothesis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT origin FROM hypothesis_engine.hypotheses "
                "WHERE hypothesis_id = :id"
            ),
            {"id": hypothesis_id},
        ).one()
        assert row.origin == "manual_research"
    engine.dispose()


def test_role_cannot_update_hypotheses() -> None:
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    hypothesis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO hypothesis_engine.hypotheses "
                "(hypothesis_id, title, description, research_domain, origin, "
                "related_assets, related_relationships, created_at, notes) "
                "VALUES (:id, 'title', 'description', 'cross_asset_relationships', "
                "'manual_research', '[]', '[]', :now, NULL)"
            ),
            {"id": hypothesis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE hypothesis_engine.hypotheses SET title = 'other' "
                    "WHERE hypothesis_id = :id"
                ),
                {"id": hypothesis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_hypotheses() -> None:
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM hypothesis_engine.hypotheses"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_hypothesis_events() -> None:
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    hypothesis_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO hypothesis_engine.hypothesis_events "
                "(hypothesis_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CREATED', '{}', :now)"
            ),
            {"id": hypothesis_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE hypothesis_engine.hypothesis_events SET kind = 'other' "
                    "WHERE hypothesis_id = :id"
                ),
                {"id": hypothesis_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_hypothesis_events() -> None:
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM hypothesis_engine.hypothesis_events"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_relationship_discovery_schema() -> None:
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM relationship_discovery.relationships"))
    engine.dispose()


def test_other_roles_cannot_read_hypothesis_engine_schema() -> None:
    """The reverse boundary: `relationship_discovery`'s own role must
    not gain access to `hypothesis_engine`'s tables -- schema isolation
    is bidirectional."""
    engine = create_engine(get_settings().relationship_discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM hypothesis_engine.hypotheses"))
    engine.dispose()
