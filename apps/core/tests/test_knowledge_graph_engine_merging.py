"""`merge_graphs` (`docs/79` §18, ADR-0063) -- deterministic graph
merging with exact-id identity resolution and conflict-preserving
provenance."""

from datetime import UTC, datetime, timedelta

from aurum_core.knowledge_graph_engine.edges import Edge, build_edge
from aurum_core.knowledge_graph_engine.graph import Graph, build_graph
from aurum_core.knowledge_graph_engine.merging import merge_graphs
from aurum_core.knowledge_graph_engine.nodes import Node, build_node
from aurum_core.knowledge_graph_engine.properties import Property
from aurum_core.knowledge_graph_engine.provenance import Provenance, build_provenance
from aurum_core.knowledge_graph_engine.relationships import build_relationship

NOW = datetime(2026, 1, 1, tzinfo=UTC)
LATER = NOW + timedelta(days=1)
MERGED_AT = NOW + timedelta(days=2)
REL = build_relationship("r")


def _prov(source_id: str = "src", created_at: datetime = NOW) -> Provenance:
    return build_provenance(origin="test", created_at=created_at, source_id=source_id)


def _node(
    node_id: str, *, source_id: str = "src", created_at: datetime = NOW, **props: str
) -> Node:
    properties = tuple(Property(name=k, value=v) for k, v in props.items())
    return build_node(
        id=node_id,
        label="n",
        provenance=_prov(source_id, created_at),
        properties=properties,
    )


def _require_node(graph: Graph, node_id: str) -> Node:
    node = graph.node_by_id(node_id)
    assert node is not None
    return node


def _require_edge(graph: Graph, edge_id: str) -> Edge:
    edge = graph.edge_by_id(edge_id)
    assert edge is not None
    return edge


# --- identity resolution: disjoint graphs ---------------------------------------------------


def test_merge_disjoint_graphs_unions_nodes() -> None:
    graph_a = build_graph(nodes=[_node("alice")])
    graph_b = build_graph(nodes=[_node("bob")])
    merged = merge_graphs(graph_a, graph_b, merged_at=MERGED_AT)
    assert {n.id for n in merged.nodes} == {"alice", "bob"}


def test_merge_disjoint_graphs_unions_edges() -> None:
    graph_a = build_graph(
        nodes=[_node("alice"), _node("bob")],
        edges=[
            build_edge(
                id="e1",
                relationship=REL,
                source_id="alice",
                target_id="bob",
                provenance=_prov(),
            )
        ],
    )
    graph_b = build_graph(nodes=[_node("carol")])
    merged = merge_graphs(graph_a, graph_b, merged_at=MERGED_AT)
    assert merged.has_edge("e1")
    assert merged.has_node("carol")


def test_merge_empty_graphs() -> None:
    empty = build_graph()
    merged = merge_graphs(empty, empty, merged_at=MERGED_AT)
    assert merged == empty


def test_merge_one_empty_side() -> None:
    graph_a = build_graph(nodes=[_node("alice")])
    empty = build_graph()
    merged = merge_graphs(graph_a, empty, merged_at=MERGED_AT)
    assert merged == graph_a


# --- identity resolution: identical content, same id -----------------------------------------


def test_merge_identical_node_on_both_sides_is_a_no_op() -> None:
    provenance = _prov()
    alice = build_node(id="alice", label="n", provenance=provenance)
    graph_a = build_graph(nodes=[alice])
    graph_b = build_graph(nodes=[alice])
    merged = merge_graphs(graph_a, graph_b, merged_at=MERGED_AT)
    assert merged.node_by_id("alice") == alice


def test_merge_identical_node_preserves_original_provenance() -> None:
    """No conflict means no synthetic merge provenance is fabricated."""
    provenance = _prov()
    alice = build_node(id="alice", label="n", provenance=provenance)
    merged = merge_graphs(
        build_graph(nodes=[alice]), build_graph(nodes=[alice]), merged_at=MERGED_AT
    )
    assert _require_node(merged, "alice").provenance == provenance


# --- identity resolution: genuine conflict ----------------------------------------------------


def test_merge_conflicting_node_later_created_at_wins() -> None:
    earlier = _node("carol", source_id="a", created_at=NOW, city="paris")
    later = _node("carol", source_id="b", created_at=LATER, city="london")
    merged = merge_graphs(
        build_graph(nodes=[earlier]), build_graph(nodes=[later]), merged_at=MERGED_AT
    )
    assert _require_node(merged, "carol").property_value("city") == "london"


def test_merge_conflicting_node_argument_order_does_not_matter() -> None:
    earlier = _node("carol", source_id="a", created_at=NOW, city="paris")
    later = _node("carol", source_id="b", created_at=LATER, city="london")
    forward = merge_graphs(
        build_graph(nodes=[earlier]), build_graph(nodes=[later]), merged_at=MERGED_AT
    )
    reversed_order = merge_graphs(
        build_graph(nodes=[later]), build_graph(nodes=[earlier]), merged_at=MERGED_AT
    )
    assert _require_node(forward, "carol").property_value("city") == _require_node(
        reversed_order, "carol"
    ).property_value("city")


def test_merge_conflicting_node_tie_broken_by_source_id() -> None:
    """Same `created_at` -- the lexicographically larger `source_id`
    wins, deterministically."""
    from_a = _node("carol", source_id="a", created_at=NOW, city="paris")
    from_z = _node("carol", source_id="z", created_at=NOW, city="london")
    merged = merge_graphs(
        build_graph(nodes=[from_a]), build_graph(nodes=[from_z]), merged_at=MERGED_AT
    )
    assert _require_node(merged, "carol").property_value("city") == "london"


