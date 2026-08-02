# `aurum_core.symbolic_reasoning`

**Milestone 60 — Symbolic Reasoning Engine.** Specification: `docs/78`.
Decision record: `docs/adr/adr-0062-symbolic-reasoning-engine.md`.

## What this module is

A domain-agnostic, deterministic symbolic inference engine over
arbitrary facts, predicates, relationships, and logical rules.

```
Research Intelligence -> Knowledge Extraction -> Knowledge Graph ->
Symbolic Reasoning Engine -> Hypothesis Generation -> Planning ->
Decision Systems
```

Downstream milestones (Knowledge Extraction Intelligence, Domain
Models, Causal Knowledge Graphs, Research Intelligence, Hypothesis
Generation, Autonomous Scientists) supply their own facts, predicates,
and rules; this package supplies only the reasoning that turns them
into conclusions, deterministically and with a complete proof.

## What this module is not

It contains **no financial, scientific, mathematical, economic,
biological, legal, or machine-learning knowledge** — `Entity.name` and
`Predicate.name` are open strings, never a closed vocabulary. It
performs no randomness, no probabilistic or Bayesian inference, no
neural-network computation, no optimisation, no SAT/SMT solving, no
external theorem proving, no LLM integration, and no search beyond
explicit rule traversal.

## Deliberately Datalog-shaped, not full Prolog

Terms are atomic (`terms.py`) — no function symbols, no nested terms.
This is a disclosed scope decision, not an oversight: it keeps the
entity universe finite, which makes forward chaining's termination
**structural**, not merely empirical (see `forward_chaining.py`'s own
module docstring for the argument). Backward chaining can still
recurse into an equivalent goal indefinitely (a self-referential rule,
or a data cycle), so it carries its own explicit cycle guard: a
repeated *resolved* goal on the current proof stack prunes that branch
rather than raising (`backward_chaining.py`).

## Core components

| Component | File | Role |
| --- | --- | --- |
| `Entity`, `Variable`, `Predicate`, `Term` | `terms.py` | The atomic vocabulary — a ground constant, an unbound placeholder, a named fixed-arity schema |
| `Relation`, `Fact` | `relations.py` | A predicate applied to terms; `Fact` is the fully-ground special case |
| `Binding`, `unify`, `resolve` | `bindings.py` | An immutable substitution and the one unification algorithm this engine has |
| `Rule` | `rules.py` | A Horn-clause inference step (`head :- body`); pure data, safety-validated at construction |
| `KnowledgeBase`, `KnowledgeSource` | `knowledge_base.py` | The immutable fact/rule store, and the Protocol reasoning algorithms depend on instead |
| `Match`, `match_all`, `match_body` | `matching.py` | Pattern matching a relation against facts, singly and conjunctively |
| `Explanation`, `InferenceResult` | `explanation.py` | The proof-tree node every inference produces, and the bundle of facts + proofs one run establishes |
| `RuleEngine` | `rule_engine.py` | Evaluates one rule at a time against a fact snapshot |
| `run_forward_chaining` | `forward_chaining.py` | The naive fixed-point algorithm — every rule, canonical order, until a pass adds nothing |
| `run_backward_chaining` | `backward_chaining.py` | SLD-resolution-style proof search, with cycle-guarded recursion |
| `Query` | `queries.py` | A goal relation to prove, answered by backward chaining |
| `InferenceEngine` | `inference_engine.py` | The top-level entry point: `infer` (forward) and `query` (backward) |
| `derive_fact_id`, `derive_rule_id` | `identifiers.py` | Optional, human-loggable content-address labels |

## Architecture rules

Pure Python, immutable dataclasses, strict typing, Protocol-first
interfaces, no circular imports, no database, no networking, no
filesystem access, no hidden global state, side-effect-free reasoning.

## Modular by layer

Each capability is a self-contained module; the dependency order is
strictly one-directional. A structural test
(`test_symbolic_reasoning_boundaries.py`) enforces it.

| Layer | May import from this package |
| --- | --- |
| `terms` | *nothing* |
| `relations` | `terms` |
| `bindings` | `terms` |
| `rules` | `relations`, `terms` |
| `knowledge_base` | `relations`, `rules` |
| `matching` | `bindings`, `relations` |
| `explanation` | `relations`, `rules` |
| `rule_engine` | `bindings`, `explanation`, `matching`, `relations`, `rules` |
| `forward_chaining` | `explanation`, `knowledge_base`, `relations`, `rule_engine` |
| `backward_chaining` | `bindings`, `explanation`, `knowledge_base`, `matching`, `relations`, `rules`, `terms` |
| `queries` | `relations` |
| `inference_engine` | `backward_chaining`, `explanation`, `forward_chaining`, `knowledge_base`, `queries`, `relations` |
| `identifiers` | `relations`, `rules`, `terms` |

## Reuse map

| This milestone's component | Source |
| --- | --- |
| `derive_fact_id`/`derive_rule_id` | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) |

Not structurally required, unlike Milestones 55-59's own registries —
a frozen `Fact`/`Rule` already has natural content-based equality and
hashing from its own fields. This is otherwise a from-scratch build,
the same "opposite of reuse" emphasis Milestone 59 established for a
similarly foundational, generic milestone: almost nothing existed to
reuse for a symbolic-logic substrate.

## Determinism

No randomness, no UUID4, no clock reads, no hidden mutable state, no
nondeterministic ordering — each enforced by AST-level regression
tests. `frozenset`/`dict` iteration is never relied on for anything
user-visible (Python salts string hashing per process by default);
every `Fact`/`Relation`/`Rule` sequence that must be ordered goes
through an explicit `*_sort_key` function instead. Every derived fact
carries a complete `Explanation` proof tree — nothing is inferred
without traceability.

## Persistence

**None.** No schema, table, migration, or role. Every test is pure.
