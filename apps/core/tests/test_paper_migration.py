"""Migration test for the `paper` schema (migration 0017): proves the
primary-key constraint on `paper_sessions.session_id` is a real,
DB-enforced fact, and `paper_events.id` is a real monotonic sequence.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_paper_sessions_rejects_duplicate_session_id() -> None:
    engine = create_engine(get_settings().paper_database_url)
    session_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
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


def test_paper_events_id_autoincrements_across_inserts() -> None:
    engine = create_engine(get_settings().paper_database_url)
    session_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO paper.paper_events "
        "(session_id, correlation_id, kind, payload, recorded_at) "
        "VALUES (:session_id, NULL, 'fee', '{}', :now) RETURNING id"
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
