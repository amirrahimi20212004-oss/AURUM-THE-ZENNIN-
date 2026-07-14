"""Migration test for the `challenger` schema (migration 0018): proves
the primary-key constraint on `champions.champion_id`/`challengers.challenger_id`
and the `challenger_events.id` autoincrement are real, DB-enforced
facts. Mirrors `test_shadow_migration.py`. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_champions_rejects_duplicate_champion_id() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    champion_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO challenger.champions "
        "(champion_id, strategy_id, strategy_version, champion_number, "
        "parameter_values, source, source_challenger_id, fingerprint, created_by, created_at) "
        "VALUES (:champion_id, 'fixture-strategy', 'v1', 1, '{}', 'seed', NULL, "
        "'deadbeef', 'test-suite', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"champion_id": champion_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"champion_id": champion_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_challengers_rejects_duplicate_challenger_id() -> None:
    engine = create_engine(get_settings().challenger_database_url)
    challenger_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO challenger.challengers "
        "(challenger_id, champion_id, hypothesis_id, strategy_id, strategy_version, "
        "varied_parameter_id, varied_parameter_display_alias, base_value, "
        "challenger_value, parameter_values, rationale, author, fingerprint, created_at) "
        "VALUES (:challenger_id, 'fixture-champion', 'fixture-hyp', 'fixture-strategy', "
        "'v1', 'FP-X', 'x', '1.0', '1.5', '{}', 'test', 'test-suite', 'deadbeef', :now)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"challenger_id": challenger_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"challenger_id": challenger_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_challenger_events_id_autoincrements_across_inserts() -> None:
    """`challenger_events.id` is the tiebreak `get_status`/`list_status_history`
    rely on for same-timestamp ordering — this proves it is a real,
    monotonically increasing sequence, not an application-side guess."""
    engine = create_engine(get_settings().challenger_database_url)
    subject_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO challenger.challenger_events "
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
