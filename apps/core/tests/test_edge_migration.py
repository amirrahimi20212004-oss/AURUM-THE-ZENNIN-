"""Migration test for the `edge` schema (migration 0021): proves the
unique constraint on `edge_observations.observation_id` and the
`id` autoincrement are real, DB-enforced facts, not merely
application-level conventions. Mirrors `test_challenger_migration.py`.
Requires a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings

_INSERT = text(
    "INSERT INTO edge.edge_observations "
    "(observation_id, source_reference, recorded_at, strategy_id, setup_type, "
    "direction, session, entry_time, day_of_week, time_of_day_seconds, outcome) "
    "VALUES (:observation_id, 'src', :now, 'strat', 'setup', 'long', 'london', "
    ":now, 1, 0, 'unresolved') RETURNING id"
)


def test_edge_observations_rejects_duplicate_observation_id() -> None:
    engine = create_engine(get_settings().edge_database_url)
    observation_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            _INSERT, {"observation_id": observation_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                _INSERT, {"observation_id": observation_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_edge_observations_id_autoincrements_across_inserts() -> None:
    engine = create_engine(get_settings().edge_database_url)
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            _INSERT,
            {"observation_id": f"migration-test-{uuid4().hex[:12]}", "now": now},
        ).scalar_one()
        second_id = connection.execute(
            _INSERT,
            {"observation_id": f"migration-test-{uuid4().hex[:12]}", "now": now},
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
