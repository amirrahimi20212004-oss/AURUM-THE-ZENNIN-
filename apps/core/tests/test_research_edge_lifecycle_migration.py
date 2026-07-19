"""Migration `0046` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_analytics_regime_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_edges_rejects_duplicate_edge_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    edge_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.edges (edge_id, edge_type, regime_context, created_at) "
        "VALUES (:id, 'correlation', NULL, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": edge_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": edge_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_edge_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().research_database_url)
    edge_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.edge_events (edge_id, kind, payload, recorded_at) "
        "VALUES (:id, 'EdgeRegistered', '{}', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(insert, {"id": edge_id, "now": now}).scalar_one()
        second_id = connection.execute(insert, {"id": edge_id, "now": now}).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_edge_evidence_rejects_duplicate_edge_evidence_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.edge_evidence "
        "(edge_evidence_id, edge_id, analysis_type, analysis_reference, recorded_at) "
        "VALUES (:id, 'e-1', 'correlation', 'ref-1', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_edge_health_rejects_duplicate_edge_health_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    health_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.edge_health "
        "(edge_health_id, edge_id, health_score, confidence, stability, durability, "
        "regime_consistency, supporting_evidence_count, last_validation, version, "
        "created_at) "
        "VALUES (:id, 'e-1', 0.5, 0.5, 0.5, 0.5, 0.5, 0, :now, 1, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": health_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": health_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_edges_accepts_null_regime_context() -> None:
    engine = create_engine(get_settings().research_database_url)
    edge_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edges (edge_id, edge_type, regime_context, "
                "created_at) VALUES (:id, 'regime', NULL, :now)"
            ),
            {"id": edge_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text("SELECT regime_context FROM research.edges WHERE edge_id = :id"),
            {"id": edge_id},
        ).one()
        assert row.regime_context is None
    engine.dispose()


def test_edges_accepts_non_null_regime_context() -> None:
    engine = create_engine(get_settings().research_database_url)
    edge_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edges (edge_id, edge_type, regime_context, "
                "created_at) VALUES (:id, 'regime', 'trending', :now)"
            ),
            {"id": edge_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text("SELECT regime_context FROM research.edges WHERE edge_id = :id"),
            {"id": edge_id},
        ).one()
        assert row.regime_context == "trending"
    engine.dispose()
