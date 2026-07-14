# ADR-0015 — Champion-Challenger Research Laboratory

| Field | Value |
|---|---|
| ADR ID | ADR-0015 |
| Status | **Approved** |
| Date | 2026-07-14 |
| Amends | `docs/03-system-architecture.md` §2 (Module Map), §3 (Module Responsibilities and Schema Ownership), §4 (Import Dependency Rules) |
| Concerns | New module `aurum_core.challenger`, new schema `challenger`; Milestone 14 |

## Context

Milestones 12 and 13 built `shadow` (observation-only pipeline orchestration) and `paper` (a simulated brokerage with a real ledger) — two execution tiers beneath live trading, both structurally forbidden from ever placing a real order. The task that opens this milestone asks for a different kind of capability: not a new execution tier, but the scientific-experimentation *governance layer* that must sit above `research` and decide, deterministically and never autonomously, whether a proposed strategy-parameter variation deserves to become the new accepted configuration for a strategy.

**Honesty check against the existing roadmap, done before writing any code**: `docs/05` §8's Documentation Completion Checklist names no "champion-challenger" deliverable. `docs/15` §8.1's own promotion state machine — `registered → validated → shadow → challenger → champion` — has named `challenger` and `champion` as valid *states* since it was written (Milestone 3), and `registry.record_strategy_state_event`'s `validation_status` enum has carried both string values as legal since Milestone 5's Strategy Registry. **No prior milestone ever built the mechanism that decides when a strategy earns either label.** This milestone builds exactly that mechanism, for the first time — activating two roadmap-reserved vocabulary words, not inventing new ones out of roadmap sequence (a stronger, more conservative claim than ADR-0013/ADR-0014 could honestly make for "shadow"/"paper," which were not named at all).

**Why not an existing module**:

