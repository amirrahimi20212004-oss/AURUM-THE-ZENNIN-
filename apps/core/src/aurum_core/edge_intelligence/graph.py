"""The Edge Knowledge Graph (`docs/73` §10, ADR-0057).

Milestone 55 asks for **the graph model only** -- "No persistence beyond
milestone requirements" -- so this is an in-memory, immutable, fully
deterministic structure and there is no schema, table, or migration
behind it. That is also why it does not extend `aurum_core
.knowledge_graph` (Milestone 25): that module is a persisted, pull-based
sync over research entities with its own schema, and borrowing it would
mean either persisting this graph (which the milestone declines) or
adding a second unpersisted mode to a persisted module.

Determinism is structural rather than incidental. Nodes and relations
are stored in **sorted tuples**, not dicts or sets, and `add_*` returns a
new graph rather than mutating in place, so there is no hidden mutable
state and no insertion-order dependence anywhere. Two graphs built from
the same facts in different orders compare equal -- a regression test
pins exactly that.
"""

from dataclasses import dataclass, replace
from typing import Literal, get_args

from aurum_core.edge_intelligence.identifiers import derive_node_id

NodeType = Literal[
    "edge",
    "hypothesis",
    "research",
    "feature",
    "regime",
    "asset",
    "strategy",
]
ALL_NODE_TYPES: frozenset[str] = frozenset(get_args(NodeType))

RelationType = Literal[
    "originates_from",
    "supported_by",
    "depends_on",
    "applies_to",
    "observed_in",
    "implemented_by",
]
ALL_RELATION_TYPES: frozenset[str] = frozenset(get_args(RelationType))
"""The seven node types and six relation types are exactly the entities
and connections Milestone 55's own Edge Knowledge Graph section names --
none invented, none omitted."""


class UnknownNodeTypeError(ValueError):
    """Raised when a node outside `ALL_NODE_TYPES` is added."""


class UnknownRelationTypeError(ValueError):
    """Raised when a relation outside `ALL_RELATION_TYPES` is added."""


