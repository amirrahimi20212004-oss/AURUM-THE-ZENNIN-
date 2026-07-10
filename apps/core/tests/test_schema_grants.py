"""T-SCHEMA: proves the DB-level grants actually enforce docs/02 P-10
(least privilege, one role per schema) and P-06/P-13 (append-only, no
UPDATE/DELETE anywhere on audit) — a database-level fact, not just
documented intent or something a future Python bug could bypass.

Requires a real Postgres with the Alembic migrations applied.
"""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_audit_role_cannot_update_log_entries() -> None:
    engine = create_engine(get_settings().audit_database_url)
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO audit.log_entries "
                "(event_type, payload, recorded_at) "
                "VALUES ('SchemaGrantTest', '{}'::jsonb, :now)"
            ),
            {"now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text("UPDATE audit.log_entries SET event_type = 'Tampered'")
            )
            connection.commit()
    engine.dispose()


def test_audit_role_cannot_delete_log_entries() -> None:
    engine = create_engine(get_settings().audit_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM audit.log_entries"))
        connection.commit()
    engine.dispose()


def test_registry_role_cannot_read_audit_schema() -> None:
    engine = create_engine(get_settings().registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM audit.log_entries"))
    engine.dispose()


def test_pipeline_role_cannot_read_registry_schema() -> None:
    engine = create_engine(get_settings().decisions_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM registry.configuration_versions"))
    engine.dispose()


def test_pipeline_role_cannot_update_fingerprints() -> None:
    engine = create_engine(get_settings().decisions_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("UPDATE decisions.fingerprints SET clock_mode = 'simulated'")
        )
        connection.commit()
    engine.dispose()


def test_registry_role_cannot_update_configuration_versions() -> None:
    engine = create_engine(get_settings().registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("UPDATE registry.configuration_versions SET description = 'x'")
        )
        connection.commit()
    engine.dispose()
