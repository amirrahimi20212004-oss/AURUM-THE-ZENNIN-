"""T-SCHEMA: proves the `aurum_risk` role is genuinely insert-only and
schema-isolated at the database level (docs/02 P-06/P-10). Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_risk_role_cannot_update_risk_decisions() -> None:
    engine = create_engine(get_settings().risk_database_url)
    candidate_hash = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO risk.risk_decisions "
                "(candidate_params_hash, risk_profile_version, decision, reason_codes, "
                "evaluated_at, created_at) "
                "VALUES (:hash, 'v1', 'vetoed', '{TEST}', :now, :now)"
            ),
            {"hash": candidate_hash, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE risk.risk_decisions SET decision = 'approved' WHERE candidate_params_hash = :hash"
                ),
                {"hash": candidate_hash},
            )
            connection.commit()
    engine.dispose()


def test_risk_role_cannot_delete_risk_decisions() -> None:
    engine = create_engine(get_settings().risk_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM risk.risk_decisions"))
        connection.commit()
    engine.dispose()


def test_risk_role_cannot_read_registry_schema() -> None:
    engine = create_engine(get_settings().risk_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM registry.configuration_versions"))
    engine.dispose()


def test_pipeline_role_cannot_read_risk_schema() -> None:
    """`pipeline` references risk decisions only by ID/hash (docs/03 §3:
    "not a duplicate ledger") — it must never gain raw table access."""
    engine = create_engine(get_settings().decisions_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM risk.risk_decisions"))
    engine.dispose()
