"""T-SCHEMA: proves the `aurum_monte_carlo_scenario_engine` role is
genuinely insert-only and schema-isolated at the database level
(docs/02 P-06/P-10). Mirrors
`test_validation_evidence_engine_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_simulations() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    simulation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO monte_carlo_scenario_engine.simulations "
                "(simulation_id, related_hypothesis_id, related_scenario_id, "
                "simulation_type, num_iterations, random_seed, confidence_level, "
                "created_at, notes) "
                "VALUES (:id, 'hyp-1', NULL, 'monte_carlo', 1000, 42, '0.95', :now, NULL)"
            ),
            {"id": simulation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT simulation_type FROM monte_carlo_scenario_engine.simulations "
                "WHERE simulation_id = :id"
            ),
            {"id": simulation_id},
        ).one()
        assert row.simulation_type == "monte_carlo"
    engine.dispose()


def test_role_cannot_update_simulations() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    simulation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO monte_carlo_scenario_engine.simulations "
                "(simulation_id, related_hypothesis_id, related_scenario_id, "
                "simulation_type, num_iterations, random_seed, confidence_level, "
                "created_at, notes) "
                "VALUES (:id, 'hyp-1', NULL, 'monte_carlo', 1000, 42, '0.95', :now, NULL)"
            ),
            {"id": simulation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE monte_carlo_scenario_engine.simulations SET simulation_type = 'other' "
                    "WHERE simulation_id = :id"
                ),
                {"id": simulation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_simulations() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM monte_carlo_scenario_engine.simulations"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_simulation_events() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    simulation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO monte_carlo_scenario_engine.simulation_events "
                "(simulation_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CREATED', '{}', :now)"
            ),
            {"id": simulation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE monte_carlo_scenario_engine.simulation_events SET kind = 'other' "
                    "WHERE simulation_id = :id"
                ),
                {"id": simulation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_simulation_events() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("DELETE FROM monte_carlo_scenario_engine.simulation_events")
        )
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_scenarios() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    scenario_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO monte_carlo_scenario_engine.scenarios "
                "(scenario_id, name, description, scenario_type, created_at) "
                "VALUES (:id, 'name', 'description', 'monte_carlo', :now)"
            ),
            {"id": scenario_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT scenario_type FROM monte_carlo_scenario_engine.scenarios "
                "WHERE scenario_id = :id"
            ),
            {"id": scenario_id},
        ).one()
        assert row.scenario_type == "monte_carlo"
    engine.dispose()


def test_role_cannot_update_scenarios() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    scenario_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO monte_carlo_scenario_engine.scenarios "
                "(scenario_id, name, description, scenario_type, created_at) "
                "VALUES (:id, 'name', 'description', 'monte_carlo', :now)"
            ),
            {"id": scenario_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE monte_carlo_scenario_engine.scenarios SET name = 'other' "
                    "WHERE scenario_id = :id"
                ),
                {"id": scenario_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_scenarios() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM monte_carlo_scenario_engine.scenarios"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_hypothesis_engine_schema() -> None:
    engine = create_engine(get_settings().monte_carlo_scenario_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM hypothesis_engine.hypotheses"))
    engine.dispose()


def test_other_roles_cannot_read_monte_carlo_scenario_engine_schema() -> None:
    """The reverse boundary: `hypothesis_engine`'s own role must not
    gain access to `monte_carlo_scenario_engine`'s tables -- schema
    isolation is bidirectional."""
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(
            text("SELECT * FROM monte_carlo_scenario_engine.simulations")
        )
    engine.dispose()
