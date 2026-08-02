# 78 — Symbolic Reasoning Engine

**Milestone 60.** Decision record:
[ADR-0062](adr/adr-0062-symbolic-reasoning-engine.md).
Module: `aurum_core.symbolic_reasoning`.

## 1. Purpose

A completely domain-agnostic symbolic inference engine capable of
deterministic reasoning over arbitrary facts, predicates,
relationships, and logical rules.

```
Research Intelligence -> Knowledge Extraction -> Knowledge Graph ->
Symbolic Reasoning Engine -> Hypothesis Generation -> Planning ->
Decision Systems
```

This is infrastructure only. It contains no financial, scientific,
mathematical, economic, biological, legal, or machine-learning
knowledge — later milestones (Knowledge Extraction Intelligence,
Domain Models, Causal Knowledge Graphs, Research Intelligence,
Hypothesis Generation, Autonomous Scientists) supply their own facts,
predicates, and rules; this package supplies only the reasoning that
turns them into conclusions.

## 2. Architecture and boundaries

| May | May not |
| --- | --- |
| Represent entities, predicates, relations, ground facts, rules | Contain any financial, scientific, mathematical, economic, biological, legal, or ML knowledge |
| Forward-chain a knowledge base to a fixed point | Use randomness, probabilistic or Bayesian inference |
| Backward-chain to prove a specific (possibly variable-containing) goal | Perform neural-network computation |
| Unify terms, bind variables, match patterns | Optimise, search beyond explicit rule traversal |
| Produce a complete proof tree for every derived fact | Invoke a SAT/SMT solver or external theorem prover |
| Depend on the `KnowledgeSource` Protocol | Integrate an LLM |
| — | Persist anything (no schema, no migration, no role) |

## 3. Scope: infrastructure only

The instruction explicitly excludes randomness, probabilistic/Bayesian
inference, neural networks, optimisation, SAT/SMT solving, external
theorem provers, LLM integration, and any search beyond explicit rule
traversal. This module ships zero concrete predicates, rules, or
domain vocabulary of its own — every test supplies its own toy facts
and rules (family trees, syllogisms, small graphs).

## 4. Terms: Entity, Variable, Predicate

`terms.py`'s atomic vocabulary. `Entity` is a ground constant
(`name: str`); `Variable` is an unbound placeholder; `Term = Entity |
Variable`. `Predicate` is a named, fixed-arity relation schema
(`name`, `arity`). All three are frozen, keyword-only, `order=True`
dataclasses with open-string names — never a closed vocabulary.
**Deliberately atomic, never compound** — no function symbols, no
nested terms (ADR-0062 Context) — this is what makes forward
chaining's termination structural rather than empirical.
`is_ground(term)` distinguishes an `Entity` from a `Variable`.
`term_sort_key(term)` is a canonical, always-comparable sort key —
**required**, not a convenience: `Entity`/`Variable` are two distinct
dataclasses, so Python's own `<` between them raises `TypeError`
(ADR-0062 Context).

## 5. Relation and Fact

`relations.py`'s `Relation` is a `Predicate` applied to a
`tuple[Term, ...]` matching its arity. `Fact` is the fully-ground
special case (every term an `Entity`) — what a `KnowledgeBase`
actually stores and what forward chaining derives. **Neither has
`order=True`** — deliberately removed, the real bug ADR-0062 Context
documents; `relation_sort_key`/`fact_sort_key` are the canonical,
always-comparable replacements every downstream module uses instead.
`relation_variables(relation)` returns every distinct `Variable` a
relation mentions, in first-occurrence order — used by `Rule`'s own
safety validation.

## 6. Binding and unification

`bindings.py`'s `Binding` is an immutable substitution
(`Variable -> Term` — not `Variable -> Entity`; matching a goal
against a rule's head can bind one variable to another, both still
unresolved). `resolve(binding, term)` chases a binding chain to a
ground `Entity` or an unbound `Variable`. `unify(term1, term2,
binding)` is the one unification algorithm this engine has: resolves
both terms, then binds an unresolved variable, or succeeds/fails on
two grounds by equality — no occurs-check needed, since this engine
has no compound terms for a variable to occur *within*.
`ground_entity(term, binding)` requires a fully-resolved `Entity`,
raising `UnboundVariableError` otherwise.

## 7. Rule

