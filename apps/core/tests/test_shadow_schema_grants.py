"""T-SCHEMA: proves the `aurum_shadow` role is genuinely insert-only and
schema-isolated at the database level (docs/02 P-06/P-10; ADR-0013).
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_shadow_role_can_insert_and_select_shadow_events() -> None:
    engine = create_engine(get_settings().shadow_database_url)
    session_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO shadow.shadow_events "
                "(session_id, correlation_id, kind, payload, recorded_at) "
                "VALUES (:session_id, NULL, 'alert', '{}', :now)"
            ),
            {"session_id": session_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM shadow.shadow_events WHERE session_id = :session_id"
            ),
            {"session_id": session_id},
        ).one()
        assert row.kind == "alert"
    engine.dispose()


def test_shadow_role_cannot_update_shadow_events() -> None:
    engine = create_engine(get_settings().shadow_database_url)
    session_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO shadow.shadow_events "
                "(session_id, correlation_id, kind, payload, recorded_at) "
                "VALUES (:session_id, NULL, 'alert', '{}', :now)"
            ),
            {"session_id": session_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE shadow.shadow_events SET kind = 'candidate' "
                    "WHERE session_id = :session_id"
                ),
                {"session_id": session_id},
            )
            connection.commit()
    engine.dispose()


def test_shadow_role_cannot_delete_shadow_events() -> None:
    engine = create_engine(get_settings().shadow_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM shadow.shadow_events"))
        connection.commit()
    engine.dispose()


def test_shadow_role_cannot_update_shadow_sessions() -> None:
    """No column on `shadow_sessions` is ever mutated — lifecycle status
    is derived from `shadow_events` instead (`shadow.session` module
    docstring); this proves the DB-level guarantee behind that design,
    not just the application-level convention."""
    engine = create_engine(get_settings().shadow_database_url)
    session_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO shadow.shadow_sessions "
                "(session_id, start_time, provider, instrument, strategy_versions, "
                "feature_engine_version, feature_vector_schema_version, risk_profile_version, "
                "validation_gates_version, promotion_logic_version, system_version, "
                "application_commit_hash, fingerprint, predecessor_session_id, created_at) "
                "VALUES (:session_id, :now, 'fixture', 'XAU/USD', '{}', 'fe-v1', 'fv-v3', "
                "'rp-v1', 'gates-v1', 'v1', 'aurum-core-v1', 'deadbeef', 'fp-1', NULL, :now)"
            ),
            {"session_id": session_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE shadow.shadow_sessions SET provider = 'other' "
                    "WHERE session_id = :session_id"
                ),
                {"session_id": session_id},
            )
            connection.commit()
    engine.dispose()


def test_shadow_role_cannot_delete_shadow_sessions() -> None:
    engine = create_engine(get_settings().shadow_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM shadow.shadow_sessions"))
        connection.commit()
    engine.dispose()


def test_shadow_role_cannot_read_risk_schema() -> None:
    """`shadow` reads risk decisions only through `risk.get_risk_decision`
    (application layer, ID-scoped), never via raw table access (docs/03
    §4's import/grant boundary applies at the DB level too)."""
    engine = create_engine(get_settings().shadow_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM risk.risk_decisions"))
    engine.dispose()


def test_other_roles_cannot_read_shadow_schema() -> None:
    """The reverse boundary: `risk`'s own role must not gain access to
    `shadow`'s tables — schema isolation is bidirectional."""
    engine = create_engine(get_settings().risk_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM shadow.shadow_events"))
    engine.dispose()
