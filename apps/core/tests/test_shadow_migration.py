"""Migration test for the `shadow` schema (migration 0016): proves the
primary-key constraint on `shadow_sessions.session_id` is a real,
DB-enforced fact — two sessions can never silently collide. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_shadow_sessions_rejects_duplicate_session_id() -> None:
    engine = create_engine(get_settings().shadow_database_url)
    session_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO shadow.shadow_sessions "
        "(session_id, start_time, provider, instrument, strategy_versions, "
        "feature_engine_version, feature_vector_schema_version, risk_profile_version, "
        "validation_gates_version, promotion_logic_version, system_version, "
        "application_commit_hash, fingerprint, predecessor_session_id, created_at) "
        "VALUES (:session_id, :now, 'fixture', 'XAU/USD', '{}', 'fe-v1', 'fv-v3', "
        "'rp-v1', 'gates-v1', 'v1', 'aurum-core-v1', 'deadbeef', 'fp-1', NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"session_id": session_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"session_id": session_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_shadow_events_id_autoincrements_across_inserts() -> None:
    """`shadow_events.id` is the tiebreak `get_session_status`/`list_shadow_events`
    rely on for same-timestamp ordering — this proves it is a real,
    monotonically increasing sequence, not an application-side guess."""
    engine = create_engine(get_settings().shadow_database_url)
    session_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO shadow.shadow_events "
        "(session_id, correlation_id, kind, payload, recorded_at) "
        "VALUES (:session_id, NULL, 'alert', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"session_id": session_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"session_id": session_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
