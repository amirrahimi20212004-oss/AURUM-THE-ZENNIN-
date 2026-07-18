"""Migration `0036` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_research_registry_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_strategies_rejects_duplicate_strategy_id() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    strategy_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO strategy_evolution.strategies "
        "(strategy_id, name, version, parent_strategy_id, source_hypothesis, "
        "source_relationship, experiment_id, notes, created_at) "
        "VALUES (:id, 'n', '1.0', NULL, NULL, NULL, NULL, NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": strategy_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": strategy_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_strategy_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    strategy_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO strategy_evolution.strategy_events "
        "(strategy_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": strategy_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": strategy_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_strategy_revisions_rejects_duplicate_revision_id() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    revision_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO strategy_evolution.strategy_revisions "
        "(revision_id, strategy_id, revision_number, reason, parameter_reference, "
        "dataset_reference, created_at) "
        "VALUES (:id, 'strat-1', 1, 'r', NULL, NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": revision_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": revision_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_strategy_evaluations_rejects_duplicate_evaluation_id() -> None:
    engine = create_engine(get_settings().strategy_evolution_database_url)
    evaluation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO strategy_evolution.strategy_evaluations "
        "(evaluation_id, strategy_id, validation_reference, monte_carlo_reference, "
        "behavioural_reference, result, confidence, summary, created_at) "
        "VALUES (:id, 'strat-1', NULL, NULL, NULL, 'a', 0.5, 's', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": evaluation_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": evaluation_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()
