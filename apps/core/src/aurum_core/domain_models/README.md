# `aurum_core.domain_models`

**Milestone 59 — Domain Model Engine.** Specification: `docs/77`.
Decision record: `docs/adr/adr-0061-domain-model-engine.md`.

## What this module is

Generic, domain-agnostic infrastructure for representing, registering,
executing, and explaining executable representations of how domains
operate — so downstream intelligence reasons from explicit system
structure rather than raw observations.

```
Research Intelligence -> Domain Model Engine -> Hypothesis Generation
                              ↓
                    (adapters/research_intelligence.py)
```

Before proposing hypotheses, Aurum should ask: what system governs
these observations? Which variables are causally related? What
constraints exist? Can expected behaviour be simulated?

## What this module is not

It ships **no concrete domain model** — no production cost model,
Black-Scholes, yield curve, power grid, or market-specific model, no
machine learning, no optimisation, no Monte Carlo, no Bayesian
networks, no external APIs, no Knowledge Graph integration. Those
belong to future milestones. It does not generate hypotheses, validate
experiments, allocate capital, or modify portfolio state.

## Domain-agnostic by construction

`Variable.datatype` and `Constraint.kind` are open strings, not closed
vocabularies. Every type is expressed purely in `Decimal`s and Protocol
callables — nothing here names a market, instrument, or financial
concept, so the same infrastructure can represent a physical, economic,
or scientific system equally.

## Core components

| Component | File | Role |
| --- | --- | --- |
| `Variable` | `variables.py` | A measurable quantity: identifier, units, datatype, bounds |
| `Equation` | `equations.py` | A deterministic relationship — symbolic `expression` for explanation, `evaluator` (Protocol) for computation, exactly one output |
| `Constraint` | `constraints.py` | A physical/mathematical/logical limit — `checker` (Protocol) for verification |
| `DomainModel` | `model.py` | Composes variables/equations/constraints/assumptions; validates internal consistency |
| `DomainModelRegistry` | `registry.py` | In-memory catalogue: `register`/`lookup`/`enumerate`/metadata inspection — no persistence |
| `execute` | `executor.py` | Deterministic forward evaluation of a model against inputs (fixed-point equation resolution) — no optimisation |
| `simulate`/`simulate_scenarios` | `simulator.py` | Named-scenario framing over `execute` — no stochastic behaviour |
| `explain_evaluation` | `explanation.py` | Structured, human-readable account of one evaluation |
| `evaluate_domain_model_from_research` | `adapters/research_intelligence.py` | One-directional bridge from Research Intelligence observations |

## Architecture rules

Pure Python, immutable dataclasses, strict typing, Protocol-first
interfaces, no circular imports, no database, no networking, no
filesystem access, no hidden global state, side-effect-free execution.

## Modular by layer

Each capability is a self-contained module; the dependency order is
strictly one-directional. A structural test
(`test_domain_models_boundaries.py`) enforces it.

| Layer | May import from this package |
| --- | --- |
| `identifiers` | *nothing* |
| `protocols` | *nothing* |
| `variables` | `identifiers` |
| `equations` | `identifiers`, `protocols` |
| `constraints` | `identifiers`, `protocols` |
| `model` | `identifiers`, `variables`, `equations`, `constraints` |
| `metadata` | `model` |
| `registry` | `model`, `metadata` |
| `executor` | `identifiers`, `model`, `variables`, `constraints` |
| `simulator` | `executor`, `model` |
| `explanation` | `executor`, `model` |
| `adapters.research_intelligence` | `executor`, `model` (plus `research_intelligence`, upstream) |

## Reuse map

| This milestone's component | Source |
| --- | --- |
| Identifiers | `edge_intelligence.identifiers.derive_identifier` (Milestone 55) |
| Provider Protocol shape | `research_intelligence.providers.ResearchProvider` precedent (Milestone 58) |
| Adapter shape | `research_intelligence.publishing.to_market_observation` precedent (Milestone 58) |

Almost nothing else is reuse — the opposite emphasis from M56–M58, since
this milestone's own scope excludes any concrete science this early
(see ADR-0061 Context).

## Determinism

No randomness, no UUID4, no clock reads, no hidden mutable state, no
nondeterministic ordering — each enforced by AST-level regression
tests. Every identifier is a content address. `execute` never searches,
never optimises, never guesses.

## Persistence

**None.** No schema, table, migration, or role. Every test is pure.
