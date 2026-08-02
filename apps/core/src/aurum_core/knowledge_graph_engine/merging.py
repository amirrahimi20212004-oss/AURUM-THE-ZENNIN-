"""`merge_graphs` (`docs/79` §18, ADR-0063) -- deterministic graph
merging and entity identity resolution. **Identity is always by exact
id.** "No probabilistic graph methods" rules out any fuzzy or
ML-based identity resolution, so two nodes are the same entity if and
only if they share an `id` -- never because their properties merely
look similar.

When the same id appears in both graphs with *equal* content, merging
that id is a no-op. When it appears with *different* content, this is
a genuine conflict, resolved deterministically: the node/edge with the
later `provenance.created_at` wins (ties broken by comparing
`provenance.source_id`, lexicographically larger wins -- arbitrary,
but fixed and reproducible). **The losing side is never silently
discarded** -- "conflicting provenance" (one of the milestone's own
required testing categories) is preserved as a `Citation` on the
merged result's own evidence chain, so a caller can always see that a
conflict happened and what the losing value's own source/time were.
"""

from datetime import datetime

from aurum_core.knowledge_graph_engine.edges import Edge
from aurum_core.knowledge_graph_engine.graph import Graph, build_graph
from aurum_core.knowledge_graph_engine.nodes import Node
from aurum_core.knowledge_graph_engine.provenance import Citation, Evidence, Provenance


def _provenance_rank(provenance: Provenance) -> tuple[datetime, str]:
    """Always-comparable: `created_at` then `source_id` -- never a
    field that could be `None`, so this is safe to use directly with
    `max()`/comparison operators, unlike a bare dataclass `order=True`
    would be if `Provenance` ever grew a nullable field."""
    return (provenance.created_at, provenance.source_id)


def _merge_conflicting_provenance(
    winning: Provenance, losing: Provenance, *, merged_at: datetime
) -> Provenance:
    conflict_citation = Citation(
        source_id=losing.source_id,
        locator="",
        description=(
            f"conflicting value superseded during merge "
            f"(losing created_at={losing.created_at.isoformat()})"
        ),
    )
    conflict_evidence = Evidence(
        description="conflict resolved during merge",
        citations=(conflict_citation,),
        observations=(),
    )
    merged_evidence = tuple(
        dict.fromkeys((*winning.evidence, *losing.evidence, conflict_evidence))
    )
    merged_derived_from = tuple(
        dict.fromkeys((*winning.derived_from, *losing.derived_from))
    )
    merged_version_ids = tuple(
        dict.fromkeys((*winning.version_ids, *losing.version_ids))
    )
    return Provenance(
        origin="merge",
        created_at=merged_at,
        source_id=winning.source_id,
        evidence=merged_evidence,
        derived_from=merged_derived_from,
        version_ids=merged_version_ids,
    )


def _merge_conflicting_nodes(a: Node, b: Node, *, merged_at: datetime) -> Node:
    winner, loser = (
        (a, b)
        if _provenance_rank(a.provenance) >= _provenance_rank(b.provenance)
        else (b, a)
    )
    merged_provenance = _merge_conflicting_provenance(
        winner.provenance, loser.provenance, merged_at=merged_at
    )
    return Node(
        id=winner.id,
        label=winner.label,
        properties=winner.properties,
        provenance=merged_provenance,
    )


def _merge_conflicting_edges(a: Edge, b: Edge, *, merged_at: datetime) -> Edge:
    winner, loser = (
        (a, b)
        if _provenance_rank(a.provenance) >= _provenance_rank(b.provenance)
        else (b, a)
    )
    merged_provenance = _merge_conflicting_provenance(
        winner.provenance, loser.provenance, merged_at=merged_at
    )
    return Edge(
        id=winner.id,
        relationship=winner.relationship,
        source_id=winner.source_id,
        target_id=winner.target_id,
        attributes=winner.attributes,
        provenance=merged_provenance,
    )


def merge_graphs(graph_a: Graph, graph_b: Graph, *, merged_at: datetime) -> Graph:
    """`docs/79` §18. Deterministic union of `graph_a` and `graph_b`.
    A node/edge id present in only one side is included as-is; present
    in both with equal content, included once; present in both with
    differing content, resolved via `_merge_conflicting_nodes`/
    `_merge_conflicting_edges` -- never dropped, never arbitrarily
    picked."""
    nodes_by_id: dict[str, Node] = {node.id: node for node in graph_a.nodes}
    for node in graph_b.nodes:
        existing = nodes_by_id.get(node.id)
        if existing is None:
            nodes_by_id[node.id] = node
        elif existing != node:
            nodes_by_id[node.id] = _merge_conflicting_nodes(
                existing, node, merged_at=merged_at
            )

    edges_by_id: dict[str, Edge] = {edge.id: edge for edge in graph_a.edges}
    for edge in graph_b.edges:
        existing_edge = edges_by_id.get(edge.id)
        if existing_edge is None:
            edges_by_id[edge.id] = edge
        elif existing_edge != edge:
            edges_by_id[edge.id] = _merge_conflicting_edges(
                existing_edge, edge, merged_at=merged_at
            )

    return build_graph(nodes=nodes_by_id.values(), edges=edges_by_id.values())
