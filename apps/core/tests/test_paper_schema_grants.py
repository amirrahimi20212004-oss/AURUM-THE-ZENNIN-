"""T-SCHEMA: proves the `aurum_paper` role is genuinely insert-only and
schema-isolated at the database level (docs/02 P-06/P-10; ADR-0014).
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_paper_role_can_insert_and_select_paper_events() -> None:
    engine = create_engine(get_settings().paper_database_url)
    session_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO paper.paper_events "
                "(session_id, correlation_id, kind, payload, recorded_at) "
                "VALUES (:session_id, NULL, 'fee', '{}', :now)"
            ),
            {"session_id": session_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text("SELECT kind FROM paper.paper_events WHERE session_id = :session_id"),
            {"session_id": session_id},
        ).one()
        assert row.kind == "fee"
    engine.dispose()


def test_paper_role_cannot_update_paper_events() -> None:
    engine = create_engine(get_settings().paper_database_url)
    session_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO paper.paper_events "
                "(session_id, correlation_id, kind, payload, recorded_at) "
                "VALUES (:session_id, NULL, 'fee', '{}', :now)"
            ),
            {"session_id": session_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE paper.paper_events SET kind = 'swap' "
                    "WHERE session_id = :session_id"
                ),
                {"session_id": session_id},
            )
            connection.commit()
    engine.dispose()


def test_paper_role_cannot_delete_paper_events() -> None:
    engine = create_engine(get_settings().paper_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM paper.paper_events"))
        connection.commit()
    engine.dispose()


def test_paper_role_cannot_update_paper_sessions() -> None:
    """No column on `paper_sessions` is ever mutated — lifecycle status
    is derived from `paper_events` instead (`paper.session` module
    docstring); this proves the DB-level guarantee behind that design."""
    engine = create_engine(get_settings().paper_database_url)
    session_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO paper.paper_sessions "
                "(session_id, start_time, provider, instrument, strategy_versions, "
                "feature_engine_version, feature_vector_schema_version, risk_profile_version, "
                "system_version, application_commit_hash, fingerprint, predecessor_session_id, "
                "created_at, starting_balance_mantissa, starting_balance_scale, "
                "account_currency, instrument_metadata_ref, cost_assumptions_ref, "
                "max_staleness_seconds) "
                "VALUES (:session_id, :now, 'fixture', 'XAU/USD', '{}', 'fe-v1', 'fv-v3', "
                "'rp-v1', 'aurum-core-v1', 'deadbeef', 'fp-1', NULL, :now, "
                "10000000, 2, 'USD', 'instr-ref-1', 'cost-ref-1', 600)"
            ),
            {"session_id": session_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE paper.paper_sessions SET provider = 'other' "
                    "WHERE session_id = :session_id"
                ),
                {"session_id": session_id},
            )
            connection.commit()
    engine.dispose()


def test_paper_role_cannot_delete_paper_sessions() -> None:
    engine = create_engine(get_settings().paper_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM paper.paper_sessions"))
        connection.commit()
    engine.dispose()


def test_paper_role_cannot_read_risk_schema() -> None:
    engine = create_engine(get_settings().paper_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM risk.risk_decisions"))
    engine.dispose()


def test_paper_role_cannot_read_shadow_schema() -> None:
    """ADR-0014: `paper` may not import `shadow`; this proves the DB-level
    boundary matches — `paper` cannot even read `shadow`'s tables
    directly, independent of the Python import graph."""
    engine = create_engine(get_settings().paper_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM shadow.shadow_events"))
    engine.dispose()


def test_other_roles_cannot_read_paper_schema() -> None:
    """The reverse boundary: `risk`'s own role must not gain access to
    `paper`'s tables — schema isolation is bidirectional."""
    engine = create_engine(get_settings().risk_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM paper.paper_events"))
    engine.dispose()
