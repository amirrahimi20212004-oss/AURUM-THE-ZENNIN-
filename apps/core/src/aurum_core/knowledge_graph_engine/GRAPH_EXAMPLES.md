# Graph Examples — `aurum_core.knowledge_graph_engine`

Ten worked examples, each runnable as-is. Every output shown below was
produced by actually running the code, not hand-written.

## 1. Building a small family graph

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
        id=node_id, label="person",
        provenance=build_provenance(origin="user_input", created_at=NOW, source_id="genealogy-import"),
        properties=properties,
    )

alice = node("alice", name="Alice", birth_year="1950")
bob = node("bob", name="Bob", birth_year="1975")
carol = node("carol", name="Carol", birth_year="2000")

edge_ab = build_edge(
    id="e1", relationship=parent_of, source_id="alice", target_id="bob",
    provenance=build_provenance(origin="user_input", created_at=NOW, source_id="genealogy-import"),
)
edge_bc = build_edge(
    id="e2", relationship=parent_of, source_id="bob", target_id="carol",
    provenance=build_provenance(origin="user_input", created_at=NOW, source_id="genealogy-import"),
)

graph = build_graph(nodes=[alice, bob, carol], edges=[edge_ab, edge_bc])
```

```
nodes: ['alice', 'bob', 'carol']
edges: [('alice', 'bob'), ('bob', 'carol')]
```

## 2. Traversal

```python
from aurum_core.knowledge_graph_engine.traversal import (
    ancestors, bfs, find_cycle, shortest_path, strongly_connected_components,
)

bfs(graph, "alice").visited_order
ancestors(graph, "carol")
shortest_path(graph, "alice", "carol")
find_cycle(graph)
strongly_connected_components(graph)
```

```
bfs from alice: ('alice', 'bob', 'carol')
ancestors of carol: ('alice', 'bob')
shortest_path alice->carol: ('alice', 'bob', 'carol')
find_cycle: None
scc: (('alice',), ('bob',), ('carol',))
```

Every node is its own strongly connected component — the graph is a
plain DAG, no cycle anywhere.

## 3. Querying

```python
from aurum_core.knowledge_graph_engine import build_query, run_query

result = run_query(graph, build_query(label="person"))
```

```
all persons: ['alice', 'bob', 'carol']
```

## 4. Property updates are immutable

```python
bob_v2 = bob.with_property(Property(name="birth_year", value="1976"))
graph_v2 = graph.with_node(bob_v2)

graph.node_by_id("bob").property_value("birth_year")      # unchanged
graph_v2.node_by_id("bob").property_value("birth_year")   # updated
```

```
bob birth_year in graph: 1975
bob birth_year in graph_v2: 1976
```

## 5. Diffing two versions

```python
from aurum_core.knowledge_graph_engine import diff_graphs

diff = diff_graphs(graph, graph_v2)
[(old.id, new.property_value("birth_year")) for old, new in diff.changed_nodes]
```

```
changed nodes: [('bob', '1976')]
```

## 6. Versioning through a `KnowledgeStore`

```python
from datetime import timedelta
from aurum_core.knowledge_graph_engine import build_knowledge_store

store = build_knowledge_store()
store = store.commit(graph, version_id="v1", created_at=NOW, description="initial import")
store = store.commit(
    graph_v2, version_id="v2", created_at=NOW + timedelta(days=1),
    description="corrected bob's birth year",
)

store.current_graph().node_by_id("bob").property_value("birth_year")
store.graph_at("v1").node_by_id("bob").property_value("birth_year")
[v.version_id for v in store.versions()]
```

```
current graph bob birth_year: 1976
v1 graph bob birth_year: 1975
versions: ['v1', 'v2']
```

`v1` stays queryable forever, unaffected by the later commit.

## 7. Extracting a neighborhood

```python
from aurum_core.knowledge_graph_engine import extract_neighborhood

sub = extract_neighborhood(graph, "alice", hops=1)
[n.id for n in sub.graph.nodes]
```

```
1-hop neighborhood of alice: ['alice', 'bob']
```

`carol` is two hops from `alice` and correctly excluded.

## 8. Merging two independently-collected graphs with a genuine conflict

```python
from aurum_core.knowledge_graph_engine import merge_graphs

carol_from_source_a = node("carol", name="Carol", birth_year="2000")
carol_from_source_b = build_node(
    id="carol", label="person",
    provenance=build_provenance(
        origin="user_input", created_at=NOW + timedelta(days=2), source_id="census-update",
    ),
    properties=(Property(name="name", value="Carol"), Property(name="birth_year", value="2001")),
)

graph_a = build_graph(nodes=[carol_from_source_a])
graph_b = build_graph(nodes=[carol_from_source_b])
merged = merge_graphs(graph_a, graph_b, merged_at=NOW + timedelta(days=3))

merged_carol = merged.node_by_id("carol")
merged_carol.property_value("birth_year")
merged_carol.provenance.evidence[0].description
merged_carol.provenance.evidence[0].citations[0].source_id
```

```
merged birth_year (later source wins): 2001
conflict evidence: conflict resolved during merge
conflict citation source: genealogy-import
```

The census update (later `created_at`) wins, but the original
genealogy-import value is not lost — it is cited as evidence on the
merged node's own provenance, so the conflict itself stays traceable.

## 9. Recording direct derivation, then tracking dependencies

```python
from aurum_core.knowledge_graph_engine import dependency_closure

grandparent_provenance = build_provenance(
    origin="inference", created_at=NOW, source_id="ancestry-engine",
    derived_from=("alice", "bob", "carol"),
)
grandparent_fact = build_node(
    id="alice-grandparent-of-carol", label="inferred_relationship", provenance=grandparent_provenance,
)
graph_with_inference = graph.with_node(grandparent_fact)

dependency_closure(graph_with_inference, "alice-grandparent-of-carol")
```

```
dependency_closure of inferred node: ('alice', 'bob', 'carol')
```

`dependency_closure` walks `Provenance.derived_from` — a relation
entirely separate from the graph's own `parent_of` edges.

## 10. `propagate_provenance` aggregates upstream trails when re-deriving

```python
from aurum_core.knowledge_graph_engine import propagate_provenance

another_derived_provenance = build_provenance(
    origin="inference", created_at=NOW, source_id="ancestry-engine", derived_from=("carol",),
)
combined_provenance = propagate_provenance(
    (grandparent_provenance, another_derived_provenance),
    origin="inference", source_id="ancestry-engine-v2", created_at=NOW + timedelta(days=1),
)
combined_provenance.derived_from
```

```
combined derived_from (union of both upstream trails): ('alice', 'bob', 'carol')
```

Re-deriving from two already-derived things unions their own upstream
trails rather than fabricating a fresh, disconnected one — nothing
already recorded is lost as derivations chain together.
