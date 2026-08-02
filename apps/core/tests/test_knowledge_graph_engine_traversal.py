"""Traversal (`docs/79` §10, ADR-0063) -- BFS, DFS, topological order,
cycle detection, SCC, shortest path, reachability, ancestors/
descendants."""

from datetime import UTC, datetime

import pytest

from aurum_core.knowledge_graph_engine.edges import build_edge
from aurum_core.knowledge_graph_engine.graph import Graph, build_graph
from aurum_core.knowledge_graph_engine.nodes import build_node
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.relationships import build_relationship
from aurum_core.knowledge_graph_engine.traversal import (
    GraphCycleError,
    Traversal,
    UnknownNodeError,
    ancestors,
    bfs,
    descendants,
    dfs,
    find_cycle,
    has_cycle,
    is_reachable,
    shortest_path,
    strongly_connected_components,
    topological_order,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)
REL = build_relationship("r")


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


def _graph(node_ids: str, edge_pairs: tuple[tuple[str, str, str], ...]) -> Graph:
    nodes = [build_node(id=n, label="n", provenance=_prov()) for n in node_ids]
    edges = [
        build_edge(
            id=eid, relationship=REL, source_id=src, target_id=tgt, provenance=_prov()
        )
        for eid, src, tgt in edge_pairs
    ]
    return build_graph(nodes=nodes, edges=edges)


EMPTY = _graph("", ())
SINGLE = _graph("a", ())
CHAIN = _graph("abcd", (("e1", "a", "b"), ("e2", "b", "c"), ("e3", "c", "d")))
DAG_DIAMOND = _graph(
    "abcd", (("e1", "a", "b"), ("e2", "a", "c"), ("e3", "b", "d"), ("e4", "c", "d"))
)
SELF_LOOP = _graph("x", (("e1", "x", "x"),))
CYCLE_3 = _graph("abcd", (("e1", "a", "b"), ("e2", "b", "c"), ("e3", "c", "a")))
DISCONNECTED = _graph("abcd", (("e1", "a", "b"),))
BRIDGED_SCC = _graph(
    "abcdef",
    (
        ("e1", "a", "b"),
        ("e2", "b", "c"),
        ("e3", "c", "a"),
        ("e4", "c", "d"),
        ("e5", "d", "e"),
        ("e6", "e", "f"),
        ("e7", "f", "e"),
    ),
)


# --- bfs -----------------------------------------------------------------------------------


def test_bfs_visits_reachable_nodes_in_breadth_first_order() -> None:
    assert bfs(CHAIN, "a").visited_order == ("a", "b", "c", "d")


def test_bfs_single_node_no_edges() -> None:
    assert bfs(SINGLE, "a").visited_order == ("a",)


def test_bfs_does_not_visit_unreachable_nodes() -> None:
    assert bfs(DISCONNECTED, "c").visited_order == ("c",)


def test_bfs_diamond_visits_each_node_once() -> None:
    result = bfs(DAG_DIAMOND, "a").visited_order
    assert set(result) == {"a", "b", "c", "d"}
    assert len(result) == 4


def test_bfs_self_loop_does_not_hang() -> None:
    assert bfs(SELF_LOOP, "x").visited_order == ("x",)


def test_bfs_cycle_does_not_hang() -> None:
    assert set(bfs(CYCLE_3, "a").visited_order) == {"a", "b", "c"}


def test_bfs_raises_for_unknown_start_node() -> None:
    with pytest.raises(UnknownNodeError):
        bfs(CHAIN, "nonexistent")


def test_bfs_returns_a_traversal_object() -> None:
    result = bfs(CHAIN, "a")
    assert isinstance(result, Traversal)
    assert result.strategy == "bfs"
    assert result.start_node_id == "a"


def test_bfs_is_deterministic() -> None:
    assert bfs(DAG_DIAMOND, "a") == bfs(DAG_DIAMOND, "a")


def test_bfs_empty_graph_raises() -> None:
    with pytest.raises(UnknownNodeError):
        bfs(EMPTY, "a")


# --- dfs -----------------------------------------------------------------------------------


def test_dfs_visits_reachable_nodes() -> None:
    assert set(dfs(CHAIN, "a").visited_order) == {"a", "b", "c", "d"}


def test_dfs_starts_with_the_start_node() -> None:
    assert dfs(CHAIN, "a").visited_order[0] == "a"


def test_dfs_single_node_no_edges() -> None:
    assert dfs(SINGLE, "a").visited_order == ("a",)


def test_dfs_self_loop_does_not_hang() -> None:
    assert dfs(SELF_LOOP, "x").visited_order == ("x",)


def test_dfs_cycle_does_not_hang() -> None:
    assert set(dfs(CYCLE_3, "a").visited_order) == {"a", "b", "c"}


def test_dfs_raises_for_unknown_start_node() -> None:
    with pytest.raises(UnknownNodeError):
        dfs(CHAIN, "nonexistent")


