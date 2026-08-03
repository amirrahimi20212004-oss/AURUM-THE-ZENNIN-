# Developer Guide — `aurum_core.causal_reasoning`

A task-oriented companion to `README.md` and `docs/80`. `README.md`
explains what the package *is*; this explains how to actually build
something with it.

## 1. The vocabulary, in one paragraph

A `Cause` names one entity in the "cause" position of a relation; an
`Effect` names the same *kind* of entity in the "effect" position —
the distinction is positional, not conceptual (`as_effect`/`as_cause`
convert between them). A `CausalRelation` connects one `Cause` to one
`Effect` via a `mechanism` (an open-string account of *how*, never a
probability). An `Assumption` is a named precondition a relation may
declare reliance on. A `CausalModel` is the immutable collection of
entities, relations, and assumptions every algorithm operates over.

## 2. Building a causal model

```python
from aurum_core.causal_reasoning import Cause, build_causal_model, build_causal_relation
from aurum_core.causal_reasoning.entities import as_effect

rain = Cause(id="rain", label="Rain")
wet_ground = Cause(id="wet_ground", label="Wet Ground")
flooding = Cause(id="flooding", label="Flooding")

rain_causes_wet = build_causal_relation(
    id="r1", cause=rain, effect=as_effect(wet_ground), mechanism="water saturates the soil"
)
wet_causes_flood = build_causal_relation(
    id="r2", cause=wet_ground, effect=as_effect(flooding), mechanism="saturated soil cannot absorb more water"
)

model = build_causal_model(
    entities=(rain, wet_ground, flooding),
    relations=(rain_causes_wet, wet_causes_flood),
)
```

`build_causal_model` canonically sorts everything and validates
referential integrity in one step — a relation naming an unknown
entity or assumption raises `InvalidCausalModelError` immediately, not
later when some algorithm tries to walk it.

## 3. Propagation, influence, trace

```python
from aurum_core.causal_reasoning import cause_propagation, forward_influence_tracing, impact_analysis

cause_propagation(model, "rain")          # every edge reachable forward from "rain"
forward_influence_tracing(model, "rain")  # one Influence per downstream target, each with its path
impact_analysis(model, "rain")            # the same, packaged as an ImpactAnalysis report
```

`cause_propagation` is the low-level flat edge listing (it can list the
same target more than once, once per converging edge); `forward_
influence_tracing` is the deduplicated, one-per-target view built on
top of it. Prefer `forward_influence_tracing`/`impact_analysis` unless
you specifically need every edge examined.

```python
from aurum_core.causal_reasoning import causal_trace_reconstruction, backward_cause_tracing

causal_trace_reconstruction(model, "rain", "flooding")  # one path, or None if unreachable
backward_cause_tracing(model, "flooding")                # every *originating* root cause
```

## 4. Interventions

An `Intervention` is a structural modification actually applied to a
model — five kinds: `add_entity`, `remove_entity`, `add_relation`,
`remove_relation`, `invalidate_assumption`.

```python
from aurum_core.causal_reasoning import apply_intervention, build_intervention

remove_the_edge = build_intervention(
    id="i1", kind="remove_relation", description="what if rain no longer caused wet ground?",
    target_id="r1",
)
new_model = apply_intervention(model, remove_the_edge)
assert model.has_relation("r1")       # model itself is untouched
assert not new_model.has_relation("r1")
```

`invalidate_assumption` answers "if assumption A changed": it cascades
to remove every relation that declared reliance on the named
assumption, since the relation's own precondition no longer holds.

## 5. Counterfactuals

A `Counterfactual` shares its exact shape with `Intervention`, but is
evaluated read-only against a hypothetical copy of the model — the
original is never mutated, and the result reports only structural
consequences, never a probability or magnitude.

```python
from aurum_core.causal_reasoning import build_counterfactual, counterfactual_evaluation

what_if = build_counterfactual(
    id="cf1", kind="remove_relation", description="if rain no longer caused wet ground",
    target_id="r1",
)
scenario = counterfactual_evaluation(model, what_if, observe_from_id="rain")

scenario.newly_unreachable_ids  # -> ("flooding", "wet_ground")
scenario.still_reachable_ids    # -> ()
scenario.newly_reachable_ids    # -> ()
```

## 6. Explanations

Every inference this package produces can be explained fully and
reproducibly:

```python
from aurum_core.causal_reasoning import generate_explanation

explanation = generate_explanation(model, "flooding")

explanation.reasoning_trace         # step-by-step human-readable lines
explanation.supporting_assumptions  # every Assumption any relation in the chain declares
explanation.causal_chain            # every CausalRelation involved, canonically ordered
explanation.dependency_chain        # the same, as the "depends-on" inverse view
explanation.affected_entities       # every entity id involved, sorted
explanation.narrative               # one human-readable paragraph
explanation.tree                    # the full recursive proof structure
```

