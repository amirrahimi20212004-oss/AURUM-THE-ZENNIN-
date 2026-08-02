"""`Graph` (`docs/79` §9, ADR-0063) -- the immutable collection of
`Node`s and `Edge`s every reasoning/traversal/query function in this
package operates over. Never mutated in place: every "modification" (
`with_node`, `with_edge`, `without_node`, ...) returns a *new* `Graph`,
leaving `self` untouched -- "graph modifications produce new
versions" (the milestone's own words), and this is the value type a
new version's own data actually is.

**Referential integrity is `Graph`'s own responsibility.** `Edge`
alone cannot see the rest of the graph, so `Graph.__post_init__`
checks every edge's `source_id`/`target_id` resolves to a node
actually present -- a dangling edge can never exist inside a valid
`Graph`.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from aurum_core.knowledge_graph_engine.edges import Edge, edge_sort_key
from aurum_core.knowledge_graph_engine.nodes import Node, node_sort_key


class InvalidGraphError(ValueError):
    """Raised when a caller-supplied `Graph` is internally
    inconsistent: a duplicate node/edge id, or an edge referencing a
    node id the graph does not contain -- never silently repaired or
    silently dropped."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Graph:
    """The immutable graph value. `nodes`/`edges` are always stored in
    canonical (`node_sort_key`/`edge_sort_key`) order -- declaration
    order never affects a `Graph`'s own identity or its `__eq__`."""

    nodes: tuple[Node, ...]
    edges: tuple[Edge, ...]

    def __post_init__(self) -> None:
        node_ids = [node.id for node in self.nodes]
        if len(set(node_ids)) != len(node_ids):
            raise InvalidGraphError("Graph has more than one Node with the same id")
        edge_ids = [edge.id for edge in self.edges]
        if len(set(edge_ids)) != len(edge_ids):
            raise InvalidGraphError("Graph has more than one Edge with the same id")
        known_ids = set(node_ids)
        for edge in self.edges:
            if edge.source_id not in known_ids:
                raise InvalidGraphError(
                    f"Edge {edge.id!r} references unknown source_id {edge.source_id!r}"
                )
            if edge.target_id not in known_ids:
                raise InvalidGraphError(
                    f"Edge {edge.id!r} references unknown target_id {edge.target_id!r}"
                )

    def node_by_id(self, node_id: str) -> Node | None:
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def edge_by_id(self, edge_id: str) -> Edge | None:
        for edge in self.edges:
            if edge.id == edge_id:
                return edge
        return None

    def has_node(self, node_id: str) -> bool:
        return self.node_by_id(node_id) is not None

    def has_edge(self, edge_id: str) -> bool:
        return self.edge_by_id(edge_id) is not None

    def edges_from(self, node_id: str) -> tuple[Edge, ...]:
        """`docs/79` §9. Every edge whose `source_id` is `node_id`, in
        canonical (`edge_sort_key`) order."""
        return tuple(
            sorted((e for e in self.edges if e.source_id == node_id), key=edge_sort_key)
        )

    def edges_to(self, node_id: str) -> tuple[Edge, ...]:
        """`docs/79` §9. Every edge whose `target_id` is `node_id`, in
        canonical (`edge_sort_key`) order."""
        return tuple(
            sorted((e for e in self.edges if e.target_id == node_id), key=edge_sort_key)
        )

    def with_node(self, node: Node) -> "Graph":
        """`docs/79` §9. A new `Graph` with `node` added -- if a node
        with the same `id` already exists, it is *replaced* (an
        "entity identity resolution" concern: two `Node` values
        sharing an `id` are the same node at two points in time, never
        two coexisting nodes). `self` is untouched."""
        remaining = tuple(n for n in self.nodes if n.id != node.id)
        return build_graph(nodes=(*remaining, node), edges=self.edges)

    def with_edge(self, edge: Edge) -> "Graph":
        """`docs/79` §9. A new `Graph` with `edge` added (replacing any
        existing edge of the same `id`) -- `self` is untouched. Raises
        `InvalidGraphError` if `edge` references a node this graph
        does not contain."""
        remaining = tuple(e for e in self.edges if e.id != edge.id)
        return build_graph(nodes=self.nodes, edges=(*remaining, edge))

    def without_node(self, node_id: str) -> "Graph":
        """`docs/79` §9. A new `Graph` with the node `node_id` removed,
        along with every edge that referenced it (cascading removal --
        a dangling edge is never a legal `Graph` state). `self` is
        untouched."""
        remaining_nodes = tuple(n for n in self.nodes if n.id != node_id)
        remaining_edges = tuple(
            e for e in self.edges if e.source_id != node_id and e.target_id != node_id
        )
        return build_graph(nodes=remaining_nodes, edges=remaining_edges)

    def without_edge(self, edge_id: str) -> "Graph":
        """`docs/79` §9. A new `Graph` with the edge `edge_id` removed
        -- `self` is untouched."""
        remaining = tuple(e for e in self.edges if e.id != edge_id)
        return build_graph(nodes=self.nodes, edges=remaining)


def build_graph(*, nodes: Iterable[Node] = (), edges: Iterable[Edge] = ()) -> Graph:
    """`docs/79` §9. The one constructor every caller should use --
    canonically sorts `nodes`/`edges` and validates uniqueness plus
    referential integrity in one step, so a `Graph`'s own identity
    (and `__eq__`) never depends on the order its nodes/edges were
    supplied in."""
    return Graph(
        nodes=tuple(sorted(nodes, key=node_sort_key)),
        edges=tuple(sorted(edges, key=edge_sort_key)),
    )
