# ADR-0020 — Execution Attribution and Realised Edge Decomposition

| Field | Value |
|---|---|
| ADR ID | ADR-0020 |
| Status | **Approved** |
| Date | 2026-07-18 |
| Amends | `docs/03-system-architecture.md` §2 (Module Map), §3 (Module Responsibilities and Schema Ownership), §4 (Import Dependency Rules) |
| Concerns | New module `aurum_core.execution_analysis` (no new schema); Milestone 19 |

## Context

Every execution engine this platform has built — `research.execution.ExecutionSimulator` (Milestone 4), `paper.broker.PaperBroker` (Milestone 13) — computes a realised R-multiple per trade, but nothing in this platform explains *why* that number is what it is: how much of the gap between a plan and its outcome is spread, how much is slippage, how much is commission, how much is execution timing. `edge` (ADR-0017/0018) records observations and calibrates stated probabilities against realised outcomes; `probability` (ADR-0019) estimates win probability from that history. Neither decomposes a single trade's own cost structure. This milestone's task brief asks for exactly that: "an institutional-grade execution attribution engine that explains exactly where realised performance came from and where it was lost."

**Honesty check against the existing roadmap, done before writing any code** (mirroring ADR-0017/0018/0019's own precedent): `docs/05` §8's Documentation Completion Checklist names no "execution attribution" deliverable, and AC-05-1's 21 mandated capability items have no such entry either. This milestone is therefore a genuinely new analytical capability, not a pre-existing roadmap item being activated.

**Two genuine platform facts, discovered by reading `research.execution`/`paper.ledger`/`research.experiments` in full before any design work, resolve the module's entire architecture:**

1. **No `CostModel` value is persisted anywhere queryable.** `research.execution.CostModel` (spread, slippage, commission) exists only in the memory of whatever script constructs an `ExecutionSimulator`; `research.experiments.ExperimentRecord.execution_model_version` records only a version string, never the concrete numbers. `paper.session.PaperSession.cost_assumptions_ref` is a content-addressed reference, not the raw figures.
2. **No confirmed overnight-financing/swap rate exists for any broker this platform has evaluated** — `paper.ledger.record_swap_charge`'s own docstring states this directly; `swap`/`fee` are structural, never autonomously computed.

Given both facts, a module that tried to autonomously read `research`/`paper`'s own persisted records and reconstruct a cost breakdown would either fabricate the missing numbers or produce an empty, useless report. The honest resolution: this module's one input shape is an explicitly caller-assembled record — a caller who actually ran the backtest or paper session, and therefore knows these figures, supplies them. This is the identical "explicit input, never autonomously fetched" discipline `docs/08`'s `AccountState`/`PortfolioState` and `edge.observations`'s own Smart-Money-Concept/ORB fields already established (P-11).

**Why not inside `edge` or `probability`**: the task brief scopes this as a distinct engine ("Create a new module: `aurum_core.execution_analysis`"), and neither `edge` nor `probability` owns cost/execution-quality concepts — `edge.observations.EdgeObservation` has generic optional `slippage`/`spread` fields but no commission, no financing, no expected-vs-actual price breakdown, and no waterfall concept at all. A dedicated module is the same shape of decision made five times before at similar inflection points (`shadow`, `paper`, `challenger`, `edge`, `probability`).

## Decision

Add `aurum_core.execution_analysis` as a new module, owning **no new schema** — the identical schema-less precedent ADR-0019 (`probability`) already established, for the identical reason: every function is a pure reduction over an already-supplied `TradeExecutionRecord` list, never a query against any table this module owns.

**Responsibility**: per-trade cost attribution (`execution_costs.py` — expected/actual entry/exit, gross/net R, spread/slippage/commission/financing cost, total execution cost, execution efficiency %, edge retained %); a six-step decomposition waterfall with a disclosed residual (`attribution.py` — Expected Edge through Net Realised Edge, `timing_r` as the honest plug that makes the waterfall telescope exactly); execution-quality metrics (`quality.py`); eight conditioning dimensions and their reports (`filters.py`/`reports.py`); evidence grading delegated to `edge.evidence` (`validation.py`).

**Import permissions** (added to `docs/03` §4's matrix):

| Module | May import | Explicitly forbidden |
|---|---|---|
| `execution_analysis` | `common`, `edge` (direct; `allow_indirect_imports = "True"`, the identical structural exception `probability`'s own contract already needs, one hop further out) | everything else, directly — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `research`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger`, `probability` |

`edge` is imported for exactly one reason: reusing `edge.evidence.evaluate_evidence_status` (the same SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE grading logic `probability` already reuses) rather than reimplementing it a third time. This module does **not** consume `EdgeObservation` fields directly — its own input, `TradeExecutionRecord`, is a distinct, explicitly caller-assembled shape (Context, above). `execution_analysis` is deliberately forbidden from importing `probability` as well — the two are independent, sibling analytical modules over `edge`, neither depending on the other, keeping the dependency graph a simple fan-out rather than a chain.

**No AI, no ML, no randomness anywhere in this module** — every formula (gross/net R, expected edge, execution efficiency/edge retained %, the waterfall's telescoping identity, the coefficient-of-variation-based execution-stability index) is a well-defined, closed-form, deterministic calculation in exact `Decimal` arithmetic (ADR-0003/ADR-0010); no float conversion occurs anywhere in the computation path.

## Consequences

- `docs/03` §2's Mermaid module map gains an `EXECUTION_ANALYSIS` node with exactly one outgoing arrow, into `EDGE` (for evidence-grading reuse only), and no incoming arrow from any node.
- No new Alembic migration, schema, or database role is created by this milestone — `alembic heads` is unchanged from Milestone 18.
- `import-linter` gains one new contract: `execution_analysis may not directly import anything beyond common/edge` (20 contracts total).
- **No `CostModel`/financing values are ever autonomously discovered by this module** (Context) — every cost field on `TradeExecutionRecord` is optional and individually gradeable; a missing component contributes zero to any aggregate rather than being silently guessed at a non-zero magnitude.
- **Partial fills remain undecomposed** — `docs/11` §6 already discloses that this platform's own execution model does not simulate them; `TradeExecutionRecord.requested_size`/`.filled_size` exist for forward compatibility only.
- This milestone builds **no optimisation, no automatic parameter tuning, no strategy-logic change, and no execution/broker-behaviour change of any kind** — `execution_analysis` is a read-only analytical layer. Nothing in this platform's existing research → validation → shadow → paper → challenger → edge → probability pipeline is bypassed, modified, or reordered by this ADR.
- Future live-execution or AI-plane work remains entirely out of `execution_analysis`'s reach by construction (no import path to `api`/`ai_gateway`/`signals`/`pipeline`/`risk`/`research`/`paper`/any live-adjacent module) — the same structural, not merely documented, guarantee every prior analytical module in this platform already provides for its own domain.
