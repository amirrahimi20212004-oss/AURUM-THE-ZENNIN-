"""`Subgraph` (`docs/79` §11, ADR-0063) -- induced and hop-bounded
graph extraction."""

from datetime import UTC, datetime

import pytest

from aurum_core.knowledge_graph_engine.edges import build_edge
from aurum_core.knowledge_graph_engine.graph import build_graph
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.relationships import build_relationship
from aurum_core.knowledge_graph_engine.subgraph import (
    Subgraph,
    extract_neighborhood,
    extract_subgraph,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)
REL = build_relationship("r")


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


def _node(node_id: str) -> Node:
    return build_node(id=node_id, label="n", provenance=_prov())


NODES = {n: _node(n) for n in "abcde"}
EDGE_AB = build_edge(
    id="e1", relationship=REL, source_id="a", target_id="b", provenance=_prov()
)
EDGE_BC = build_edge(
    id="e2", relationship=REL, source_id="b", target_id="c", provenance=_prov()
)
EDGE_CD = build_edge(
    id="e3", relationship=REL, source_id="c", target_id="d", provenance=_prov()
)
EDGE_AE = build_edge(
    id="e4", relationship=REL, source_id="a", target_id="e", provenance=_prov()
)
CHAIN_GRAPH = build_graph(
    nodes=list(NODES.values()), edges=[EDGE_AB, EDGE_BC, EDGE_CD, EDGE_AE]
)


# --- extract_subgraph --------------------------------------------------------------------


def test_extract_subgraph_includes_only_requested_nodes() -> None:
    sub = extract_subgraph(CHAIN_GRAPH, ["a", "b"])
    assert {n.id for n in sub.graph.nodes} == {"a", "b"}


def test_extract_subgraph_includes_edges_with_both_endpoints_present() -> None:
    sub = extract_subgraph(CHAIN_GRAPH, ["a", "b"])
    assert sub.graph.edges == (EDGE_AB,)


def test_extract_subgraph_drops_edges_with_only_one_endpoint_present() -> None:
    sub = extract_subgraph(CHAIN_GRAPH, ["a", "c"])
    assert sub.graph.edges == ()


def test_extract_subgraph_empty_node_ids() -> None:
    sub = extract_subgraph(CHAIN_GRAPH, [])
    assert sub.graph.nodes == ()
    assert sub.graph.edges == ()


def test_extract_subgraph_all_node_ids_reconstructs_the_whole_graph() -> None:
    sub = extract_subgraph(CHAIN_GRAPH, [n.id for n in CHAIN_GRAPH.nodes])
    assert sub.graph == CHAIN_GRAPH


def test_extract_subgraph_seed_node_ids_are_sorted() -> None:
    sub = extract_subgraph(CHAIN_GRAPH, ["c", "a", "b"])
    assert sub.seed_node_ids == ("a", "b", "c")


def test_extract_subgraph_seed_node_ids_deduplicated() -> None:
    sub = extract_subgraph(CHAIN_GRAPH, ["a", "a", "b"])
    assert sub.seed_node_ids == ("a", "b")


def test_extract_subgraph_seed_node_ids_preserved_even_if_not_present() -> None:
    """An honest record of the request, never silently filtered."""
    sub = extract_subgraph(CHAIN_GRAPH, ["a", "nonexistent"])
    assert sub.seed_node_ids == ("a", "nonexistent")
    assert {n.id for n in sub.graph.nodes} == {"a"}


def test_extract_subgraph_result_is_a_subgraph_instance() -> None:
    assert isinstance(extract_subgraph(CHAIN_GRAPH, ["a"]), Subgraph)


def test_extract_subgraph_result_graph_is_self_consistent() -> None:
    """The extracted graph passes its own referential-integrity check
    -- `build_graph` inside `extract_subgraph` would have raised
    otherwise."""
    sub = extract_subgraph(CHAIN_GRAPH, ["a", "b", "c"])
    assert sub.graph.has_node("a")
    assert all(
        sub.graph.has_node(e.source_id) and sub.graph.has_node(e.target_id)
        for e in sub.graph.edges
    )


def test_extract_subgraph_is_deterministic() -> None:
    assert extract_subgraph(CHAIN_GRAPH, ["a", "b"]) == extract_subgraph(
        CHAIN_GRAPH, ["a", "b"]
    )


# --- extract_neighborhood -----------------------------------------------------------------


def test_extract_neighborhood_hops_zero_is_just_the_node() -> None:
    sub = extract_neighborhood(CHAIN_GRAPH, "a", hops=0)
    assert {n.id for n in sub.graph.nodes} == {"a"}


def test_extract_neighborhood_hops_one() -> None:
    sub = extract_neighborhood(CHAIN_GRAPH, "a", hops=1)
    assert {n.id for n in sub.graph.nodes} == {"a", "b", "e"}


def test_extract_neighborhood_hops_two() -> None:
    sub = extract_neighborhood(CHAIN_GRAPH, "a", hops=2)
    assert {n.id for n in sub.graph.nodes} == {"a", "b", "c", "e"}


def test_extract_neighborhood_hops_three() -> None:
    sub = extract_neighborhood(CHAIN_GRAPH, "a", hops=3)
    assert {n.id for n in sub.graph.nodes} == {"a", "b", "c", "d", "e"}


def test_extract_neighborhood_large_hops_saturates_at_full_reachable_set() -> None:
    sub = extract_neighborhood(CHAIN_GRAPH, "a", hops=1000)
    assert {n.id for n in sub.graph.nodes} == {"a", "b", "c", "d", "e"}


def test_extract_neighborhood_from_a_sink_with_zero_hops() -> None:
    sub = extract_neighborhood(CHAIN_GRAPH, "d", hops=5)
    assert {n.id for n in sub.graph.nodes} == {"d"}


def test_extract_neighborhood_rejects_negative_hops() -> None:
    with pytest.raises(ValueError, match="hops"):
        extract_neighborhood(CHAIN_GRAPH, "a", hops=-1)


def test_extract_neighborhood_diamond_shortcut_uses_shortest_distance() -> None:
    """`a` reaches `c` via `a->b->c` (2 hops) or directly `a->c`;
    the shortcut must make `c` reachable at hops=1."""
    a = _node("a")
    b = _node("b")
    c = _node("c")
    edge_ab = build_edge(
        id="e1", relationship=REL, source_id="a", target_id="b", provenance=_prov()
    )
    edge_bc = build_edge(
        id="e2", relationship=REL, source_id="b", target_id="c", provenance=_prov()
    )
    edge_ac = build_edge(
        id="e3", relationship=REL, source_id="a", target_id="c", provenance=_prov()
    )
    diamond = build_graph(nodes=[a, b, c], edges=[edge_ab, edge_bc, edge_ac])
    sub = extract_neighborhood(diamond, "a", hops=1)
    assert {n.id for n in sub.graph.nodes} == {"a", "b", "c"}


def test_extract_neighborhood_result_is_deterministic() -> None:
    first = extract_neighborhood(CHAIN_GRAPH, "a", hops=2)
    second = extract_neighborhood(CHAIN_GRAPH, "a", hops=2)
    assert first == second


def test_extract_neighborhood_seed_node_ids_match_the_within_range_set() -> None:
    """`extract_neighborhood` delegates to `extract_subgraph` with
    every node found within range -- `seed_node_ids` reflects that
    full set, not just the original single starting node."""
    sub = extract_neighborhood(CHAIN_GRAPH, "a", hops=2)
    assert sub.seed_node_ids == tuple(sorted({n.id for n in sub.graph.nodes}))
