# `aurum_core.causal_reasoning`

**Milestone 62 — Causal Reasoning Engine.** Specification: `docs/80`.
Decision record: `docs/adr/adr-0064-causal-reasoning-engine.md`.

## What this module is

A domain-agnostic, deterministic causal inference engine that reasons
over causal structures: dependency reasoning, intervention reasoning,
assumption tracking, consequence propagation, counterfactual
scaffolding, and causal explanation generation.

```
Knowledge Graph Engine -> Symbolic Reasoning -> Causal Reasoning
Engine -> Domain Model Engine -> Hypothesis Generation
```

It explains how changes propagate through systems — "if X were
removed," "if Y were added," "if assumption A changed" — and reports
only the structural consequences: which entities become newly
reachable, newly unreachable, or stay reachable.

## What this module is not

It contains **no finance, economics, medicine, biology, chemistry,
physics, engineering, legal reasoning, machine learning, statistics,
Bayesian inference, probability distributions, optimization, or Monte
Carlo** — `Cause.label`/`Effect.label`/`CausalRelation.mechanism`/
`Assumption.description` are open strings, never a closed ontology. It
performs no Bayesian Networks, no Pearl do-calculus, no structural
equation modelling, no DAG learning, no causal discovery, and no
statistical estimation. Only deterministic causal infrastructure.

## Causal loops are a first-class scenario, not an error

A self-loop (`cause.id == effect.id`) or a longer cycle is structurally
legal and correctly reasoned about — `transitive_causal_closure`
reports a genuine `(x, x)` pair for an entity that is really part of a
cycle, and `explanation.generate_explanation_tree`'s recursive proof
builder prunes a repeated entity on its own current path as a leaf
(reported, never raised, never an infinite loop). Every traversal in
`propagation.py` is an iterative, visited-set-guarded BFS — cycle-safe
by construction, never recursive.

## Core components

| Component | File | Role |
| --- | --- | --- |
| `Cause`, `Effect` | `entities.py` | The two positional roles one entity can play in a `CausalRelation` |
| `Assumption` | `assumptions.py` | A named precondition a `CausalRelation` may declare reliance on |
| `CausalRelation`, `Dependency` | `relations.py` | The one atomic causal edge, and its derived inverse ("depends-on") view |
| `CausalModel` | `model.py` | The immutable collection of entities/relations/assumptions every algorithm operates over |
| `PropagationStep`, `PropagationPath`, `cause_propagation`, `dependency_expansion`, `transitive_causal_closure` | `propagation.py` | The shared cycle-safe BFS primitive, and the algorithms built on it |
| `Influence`, `forward_influence_tracing` | `influence.py` | Every entity reachable from a cause, each with its canonical path |
| `CausalTrace`, `causal_trace_reconstruction`, `backward_cause_tracing` | `trace.py` | Point-to-point reconstruction, and "every originating root cause of this effect" |
| `Intervention`, `apply_intervention` | `interventions.py` | A structural modification actually applied to a `CausalModel` |
| `ImpactAnalysis`, `impact_analysis` | `impact.py` | The full forward consequence of one entity, packaged as a report |
| `Counterfactual`, `CounterfactualScenario`, `counterfactual_evaluation` | `counterfactuals.py` | Deterministic, read-only "what if" reasoning |
| `AssumptionValidationResult`, `DependencyConsistencyResult`, `validate_assumptions`, `validate_dependency_consistency` | `validation.py` | Structural consistency checks — never whether anything is *true* |
| `ExplanationNode`, `ExplanationTree`, `Explanation`, `generate_explanation`, `generate_explanation_tree` | `explanation.py` | The complete, reproducible account of one inference |
| `ReasoningContext` | `context.py` | The scope one reasoning operation runs under — which assumptions are active |
| `ReasoningSession`, `ReasoningSource` | `session.py` | Ties a model, context, and intervention history together; the Protocol a caller depends on for one |
| `CausalStore` | `store.py` | The Protocol a caller depends on for "give me the current `CausalModel`" |
| `ExplanationRenderer` | `renderer.py` | The Protocol for turning an `Explanation` into caller-facing text |
| `CausalEngine` | `engine.py` | The top-level façade — depends only on `ReasoningSource` |
| `derive_entity_id`, `derive_assumption_id`, `derive_relation_id` | `identifiers.py` | Content-address ids for values with no native string id of their own |

## Architecture rules

Pure Python, immutable dataclasses, strict typing, Protocol-first
interfaces, no circular imports, no database, no networking, no
filesystem access, no hidden global state, side-effect-free reasoning.

## Modular by layer

Each capability is a self-contained module; the dependency order is
strictly one-directional. A structural test
(`test_causal_reasoning_boundaries.py`) enforces it.

| Layer | May import from this package |
| --- | --- |
| `entities`, `assumptions`, `context`, `identifiers` | *nothing* |
| `relations` | `entities` |
| `model` | `assumptions`, `entities`, `relations` |
| `propagation` | `model` |
| `influence` | `entities`, `model`, `propagation` |
| `trace` | `model`, `propagation` |
| `interventions` | `entities`, `model`, `relations` |
| `impact` | `influence`, `model` |
| `counterfactuals` | `entities`, `impact`, `interventions`, `model`, `propagation`, `relations` |
| `validation` | `model`, `relations` |
| `explanation` | `assumptions`, `interventions`, `model`, `propagation`, `relations`, `trace` |
| `session` | `context`, `explanation`, `interventions`, `model` |
| `store` | `model` |
| `renderer` | `explanation` |
| `engine` | `counterfactuals`, `explanation`, `impact`, `interventions`, `session`, `trace`, `validation` |

`adapters/` sits outside this ordering entirely — each adapter module
bridges from exactly one upstream package into this package's own
shapes, and is never imported by any core module above.

## Reuse map

| This milestone's component | Source |
| --- | --- |
| `derive_entity_id`/`derive_assumption_id`/`derive_relation_id` | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) |
| `adapters/knowledge_graph_engine.graph_to_causal_model` | `knowledge_graph_engine.Graph`/`Node`/`Edge` (Milestone 61) |
| `adapters/symbolic_reasoning.knowledge_base_to_causal_model` | `symbolic_reasoning.KnowledgeBase`/`Fact`/`Rule` (Milestone 60) |

"No package may become tightly coupled" (the milestone's own words):
this package's own core graph algorithms are independently implemented
rather than reusing `knowledge_graph_engine.traversal`, and both
upstream integrations are confined to one-directional bridges in
`adapters/` — neither `knowledge_graph_engine` nor `symbolic_reasoning`
imports this package back. `aurum_core.domain_models` is deliberately
never imported at all, even though the milestone's own Integration
section names it: the pipeline places Domain Model Engine *downstream*
of Causal Reasoning, so `CausalStore`/`ReasoningSource`/
`ExplanationRenderer` are the stable Protocols a future `domain_models`
milestone depends on instead, avoiding a future cycle.

## Determinism

No randomness, no UUID4, no clock reads, no hidden mutable state, no
nondeterministic ordering, no unbounded recursion — each enforced by
AST-level regression tests. `frozenset`/`dict` iteration is never
relied on for anything user-visible; every entity/relation/assumption
sequence that must be ordered goes through an explicit `*_sort_key`
function instead. Every inference carries a complete `Explanation` —
reasoning trace, supporting assumptions, causal chain, dependency
chain, intervention history, affected entities, and a human-readable
narrative — reproducible from the same `CausalModel` and entity id.

## Persistence

**None.** No schema, table, migration, or role. Every test is pure.
