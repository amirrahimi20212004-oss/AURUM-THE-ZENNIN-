"""Migration test for the `portfolio` schema (migration 0026): proves
the primary-key constraint on `portfolio_registrations.strategy_id` and
the `portfolio_events.id` autoincrement are real, DB-enforced facts.
Mirrors `test_discovery_migration.py`. Requires a real Postgres with
migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_portfolio_registrations_rejects_duplicate_strategy_id() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    strategy_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.portfolio_registrations "
        "(strategy_id, registered_at, instrument, asset_class, registered_by) "
        "VALUES (:strategy_id, :now, 'XAU/USD', 'metals', 'test-suite')"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"strategy_id": strategy_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"strategy_id": strategy_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()


def test_portfolio_events_id_autoincrements_across_inserts() -> None:
    engine = create_engine(get_settings().portfolio_database_url)
    subject_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO portfolio.portfolio_events "
        "(subject_id, kind, payload, recorded_at) "
        "VALUES (:subject_id, 'HEALTH_REPORT', '{}', :now) RETURNING id"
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