- `research` (§3): owns hypothesis registration, the experiment tracker, the backtest engine, and the validation/promotion gates — but deliberately has no concept of "a strategy's currently accepted configuration" or "exactly one parameter changed relative to what." Adding a champion/challenger data model to `research` would conflate "how do we test one configuration" (already `research`'s job, unchanged) with "which configuration is the accepted one, and what changed" (a new, distinct concern).
- `registry` (§3): "stdlib+common-only" — it already stores the *labels* (`validation_status="challenger"/"champion"` on a `StrategyStateEvent`) but is structurally forbidden from importing `research` or reasoning about validation reports, backtests, or eligibility. It remains the ledger of record for a strategy's operational state; this module writes to it through its own existing, unmodified function, never around it.
- `shadow`/`paper` (§3, ADR-0013/ADR-0014): execution tiers. This module never launches either — see "Decision" below for the structural guarantee.

A dedicated module is the same shape of decision made four times before at similar module-map inflection points: `risk`/`research` (Milestone 4), `shadow` (Milestone 12), and `paper` (Milestone 13) were each added as new schema-owning modules when an existing module's boundary didn't fit the new responsibility.

## Decision

Add `aurum_core.challenger` as a new module, owning a new schema `challenger`.

**Responsibility**: manages `Champion`/`Challenger` records (a champion is an immutable, versioned parameter set for one strategy; a challenger varies exactly one named parameter from its parent champion — structurally enforced, not merely checked), a challenger's own experiment lifecycle, and an orchestration layer (`run_challenger_validation`) that drives a challenger through backtest, walk-forward, robustness, validation gates, research-progression promotion gates, and two new Shadow/Paper structural-eligibility checks — reusing every `research.*` primitive directly, adding no new statistics, gate math, or fill rules. Produces champion-vs-challenger comparison reports (structured data only, no AI-written conclusions) and a binary `PROMOTION_RECOMMENDED`/`DO_NOT_PROMOTE` recommendation. **Never promotes automatically**: the one function able to insert a new champion after the initial seed (`promote_challenger`) structurally requires both an already-recorded `PROMOTION_RECOMMENDED` decision and a non-empty human identity argument, and is never called by any other function in this package.

**Import permissions** (added to `docs/03` §4's matrix):

| Module | May import | Explicitly forbidden |
|---|---|---|
| `challenger` | `common`, `intelligence`, `registry`, `risk`, `strategies` (framework), `research` | `api`, `ai_gateway`, `signals`, `shadow`, `paper`, `pipeline` |

Rationale for each permitted import:
- `research` — the entire point of this module is orchestrating `research.hypotheses`/`.experiments`/`.backtest`/`.walkforward`/`.robustness`/`.gates`/`.validation`/`.promotion`/`.metrics` by direct call, never re-deriving any of it.
- `risk` — `run_challenger_validation` accepts a caller-supplied `RiskEvaluator` (the same "explicit, no default" discipline `research.backtest.run_backtest` already requires) and passes it straight through to `research.backtest`; `challenger` itself performs no risk computation.
- `strategies` (framework only, never a concrete strategy package) — `run_challenger_validation` accepts a caller-supplied `StrategyInterface` instance, exactly mirroring `research.backtest.run_backtest`'s own "strategy specifics are always caller-supplied" pattern. This module never imports `strategies.trend_pullback`/`.failed_breakout`/`.opening_drive` — it has no reason to know any concrete strategy exists.
- `intelligence` — session/regime label resolution for comparison-report breakdowns (`intelligence.sessions.classify_session`, `intelligence.get_regime_record_by_ref`), the identical, unchanged reuse `research.reports`/`shadow`/`paper` already make of these functions.
- `registry` — reuses `record_strategy_state_event`/`get_latest_strategy_state` exactly as they already exist; this module registers no new global parameter and adds no new valid enum value (`"challenger"`/`"champion"` were already legal).

**Explicitly forbidden `shadow`/`paper`/`pipeline`**: this module never launches a shadow or paper session and never drives the coordinator directly — `research.backtest.run_backtest` already wraps `pipeline.UltronCoordinator` internally, so `challenger` needs no direct `pipeline` import at all. Forbidding `shadow`/`paper` is a structural guarantee, not a convention: "Shadow Eligibility"/"Paper Eligibility" (§ below) are pure, no-launch readiness checks computed entirely from already-computed research artifacts and registry state, never by reading or writing either module's own session data.

**No module may import `challenger`.** Same reasoning as `shadow`/`paper`: purely a governance/orchestration layer, never a dependency of anything it orchestrates.

**Schema ownership** (added to `docs/03` §3):

| Module | Responsibility | Owned schema | Writes | Notable rule |
|---|---|---|---|---|
| `challenger` | Champion-Challenger Research Laboratory: champion/challenger records, single-variable enforcement, experiment lifecycle, validation-pipeline orchestration, comparison reports, promotion recommendation | `challenger` | champions, challengers, challenger event log (append-only) | Never modifies a live strategy, never starts a shadow/paper session, never promotes automatically. No imports from `api`, `ai_gateway`, `signals`, `shadow`, `paper`, `pipeline`; no module imports `challenger` |

## Consequences

- `docs/03` §2's Mermaid module map gains a `CHALLENGER` node (observes `RES`, `RISK`, `INTEL`, `REG`; produces no arrow into `SIG`, `SHADOW`, `PAPER`, or any live-execution node).
- A new Alembic migration (`0018`) creates schema `challenger`, its own least-privilege Postgres role (`aurum_challenger`, docs/02 P-10, SELECT/INSERT only) and its tables — additive only, touches no other module's schema.
- `import-linter` gains one new contract: `challenger may not reach api/ai_gateway/signals/shadow/paper`.
- **Activates, for the first time, roadmap vocabulary that has sat unused since Milestone 3/5**: `docs/15` §8.1's `challenger`/`champion` promotion states and `registry.record_strategy_state_event`'s matching enum values now have a real producer. `docs/15` §8.1's own state machine, `docs/27`'s numeric gates, and `research.promotion`'s four-outcome verdict are all **unchanged** — this module is a new *caller* of that existing machinery, not a revision of it.
- **A genuine, small fix to `research.validation`'s calling convention this milestone required**: `run_challenger_validation` needs a `holdout_dataset_manifest_id` distinct from the family's main `dataset_manifest_id`, because `research.validation.check_contamination` already flags any family whose non-holdout partitions share the holdout partition's own manifest id (the same manifest-scoped boundary `research.snapshots.assert_not_holdout` already enforces one level down, and the exact pattern `test_research_validation.py`'s own contamination fixtures already use). `research.validation`/`research.snapshots` themselves are unchanged — this is a calling-convention requirement on `challenger`'s own new orchestration function, not a change to existing behaviour.
- This milestone's "Shadow Eligibility"/"Paper Eligibility" checks are new, structural, no-launch readiness assessments — they do not and cannot start a shadow or paper session (no import path exists), and they resolve none of B-12 (alert delivery) or B-14 (broker integration).
- No blocker (B-01/B-03/B-04/B-05/B-06/B-07/B-09/B-10/B-11/B-12/B-14) is resolved by this ADR — see the Milestone 14 completion report for the precise, per-blocker statement.
