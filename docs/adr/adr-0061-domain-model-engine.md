# ADR-0061 — Domain Model Engine (Milestone 59)

| Field | Value |
|---|---|
| ADR ID | ADR-0061 |
| Status | **Approved** |
| Date | 2026-07-31 |
| Amends | `docs/03-system-architecture.md` §2/§3; `docs/41-self-improving-research-operating-system.md` §11 (M59 marked built) |
| Creates | `docs/77-domain-model-engine.md`; `aurum_core.domain_models` and its import-linter contract. **No schema, no role, no migration.** |
| Concerns | Milestone 59 — generic, domain-agnostic infrastructure for representing, registering, executing and explaining deterministic system models; no hypothesis generation, no experiment validation, no machine learning, no optimisation, no stochastic simulation, no capital allocation, no portfolio mutation |

## Context

**This milestone is deliberately the opposite shape from every milestone
since M55: almost nothing here is reuse, because almost nothing like it
existed to reuse.** Before writing any code, the platform was searched
directly for `class Equation`/`class Constraint`/`class.*Simulator` and
for any existing `domain_model` concept — none exists. The closest
neighbours by name (`portfolio.capital_allocation.constraints`,
`portfolio.risk_governance.constraints`) are portfolio capital/risk
limits, an unrelated vocabulary with no structural overlap: this
milestone's `Constraint` is a generic, domain-agnostic predicate over
named `Decimal` variables, never anything portfolio-specific. The one
genuine reuse is `edge_intelligence.identifiers.derive_identifier`,
the same SHA-256 content-address primitive every milestone since M55
has reused, and (in the one adapter file this milestone ships)
`research_intelligence.opportunities.ResearchOpportunity`, the shape
Milestone 58 already produces.

### Domain-agnostic by construction, not by convention

The instruction's own mid-build architectural note is explicit: "A
`DomainModel` should be capable of representing any scientific,
engineering, economic or financial system." This is enforced
structurally, not merely by intent: `Variable.datatype` and
`Constraint.kind` are open `str` fields, never closed `Literal`
vocabularies (mirroring `research_intelligence.providers
.KNOWN_PROVIDER_SOURCES`'s identical "open, documented, not enforced"
precedent), and no file anywhere in the package names a market,
instrument, or financial concept — checked directly by the boundaries
test suite, not merely asserted in prose.

### Equation and Constraint are seams, not implementations

The instruction's own scope explicitly excludes concrete science
(Black–Scholes, yield curves, production cost models, power grid
models, market-specific models) and explicitly excludes machine
learning, optimisation, Monte Carlo, and Bayesian networks — this
milestone builds the infrastructure those future milestones will
plug into, not the science itself. `Equation.expression` is a
caller-supplied symbolic string carried purely for explanation (never
parsed, per the instruction's own "no symbolic algebra required");
`Equation.evaluator` and `Constraint.checker` are plain Python
callables satisfying the `EquationEvaluator`/`ConstraintChecker`
Protocols (`protocols.py`) — this milestone supplies neither, only the
seam a future domain-specific milestone fills, the identical "ship the
seam, not the engine" shape `validation_evidence_engine.interfaces`
(M29) and `research_intelligence.providers.ResearchProvider` (M58)
already established.

### Executor vs. Simulator

"Evaluates a model using supplied inputs" (Executor) and "produces
expected outputs from a DomainModel" (Simulator) read, taken literally,
like two different computations. They are not: both must be
deterministic forward evaluation with no optimisation and no
stochastic behaviour, and building two independent implementations of
equation resolution would risk them silently drifting apart. `simulate`
is a thin, distinctly-named wrapper over `executor.execute` — the
distinction the two names preserve is one of *calling convention and
framing* (a single known input set vs. a named, possibly-hypothetical
scenario, and `simulate_scenarios` batches many scenarios at once),
never of computation. `executor.py` is the one place equation
resolution is implemented.

### A real design bug found and fixed before any test was written

The first draft of `Equation` allowed `outputs: tuple[str, ...]` with
no length constraint, matching `DomainModel`'s own plural
`inputs`/`outputs` shape. But `EquationEvaluator.__call__` returns a
single `Decimal` — an equation with two declared outputs would have
had no way to know which output the evaluator's one return value
belonged to, and `executor._resolve_equations`'s original
`(output_name,) = equation.outputs` unpacking would raise at the first
multi-output equation actually exercised. Found by re-reading the two
declarations side by side during a pre-test smoke check, not by a
failing test. Fixed by constraining `Equation` to exactly one output —
"this equation computes two things" is two equations — enforced in
`equations.validate_equation`, not merely documented.

### Two further design bugs, found the same way

`Equation.evaluator` and `Constraint.checker` are plain Python
functions, which `order=True` dataclass comparison would have
attempted to compare via `<` the moment two equations or constraints
ever tied on every other field — plain functions do not support
ordering, so this would raise `TypeError` mid-sort. Fixed by excluding
both fields from comparison (`dataclasses.field(compare=False)`) —
equality and ordering for both types are defined by their *declared
shape* (the same fields `identifiers.derive_equation_id`/
`derive_constraint_id` hash), never by which Python object happens to
implement the callable. A regression test sorts a genuine tie to prove
this does not raise.

### Why this module is schema-less

The instruction names no schema, migration, or persisted lifecycle.
`DomainModelRegistry` is explicitly "Registry only. No persistence" —
the instruction's own words — mirroring `feature_mining.registry
.FeatureRegistry`'s identical in-memory, entirely-in-code precedent.

## Decision

Create `aurum_core.domain_models` as a schema-less, read-only package
of eleven core modules plus a one-file `adapters/` subpackage,
implementing every component the instruction names — `Variable`,
`Equation`, `Constraint`, `DomainModel`, `DomainModelRegistry`,
`DomainModelExecutor` (as `executor.execute`), `Simulator`, the
Explanation Engine, and the Research Intelligence adapter.

## Consequences

1. **This milestone is intentionally almost entirely new
   infrastructure, not reuse** — the opposite of M56–M58's own
   "reuse, don't duplicate" emphasis, because the instruction's own
   scope draws a hard line against reusing or anticipating any
   concrete science this early. The two genuine reuse points
   (`edge_intelligence.identifiers`, the one `research_intelligence`
   adapter) are exhaustively disclosed rather than padded out.
2. **`Equation`/`Constraint` carry no working science of their own** —
   every test exercising computation supplies its own toy
   `evaluator`/`checker` (a cost model, a sum, a bound check). This is
   the intended shape: the milestone's own acceptance criteria name
   future consumers (Knowledge Extraction Intelligence, External
   Knowledge Intelligence, Causal Knowledge Graphs, concrete financial
   or scientific domain models) that will supply the science this
   package only hosts.
3. **`equation.evaluator`/`constraint.checker` are excluded from
   equality and ordering** — a deliberate, disclosed asymmetry from
   every other field, required to keep `sorted()` from raising on a
   genuine tie.
4. **`adapters/research_intelligence.py` is the only file in this
   package that imports outside it** (besides `edge_intelligence`) —
   a one-directional bridge, never imported back, proven by a
   dedicated boundary test.
5. **No new migration slot was consumed**, so the next milestone
   needing persistence still takes `0055`.

## Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 613 tests.
- `lint-imports` — **44 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — see `docs/77` §14.
