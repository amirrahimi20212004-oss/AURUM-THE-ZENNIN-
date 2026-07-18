"""Migration `0040` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_portfolio_intelligence_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_decisions_rejects_duplicate_decision_id() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    decision_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO decision_engine.decisions "
        "(decision_id, decision_name, decision_type, priority, "
        "overall_confidence, evidence_grade, notes, created_at) "
        "VALUES (:id, 'n', 'x', 1, 0.5, 'grade_b', NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": decision_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": decision_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_decision_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    decision_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO decision_engine.decision_events "
        "(decision_id, kind, payload, recorded_at) "
        "VALUES (:id, 'CREATED', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": decision_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": decision_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_decision_evidence_rejects_duplicate_evidence_id() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    evidence_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO decision_engine.decision_evidence "
        "(evidence_id, decision_id, source_module, source_reference, "
        "evidence_type, weight, created_at) "
        "VALUES (:id, 'dec-1', 'alpha_discovery', 'ref-1', 'signal_strength', "
        "0.8, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_decision_recommendations_rejects_duplicate_recommendation_id() -> None:
    engine = create_engine(get_settings().decision_engine_database_url)
    recommendation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO decision_engine.decision_recommendations "
        "(recommendation_id, decision_id, portfolio_id, alpha_candidate_id, "
        "strategy_id, recommendation, suggested_allocation, notes, created_at) "
        "VALUES (:id, 'dec-1', NULL, 'alpha-1', NULL, 'increase', 5.0, NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": recommendation_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"id": recommendation_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()
