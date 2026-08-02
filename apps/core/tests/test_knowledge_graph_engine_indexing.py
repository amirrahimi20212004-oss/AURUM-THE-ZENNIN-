"""`GraphIndex` (`docs/79` §13, ADR-0063) -- the performance-oriented
counterpart to `queries.run_query`'s linear scan."""

from datetime import UTC, datetime

from aurum_core.knowledge_graph_engine.graph import build_graph
from aurum_core.knowledge_graph_engine.indexing import (
    GraphIndex,
    build_index,
    run_indexed_query,
)
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.properties import Property
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.queries import (
    PropertyFilter,
    build_query,
    run_query,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


def _node(node_id: str, label: str, **props: str) -> Node:
    properties = tuple(Property(name=k, value=v) for k, v in props.items())
    return build_node(
        id=node_id, label=label, provenance=_prov(), properties=properties
    )


ALICE = _node("alice", "person", age="30", city="paris")
BOB = _node("bob", "person", age="25", city="london")
ACME = _node("acme", "company", city="paris")
GRAPH = build_graph(nodes=[ALICE, BOB, ACME])


# --- build_index -----------------------------------------------------------------------


def test_build_index_returns_a_graph_index() -> None:
    assert isinstance(build_index(GRAPH), GraphIndex)


def test_build_index_holds_the_source_graph() -> None:
    index = build_index(GRAPH)
    assert index.graph == GRAPH


def test_node_ids_for_label() -> None:
    index = build_index(GRAPH)
    assert set(index.node_ids_for_label("person")) == {"alice", "bob"}


def test_node_ids_for_label_unknown_returns_empty() -> None:
    index = build_index(GRAPH)
    assert index.node_ids_for_label("nonexistent") == ()


def test_node_ids_for_label_is_sorted() -> None:
    index = build_index(GRAPH)
    assert index.node_ids_for_label("person") == ("alice", "bob")


def test_node_ids_for_property() -> None:
    index = build_index(GRAPH)
    assert set(index.node_ids_for_property("city", "paris")) == {"alice", "acme"}


def test_node_ids_for_property_unknown_returns_empty() -> None:
    index = build_index(GRAPH)
    assert index.node_ids_for_property("nonexistent", "x") == ()


def test_node_ids_for_property_wrong_value_returns_empty() -> None:
    index = build_index(GRAPH)
    assert index.node_ids_for_property("city", "berlin") == ()


def test_build_index_on_empty_graph() -> None:
    index = build_index(build_graph())
    assert index.node_ids_for_label("anything") == ()


# --- run_indexed_query cross-checked against run_query -------------------------------------


def test_run_indexed_query_matches_run_query_no_filters() -> None:
    index = build_index(GRAPH)
    query = build_query()
    assert run_indexed_query(index, query) == run_query(GRAPH, query)


def test_run_indexed_query_matches_run_query_by_label() -> None:
    index = build_index(GRAPH)
    query = build_query(label="person")
    assert run_indexed_query(index, query) == run_query(GRAPH, query)


def test_run_indexed_query_matches_run_query_by_property() -> None:
    index = build_index(GRAPH)
    query = build_query(property_filters=(PropertyFilter(name="city", value="paris"),))
    assert run_indexed_query(index, query) == run_query(GRAPH, query)


def test_run_indexed_query_matches_run_query_by_label_and_property() -> None:
    index = build_index(GRAPH)
    query = build_query(
        label="person", property_filters=(PropertyFilter(name="city", value="paris"),)
    )
    assert run_indexed_query(index, query) == run_query(GRAPH, query)


def test_run_indexed_query_matches_run_query_no_matches() -> None:
    index = build_index(GRAPH)
    query = build_query(label="nonexistent")
    assert run_indexed_query(index, query) == run_query(GRAPH, query) == ()


def test_run_indexed_query_matches_run_query_unknown_label_with_property_filter() -> (
    None
):
    index = build_index(GRAPH)
    query = build_query(
        label="nonexistent",
        property_filters=(PropertyFilter(name="city", value="paris"),),
    )
    assert run_indexed_query(index, query) == run_query(GRAPH, query) == ()


def test_run_indexed_query_is_deterministic() -> None:
    index = build_index(GRAPH)
    query = build_query(label="person")
    assert run_indexed_query(index, query) == run_indexed_query(index, query)


def test_run_indexed_query_result_is_canonically_ordered() -> None:
    index = build_index(GRAPH)
    result = run_indexed_query(index, build_query(label="person"))
    assert [n.id for n in result] == sorted(n.id for n in result)


def test_run_indexed_query_on_empty_graph() -> None:
    index = build_index(build_graph())
    assert run_indexed_query(index, build_query()) == ()