class UnknownNodeReferenceError(ValueError):
    """Raised when a relation names a node the graph does not contain --
    a dangling edge would make the graph unreadable, so it is rejected
    at insertion rather than tolerated."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class GraphNode:
    """`order=True` so nodes sort by `(node_type, reference)` without a
    key function -- the sort that keeps the graph deterministic."""

    node_type: NodeType
    reference: str
    node_id: str
    label: str


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class GraphRelation:
    """Sorts by `(source_node_id, relation_type, target_node_id)`."""

    source_node_id: str
    relation_type: RelationType
    target_node_id: str


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeKnowledgeGraph:
    """`docs/73` §10. Immutable. Every mutator returns a new graph."""

    nodes: tuple[GraphNode, ...] = ()
    relations: tuple[GraphRelation, ...] = ()


def make_node(
    *, node_type: NodeType, reference: str, label: str | None = None
) -> GraphNode:
    """`docs/73` §10. Node identity is `(node_type, reference)`, so the
    same feature referenced from two edges is one node."""
    if node_type not in ALL_NODE_TYPES:
        raise UnknownNodeTypeError(
            f"unknown node type {node_type!r}; known types: "
            f"{', '.join(sorted(ALL_NODE_TYPES))}"
        )
    if not reference:
        raise UnknownNodeReferenceError("node reference must not be empty")
    return GraphNode(
        node_type=node_type,
        reference=reference,
        node_id=derive_node_id(node_type=node_type, reference=reference),
        label=label if label is not None else reference,
    )


def add_node(graph: EdgeKnowledgeGraph, node: GraphNode) -> EdgeKnowledgeGraph:
    """`docs/73` §10. Idempotent -- adding an existing node returns an
    equal graph, so a caller need not track what it has already added."""
    if any(n.node_id == node.node_id for n in graph.nodes):
        return graph
    return replace(graph, nodes=tuple(sorted((*graph.nodes, node))))


def add_relation(
    graph: EdgeKnowledgeGraph,
    *,
    source: GraphNode,
    relation_type: RelationType,
    target: GraphNode,
) -> EdgeKnowledgeGraph:
    """`docs/73` §10. Both endpoints must already be in the graph.
    Idempotent in the same way `add_node` is."""
    if relation_type not in ALL_RELATION_TYPES:
        raise UnknownRelationTypeError(
            f"unknown relation type {relation_type!r}; known types: "
            f"{', '.join(sorted(ALL_RELATION_TYPES))}"
        )
    known = {n.node_id for n in graph.nodes}
    for endpoint in (source, target):
        if endpoint.node_id not in known:
            raise UnknownNodeReferenceError(
                f"node {endpoint.reference!r} ({endpoint.node_type}) is not in "
                f"the graph; add it before relating it"
            )
    relation = GraphRelation(
        source_node_id=source.node_id,
        relation_type=relation_type,
        target_node_id=target.node_id,
    )
    if relation in graph.relations:
        return graph
    return replace(graph, relations=tuple(sorted((*graph.relations, relation))))


def connect(
    graph: EdgeKnowledgeGraph,
    *,
    source: GraphNode,
    relation_type: RelationType,
    target: GraphNode,
) -> EdgeKnowledgeGraph:
    """`docs/73` §10. `add_node` both endpoints then relate them -- the
    common case, so callers do not repeat three lines each time."""
    with_nodes = add_node(add_node(graph, source), target)
    return add_relation(
        with_nodes, source=source, relation_type=relation_type, target=target
    )


def neighbours(
    graph: EdgeKnowledgeGraph,
    *,
    node_id: str,
    relation_type: RelationType | None = None,
) -> tuple[GraphNode, ...]:
    """`docs/73` §10. Outbound neighbours, sorted. `relation_type`
    narrows to one kind of connection."""
    by_id = {n.node_id: n for n in graph.nodes}
    targets = [
        by_id[r.target_node_id]
        for r in graph.relations
        if r.source_node_id == node_id
        and (relation_type is None or r.relation_type == relation_type)
        and r.target_node_id in by_id
    ]
    return tuple(sorted(targets))


def nodes_of_type(
    graph: EdgeKnowledgeGraph, *, node_type: NodeType
) -> tuple[GraphNode, ...]:
    """`docs/73` §10. Already sorted, since `graph.nodes` is."""
    return tuple(n for n in graph.nodes if n.node_type == node_type)


def build_edge_graph(
    *,
    edge_id: str,
    hypothesis_reference: str | None = None,
    research_references: tuple[str, ...] = (),
    feature_references: tuple[str, ...] = (),
    regime_references: tuple[str, ...] = (),
    asset_references: tuple[str, ...] = (),
    strategy_references: tuple[str, ...] = (),
) -> EdgeKnowledgeGraph:
    """`docs/73` §10. The whole neighbourhood of one edge in a single
    call.

    Every reference tuple is sorted before insertion, so the resulting
    graph does not depend on the order the caller happened to supply --
    the property that makes two independently-built graphs of the same
    edge compare equal.
    """
    edge_node = make_node(node_type="edge", reference=edge_id)
    graph = add_node(EdgeKnowledgeGraph(), edge_node)

    if hypothesis_reference is not None:
        graph = connect(
            graph,
            source=edge_node,
            relation_type="originates_from",
            target=make_node(node_type="hypothesis", reference=hypothesis_reference),
        )

    for node_type, references, relation in (
        ("research", research_references, "supported_by"),
        ("feature", feature_references, "depends_on"),
        ("regime", regime_references, "observed_in"),
        ("asset", asset_references, "applies_to"),
        ("strategy", strategy_references, "implemented_by"),
    ):
        for reference in sorted(set(references)):
            graph = connect(
                graph,
                source=edge_node,
                relation_type=relation,  # type: ignore[arg-type]
                target=make_node(node_type=node_type, reference=reference),  # type: ignore[arg-type]
            )
    return graph
