"""The Edge Knowledge Graph (`docs/73` §10, ADR-0057) -- the model
only, per the milestone's own "No persistence beyond milestone
requirements".

The load-bearing tests are the order-independence ones: two graphs built
from the same facts in different orders must compare equal, which is
what makes the structure deterministic rather than merely repeatable."""

import pytest

from aurum_core.edge_intelligence.graph import (
    ALL_NODE_TYPES,
    ALL_RELATION_TYPES,
    EdgeKnowledgeGraph,
    GraphNode,
    NodeType,
    RelationType,
    UnknownNodeReferenceError,
    UnknownNodeTypeError,
    UnknownRelationTypeError,
    add_node,
    add_relation,
    build_edge_graph,
    connect,
    make_node,
    neighbours,
    nodes_of_type,
)
from aurum_core.edge_intelligence.identifiers import derive_node_id

_NODE_TYPES: list[NodeType] = [
    "edge",
    "hypothesis",
    "research",
    "feature",
    "regime",
    "asset",
    "strategy",
]
_RELATION_TYPES: list[RelationType] = [
    "originates_from",
    "supported_by",
    "depends_on",
    "applies_to",
    "observed_in",
    "implemented_by",
]


def _edge_node() -> GraphNode:
    return make_node(node_type="edge", reference="edge-1")


# --- vocabulary --------------------------------------------------------------------


def test_there_are_seven_node_types() -> None:
    assert len(ALL_NODE_TYPES) == 7


def test_there_are_six_relation_types() -> None:
    assert len(ALL_RELATION_TYPES) == 6


@pytest.mark.parametrize("node_type", _NODE_TYPES)
def test_node_type_is_known(node_type: str) -> None:
    assert node_type in ALL_NODE_TYPES


@pytest.mark.parametrize("relation_type", _RELATION_TYPES)
def test_relation_type_is_known(relation_type: str) -> None:
    assert relation_type in ALL_RELATION_TYPES


# --- nodes -------------------------------------------------------------------------


@pytest.mark.parametrize("node_type", _NODE_TYPES)
def test_make_node_derives_its_id(node_type: NodeType) -> None:
    node = make_node(node_type=node_type, reference="r")
    assert node.node_id == derive_node_id(node_type=node_type, reference="r")


def test_node_identity_is_type_and_reference() -> None:
    """The same feature referenced from two edges is one node."""
    assert make_node(node_type="feature", reference="f") == make_node(
        node_type="feature", reference="f"
    )


def test_nodes_of_different_types_differ() -> None:
    assert make_node(node_type="feature", reference="x") != make_node(
        node_type="asset", reference="x"
    )


def test_node_label_defaults_to_its_reference() -> None:
    assert make_node(node_type="edge", reference="e").label == "e"


def test_node_label_can_be_supplied() -> None:
    node = make_node(node_type="edge", reference="e", label="My Edge")
    assert node.label == "My Edge"


def test_make_node_rejects_an_unknown_type() -> None:
    with pytest.raises(UnknownNodeTypeError):
        make_node(node_type="galaxy", reference="r")  # type: ignore[arg-type]


def test_make_node_rejects_an_empty_reference() -> None:
    with pytest.raises(UnknownNodeReferenceError):
        make_node(node_type="edge", reference="")


def test_node_is_frozen() -> None:
    node = _edge_node()
    with pytest.raises(AttributeError):
        node.reference = "other"  # type: ignore[misc]


# --- adding ------------------------------------------------------------------------


def test_add_node_returns_a_new_graph() -> None:
    """Immutable: mutators never modify in place."""
    empty = EdgeKnowledgeGraph()
    result = add_node(empty, _edge_node())
    assert empty.nodes == ()
    assert len(result.nodes) == 1


def test_add_node_is_idempotent() -> None:
    graph = add_node(EdgeKnowledgeGraph(), _edge_node())
    assert add_node(graph, _edge_node()) == graph


def test_nodes_are_stored_sorted() -> None:
    graph = EdgeKnowledgeGraph()
    for reference in ("z", "a", "m"):
        graph = add_node(graph, make_node(node_type="feature", reference=reference))
    assert list(graph.nodes) == sorted(graph.nodes)


def test_node_insertion_order_does_not_matter() -> None:
    forward = EdgeKnowledgeGraph()
    backward = EdgeKnowledgeGraph()
    references = ("a", "b", "c")
    for reference in references:
        forward = add_node(forward, make_node(node_type="feature", reference=reference))
    for reference in reversed(references):
        backward = add_node(
            backward, make_node(node_type="feature", reference=reference)
        )
    assert forward == backward


# --- relations ---------------------------------------------------------------------


def test_add_relation_requires_both_endpoints() -> None:
    """A dangling edge would make the graph unreadable."""
    graph = add_node(EdgeKnowledgeGraph(), _edge_node())
    with pytest.raises(UnknownNodeReferenceError):
        add_relation(
            graph,
            source=_edge_node(),
            relation_type="depends_on",
            target=make_node(node_type="feature", reference="missing"),
        )


def test_add_relation_rejects_an_unknown_type() -> None:
    source = _edge_node()
    target = make_node(node_type="feature", reference="f")
    graph = add_node(add_node(EdgeKnowledgeGraph(), source), target)
    with pytest.raises(UnknownRelationTypeError):
        add_relation(graph, source=source, relation_type="causes", target=target)  # type: ignore[arg-type]


def test_add_relation_is_idempotent() -> None:
    graph = connect(
        EdgeKnowledgeGraph(),
        source=_edge_node(),
        relation_type="depends_on",
        target=make_node(node_type="feature", reference="f"),
    )
    again = add_relation(
        graph,
        source=_edge_node(),
        relation_type="depends_on",
        target=make_node(node_type="feature", reference="f"),
    )
    assert again == graph


