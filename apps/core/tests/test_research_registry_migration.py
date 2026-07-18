"""Migration `0035` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_market_universe_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_experiments_rejects_duplicate_experiment_id() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    experiment_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research_registry.experiments "
        "(experiment_id, experiment_name, experiment_type, source_module, "
        "related_hypothesis, related_relationship, related_strategy, "
        "dataset_reference, parameter_reference, notes, created_at) "
        "VALUES (:id, 'n', 'x', 'hypothesis_engine', NULL, NULL, NULL, NULL, NULL, "
        "NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": experiment_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": experiment_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_experiment_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    experiment_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research_registry.experiment_events "
        "(experiment_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": experiment_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": experiment_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_experiment_results_rejects_duplicate_result_id() -> None:
    engine = create_engine(get_settings().research_registry_database_url)
    result_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research_registry.experiment_results "
        "(result_id, experiment_id, outcome, confidence, validation_status, "
        "summary, evidence_references, created_at) "
        "VALUES (:id, 'exp-1', 'a', 0.5, 'x', 's', '[]', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": result_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": result_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()