`explanation.tree` is cycle-safe: a causal loop is walked as far as it
can be before a repeated entity on the current path is pruned as a
leaf — reported, never raised, never an infinite walk. Every field
above (including `causal_chain`) is derived from that same tree, so a
query entirely explained by a loop still gets a populated, consistent
`Explanation` — not an empty one.

```python
from aurum_core.causal_reasoning import build_plain_text_renderer

print(build_plain_text_renderer().render(explanation))
```

## 7. Sessions and the CausalEngine façade

A `ReasoningSession` ties a model, a `ReasoningContext` (which
assumptions are currently active), and the running intervention
history together. `CausalEngine` is the outermost façade — its only
field is a `ReasoningSource` Protocol, never a concrete session type:

```python
from aurum_core.causal_reasoning import (
    build_causal_engine, build_reasoning_context, build_reasoning_session,
    build_single_session_source,
)

context = build_reasoning_context(id="ctx-1", description="default")
session = build_reasoning_session(id="s1", model=model, context=context)
engine = build_causal_engine(build_single_session_source(session))

engine.explain("flooding")
new_session = engine.apply(remove_the_edge)   # returns a NEW session -- engine itself holds no state
```

`engine.apply`/`engine.evaluate_counterfactual` never mutate
`engine.source`'s own current session — threading an updated session
forward (e.g. via `SingleSessionSource.with_session`) is the caller's
own responsibility, the same immutable, copy-on-write discipline every
mutator in this package follows.

## 8. Common pitfalls

**A self-loop or longer causal loop is legal, not an error.** `cause.id
== effect.id` is a structurally valid `CausalRelation`; `transitive_
causal_closure` correctly reports a genuine self-pair `(x, x)` when
`x` is part of a real loop. If you need to detect and reject loops at
the modelling level, do that explicitly — this package reasons about
them correctly rather than refusing to represent them.

**`Intervention`/`Counterfactual` never carry `order=True`.**
`target_id`/`new_entity`/`new_relation` are all nullable, and `None <
"x"` raises `TypeError` in Python. Sort a sequence of either via
`intervention_sort_key`/`counterfactual_sort_key` (by `id`), never a
bare `sorted()`.

**`backward_cause_tracing` can return nothing even when a query entity
is clearly caused by something.** It only reports *originating* causes
(no incoming relations of their own) — a query entirely explained by a
pure causal loop has none. Use `generate_explanation`'s own
`causal_chain`/`tree` if you need the loop's own relations, not
`backward_cause_tracing` directly.

**`apply_intervention`/`counterfactual_evaluation` never mutate their
`model` argument.** Every mutator in this package returns a *new*
value. If you need the modification to persist across calls, capture
the returned value (or, in a session, use `apply_intervention_to_
session`).

## 9. Bridging from upstream packages

`adapters/knowledge_graph_engine.graph_to_causal_model` converts a
`knowledge_graph_engine.Graph` directly:

```python
from aurum_core.causal_reasoning.adapters import graph_to_causal_model

model = graph_to_causal_model(some_graph)
```

`adapters/symbolic_reasoning.knowledge_base_to_causal_model` converts a
`symbolic_reasoning.KnowledgeBase` — every `Fact` becomes an
`Assumption`, every `Rule`'s body relations become `CausalRelation`s
into its own head:

```python
from aurum_core.causal_reasoning.adapters import knowledge_base_to_causal_model

model = knowledge_base_to_causal_model(some_knowledge_base)
```

Neither adapter links a rule-derived relation to a fact-derived
assumption automatically — that would require matching two
independently-rendered labels, exactly the kind of fuzzy inference this
platform's Determinism discipline forbids. Wire that link explicitly,
via `build_causal_relation(..., assumption_ids=(...))`, if you need it.

## 10. Extending with a new storage backend

Nothing in `engine.py` depends on the concrete `SingleSessionSource`
type — only on the `ReasoningSource` Protocol (`current_session()`).
Any object with that one method works:

```python
from aurum_core.causal_reasoning import CausalEngine, ReasoningSession, build_causal_engine

class MyStorageBackend:
    def current_session(self) -> ReasoningSession: ...

build_causal_engine(MyStorageBackend())   # works -- no SingleSessionSource involved
```

`CausalStore`/`ExplanationRenderer` work the same way — see
`test_causal_reasoning_protocol_conformance.py` for worked examples
against independent implementations. See `CAUSAL_EXAMPLES.md` for full
worked examples.
