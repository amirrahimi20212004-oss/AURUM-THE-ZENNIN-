"""T-SCHEMA: proves the *existing* `aurum_research` role is genuinely
insert-only against the four new edge-lifecycle tables too (docs/02
P-06/P-10). No new role/schema this milestone. Also proves the
severe-naming-collision boundary against `aurum_core.edge` (Milestone
16/17, schema `edge`, role `aurum_edge`) is a genuine schema-level
isolation, not merely a naming coincidence (ADR-0046 Context). Requires
a real Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_edges() -> None:
    engine = create_engine(get_settings().research_database_url)
    edge_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edges (edge_id, edge_type, regime_context, "
                "created_at) VALUES (:id, 'correlation', NULL, :now)"
            ),
            {"id": edge_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text("SELECT edge_type FROM research.edges WHERE edge_id = :id"),
            {"id": edge_id},
        ).one()
        assert row.edge_type == "correlation"
    engine.dispose()


def test_role_cannot_update_edges() -> None:
    engine = create_engine(get_settings().research_database_url)
    edge_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edges (edge_id, edge_type, regime_context, "
                "created_at) VALUES (:id, 'correlation', NULL, :now)"
            ),
            {"id": edge_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.edges SET edge_type = 'regime' "
                    "WHERE edge_id = :id"
                ),
                {"id": edge_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_edges() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.edges"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_edge_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    edge_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edge_events (edge_id, kind, payload, "
                "recorded_at) VALUES (:id, 'EdgeRegistered', '{}', :now)"
            ),
            {"id": edge_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text("SELECT kind FROM research.edge_events WHERE edge_id = :id"),
            {"id": edge_id},
        ).one()
        assert row.kind == "EdgeRegistered"
    engine.dispose()


def test_role_cannot_update_edge_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    edge_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edge_events (edge_id, kind, payload, "
                "recorded_at) VALUES (:id, 'EdgeRegistered', '{}', :now)"
            ),
            {"id": edge_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.edge_events SET kind = 'other' "
                    "WHERE edge_id = :id"
                ),
                {"id": edge_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_edge_events() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.edge_events"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_edge_evidence() -> None:
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edge_evidence (edge_evidence_id, edge_id, "
                "analysis_type, analysis_reference, recorded_at) "
                "VALUES (:id, 'e-1', 'correlation', 'ref-1', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT analysis_type FROM research.edge_evidence "
                "WHERE edge_evidence_id = :id"
            ),
            {"id": evidence_id},
        ).one()
        assert row.analysis_type == "correlation"
    engine.dispose()


def test_role_cannot_update_edge_evidence() -> None:
    engine = create_engine(get_settings().research_database_url)
    evidence_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edge_evidence (edge_evidence_id, edge_id, "
                "analysis_type, analysis_reference, recorded_at) "
                "VALUES (:id, 'e-1', 'correlation', 'ref-1', :now)"
            ),
            {"id": evidence_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.edge_evidence SET analysis_type = 'regime' "
                    "WHERE edge_evidence_id = :id"
                ),
                {"id": evidence_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_edge_evidence() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.edge_evidence"))
        connection.commit()
    engine.dispose()


def test_role_can_insert_and_select_edge_health() -> None:
    engine = create_engine(get_settings().research_database_url)
    health_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edge_health (edge_health_id, edge_id, "
                "health_score, confidence, stability, durability, "
                "regime_consistency, supporting_evidence_count, last_validation, "
                "version, created_at) "
                "VALUES (:id, 'e-1', 0.5, 0.5, 0.5, 0.5, 0.5, 0, :now, 1, :now)"
            ),
            {"id": health_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT health_score FROM research.edge_health "
                "WHERE edge_health_id = :id"
            ),
            {"id": health_id},
        ).one()
        assert row.health_score == 0.5
    engine.dispose()


def test_role_cannot_update_edge_health() -> None:
    engine = create_engine(get_settings().research_database_url)
    health_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO research.edge_health (edge_health_id, edge_id, "
                "health_score, confidence, stability, durability, "
                "regime_consistency, supporting_evidence_count, last_validation, "
                "version, created_at) "
                "VALUES (:id, 'e-1', 0.5, 0.5, 0.5, 0.5, 0.5, 0, :now, 1, :now)"
            ),
            {"id": health_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE research.edge_health SET health_score = 0.9 "
                    "WHERE edge_health_id = :id"
                ),
                {"id": health_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_edge_health() -> None:
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM research.edge_health"))
        connection.commit()
    engine.dispose()


# --- Cross-schema isolation against the pre-existing `edge` schema -------------------------------------------------


def test_research_role_cannot_read_edge_schema() -> None:
    """The severe naming collision (`research.edges` vs. `edge
    .edge_observations`) is not merely cosmetic -- `aurum_research`
    genuinely has no access to the pre-existing `edge` schema (Milestone
    16/17), unchanged by this milestone (ADR-0046 Context)."""
    engine = create_engine(get_settings().research_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM edge.edge_observations"))
    engine.dispose()


def test_edge_role_cannot_read_research_edges_table() -> None:
    """The reverse boundary: `aurum_edge`'s own role must not gain
    access to the new `research.edges` table either -- schema isolation
    is bidirectional and this milestone adds no new exception."""
    engine = create_engine(get_settings().edge_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM research.edges"))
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
