"""Migration test for the `risk` schema: proves the unique constraint on
`(candidate_params_hash, risk_profile_version)` is a real, DB-enforced
fact. Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_risk_decisions_rejects_duplicate_hash_and_profile_version() -> None:
    engine = create_engine(get_settings().risk_database_url)
    candidate_hash = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO risk.risk_decisions "
        "(candidate_params_hash, risk_profile_version, decision, reason_codes, evaluated_at, created_at) "
        "VALUES (:hash, 'v1', 'vetoed', '{TEST}', :now, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"hash": candidate_hash, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"hash": candidate_hash, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()
