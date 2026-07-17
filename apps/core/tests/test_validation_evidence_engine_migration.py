"""Migration `0031` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_hypothesis_engine_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_validations_rejects_duplicate_validation_id() -> None:
    engine = create_engine(get_settings().validation_evidence_engine_database_url)
    validation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO validation_evidence_engine.validations "
        "(validation_id, related_hypothesis_id, validation_type, created_at, notes) "
        "VALUES (:id, 'hyp-1', 'statistical', :now, NULL)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": validation_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": validation_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_validation_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().validation_evidence_engine_database_url)
    validation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO validation_evidence_engine.validation_events "
        "(validation_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": validation_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": validation_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
