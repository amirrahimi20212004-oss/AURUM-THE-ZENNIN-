# `aurum_core.hypothesis_generation`

**Milestone 56 — Autonomous Hypothesis Generation Engine.**
Specification: `docs/74`. Decision record:
`docs/adr/adr-0058-autonomous-hypothesis-generation.md`.

## What this module is

The first step in Aurum's transition from executing predefined research
workflows to autonomously proposing new ideas for validation. It turns
market observations into ranked, explained, deduplicated candidate
hypotheses and a prioritised research queue.

```
observations → patterns → relationships → hypotheses → ranking → queue
```

## What this module is not

It **only generates candidates.** It never executes trades, never
mutates portfolio state, **never automatically promotes a hypothesis**,
and never performs presentation. It writes nothing and persists nothing.

A generated hypothesis has, by construction, been tested by nothing —
see ADR-0058 for why that makes automatic promotion the wrong default.

## Modular by layer

Each capability is a self-contained module, and the dependency order is
strictly one-directional. A structural test
(`test_hypothesis_generation_boundaries.py`) enforces it.

| Layer | May import from this package |
| --- | --- |
| `observations` | *nothing* — the shared substrate |
| `scoring` | *nothing* — the reusable prioritisation primitive |
| `identifiers` | *nothing* |
| `patterns` | `observations`, `identifiers` |
| `relationships` | `observations`, `identifiers`, `patterns` |
| `hypotheses` | `observations`, `identifiers`, `relationships` |
| `ranking` | `observations`, `hypotheses`, `scoring` |
| `duplicates` | `hypotheses`, `scoring` |
| `queue` | `duplicates`, `hypotheses`, `identifiers`, `ranking` |
| `explanation` | `duplicates`, `hypotheses`, `ranking`, `scoring` |
| `engine` | composition only — nothing imports it back |

This is what lets the package grow into a broader research-intelligence
subsystem. Anomaly detection, feature discovery or research planning
plug in as sibling stages over `observations` and `scoring` without
touching hypothesis generation — `patterns` and `relationships` are
already independent of it, and tests pin that.

## Relationship to neighbouring modules

| Module | Relationship |
| --- | --- |
| `hypothesis_engine` (M28) | *Manages* registered hypotheses and owns the accept/reject lifecycle. **Not imported** — importing it is how "never promotes" would break. |
| `relationship_discovery` (M27) | Instrument-pair statistics (correlation, cointegration, lead-lag), persisted. **Not imported**; this module composes conditional statements instead. |
| `edge_intelligence` (M55) | The SHA-256 identifier primitive is reused from it. One-directional — M55 does not import this package, so there is no cycle. |

## Determinism

No randomness, no UUID4, no clock reads, no hidden mutable state, no
nondeterministic ordering — each enforced by AST-level regression tests.
Every identifier is a content address, so the same hypothesis proposed
from the same evidence in a different process carries the same id.

## Persistence

**None.** No schema, table, migration, or role. Every test is pure.
