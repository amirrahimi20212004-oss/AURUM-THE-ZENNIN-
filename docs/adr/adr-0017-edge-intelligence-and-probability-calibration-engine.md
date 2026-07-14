# ADR-0017 — Edge Intelligence and Probability Calibration Engine

| Field | Value |
|---|---|
| ADR ID | ADR-0017 |
| Status | **Approved** |
| Date | 2026-07-15 |
| Amends | `docs/03-system-architecture.md` §2 (Module Map), §3 (Module Responsibilities and Schema Ownership), §4 (Import Dependency Rules) |
| Concerns | New module `aurum_core.edge`, new schema `edge`; Milestone 16 |

## Context

Milestones 1–15 built a complete deterministic pipeline (market data → features → regime → strategies → ranking → risk → research validation → shadow/paper/challenger) but no module dedicated to asking, scientifically, *how good is a trading setup's own stated probability estimate, and how strong and stable is its edge* — `research.metrics`/`paper.metrics`/`shadow.metrics` each compute descriptive trade statistics for their own execution model, but none of them compute calibration (predicted-vs-observed probability agreement) at all, and none is a dedicated, cross-cutting observation ledger every completed trade — from any source — could feed.

**Honesty check against the existing roadmap, done before writing any code** (mirroring every prior milestone's own precedent, e.g. ADR-0013/ADR-0014's Context sections): `docs/05` §8's Documentation Completion Checklist names no "edge intelligence" or "probability calibration" deliverable anywhere in its 18-item table, and AC-05-1's 21 mandated capability items have no such entry either. This milestone is therefore a genuinely new research capability, not a pre-existing roadmap item being activated.

**A significant portion of the fields the task brief asks this module to store have no computation anywhere in this codebase.** `docs/17` (Market Regime Engine) and `docs/18` (Feature Engine) — read in full before any design work, per the task brief's own instruction — define a closed feature catalogue (structure, trend, momentum, volatility, liquidity, sessions, regime) that does **not** include order blocks, fair value gaps, SMT divergence, liquidity sweeps, premium/discount zones, or equal highs/lows; `strategies.opening_drive` (the only ORB-adjacent strategy that exists, `docs/25`, Milestone 8) is a different, single-window session-anchored drive/trigger detector, not a multi-timeframe classical Opening-Range-Breakout classifier with breakout/retest/false-breakout/confirmation/rejection vocabulary. Building new detectors for any of these would be exactly the "invent behaviour" / "silently change existing architecture" the task brief's own instructions prohibit. This ADR's resolution: every such field is **explicitly caller-supplied and optional** on `EdgeObservation` — this module records what it is told, never what it infers, mirroring `docs/08`'s own precedent for `AccountState`/`PortfolioState` (facts this platform cannot yet autonomously derive are modelled as explicit inputs, not fabricated).

**Why not an existing module**: `research`/`paper`/`shadow` each already own a specific *execution model* (backtest, simulated brokerage, observation-only pipeline run) and their own metrics scoped to it; none is a natural home for a cross-cutting, execution-model-agnostic observation ledger, and forcing this capability into any one of them would tie a genuinely general research concept to one particular execution model's schema and lifecycle. A dedicated module is the same shape of decision made five times before at similar inflection points (`risk`/`research`, Milestone 4; `shadow`, Milestone 12; `paper`, Milestone 13; `challenger`, Milestone 14).

## Decision

Add `aurum_core.edge` as a new module, owning a new schema `edge`.

**Responsibility**: records every completed trade as an immutable `EdgeObservation` (`observations.py`) and computes deterministic probability-calibration statistics (`calibration.py`), edge/robustness metrics (`metrics.py`), and structured, recommendation-free reports (`reports.py`) over already-recorded observations. Registers a closed ORB research vocabulary (`orb.py`) as a first-class, named setup category — not an executable detector.

**Import permissions** (added to `docs/03` §4's matrix):

| Module | May import | Explicitly forbidden |
|---|---|---|
| `edge` | `common` | everything else — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `research`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger` |

This is deliberately the most restrictive import list of any module in this platform (matching `registry`/`audit`'s own "stdlib+common-only" precedent, not `research`/`shadow`/`paper`/`challenger`'s broader lists): `edge` never fetches a fact itself, it only records facts a caller already has in hand. **No module currently imports `edge`** — wiring automatic observation-recording into `research.execution`/`paper.broker`'s live trade-completion path is a deliberate, disclosed follow-up decision for a future milestone, not something this ADR does quietly (see `edge/observations.py`'s own module docstring for the full reasoning).

**Schema ownership** (added to `docs/03` §3):

| Module | Responsibility | Owned schema | Writes | Notable rule |
|---|---|---|---|---|
| `edge` | Edge Intelligence and Probability Calibration Engine: append-only trade observations, deterministic calibration/edge/robustness metrics, recommendation-free reports | `edge` | edge observations (append-only) | Never generates a trade, never executes, never modifies strategy logic, never promotes anything. No imports beyond `common`; no module imports `edge` |

**No AI, no ML, no randomness anywhere in this module** — every statistic (including Expected/Maximum Calibration Error, Brier score, Sharpe/Sortino, Kelly fraction, risk-of-ruin) is a well-known, closed-form, deterministic formula computed in exact `Decimal` arithmetic (ADR-0003/ADR-0010); no float conversion occurs anywhere in the computation path (`statistics.pstdev`, which converts through `float`, is deliberately not used — population standard deviation is computed in pure `Decimal` instead). Composite scores this module invents itself (Confidence Score, Edge Score, Consistency Score, Robustness Score, Edge Stability Score) are precisely defined in their own docstrings as this module's own descriptive indices, not external or validated standards — the identical disclosed-non-standard treatment `challenger.comparison`'s calibration ratio/stability summary already received in Milestone 14.

## Consequences

- `docs/03` §2's Mermaid module map gains an `EDGE` node with no outgoing arrow to any other `aurum_core` node and no incoming arrow from any other node — a genuine leaf, structurally isolated in both directions.
- A new Alembic migration (`0021`) creates schema `edge`, its own least-privilege Postgres role (`aurum_edge`, docs/02 P-10, SELECT/INSERT only — no UPDATE/DELETE grant), and one table (`edge_observations`) — additive only, touches no other module's schema.
- `import-linter` gains one new contract: `edge is common-only`.
- **Every future optimisation this platform ever builds must be explainable, traceable, and reference the observations that produced it** (task brief's own "Scientific Rules") — `edge_observations`' append-only, immutable design (no update/delete function exists anywhere in `observations.py`) is what makes that traceability durable: an observation can never be revised or erased, only superseded by a new one elsewhere.
- This milestone builds **no optimisation engine, no automatic parameter tuning, no automatic promotion, and no strategy-logic change of any kind** — `edge` is evidence collection only. Nothing in this platform's existing research → validation → shadow → paper → challenger pipeline is bypassed, modified, or reordered by this ADR.
- Future live-execution or AI-plane work remains entirely out of `edge`'s reach by construction (no import path to `api`/`ai_gateway`/`signals`/`pipeline`/any live-adjacent module) — the same structural, not merely documented, guarantee `shadow`/`paper`/`challenger` already provide for their own domains.
