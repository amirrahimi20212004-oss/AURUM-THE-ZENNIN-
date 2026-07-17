"""Migration `0032` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_validation_evidence_engine_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_simulations_rejects_duplicate_simulation_id() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    simulation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO monte_carlo_scenario_engine.simulations "
        "(simulation_id, related_hypothesis_id, related_scenario_id, "
        "simulation_type, num_iterations, random_seed, confidence_level, "
        "created_at, notes) "
        "VALUES (:id, 'hyp-1', NULL, 'monte_carlo', 1000, 42, '0.95', :now, NULL)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": simulation_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": simulation_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_simulation_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    simulation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO monte_carlo_scenario_engine.simulation_events "
        "(simulation_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": simulation_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": simulation_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_scenarios_rejects_duplicate_scenario_id() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    scenario_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO monte_carlo_scenario_engine.scenarios "
        "(scenario_id, name, description, scenario_type, created_at) "
        "VALUES (:id, 'name', 'description', 'monte_carlo', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": scenario_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": scenario_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_scenario_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    scenario_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO monte_carlo_scenario_engine.scenario_events "
        "(scenario_id, kind, payload, recorded_at) "
        "VALUES (:id, 'REGISTERED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": scenario_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": scenario_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()
