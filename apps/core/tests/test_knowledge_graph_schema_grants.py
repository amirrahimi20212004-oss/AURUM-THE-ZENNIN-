"""T-SCHEMA: proves the `aurum_knowledge_graph` role is genuinely
insert-only and schema-isolated at the database level (docs/02 P-06/
P-10). Mirrors `test_portfolio_schema_grants.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from aurum_core.common.config import get_settings


def test_role_can_insert_and_select_kg_nodes() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    node_key = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO knowledge_graph.kg_nodes "
                "(node_type, node_key, payload, source_module, source_ref, sync_run_id, synced_at) "
                "VALUES ('feature', :node_key, '{}', 'test', 'test', 'test-run', :now)"
            ),
            {"node_key": node_key, "now": datetime.now(UTC)},
        )
        connection.commit()
        row = connection.execute(
            text(
                "SELECT node_type FROM knowledge_graph.kg_nodes WHERE node_key = :node_key"
            ),
            {"node_key": node_key},
        ).one()
        assert row.node_type == "feature"
    engine.dispose()


def test_role_cannot_update_kg_nodes() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    node_key = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO knowledge_graph.kg_nodes "
                "(node_type, node_key, payload, source_module, source_ref, sync_run_id, synced_at) "
                "VALUES ('feature', :node_key, '{}', 'test', 'test', 'test-run', :now)"
            ),
            {"node_key": node_key, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE knowledge_graph.kg_nodes SET node_type = 'other' "
                    "WHERE node_key = :node_key"
                ),
                {"node_key": node_key},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_kg_nodes() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM knowledge_graph.kg_nodes"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_kg_edges() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    key = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO knowledge_graph.kg_edges "
                "(edge_type, from_node_type, from_node_key, to_node_type, to_node_key, "
                "payload, source_module, source_ref, sync_run_id, synced_at) "
                "VALUES ('tested_by', 'hypothesis', :key, 'experiment', :key, "
                "'{}', 'test', 'test', 'test-run', :now)"
            ),
            {"key": key, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE knowledge_graph.kg_edges SET edge_type = 'other' "
                    "WHERE from_node_key = :key"
                ),
                {"key": key},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_delete_kg_edges() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("DELETE FROM knowledge_graph.kg_edges"))
        connection.commit()
    engine.dispose()


def test_role_cannot_update_kg_sync_runs() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    sync_run_id = f"grant-test-{uuid4().hex[:12]}"
    with engine.connect() as connection:
        connection.execute(
            text(
                "INSERT INTO knowledge_graph.kg_sync_runs "
                "(sync_run_id, triggered_by, started_at, completed_at, sources_synced, "
                "node_count, edge_count) "
                "VALUES (:sync_run_id, 'test', :now, :now, '[]', 0, 0)"
            ),
            {"sync_run_id": sync_run_id, "now": datetime.now(UTC)},
        )
        connection.commit()
        with pytest.raises(ProgrammingError, match="permission denied"):
            connection.execute(
                text(
                    "UPDATE knowledge_graph.kg_sync_runs SET triggered_by = 'other' "
                    "WHERE sync_run_id = :sync_run_id"
                ),
                {"sync_run_id": sync_run_id},
            )
            connection.commit()
    engine.dispose()


def test_role_cannot_read_edge_schema() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM edge.edge_observations"))
    engine.dispose()


def test_role_cannot_read_portfolio_schema() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM portfolio.portfolio_events"))
    engine.dispose()


def test_other_roles_cannot_read_knowledge_graph_schema() -> None:
    """The reverse boundary: `portfolio`'s own role must not gain
    access to `knowledge_graph`'s tables -- schema isolation is
    bidirectional."""
    engine = create_engine(get_settings().portfolio_database_url)
    with (
        engine.connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM knowledge_graph.kg_nodes"))
    engine.dispose()
