# ADR-0014 — Paper Trading Module

| Field | Value |
|---|---|
| ADR ID | ADR-0014 |
| Status | **Approved** |
| Date | 2026-07-13 |
| Amends | `docs/03-system-architecture.md` §2 (Module Map), §3 (Module Responsibilities and Schema Ownership), §4 (Import Dependency Rules) |
| Concerns | New module `aurum_core.paper`, new schema `paper`; Milestone 13 |

## Context

Milestone 12 built `shadow` — the same deterministic pipeline run against live-representative data, observation-only, never placing an order. The task that opens this milestone asks for the next, deeper capability directly: a fully simulated brokerage that actually **accepts, fills, cancels, and expires orders**, and a portfolio ledger that actually **tracks cash, equity, margin, and realised P&L** across a session.

**Honesty check against the existing roadmap, done before writing any code**: `docs/05` §8's Documentation Completion Checklist (the authoritative list of every still-required document) names no "paper trading" deliverable anywhere in its 18-item table, and AC-05-1's list of the 21 mandated capability items has no such entry either — the roadmap only names "shadow trading" (Phase 6/8) and "broker integration" (Phase 9, B-14, gated on `docs/23`, a go/no-go ADR that does not exist). `docs/15` §8.1's promotion state machine is `registered → validated → shadow → challenger → champion`, with no `paper` state. **Paper Trading is therefore a new capability this milestone introduces directly, not a pre-existing roadmap item this milestone activates** — the same honest disclosure this project has made every time a task-given milestone outran `docs/05`'s own sequencing (compare ADR-0013's own Context: shadow *was* named in Phase 6, this is stronger candour, not weaker discipline). It sits conceptually between Phase 6's shadow mode and Phase 9's broker integration, and satisfies neither's exit criteria.

**Why not an existing module**:

- `research` (§3): "Reads only snapshot manifests (DOC-04 §6), **never live tables**." Paper trading runs against live-representative data exactly like `shadow` — the same exclusion applies.
- `shadow` (§3, ADR-0013): "Never places an order, never publishes a signal, **never simulates a fill**." Paper trading's entire purpose is simulating fills — adding that to `shadow` would silently break the one guarantee ADR-0013 exists to make ("the one thing it structurally cannot do") and would retroactively weaken every claim already made about `shadow`'s safety.
- `signals` (§3): "Signal Publisher, live signal state machine, delivery adapters... approved published signal records." `signals` is reserved for real, eventually-live publication (NG-01: "No order execution or broker order routing... execution exists only inside the backtest simulator" — a phrase this ADR revisits below). Paper trading is not live publication, and building it inside `signals`' future schema would contaminate that module's real scope with a simulation concern before `signals` itself exists.

A dedicated module is the same shape of decision made three times before at similar module-map inflection points: `risk` (Milestone 4), `research` (Milestone 4), and `shadow` (Milestone 12) were each added as new schema-owning modules when an existing module's boundary didn't fit the new responsibility.

**On `docs/01`'s NG-01** ("No order execution or broker order routing (execution exists only inside the backtest simulator)"): this non-goal was written before `shadow` or `paper` existed and names only "the backtest simulator" as where execution lives. Paper trading adds a *second* place execution lives — still entirely internal to Aurum, still simulated, never a real broker connection, never real money. NG-01's substantive prohibition (no *broker* order routing, no real execution) is unchanged and unviolated; its descriptive clause ("execution exists only inside the backtest simulator") is now incomplete and should be read as "execution exists only inside Aurum's own simulators — the backtest engine and, as of Milestone 13, the paper broker — never via a real broker connection." This ADR records that reading rather than silently redefining NG-01's text.

## Decision

Add `aurum_core.paper` as a new module, owning a new schema `paper`.

**Responsibility**: drives the identical `pipeline.UltronCoordinator` (P-03: "one strategy/risk code path") over live-representative market data, exactly as `shadow` does, but with a `TradeSink` implementation (`PaperBroker`) that actually accepts/rejects/fills/cancels/expires simulated orders against DOC-11's existing deterministic fill model, and maintains an append-only portfolio ledger (cash, balance, equity, margin, realised/floating P&L, commission, fees, drawdown) and position history across the session. Never connects to a real broker, never routes an order outside this process, never carries real money — a fourth execution model alongside live (unbuilt), backtest (`research.execution.ExecutionSimulator`), and shadow (`shadow.runner.ShadowTradeSink`, a no-op).

**Import permissions** (added to `docs/03` §4's matrix):

| Module | May import | Explicitly forbidden |
|---|---|---|
| `paper` | `common`, `marketdata`, `intelligence`, `pipeline`, `strategies` (framework), `risk`, `registry`, `audit`, `research` | `api`, `ai_gateway`, `signals`, `shadow` |

Rationale for each permitted import — identical reasoning to `shadow`'s own (ADR-0013), plus one new one:
- `research` — reuses `research.execution`'s DOC-11 pure fill-rule functions (`try_fill_entry`, `resolve_open_position`, `apply_entry_cost`, `apply_exit_cost`, `price_decimal`, `CostModel`, `ResolutionCandle`, `PositionOutcome`, `EXECUTION_MODEL_VERSION`) directly, rather than re-deriving DOC-11's stop-priority/gap/entry rules a second time — the exact same "one source of truth for a shared mechanism" discipline `shadow` already established for `marketdata.providers.health`/`research.similarity`. These functions were made public (no leading underscore) in `research.execution` by this milestone specifically so `paper` has something legitimate to import, rather than reaching into another module's private names.
- `risk` — reuses `risk.sizing.margin_requirement` for margin computed at actual fill price (§ below), and `risk.account.AccountState`/`InstrumentMetadata`/`CostAssumptions` types so a paper session's evolving ledger state can be fed back into a `risk.RiskEvaluator` as a realistic (not static) account/portfolio snapshot for the *next* candidate — the first caller in this platform able to do so, because `paper` is the first persisted position-lifecycle ledger anywhere (see "Consequences" below).
- `marketdata`, `intelligence`, `pipeline`, `strategies` (framework), `registry`, `audit` — identical reasoning to `shadow`'s existing permissions for the same types.

**Explicitly forbidden `shadow`**: `paper` does not need `shadow`'s decision log, alerts, or health structures — it has its own, and importing `shadow` would create a dependency edge onto a module ADR-0013 explicitly declared has no importers ("No module may import `shadow`"). That invariant is preserved, not broken, by this ADR.

**No module may import `paper`.** Same reasoning as `shadow`: purely an outer orchestration/execution layer, never a dependency of anything it orchestrates.

**Schema ownership** (added to `docs/03` §3):

| Module | Responsibility | Owned schema | Writes | Notable rule |
|---|---|---|---|---|
| `paper` | Simulated brokerage (accept/reject/fill/cancel/expire orders), append-only portfolio ledger, position lifecycle, performance metrics, reports | `paper` | paper sessions, paper order/position/ledger event log (append-only) | Never places a real order, never routes outside this process, never carries real money. No imports from `api`, `ai_gateway`, `signals`, `shadow`; no module imports `paper` |

## Consequences

- `docs/03` §2's Mermaid module map gains a `PAPER` node (observes `PIPE`, `RES`, `RISK`, `MD`, `INTEL`; produces no arrow into `SIG` or any live-execution node — structurally identical isolation to `SHADOW`).
- A new Alembic migration (`0017`) creates schema `paper`, its own least-privilege Postgres role (`aurum_paper`, docs/02 P-10, SELECT/INSERT only — no UPDATE/DELETE grant exists, matching every other module), and its tables — additive only, touches no other module's schema.
- `import-linter` gains one new contract: `paper may not reach api/ai_gateway/signals/shadow`.
- **First persisted position-lifecycle ledger in this platform.** `docs/08` §5 explains at length why `risk.account.PortfolioState` is a caller-supplied snapshot rather than an auto-tracked ledger: "This platform also has no persisted position-lifecycle ledger anywhere... Inventing an auto-tracked, `risk`-owned position ledger now... would fabricate a capability this milestone was not asked to build." This milestone *is* asked to build exactly that capability — scoped to `paper`, not to `risk`. `risk.account.PortfolioState`'s own design, and `risk`'s own "never fetches a fact itself" discipline, are **unchanged** by this ADR: `paper` becomes a caller that can now construct a realistic, session-evolving `AccountState`/`PortfolioState` snapshot by reducing over its own ledger (instead of a static docs/08 §3.1 fixture), and pass it into the same, unmodified `DeterministicRiskEvaluator.evaluate(...)` interface every other caller already uses. `risk` itself gains no new capability, no new import, and no new autonomous behaviour.
- This milestone's "paper trading" is a fourth **execution model** (P-03), not a promotion-lifecycle state. It does not satisfy, resolve, or stand in for `docs/15` §7's "Shadow" validation stage, `docs/15` §8.1's `shadow`/`challenger`/`champion` states, or `docs/05`'s Phase 6/9 exit criteria — none of those documents are amended by this ADR, and none of B-04/B-05/B-12/B-14 is resolved (see the Milestone 13 completion report for the precise, per-blocker statement).
- Future live-execution work (Phase 9, broker integration) remains entirely out of `paper`'s reach by construction (no import path to `api`/`signals`/a broker adapter) — the same structural, not merely documented, guarantee `shadow` already provides.
