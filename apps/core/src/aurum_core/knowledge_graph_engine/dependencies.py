"""Dependency tracking (`docs/79` §19, ADR-0063) -- walking a `Node`/
`Edge`'s own `Provenance.derived_from` chain. **Deliberately distinct
from `traversal.ancestors`/`descendants`**, which walk the graph's own
`Edge`s -- a completely different relation. "What did this depend on"
and "what depends on this" are questions about *derivation*
(provenance), not about the semantic structure the nodes/edges
themselves represent; a node can be derived from something it shares
no graph edge with at all (e.g. a merge, or an inference step that
consulted a fact without asserting an edge to it).
"""

from collections import deque

from aurum_core.knowledge_graph_engine.graph import Graph


def _derived_from_for(graph: Graph, identifier: str) -> tuple[str, ...]:
    """The `derived_from` tuple for `identifier`, whether it names a
    node or an edge -- `()` if `identifier` names neither (an external
    reference this graph cannot walk any further, recorded as a leaf,
    never an error: `derived_from` entries are not required to be
    node/edge ids present in this graph)."""
    node = graph.node_by_id(identifier)
    if node is not None:
        return node.provenance.derived_from
    edge = graph.edge_by_id(identifier)
    if edge is not None:
        return edge.provenance.derived_from
    return ()


def dependency_closure(graph: Graph, identifier: str) -> tuple[str, ...]:
    """`docs/79` §19. Every id that `identifier` was directly or
    transitively derived from, sorted -- "dependency tracking," walked
    forward through `derived_from`."""
    start = _derived_from_for(graph, identifier)
    reached: set[str] = set()
    visited: set[str] = set(start)
    queue: deque[str] = deque(start)
    while queue:
        current = queue.popleft()
        reached.add(current)
        for parent_id in _derived_from_for(graph, current):
            if parent_id not in visited:
                visited.add(parent_id)
                queue.append(parent_id)
    return tuple(sorted(reached))


def dependents_closure(graph: Graph, identifier: str) -> tuple[str, ...]:
    """`docs/79` §19. Every node/edge id in `graph` that depends on
    `identifier`, directly or transitively, sorted -- the reverse of
    `dependency_closure`. Requires a full pass over `graph` to build
    the reverse index, since `Provenance` only ever points backward
    (`derived_from`), never forward to its own dependents."""
    reverse: dict[str, list[str]] = {}
    for node in graph.nodes:
        for parent_id in node.provenance.derived_from:
            reverse.setdefault(parent_id, []).append(node.id)
    for edge in graph.edges:
        for parent_id in edge.provenance.derived_from:
            reverse.setdefault(parent_id, []).append(edge.id)
    for children in reverse.values():
        children.sort()

    reached: set[str] = set()
    visited: set[str] = {identifier}
    queue: deque[str] = deque([identifier])
    while queue:
        current = queue.popleft()
        for child_id in reverse.get(current, ()):
            reached.add(child_id)
            if child_id not in visited:
                visited.add(child_id)
                queue.append(child_id)
    return tuple(sorted(reached))
