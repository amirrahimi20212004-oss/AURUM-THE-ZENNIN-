"""`aurum_core.knowledge_graph_engine` -- the Knowledge Graph Engine
(`docs/79`, ADR-0063). A deterministic, domain-agnostic semantic graph
substrate: entities, concepts, relationships, provenance, temporal
evolution, and evidence, sitting between Knowledge Extraction and
Symbolic Reasoning:

```
Knowledge Extraction -> Knowledge Graph Engine -> Symbolic Reasoning ->
Domain Model Engine -> Hypothesis Generation
```

**Named `knowledge_graph_engine`, not `knowledge_graph`.** The
`aurum_core.knowledge_graph` path is already a schema-owning,
financial-domain, read-only sync layer (Milestone 25, ADR-0027) --
genuinely incompatible with a schema-less, write-capable,
domain-agnostic graph engine. Disclosed prominently, the identical
resolution `edge_intelligence` (Milestone 55) reached for its own
`aurum_core.edge` collision -- see ADR-0063 Context.

**Infrastructure only.** It contains no finance, science, biology,
medicine, economics, physics, engineering, or legal knowledge, no
machine learning, no probability, and no statistical assumptions --
`Node.label` and `Relationship.name` are open strings, never a closed
ontology. No probabilistic graph methods, no graph embeddings, no
vector databases, no neural networks, no graph ML, no external graph
database, no Cypher, no SPARQL, no RDF, no Neo4j dependency.

**Every algorithm is deterministic.** `Graph.nodes`/`Graph.edges` are
always canonically sorted (`nodes.node_sort_key`/`edges.edge_sort_key`)
regardless of construction order; every traversal visits neighbours in
that same canonical order; `frozenset`/`dict` iteration is never relied
on for anything user-visible (Python salts string hashing per process
by default).

**Provenance is mandatory, never optional.** Every `Node` and every
`Edge` carries a `Provenance` -- origin, creation timestamp, source
identifier, evidence chain, parent derivation, version history.
"Nothing may exist without traceability" (the milestone's own words).

**Immutable, versioned by construction.** `Graph` is never mutated in
place; every modification (`with_node`, `with_edge`, `merge_graphs`,
...) returns a new value. `TemporalGraph`/`KnowledgeStore` commit new
`Version`s append-only -- every historical version remains queryable
via `at`/`graph_at`, forever.

See the module-level docstrings for the full design; this file only
re-exports the public interface.
"""

from aurum_core.knowledge_graph_engine.dependencies import (
    dependency_closure,
    dependents_closure,
)
from aurum_core.knowledge_graph_engine.diff import GraphDiff, apply_diff, diff_graphs
from aurum_core.knowledge_graph_engine.edges import (
    Edge,
    InvalidEdgeError,
    build_edge,
    edge_sort_key,
)
from aurum_core.knowledge_graph_engine.graph import (
    Graph,
    InvalidGraphError,
    build_graph,
)
from aurum_core.knowledge_graph_engine.identifiers import (
    derive_edge_id,
    derive_node_id,
    derive_version_id,
    fingerprint_graph,
)
from aurum_core.knowledge_graph_engine.indexing import (
    GraphIndex,
    build_index,
    run_indexed_query,
)
from aurum_core.knowledge_graph_engine.merging import merge_graphs
from aurum_core.knowledge_graph_engine.nodes import (
    InvalidNodeError,
    Node,
    build_node,
    node_sort_key,
)
from aurum_core.knowledge_graph_engine.properties import (
    Attribute,
    InvalidPropertyError,
    Property,
    attributes_by_name,
    properties_by_name,
)
from aurum_core.knowledge_graph_engine.provenance import (
    Citation,
    Evidence,
    InvalidProvenanceError,
    Observation,
    Provenance,
    build_provenance,
    propagate_provenance,
)
from aurum_core.knowledge_graph_engine.queries import (
    GraphQuery,
    PropertyFilter,
    build_query,
    matches_query,
    run_query,
)
from aurum_core.knowledge_graph_engine.relationships import (
    InvalidRelationshipError,
    Relationship,
    build_relationship,
)
from aurum_core.knowledge_graph_engine.store import (
    GraphStore,
    KnowledgeStore,
    build_knowledge_store,
)
from aurum_core.knowledge_graph_engine.subgraph import (
    Subgraph,
    extract_neighborhood,
    extract_subgraph,
)
from aurum_core.knowledge_graph_engine.temporal import (
    DuplicateVersionError,
    TemporalGraph,
    UnknownVersionError,
    build_temporal_graph,
)
from aurum_core.knowledge_graph_engine.traversal import (
    GraphCycleError,
    Traversal,
    UnknownNodeError,
    ancestors,
    bfs,
    descendants,
    dfs,
    find_cycle,
    has_cycle,
    is_reachable,
    shortest_path,
    strongly_connected_components,
    topological_order,
)
from aurum_core.knowledge_graph_engine.versioning import (
    InvalidVersionError,
    Snapshot,
    Version,
    build_snapshot,
    build_version,
    version_sort_key,
)

__all__ = [
    "Attribute",
    "Citation",
    "DuplicateVersionError",
    "Edge",
    "Evidence",
    "Graph",
    "GraphCycleError",
    "GraphDiff",
    "GraphIndex",
    "GraphQuery",
    "GraphStore",
    "InvalidEdgeError",
    "InvalidGraphError",
    "InvalidNodeError",
    "InvalidPropertyError",
    "InvalidProvenanceError",
    "InvalidRelationshipError",
    "InvalidVersionError",
    "KnowledgeStore",
    "Node",
    "Observation",
    "Property",
    "PropertyFilter",
    "Provenance",
    "Relationship",
    "Snapshot",
    "Subgraph",
    "TemporalGraph",
    "Traversal",
    "UnknownNodeError",
    "UnknownVersionError",
    "Version",
    "ancestors",
    "apply_diff",
    "attributes_by_name",
    "bfs",
    "build_edge",
    "build_graph",
    "build_index",
    "build_knowledge_store",
    "build_node",
    "build_provenance",
    "build_query",
    "build_relationship",
    "build_snapshot",
    "build_temporal_graph",
    "build_version",
    "dependency_closure",
    "dependents_closure",
    "derive_edge_id",
    "derive_node_id",
    "derive_version_id",
    "descendants",
    "dfs",
    "diff_graphs",
    "edge_sort_key",
    "extract_neighborhood",
    "extract_subgraph",
    "find_cycle",
    "fingerprint_graph",
    "has_cycle",
    "is_reachable",
    "matches_query",
    "merge_graphs",
    "node_sort_key",
    "propagate_provenance",
    "properties_by_name",
    "run_indexed_query",
    "run_query",
    "shortest_path",
    "strongly_connected_components",
    "topological_order",
    "version_sort_key",
]
