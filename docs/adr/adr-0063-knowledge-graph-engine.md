# ADR-0063 — Knowledge Graph Engine (Milestone 61)

| Field | Value |
|---|---|
| ADR ID | ADR-0063 |
| Status | **Approved** |
| Date | 2026-08-02 |
| Amends | `docs/03-system-architecture.md` §2/§3; `docs/41-self-improving-research-operating-system.md` §11 (M61 marked built) |
| Creates | `docs/79-knowledge-graph-engine.md`; `aurum_core.knowledge_graph_engine` and its import-linter contract. **No schema, no role, no migration.** |
| Concerns | Milestone 61 — deterministic, domain-agnostic semantic graph substrate: entities, concepts, relationships, provenance, temporal evolution, evidence; no probabilistic graph methods, no graph embeddings, no vector databases, no neural networks, no graph ML, no external graph database, no Cypher, no SPARQL, no RDF, no Neo4j dependency |

## Context

### A genuine module-path collision, escalated rather than resolved silently

The instruction's own literal module path, `aurum_core.knowledge_graph`,
is already taken — Milestone 25 (ADR-0027) built a schema-owning,
financial-domain, read-only sync layer under that exact name: 13 closed
node/edge Literal types (`Feature`, `Dataset`, `Instrument`,
`Strategy`, `Hypothesis`, `Experiment`, `ValidationResult`,
`EdgeObservation`, `PortfolioDecision`, ...), a real Postgres schema
and role, and roughly a dozen other packages naming it in their own
import-linter contracts as a forbidden or permitted dependency. That
module is a *pull-based, read-only projection* of already-governed
financial state; this milestone asks for a *schema-less,
write-capable, completely domain-agnostic* graph engine. The two
cannot be merged or repurposed into one another without either
persisting this milestone's own graph (which it declines) or bolting
an unpersisted mode onto a persisted module already relied on by a
dozen consumers.

This is structurally the same tension Milestone 55 hit with
`aurum_core.edge` (ADR-0057) — a wanted module path already claimed by
older, incompatible infrastructure — resolved there by escalating to
the user rather than silently overloading the name, and landing on a
new top-level module (`edge_intelligence`) instead. The identical
principle applies here: **before writing any code**, the collision was
surfaced to the user directly, with a recommendation and named
alternatives, and the resolution — `aurum_core.knowledge_graph_engine`
— was the user's own explicit choice, not assumed.

### Almost entirely new infrastructure, not reuse

The same shape Milestones 59 and 60 already established for
foundational, domain-agnostic infrastructure: nothing in this platform
already provides a generic node/edge/property/provenance/versioning
substrate, so there is almost nothing to reuse. The one genuine reuse
point is `edge_intelligence.identifiers.derive_identifier` (Milestone
55), used only for optional, human-loggable content-address ids — not
structurally required, since every `Node`/`Edge`/`Version` already
carries a caller-assigned identity.

### Property vs. Attribute: a positional distinction, not a conceptual one

The instruction names both `Property` and `Attribute` as separate
required types without further definition. Rather than inventing an
artificial semantic difference between them, this package gives them
identical shape (`name: str`, `value: str`) and distinguishes them
purely by *position*: a `Property` is attached to a `Node`, an
`Attribute` to an `Edge` — the same distinction many property-graph
systems draw informally between node data and edge data. Both are
open-vocabulary, `str`-valued only — no typed value system, the same
"open string, never a closed vocabulary" discipline `terms.Entity.name`
established in `aurum_core.symbolic_reasoning` (Milestone 60).

### Three tiers of evidentiary support

`Observation` (a raw, timestamped datum actually recorded),
`Citation` (a reference to a source backing a claim, without itself
being a recorded datum), and `Evidence` (the bundle a `Provenance`'s
own evidence chain is made of, zero or more of each) — a deliberate
three-tier structure so "evidence chain" (one of the mandatory
`Provenance` fields the instruction names) has real, inspectable
content rather than a single opaque blob.

