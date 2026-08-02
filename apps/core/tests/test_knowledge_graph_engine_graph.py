"""`Graph` (`docs/79` §9, ADR-0063) -- the immutable node/edge
collection every algorithm in this package operates over."""

import pickle
from datetime import UTC, datetime

import pytest

from aurum_core.knowledge_graph_engine.edges import Edge, build_edge
from aurum_core.knowledge_graph_engine.graph import (
    Graph,
    InvalidGraphError,
    build_graph,
)
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.properties import Attribute, Property
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.relationships import build_relationship

NOW = datetime(2026, 1, 1, tzinfo=UTC)
KNOWS = build_relationship("knows")


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


def _node(node_id: str) -> Node:
    return build_node(id=node_id, label="person", provenance=_prov())


def _edge(edge_id: str, source: str, target: str) -> Edge:
    return build_edge(
        id=edge_id,
        relationship=KNOWS,
        source_id=source,
        target_id=target,
        provenance=_prov(),
    )


ALICE = _node("alice")
BOB = _node("bob")
CAROL = _node("carol")
EDGE_AB = _edge("e1", "alice", "bob")
EDGE_BC = _edge("e2", "bob", "carol")


# --- construction and validation ----------------------------------------------------------


def test_build_graph_with_no_args_is_empty() -> None:
    graph = build_graph()
    assert graph.nodes == ()
    assert graph.edges == ()


def test_build_graph_holds_nodes_and_edges() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    assert set(graph.nodes) == {ALICE, BOB}
    assert graph.edges == (EDGE_AB,)


def test_build_graph_canonically_sorts_nodes() -> None:
    graph = build_graph(nodes=[CAROL, ALICE, BOB])
    assert [n.id for n in graph.nodes] == ["alice", "bob", "carol"]


def test_build_graph_canonically_sorts_edges() -> None:
    edge_z = _edge("z", "alice", "bob")
    edge_a = _edge("a", "alice", "bob")
    graph = build_graph(nodes=[ALICE, BOB], edges=[edge_z, edge_a])
    assert [e.id for e in graph.edges] == ["a", "z"]


def test_build_graph_rejects_duplicate_node_ids() -> None:
    other_alice = build_node(id="alice", label="robot", provenance=_prov())
    with pytest.raises(InvalidGraphError):
        build_graph(nodes=[ALICE, other_alice])


def test_build_graph_rejects_duplicate_edge_ids() -> None:
    other_edge = _edge("e1", "bob", "alice")
    with pytest.raises(InvalidGraphError):
        build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB, other_edge])


def test_build_graph_rejects_edge_with_unknown_source() -> None:
    with pytest.raises(InvalidGraphError):
        build_graph(nodes=[BOB], edges=[EDGE_AB])


def test_build_graph_rejects_edge_with_unknown_target() -> None:
    with pytest.raises(InvalidGraphError):
        build_graph(nodes=[ALICE], edges=[EDGE_AB])


def test_build_graph_accepts_a_self_loop() -> None:
    self_loop = _edge("e1", "alice", "alice")
    graph = build_graph(nodes=[ALICE], edges=[self_loop])
    assert graph.edges == (self_loop,)


# --- node_by_id / edge_by_id / has_node / has_edge ------------------------------------------


def test_node_by_id_returns_the_node() -> None:
    graph = build_graph(nodes=[ALICE, BOB])
    assert graph.node_by_id("alice") == ALICE


def test_node_by_id_returns_none_when_absent() -> None:
    graph = build_graph(nodes=[ALICE])
    assert graph.node_by_id("nonexistent") is None


def test_edge_by_id_returns_the_edge() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    assert graph.edge_by_id("e1") == EDGE_AB


def test_edge_by_id_returns_none_when_absent() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    assert graph.edge_by_id("nonexistent") is None


def test_has_node_true_and_false() -> None:
    graph = build_graph(nodes=[ALICE])
    assert graph.has_node("alice") is True
    assert graph.has_node("bob") is False


def test_has_edge_true_and_false() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    assert graph.has_edge("e1") is True
    assert graph.has_edge("e2") is False


# --- edges_from / edges_to -----------------------------------------------------------------


def test_edges_from_returns_outgoing_edges() -> None:
    graph = build_graph(nodes=[ALICE, BOB, CAROL], edges=[EDGE_AB, EDGE_BC])
    assert graph.edges_from("alice") == (EDGE_AB,)


def test_edges_from_returns_empty_for_a_sink() -> None:
    graph = build_graph(nodes=[ALICE, BOB, CAROL], edges=[EDGE_AB, EDGE_BC])
    assert graph.edges_from("carol") == ()


