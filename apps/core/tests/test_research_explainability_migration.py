"""Migration `0049` idempotency/uniqueness proofs. Requires a real
Postgres with migrations applied. Mirrors
`test_research_autonomous_orchestrator_migration.py`.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_explanations_rejects_duplicate_explanation_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    explanation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.explanations (explanation_id, target_type, "
        "target_id, version, target_status_at_generation, created_at) "
        "VALUES (:id, 'edge', 'edge-1', 1, 'active', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": explanation_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": explanation_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_explanation_events_id_autoincrements() -> None:
    engine = create_engine(get_settings().research_database_url)
    explanation_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.explanation_events (explanation_id, kind, "
        "payload, recorded_at) VALUES (:id, 'ExplanationGenerated', '{}', :now) "
        "RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"id": explanation_id, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"id": explanation_id, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_explanation_sections_rejects_duplicate_explanation_section_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    section_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.explanation_sections (explanation_section_id, "
        "explanation_id, section_type, content, created_at) "
        "VALUES (:id, 'e-1', 'summary', '{\"text\": \"hi\"}', :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": section_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": section_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_explanation_evidence_rejects_duplicate_explanation_evidence_id() -> None:
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO research.explanation_evidence (explanation_evidence_id, "
        "explanation_id, analysis_type, analysis_reference, contribution_score, "
        "created_at) VALUES (:id, 'e-1', 'correlation', 'ref-1', 0.5, :now)"
    )
    with engine.connect() as connection:
        connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(insert, {"id": evidence_id, "now": datetime.now(UTC)})
            connection.commit()
    engine.dispose()


def test_explanations_accepts_arbitrary_target_type_string() -> None:
    """`target_type` has no database-level `CHECK` constraint -- closed-
    set validation happens in Python (`lifecycle.py`), not the schema,
    mirroring every prior milestone's identical convention."""
    engine = create_engine(get_settings().research_database_url)
    explanation_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.explanations (explanation_id, "
                "target_type, target_id, version, target_status_at_generation, "
                "created_at) VALUES (:id, 'edge', 'edge-1', 1, 'active', :now)"
            ),
            {"id": explanation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT target_type FROM research.explanations WHERE "
                "explanation_id = :id"
            ),
            {"id": explanation_id},
        ).one()
        assert row.target_type == "edge"
    engine.dispose()


def test_explanation_sections_content_round_trips_as_jsonb() -> None:
    engine = create_engine(get_settings().research_database_url)
    section_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.explanation_sections "
                "(explanation_section_id, explanation_id, section_type, "
                "content, created_at) VALUES (:id, 'e-1', 'health', "
                '\'{"health_score": "0.7"}\', :now)'
            ),
            {"id": section_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT content FROM research.explanation_sections WHERE "
                "explanation_section_id = :id"
            ),
            {"id": section_id},
        ).one()
        assert row.content == {"health_score": "0.7"}
    engine.dispose()


def test_explanation_evidence_contribution_score_is_numeric() -> None:
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"migration-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.explanation_evidence "
                "(explanation_evidence_id, explanation_id, analysis_type, "
                "analysis_reference, contribution_score, created_at) "
                "VALUES (:id, 'e-1', 'regime', 'ref-2', 0.875, :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT contribution_score FROM research.explanation_evidence "
                "WHERE explanation_evidence_id = :id"
            ),
            {"id": evidence_id},
        ).one()
        assert float(row.contribution_score) == 0.875
    engine.dispose()
