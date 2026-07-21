"""T-SCHEMA: proves the *existing* `aurum_research` role is genuinely
insert-only against the four new explainability tables too (docs/02
P-06/P-10). No new role/schema this milestone -- a fourth `research`
subpackage alongside `edge_lifecycle`/`opportunity_ranking`/
`autonomous_orchestrator`. Mirrors
`test_research_autonomous_orchestrator_schema_grants.py`. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_explanations() -> None:
    engine = create_engine(get_settings().research_database_url)
    explanation_id = f"grant-test-{uuid4().hex[:12]}"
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


def test_role_cannot_update_explanations() -> None:
    engine = create_engine(get_settings().research_database_url)
    explanation_id = f"grant-test-{uuid4().hex[:12]}"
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
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.explanations SET version = 2 WHERE "
                    "explanation_id = :id"
                ),
                {"id": explanation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_explanations() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.explanations"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_explanation_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    explanation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.explanation_events (explanation_id, "
                "kind, payload, recorded_at) VALUES (:id, 'ExplanationGenerated', "
                "'{}', :now)"
            ),
            {"id": explanation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT kind FROM research.explanation_events WHERE "
                "explanation_id = :id"
            ),
            {"id": explanation_id},
        ).one()
        assert row.kind == "ExplanationGenerated"
    engine.dispose()


def test_role_cannot_update_explanation_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    explanation_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.explanation_events (explanation_id, "
                "kind, payload, recorded_at) VALUES (:id, 'ExplanationGenerated', "
                "'{}', :now)"
            ),
            {"id": explanation_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.explanation_events SET kind = 'other' "
                    "WHERE explanation_id = :id"
                ),
                {"id": explanation_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_explanation_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.explanation_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_explanation_sections() -> None:
    engine = create_engine(get_settings().research_database_url)
    section_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.explanation_sections "
                "(explanation_section_id, explanation_id, section_type, "
                "content, created_at) VALUES (:id, 'e-1', 'summary', "
                '\'{"text": "hi"}\', :now)'
            ),
            {"id": section_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT section_type FROM research.explanation_sections WHERE "
                "explanation_section_id = :id"
            ),
            {"id": section_id},
        ).one()
        assert row.section_type == "summary"
    engine.dispose()


def test_role_cannot_update_explanation_sections() -> None:
    engine = create_engine(get_settings().research_database_url)
    section_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.explanation_sections "
                "(explanation_section_id, explanation_id, section_type, "
                "content, created_at) VALUES (:id, 'e-1', 'summary', "
                '\'{"text": "hi"}\', :now)'
            ),
            {"id": section_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.explanation_sections SET section_type = "
                    "'confidence' WHERE explanation_section_id = :id"
                ),
                {"id": section_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_explanation_sections() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.explanation_sections"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_explanation_evidence() -> None:
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.explanation_evidence "
                "(explanation_evidence_id, explanation_id, analysis_type, "
                "analysis_reference, contribution_score, created_at) "
                "VALUES (:id, 'e-1', 'correlation', 'ref-1', 0.5, :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT analysis_type FROM research.explanation_evidence WHERE "
                "explanation_evidence_id = :id"
            ),
            {"id": evidence_id},
        ).one()
        assert row.analysis_type == "correlation"
    engine.dispose()


def test_role_cannot_update_explanation_evidence() -> None:
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.explanation_evidence "
                "(explanation_evidence_id, explanation_id, analysis_type, "
                "analysis_reference, contribution_score, created_at) "
                "VALUES (:id, 'e-1', 'correlation', 'ref-1', 0.5, :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.explanation_evidence SET "
                    "contribution_score = 0.9 WHERE explanation_evidence_id = :id"
                ),
                {"id": evidence_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_explanation_evidence() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.explanation_evidence"))
        connection.commit()
    engine.dispose()


# --- Cross-schema isolation -------------------------------------------------


def test_research_role_cannot_read_edge_schema() -> None:
    """Unchanged from Milestone 44/45/46 -- `aurum_research` genuinely
    has no access to the pre-existing `edge` schema (Milestone 16/17)."""
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM edge.edge_observations"))
    engine.dispose()


def test_research_role_cannot_read_decision_engine_schema() -> None:
    """Unchanged from every prior milestone extending an existing
    schema -- the `aurum_research` role's own schema-isolation boundary
    is untouched."""
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM decision_engine.decisions"))
    engine.dispose()


def test_decision_engine_role_cannot_read_explanations_table() -> None:
    """The reverse boundary: `decision_engine`'s own role must not gain
    access to the new `explanations` table either -- schema isolation
    is bidirectional and this milestone adds no new exception."""
    engine = create_engine(get_settings().decision_engine_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research.explanations"))
    engine.dispose()
