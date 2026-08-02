"""Dependency tracking (`docs/79` §19, ADR-0063) -- walking
`Provenance.derived_from` chains, distinct from graph-edge traversal."""

from datetime import UTC, datetime

from aurum_core.knowledge_graph_engine.dependencies import (
    dependency_closure,
    dependents_closure,
)
from aurum_core.knowledge_graph_engine.graph import build_graph
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.provenance import build_provenance

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _node(node_id: str, *, derived_from: tuple[str, ...] = ()) -> Node:
    provenance = build_provenance(
        origin="test", created_at=NOW, source_id="test", derived_from=derived_from
    )
    return build_node(id=node_id, label="n", provenance=provenance)


# a chain: c derived from b, b derived from a (a is an originating fact)
A = _node("a")
B = _node("b", derived_from=("a",))
C = _node("c", derived_from=("b",))
CHAIN_GRAPH = build_graph(nodes=[A, B, C])

# d derived from both a and an external (not-in-graph) reference
D = _node("d", derived_from=("a", "external-ref"))
WITH_EXTERNAL = build_graph(nodes=[A, D])


# --- dependency_closure --------------------------------------------------------------------


def test_dependency_closure_of_an_originating_fact_is_empty() -> None:
    assert dependency_closure(CHAIN_GRAPH, "a") == ()


def test_dependency_closure_direct_parent() -> None:
    assert dependency_closure(CHAIN_GRAPH, "b") == ("a",)


def test_dependency_closure_transitive() -> None:
    assert dependency_closure(CHAIN_GRAPH, "c") == ("a", "b")


def test_dependency_closure_of_unknown_identifier_is_empty() -> None:
    assert dependency_closure(CHAIN_GRAPH, "nonexistent") == ()


def test_dependency_closure_includes_external_references_as_leaves() -> None:
    """`derived_from` entries are not required to be node/edge ids in
    this graph -- an external reference is recorded, not walked
    further, not an error."""
    result = dependency_closure(WITH_EXTERNAL, "d")
    assert "external-ref" in result
    assert "a" in result


def test_dependency_closure_is_sorted() -> None:
    result = dependency_closure(CHAIN_GRAPH, "c")
    assert result == tuple(sorted(result))


def test_dependency_closure_is_deterministic() -> None:
    assert dependency_closure(CHAIN_GRAPH, "c") == dependency_closure(CHAIN_GRAPH, "c")


def test_dependency_closure_does_not_include_the_identifier_itself() -> None:
    assert "c" not in dependency_closure(CHAIN_GRAPH, "c")


# --- dependents_closure -------------------------------------------------------------------


def test_dependents_closure_of_a_leaf_is_empty() -> None:
    assert dependents_closure(CHAIN_GRAPH, "c") == ()


def test_dependents_closure_direct_child() -> None:
    assert dependents_closure(CHAIN_GRAPH, "b") == ("c",)


def test_dependents_closure_transitive() -> None:
    assert dependents_closure(CHAIN_GRAPH, "a") == ("b", "c")


def test_dependents_closure_of_unknown_identifier_is_empty() -> None:
    assert dependents_closure(CHAIN_GRAPH, "nonexistent") == ()


def test_dependents_closure_is_sorted() -> None:
    result = dependents_closure(CHAIN_GRAPH, "a")
    assert result == tuple(sorted(result))


def test_dependents_closure_is_deterministic() -> None:
    assert dependents_closure(CHAIN_GRAPH, "a") == dependents_closure(CHAIN_GRAPH, "a")


def test_dependents_closure_does_not_include_the_identifier_itself() -> None:
    assert "a" not in dependents_closure(CHAIN_GRAPH, "a")


def test_dependents_closure_finds_the_external_referencer() -> None:
    """`d` depends on `external-ref` -- `d` is a dependent of it, even
    though `external-ref` is not itself a node in the graph."""
    assert dependents_closure(WITH_EXTERNAL, "external-ref") == ("d",)


# --- dependency_closure and dependents_closure are mirrors -----------------------------------


def test_dependency_and_dependents_closures_are_consistent() -> None:
    """If `x` is in `dependency_closure(graph, y)`, then `y` is in
    `dependents_closure(graph, x)`, for every pair in the chain."""
    for descendant, ancestor in (("b", "a"), ("c", "a"), ("c", "b")):
        assert ancestor in dependency_closure(CHAIN_GRAPH, descendant)
        assert descendant in dependents_closure(CHAIN_GRAPH, ancestor)