### A real design bug found and fixed before any test was written

The first draft of `Version` gave it `order=True`, matching every
other atomic type in this package. But `Version.parent_version_id:
str | None` is a nullable field — comparing `None < "some-id"` raises
`TypeError` in Python, the identical hazard `aurum_core.
symbolic_reasoning.terms` documents for `Entity | Variable` (Milestone
60), extended here to a new root cause: not a union of two dataclasses,
but a plain `Optional` field. The moment two `Version`s differ in
whether they have a parent (true for essentially every real version
history — the first version always has `parent_version_id=None`, every
subsequent one does not), a bare `sorted()` over them would raise.
Found by re-reading `versioning.py` before any test was written, the
same discipline that caught the M60 gotcha. Fixed by removing
`order=True` from `Version` and adding an explicit,
always-comparable `version_sort_key` (`created_at` then `version_id`,
deliberately never `parent_version_id`).

### Deterministic graph merging and entity identity resolution

"No probabilistic graph methods" rules out any fuzzy or ML-based
identity resolution — two nodes are the same entity if and only if
they share an `id`, never because their properties merely look
similar. When the same id appears in both graphs being merged with
*different* content, this is a genuine conflict: `merging.
merge_graphs` resolves it deterministically (later `provenance
.created_at` wins, ties broken by comparing `source_id`) and **never
silently discards the losing side** — the loser's own source and
timestamp are recorded as a `Citation` on the merged result's own
evidence chain, directly serving "conflicting provenance" (one of the
instruction's own required testing categories).

### `frozenset`/`dict` iteration order is not deterministic across runs

Python salts string hashing per process by default (PEP 456) unless
`PYTHONHASHSEED` is fixed. Every algorithm in `traversal.py` visits
neighbours in canonical (`edges.edge_sort_key`) order at each
branching point — never insertion order, never a `set`'s own
hash-dependent order — so BFS/DFS/topological order/cycle detection/
SCC/shortest path are reproducible across separate process runs, not
merely within one.

## Decision

Create `aurum_core.knowledge_graph_engine` as a schema-less,
pure-Python package of seventeen core modules, implementing every type
the instruction names (`Node`, `Edge`, `Relationship`, `Property`,
`Attribute`, `Evidence`, `Provenance`, `Citation`, `Observation`,
`Graph`, `Subgraph`, `Snapshot`, `Version`, `GraphDiff`, `Traversal`,
`GraphQuery`, `GraphIndex`, `TemporalGraph`, `KnowledgeStore`) and
every algorithm it requires (deterministic graph construction,
merging, entity identity resolution, versioning, snapshots, diffing,
dependency tracking, provenance propagation, temporal edges,
historical reconstruction, subgraph extraction, BFS, DFS, topological
traversal, strongly connected components, cycle detection, shortest
path, reachability, ancestor/descendant lookup).

## Consequences

1. **Named `knowledge_graph_engine`, not `knowledge_graph`** — a
   deliberate, escalated, user-confirmed departure from the
   instruction's own literal module path, disclosed prominently rather
   than silently resolved. The existing `aurum_core.knowledge_graph`
   (Milestone 25) needed zero changes; neither module imports the
   other.
2. **This milestone is intentionally almost entirely new
   infrastructure, not reuse** — the same shape Milestones 59/60
   established. The one genuine reuse point
   (`edge_intelligence.identifiers`) is exhaustively disclosed rather
   than padded out.
3. **`Version` deliberately has no `order=True`** — a disclosed
   asymmetry, required because `parent_version_id` may be `None`.
   Callers needing a deterministic order use `version_sort_key`
   explicitly.
4. **Merge conflicts are resolved deterministically and never
   silently** — the losing side's provenance is preserved as a
   `Citation`, never dropped.
5. **No new migration slot was consumed**, so the next milestone
   needing persistence still takes `0055`.

## Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 953 tests.
- `lint-imports` — **46 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **14538 passed, 1 skipped**, 9h01m50s, exit 0; see `docs/79` §15.
