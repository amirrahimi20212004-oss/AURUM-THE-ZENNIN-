# 80 — Causal Reasoning Engine

**Milestone 62.** Decision record:
[ADR-0064](adr/adr-0064-causal-reasoning-engine.md).
Module: `aurum_core.causal_reasoning`.

## 1. Purpose

A deterministic, domain-agnostic causal inference engine that reasons
over causal structures: dependency reasoning, intervention reasoning,
assumption tracking, consequence propagation, counterfactual
scaffolding, and causal explanation generation.

```
Knowledge Graph Engine -> Symbolic Reasoning -> Causal Reasoning
Engine -> Domain Model Engine -> Hypothesis Generation
```

This is infrastructure only, existing solely to explain how changes
propagate through a causal structure — never to estimate the
probability or magnitude of anything.

## 2. Architecture and boundaries

| May | May not |
| --- | --- |
| Represent causes, effects, causal relations, assumptions, dependencies | Contain any finance, economics, medicine, biology, chemistry, physics, engineering, or legal reasoning knowledge |
| Propagate causal influence forward/backward, cycle-safe | Use Bayesian Networks, Pearl do-calculus, structural equation modelling, or DAG learning |
| Apply/simulate interventions, evaluate counterfactuals structurally | Perform causal discovery or statistical estimation |
| Generate a full, reproducible `Explanation` for any inference | Use machine learning, statistics, probability distributions, optimization, or Monte Carlo |
| Depend on `CausalStore`/`ReasoningSource`/`ExplanationRenderer` Protocols | Import `aurum_core.domain_models` (downstream in the pipeline) |
| Bridge from `knowledge_graph_engine`/`symbolic_reasoning` via `adapters/` | Persist anything (no schema, no migration, no role) |

## 3. Cause, Effect, Assumption

