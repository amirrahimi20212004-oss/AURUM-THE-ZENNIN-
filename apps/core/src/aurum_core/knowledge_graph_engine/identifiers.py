"""Content-address identifiers (`docs/79` §20, ADR-0063) -- built on
`edge_intelligence.identifiers.derive_identifier`, reused the same way
every milestone since M55 has reused it.

**Not structurally required.** Every `Node`/`Edge` already carries a
caller-assigned `id`; every `Version` a caller-assigned `version_id`.
These exist only for a caller that wants a *deterministic, content-
derived* id instead of choosing one itself -- so that two independent
extraction passes describing the same real-world entity (the same
`label`/natural key) agree on its id without coordinating, and so a
`Version`'s own id can be tied to what it actually contains rather
than an arbitrary counter.
"""

from aurum_core.edge_intelligence.identifiers import derive_identifier
from aurum_core.knowledge_graph_engine.graph import Graph
from aurum_core.knowledge_graph_engine.nodes import node_sort_key


def derive_node_id(*, label: str, natural_key: str) -> str:
    """`docs/79` §20. A stable content address for a node, from its
    `label` and a caller-supplied natural key (an external identifier,
    a canonical name, ...) -- the same node described twice with the
    same `label`/`natural_key` always derives the same id."""
    return derive_identifier("node", label, natural_key)


def derive_edge_id(
    *, relationship_name: str, source_node_id: str, target_node_id: str
) -> str:
    """`docs/79` §20. A stable content address for an edge, from its
    relationship type and both endpoint ids."""
    return derive_identifier("edge", relationship_name, source_node_id, target_node_id)


def fingerprint_graph(graph: Graph) -> str:
    """`docs/79` §20. A deterministic content fingerprint for a whole
    `Graph` -- every node id and every edge's own
    `(id, source_id, target_id, relationship.name)`, in the graph's
    own canonical order. Two graphs with identical nodes/edges always
    fingerprint identically, regardless of construction order (`Graph`
    itself is already canonically sorted); two graphs differing in
    even one node or edge never collide (the same "join with a
    separator, never concatenate directly" discipline `edge_intelligence
    .identifiers.derive_identifier` itself relies on)."""
    node_components = tuple(node_sort_key(node) for node in graph.nodes)
    edge_components = tuple(
        component
        for edge in graph.edges
        for component in (
            edge.id,
            edge.source_id,
            edge.target_id,
            edge.relationship.name,
        )
    )
    return derive_identifier("graph", *node_components, *edge_components)


def derive_version_id(*, parent_version_id: str | None, graph: Graph) -> str:
    """`docs/79` §20. A stable content address for a `Version`, from
    its parent (or the literal string `"root"` for the first version
    in a history) and the fingerprint of the graph it captures -- two
    independently-built histories that reach the identical graph from
    the identical parent derive the identical version id."""
    return derive_identifier(
        "version", parent_version_id or "root", fingerprint_graph(graph)
    )
