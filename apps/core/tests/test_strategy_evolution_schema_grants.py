"""T-SCHEMA: proves the `aurum_strategy_evolution` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_research_registry_schema_grants.py`. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_strategies() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    strategy_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO strategy_evolution.strategies "
                "(strategy_id, name, version, parent_strategy_id, source_hypothesis, "
                "source_relationship, experiment_id, notes, created_at) "
                "VALUES (:id, 'n', '1.0', NULL, NULL, NULL, NULL, NULL, :now)"
            ),
            {"id": strategy_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT name FROM strategy_evolution.strategies "
                "WHERE strategy_id = :id"
            ),
            {"id": strategy_id},
        ).one()
        assert row.name == "n"
    engine.dispose()


def test_role_cannot_update_strategies() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    strategy_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO strategy_evolution.strategies "
                "(strategy_id, name, version, parent_strategy_id, source_hypothesis, "
                "source_relationship, experiment_id, notes, created_at) "
                "VALUES (:id, 'n', '1.0', NULL, NULL, NULL, NULL, NULL, :now)"
            ),
            {"id": strategy_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE strategy_evolution.strategies SET name = 'other' "
                    "WHERE strategy_id = :id"
                ),
                {"id": strategy_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_strategies() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM strategy_evolution.strategies"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_strategy_events() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    strategy_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO strategy_evolution.strategy_events "
                "(strategy_id, kind, payload, recorded_at) "
                "VALUES (:id, 'CREATED', '{}', :now)"
            ),
            {"id": strategy_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE strategy_evolution.strategy_events SET kind = 'other' "
                    "WHERE strategy_id = :id"
                ),
                {"id": strategy_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_strategy_events() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM strategy_evolution.strategy_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_strategy_revisions() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    revision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO strategy_evolution.strategy_revisions "
                "(revision_id, strategy_id, revision_number, reason, "
                "parameter_reference, dataset_reference, created_at) "
                "VALUES (:id, 'strat-1', 1, 'r', NULL, NULL, :now)"
            ),
            {"id": revision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT reason FROM strategy_evolution.strategy_revisions "
                "WHERE revision_id = :id"
            ),
            {"id": revision_id},
        ).one()
        assert row.reason == "r"
    engine.dispose()


def test_role_cannot_update_strategy_revisions() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    revision_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO strategy_evolution.strategy_revisions "
                "(revision_id, strategy_id, revision_number, reason, "
                "parameter_reference, dataset_reference, created_at) "
                "VALUES (:id, 'strat-1', 1, 'r', NULL, NULL, :now)"
            ),
            {"id": revision_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE strategy_evolution.strategy_revisions SET reason = 'other' "
                    "WHERE revision_id = :id"
                ),
                {"id": revision_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_strategy_revisions() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM strategy_evolution.strategy_revisions"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_strategy_evaluations() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    evaluation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO strategy_evolution.strategy_evaluations "
                "(evaluation_id, strategy_id, validation_reference, "
                "monte_carlo_reference, behavioural_reference, result, confidence, "
                "summary, created_at) "
                "VALUES (:id, 'strat-1', NULL, NULL, NULL, 'supports', 0.7, 's', :now)"
            ),
            {"id": evaluation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT result FROM strategy_evolution.strategy_evaluations "
                "WHERE evaluation_id = :id"
            ),
            {"id": evaluation_id},
        ).one()
        assert row.result == "supports"
    engine.dispose()


def test_role_cannot_update_strategy_evaluations() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    evaluation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO strategy_evolution.strategy_evaluations "
                "(evaluation_id, strategy_id, validation_reference, "
                "monte_carlo_reference, behavioural_reference, result, confidence, "
                "summary, created_at) "
                "VALUES (:id, 'strat-1', NULL, NULL, NULL, 'supports', 0.7, 's', :now)"
            ),
            {"id": evaluation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE strategy_evolution.strategy_evaluations SET result = 'other' "
                    "WHERE evaluation_id = :id"
                ),
                {"id": evaluation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_strategy_evaluations() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM strategy_evolution.strategy_evaluations"))
        connection.commit()
    engine.dispose()


def test_role_cannot_read_hypothesis_engine_schema() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM hypothesis_engine.hypotheses"))
    engine.dispose()


def test_other_roles_cannot_read_strategy_evolution_schema() -> None:
    """The reverse boundary: `hypothesis_engine`'s own role must not
    gain access to `strategy_evolution`'s tables -- schema isolation is
    bidirectional."""
    engine = create_engine(get_settings().hypothesis_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM strategy_evolution.strategies"))
    engine.dispose()
