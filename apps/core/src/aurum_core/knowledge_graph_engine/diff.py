"""`GraphDiff` (`docs/79` §15, ADR-0063) -- the deterministic
difference between two `Graph`s: which nodes/edges were added,
removed, or changed (same id, different content). `apply_diff` is the
exact inverse of `diff_graphs`: `apply_diff(old, diff_graphs(old,
new)) == new` for any `old`/`new` -- proved by a dedicated round-trip
test, not merely asserted.
"""

from dataclasses import dataclass

from aurum_core.knowledge_graph_engine.edges import Edge
from aurum_core.knowledge_graph_engine.graph import Graph, build_graph
from aurum_core.knowledge_graph_engine.nodes import Node


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphDiff:
    """Every field is canonically ordered by id -- `changed_nodes`/
    `changed_edges` hold `(old, new)` pairs, both sharing the same id
    but differing in content (a property/attribute update, or a
    provenance change)."""

    added_nodes: tuple[Node, ...]
    removed_nodes: tuple[Node, ...]
    changed_nodes: tuple[tuple[Node, Node], ...]
    added_edges: tuple[Edge, ...]
    removed_edges: tuple[Edge, ...]
    changed_edges: tuple[tuple[Edge, Edge], ...]

    def is_empty(self) -> bool:
        """`docs/79` §15. `True` when `old`/`new` were identical --
        every field empty."""
        return not (
            self.added_nodes
            or self.removed_nodes
            or self.changed_nodes
            or self.added_edges
            or self.removed_edges
            or self.changed_edges
        )


def diff_graphs(old: Graph, new: Graph) -> GraphDiff:
    """`docs/79` §15. Computes `GraphDiff` from `old` to `new` --
    identity is by id (a node/edge present in both with the same id
    but different content is "changed," never "removed and re-added"),
    matching the same identity discipline `Node.id`/`Edge.id` and
    `Graph.with_node`/`with_edge` already use."""
    old_nodes_by_id = {node.id: node for node in old.nodes}
    new_nodes_by_id = {node.id: node for node in new.nodes}
    added_node_ids = sorted(set(new_nodes_by_id) - set(old_nodes_by_id))
    removed_node_ids = sorted(set(old_nodes_by_id) - set(new_nodes_by_id))
    common_node_ids = sorted(set(old_nodes_by_id) & set(new_nodes_by_id))
    changed_nodes = tuple(
        (old_nodes_by_id[node_id], new_nodes_by_id[node_id])
        for node_id in common_node_ids
        if old_nodes_by_id[node_id] != new_nodes_by_id[node_id]
    )

    old_edges_by_id = {edge.id: edge for edge in old.edges}
    new_edges_by_id = {edge.id: edge for edge in new.edges}
    added_edge_ids = sorted(set(new_edges_by_id) - set(old_edges_by_id))
    removed_edge_ids = sorted(set(old_edges_by_id) - set(new_edges_by_id))
    common_edge_ids = sorted(set(old_edges_by_id) & set(new_edges_by_id))
    changed_edges = tuple(
        (old_edges_by_id[edge_id], new_edges_by_id[edge_id])
        for edge_id in common_edge_ids
        if old_edges_by_id[edge_id] != new_edges_by_id[edge_id]
    )

    return GraphDiff(
        added_nodes=tuple(new_nodes_by_id[node_id] for node_id in added_node_ids),
        removed_nodes=tuple(old_nodes_by_id[node_id] for node_id in removed_node_ids),
        changed_nodes=changed_nodes,
        added_edges=tuple(new_edges_by_id[edge_id] for edge_id in added_edge_ids),
        removed_edges=tuple(old_edges_by_id[edge_id] for edge_id in removed_edge_ids),
        changed_edges=changed_edges,
    )


def apply_diff(graph: Graph, diff: GraphDiff) -> Graph:
    """`docs/79` §15. The exact inverse of `diff_graphs` -- applies
    `diff` to `graph`, reconstructing whatever graph it was originally
    computed against."""
    nodes_by_id = {node.id: node for node in graph.nodes}
    for node in diff.removed_nodes:
        nodes_by_id.pop(node.id, None)
    for _old_node, new_node in diff.changed_nodes:
        nodes_by_id[new_node.id] = new_node
    for node in diff.added_nodes:
        nodes_by_id[node.id] = node

    edges_by_id = {edge.id: edge for edge in graph.edges}
    for edge in diff.removed_edges:
        edges_by_id.pop(edge.id, None)
    for _old_edge, new_edge in diff.changed_edges:
        edges_by_id[new_edge.id] = new_edge
    for edge in diff.added_edges:
        edges_by_id[edge.id] = edge

    return build_graph(nodes=nodes_by_id.values(), edges=edges_by_id.values())
