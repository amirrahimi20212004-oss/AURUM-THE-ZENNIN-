"""`Subgraph` (`docs/79` §11, ADR-0063) -- a graph slice extracted from
a larger `Graph`, together with a record of which node ids the
extraction started from. A `Subgraph`'s own `graph` is always a fully
self-consistent `Graph` (referential integrity still holds -- every
edge's endpoints are present), never a partial or dangling fragment.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from aurum_core.knowledge_graph_engine.graph import Graph, build_graph
from aurum_core.knowledge_graph_engine.traversal import bfs


@dataclass(frozen=True, slots=True, kw_only=True)
class Subgraph:
    """`graph` is the extracted, self-consistent slice; `seed_node_ids`
    is exactly what the caller asked to extract from -- sorted, and
    kept even if some of them were not actually present in the source
    graph (an honest record of the request, not silently filtered)."""

    graph: Graph
    seed_node_ids: tuple[str, ...]


def extract_subgraph(graph: Graph, node_ids: Iterable[str]) -> Subgraph:
    """`docs/79` §11. The induced subgraph over `node_ids`: every node
    in `graph` whose id is in `node_ids`, plus every edge in `graph`
    whose `source_id` *and* `target_id` are both included -- an edge
    with only one endpoint included is dropped, never left dangling."""
    requested = tuple(sorted(set(node_ids)))
    requested_set = frozenset(requested)
    included_nodes = tuple(node for node in graph.nodes if node.id in requested_set)
    included_ids = frozenset(node.id for node in included_nodes)
    included_edges = tuple(
        edge
        for edge in graph.edges
        if edge.source_id in included_ids and edge.target_id in included_ids
    )
    return Subgraph(
        graph=build_graph(nodes=included_nodes, edges=included_edges),
        seed_node_ids=requested,
    )


def extract_neighborhood(graph: Graph, node_id: str, *, hops: int) -> Subgraph:
    """`docs/79` §11. The induced subgraph over every node reachable
    from `node_id` within `hops` outgoing steps (inclusive of
    `node_id` itself). `hops=0` extracts just `node_id` alone (and any
    self-loop edge). Built on `traversal.bfs`, truncated to the
    requested depth -- BFS visits nodes in non-decreasing distance
    order, so truncating `visited_order` at the first node whose
    distance would exceed `hops` is correct without recomputing
    distances separately."""
    if hops < 0:
        raise ValueError(f"hops must be >= 0, got {hops}")
    traversal = bfs(graph, node_id)
    distance: dict[str, int] = {node_id: 0}
    within_range: list[str] = [node_id]
    for visited_id in traversal.visited_order:
        if visited_id == node_id:
            continue
        parent_distance = min(
            distance[edge.source_id]
            for edge in graph.edges_to(visited_id)
            if edge.source_id in distance
        )
        distance[visited_id] = parent_distance + 1
        if distance[visited_id] <= hops:
            within_range.append(visited_id)
    return extract_subgraph(graph, within_range)
