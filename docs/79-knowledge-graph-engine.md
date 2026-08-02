# 79 — Knowledge Graph Engine

**Milestone 61.** Decision record:
[ADR-0063](adr/adr-0063-knowledge-graph-engine.md).
Module: `aurum_core.knowledge_graph_engine`.

## 1. Purpose

A deterministic, domain-agnostic semantic graph engine capable of
representing entities, concepts, relationships, provenance, temporal
evolution, and evidence.

```
Knowledge Extraction -> Knowledge Graph Engine -> Symbolic Reasoning ->
Domain Model Engine -> Hypothesis Generation
```

This is infrastructure only, existing solely to provide the semantic
graph substrate later milestones consume.

## 2. Why not `aurum_core.knowledge_graph`

That path already exists (Milestone 25, ADR-0027) — a schema-owning,
financial-domain, read-only sync layer with 13 closed node/edge types.
Genuinely incompatible with this milestone's schema-less, write-
capable, domain-agnostic scope. Escalated to the user before any code
was written (the same principle Milestone 55 applied to its own
`aurum_core.edge` collision); the user chose
`aurum_core.knowledge_graph_engine`. See ADR-0063 Context for the full
account.

## 3. Architecture and boundaries

| May | May not |
| --- | --- |
| Represent nodes, edges, properties, attributes, provenance | Contain any finance, science, biology, medicine, economics, physics, engineering, or legal knowledge |
| Construct, merge, version, snapshot, and diff graphs | Use probabilistic graph methods, graph embeddings, or graph ML |
| Traverse deterministically (BFS/DFS/topological/SCC/cycle/shortest-path/reachability) | Use a vector database or neural network |
| Query and index a graph structurally | Use an external graph database, Cypher, SPARQL, or RDF |
| Depend on the `GraphStore` Protocol | Import `aurum_core.knowledge_graph` (its financial-domain namesake) |
| — | Persist anything (no schema, no migration, no role) |

## 4. Properties and Attributes

`properties.py`'s `Property` (attached to a `Node`) and `Attribute`
(attached to an `Edge`) are identically shaped (`name: str, value:
str`) and distinguished purely by position, not by concept (ADR-0063
Context). Both open-vocabulary — `value` is always a plain string,
never a typed value system.

## 5. Provenance

`provenance.py`'s three-tier evidentiary structure: `Observation` (a
raw, timestamped datum actually recorded), `Citation` (a reference to
a source backing a claim), `Evidence` (a bundle of zero or more of
each, plus a description). `Provenance` is the mandatory record every
`Node`/`Edge` carries — origin (open string), creation timestamp,
source identifier, evidence chain, parent derivation (`derived_from`),
and version history (`version_ids`). `propagate_provenance` builds a
new `Provenance` for something derived from one or more existing
things, unioning their evidence and upstream derivation trails without
fabricating anything not already present.

## 6. Node and Relationship/Edge

`nodes.py`'s `Node`: caller-assigned `id`, open-string `label`,
`properties` (validated unique by name), mandatory `Provenance`.
`with_property`/`without_property` return a new `Node` — immutable, a
"property update" is a new value, never a mutation. `relationships.py`'s
`Relationship` is the named type of connection (open string, no
arity — every `Edge` in this package is binary by construction).
`edges.py`'s `Edge`: its own `id` (independent of its endpoints),
`relationship`, `source_id`/`target_id` (references, not embedded
`Node`s), `attributes`, mandatory `Provenance`. `is_self_loop()`
identifies `source_id == target_id`, structurally legal.

## 7. Graph

`graph.py`'s `Graph` is the immutable node/edge collection every
algorithm operates over — `nodes`/`edges` always canonically sorted
(`node_sort_key`/`edge_sort_key`) regardless of construction order,
referential integrity enforced at construction (`__post_init__`
rejects a duplicate id or a dangling edge reference).
`with_node`/`with_edge`/`without_node`/`without_edge` each return a
new `Graph`; `without_node` cascades to every edge that referenced it.

## 8. Traversal

`traversal.py` implements every algorithm the instruction names, all
iterative (never recursive, so a deep or cyclic graph can never raise
`RecursionError`) and deterministic (canonical neighbour order at
every branching point): `bfs`/`dfs` (returning a `Traversal` value),
`topological_order` (Kahn's algorithm with a min-heap for
deterministic tie-breaking, raises `GraphCycleError` on a cycle),
`find_cycle`/`has_cycle` (iterative three-colour DFS),
`strongly_connected_components` (Kosaraju's algorithm),
`shortest_path`/`is_reachable` (BFS-based), `ancestors`/`descendants`
(correctly include the query node itself only when a genuine cycle
leads back to it).

## 9. Subgraph, Query, Index

`subgraph.py`'s `extract_subgraph` computes the induced subgraph over
a requested node-id set (edges with only one endpoint present are
dropped, never left dangling); `extract_neighborhood` extracts
everything within a hop bound, built on `traversal.bfs`.
`queries.py`'s `GraphQuery` is a plain, caller-constructed structural
filter (label plus conjunctive property filters) — "no Cypher, no
SPARQL" rules out a parsed query language entirely.
`indexing.py`'s `GraphIndex` is the precomputed-lookup, performance-
oriented counterpart to `queries.run_query`'s linear scan; a dedicated
cross-check test proves the two always agree.

## 10. Versioning, Diff, Temporal history, Store

`versioning.py`'s `Version` (deliberately no `order=True` — see
ADR-0063 Context) and `Snapshot` (an immutable graph capture).
`diff.py`'s `GraphDiff` (added/removed/changed nodes and edges,
identity by id) and `apply_diff`, its exact inverse. `temporal.py`'s
`TemporalGraph` is the append-only version history — `commit` returns
a new `TemporalGraph`, `at` reconstructs any historical version by id,
forever queryable. `store.py`'s `GraphStore` Protocol
(`current_graph`/`versions`/`graph_at`) is what every consumer depends
on; `KnowledgeStore` is the one concrete implementation, wrapping a
`TemporalGraph`.