def test_dfs_returns_a_traversal_object() -> None:
    result = dfs(CHAIN, "a")
    assert isinstance(result, Traversal)
    assert result.strategy == "dfs"


def test_dfs_is_deterministic() -> None:
    assert dfs(DAG_DIAMOND, "a") == dfs(DAG_DIAMOND, "a")


def test_dfs_visits_each_node_at_most_once() -> None:
    result = dfs(DAG_DIAMOND, "a").visited_order
    assert len(result) == len(set(result))


def test_dfs_deep_chain_does_not_hit_recursion_limit() -> None:
    """Iterative, not recursive -- a chain deeper than Python's default
    recursion limit must still complete."""
    n = 3000
    nodes = [build_node(id=f"n{i}", label="n", provenance=_prov()) for i in range(n)]
    edges = [
        build_edge(
            id=f"e{i}",
            relationship=REL,
            source_id=f"n{i}",
            target_id=f"n{i + 1}",
            provenance=_prov(),
        )
        for i in range(n - 1)
    ]
    deep_chain = build_graph(nodes=nodes, edges=edges)
    result = dfs(deep_chain, "n0")
    assert len(result.visited_order) == n


# --- topological_order -----------------------------------------------------------------------


def test_topological_order_respects_edge_direction() -> None:
    order = topological_order(CHAIN).visited_order
    assert order.index("a") < order.index("b") < order.index("c") < order.index("d")


def test_topological_order_diamond_respects_all_edges() -> None:
    order = topological_order(DAG_DIAMOND).visited_order
    assert order.index("a") < order.index("b")
    assert order.index("a") < order.index("c")
    assert order.index("b") < order.index("d")
    assert order.index("c") < order.index("d")


def test_topological_order_empty_graph() -> None:
    assert topological_order(EMPTY).visited_order == ()


def test_topological_order_single_node() -> None:
    assert topological_order(SINGLE).visited_order == ("a",)


def test_topological_order_raises_for_a_cycle() -> None:
    with pytest.raises(GraphCycleError):
        topological_order(CYCLE_3)


def test_topological_order_raises_for_a_self_loop() -> None:
    with pytest.raises(GraphCycleError):
        topological_order(SELF_LOOP)


def test_topological_order_is_deterministic() -> None:
    assert topological_order(DAG_DIAMOND) == topological_order(DAG_DIAMOND)


def test_topological_order_start_node_id_is_none() -> None:
    assert topological_order(CHAIN).start_node_id is None


def test_topological_order_breaks_ties_by_node_id() -> None:
    """Two nodes with no ordering constraint between them -- the
    lexicographically smaller id is always processed first."""
    two_roots = _graph("ba", ())
    assert topological_order(two_roots).visited_order == ("a", "b")


# --- find_cycle / has_cycle -----------------------------------------------------------------


def test_find_cycle_none_for_a_dag() -> None:
    assert find_cycle(CHAIN) is None
    assert find_cycle(DAG_DIAMOND) is None


def test_find_cycle_none_for_empty_graph() -> None:
    assert find_cycle(EMPTY) is None


def test_find_cycle_detects_a_self_loop() -> None:
    cycle = find_cycle(SELF_LOOP)
    assert cycle == ("x", "x")


def test_find_cycle_detects_a_three_node_cycle() -> None:
    cycle = find_cycle(CYCLE_3)
    assert cycle is not None
    assert cycle[0] == cycle[-1]
    assert set(cycle[:-1]) == {"a", "b", "c"}


def test_find_cycle_in_a_graph_with_a_dag_prefix() -> None:
    """The cycle is not at the start of canonical node order -- must
    still be found."""
    mixed = _graph(
        "abcde",
        (("e1", "a", "b"), ("e2", "c", "d"), ("e3", "d", "e"), ("e4", "e", "c")),
    )
    cycle = find_cycle(mixed)
    assert cycle is not None
    assert set(cycle[:-1]) == {"c", "d", "e"}


def test_find_cycle_is_deterministic() -> None:
    assert find_cycle(CYCLE_3) == find_cycle(CYCLE_3)


def test_has_cycle_true() -> None:
    assert has_cycle(CYCLE_3) is True
    assert has_cycle(SELF_LOOP) is True


def test_has_cycle_false() -> None:
    assert has_cycle(CHAIN) is False
    assert has_cycle(EMPTY) is False
    assert has_cycle(DAG_DIAMOND) is False


# --- strongly_connected_components -----------------------------------------------------------


def test_scc_empty_graph() -> None:
    assert strongly_connected_components(EMPTY) == ()


def test_scc_single_node() -> None:
    assert strongly_connected_components(SINGLE) == (("a",),)


def test_scc_dag_every_node_its_own_component() -> None:
    components = strongly_connected_components(CHAIN)
    assert components == (("a",), ("b",), ("c",), ("d",))


def test_scc_three_node_cycle_forms_one_component() -> None:
    components = strongly_connected_components(CYCLE_3)
    assert ("a", "b", "c") in components
    assert ("d",) in components


