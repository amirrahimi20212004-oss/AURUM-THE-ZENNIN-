# 77 — Domain Model Engine

**Milestone 59.** Decision record:
[ADR-0061](adr/adr-0061-domain-model-engine.md).
Module: `aurum_core.domain_models`.

## 1. Purpose

Generic, domain-agnostic infrastructure for representing, registering,
executing, and explaining executable representations of how domains
operate — so downstream intelligence reasons from explicit system
structure rather than raw observations.

```
Research Intelligence -> Domain Model Engine -> Hypothesis Generation
```

Before proposing hypotheses, Aurum should ask: what system governs
these observations? Which variables are causally related? What
constraints exist? Can expected behaviour be simulated?

## 2. Architecture and boundaries

| May | May not |
| --- | --- |
| Represent a domain's variables, equations, constraints | Generate hypotheses |
| Register, look up, enumerate models (in-memory) | Validate experiments |
| Execute a model deterministically against inputs | Fit machine-learning models |
| Simulate named scenarios | Execute optimisation |
| Explain a completed evaluation | Allocate capital or mutate portfolio state |
| Consume Research Intelligence observations via an adapter | Directly modify Hypothesis Generation |
| — | Ship a concrete cost model, Black-Scholes, yield curve, or any market-specific model |

## 3. Scope: infrastructure only

The instruction explicitly excludes Production Cost Models,
Black–Scholes, Yield Curve Models, Power Grid Models, market-specific
models, Machine Learning, Optimisation, Monte Carlo, Bayesian
Networks, External APIs, and Knowledge Graph integration. Those belong
to future milestones. This module ships zero concrete equations or
constraints — every test supplies its own toy `evaluator`/`checker`.

## 4. Protocols

`protocols.py` is a true leaf: two `Protocol`s, `EquationEvaluator`
(`Mapping[str, Decimal] -> Decimal`) and `ConstraintChecker`
(`Mapping[str, Decimal] -> bool`), the shapes an equation's/
constraint's own computation must satisfy. Neither has a concrete
implementation this milestone (ADR-0061 Context).

## 5. Variable

`variables.py`'s `Variable`: identifier, name, units, datatype,
bounds (`lower_bound`/`upper_bound`, either side `None` for
unbounded), description. `datatype` is an open string
(`KNOWN_DATATYPES` documents four common values for reference only).
`build_variable` derives `variable_id` via `identifiers
.derive_variable_id` (hashes `identifier`/`units`/`datatype` only —
`name`/`description` never affect identity).

## 6. Equation

`equations.py`'s `Equation`: identifier, name, description,
`expression` (a caller-supplied symbolic string, carried purely for
explanation — never parsed, "no symbolic algebra required"), `inputs`/
`outputs` (variable identifiers), and `evaluator`
(`EquationEvaluator`). **Exactly one output** — `EquationEvaluator`
returns a single `Decimal`, so `executor.py`'s resolver can always bind
the one return value unambiguously (ADR-0061 Context, a real bug found
before any test was written). `evaluator` is excluded from equality/
ordering (`compare=False`) — plain functions do not support `<`.

## 7. Constraint

`constraints.py`'s `Constraint`: identifier, name, description, `kind`
(open string; `KNOWN_CONSTRAINT_KINDS` documents conservation,
accounting_identity, capacity_limit, physical_bound for reference),
`expression`, `variables`, and `checker` (`ConstraintChecker`), also
excluded from equality/ordering for the identical reason as
`Equation.evaluator`.

## 8. DomainModel

`model.py`'s `DomainModel` composes everything: variables, equations,
assumptions, constraints, `inputs`/`outputs` (which declared variables
the model treats as external inputs/outputs), provenance, confidence
(`[0, 1]`). `validate_domain_model` proves internal consistency: every
equation's/constraint's variable references resolve to a declared
variable; no two equations produce the same output variable; `inputs`/
`outputs` reference declared variables and never overlap.
`build_domain_model` sorts every component into canonical order before
deriving `domain_model_id`, so declaration order never affects
identity.

## 9. Registry

