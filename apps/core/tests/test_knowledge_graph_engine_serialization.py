"""Serialization (ADR-0063 Testing list) -- every public
type in this package is a plain, frozen `dataclass` over already-
serializable fields, so Python's own `pickle` protocol round-trips
every one of them without any custom `__reduce__`/`__getstate__`. This
file proves that end-to-end for every type the milestone names, plus
the composite results real workflows actually produce.
"""

import pickle
from datetime import UTC, datetime, timedelta

from aurum_core.knowledge_graph_engine.diff import diff_graphs
from aurum_core.knowledge_graph_engine.edges import Edge, build_edge
from aurum_core.knowledge_graph_engine.graph import Graph, build_graph
from aurum_core.knowledge_graph_engine.indexing import build_index, run_indexed_query
from aurum_core.knowledge_graph_engine.merging import merge_graphs
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.properties import Attribute, Property
from aurum_core.knowledge_graph_engine.provenance import (
    Citation,
    Evidence,
    Observation,
    Provenance,
    build_provenance,
)
from aurum_core.knowledge_graph_engine.queries import build_query, run_query
from aurum_core.knowledge_graph_engine.relationships import (
    Relationship,
    build_relationship,
)
from aurum_core.knowledge_graph_engine.store import build_knowledge_store
from aurum_core.knowledge_graph_engine.subgraph import extract_subgraph
from aurum_core.knowledge_graph_engine.temporal import build_temporal_graph
from aurum_core.knowledge_graph_engine.traversal import (
    bfs,
    strongly_connected_components,
)
from aurum_core.knowledge_graph_engine.versioning import build_snapshot, build_version

NOW = datetime(2026, 1, 1, tzinfo=UTC)
REL = build_relationship("knows")


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


ALICE = build_node(
    id="alice",
    label="person",
    provenance=_prov(),
    properties=(Property(name="age", value="30"),),
)
BOB = build_node(id="bob", label="person", provenance=_prov())
EDGE_AB = build_edge(
    id="e1",
    relationship=REL,
    source_id="alice",
    target_id="bob",
    provenance=_prov(),
    attributes=(Attribute(name="since", value="2020"),),
)
GRAPH = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])


def _round_trip[T](value: T) -> T:
    result: T = pickle.loads(pickle.dumps(value))
    return result


# --- atomic vocabulary --------------------------------------------------------------------


def test_property_round_trips() -> None:
    prop = Property(name="a", value="1")
    assert _round_trip(prop) == prop


def test_attribute_round_trips() -> None:
    attribute = Attribute(name="a", value="1")
    assert _round_trip(attribute) == attribute


def test_citation_round_trips() -> None:
    citation = Citation(source_id="a", locator="b", description="c")
    assert _round_trip(citation) == citation


def test_observation_round_trips() -> None:
    observation = Observation(description="d", source_id="s", observed_at=NOW)
    assert _round_trip(observation) == observation


def test_evidence_round_trips() -> None:
    evidence = Evidence(description="d", citations=(), observations=())
    assert _round_trip(evidence) == evidence


def test_provenance_round_trips() -> None:
    provenance = _prov()
    assert _round_trip(provenance) == provenance


def test_relationship_round_trips() -> None:
    assert _round_trip(REL) == REL


# --- nodes and edges ---------------------------------------------------------------------


def test_node_round_trips() -> None:
    restored = _round_trip(ALICE)
    assert restored == ALICE
    assert isinstance(restored, Node)


def test_edge_round_trips() -> None:
    restored = _round_trip(EDGE_AB)
    assert restored == EDGE_AB
    assert isinstance(restored, Edge)


# --- graph ---------------------------------------------------------------------------------


def test_graph_round_trips() -> None:
    restored = _round_trip(GRAPH)
    assert restored == GRAPH
    assert isinstance(restored, Graph)


def test_empty_graph_round_trips() -> None:
    empty = build_graph()
    assert _round_trip(empty) == empty


def test_round_tripped_graph_is_still_usable_for_traversal() -> None:
    restored = _round_trip(GRAPH)
    assert bfs(restored, "alice").visited_order == bfs(GRAPH, "alice").visited_order


# --- subgraph, query, index, diff ---------------------------------------------------------


def test_subgraph_round_trips() -> None:
    sub = extract_subgraph(GRAPH, ["alice"])
    assert _round_trip(sub) == sub


def test_graph_query_round_trips() -> None:
    query = build_query(label="person")
    assert _round_trip(query) == query


def test_graph_index_round_trips_and_still_answers_correctly() -> None:
    index = build_index(GRAPH)
    restored = _round_trip(index)
    query = build_query(label="person")
    assert run_indexed_query(restored, query) == run_query(GRAPH, query)


def test_graph_diff_round_trips() -> None:
    other = GRAPH.with_node(build_node(id="carol", label="person", provenance=_prov()))
    diff = diff_graphs(GRAPH, other)
    assert _round_trip(diff) == diff


def test_traversal_round_trips() -> None:
    result = bfs(GRAPH, "alice")
    assert _round_trip(result) == result


# --- versioning, temporal, store ------------------------------------------------------------


def test_version_round_trips() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    assert _round_trip(version) == version


def test_snapshot_round_trips() -> None:
    version = build_version(
        version_id="v1", parent_version_id=None, created_at=NOW, description="d"
    )
    snapshot = build_snapshot(version=version, graph=GRAPH)
    assert _round_trip(snapshot) == snapshot


def test_temporal_graph_round_trips() -> None:
    history = build_temporal_graph().commit(
        GRAPH, version_id="v1", created_at=NOW, description="d"
    )
    restored = _round_trip(history)
    assert restored == history
    assert restored.at("v1") == GRAPH


def test_knowledge_store_round_trips() -> None:
    store = build_knowledge_store().commit(
        GRAPH, version_id="v1", created_at=NOW, description="d"
    )
    restored = _round_trip(store)
    assert restored == store
    assert restored.current_graph() == GRAPH


# --- merge result ------------------------------------------------------------------------


def test_merged_graph_round_trips() -> None:
    other = build_graph(
        nodes=[build_node(id="carol", label="person", provenance=_prov())]
    )
    merged = merge_graphs(GRAPH, other, merged_at=NOW + timedelta(days=1))
    assert _round_trip(merged) == merged


def test_scc_result_round_trips() -> None:
    result = strongly_connected_components(GRAPH)
    assert _round_trip(result) == result


# --- round-tripped values are usable, not just equal --------------------------------------


def test_round_tripped_node_is_usable_as_a_dict_key() -> None:
    restored = _round_trip(ALICE)
    assert {restored: "value"}[ALICE] == "value"


def test_round_tripped_graph_can_still_be_queried() -> None:
    restored = _round_trip(GRAPH)
    assert run_query(restored, build_query(label="person")) == run_query(
        GRAPH, build_query(label="person")
    )


def test_round_tripped_relation_and_node_are_distinguishable_types() -> None:
    restored_relationship = _round_trip(REL)
    restored_node = _round_trip(ALICE)
    assert isinstance(restored_relationship, Relationship)
    assert isinstance(restored_node, Node)
