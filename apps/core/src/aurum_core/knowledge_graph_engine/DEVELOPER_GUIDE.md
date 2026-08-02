# Developer Guide — `aurum_core.knowledge_graph_engine`

A task-oriented companion to `README.md` and `docs/79`. `README.md`
explains what the package *is*; this explains how to actually build
something with it.

## 1. The vocabulary, in one paragraph

A `Node` is one entity or concept — a caller-assigned `id`, an
open-string `label` (what kind of thing it is), a set of `Property`
values, and mandatory `Provenance`. An `Edge` is a directed, typed
connection between two node ids, carrying its own `Relationship` type,
`Attribute` values, and its own mandatory `Provenance`. A `Graph` is
the immutable collection of `Node`s and `Edge`s everything else
operates over. Nothing here has a fixed meaning — `label` and
`Relationship.name` are whatever the caller decides they mean.

## 2. Building a graph

```python
from datetime import UTC, datetime
from aurum_core.knowledge_graph_engine import (
    Property, build_edge, build_graph, build_node, build_provenance, build_relationship,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)
parent_of = build_relationship("parent_of")

def node(node_id, **props):
    properties = tuple(Property(name=k, value=v) for k, v in props.items())
    return build_node(
        id=node_id,
        label="person",
        provenance=build_provenance(origin="user_input", created_at=NOW, source_id="genealogy-import"),
        properties=properties,
    )

alice = node("alice", name="Alice", birth_year="1950")
bob = node("bob", name="Bob", birth_year="1975")

edge = build_edge(
    id="e1", relationship=parent_of, source_id="alice", target_id="bob",
    provenance=build_provenance(origin="user_input", created_at=NOW, source_id="genealogy-import"),
)

graph = build_graph(nodes=[alice, bob], edges=[edge])
```

**`Provenance` is mandatory on every `Node` and `Edge`.** There is no
way to construct one without it — "nothing may exist without
traceability" is enforced by the type signature, not by convention.

Always use `build_node`/`build_edge`/`build_graph`/`build_relationship`
rather than the dataclass constructors directly — they validate (arity
of relationships, referential integrity, uniqueness) in one step.

## 3. Updating data — always produces a new value

`Graph`, `Node`, and `Edge` are all immutable. There is no method that
mutates one in place:

```python
bob_v2 = bob.with_property(Property(name="birth_year", value="1976"))
graph_v2 = graph.with_node(bob_v2)   # a new Graph; graph itself is untouched

graph.node_by_id("bob").property_value("birth_year")     # '1975'
graph_v2.node_by_id("bob").property_value("birth_year")  # '1976'
```

`with_node`/`with_edge` replace any existing node/edge sharing the
same id (the identity `Graph` cares about); `without_node` cascades to
every edge that referenced the removed node.

## 4. Traversing a graph

```python
from aurum_core.knowledge_graph_engine.traversal import bfs, ancestors, shortest_path

bfs(graph, "alice").visited_order          # ('alice', 'bob', 'carol')
ancestors(graph, "carol")                  # ('alice', 'bob')
shortest_path(graph, "alice", "carol")     # ('alice', 'bob', 'carol')
```

Every traversal function visits neighbours in a fixed, canonical order
— the same graph always produces the same traversal result, in the
same process and across separate runs.

## 5. Querying

```python
from aurum_core.knowledge_graph_engine import build_query, run_query

result = run_query(graph, build_query(label="person"))
```

`GraphQuery` is a plain data object (a label filter plus a conjunction
of exact-match property filters) — there is no query language to
parse. For a large graph queried repeatedly, build a `GraphIndex` once
and use `run_indexed_query` instead — it always returns exactly what
`run_query` would, just faster.

## 6. Versioning and history

