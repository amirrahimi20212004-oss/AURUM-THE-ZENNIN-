# ADR-0013 — Shadow Trading Module

| Field | Value |
|---|---|
| ADR ID | ADR-0013 |
| Status | **Approved** |
| Date | 2026-07-13 |
| Amends | `docs/03-system-architecture.md` §2 (Module Map), §3 (Module Responsibilities and Schema Ownership), §4 (Import Dependency Rules) |
| Concerns | New module `aurum_core.shadow`, new schema `shadow`; Milestone 12 |

## Context

`docs/05` Phase 6 names "shadow mode (full pipeline, no publication, segregated records)" as a P6 deliverable, alongside the live signal state machine, dashboard v1, and alert delivery channel — none of which this milestone builds (out of scope: no broker execution, no live trading, no notifications, no frontend). `docs/03`'s existing module map has no module whose responsibility is "run the deterministic pipeline against live data, observe it, and record everything, without publishing anything." The two modules that might seem adjacent are the wrong home for it:

- `research` (§3): "Reads only snapshot manifests (DOC-04 §6), **never live tables**." Shadow trading is defined by touching live/near-live data — putting it in `research` would violate that module's own stated invariant.
- `signals` (§3): "Signal Publisher, live signal state machine, delivery adapters... approved published signal records, signal lifecycle state, publication records." Shadow trading in this milestone's sense explicitly never publishes anything — building it inside `signals` would either contaminate that module's future live-publishing schema with observation-only concerns, or require `signals` to grow a whole "not actually publishing" mode before its own real scope (live publication) is ready.

A dedicated module is the same shape of decision this project has made twice before at similar module-map inflection points: `risk` (Milestone 4) and `research` (Milestone 4) were both added as new schema-owning modules when an existing module's boundary didn't fit the new responsibility.

## Decision

Add `aurum_core.shadow` as a new module, owning a new schema `shadow`.

**Responsibility**: orchestrates the exact same deterministic pipeline (`pipeline.UltronCoordinator`) against live (or live-representative) market data, using `common.clock.RealClock` (docs/03 §5.1's already-specified "live/shadow" clock implementation), and records every candidate, veto, approval, regime classification, feature snapshot, provider/latency fact, validation result, and promotion recommendation the run produces. Never submits a broker order, never publishes a signal, never simulates a fill — the one thing it structurally cannot do is anything `signals` or a broker adapter would eventually do.

**Import permissions** (added to `docs/03` §4's matrix):

| Module | May import | Explicitly forbidden |
|---|---|---|
| `shadow` | `common`, `marketdata`, `intelligence`, `pipeline`, `strategies` (framework), `risk`, `registry`, `audit`, `research` | `api`, `ai_gateway`, `signals` |

Rationale for each permitted import:
- `marketdata` — Part D's operational monitoring (provider uptime/latency/missing/late candles) reuses `marketdata.providers.health`/`.latency`/`.streaming` directly; `pipeline` already has this same permission, so `shadow` (which orchestrates a pipeline-shaped run) needs no less.
- `pipeline` — constructs and drives `UltronCoordinator` exactly as `research.backtest`/`pipeline.replay_runner` already do; reuses `TradeSink` (a `shadow`-owned implementation that only records, never fills or executes).
- `research` — Part F's historical comparison reuses `research.similarity.find_similar_samples` directly rather than reimplementing feature-distance scoring; `shadow` sits one further layer above `pipeline` than `research` already does, exactly mirroring how `research` itself sits one layer above `pipeline`.
- `strategies` (framework), `risk`, `intelligence`, `registry`, `audit` — identical reasoning to `pipeline`'s and `research`'s existing permissions for the same types (`SetupCandidate`, `RiskDecision`, `RegimeRecord`, versioned config, the append-only audit trail).

**Explicitly forbidden**: `api` (no frontend/UI wiring this milestone), `ai_gateway` (no AI role in any shadow decision, P-04), `signals` (shadow never publishes — importing `signals` would create exactly the coupling this ADR's Context section rejects).

**No module may import `shadow`.** `pipeline`, `research`, `risk`, `intelligence`, `marketdata` are unchanged and remain unaware `shadow` exists — `shadow` is purely an outer orchestration/observation layer, never a dependency of anything it orchestrates.

**Schema ownership** (added to `docs/03` §3):

| Module | Responsibility | Owned schema | Writes | Notable rule |
|---|---|---|---|---|
| `shadow` | Shadow-mode pipeline orchestration, decision/event log, operational monitoring, alerts, health/dashboard data structures, historical comparison references | `shadow` | shadow sessions, shadow decision/event log (append-only), alerts | Never places an order, never publishes a signal, never simulates a fill. No imports from `api`, `ai_gateway`, `signals` |

## Consequences

- `docs/03` §2's Mermaid module map gains a `SHADOW` node (observes `PIPE`, `RES`, `MD`, `RISK`, `INTEL`; produces no arrow into `SIG` or any live-execution node).
- A new Alembic migration creates schema `shadow`, its own least-privilege Postgres role (`aurum_shadow`, docs/02 P-10), and its tables — additive only, touches no other module's schema.
- `import-linter` gains new contracts: `shadow may not reach api/ai_gateway/signals` (mirroring the existing `research may not reach api/ai_gateway` contract, extended with `signals`).
- This milestone's "shadow trading" is **observation-only** (no money, no orders, no live positions) — a narrower, safer concept than `docs/15` §7's "Shadow" validation stage ("does it survive the present? Full pipeline, no publication, duration per `docs/27`"), which is a pre-promotion gate requiring a genuinely live-ready risk evaluator against a real account. This ADR's `shadow` module does not resolve, satisfy, or stand in for that stage — see `docs/19` §1 for the explicit reconciliation.
- Future live-execution work (Phase 9, broker integration) remains entirely out of `shadow`'s reach by construction (no import path to `api`/`signals`/a broker adapter) — a structural, not merely documented, guarantee, the same enforcement mechanism P-05 already uses for the Risk Engine veto.