`registry.py`'s `DomainModelRegistry`: `register`/`lookup`/
`enumerate`/`metadata`/`enumerate_metadata`. **No persistence** — the
instruction's own words, mirrored from `feature_mining.registry
.FeatureRegistry`'s identical in-memory precedent. `metadata.py`'s
`DomainModelMetadata` is the lightweight browsing projection
"metadata inspection" returns — variable/equation/constraint counts,
never the full model. `DomainModelProvider` (a `Protocol`, zero
implementations this milestone) lives in `registry.py`, not
`protocols.py`, to avoid a `protocols -> model -> ... -> protocols`
cycle (ADR-0061 Context).

## 10. Executor

`executor.py`'s `execute(model, inputs, *, evaluated_at)` is pure and
deterministic: no clock read, no search, no optimisation. It resolves
every equation via a fixed-point iteration (`_resolve_equations`) —
repeatedly evaluating whichever equations have all their inputs known,
until a full pass makes no progress — so declaration order never
matters. An input violating its own variable's bounds, a missing
required input, or an unresolvable declared output all raise
`DomainModelExecutionError` rather than returning a partial result. A
circular equation dependency stalls the fixed point and is reported as
an unresolved output, never an infinite loop. Constraints are
*checked*, never *enforced* — a failed constraint is reported in the
result, execution still succeeds. `DomainModelEvaluation` carries
`inputs`/`resolved_values`/`outputs` (each a sorted tuple of pairs) and
`constraint_results`, identified by a content-addressed
`evaluation_id`.

## 11. Simulator

`simulator.py`'s `simulate`/`simulate_scenarios` are thin, distinctly-
named wrappers over `executor.execute` — the same deterministic
computation, never a second implementation (ADR-0061 Context).
`simulate_scenarios` evaluates every named scenario independently and
returns results sorted by scenario name.

## 12. Explanation Engine

`explanation.py`'s `explain_evaluation` produces a `DomainModelExplanation`
describing every variable used (with its role — input, output, or
resolved intermediate), the model's own assumptions, every equation
evaluated, and every constraint applied — every value copied directly
from the `DomainModel`/`DomainModelEvaluation` already produced, never
recomputed. `render_explanation_lines` is a rendering-neutral tuple of
plain strings, the same precedent `research_intelligence.explanation
.render_explanation_lines` established.

## 13. Research Intelligence adapter

`adapters/research_intelligence.py` is the one file in this package
that imports outside it (besides `edge_intelligence`). Consumes
Research Intelligence observations, produces a `DomainModelEvaluation`
— the instruction's own Integration section, read literally.
`opportunities_to_inputs` requires an explicit, caller-supplied
`variable_bindings` mapping (`Variable.identifier -> opportunity_id`)
— never fuzzy-matches a `ResearchOpportunity`'s free-text title to a
variable, the platform's own "never guess" discipline. The one field
extracted is `confidence`, the sole numeric field every
`ResearchOpportunity` guarantees regardless of source kind. A
one-directional bridge: `research_intelligence` does not import this
package back, proven by a dedicated boundary test.

## 14. Verification

- Black, Ruff, MyPy `--strict` — clean across the package and its 613 tests, 29 source files.
- `lint-imports` — **44 contracts kept, 0 broken** (one new contract; no cycle).
- Full `make check` — **12825 passed, 1 skipped**, 9h25m49s, exit 0.
  Reconciles exactly against Milestone 58's own confirmed-clean baseline:
  12212 (M58 platform total) + 613 (this milestone's own new tests) =
  12825.

## 15. Bugs found and fixed during verification

1. **`Equation` originally allowed more than one output.**
   `EquationEvaluator` returns a single `Decimal`, so a two-output
   equation would have left `executor._resolve_equations`'s output
   binding ambiguous. Found by re-reading the two declarations side by
   side before any test was written, not by a failing test. Fixed by
   constraining `Equation` to exactly one output.
2. **`Equation.evaluator`/`Constraint.checker` were initially fully
   comparable fields**, which would raise `TypeError` the moment two
   equations or constraints ever tied on every other field during a
   sort, since plain Python functions do not support `<`. Fixed by
   excluding both from equality/ordering (`compare=False`) — identity
   is the declared shape, matching what `identifiers.derive_equation_
   id`/`derive_constraint_id` already hash.
3. **`render_explanation_lines`'s "no assumptions declared" branch
   used `list.extend(...) or list.append(...)`**, which always
   executed the fallback `append` regardless of whether any
   assumptions existed, since `list.extend` returns `None` (falsy).
   Every explanation would have shown "(none declared)" appended after
   its real assumptions, not only when genuinely empty. Found via
   direct code review, fixed with an explicit `if`/`else`.

## 16. Test suite

| File | Tests | Covers |
| --- | --- | --- |
| `test_domain_models_regression.py` | 226 | AST determinism guards, reproducibility |
| `test_domain_models_boundaries.py` | 100 | Boundaries, layering, reuse/no-cycle proofs |
| `test_domain_models_model.py` | 44 | Composition, internal consistency validation |
| `test_domain_models_executor.py` | 35 | Deterministic execution, fixed-point resolution, failure paths |
| `test_domain_models_variables.py` | 29 | Bounds, identity, validation |
| `test_domain_models_identifiers.py` | 32 | Determinism, prefix distinctness |
| `test_domain_models_explanation.py` | 25 | Variable roles, rendered sections |
| `test_domain_models_registry.py` | 23 | Register/lookup/enumerate, no persistence |
| `test_domain_models_equations.py` | 22 | Single-output constraint, equality excludes evaluator |
| `test_domain_models_constraints.py` | 21 | Open kind vocabulary, equality excludes checker |
| `test_domain_models_adapters_research_intelligence.py` | 17 | Explicit variable bindings, no guessing |
| `test_domain_models_simulator.py` | 15 | Named scenarios, composition over `execute` |
| `test_domain_models_protocols.py` | 14 | The two callable Protocol shapes |
| `test_domain_models_metadata.py` | 10 | Registry-browsing projection |
| **Total** | **613** | (minimum required: 600) |

All pure — no database required.
