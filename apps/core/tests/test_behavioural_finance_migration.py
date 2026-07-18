"""Migration `0033` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_monte_carlo_scenario_engine_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_observations_rejects_duplicate_observation_id() -> None:
    engine = create_engine(get_settings().behavioural_finance_database_url)
    observation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO behavioural_finance.observations "
        "(observation_id, observation_type, description, related_assets, "
        "market_regime, related_relationships, related_hypotheses, "
        "observed_at, notes) "
        "VALUES (:id, 'panic_selling', 'd', '[]', NULL, '[]', '[]', :now, NULL)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": observation_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": observation_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_observation_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().behavioural_finance_database_url)
    observation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO behavioural_finance.observation_events "
        "(observation_id, kind, payload, recorded_at) "
        "VALUES (:id, 'OBSERVED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": observation_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": observation_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
