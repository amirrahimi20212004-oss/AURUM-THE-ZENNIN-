# ADR-0064 — Causal Reasoning Engine (Milestone 62)

| Field | Value |
|---|---|
| ADR ID | ADR-0064 |
| Status | **Approved** |
| Date | 2026-08-02 |
| Amends | `docs/03-system-architecture.md` §2/§3; `docs/41-self-improving-research-operating-system.md` §11 (M62 marked built) |
| Creates | `docs/80-causal-reasoning-engine.md`; `aurum_core.causal_reasoning` and its import-linter contract. **No schema, no role, no migration.** |
| Concerns | Milestone 62 — deterministic, domain-agnostic causal inference substrate: dependency reasoning, intervention reasoning, assumption tracking, consequence propagation, counterfactual scaffolding, causal explanation generation; no Bayesian Networks, no Pearl do-calculus, no structural equation modelling, no DAG learning, no causal discovery, no statistical estimation |

## Context

### Pipeline position dictates the import direction, not the Integration list alone

The instruction's own Integration section names three packages —
`symbolic_reasoning`, `knowledge_graph_engine`, `domain_models` — but
its own architecture diagram places Domain Model Engine *downstream*
of Causal Reasoning:

```
Knowledge Graph Engine -> Symbolic Reasoning -> Causal Reasoning
Engine -> Domain Model Engine -> Hypothesis Generation
```

Importing `domain_models` directly from `causal_reasoning` would risk
a real future cycle the moment `domain_models` itself needs to consume
this package's own output — exactly the shape a "no package may become
tightly coupled" instruction exists to prevent. Read literally rather
than as a flat unordered list: `causal_reasoning` imports its two
*upstream* pipeline neighbours (`knowledge_graph_engine`,
`symbolic_reasoning`) through one-directional adapters, and exposes
stable Protocols (`CausalStore`, `ReasoningSource`,
`ExplanationRenderer`) for `domain_models` to depend on instead, in a
future milestone, without this package ever importing it back.

### "No package may become tightly coupled," read as overriding the platform's usual reuse precedent

Milestones 56-58 established a strong "reuse, don't duplicate"
precedent for genuinely overlapping infrastructure. This milestone's
own instruction states something stronger and more specific: "Depend
only on Protocol interfaces wherever practical." Read together with
the pipeline-position argument above, this package's own core graph
algorithms (`propagation.py`, `influence.py`, `trace.py`) are
independently implemented rather than importing
`knowledge_graph_engine.traversal` directly, even though the two are
structurally similar (both walk edges between identified nodes). The
one still-justified reuse is `edge_intelligence.identifiers.
derive_identifier` (Milestone 55) — a tiny, stateless leaf utility with
no behavioural coupling risk, the same category of reuse every
milestone since M55 has taken.

### Cause/Effect: a positional distinction, not a conceptual one

The instruction names both `Cause` and `Effect` as separate required
types without further definition. Rather than inventing an artificial
semantic difference, this package gives them identical shape (`id:
str`, `label: str`) and distinguishes them purely by *position*: the
same real-world entity is a `Cause` in one `CausalRelation` and an
`Effect` in another (B causes C, while B is itself an effect of A) —
the same "identical shape, distinguished by position" discipline
`aurum_core.knowledge_graph_engine.properties.Property`/`Attribute`
established (Milestone 61). `Intervention`/`Counterfactual` follow the
identical pattern: the same shape, sharing one validation function
(`validate_modification_shape`), distinguished only by whether they
are applied for real or evaluated read-only.

### `Dependency` is a derived view, never independently asserted

The instruction lists `Dependency` as a required type distinct from
`CausalRelation`. Rather than a second, potentially-inconsistent
causal-fact type, `Dependency` is always the derived "depends-on"
(inverse) view of an existing `CausalRelation`, constructed only via
`dependency_from_relation` — so a `Dependency` can never reference a
relation the model does not actually have.

### A real design bug found and fixed before verification: `Explanation`'s own fields on a pure causal loop

