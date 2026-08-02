# ADR-0062 — Symbolic Reasoning Engine (Milestone 60)

| Field | Value |
|---|---|
| ADR ID | ADR-0062 |
| Status | **Approved** |
| Date | 2026-08-01 |
| Amends | `docs/03-system-architecture.md` §2/§3; `docs/41-self-improving-research-operating-system.md` §11 (M60 marked built) |
| Creates | `docs/78-symbolic-reasoning-engine.md`; `aurum_core.symbolic_reasoning` and its import-linter contract. **No schema, no role, no migration.** |
| Concerns | Milestone 60 — domain-agnostic, deterministic symbolic inference over facts, predicates, relations, and logical rules; forward chaining, backward chaining, unification, explanation/proof trees; no randomness, no probabilistic/Bayesian inference, no neural networks, no optimisation, no SAT/SMT solving, no external theorem prover, no LLM integration |

## Context

**This milestone continues Milestone 59's own shape: almost nothing
here is reuse, because almost nothing like it existed to reuse.**
Before writing any code, the platform was searched directly for
`class.*Rule`/`class.*Inference`/`KnowledgeBase`/`Predicate`/
`unification` and for any existing symbolic-logic concept — none
exists. `knowledge_graph`, immediately upstream of this milestone in
the pipeline, is a DB-backed, domain-specific, read-only sync layer
(nodes/edges over `research`/`discovery`/`feature_mining`/`challenger`/
`edge`/`execution_analysis`/`portfolio`/`marketdata`) with zero
conceptual overlap with a general-purpose reasoning substrate. The one
genuine reuse is `edge_intelligence.identifiers.derive_identifier`,
the same SHA-256 content-address primitive every milestone since M55
has reused — here only for optional, human-loggable `Fact`/`Rule`
labels, not structurally required the way it was for M55-M59's own
registries, since a frozen `Fact`/`Rule` already has natural
content-based equality and hashing from its own fields.

### Datalog-shaped, not full Prolog — a disclosed scope decision

The instruction's own required type list (`Entity`, `Predicate`,
`Relation`, `Fact`, `Rule`, `Variable`, `Binding`, ...) never mentions
a compound or function term. `terms.py` takes this literally: a `Term`
is `Entity | Variable`, never `f(g(X))`. This is not an oversight — it
is what turns forward chaining's termination from an empirically-hoped
property into a structural guarantee. With no function symbols, no
inference step can ever invent a new `Entity`; the universe of
entities a knowledge base can ever mention is exactly the ones already
named in its initial facts and rules, which is finite. A monotonically
growing, upper-bounded fact set must reach a fixed point — this is
the argument `forward_chaining.py`'s own module docstring makes, and
`_MAX_ITERATIONS` there is a defensive backstop for it, not a
substitute for it.

### Cyclic rule protection: pruned, not raised

Forward chaining's termination is structural (above); backward
chaining's is not — a self-referential rule (`p(?X) :- p(?X)`), a
mutual cycle across several rules, or even a *data* cycle under a
transitive rule (`parent(a,b)`, `parent(b,a)`) can all make a naive
recursive prover recurse forever. `backward_chaining.py` carries an
explicit "currently proving" goal stack; when the *resolved* goal
(after applying the accumulated `Binding`) reappears on its own stack,
that specific derivation branch fails — contributes no results — but
does **not** raise. This is deliberate: a different, non-cyclic proof
of the exact same goal (e.g. a directly asserted fact) may still
succeed, and the caller should see that success, not an exception
some unrelated part of the search space happened to trigger.

### Variables are renamed apart on every rule instantiation

A goal being proved and a candidate rule's own head/body can both
mention a variable named `?X` while meaning entirely different things
— the rule's `?X` belongs to that one application of the rule, not to
the caller's own proof state. `backward_chaining._rename_apart` gives
every variable in a rule a fresh, globally unique name (`name#<id>`)
on each instantiation, using an explicit `int` counter threaded
through the recursive search — never a hidden mutable global — so the
whole run stays exactly reproducible: the same knowledge base and the
same goal always produce the same sequence of fresh names, because the
traversal producing them (facts in `fact_sort_key` order, rules in
`kb.rules()`'s own canonical order) is itself canonical.

### `KnowledgeSource` lives in `knowledge_base.py`, not `protocols.py`

"Reasoning algorithms must depend only upon abstract interfaces;
concrete storage must remain replaceable" (the instruction's own
words) is satisfied by one `Protocol`, `KnowledgeSource`
(`facts()`/`rules()`), which `matching.py`/`forward_chaining.py`/
`backward_chaining.py` depend on instead of the concrete
`KnowledgeBase` type — proved both statically (a boundary test greps
that no reasoning module even mentions `KnowledgeBase` by name) and
dynamically (`test_symbolic_reasoning_protocol_conformance.py` runs
every reasoning algorithm against an independent, non-`KnowledgeBase`
`KnowledgeSource` implementation and checks the results agree). The
Protocol lives in `knowledge_base.py` itself rather than a separate
`protocols.py` file — the identical layering choice `domain_models`
made for `DomainModelProvider` (Milestone 59), avoiding a module that
exists only to be imported by everything else and imports nothing
back.