def test_edges_from_multiple_edges_is_canonically_ordered() -> None:
    edge_z = _edge("z", "alice", "carol")
    graph = build_graph(nodes=[ALICE, BOB, CAROL], edges=[edge_z, EDGE_AB])
    assert [e.id for e in graph.edges_from("alice")] == ["e1", "z"]


def test_edges_to_returns_incoming_edges() -> None:
    graph = build_graph(nodes=[ALICE, BOB, CAROL], edges=[EDGE_AB, EDGE_BC])
    assert graph.edges_to("bob") == (EDGE_AB,)


def test_edges_to_returns_empty_for_a_source() -> None:
    graph = build_graph(nodes=[ALICE, BOB, CAROL], edges=[EDGE_AB, EDGE_BC])
    assert graph.edges_to("alice") == ()


# --- with_node / with_edge -----------------------------------------------------------------


def test_with_node_adds_a_new_node() -> None:
    graph = build_graph(nodes=[ALICE])
    updated = graph.with_node(BOB)
    assert updated.has_node("bob")


def test_with_node_does_not_mutate_the_original() -> None:
    graph = build_graph(nodes=[ALICE])
    graph.with_node(BOB)
    assert not graph.has_node("bob")


def test_with_node_replaces_an_existing_node() -> None:
    graph = build_graph(nodes=[ALICE])
    updated_alice = ALICE.with_property(Property(name="age", value="30"))
    updated_graph = graph.with_node(updated_alice)
    assert len(updated_graph.nodes) == 1
    assert updated_graph.node_by_id("alice") == updated_alice


def test_with_edge_adds_a_new_edge() -> None:
    graph = build_graph(nodes=[ALICE, BOB])
    updated = graph.with_edge(EDGE_AB)
    assert updated.has_edge("e1")


def test_with_edge_does_not_mutate_the_original() -> None:
    graph = build_graph(nodes=[ALICE, BOB])
    graph.with_edge(EDGE_AB)
    assert not graph.has_edge("e1")


def test_with_edge_rejects_a_dangling_reference() -> None:
    graph = build_graph(nodes=[ALICE])
    with pytest.raises(InvalidGraphError):
        graph.with_edge(EDGE_AB)


def test_with_edge_replaces_an_existing_edge() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    replacement = EDGE_AB.with_attribute(Attribute(name="since", value="2020"))
    updated = graph.with_edge(replacement)
    assert len(updated.edges) == 1
    assert updated.edge_by_id("e1") == replacement


# --- without_node / without_edge ------------------------------------------------------------


def test_without_node_removes_it() -> None:
    graph = build_graph(nodes=[ALICE, BOB])
    updated = graph.without_node("bob")
    assert not updated.has_node("bob")
    assert updated.has_node("alice")


def test_without_node_cascades_to_referencing_edges() -> None:
    graph = build_graph(nodes=[ALICE, BOB, CAROL], edges=[EDGE_AB, EDGE_BC])
    updated = graph.without_node("bob")
    assert not updated.has_edge("e1")
    assert not updated.has_edge("e2")


def test_without_node_preserves_unrelated_edges() -> None:
    edge_ac = _edge("e3", "alice", "carol")
    graph = build_graph(nodes=[ALICE, BOB, CAROL], edges=[EDGE_AB, edge_ac])
    updated = graph.without_node("bob")
    assert updated.has_edge("e3")


def test_without_node_does_not_mutate_the_original() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    graph.without_node("bob")
    assert graph.has_node("bob")
    assert graph.has_edge("e1")


def test_without_edge_removes_it() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    updated = graph.without_edge("e1")
    assert not updated.has_edge("e1")


def test_without_edge_preserves_nodes() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    updated = graph.without_edge("e1")
    assert updated.has_node("alice")
    assert updated.has_node("bob")


def test_without_edge_does_not_mutate_the_original() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    graph.without_edge("e1")
    assert graph.has_edge("e1")


# --- equality, hashing, dataclass shape -----------------------------------------------------


def test_graph_equality_by_value() -> None:
    a = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    b = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    assert a == b


def test_graph_equality_independent_of_construction_order() -> None:
    a = build_graph(nodes=[ALICE, BOB])
    b = build_graph(nodes=[BOB, ALICE])
    assert a == b


def test_graph_is_hashable() -> None:
    graph = build_graph(nodes=[ALICE, BOB], edges=[EDGE_AB])
    assert hash(graph) == hash(graph)


def test_graph_is_frozen() -> None:
    graph = build_graph(nodes=[ALICE])
    with pytest.raises(AttributeError):
        graph.nodes = ()  # type: ignore[misc]


def test_graph_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        Graph((), ())  # type: ignore[misc]


def test_graph_pickle_round_trip() -> None:
    graph = build_graph(nodes=[ALICE, BOB, CAROL], edges=[EDGE_AB, EDGE_BC])
    restored = pickle.loads(pickle.dumps(graph))
    assert restored == graph
