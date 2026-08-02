# `aurum_core.knowledge_graph_engine`

**Milestone 61 — Knowledge Graph Engine.** Specification: `docs/79`.
Decision record: `docs/adr/adr-0063-knowledge-graph-engine.md`.

## What this module is

A deterministic, domain-agnostic semantic graph engine: entities,
concepts, relationships, provenance, temporal evolution, and evidence.

```
Knowledge Extraction -> Knowledge Graph Engine -> Symbolic Reasoning ->
Domain Model Engine -> Hypothesis Generation
```

Later milestones (Knowledge Extraction Intelligence, Research
Intelligence, Symbolic Reasoning, the Domain Model Engine, Hypothesis
Generation, future Autonomous Scientists) all consume this substrate;
this package supplies only the graph, never any domain fact about what
its nodes and edges mean.

## Why `knowledge_graph_engine`, not `knowledge_graph`

`aurum_core.knowledge_graph` already exists (Milestone 25, ADR-0027) —
a schema-owning, financial-domain, read-only sync layer over
`research`/`discovery`/`feature_mining`/`challenger`/`edge`/
`execution_analysis`/`portfolio`/`marketdata`. It cannot be repurposed
or merged with a schema-less, write-capable, domain-agnostic engine —
the identical tension Milestone 55 hit with `aurum_core.edge`,
resolved the identical way: a new top-level module name, disclosed
prominently (ADR-0063 Context), never a silent overload of the taken
path. Neither module imports the other.

## What this module is not

It contains **no finance, science, biology, medicine, economics,
physics, engineering, or legal knowledge** — `Node.label` and
`Relationship.name` are open strings, never a closed ontology. No
probabilistic graph methods, no graph embeddings, no vector databases,
no neural networks, no graph ML, no external graph database, no
Cypher, no SPARQL, no RDF, no Neo4j dependency.

## Core components

| Component | File | Role |
| --- | --- | --- |
| `Property`, `Attribute` | `properties.py` | Named values attached to a `Node` / an `Edge`, respectively |
| `Citation`, `Observation`, `Evidence`, `Provenance` | `provenance.py` | The mandatory traceability record every `Node`/`Edge` carries |
| `Node` | `nodes.py` | One graph entity — id, label, properties, provenance |
| `Relationship` | `relationships.py` | The named type of connection an `Edge` carries |
| `Edge` | `edges.py` | One directed, typed connection between two node ids |
| `Graph` | `graph.py` | The immutable node/edge collection; referential integrity enforced |
| `Traversal`, `bfs`/`dfs`/`topological_order`/`find_cycle`/`strongly_connected_components`/`shortest_path`/`ancestors`/`descendants` | `traversal.py` | Every deterministic graph algorithm the milestone names |
| `Subgraph`, `extract_subgraph`/`extract_neighborhood` | `subgraph.py` | Induced and hop-bounded graph extraction |
| `GraphQuery`, `run_query` | `queries.py` | A declarative, structural node filter — no query language |
| `GraphIndex`, `run_indexed_query` | `indexing.py` | The performance-oriented counterpart to `run_query`'s linear scan |
| `Version`, `Snapshot` | `versioning.py` | One immutable point in a graph's history, and its full capture |
| `GraphDiff`, `diff_graphs`/`apply_diff` | `diff.py` | The deterministic difference between two graphs, and its exact inverse |
| `TemporalGraph` | `temporal.py` | The append-only version history of one graph's evolution |
| `GraphStore` (Protocol), `KnowledgeStore` | `store.py` | The abstract storage seam, and its one concrete implementation |
| `merge_graphs` | `merging.py` | Deterministic graph merging with exact-id identity resolution |
| `dependency_closure`, `dependents_closure` | `dependencies.py` | Walking `Provenance.derived_from` chains — distinct from graph-edge traversal |
| `derive_node_id`/`derive_edge_id`/`derive_version_id`/`fingerprint_graph` | `identifiers.py` | Optional, content-derived ids |

## Architecture rules

Pure Python, immutable dataclasses, strict typing, Protocol-first
interfaces, no circular imports, no database, no networking, no
filesystem access, no hidden global state, side-effect-free algorithms.

## Modular by layer

Each capability is a self-contained module; the dependency order is
strictly one-directional. A structural test
(`test_knowledge_graph_engine_boundaries.py`) enforces it.

| Layer | May import from this package |
| --- | --- |
| `properties` | *nothing* |
| `provenance` | *nothing* |
| `relationships` | *nothing* |
| `nodes` | `properties`, `provenance` |
| `edges` | `properties`, `provenance`, `relationships` |
| `graph` | `edges`, `nodes` |
| `traversal` | `graph` |
| `subgraph` | `graph`, `traversal` |
| `queries` | `graph`, `nodes` |
| `indexing` | `graph`, `nodes`, `queries` |
| `versioning` | `graph` |
| `diff` | `edges`, `graph`, `nodes` |
| `temporal` | `diff`, `graph`, `versioning` |
| `store` | `graph`, `temporal`, `versioning` |
| `merging` | `edges`, `graph`, `nodes`, `provenance` |
| `dependencies` | `graph` |
| `identifiers` | `graph`, `nodes` |

## Reuse map

| This milestone's component | Source |
| --- | --- |
| `derive_node_id`/`derive_edge_id`/`derive_version_id`/`fingerprint_graph` | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) |

Not structurally required — every `Node`/`Edge`/`Version` already
carries a caller-assigned id. Otherwise a from-scratch build, the same
"opposite of reuse" emphasis Milestones 59/60 established: no
pre-existing domain-agnostic graph vocabulary anywhere in this
platform to draw on.

## Determinism

No randomness, no UUID4, no clock reads, no hidden mutable state, no
nondeterministic ordering — each enforced by AST-level regression
tests. `Graph.nodes`/`Graph.edges` are always canonically sorted
(`node_sort_key`/`edge_sort_key`) regardless of construction order;
every traversal visits neighbours in that same canonical order.
Provenance is mandatory on every `Node`/`Edge` — nothing exists
without traceability.

## Persistence

**None.** No schema, table, migration, or role. Every test is pure.
