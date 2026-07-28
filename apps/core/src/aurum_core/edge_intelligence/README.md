# `aurum_core.edge_intelligence`

**Milestone 55 — Edge Intelligence Engine.** Specification: `docs/73`.
Decision record: `docs/adr/adr-0057-edge-intelligence-engine.md`.

## What this module is

The analysis layer that manages the complete lifecycle of a market edge:
discover, measure, monitor, validate, evolve, retire — deterministically,
explainably, and auditably.

```
research.edge_lifecycle (registry, M44)  ─┐
edge (observations, metrics, M16/M17)    ─┼──► edge_intelligence ──► recommendations + evidence
portfolio analytics                      ─┘
```

## What this module is not

It **never executes trades, mutates portfolio state, or performs
presentation.** It writes nothing at all: no `register_edge`,
`retire_edge`, `add_edge_evidence` or `record_health_evaluation` is
imported or called anywhere in the package, enforced by
`test_edge_intelligence_no_circular_import.py`.

Decay detection in particular **produces evidence, never decisions** —
see ADR-0057 for the full reasoning.

## Why it is not `aurum_core.intelligence.edge`

Milestone 55's instruction named that path. `research/snapshots.py`
already imports `aurum_core.intelligence.snapshots`, so a subpackage of
`intelligence` that consumes research outputs — which this milestone
requires — would close an `intelligence → research → intelligence`
package cycle. A new top-level module consuming both keeps every arrow
one-directional. A test asserts that upstream import still exists, so
the decision cannot silently outlive its justification.

## Reuse, not duplication

Three modules already shipped most of what this milestone measures, and
this module consumes them rather than reimplementing:

| Component | Source |
| --- | --- |
| Registry, lifecycle statuses | `research.edge_lifecycle` (M44) |
| Expectancy, win rate, profit factor, Sharpe, Sortino, drawdown, confidence | `edge.metrics` (M16) |
| Stability, chronological decay folds | `edge.reports` (M16/M17) |

The only statistic computed here is **volatility**, which no shipped
module provides.

## Persistence

**None.** No schema, table, migration, or role — the milestone asks for
the graph model only, and every other output is a pure projection of
already-persisted upstream data.

## Determinism

No randomness, no UUID4, no clock reads during calculations, no hidden
mutable state, no nondeterministic ordering. Each is enforced by an
AST-level regression test, not by convention. Identifiers are SHA-256
content addresses, so re-deriving one from the same inputs in a
different process yields the same string.

## Layout

| File | Role |
| --- | --- |
| `identifiers.py` | Deterministic content-address id derivation |
| `statuses.py` | The five-status vocabulary and its mapping onto M44's seven |
| `registry.py` | `EdgeDefinition` — canonical definitions projected from M44 rows |
| `measurement.py` | The nine statistics; reuses `edge.metrics`, adds volatility |
| `attribution.py` | Which conditions strengthen/weaken the edge |
| `health.py` | Improving / Stable / Weakening / Broken, by ordered rule cascade |
| `decay.py` | Five decay signals — evidence only, never action |
| `recommendations.py` | Promote / Continue / Watch / Quarantine / Retire |
| `graph.py` | The Edge Knowledge Graph model (in-memory, immutable) |
| `explanation.py` | Structured reasoning in the milestone's own worked-example shape |
| `engine.py` | `analyse_edge` — one pure pass producing all seven components |
