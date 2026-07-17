"""T-SCHEMA: proves the `aurum_validation_evidence_engine` role is
genuinely insert-only and schema-isolated at the database level
(docs/02 P-06/P-10). Mirrors
`test_hypothesis_engine_schema_grants.py`. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_validations() -> None:
    engine = create_engine(get_settings().validation_evidence_engine_database_url)
    validation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO validation_evidence_engine.validations "
                "(validation_id, related_hypothesis_id, validation_type, created_at, notes) "
                "VALUES (:id, 'hyp-1', 'statistical', :now, NULL)"
            ),
            {"id": validation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT validation_type FROM validation_evidence_engine.validations "
                "WHERE validation_id = :id"
            ),
            {"id": validation_id},
        ).one()
        assert row.validation_type == "statistical"
    engine.dispose()


def test_role_cannot_update_validations() -> None:
    engine = create_engine(get_settings().validation_evidence_engine_database_url)
    validation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO validation_evidence_engine.validations "
                "(validation_id, related_hypothesis_id, validation_type, created_at, notes) "
                "VALUES (:id, 'hyp-1', 'statistical', :now, NULL)"
            ),
            {"id": validation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE validation_evidence_engine.validations SET validation_type = 'other' "
                    "WHERE validation_id = :id"
                ),
                {"id": validation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validations() -> None:
    engine = create_engine(get_settings().validation_evidence_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM validation_evidence_engine.validations"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_validation_events() -> None:
    engine = create_engine(get_settings().validation_evidence_engine_database_url)
    validation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO validation_evidence_engine.validation_events "
                "(validation_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CREATED', '{}', :now)"
            ),
            {"id": validation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE validation_evidence_engine.validation_events SET kind = 'other' "
                    "WHERE validation_id = :id"
                ),
                {"id": validation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_validation_events() -> None:
    engine = create_engine(get_settings().validation_evidence_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("DELETE FROM validation_evidence_engine.validation_events")
        )
        connection.commit()
    engine.dispose()


def test_role_cannot_read_hypothesis_engine_schema() -> None:
    engine = create_engine(get_settings().validation_evidence_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM hypothesis_engine.hypotheses"))
    engine.dispose()


def test_other_roles_cannot_read_validation_evidence_engine_schema() -> None:
    """The reverse boundary: `hypothesis_engine`'s own role must not
    gain access to `validation_evidence_engine`'s tables -- schema
    isolation is bidirectional."""
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM validation_evidence_engine.validations"))
    engine.dispose()
