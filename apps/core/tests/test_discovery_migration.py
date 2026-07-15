"""Migration test for the `discovery` schema (migration 0023): proves
the primary-key constraint on `research_units.unit_id` and the
`discovery_events.id` autoincrement are real, DB-enforced facts. Mirrors
`test_challenger_migration.py`. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_research_units_rejects_duplicate_unit_id() -> None:
    engine = create_engine(get_settings().discovery_database_url)
    unit_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO discovery.research_units "
        "(unit_id, title, description, creator, created_at, hypothesis_type, "
        "expected_behaviour, required_features, target_instrument_class, "
        "supported_timeframes, required_market_regime, expected_holding_horizon, "
        "reproducibility_fingerprint) "
        "VALUES (:unit_id, 'title', 'description', 'test-suite', :now, "
        "'trend_continuation', 'behaviour', '[]', 'forex', '[]', NULL, "
        "'1 day', 'deadbeef')"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"unit_id": unit_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"unit_id": unit_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_discovery_events_id_autoincrements_across_inserts() -> None:
    """`discovery_events.id` is the tiebreak `get_status`/`list_status_history`
    rely on for same-timestamp ordering -- this proves it is a real,
    monotonically increasing sequence, not an application-side guess."""
    engine = create_engine(get_settings().discovery_database_url)
    subject_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO discovery.discovery_events "
        "(subject_id, correlation_id, kind, payload, recorded_at) "
        "VALUES (:subject_id, NULL, 'lifecycle_status_changed', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"subject_id": subject_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"subject_id": subject_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