`generate_explanation`'s `causal_chain`/`dependency_chain`/
`supporting_assumptions`/`affected_entities` were originally all
derived from `backward_cause_tracing`'s own traces. `backward_cause_
tracing` is correctly defined to report only *originating* causes (an
entity with no incoming relations of its own) — so for a pure causal
loop, where every entity has some incoming relation, it correctly
returns nothing. But `generate_explanation` was using that emptiness to
mean "nothing causally relevant here at all," even though the
`ExplanationTree` for the identical query (built by a *different*
algorithm, `generate_explanation_tree`) correctly walks through every
relation in the loop before its own cycle guard prunes it. The result:
querying an entity entirely explained by a causal loop produced a
correct, populated `tree` but an empty `causal_chain`/`narrative` —
an internal inconsistency between two fields of the same `Explanation`
value. Found via a three-entity-cycle test case, before any full
verification pass — `make check` would not have caught it, since
nothing in the type system enforces cross-field consistency. Fixed by
deriving all four fields from a single iterative walk of the
already-built `ExplanationTree` (`_walk_tree`) instead of a second,
narrower algorithm.

### A second real bug: a `Rule`'s own body/head relations are never ground

`adapters/symbolic_reasoning._relation_label` was originally written
(and documented) for a ground `Fact`'s relation — filtering to
`Entity`-only terms and silently dropping any `Variable`. But
`rule_to_causal_relations` also calls it on a `Rule`'s own body/head
relations, which are *never* ground: `Rule.__post_init__` itself
requires every body relation to bind at least one variable the head
uses. Dropping `Variable` terms therefore collapsed every arity-matched
rule body for the same predicate onto one identical label (every
`raining(?x)` rendering as bare `"raining()"`), a genuine
label-collision risk between otherwise-distinct rules. Found via the
adapter's own test file, not a `make check` failure. Fixed by including
`Variable` terms too, `?`-prefixed to disambiguate from an `Entity` of
the same name — mirroring `symbolic_reasoning.identifiers`'s own
already-established convention for the identical ground-vs-non-ground
distinction.

## Decision

Create `aurum_core.causal_reasoning` as a schema-less, pure-Python
package of twenty core modules plus two adapter modules, implementing
every type the instruction names (`Cause`, `Effect`, `CausalRelation`,
`Intervention`, `Assumption`, `Dependency`, `Influence`,
`PropagationStep`, `PropagationPath`, `Counterfactual`,
`CounterfactualScenario`, `Explanation`, `ExplanationNode`,
`ExplanationTree`, `ImpactAnalysis`, `CausalTrace`, `ReasoningContext`,
`ReasoningSession`, `CausalModel`, `CausalEngine`), every Protocol
(`CausalStore`, `ReasoningSource`, `ExplanationRenderer`), and every
algorithm it requires (cause propagation, dependency expansion,
forward influence tracing, backward cause tracing, transitive causal
closure, intervention simulation, counterfactual evaluation, assumption
validation, dependency consistency, impact analysis, explanation
generation, causal trace reconstruction, explanation tree generation,
cycle-safe propagation).

## Consequences

1. **`domain_models` is deliberately never imported**, even though the
   milestone's own Integration section names it — the pipeline's own
   directionality takes precedence, avoiding a future cycle. The three
   Protocols are the intended integration surface for a future
   `domain_models` milestone instead.
2. **This package's own core graph algorithms are independently
   implemented, not reused from `knowledge_graph_engine`** — a
   deliberate, stronger decoupling than the platform's usual reuse
   precedent, per this milestone's own explicit instruction.
3. **`Intervention`/`Counterfactual` deliberately have no `order=True`**
   — a disclosed hazard (both have nullable fields), the identical
   discipline `aurum_core.knowledge_graph_engine.versioning.Version`
   (M61) and `aurum_core.symbolic_reasoning.terms` (M60) each document.
4. **`generate_explanation`'s derived fields come from a single walk of
   the `ExplanationTree`, not from `backward_cause_tracing`** — fixing
   the cross-field inconsistency a pure causal loop otherwise exposed.
5. **`adapters/symbolic_reasoning._relation_label` includes `Variable`
   terms**, fixing a genuine label-collision risk across distinct rule
   bodies.
6. **No new migration slot was consumed**, so the next milestone
   needing persistence still takes `0055`.

## Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 1025 tests.
- `lint-imports` — **47 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **22 failed, 15541 passed, 1 skipped**, 38049.72s
  (10h34m09s), exit 1. Every one of the 22 failures is in
  `test_portfolio_decision_authorization_lifecycle_ops.py` (5) and
  `test_portfolio_risk_governance_generation.py`/
  `_lifecycle_ops.py`/`_monitoring.py`/`_repository.py` (17) — M49/M50,
  a module `causal_reasoning` neither imports nor is imported by, and
  which passed cleanly in M60's and M61's own immediately-preceding
  full `make check` runs (13585 and 14538 passed respectively, zero
  failures in either). **Zero of the 1025 `causal_reasoning` tests
  failed** — confirmed by grepping the full run's own log for every
  `causal_reasoning` test id and finding no `FAILED` line among them.
- **Isolated re-run of the exact 22 failing tests' own five files**:
  116 passed, 0 failed, 1878.05s (31m18s) — every test that failed
  inside the 10.5-hour combined run, including all 22, passes cleanly
  run alone. The shared Postgres instance used by `make check` is
  persistent, not reset between runs; a single ~10.5-hour, ~15,500-test
  session accumulates state in it no individual test file's own
  fixtures are scoped to account for. Count-based/"current"/
  "supersedable" assertions in `portfolio_risk_governance`/
  `portfolio_decision_authorization`'s own repository tests become
  ambiguous once thousands of extra rows from earlier tests in the
  same session accumulate in the shared tables — a pre-existing
  fragility in those tests' own isolation, not a regression this
  milestone introduced. Diagnosed live via `pg_stat_activity` (34/50
  connections mid-run, not exhausted) plus the isolated re-run's own
  clean result, rather than assumed.
- **Conclusion, per explicit user confirmation**: Milestone 62 is
  verified. Re-running the full ~10.5-hour suite a second time solely
  to obtain one all-green combined pass was judged unnecessary — the
  isolated re-run already establishes, independently of `causal_
  reasoning`'s own code, that the 22 failures are pre-existing
  same-session test-isolation artifacts in unrelated modules, not
  attributable to this milestone.
