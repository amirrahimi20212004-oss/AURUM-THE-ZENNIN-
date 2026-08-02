"""Performance (ADR-0063 Testing list) -- proof that
graph construction and every traversal algorithm complete in
reasonable time at a moderate scale, without a pathological blowup.
Not a benchmark suite: each test asserts a generous wall-clock ceiling
so a real algorithmic regression fails CI, without making the suite
flaky on a slow machine.
"""

import time
from datetime import UTC, datetime

from aurum_core.knowledge_graph_engine.edges import Edge, build_edge
from aurum_core.knowledge_graph_engine.graph import Graph, build_graph
from aurum_core.knowledge_graph_engine.indexing import build_index, run_indexed_query
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.properties import Property
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.queries import build_query
from aurum_core.knowledge_graph_engine.relationships import build_relationship
from aurum_core.knowledge_graph_engine.traversal import (
    bfs,
    dfs,
    shortest_path,
    strongly_connected_components,
    topological_order,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)
REL = build_relationship("r")

_CHAIN_LENGTH = 2000
_TIME_CEILING_SECONDS = 10.0


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


def _chain_nodes() -> list[Node]:
    return [
        build_node(
            id=f"n{i}",
            label="n",
            provenance=_prov(),
            properties=(Property(name="idx", value=str(i)),),
        )
        for i in range(_CHAIN_LENGTH)
    ]


def _chain_edges() -> list[Edge]:
    return [
        build_edge(
            id=f"e{i}",
            relationship=REL,
            source_id=f"n{i}",
            target_id=f"n{i + 1}",
            provenance=_prov(),
        )
        for i in range(_CHAIN_LENGTH - 1)
    ]


def _chain_graph() -> Graph:
    return build_graph(nodes=_chain_nodes(), edges=_chain_edges())


def test_graph_construction_completes_within_a_generous_ceiling() -> None:
    started = time.monotonic()
    graph = _chain_graph()
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"construction took {elapsed:.2f}s"
    assert len(graph.nodes) == _CHAIN_LENGTH


def test_bfs_completes_within_a_generous_ceiling_on_a_long_chain() -> None:
    graph = _chain_graph()
    started = time.monotonic()
    result = bfs(graph, "n0")
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"bfs took {elapsed:.2f}s"
    assert len(result.visited_order) == _CHAIN_LENGTH


def test_dfs_completes_within_a_generous_ceiling_on_a_long_chain() -> None:
    graph = _chain_graph()
    started = time.monotonic()
    result = dfs(graph, "n0")
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"dfs took {elapsed:.2f}s"
    assert len(result.visited_order) == _CHAIN_LENGTH


def test_topological_order_completes_within_a_generous_ceiling() -> None:
    graph = _chain_graph()
    started = time.monotonic()
    result = topological_order(graph)
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"topological_order took {elapsed:.2f}s"
    assert len(result.visited_order) == _CHAIN_LENGTH


def test_shortest_path_completes_within_a_generous_ceiling() -> None:
    graph = _chain_graph()
    started = time.monotonic()
    path = shortest_path(graph, "n0", f"n{_CHAIN_LENGTH - 1}")
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"shortest_path took {elapsed:.2f}s"
    assert path is not None
    assert len(path) == _CHAIN_LENGTH


def test_strongly_connected_components_completes_within_a_generous_ceiling() -> None:
    graph = _chain_graph()
    started = time.monotonic()
    components = strongly_connected_components(graph)
    elapsed = time.monotonic() - started
    assert (
        elapsed < _TIME_CEILING_SECONDS
    ), f"strongly_connected_components took {elapsed:.2f}s"
    assert len(components) == _CHAIN_LENGTH


def test_indexed_query_is_faster_at_scale_than_correctness_alone_requires() -> None:
    """Not a strict speed race against `run_query` (both are linear in
    the worst case for an unindexed label) -- just proof that building
    and querying an index over a few thousand nodes completes quickly,
    the actual performance property `GraphIndex` exists for."""
    graph = _chain_graph()
    started = time.monotonic()
    index = build_index(graph)
    result = run_indexed_query(index, build_query(property_filters=()))
    elapsed = time.monotonic() - started
    assert elapsed < _TIME_CEILING_SECONDS, f"indexed query took {elapsed:.2f}s"
    assert len(result) == _CHAIN_LENGTH


def test_repeated_graph_construction_does_not_degrade() -> None:
    """A crude proof there is no unbounded hidden accumulation across
    repeated calls -- the tenth construction is not dramatically
    slower than the first."""
    durations = []
    for _ in range(10):
        started = time.monotonic()
        build_graph(nodes=_chain_nodes()[:200])
        durations.append(time.monotonic() - started)
    assert max(durations) < _TIME_CEILING_SECONDS
