"""Migration `0037` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_strategy_evolution_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_alpha_candidates_rejects_duplicate_alpha_candidate_id() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    candidate_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO alpha_discovery.alpha_candidates "
        "(alpha_candidate_id, name, source_strategy, source_hypothesis, "
        "source_relationship, experiment_id, signal_type, notes, created_at) "
        "VALUES (:id, 'n', NULL, NULL, NULL, NULL, 'momentum', NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": candidate_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": candidate_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_alpha_candidate_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    candidate_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO alpha_discovery.alpha_candidate_events "
        "(alpha_candidate_id, kind, payload, recorded_at) "
        "VALUES (:id, 'DISCOVERED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": candidate_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": candidate_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_alpha_evidence_rejects_duplicate_evidence_id() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    evidence_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO alpha_discovery.alpha_evidence "
        "(evidence_id, alpha_candidate_id, evidence_type, reference, summary, "
        "created_at) "
        "VALUES (:id, 'cand-1', 'market_universe', 'ref-1', 's', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_alpha_assessments_rejects_duplicate_assessment_id() -> None:
    engine = create_engine(get_settings().alpha_discovery_database_url)
    assessment_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO alpha_discovery.alpha_assessments "
        "(assessment_id, alpha_candidate_id, validation_reference, "
        "monte_carlo_reference, behavioural_reference, assessment_result, "
        "confidence, summary, created_at) "
        "VALUES (:id, 'cand-1', NULL, NULL, NULL, 'a', 0.5, 's', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": assessment_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": assessment_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()