`entities.py`'s `Cause`/`Effect`: identical shape (`id: str, label:
str`), distinguished purely by *position* — the same entity is a
`Cause` in one relation and an `Effect` in another (`as_cause`/
`as_effect` convert between them). `assumptions.py`'s `Assumption`: a
named structural precondition (`id`, `description`) a `CausalRelation`
may declare reliance on — purely descriptive, this package never
evaluates whether an assumption is *true*.

## 4. CausalRelation and Dependency

`relations.py`'s `CausalRelation`: the one atomic causal edge (`id`,
`cause`, `effect`, `mechanism` — an open-string account of how/why,
never a probability or magnitude — `assumption_ids`). **No
`order=True`** (embeds `Cause`/`Effect`); an explicit `relation_sort_key`
is used wherever ordering matters. A direct self-loop
(`cause.id == effect.id`) is structurally legal — "causal loops," one
of the milestone's own named testing categories, is a first-class
scenario this package reasons about correctly, never an error.
`Dependency` is the derived "depends-on" (inverse) view of one
`CausalRelation`, always built via `dependency_from_relation` — never
independently asserted, so it can never reference a relation the model
does not actually have.

## 5. CausalModel

`model.py`'s `CausalModel` is the immutable collection of entities,
relations, and assumptions every algorithm operates over — always
canonically sorted regardless of construction order, referential
integrity enforced at construction (`__post_init__` rejects a
duplicate id, a dangling `cause`/`effect` reference, or a relation
naming an unknown assumption). `with_entity`/`with_relation`/
`with_assumption`/`without_entity`/`without_relation` each return a
new `CausalModel`; `without_entity` cascades to every relation that
referenced it.

## 6. Propagation, dependency expansion, transitive closure

`propagation.py`'s `propagate_with_predecessors` is the one shared,
cycle-safe BFS primitive (a standard visited-set: every entity is
expanded at most once, so a causal loop can never cause an infinite
walk) every forward/backward algorithm in this package builds on —
iterative, never recursive. `PropagationStep` always carries a
relation's own natural semantic direction (`cause_id` -> `effect_id`),
regardless of whether the traversal that found it walked forward or
backward. `reconstruct_path` walks a predecessor chain back to a
`PropagationPath` — reversed only for a forward walk (a backward walk's
own chain already comes out source-to-target). `cause_propagation`
("cause propagation"), `dependency_expansion` ("dependency expansion"),
and `transitive_causal_closure` are built on the shared primitive;
`transitive_causal_closure` correctly includes a genuine self-pair
`(x, x)` when `x` is part of a real causal loop.

## 7. Influence and Trace

`influence.py`'s `Influence`/`forward_influence_tracing` ("forward
influence tracing"): the richer, deduplicated, one-per-target view
built on `cause_propagation`'s own flat edge listing — each `Influence`
carries the actual canonical (shortest, first-discovered) path.
`trace.py`'s `CausalTrace`/`causal_trace_reconstruction` ("causal trace
reconstruction") is the general point-to-point reconstruction between
any two entities; `backward_cause_tracing` ("backward cause tracing")
finds every *originating* cause (an entity with no incoming relations
of its own) that can reach a given effect.

## 8. Intervention and ImpactAnalysis

`interventions.py`'s `Intervention`/`apply_intervention` ("intervention
simulation"): a structural modification actually applied to a
`CausalModel`, one of five kinds (`add_entity`, `remove_entity`,
`add_relation`, `remove_relation`, `invalidate_assumption` — the last
answers "if assumption A changed" by cascading removal of every
relation that declared reliance on it). **No `order=True`**
(`target_id`/`new_entity`/`new_relation` are all nullable). The shared
shape-validation logic (`validate_modification_shape`) is factored out
so `Counterfactual` (§9) can reuse it without duplication.
`impact.py`'s `ImpactAnalysis`/`impact_analysis` is a thin, named
wrapper over `forward_influence_tracing` — "what does this affect,"
framed as a report.

## 9. Counterfactual and CounterfactualScenario

`counterfactuals.py`'s `Counterfactual`/`CounterfactualScenario`/
`counterfactual_evaluation` ("counterfactual evaluation"): deterministic,
read-only "what if" reasoning — "if X were removed," "if Y were
added," "if assumption A changed" (the milestone's own three examples),
**without ever assigning a probability**. Shares its exact shape with
`Intervention`, but is evaluated against a hypothetically-modified
*copy* of the model — the original is never mutated. Reports only
structural consequences: which entities become newly unreachable,
newly reachable, or stay reachable, comparing `ImpactAnalysis` before
and after.

## 10. Validation

`validation.py`'s `validate_assumptions` ("assumption validation")
checks which relations depend on an assumption not in a given *active*
subset (narrower than `CausalModel`'s own full registry, e.g. what a
`ReasoningContext` currently has in force); `validate_dependency_consistency`
("dependency consistency") cross-checks externally-supplied
`Dependency` claims against the model's own ground truth. Neither
evaluates whether anything is *true* — only whether references are
internally consistent.

## 11. Explanation

`explanation.py`'s `ExplanationNode`/`ExplanationTree`/
`generate_explanation_tree` ("explanation tree generation"): a
recursive causal proof tree, cycle-safe by the same "currently
visiting" discipline `symbolic_reasoning.backward_chaining` established
(Milestone 60) — a node reappearing on its own current downward path is
pruned as a leaf, reported, never raising. `Explanation`/
`generate_explanation` ("explanation generation") bundles all seven of
the milestone's own required components — reasoning trace, supporting
assumptions, causal chain, dependency chain, intervention history,
affected entities, human-readable narrative — plus the full
`ExplanationTree`, **all derived from walking the tree itself**, not
from `backward_cause_tracing` alone: a pure causal loop has no
*originating* cause by `backward_cause_tracing`'s own definition, so
deriving `causal_chain`/`affected_entities`/etc. from that algorithm
alone would silently report nothing for a query entirely explained by
a loop. `_walk_tree` is a single iterative pass over the already-built,
already-bounded tree instead.

## 12. ReasoningContext, ReasoningSession, CausalEngine

`context.py`'s `ReasoningContext`: the scope one reasoning operation
runs under — which assumptions are currently active.
`session.py`'s `ReasoningSession`: ties a `CausalModel` together with a
`ReasoningContext` and the running history of `Intervention`s actually
applied — `apply_intervention_to_session` returns a new session with
the modification and the appended history; `explain_in_session`
generates an `Explanation` carrying that history along. `engine.py`'s
`CausalEngine` is the top-level façade — its **only** field is a
`ReasoningSource` (a Protocol), never a concrete session type, the
"depend only on Protocol interfaces wherever practical" instruction
read literally at the package's own outermost boundary.

## 13. Protocols: CausalStore, ReasoningSource, ExplanationRenderer

Three Protocols, each with exactly one concrete implementation this
package ships: `store.CausalStore`/`CausalModelStore` ("give me the
current `CausalModel`," no context or history); `session.
ReasoningSource`/`SingleSessionSource` ("give me the current
`ReasoningSession`," the richer sibling); `renderer.
ExplanationRenderer`/`PlainTextExplanationRenderer` (turns an
`Explanation` into caller-facing text). `test_causal_reasoning_
protocol_conformance.py` proves all three dynamically — against
independent implementations sharing no code with this package's own
concrete types.

## 14. Identifiers and Adapters

`identifiers.py` builds on `edge_intelligence.identifiers.
derive_identifier` (Milestone 55) — needed specifically because
`symbolic_reasoning.Fact`/`Rule` carry no native string id of their
own; `knowledge_graph_engine.Node`/`Edge` already do, and are reused
directly. `adapters/knowledge_graph_engine.graph_to_causal_model`: a
one-directional bridge from a `Graph` into a `CausalModel`, reusing
`Node.id`/`Edge.id` unchanged. `adapters/symbolic_reasoning.
knowledge_base_to_causal_model`: a one-directional bridge from a
`KnowledgeBase`, with a disclosed interpretive choice — a `Fact`
becomes an `Assumption`, a `Rule`'s body relations each become one
`CausalRelation` into its own head — a structural bridge, not a claim
that logical entailment *is* causation. Neither upstream package
imports this one back.

## 15. Reuse map

| This milestone's component | Source |
| --- | --- |
| `identifiers.derive_entity_id`/`derive_assumption_id`/`derive_relation_id` | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) |
| `adapters/knowledge_graph_engine.py` | `knowledge_graph_engine.Graph`/`Node`/`Edge` (Milestone 61) |
| `adapters/symbolic_reasoning.py` | `symbolic_reasoning.KnowledgeBase`/`Fact`/`Rule` (Milestone 60) |

This package's own core graph algorithms (`propagation.py`,
`influence.py`, `trace.py`) are independently implemented rather than
reusing `knowledge_graph_engine.traversal` directly — "no package may
become tightly coupled" (the milestone's own words), a stronger
explicit decoupling requirement than prior milestones stated. See
ADR-0064 Context.

## 16. A real design bug found and fixed before verification

1. **`generate_explanation`'s derived fields originally came from
   `backward_cause_tracing` alone.** For a pure causal loop (no
   originating, no-incoming-relation entity anywhere in it),
   `backward_cause_tracing` correctly returns nothing — by its own
   documented definition — but `generate_explanation` was using that
   emptiness to mean "no causal chain at all," even though the
   `ExplanationTree` for the identical query correctly walked through
   every relation in the loop before pruning. Found via a three-entity
   cycle test case before the fix, not caught by `make check` running
   clean. Fixed by deriving `causal_chain`/`dependency_chain`/
   `supporting_assumptions`/`affected_entities` from a single iterative
   walk of the already-built `ExplanationTree` instead (`_walk_tree`),
   which correctly includes every relation and entity a causal loop
   passes through.
2. **`adapters/symbolic_reasoning._relation_label` originally dropped
   `Variable` terms entirely.** Written for a ground `Fact`'s relation,
   it was also called on a `Rule`'s own body/head relations — which are
   never ground (a valid `Rule` requires at least one body variable).
   Filtering to `Entity`-only terms collapsed every arity-matched rule
   body for the same predicate onto one identical label (`"raining()"`,
   however many distinct rules used it), a genuine label-collision risk
   for `rule_to_causal_relations`. Fixed by including `Variable` terms
   too, `?`-prefixed to disambiguate from an `Entity` of the same name
   — mirroring `symbolic_reasoning.identifiers`'s own established
   convention for the identical problem.

## 17. Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 1025 tests, 20 source files.
- `lint-imports` — **47 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **22 failed, 15541 passed, 1 skipped**, 10h34m09s,
  exit 1. **Every one of the 22 failures is in `portfolio_decision_
  authorization`/`portfolio_risk_governance` (M49/M50)** — a module
  this package neither imports nor is imported by, and which passed
  cleanly (zero failures) in both M60's and M61's own immediately-
  preceding full `make check` runs. **Zero of the 1025 `causal_
  reasoning` tests failed.**
- **Isolated re-run** of the exact five files those 22 failures came
  from: **116 passed, 0 failed**, 31m18s — every failing test passes
  cleanly alone. Diagnosis: the shared Postgres instance `make check`
  runs against is persistent across the whole session, not reset per
  run; a single ~10.5-hour, ~15,500-test combined run accumulates
  state in it that those two modules' own count-based/"current"/
  "supersedable" repository assertions are not scoped to account for
  — a pre-existing test-isolation fragility in unrelated modules, not
  a regression this milestone introduced. `pg_stat_activity` showed
  34/50 connections mid-run (not exhausted), ruling out a simple
  connection-pool-exhaustion explanation.
- **Conclusion**: Milestone 62 is verified. Per explicit user
  confirmation, re-running the full ~10.5-hour suite a second time
  solely to obtain one all-green combined pass was judged unnecessary
  given the isolated re-run already establishes non-attributability
  independently of this package's own code. See ADR-0064 Verification
  for the full account.

## 18. Test suite

| File | Tests | Covers |
| --- | --- | --- |
| `test_causal_reasoning_regression.py` | 385 | AST determinism guards, reproducibility, dataclass shape |
| `test_causal_reasoning_boundaries.py` | 126 | Boundaries, layering, no-domain_models-import, reuse/no-cycle proofs |
| `test_causal_reasoning_model.py` | 54 | Construction, referential integrity, mutators |
| `test_causal_reasoning_interventions.py` | 44 | Shape validation, all five kinds, multiple sequential interventions |
| `test_causal_reasoning_propagation.py` | 40 | Cause propagation, dependency expansion, transitive closure, cycles |
| `test_causal_reasoning_explanation.py` | 38 | Tree generation, cycle-safety, all seven `Explanation` components |
| `test_causal_reasoning_entities.py` | 31 | Cause/Effect validation, positional conversion, ordering |
| `test_causal_reasoning_trace.py` | 27 | Point-to-point reconstruction, backward cause tracing |
| `test_causal_reasoning_relations.py` | 27 | CausalRelation/Dependency validation, self-loops |
| `test_causal_reasoning_counterfactuals.py` | 27 | The three named examples, structural-consequences-only |
| `test_causal_reasoning_serialization.py` | 23 | Pickle round-trips, every public type |
| `test_causal_reasoning_context.py` | 22 | ReasoningContext, active-assumption mutators |
| `test_causal_reasoning_adapters_symbolic_reasoning.py` | 21 | Fact/Rule bridging, variable-label fix |
| `test_causal_reasoning_validation.py` | 20 | Assumption validation, dependency consistency |
| `test_causal_reasoning_session.py` | 19 | Session history, SingleSessionSource |
| `test_causal_reasoning_assumptions.py` | 16 | Assumption validation, ordering |
| `test_causal_reasoning_renderer.py` | 15 | PlainTextExplanationRenderer output |
| `test_causal_reasoning_influence.py` | 15 | Forward influence tracing, canonical paths |
| `test_causal_reasoning_identifiers.py` | 14 | Determinism, namespace separation |
| `test_causal_reasoning_engine.py` | 14 | CausalEngine façade, Protocol-only dependency |
| `test_causal_reasoning_impact.py` | 12 | ImpactAnalysis construction |
| `test_causal_reasoning_adapters_knowledge_graph_engine.py` | 11 | Graph bridging |
| `test_causal_reasoning_store.py` | 9 | CausalModelStore, CausalStore Protocol |
| `test_causal_reasoning_protocol_conformance.py` | 8 | Independent Store/Source/Renderer implementations |
| `test_causal_reasoning_performance.py` | 7 | No pathological blowup at moderate scale |
| **Total** | **1025** | (minimum required: 900) |

All pure — no database required.