`rules.py`'s `Rule` is a Horn clause: `head: Relation`, `body:
tuple[Relation, ...]` (non-empty — "a rule with no body is a Fact, not
a Rule"). Pure data, no embedded callable (unlike Milestone 59's
`Equation.evaluator`) — "Rules are pure functions" describes how a
`Rule` is *evaluated*, not its own shape. **Safety-validated at
construction**: every `Variable` the head mentions must appear in at
least one body relation, or `InvalidRuleError` — otherwise forward
chaining could "invent" an unbound entity, breaking the finite-universe
termination guarantee. `rule_sort_key(rule)` is the rule's own `name`
— the canonical firing order, independent of declaration order.

## 8. KnowledgeBase and KnowledgeSource

`knowledge_base.py`'s `KnowledgeSource` `Protocol`
(`facts() -> frozenset[Fact]`, `rules() -> tuple[Rule, ...]`) is what
every reasoning algorithm depends on — "concrete storage must remain
replaceable" (ADR-0062 Context). `KnowledgeBase` is the one concrete
implementation: immutable, frozen; `with_fact`/`with_facts`/`with_rule`
each return a *new* `KnowledgeBase`, `self` untouched. Facts collapse
automatically on duplicate insertion (`frozenset` membership).
`build_knowledge_base` rejects duplicate rule names and sorts rules
into canonical order at construction, so two knowledge bases built
from the same rule set in different declaration orders compare equal.

## 9. Matching

`matching.py`'s `match_relation`/`match_fact`/`match_all` unify one
pattern relation against a fact or a fact collection, returning
`Binding`s or `Match`es (`pattern`, `fact`, `binding`).
`match_body(body, facts, binding)` is the conjunctive-join
counterpart — every complete way to satisfy a whole rule body against
a fact set, as nested canonical loops (first relation's `match_all`
outer, each subsequent relation's inner, threading the accumulated
binding). **Never iterates a `frozenset` directly** — every function
sorts via `fact_sort_key` first (ADR-0062 Context).

## 10. Explanation and InferenceResult

`explanation.py`'s `Explanation` is one proof-tree node: a **leaf**
(`rule=None`, no premises) is an originating fact, asserted directly;
an **internal node** (`rule` set) is a derived fact, `premises` the
`Explanation` of every fact that satisfied the rule's body, in body
order — recursively, itself a leaf or an internal node.
`originating_facts()`/`rules_fired()`/`intermediate_conclusions()`
walk the tree and return, in canonical order, the four elements the
instruction names: originating facts, rules fired, intermediate
conclusions, and (`self.fact`) the final conclusion.
`InferenceResult` bundles every fact one inference run establishes
with its own `Explanation` — the return type of both `infer` and
`query`.

## 11. RuleEngine

`rule_engine.py`'s `RuleEngine.apply(rule, facts, explanations)`
evaluates **one** rule against **one** fact snapshot: every way its
body is currently satisfied, and the `(Fact, Explanation)` each
grounding derives, in canonical grounding order. Stateless — carries
no fields, exists as a type because the instruction names it as one.
Distinct from `forward_chaining.py`, which drives *all* rules to a
fixed point; `RuleEngine` never iterates to convergence itself, which
is what makes "rule evaluation" independently testable from "forward
chaining."

## 12. Forward chaining

`forward_chaining.py`'s `run_forward_chaining(kb)` is the naive
fixed-point algorithm: every pass, every rule (canonical order) is
applied against the *previous* pass's fact snapshot; whatever comes
out new is added; repeat until a full pass adds nothing.
**Deliberately naive, not semi-naive** — simplicity over an extra
constant factor of performance. **Termination is structural**: no
compound terms means no inference step can invent a new `Entity`, so
the fact set is strictly growing and upper-bounded by a finite
universe — a defensive `_MAX_ITERATIONS` backstops this, never
substitutes for it (ADR-0062 Context). Within one pass, the first rule
(canonical order) to derive a previously-unknown fact owns its
`Explanation`; every later re-derivation of the same fact this run is
ignored.

## 13. Backward chaining

`backward_chaining.py`'s `run_backward_chaining(kb, goal)` is
SLD-resolution-style proof search: to prove a goal, either match it
directly against a known fact, or find a rule whose (freshly
variable-renamed) head unifies with it and prove the whole body,
recursively. **Cyclic rule protection prunes a branch, never raises**
— a repeated *resolved* goal on the current proof stack fails that
derivation without an exception, since a different, non-cyclic proof
may still succeed (ADR-0062 Context). Rule variables are renamed apart
on every instantiation via an explicit, threaded `int` counter — never
a hidden global — keeping the whole search exactly reproducible
(ADR-0062 Context). A defensive `_MAX_DEPTH` backstops non-termination
that would otherwise only be structurally guaranteed for forward
chaining, not backward.

## 14. Query and InferenceEngine

`queries.py`'s `Query` wraps a single goal `Relation`, which may be
fully ground (a yes/no question) or contain `Variable`s (an
enumeration question) — both answered the same way, by backward
chaining. `inference_engine.py`'s `InferenceEngine` is the top-level
entry point: `infer(kb)` forward-chains to a fixed point;
`query(kb, query)` backward-chains to answer one goal; both return an
`InferenceResult`, so a caller never needs to know which chaining
direction actually answered its question. `query` does not require
`infer` to have run first, and does not compute any fact the goal
never needed.

## 15. Identifiers

`identifiers.py`'s `derive_fact_id`/`derive_rule_id` build on
`edge_intelligence.identifiers.derive_identifier` (Milestone 55) —
optional, human-loggable content-address labels. **Not structurally
required**, unlike Milestones 55-59's own registries: a frozen
`Fact`/`Rule` already has natural content-based equality and hashing
from its own fields.

## 16. Reuse map

| This milestone's component | Source |
| --- | --- |
| `derive_fact_id`/`derive_rule_id` | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) |

Almost nothing else is reuse — the same "opposite of M56-M58's own
emphasis" shape Milestone 59 established, since this milestone's own
scope is a from-scratch symbolic-logic substrate with no pre-existing
platform vocabulary to draw on (ADR-0062 Context).

## 17. Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 760 tests, 14 source files.
- `lint-imports` — **45 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **13585 passed, 1 skipped**, 7h07m46s, exit 0.
  Reconciles exactly against Milestone 59's own confirmed-clean baseline:
  12825 (M59 platform total) + 760 (this milestone's own new tests) =
  13585.

## 18. A real design bug found and fixed before verification

1. **`Relation`/`Fact` originally had `order=True`.** `Relation.terms`
   is a `tuple[Term, ...]`, `Term = Entity | Variable` — two distinct
   dataclasses whose generated `<` only compares same-type pairs, so
   sorting a mixed-groundness sequence of relations would have raised
   `TypeError` the instant two relations differed in whether a given
   term position held an `Entity` or a `Variable`. Found by re-reading
   `terms.py` and `relations.py` side by side before any test was
   written. Fixed by adding `terms.term_sort_key` and removing
   `order=True` from `Relation`/`Fact`, replaced by explicit
   `relation_sort_key`/`fact_sort_key` functions.

## 19. Test suite

| File | Tests | Covers |
| --- | --- | --- |
| `test_symbolic_reasoning_regression.py` | 242 | AST determinism guards, reproducibility, dataclass shape |
| `test_symbolic_reasoning_boundaries.py` | 95 | Boundaries, layering, reuse/no-cycle proofs |
| `test_symbolic_reasoning_terms.py` | 72 | Entity/Variable/Predicate validation, ordering, hashing |
| `test_symbolic_reasoning_relations.py` | 44 | Relation/Fact arity, ground-ness, sort keys |
| `test_symbolic_reasoning_bindings.py` | 42 | Resolve, unify, ground_entity |
| `test_symbolic_reasoning_explanation.py` | 36 | Proof-tree walks, InferenceResult |
| `test_symbolic_reasoning_knowledge_base.py` | 32 | Immutability, duplicate facts/rules, Protocol conformance |
| `test_symbolic_reasoning_rules.py` | 30 | Safety validation, canonical ordering |
| `test_symbolic_reasoning_matching.py` | 27 | Unification, conjunctive joins |
| `test_symbolic_reasoning_serialization.py` | 25 | Pickle round-trips, every public type |
| `test_symbolic_reasoning_backward_chaining.py` | 24 | Cyclic protection, variable renaming, query enumeration |
| `test_symbolic_reasoning_forward_chaining.py` | 22 | Fixed point, recursive rules, data cycles, determinism |
| `test_symbolic_reasoning_inference_engine.py` | 16 | `infer`/`query` consistency |
| `test_symbolic_reasoning_rule_engine.py` | 15 | Per-rule evaluation, explanation citation |
| `test_symbolic_reasoning_identifiers.py` | 13 | Determinism, prefix distinctness |
| `test_symbolic_reasoning_queries.py` | 10 | `Query` construction and equality |
| `test_symbolic_reasoning_protocol_conformance.py` | 10 | Non-`KnowledgeBase` `KnowledgeSource` implementations |
| `test_symbolic_reasoning_performance.py` | 5 | No pathological blowup at moderate scale |
| **Total** | **760** | (minimum required: 700) |

All pure — no database required.