```python
from aurum_core.knowledge_graph_engine import build_knowledge_store

store = build_knowledge_store()
store = store.commit(graph, version_id="v1", created_at=NOW, description="initial import")
store = store.commit(graph_v2, version_id="v2", created_at=NOW, description="corrected bob's birth year")

store.current_graph()             # graph_v2
store.graph_at("v1")               # graph, exactly as it was
[v.version_id for v in store.versions()]   # ['v1', 'v2']
```

Every `commit` returns a *new* `KnowledgeStore` — the one before it is
untouched, and every historical version stays queryable via `graph_at`
forever, not just the most recent one.

## 7. Diffing two versions

```python
from aurum_core.knowledge_graph_engine import diff_graphs

diff = diff_graphs(graph, graph_v2)
diff.changed_nodes   # ((bob, bob_v2),)
```

`apply_diff(graph, diff)` is the exact inverse — it reconstructs
`graph_v2` from `graph` and the diff.

## 8. Merging graphs from independent sources

```python
from datetime import timedelta
from aurum_core.knowledge_graph_engine import merge_graphs

merged = merge_graphs(graph_a, graph_b, merged_at=NOW + timedelta(days=1))
```

Identity is always by exact `id` — never by how similar two nodes'
properties look (no probabilistic or fuzzy matching exists in this
package). When the same id appears in both graphs with *different*
content, the one with the later `provenance.created_at` wins (ties
broken by `source_id`), and **the losing side is never silently
dropped** — it is recorded as a `Citation` on the winner's own
provenance, so you can always see that a conflict happened:

```python
merged_node = merged.node_by_id("carol")
merged_node.provenance.evidence[0].description   # 'conflict resolved during merge'
merged_node.provenance.evidence[0].citations[0].source_id  # the losing source
```

## 9. Recording derivation and tracking dependencies

If a node/edge is derived from others rather than asserted directly,
say so in its own `Provenance.derived_from`:

```python
grandparent_provenance = build_provenance(
    origin="inference", created_at=NOW, source_id="ancestry-engine",
    derived_from=("alice", "bob", "carol"),
)
```

Then `dependency_closure`/`dependents_closure` walk that chain — a
completely separate relation from graph edges:

```python
from aurum_core.knowledge_graph_engine import dependency_closure

dependency_closure(graph, "some-derived-node-id")   # every id it (transitively) depends on
```

`propagate_provenance` is for the case where you are deriving
something new *from things that are themselves already derived* — it
unions their own upstream `derived_from` trails and evidence, so
nothing already recorded gets lost as derivations chain together.

## 10. Common pitfalls

**A `Node`'s properties must have unique names.** `build_node` raises
`InvalidNodeError` for two `Property`s sharing a name — use
`with_property` to replace one, never construct a node with duplicates.

**An `Edge` cannot reference a node that is not in the `Graph`.**
`Graph`'s own `__post_init__` (via `build_graph`/`with_edge`) checks
this — a dangling edge can never exist inside a valid `Graph`.

**`ancestors`/`descendants` exclude the query node itself, unless a
genuine cycle leads back to it.** On an acyclic chain `a -> b -> c`,
`descendants(graph, "a")` is `('b', 'c')`, not `('a', 'b', 'c')`. If
`a` is reachable from itself via a real cycle, it *is* included — this
is correct, not a special case to work around.

**`topological_order` raises on a cycle.** Check `has_cycle` first if
you are not certain the graph is acyclic.

## 11. Extending with a new storage backend

Nothing in `traversal.py`/`queries.py`/`merging.py`/`dependencies.py`
depends on the concrete `KnowledgeStore` type — only `GraphStore`
consumers (if you build one) need to depend on the Protocol
(`current_graph`, `versions`, `graph_at`):

```python
from dataclasses import dataclass
from aurum_core.knowledge_graph_engine import Graph, Version

@dataclass(frozen=True, slots=True)
class MyStorageBackend:
    def current_graph(self) -> Graph: ...
    def versions(self) -> tuple[Version, ...]: ...
    def graph_at(self, version_id: str) -> Graph: ...
```

See `GRAPH_EXAMPLES.md` for full worked examples.
