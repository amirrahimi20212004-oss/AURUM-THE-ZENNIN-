"""`knowledge_graph.nodes`/`.edges` primitive tests -- "current = latest
row" collapsing, closed-vocabulary validation. Requires a real Postgres
with migrations applied.
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from aurum_core.knowledge_graph.edges import list_edges_from, list_edges_to, record_edge
from aurum_core.knowledge_graph.nodes import (
    get_latest_node,
    list_latest_nodes_by_type,
    record_node,
)

_NOW = datetime.now(UTC)


def _key() -> str:
    return f"kg-test-{uuid4().hex[:12]}"


def test_record_node_rejects_invalid_node_type() -> None:
    with pytest.raises(ValueError, match="node_type"):
        record_node(
            node_type="not_a_real_type",  # type: ignore[arg-type]
            node_key=_key(),
            payload={},
            source_module="test",
            source_ref="test",
            sync_run_id="test-run",
            synced_at=_NOW,
        )


def test_record_node_rejects_empty_node_key() -> None:
    with pytest.raises(ValueError, match="node_key"):
        record_node(
            node_type="feature",
            node_key="  ",
            payload={},
            source_module="test",
            source_ref="test",
            sync_run_id="test-run",
            synced_at=_NOW,
        )


def test_get_latest_node_returns_the_most_recently_recorded_row() -> None:
    key = _key()
    record_node(
        node_type="feature",
        node_key=key,
        payload={"version": "v1"},
        source_module="test",
        source_ref="test",
        sync_run_id="run-1",
        synced_at=_NOW,
    )
    record_node(
        node_type="feature",
        node_key=key,
        payload={"version": "v2"},
        source_module="test",
        source_ref="test",
        sync_run_id="run-2",
        synced_at=_NOW,
    )
    latest = get_latest_node("feature", key)
    assert latest is not None
    assert latest.payload["version"] == "v2"
    assert latest.sync_run_id == "run-2"


def test_get_latest_node_returns_none_for_unknown_key() -> None:
    assert get_latest_node("feature", _key()) is None


def test_list_latest_nodes_by_type_collapses_to_one_row_per_key() -> None:
    key = _key()
    record_node(
        node_type="dataset",
        node_key=key,
        payload={"row_count": 1},
        source_module="test",
        source_ref="test",
        sync_run_id="run-1",
        synced_at=_NOW,
    )
    record_node(
        node_type="dataset",
        node_key=key,
        payload={"row_count": 2},
        source_module="test",
        source_ref="test",
        sync_run_id="run-2",
        synced_at=_NOW,
    )
    matching = [n for n in list_latest_nodes_by_type("dataset") if n.node_key == key]
    assert len(matching) == 1
    assert matching[0].payload["row_count"] == 2


def test_record_edge_rejects_invalid_edge_type() -> None:
    with pytest.raises(ValueError, match="edge_type"):
        record_edge(
            edge_type="not_a_real_edge",  # type: ignore[arg-type]
            from_node_type="hypothesis",
            from_node_key=_key(),
            to_node_type="feature",
            to_node_key=_key(),
            payload={},
            source_module="test",
            source_ref="test",
            sync_run_id="test-run",
            synced_at=_NOW,
        )


def test_list_edges_from_and_to_find_the_same_edge() -> None:
    from_key = _key()
    to_key = _key()
    record_edge(
        edge_type="informed_by",
        from_node_type="hypothesis",
        from_node_key=from_key,
        to_node_type="feature",
        to_node_key=to_key,
        payload={"declared_via": "test"},
        source_module="test",
        source_ref="test",
        sync_run_id="run-1",
        synced_at=_NOW,
    )
    from_matches = list_edges_from("hypothesis", from_key)
    to_matches = list_edges_to("feature", to_key)
    assert any(e.to_node_key == to_key for e in from_matches)
    assert any(e.from_node_key == from_key for e in to_matches)


def test_edge_identity_collapses_to_latest_row() -> None:
    from_key = _key()
    to_key = _key()
    record_edge(
        edge_type="correlated_with",
        from_node_type="strategy",
        from_node_key=from_key,
        to_node_type="strategy",
        to_node_key=to_key,
        payload={"correlation": "0.5"},
        source_module="test",
        source_ref="test",
        sync_run_id="run-1",
        synced_at=_NOW,
    )
    record_edge(
        edge_type="correlated_with",
        from_node_type="strategy",
        from_node_key=from_key,
        to_node_type="strategy",
        to_node_key=to_key,
        payload={"correlation": "0.9"},
        source_module="test",
        source_ref="test",
        sync_run_id="run-2",
        synced_at=_NOW,
    )
    matches = [
        e
        for e in list_edges_from("strategy", from_key)
        if e.edge_type == "correlated_with" and e.to_node_key == to_key
    ]
    assert len(matches) == 1
    assert matches[0].payload["correlation"] == "0.9"
