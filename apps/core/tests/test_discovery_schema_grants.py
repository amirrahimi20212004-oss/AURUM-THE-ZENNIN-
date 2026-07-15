"""T-SCHEMA: proves the `aurum_discovery` role is genuinely insert-only
and schema-isolated at the database level (docs/02 P-06/P-10). Mirrors
`test_challenger_schema_grants.py` exactly. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_discovery_role_can_insert_and_select_discovery_events() -> None:
    engine = create_engine(get_settings().discovery_database_url)
    subject_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO discovery.discovery_events "
                "(subject_id, correlation_id, kind, payload, recorded_at) "
                "VALUES (:subject_id, NULL, 'lifecycle_status_changed', '{}', :now)"
            ),
            {"subject_id": subject_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM discovery.discovery_events WHERE subject_id = :subject_id"
            ),
            {"subject_id": subject_id},
        ).one()
        assert row.kind == "lifecycle_status_changed"
    engine.dispose()


def test_discovery_role_cannot_update_discovery_events() -> None:
    engine = create_engine(get_settings().discovery_database_url)
    subject_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO discovery.discovery_events "
                "(subject_id, correlation_id, kind, payload, recorded_at) "
                "VALUES (:subject_id, NULL, 'lifecycle_status_changed', '{}', :now)"
            ),
            {"subject_id": subject_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE discovery.discovery_events SET kind = 'other' "
                    "WHERE subject_id = :subject_id"
                ),
                {"subject_id": subject_id},
            )
            connection.commit()
    engine.dispose()


def test_discovery_role_cannot_delete_discovery_events() -> None:
    engine = create_engine(get_settings().discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM discovery.discovery_events"))
        connection.commit()
    engine.dispose()


def test_discovery_role_cannot_update_research_units() -> None:
    """No column on `research_units` is ever mutated -- promotion status
    and evidence grade both live in `discovery_events` instead
    (`research_unit.py` module docstring); this proves the DB-level
    guarantee behind that design, not just the application-level
    convention."""
    engine = create_engine(get_settings().discovery_database_url)
    unit_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO discovery.research_units "
                "(unit_id, title, description, creator, created_at, hypothesis_type, "
                "expected_behaviour, required_features, target_instrument_class, "
                "supported_timeframes, required_market_regime, expected_holding_horizon, "
                "reproducibility_fingerprint) "
                "VALUES (:unit_id, 'title', 'description', 'test-suite', :now, "
                "'trend_continuation', 'behaviour', '[]', 'forex', '[]', NULL, "
                "'1 day', 'deadbeef')"
            ),
            {"unit_id": unit_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE discovery.research_units SET title = 'other' "
                    "WHERE unit_id = :unit_id"
                ),
                {"unit_id": unit_id},
            )
            connection.commit()
    engine.dispose()


def test_discovery_role_cannot_delete_research_units() -> None:
    engine = create_engine(get_settings().discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM discovery.research_units"))
        connection.commit()
    engine.dispose()


def test_discovery_role_cannot_read_research_schema() -> None:
    engine = create_engine(get_settings().discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research.hypotheses"))
    engine.dispose()


def test_discovery_role_cannot_read_edge_schema() -> None:
    engine = create_engine(get_settings().discovery_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM edge.edge_observations"))
    engine.dispose()


def test_other_roles_cannot_read_discovery_schema() -> None:
    """The reverse boundary: `research`'s own role must not gain access
    to `discovery`'s tables -- schema isolation is bidirectional."""
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM discovery.discovery_events"))
    engine.dispose()