def test_merge_conflicting_node_records_conflict_evidence() -> None:
    earlier = _node("carol", source_id="a", created_at=NOW, city="paris")
    later = _node("carol", source_id="b", created_at=LATER, city="london")
    merged = merge_graphs(
        build_graph(nodes=[earlier]), build_graph(nodes=[later]), merged_at=MERGED_AT
    )
    winner = _require_node(merged, "carol")
    assert len(winner.provenance.evidence) == 1
    assert "conflict" in winner.provenance.evidence[0].description


def test_merge_conflicting_node_conflict_evidence_cites_the_loser() -> None:
    earlier = _node("carol", source_id="a", created_at=NOW, city="paris")
    later = _node("carol", source_id="b", created_at=LATER, city="london")
    merged = merge_graphs(
        build_graph(nodes=[earlier]), build_graph(nodes=[later]), merged_at=MERGED_AT
    )
    winner = _require_node(merged, "carol")
    citation = winner.provenance.evidence[0].citations[0]
    assert citation.source_id == "a"


def test_merge_conflicting_node_provenance_origin_is_merge() -> None:
    earlier = _node("carol", source_id="a", created_at=NOW)
    later = _node("carol", source_id="b", created_at=LATER)
    merged = merge_graphs(
        build_graph(nodes=[earlier]), build_graph(nodes=[later]), merged_at=MERGED_AT
    )
    assert _require_node(merged, "carol").provenance.origin == "merge"


def test_merge_conflicting_node_provenance_created_at_is_merged_at() -> None:
    earlier = _node("carol", source_id="a", created_at=NOW)
    later = _node("carol", source_id="b", created_at=LATER)
    merged = merge_graphs(
        build_graph(nodes=[earlier]), build_graph(nodes=[later]), merged_at=MERGED_AT
    )
    assert _require_node(merged, "carol").provenance.created_at == MERGED_AT


def test_merge_conflicting_node_result_has_exactly_one_node_for_the_id() -> None:
    earlier = _node("carol", source_id="a", created_at=NOW)
    later = _node("carol", source_id="b", created_at=LATER)
    merged = merge_graphs(
        build_graph(nodes=[earlier]), build_graph(nodes=[later]), merged_at=MERGED_AT
    )
    assert len([n for n in merged.nodes if n.id == "carol"]) == 1


# --- edges: conflict resolution ---------------------------------------------------------------


def test_merge_conflicting_edge_later_created_at_wins() -> None:
    alice = _node("alice")
    bob = _node("bob")
    edge_a = build_edge(
        id="e1",
        relationship=REL,
        source_id="alice",
        target_id="bob",
        provenance=_prov("a", NOW),
    )
    edge_b = build_edge(
        id="e1",
        relationship=REL,
        source_id="alice",
        target_id="bob",
        provenance=_prov("b", LATER),
    )
    graph_a = build_graph(nodes=[alice, bob], edges=[edge_a])
    graph_b = build_graph(nodes=[alice, bob], edges=[edge_b])
    merged = merge_graphs(graph_a, graph_b, merged_at=MERGED_AT)
    assert _require_edge(merged, "e1").provenance.source_id == "b"


def test_merge_conflicting_edge_records_conflict_evidence() -> None:
    alice = _node("alice")
    bob = _node("bob")
    edge_a = build_edge(
        id="e1",
        relationship=REL,
        source_id="alice",
        target_id="bob",
        provenance=_prov("a", NOW),
    )
    edge_b = build_edge(
        id="e1",
        relationship=REL,
        source_id="alice",
        target_id="bob",
        provenance=_prov("b", LATER),
    )
    graph_a = build_graph(nodes=[alice, bob], edges=[edge_a])
    graph_b = build_graph(nodes=[alice, bob], edges=[edge_b])
    merged = merge_graphs(graph_a, graph_b, merged_at=MERGED_AT)
    winner = _require_edge(merged, "e1")
    assert len(winner.provenance.evidence) == 1


def test_merge_conflicting_edge_identical_edge_is_a_no_op() -> None:
    alice = _node("alice")
    bob = _node("bob")
    provenance = _prov()
    edge = build_edge(
        id="e1",
        relationship=REL,
        source_id="alice",
        target_id="bob",
        provenance=provenance,
    )
    graph_a = build_graph(nodes=[alice, bob], edges=[edge])
    graph_b = build_graph(nodes=[alice, bob], edges=[edge])
    merged = merge_graphs(graph_a, graph_b, merged_at=MERGED_AT)
    assert merged.edge_by_id("e1") == edge


# --- determinism -------------------------------------------------------------------------------


def test_merge_is_deterministic() -> None:
    earlier = _node("carol", source_id="a", created_at=NOW)
    later = _node("carol", source_id="b", created_at=LATER)
    graph_a = build_graph(nodes=[earlier])
    graph_b = build_graph(nodes=[later])
    first = merge_graphs(graph_a, graph_b, merged_at=MERGED_AT)
    second = merge_graphs(graph_a, graph_b, merged_at=MERGED_AT)
    assert first == second


def test_merge_result_is_referentially_consistent() -> None:
    """Merging never produces a dangling edge -- `build_graph` inside
    `merge_graphs` would have raised otherwise."""
    graph_a = build_graph(
        nodes=[_node("alice"), _node("bob")],
        edges=[
            build_edge(
                id="e1",
                relationship=REL,
                source_id="alice",
                target_id="bob",
                provenance=_prov(),
            )
        ],
    )
    graph_b = build_graph(nodes=[_node("carol")])
    merged = merge_graphs(graph_a, graph_b, merged_at=MERGED_AT)
    assert all(
        merged.has_node(e.source_id) and merged.has_node(e.target_id)
        for e in merged.edges
    )
