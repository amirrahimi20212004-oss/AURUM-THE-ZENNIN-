"""Migration tests for the `edge` schema (migrations 0021/0022): proves
the unique constraints on `edge_observations.observation_id` and
`.source_reference`, and the `id` autoincrement, are real, DB-enforced
facts, not merely application-level conventions. Mirrors
`test_challenger_migration.py`. Requires a real Postgres with
migrations applied.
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
    "VALUES (:observation_id, :source_reference, :now, 'strat', 'setup', 'long', "
    "'london', :now, 1, 0, 'unresolved') RETURNING id"
)


def test_edge_observations_rejects_duplicate_observation_id() -> None:
    engine = create_engine(get_settings().edge_database_url)
    observation_id = f"migration-test-{uuid4().hex[:12]}"
    now = datetime.now(UTC)
    with engine.connect() as connection:
        connection.execute(
            _INSERT,
            {
                "observation_id": observation_id,
                "source_reference": f"migration-test-src-{uuid4().hex[:12]}",
                "now": now,
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                _INSERT,
                {
                    "observation_id": observation_id,
                    "source_reference": f"migration-test-src-{uuid4().hex[:12]}",
                    "now": now,
                },
            )
            connection.commit()
    engine.dispose()


def test_edge_observations_rejects_duplicate_source_reference() -> None:
    """Milestone 17: `source_reference` is uniquely constrained
    (`edge.ingestion`'s structural idempotency backstop) — a *different*
    `observation_id` with the identical `source_reference` must still be
    refused."""
    engine = create_engine(get_settings().edge_database_url)
    source_reference = f"migration-test-src-{uuid4().hex[:12]}"
    now = datetime.now(UTC)
    with engine.connect() as connection:
        connection.execute(
            _INSERT,
            {
                "observation_id": f"migration-test-{uuid4().hex[:12]}",
                "source_reference": source_reference,
                "now": now,
            },
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                _INSERT,
                {
                    "observation_id": f"migration-test-{uuid4().hex[:12]}",
                    "source_reference": source_reference,
                    "now": now,
                },
            )
            connection.commit()
    engine.dispose()


def test_edge_observations_id_autoincrements_across_inserts() -> None:
    engine = create_engine(get_settings().edge_database_url)
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            _INSERT,
            {
                "observation_id": f"migration-test-{uuid4().hex[:12]}",
                "source_reference": f"migration-test-src-{uuid4().hex[:12]}",
                "now": now,
            },
        ).scalar_one()
        second_id = connection.execute(
            _INSERT,
            {
                "observation_id": f"migration-test-{uuid4().hex[:12]}",
                "source_reference": f"migration-test-src-{uuid4().hex[:12]}",
                "now": now,
            },
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