def test_relations_are_stored_sorted() -> None:
    graph = EdgeKnowledgeGraph()
    for reference in ("z", "a", "m"):
        graph = connect(
            graph,
            source=_edge_node(),
            relation_type="depends_on",
            target=make_node(node_type="feature", reference=reference),
        )
    assert list(graph.relations) == sorted(graph.relations)


def test_connect_adds_both_endpoints() -> None:
    graph = connect(
        EdgeKnowledgeGraph(),
        source=_edge_node(),
        relation_type="depends_on",
        target=make_node(node_type="feature", reference="f"),
    )
    assert len(graph.nodes) == 2
    assert len(graph.relations) == 1


@pytest.mark.parametrize("relation_type", _RELATION_TYPES)
def test_connect_accepts_every_relation_type(relation_type: RelationType) -> None:
    graph = connect(
        EdgeKnowledgeGraph(),
        source=_edge_node(),
        relation_type=relation_type,
        target=make_node(node_type="feature", reference="f"),
    )
    assert graph.relations[0].relation_type == relation_type


# --- queries -----------------------------------------------------------------------


def test_neighbours_returns_outbound_targets() -> None:
    graph = build_edge_graph(edge_id="edge-1", feature_references=("f1", "f2"))
    edge_node = make_node(node_type="edge", reference="edge-1")
    assert len(neighbours(graph, node_id=edge_node.node_id)) == 2


def test_neighbours_can_be_narrowed_by_relation() -> None:
    graph = build_edge_graph(
        edge_id="edge-1", feature_references=("f1",), asset_references=("a1",)
    )
    edge_node = make_node(node_type="edge", reference="edge-1")
    features = neighbours(graph, node_id=edge_node.node_id, relation_type="depends_on")
    assert [n.reference for n in features] == ["f1"]


def test_neighbours_is_sorted() -> None:
    graph = build_edge_graph(edge_id="edge-1", feature_references=("z", "a", "m"))
    edge_node = make_node(node_type="edge", reference="edge-1")
    result = neighbours(graph, node_id=edge_node.node_id)
    assert list(result) == sorted(result)


def test_neighbours_of_an_unknown_node_is_empty() -> None:
    graph = build_edge_graph(edge_id="edge-1")
    assert neighbours(graph, node_id="nod-missing") == ()


@pytest.mark.parametrize("node_type", _NODE_TYPES)
def test_nodes_of_type_filters(node_type: NodeType) -> None:
    graph = build_edge_graph(
        edge_id="edge-1",
        hypothesis_reference="h",
        research_references=("r",),
        feature_references=("f",),
        regime_references=("g",),
        asset_references=("a",),
        strategy_references=("s",),
    )
    assert all(
        n.node_type == node_type for n in nodes_of_type(graph, node_type=node_type)
    )


def test_nodes_of_type_finds_every_type() -> None:
    graph = build_edge_graph(
        edge_id="edge-1",
        hypothesis_reference="h",
        research_references=("r",),
        feature_references=("f",),
        regime_references=("g",),
        asset_references=("a",),
        strategy_references=("s",),
    )
    for node_type in _NODE_TYPES:
        assert nodes_of_type(graph, node_type=node_type), node_type


# --- build_edge_graph --------------------------------------------------------------


def test_build_edge_graph_always_contains_the_edge() -> None:
    graph = build_edge_graph(edge_id="edge-1")
    assert nodes_of_type(graph, node_type="edge")[0].reference == "edge-1"


def test_build_edge_graph_omits_an_absent_hypothesis() -> None:
    graph = build_edge_graph(edge_id="edge-1", hypothesis_reference=None)
    assert nodes_of_type(graph, node_type="hypothesis") == ()


def test_build_edge_graph_links_the_hypothesis() -> None:
    graph = build_edge_graph(edge_id="edge-1", hypothesis_reference="h1")
    assert graph.relations[0].relation_type == "originates_from"


def test_build_edge_graph_deduplicates_references() -> None:
    graph = build_edge_graph(edge_id="edge-1", feature_references=("f", "f", "f"))
    assert len(nodes_of_type(graph, node_type="feature")) == 1


def test_build_edge_graph_is_reference_order_independent() -> None:
    """Two independently-built graphs of the same edge compare equal."""
    forward = build_edge_graph(edge_id="e", feature_references=("a", "b", "c"))
    backward = build_edge_graph(edge_id="e", feature_references=("c", "b", "a"))
    assert forward == backward


def test_build_edge_graph_is_deterministic() -> None:
    assert build_edge_graph(edge_id="e", feature_references=("f",)) == build_edge_graph(
        edge_id="e", feature_references=("f",)
    )


def test_build_edge_graph_of_an_isolated_edge_has_no_relations() -> None:
    graph = build_edge_graph(edge_id="edge-1")
    assert graph.relations == ()


def test_empty_graph_has_no_nodes_or_relations() -> None:
    graph = EdgeKnowledgeGraph()
    assert graph.nodes == ()
    assert graph.relations == ()


def test_graph_is_frozen() -> None:
    graph = build_edge_graph(edge_id="e")
    with pytest.raises(AttributeError):
        graph.nodes = ()  # type: ignore[misc]


@pytest.mark.parametrize("count", [1, 2, 5, 10])
def test_build_edge_graph_scales_with_references(count: int) -> None:
    references = tuple(f"f{i}" for i in range(count))
    graph = build_edge_graph(edge_id="e", feature_references=references)
    assert len(nodes_of_type(graph, node_type="feature")) == count