## 11. Merging and dependency tracking

`merging.py`'s `merge_graphs`: identity by exact id only (no
probabilistic resolution); a genuine content conflict is resolved
deterministically (later `created_at` wins, `source_id` tie-break) and
the losing side is preserved as a `Citation`, never discarded
(ADR-0063 Context). `dependencies.py`'s `dependency_closure`/
`dependents_closure` walk `Provenance.derived_from` chains — a
distinct relation from graph edges entirely; a node can depend on
something it shares no `Edge` with.

## 12. Identifiers

`identifiers.py`'s `derive_node_id`/`derive_edge_id`/
`derive_version_id`/`fingerprint_graph` build on `edge_intelligence
.identifiers.derive_identifier` (Milestone 55) — optional,
human-loggable content-address helpers, not structurally required.

## 13. Reuse map

| This milestone's component | Source |
| --- | --- |
| `derive_node_id`/`derive_edge_id`/`derive_version_id`/`fingerprint_graph` | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) |

Almost nothing else is reuse — the same "opposite of reuse" emphasis
Milestones 59/60 established, since this milestone's own scope is a
from-scratch, domain-agnostic graph substrate with no pre-existing
platform vocabulary to draw on.

## 14. A real design bug found and fixed before verification

1. **`Version` originally used `order=True`.** `parent_version_id: str
   | None` is a nullable field, and `None < "some-id"` raises
   `TypeError` in Python — the moment two versions differed in whether
   they had a parent (true for the very first version of any real
   history versus every version after it), sorting would have raised.
   Found by re-reading `versioning.py` before any test was written.
   Fixed by removing `order=True` and adding an explicit
   `version_sort_key` (`created_at` then `version_id`).

## 15. Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 953 tests, 18 source files.
- `lint-imports` — **46 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **14538 passed, 1 skipped**, 9h01m50s, exit 0.
  Reconciles exactly against Milestone 60's own confirmed-clean baseline:
  13585 (M60 platform total) + 953 (this milestone's own new tests) =
  14538.

## 16. Test suite

| File | Tests | Covers |
| --- | --- | --- |
| `test_knowledge_graph_engine_regression.py` | 316 | AST determinism guards, reproducibility, dataclass shape |
| `test_knowledge_graph_engine_boundaries.py` | 110 | Boundaries, layering, no-collision-with-M25, reuse/no-cycle proofs |
| `test_knowledge_graph_engine_traversal.py` | 71 | BFS/DFS/topological/cycle/SCC/shortest-path/reachability/ancestors/descendants |
| `test_knowledge_graph_engine_provenance.py` | 54 | Citation/Observation/Evidence/Provenance, propagation |
| `test_knowledge_graph_engine_graph.py` | 40 | Construction, referential integrity, mutators |
| `test_knowledge_graph_engine_nodes.py` | 34 | Property updates, identity, validation |
| `test_knowledge_graph_engine_properties.py` | 33 | Property/Attribute validation, ordering |
| `test_knowledge_graph_engine_queries.py` | 29 | GraphQuery construction and execution |
| `test_knowledge_graph_engine_edges.py` | 28 | Attribute updates, self-loops, validation |
| `test_knowledge_graph_engine_serialization.py` | 26 | Pickle round-trips, every public type |
| `test_knowledge_graph_engine_versioning.py` | 25 | Version/Snapshot, the order=True gotcha guard |
| `test_knowledge_graph_engine_temporal.py` | 24 | Commit, historical reconstruction, diff-between |
| `test_knowledge_graph_engine_diff.py` | 23 | GraphDiff computation and exact inverse |
| `test_knowledge_graph_engine_subgraph.py` | 21 | Induced and hop-bounded extraction |
| `test_knowledge_graph_engine_dependencies.py` | 17 | derived_from closure walks |
| `test_knowledge_graph_engine_identifiers.py` | 19 | Determinism, order-independence |
| `test_knowledge_graph_engine_indexing.py` | 18 | GraphIndex vs run_query cross-check |
| `test_knowledge_graph_engine_merging.py` | 19 | Identity resolution, conflicting provenance |
| `test_knowledge_graph_engine_relationships.py` | 15 | Relationship validation, ordering |
| `test_knowledge_graph_engine_store.py` | 14 | KnowledgeStore, GraphStore Protocol |
| `test_knowledge_graph_engine_protocol_conformance.py` | 9 | Non-KnowledgeStore GraphStore implementations |
| `test_knowledge_graph_engine_performance.py` | 8 | No pathological blowup at moderate scale |
| **Total** | **953** | (minimum required: 800) |

All pure — no database required.
