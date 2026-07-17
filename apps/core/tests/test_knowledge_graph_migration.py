"""Migration test for the `knowledge_graph` schema (migration 0027):
proves `kg_nodes.id`/`kg_edges.id` autoincrement and
`kg_sync_runs.sync_run_id`'s primary-key uniqueness are real, DB-
enforced facts. Mirrors `test_portfolio_migration.py`. Requires a real
Postgres with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from aurum_core.common.config import get_settings


def test_kg_nodes_id_autoincrements_across_inserts() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    node_key = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO knowledge_graph.kg_nodes "
        "(node_type, node_key, payload, source_module, source_ref, sync_run_id, synced_at) "
        "VALUES ('feature', :node_key, '{}', 'test', 'test', 'test-run', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(
            insert, {"node_key": node_key, "now": now}
        ).scalar_one()
        second_id = connection.execute(
            insert, {"node_key": node_key, "now": now}
        ).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_kg_edges_id_autoincrements_across_inserts() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    key = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO knowledge_graph.kg_edges "
        "(edge_type, from_node_type, from_node_key, to_node_type, to_node_key, "
        "payload, source_module, source_ref, sync_run_id, synced_at) "
        "VALUES ('tested_by', 'hypothesis', :key, 'experiment', :key, "
        "'{}', 'test', 'test', 'test-run', :now) RETURNING id"
    )
    with engine.connect() as connection:
        now = datetime.now(UTC)
        first_id = connection.execute(insert, {"key": key, "now": now}).scalar_one()
        second_id = connection.execute(insert, {"key": key, "now": now}).scalar_one()
        connection.commit()
        assert second_id > first_id
    engine.dispose()


def test_kg_sync_runs_rejects_duplicate_sync_run_id() -> None:
    engine = create_engine(get_settings().knowledge_graph_database_url)
    sync_run_id = f"migration-test-{uuid4().hex[:12]}"
    insert = text(
        "INSERT INTO knowledge_graph.kg_sync_runs "
        "(sync_run_id, triggered_by, started_at, completed_at, sources_synced, "
        "node_count, edge_count) "
        "VALUES (:sync_run_id, 'test', :now, :now, '[]', 0, 0)"
    )
    with engine.connect() as connection:
        connection.execute(
            insert, {"sync_run_id": sync_run_id, "now": datetime.now(UTC)}
        )
        connection.commit()
        with pytest.raises(IntegrityError):
            connection.execute(
                insert, {"sync_run_id": sync_run_id, "now": datetime.now(UTC)}
            )
            connection.commit()
    engine.dispose()
