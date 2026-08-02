"""Traversal (`docs/79` §10, ADR-0063) -- BFS, DFS, topological order,
cycle detection, strongly connected components, shortest path,
reachability, and ancestor/descendant lookup, all over a `Graph`.

**Every algorithm here is deterministic and iterative.** At each
branching point, outgoing (or incoming) edges are visited in
canonical (`edges.edge_sort_key`) order -- never insertion order,
never a `set`'s own hash-dependent order. Every traversal is written
with an explicit stack/queue rather than recursion, so a deep or
cyclic graph can never raise `RecursionError` -- this package has no
structural bound on graph depth the way `aurum_core.symbolic_reasoning`
does on inference depth (a knowledge graph is expected to contain
genuine cycles; "cycle detection" is one of this module's own required
capabilities, not a hazard to be designed around).
"""

import heapq
from collections import deque
from dataclasses import dataclass

from aurum_core.knowledge_graph_engine.graph import Graph


class UnknownNodeError(ValueError):
    """Raised when a traversal is asked to start from (or reach) a
    node id the graph does not contain."""


class GraphCycleError(RuntimeError):
    """Raised by `topological_order` when the graph contains a cycle
    -- topological order is undefined for a cyclic graph; call
    `has_cycle` first if the graph's acyclicity is not already known."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Traversal:
    """One completed traversal's result. `strategy` names which
    algorithm produced it (`"bfs"`/`"dfs"`/`"topological"`);
    `start_node_id` is `None` for a whole-graph traversal (topological
    order has no single start); `visited_order` is the node ids in the
    order this traversal visited them."""

    strategy: str
    start_node_id: str | None
    visited_order: tuple[str, ...]


def _require_node(graph: Graph, node_id: str) -> None:
    if not graph.has_node(node_id):
        raise UnknownNodeError(f"graph has no node {node_id!r}")


def _sorted_successor_ids(graph: Graph, node_id: str) -> tuple[str, ...]:
    """Every node directly reachable from `node_id` via one outgoing
    edge, in canonical order -- `graph.edges_from` is already
    `edge_sort_key`-sorted, so this only needs to project `target_id`."""
    return tuple(edge.target_id for edge in graph.edges_from(node_id))


def bfs(graph: Graph, start_node_id: str) -> Traversal:
    """`docs/79` §10. Breadth-first traversal from `start_node_id`."""
    _require_node(graph, start_node_id)
    visited: list[str] = []
    seen: set[str] = {start_node_id}
    queue: deque[str] = deque([start_node_id])
    while queue:
        current = queue.popleft()
        visited.append(current)
        for successor_id in _sorted_successor_ids(graph, current):
            if successor_id not in seen:
                seen.add(successor_id)
                queue.append(successor_id)
    return Traversal(
        strategy="bfs", start_node_id=start_node_id, visited_order=tuple(visited)
    )


def dfs(graph: Graph, start_node_id: str) -> Traversal:
    """`docs/79` §10. Depth-first traversal from `start_node_id`,
    iterative (an explicit stack, never Python's own call stack)."""
    _require_node(graph, start_node_id)
    visited: list[str] = []
    seen: set[str] = set()
    stack: list[str] = [start_node_id]
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        visited.append(current)
        for successor_id in reversed(_sorted_successor_ids(graph, current)):
            if successor_id not in seen:
                stack.append(successor_id)
    return Traversal(
        strategy="dfs", start_node_id=start_node_id, visited_order=tuple(visited)
    )


def topological_order(graph: Graph) -> Traversal:
    """`docs/79` §10. Kahn's algorithm, made deterministic with a
    min-heap keyed by node id instead of a plain queue: whenever more
    than one node becomes "ready" (in-degree zero) at once, the
    lexicographically smallest id is always processed first. Raises
    `GraphCycleError` if any node never reaches in-degree zero."""
    remaining_in_degree: dict[str, int] = {node.id: 0 for node in graph.nodes}
    for edge in graph.edges:
        remaining_in_degree[edge.target_id] += 1
    ready: list[str] = sorted(
        node_id for node_id, degree in remaining_in_degree.items() if degree == 0
    )
    heapq.heapify(ready)
    order: list[str] = []
    while ready:
        current = heapq.heappop(ready)
        order.append(current)
        for successor_id in _sorted_successor_ids(graph, current):
            remaining_in_degree[successor_id] -= 1
            if remaining_in_degree[successor_id] == 0:
                heapq.heappush(ready, successor_id)
    if len(order) != len(graph.nodes):
        raise GraphCycleError("topological_order: graph contains a cycle")
    return Traversal(
        strategy="topological", start_node_id=None, visited_order=tuple(order)
    )


def find_cycle(graph: Graph) -> tuple[str, ...] | None:
    """`docs/79` §10. One concrete cycle, as the sequence of node ids
    forming it (the first node repeated as the last, closing the
    loop), or `None` if the graph is acyclic. Iterative three-colour
    DFS (white/gray/black) over every node in canonical order, so two
    calls against the same graph always find the same cycle."""
    white, gray, black = 0, 1, 2
    color: dict[str, int] = {node.id: white for node in graph.nodes}

    for root in graph.nodes:
        if color[root.id] != white:
            continue
        stack: list[tuple[str, int]] = [(root.id, 0)]
        path: list[str] = [root.id]
        color[root.id] = gray
        while stack:
            current_id, successor_index = stack[-1]
            successors = _sorted_successor_ids(graph, current_id)
            if successor_index < len(successors):
                stack[-1] = (current_id, successor_index + 1)
                successor_id = successors[successor_index]
                if color[successor_id] == white:
                    color[successor_id] = gray
                    stack.append((successor_id, 0))
                    path.append(successor_id)
                elif color[successor_id] == gray:
                    cycle_start = path.index(successor_id)
                    return (*path[cycle_start:], successor_id)
                # black successor: already fully explored, no cycle through it
            else:
                color[current_id] = black
                stack.pop()
                path.pop()
    return None


def has_cycle(graph: Graph) -> bool:
    """`docs/79` §10."""
    return find_cycle(graph) is not None


def strongly_connected_components(graph: Graph) -> tuple[tuple[str, ...], ...]:
    """`docs/79` §10. Kosaraju's algorithm: a DFS finish-order pass
    over `graph`, then a second DFS pass over the transposed
    (edge-reversed) graph processing nodes in reverse finish order --
    each tree that pass discovers is one strongly connected component.
    Both passes iterate nodes/successors in canonical order, so the
    result is fully reproducible. Each component is returned as a
    sorted tuple of its own node ids; components are returned ordered
    by their own smallest node id."""
    finish_order: list[str] = []
    visited: set[str] = set()
    for root in graph.nodes:
        if root.id in visited:
            continue
        stack: list[tuple[str, int]] = [(root.id, 0)]
        visited.add(root.id)
        while stack:
            current_id, successor_index = stack[-1]
            successors = _sorted_successor_ids(graph, current_id)
            if successor_index < len(successors):
                stack[-1] = (current_id, successor_index + 1)
                successor_id = successors[successor_index]
                if successor_id not in visited:
                    visited.add(successor_id)
                    stack.append((successor_id, 0))
            else:
                finish_order.append(current_id)
                stack.pop()

    predecessors: dict[str, list[str]] = {node.id: [] for node in graph.nodes}
    for edge in graph.edges:
        predecessors[edge.target_id].append(edge.source_id)
    for ids in predecessors.values():
        ids.sort()

    visited_transpose: set[str] = set()
    components: list[tuple[str, ...]] = []
    for node_id in reversed(finish_order):
        if node_id in visited_transpose:
            continue
        component: list[str] = []
        stack2: list[str] = [node_id]
        visited_transpose.add(node_id)
        while stack2:
            current = stack2.pop()
            component.append(current)
            for predecessor_id in predecessors[current]:
                if predecessor_id not in visited_transpose:
                    visited_transpose.add(predecessor_id)
                    stack2.append(predecessor_id)
        components.append(tuple(sorted(component)))
    return tuple(sorted(components, key=lambda component: component[0]))


def shortest_path(
    graph: Graph, start_node_id: str, end_node_id: str
) -> tuple[str, ...] | None:
    """`docs/79` §10. The shortest (fewest-edges) directed path from
    `start_node_id` to `end_node_id`, as the sequence of node ids
    including both endpoints, or `None` if unreachable. BFS-based;
    deterministic given canonical successor ordering (there may be
    more than one shortest path -- this always finds the same one)."""
    _require_node(graph, start_node_id)
    _require_node(graph, end_node_id)
    if start_node_id == end_node_id:
        return (start_node_id,)
    predecessor: dict[str, str] = {}
    seen: set[str] = {start_node_id}
    queue: deque[str] = deque([start_node_id])
    while queue:
        current = queue.popleft()
        for successor_id in _sorted_successor_ids(graph, current):
            if successor_id in seen:
                continue
            seen.add(successor_id)
            predecessor[successor_id] = current
            if successor_id == end_node_id:
                path = [end_node_id]
                while path[-1] != start_node_id:
                    path.append(predecessor[path[-1]])
                return tuple(reversed(path))
            queue.append(successor_id)
    return None


def is_reachable(graph: Graph, start_node_id: str, end_node_id: str) -> bool:
    """`docs/79` §10."""
    return shortest_path(graph, start_node_id, end_node_id) is not None


def descendants(graph: Graph, node_id: str) -> tuple[str, ...]:
    """`docs/79` §10. Every node reachable from `node_id` via one or
    more edges, sorted. Includes `node_id` itself if -- and only if --
    a genuine cycle leads back to it; a node with no path back to
    itself is never its own descendant."""
    _require_node(graph, node_id)
    reached: set[str] = set()
    visited: set[str] = {node_id}
    queue: deque[str] = deque([node_id])
    while queue:
        current = queue.popleft()
        for successor_id in _sorted_successor_ids(graph, current):
            reached.add(successor_id)
            if successor_id not in visited:
                visited.add(successor_id)
                queue.append(successor_id)
    return tuple(sorted(reached))


def ancestors(graph: Graph, node_id: str) -> tuple[str, ...]:
    """`docs/79` §10. Every node with a directed path *to* `node_id`
    via one or more edges, sorted -- the mirror of `descendants`,
    walking `edges_to` instead of `edges_from`."""
    _require_node(graph, node_id)
    reached: set[str] = set()
    visited: set[str] = {node_id}
    queue: deque[str] = deque([node_id])
    while queue:
        current = queue.popleft()
        for edge in graph.edges_to(current):
            predecessor_id = edge.source_id
            reached.add(predecessor_id)
            if predecessor_id not in visited:
                visited.add(predecessor_id)
                queue.append(predecessor_id)
    return tuple(sorted(reached))