def test_scc_self_loop_forms_one_component() -> None:
    assert strongly_connected_components(SELF_LOOP) == (("x",),)


def test_scc_bridged_graph_finds_all_components() -> None:
    components = strongly_connected_components(BRIDGED_SCC)
    assert set(components) == {("a", "b", "c"), ("d",), ("e", "f")}


def test_scc_every_node_appears_in_exactly_one_component() -> None:
    components = strongly_connected_components(BRIDGED_SCC)
    all_ids = [node_id for component in components for node_id in component]
    assert sorted(all_ids) == sorted(node.id for node in BRIDGED_SCC.nodes)


def test_scc_is_deterministic() -> None:
    assert strongly_connected_components(BRIDGED_SCC) == strongly_connected_components(
        BRIDGED_SCC
    )


def test_scc_components_ordered_by_smallest_member() -> None:
    components = strongly_connected_components(BRIDGED_SCC)
    assert [c[0] for c in components] == sorted(c[0] for c in components)


# --- shortest_path / is_reachable -------------------------------------------------------------


def test_shortest_path_along_a_chain() -> None:
    assert shortest_path(CHAIN, "a", "d") == ("a", "b", "c", "d")


def test_shortest_path_same_start_and_end() -> None:
    assert shortest_path(CHAIN, "a", "a") == ("a",)


def test_shortest_path_prefers_the_shorter_route() -> None:
    with_shortcut = _graph(
        "abcd", (("e1", "a", "b"), ("e2", "b", "c"), ("e3", "c", "d"), ("e4", "a", "d"))
    )
    assert shortest_path(with_shortcut, "a", "d") == ("a", "d")


def test_shortest_path_none_when_unreachable() -> None:
    assert shortest_path(DISCONNECTED, "c", "a") is None


def test_shortest_path_raises_for_unknown_start() -> None:
    with pytest.raises(UnknownNodeError):
        shortest_path(CHAIN, "nonexistent", "a")


def test_shortest_path_raises_for_unknown_end() -> None:
    with pytest.raises(UnknownNodeError):
        shortest_path(CHAIN, "a", "nonexistent")


def test_shortest_path_is_deterministic() -> None:
    assert shortest_path(DAG_DIAMOND, "a", "d") == shortest_path(DAG_DIAMOND, "a", "d")


def test_shortest_path_wrong_direction_is_none() -> None:
    assert shortest_path(CHAIN, "d", "a") is None


def test_is_reachable_true() -> None:
    assert is_reachable(CHAIN, "a", "d") is True


def test_is_reachable_false() -> None:
    assert is_reachable(CHAIN, "d", "a") is False


def test_is_reachable_self() -> None:
    assert is_reachable(CHAIN, "a", "a") is True


# --- descendants / ancestors -------------------------------------------------------------------


def test_descendants_of_a_chain_start() -> None:
    assert descendants(CHAIN, "a") == ("b", "c", "d")


def test_descendants_of_a_sink_is_empty() -> None:
    assert descendants(CHAIN, "d") == ()


def test_descendants_excludes_self_when_acyclic() -> None:
    assert "a" not in descendants(CHAIN, "a")


def test_descendants_includes_self_on_a_genuine_cycle() -> None:
    assert "a" in descendants(CYCLE_3, "a")


def test_descendants_self_loop_includes_self() -> None:
    assert descendants(SELF_LOOP, "x") == ("x",)


def test_descendants_raises_for_unknown_node() -> None:
    with pytest.raises(UnknownNodeError):
        descendants(CHAIN, "nonexistent")


def test_descendants_diamond_reaches_every_downstream_node_once() -> None:
    assert descendants(DAG_DIAMOND, "a") == ("b", "c", "d")


def test_ancestors_of_a_chain_end() -> None:
    assert ancestors(CHAIN, "d") == ("a", "b", "c")


def test_ancestors_of_a_source_is_empty() -> None:
    assert ancestors(CHAIN, "a") == ()


def test_ancestors_excludes_self_when_acyclic() -> None:
    assert "d" not in ancestors(CHAIN, "d")


def test_ancestors_includes_self_on_a_genuine_cycle() -> None:
    assert "a" in ancestors(CYCLE_3, "a")


def test_ancestors_raises_for_unknown_node() -> None:
    with pytest.raises(UnknownNodeError):
        ancestors(CHAIN, "nonexistent")


def test_ancestors_diamond_reaches_every_upstream_node_once() -> None:
    assert ancestors(DAG_DIAMOND, "d") == ("a", "b", "c")


def test_ancestors_and_descendants_share_the_interior_of_a_chain() -> None:
    """On `a -> b -> c -> d`: `b`/`c` are both ancestors of `d` and
    descendants of `a` -- the interior nodes appear in both queries,
    even though the endpoints themselves (`a` excluded from its own
    descendants, `d` excluded from its own ancestors, absent a cycle)
    do not."""
    assert set(ancestors(CHAIN, "d")) & set(descendants(CHAIN, "a")) == {"b", "c"}
