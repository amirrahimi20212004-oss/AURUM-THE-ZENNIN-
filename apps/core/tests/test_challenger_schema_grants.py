"""T-SCHEMA: proves the `aurum_challenger` role is genuinely insert-only
and schema-isolated at the database level (docs/02 P-06/P-10).
Mirrors `test_shadow_schema_grants.py` exactly. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_challenger_role_can_insert_and_select_challenger_events() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    subject_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO challenger.challenger_events "
                "(subject_id, correlation_id, kind, payload, recorded_at) "
                "VALUES (:subject_id, NULL, 'lifecycle_status_changed', '{}', :now)"
            ),
            {"subject_id": subject_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM challenger.challenger_events WHERE subject_id = :subject_id"
            ),
            {"subject_id": subject_id},
        ).one()
        assert row.kind == "lifecycle_status_changed"
    engine.dispose()


def test_challenger_role_cannot_update_challenger_events() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    subject_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO challenger.challenger_events "
                "(subject_id, correlation_id, kind, payload, recorded_at) "
                "VALUES (:subject_id, NULL, 'lifecycle_status_changed', '{}', :now)"
            ),
            {"subject_id": subject_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE challenger.challenger_events SET kind = 'other' "
                    "WHERE subject_id = :subject_id"
                ),
                {"subject_id": subject_id},
            )
            connection.commit()
    engine.dispose()


def test_challenger_role_cannot_delete_challenger_events() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM challenger.challenger_events"))
        connection.commit()
    engine.dispose()


def test_challenger_role_cannot_update_champions() -> None:
    """No column on `champions` is ever mutated — "replacing" a champion
    is always a new row (`champions.py` module docstring); this proves
    the DB-level guarantee behind that design, not just the
    application-level convention."""
    engine = create_engine(get_settings().challenger_database_url)
    champion_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO challenger.champions "
                "(champion_id, strategy_id, strategy_version, champion_number, "
                "parameter_values, source, source_challenger_id, fingerprint, "
                "created_by, created_at) "
                "VALUES (:champion_id, 'fixture-strategy', 'v1', 1, '{}', 'seed', "
                "NULL, 'deadbeef', 'test-suite', :now)"
            ),
            {"champion_id": champion_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE challenger.champions SET source = 'other' "
                    "WHERE champion_id = :champion_id"
                ),
                {"champion_id": champion_id},
            )
            connection.commit()
    engine.dispose()


def test_challenger_role_cannot_delete_champions() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM challenger.champions"))
        connection.commit()
    engine.dispose()


def test_challenger_role_cannot_update_challengers() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    challenger_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO challenger.challengers "
                "(challenger_id, champion_id, hypothesis_id, strategy_id, "
                "strategy_version, varied_parameter_id, varied_parameter_display_alias, "
                "base_value, challenger_value, parameter_values, rationale, author, "
                "fingerprint, created_at) "
                "VALUES (:challenger_id, 'fixture-champion', 'fixture-hyp', "
                "'fixture-strategy', 'v1', 'FP-X', 'x', '1.0', '1.5', '{}', 'test', "
                "'test-suite', 'deadbeef', :now)"
            ),
            {"challenger_id": challenger_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE challenger.challengers SET rationale = 'other' "
                    "WHERE challenger_id = :challenger_id"
                ),
                {"challenger_id": challenger_id},
            )
            connection.commit()
    engine.dispose()


def test_challenger_role_cannot_delete_challengers() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM challenger.challengers"))
        connection.commit()
    engine.dispose()


def test_challenger_role_cannot_read_risk_schema() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM risk.risk_decisions"))
    engine.dispose()


def test_challenger_role_cannot_read_shadow_schema() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM shadow.shadow_events"))
    engine.dispose()


def test_challenger_role_cannot_read_paper_schema() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM paper.paper_events"))
    engine.dispose()


def test_other_roles_cannot_read_challenger_schema() -> None:
    """The reverse boundary: `risk`'s own role must not gain access to
    `challenger`'s tables — schema isolation is bidirectional."""
    engine = create_engine(get_settings().risk_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM challenger.challenger_events"))
    engine.dispose()
