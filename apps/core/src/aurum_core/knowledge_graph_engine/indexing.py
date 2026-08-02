"""`GraphIndex` (`docs/79` §13, ADR-0063) -- a precomputed lookup
structure over one `Graph`'s nodes, built once and reused across many
`GraphQuery` executions. The performance-oriented counterpart to
`queries.run_query`'s own plain linear scan -- `run_indexed_query`
below is required (by a dedicated cross-check test) to return exactly
the same result as `run_query` for the same graph and query, never a
different, "optimised" answer.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from aurum_core.knowledge_graph_engine.graph import Graph
from aurum_core.knowledge_graph_engine.nodes import Node, node_sort_key
from aurum_core.knowledge_graph_engine.queries import GraphQuery, matches_query


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphIndex:
    """An immutable, precomputed index over `graph`'s nodes.
    `node_ids_by_label`/`node_ids_by_property` each map to a
    canonically-sorted tuple of node ids -- never a `Node` object
    directly, so looking a node back up always goes through `graph`
    itself, the one place its current data actually lives."""

    graph: Graph
    node_ids_by_label: Mapping[str, tuple[str, ...]]
    node_ids_by_property: Mapping[tuple[str, str], tuple[str, ...]]

    def node_ids_for_label(self, label: str) -> tuple[str, ...]:
        return self.node_ids_by_label.get(label, ())

    def node_ids_for_property(self, name: str, value: str) -> tuple[str, ...]:
        return self.node_ids_by_property.get((name, value), ())


def build_index(graph: Graph) -> GraphIndex:
    """`docs/79` §13. Builds a `GraphIndex` over `graph` in one linear
    pass. `graph.nodes` is already canonically sorted (`build_graph`'s
    own guarantee), so appending in iteration order gives every bucket
    an already-sorted tuple of ids, with no extra sort needed here."""
    by_label: dict[str, list[str]] = {}
    by_property: dict[tuple[str, str], list[str]] = {}
    for node in graph.nodes:
        by_label.setdefault(node.label, []).append(node.id)
        for prop in node.properties:
            by_property.setdefault((prop.name, prop.value), []).append(node.id)
    return GraphIndex(
        graph=graph,
        node_ids_by_label={label: tuple(ids) for label, ids in by_label.items()},
        node_ids_by_property={key: tuple(ids) for key, ids in by_property.items()},
    )


def run_indexed_query(index: GraphIndex, query: GraphQuery) -> tuple[Node, ...]:
    """`docs/79` §13. `queries.run_query`, but narrowing the candidate
    set via `index.node_ids_by_label` first whenever `query.label` is
    set, before applying every remaining clause with the identical
    `queries.matches_query` predicate `run_query` itself uses."""
    if query.label is not None:
        candidate_ids = frozenset(index.node_ids_for_label(query.label))
        candidates: tuple[Node, ...] = tuple(
            node for node in index.graph.nodes if node.id in candidate_ids
        )
    else:
        candidates = index.graph.nodes
    matched = (node for node in candidates if matches_query(node, query))
    return tuple(sorted(matched, key=node_sort_key))
