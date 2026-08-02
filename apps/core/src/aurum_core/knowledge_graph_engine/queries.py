"""`GraphQuery` (`docs/79` §12, ADR-0063) -- a declarative, structural
filter over a `Graph`'s nodes. **No query language** -- "No Cypher, no
SPARQL" (the milestone's own words) rules out a string-parsed query
surface entirely; a `GraphQuery` is a plain, caller-constructed value
object, executed by direct field comparison, never by parsing anything.
"""

from dataclasses import dataclass

from aurum_core.knowledge_graph_engine.graph import Graph
from aurum_core.knowledge_graph_engine.nodes import Node, node_sort_key


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class PropertyFilter:
    """One required exact match: the queried node must carry a
    `Property` named `name` whose `value` equals `value`."""

    name: str
    value: str


@dataclass(frozen=True, slots=True, kw_only=True)
class GraphQuery:
    """A structural node filter. Every set field is a conjunctive
    (AND) requirement -- `label=None` means "any label"; a non-empty
    `property_filters` requires *every* listed filter to match (a
    node missing any one of them is excluded)."""

    label: str | None = None
    property_filters: tuple[PropertyFilter, ...] = ()


def build_query(
    *, label: str | None = None, property_filters: tuple[PropertyFilter, ...] = ()
) -> GraphQuery:
    """`docs/79` §12. The one constructor every caller should use --
    named for symmetry with every other `build_*` factory in this
    package."""
    return GraphQuery(label=label, property_filters=property_filters)


def matches_query(node: Node, query: GraphQuery) -> bool:
    """`docs/79` §12. `True` if `node` satisfies every clause of
    `query` -- the one predicate both `run_query`'s plain scan and
    `indexing.run_indexed_query`'s narrowed scan share, so the two
    can never silently diverge on what counts as a match."""
    if query.label is not None and node.label != query.label:
        return False
    for prop_filter in query.property_filters:
        if node.property_value(prop_filter.name) != prop_filter.value:
            return False
    return True


def run_query(graph: Graph, query: GraphQuery) -> tuple[Node, ...]:
    """`docs/79` §12. Every node in `graph` matching every clause of
    `query`, in canonical (`node_sort_key`) order -- a plain linear
    scan; `indexing.GraphIndex` exists for the same query executed
    against a large graph where a scan is too slow."""
    return tuple(
        sorted((n for n in graph.nodes if matches_query(n, query)), key=node_sort_key)
    )
