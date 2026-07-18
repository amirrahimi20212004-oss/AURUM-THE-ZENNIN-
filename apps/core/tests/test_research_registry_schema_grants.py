"""T-SCHEMA: proves the `aurum_research_registry` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_market_universe_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_experiments() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    experiment_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_registry.experiments "
                "(experiment_id, experiment_name, experiment_type, source_module, "
                "related_hypothesis, related_relationship, related_strategy, "
                "dataset_reference, parameter_reference, notes, created_at) "
                "VALUES (:id, 'n', 'x', 'hypothesis_engine', NULL, NULL, NULL, "
                "NULL, NULL, NULL, :now)"
            ),
            {"id": experiment_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT experiment_type FROM research_registry.experiments "
                "WHERE experiment_id = :id"
            ),
            {"id": experiment_id},
        ).one()
        assert row.experiment_type == "x"
    engine.dispose()


def test_role_cannot_update_experiments() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    experiment_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_registry.experiments "
                "(experiment_id, experiment_name, experiment_type, source_module, "
                "related_hypothesis, related_relationship, related_strategy, "
                "dataset_reference, parameter_reference, notes, created_at) "
                "VALUES (:id, 'n', 'x', 'hypothesis_engine', NULL, NULL, NULL, "
                "NULL, NULL, NULL, :now)"
            ),
            {"id": experiment_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research_registry.experiments SET experiment_name = 'other' "
                    "WHERE experiment_id = :id"
                ),
                {"id": experiment_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_experiments() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research_registry.experiments"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_experiment_events() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    experiment_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_registry.experiment_events "
                "(experiment_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CREATED', '{}', :now)"
            ),
            {"id": experiment_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research_registry.experiment_events SET kind = 'other' "
                    "WHERE experiment_id = :id"
                ),
                {"id": experiment_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_experiment_events() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research_registry.experiment_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_experiment_results() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_registry.experiment_results "
                "(result_id, experiment_id, outcome, confidence, validation_status, "
                "summary, evidence_references, created_at) "
                "VALUES (:id, 'exp-1', 'supports_hypothesis', 0.7, 'grade_b', 's', "
                "'[]', :now)"
            ),
            {"id": result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT outcome FROM research_registry.experiment_results "
                "WHERE result_id = :id"
            ),
            {"id": result_id},
        ).one()
        assert row.outcome == "supports_hypothesis"
    engine.dispose()


def test_role_cannot_update_experiment_results() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    result_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research_registry.experiment_results "
                "(result_id, experiment_id, outcome, confidence, validation_status, "
                "summary, evidence_references, created_at) "
                "VALUES (:id, 'exp-1', 'supports_hypothesis', 0.7, 'grade_b', 's', "
                "'[]', :now)"
            ),
            {"id": result_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research_registry.experiment_results SET outcome = 'other' "
                    "WHERE result_id = :id"
                ),
                {"id": result_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_experiment_results() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research_registry.experiment_results"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_hypothesis_engine_schema() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM hypothesis_engine.hypotheses"))
    engine.dispose()


def test_other_roles_cannot_read_research_registry_schema() -> None:
    """The reverse boundary: `hypothesis_engine`'s own role must not
    gain access to `research_registry`'s tables -- schema isolation is
    bidirectional."""
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research_registry.experiments"))
    engine.dispose()
