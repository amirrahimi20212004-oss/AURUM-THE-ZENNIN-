"""`derive_node_id`/`derive_edge_id`/`derive_version_id`/
`fingerprint_graph` (`docs/79` §20, ADR-0063) -- optional,
content-derived ids built on `edge_intelligence.identifiers
.derive_identifier`."""

from datetime import UTC, datetime

from aurum_core.knowledge_graph_engine.edges import build_edge
from aurum_core.knowledge_graph_engine.graph import build_graph
from aurum_core.knowledge_graph_engine.identifiers import (
    derive_edge_id,
    derive_node_id,
    derive_version_id,
    fingerprint_graph,
)
from aurum_core.knowledge_graph_engine.nodes import build_node
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.relationships import build_relationship

NOW = datetime(2026, 1, 1, tzinfo=UTC)
REL = build_relationship("knows")


def _prov() -> Provenance:
    return build_provenance(origin="test", created_at=NOW, source_id="test")


# --- derive_node_id ----------------------------------------------------------------------


def test_derive_node_id_has_the_node_prefix() -> None:
    assert derive_node_id(label="person", natural_key="alice@example.com").startswith(
        "node-"
    )


def test_derive_node_id_is_deterministic() -> None:
    first = derive_node_id(label="person", natural_key="alice@example.com")
    second = derive_node_id(label="person", natural_key="alice@example.com")
    assert first == second


def test_derive_node_id_differs_for_different_natural_keys() -> None:
    a = derive_node_id(label="person", natural_key="alice@example.com")
    b = derive_node_id(label="person", natural_key="bob@example.com")
    assert a != b


def test_derive_node_id_differs_for_different_labels() -> None:
    a = derive_node_id(label="person", natural_key="x")
    b = derive_node_id(label="company", natural_key="x")
    assert a != b


# --- derive_edge_id ----------------------------------------------------------------------


def test_derive_edge_id_has_the_edge_prefix() -> None:
    assert derive_edge_id(
        relationship_name="knows", source_node_id="a", target_node_id="b"
    ).startswith("edge-")


def test_derive_edge_id_is_deterministic() -> None:
    first = derive_edge_id(
        relationship_name="knows", source_node_id="a", target_node_id="b"
    )
    second = derive_edge_id(
        relationship_name="knows", source_node_id="a", target_node_id="b"
    )
    assert first == second


def test_derive_edge_id_distinguishes_direction() -> None:
    forward = derive_edge_id(
        relationship_name="knows", source_node_id="a", target_node_id="b"
    )
    backward = derive_edge_id(
        relationship_name="knows", source_node_id="b", target_node_id="a"
    )
    assert forward != backward


def test_derive_edge_id_differs_by_relationship() -> None:
    knows = derive_edge_id(
        relationship_name="knows", source_node_id="a", target_node_id="b"
    )
    likes = derive_edge_id(
        relationship_name="likes", source_node_id="a", target_node_id="b"
    )
    assert knows != likes


# --- fingerprint_graph -------------------------------------------------------------------


def test_fingerprint_graph_has_the_graph_prefix() -> None:
    assert fingerprint_graph(build_graph()).startswith("graph-")


def test_fingerprint_graph_is_deterministic() -> None:
    alice = build_node(id="alice", label="person", provenance=_prov())
    graph = build_graph(nodes=[alice])
    assert fingerprint_graph(graph) == fingerprint_graph(graph)


def test_fingerprint_graph_is_order_independent() -> None:
    alice = build_node(id="alice", label="person", provenance=_prov())
    bob = build_node(id="bob", label="person", provenance=_prov())
    forward = build_graph(nodes=[alice, bob])
    backward = build_graph(nodes=[bob, alice])
    assert fingerprint_graph(forward) == fingerprint_graph(backward)


def test_fingerprint_graph_differs_for_different_nodes() -> None:
    alice = build_node(id="alice", label="person", provenance=_prov())
    bob = build_node(id="bob", label="person", provenance=_prov())
    assert fingerprint_graph(build_graph(nodes=[alice])) != fingerprint_graph(
        build_graph(nodes=[bob])
    )


def test_fingerprint_graph_differs_for_different_edges() -> None:
    alice = build_node(id="alice", label="person", provenance=_prov())
    bob = build_node(id="bob", label="person", provenance=_prov())
    edge = build_edge(
        id="e1",
        relationship=REL,
        source_id="alice",
        target_id="bob",
        provenance=_prov(),
    )
    with_edge = build_graph(nodes=[alice, bob], edges=[edge])
    without_edge = build_graph(nodes=[alice, bob])
    assert fingerprint_graph(with_edge) != fingerprint_graph(without_edge)


def test_fingerprint_graph_empty_graph_is_stable() -> None:
    assert fingerprint_graph(build_graph()) == fingerprint_graph(build_graph())


# --- derive_version_id -------------------------------------------------------------------


def test_derive_version_id_has_the_version_prefix() -> None:
    assert derive_version_id(parent_version_id=None, graph=build_graph()).startswith(
        "version-"
    )


def test_derive_version_id_is_deterministic() -> None:
    graph = build_graph()
    first = derive_version_id(parent_version_id=None, graph=graph)
    second = derive_version_id(parent_version_id=None, graph=graph)
    assert first == second


def test_derive_version_id_differs_by_parent() -> None:
    graph = build_graph()
    root = derive_version_id(parent_version_id=None, graph=graph)
    with_parent = derive_version_id(parent_version_id="v1", graph=graph)
    assert root != with_parent


def test_derive_version_id_differs_by_graph_content() -> None:
    alice = build_node(id="alice", label="person", provenance=_prov())
    empty_version = derive_version_id(parent_version_id=None, graph=build_graph())
    with_alice_version = derive_version_id(
        parent_version_id=None, graph=build_graph(nodes=[alice])
    )
    assert empty_version != with_alice_version


def test_derive_version_id_same_parent_and_graph_content_from_different_histories_match() -> (
    None
):
    """Two independently-built histories reaching the identical graph
    from the identical parent derive the identical version id."""
    alice_a = build_node(id="alice", label="person", provenance=_prov())
    alice_b = build_node(id="alice", label="person", provenance=_prov())
    version_a = derive_version_id(
        parent_version_id="v1", graph=build_graph(nodes=[alice_a])
    )
    version_b = derive_version_id(
        parent_version_id="v1", graph=build_graph(nodes=[alice_b])
    )
    assert version_a == version_b