### A real design bug found and fixed before any test was written

The first draft of `relations.py` gave `Relation`/`Fact` `order=True`,
matching every other atomic type in `terms.py` (`Entity`, `Variable`,
`Predicate`, all `order=True`). But `Relation.terms` is a
`tuple[Term, ...]`, and `Term = Entity | Variable` — two distinct
dataclasses. Python's dataclass-generated `<` only compares same-type
pairs; comparing an `Entity` against a `Variable` at the same tuple
position (exactly what happens the instant two relations differ in
whether a given argument position is bound or still a variable) raises
`TypeError`, not a graceful "not less than". Found by re-reading
`terms.py` and `relations.py` side by side before writing any test,
not by a failing one. Fixed at the source: `terms.term_sort_key`
gives every `Term` a canonical, always-comparable sort key (`Entity`s
before `Variable`s, each group then by name); `order=True` was removed
from `Relation`/`Fact` entirely, replaced by explicit
`relation_sort_key`/`fact_sort_key` functions used everywhere a
sequence of either needs a deterministic order.

### `frozenset` iteration order is not deterministic across runs

Python salts string hashing per process by default (PEP 456) unless
`PYTHONHASHSEED` is fixed. `KnowledgeBase.facts()`/`InferenceResult
.facts` are `frozenset[Fact]` (for O(1) duplicate collapse and
fast membership tests), but iterating a `frozenset` directly visits
elements in an order that depends on that per-process hash salt —
invisible for the *result* of forward/backward chaining (a
mathematical fixed point, independent of visitation order) but fatal
for the *explanation trace*, since "identical inputs must always
produce identical outputs" (the instruction's own words) covers the
explanation text too, not only the final fact set. Every function that
iterates a fact/relation/rule collection for anything user-visible
sorts first, via `fact_sort_key`/`relation_sort_key`/`rule_sort_key`
— never relies on `frozenset`/`dict`-key iteration order.

## Decision

Create `aurum_core.symbolic_reasoning` as a schema-less, pure-Python
package of thirteen core modules, implementing every type the
instruction names (`Entity`, `Predicate`, `Relation`, `Fact`, `Rule`,
`Variable`, `Binding`, `Query`, `Match`, `InferenceResult`,
`Explanation`, `KnowledgeBase`, `RuleEngine`, `InferenceEngine`) and
every algorithm it requires (deterministic forward chaining, backward
chaining, unification, variable binding, pattern matching, rule
evaluation, recursive inference, explanation generation, dependency
tracing, proof trees).

## Consequences

1. **This milestone is intentionally almost entirely new
   infrastructure, not reuse** — the same "opposite of M56-M58's own
   emphasis" shape Milestone 59 established, because there is no
   pre-existing symbolic-logic vocabulary anywhere in this platform to
   reuse. The one genuine reuse point (`edge_intelligence.identifiers`)
   is exhaustively disclosed rather than padded out.
2. **`Relation`/`Fact` deliberately have no `order=True`** — a
   disclosed asymmetry from every other atomic type in this package,
   required because `Term`'s two variants are not mutually
   comparable via `<`. Callers needing a deterministic order use
   `relation_sort_key`/`fact_sort_key` explicitly.
3. **Backward chaining's cyclic rule protection prunes, it does not
   raise** — a self-referential or mutually-recursive rule with no
   independent proof path simply proves nothing; a knowledge base
   where the same goal is *also* independently provable (a direct
   fact, or a different, non-cyclic rule) still succeeds normally.
4. **Rule variables are renamed apart on every instantiation**, using
   an explicit, threaded `int` counter rather than a hidden global —
   required for correctness (a goal's own variables must never alias a
   rule's internal ones), and kept fully deterministic and
   reproducible by construction.
5. **No new migration slot was consumed**, so the next milestone
   needing persistence still takes `0055`.

## Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 760 tests.
- `lint-imports` — **45 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **13585 passed, 1 skipped**, 7h07m46s, exit 0; see `docs/78` §17.
