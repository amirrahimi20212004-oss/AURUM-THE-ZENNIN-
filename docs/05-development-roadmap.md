# /docs/05-development-roadmap.md

# Project Aurum — Development Roadmap

| Field | Value |
|---|---|
| Document ID | DOC-05 |
| Status | APPROVED-DRAFT |
| Version | 0.1.0 |
| Rule | A phase exits only when every exit criterion is checked and its listed test types run in CI. Blocked items (B-xx, DOC-01 §7) cannot be worked around with placeholders that pretend to function. |

Test type IDs (T-xx) per DOC-02 §4. No dates are committed — sequencing and gates only.

---

## 1. Phase Dependency Overview

```mermaid
flowchart TD
    P0[P0 Documentation] --> P1[P1 Repository and tooling]
    P1 --> P2[P2 Data foundation]
    P2 --> P3[P3 Deterministic analytics core]
    P3 --> P4[P4 Research spine:\nbacktester, risk engine, regime engine]
    P4 --> P5[P5 First strategy +\nperformance analytics = MVRS]
    P5 --> P6[P6 Live operation:\nshadow, then signals = MVLS]
    P6 --> P7[P7 AI Agent Plane +\nTemporal re-evaluation]
    P7 --> P8[P8 Learning:\nmistake intelligence, strategy lab,\nchampion/challenger shadow]
    P8 --> P9[P9 Broker integration +\nproduction hardening]
    B[(Blockers B-01..B-11\nresolved via docs in §8)] -.->|gate| P2
    B -.->|gate| P4
    B -.->|gate| P5
```

## 2. Phases

### Phase 0 — Documentation

Objective: complete the decision documents that make implementation unambiguous.
Deliverables: DOC-01…DOC-05 (this set) approved; Documentation Completion Checklist (§8) items authored per their listed deadlines; ADR log started.
Exit criteria:

- [ ] DOC-01…05 approved and versioned.
- [ ] Every §8 item marked "blocks P1/P2" exists and is approved.
- [ ] Every B-xx blocker has an owner and a target document.

Tests introduced: none (docs phase).
Failure condition: starting later phases with unresolved gate documents is a process violation — CI carries a checklist file that the phase gate job reads.

### Phase 1 — Repository and tooling setup

Objective: walking skeleton proving the architectural spine before any market logic.
Deliverables: monorepo per DOC-03; CI (lint, `mypy --strict`, import-linter mirroring DOC-03 §4); `packages/contracts` with event schemas (DOC-03 §5.2); Docker Compose stack (Postgres+Timescale, Redis, MLflow, Prometheus, Grafana); `common` (event bus, Clock interface, RealClock, typed time); `registry` and `audit` modules functional; pipeline skeleton emitting *No Trade* records with reproducibility fingerprints on bundled fixture candles; structured logging with correlation IDs; secrets handling pattern.
Depends on: P0.
Exit criteria:

- [ ] `make up && make test` green from clean clone.
- [ ] Skeleton run on fixtures produces persisted, fingerprinted No Trade records (AC-03-6).
- [ ] Import matrix and schema grants machine-verified (AC-03-1, AC-03-2).
- [ ] No placeholder module is reachable from pipeline configuration; unimplemented paths fail explicitly.

**Implementation status (Sprint 1 Milestone 1, 2026-07-10):** all four deliverables above are
implemented — see `apps/core/README.md` "Status" for the module-by-module breakdown. Boxes remain
unchecked deliberately: the implementation environment had no Docker/Postgres available, so
`make up && make test` and the schema-grant machine-verification have not been *observed* passing,
only reasoned through and statically verified (Black/Ruff/MyPy/import-linter all pass; the
DB-dependent tests skip with an explicit reason rather than reporting a false pass). Import-matrix
verification (AC-03-1) *is* independently confirmed — import-linter ran for real, 13/13 contracts
kept. Check these boxes only after `make up && make test` has actually been run to completion.

Tests introduced: T-UNIT, T-IMPORT, T-SCHEMA, first T-INT, first T-REPLAY (fixture skeleton).

### Phase 2 — Data foundation

Objective: trustworthy historical XAU/USD data through L0–L2.
Deliverables: **data adapter interface** + fixture/file adapter + first vendor adapter (gated by B-01); **historical data ingestion** (idempotent, resumable, DOC-04 §3) to the agreed depth (B-02, targets PD-04/PD-05); **candle generation** for 1m→D with lineage; integrity service with `verified/suspect/bad`; session service with DST-safe boundaries; spread capture if vendor provides bid/ask (B-03).
Depends on: P1; vendor decision record (§8).
Exit criteria:

- [ ] Full research period ingested; integrity report published; L2 candles `verified` for the period.
- [ ] Double-ingestion idempotency demonstrated (AC-04-1).
- [ ] Lineage walk decision→L0 on fixtures (AC-04-2) — using skeleton decisions.
- [ ] DST property tests over all transitions in period (AC-04-5).
- [ ] Vendor adapter swap test: fixture adapter and vendor adapter produce schema-identical L0.

Tests introduced: T-LINEAGE, T-PROP (candles/sessions), T-FAIL (data conditions of DOC-04 §11).

**Implementation status (Milestone 2, 2026-07-10):** data adapter interface, fixture/file adapter,
historical ingestion (idempotent, resumable), candle generation (1m/5m/15m/1h/4h — not "D", see
below), and integrity service (`verified`/`suspect`/`bad`) are implemented and verified against a
real PostgreSQL+TimescaleDB — see `apps/core/src/aurum_core/marketdata/README.md` and the Milestone 2
completion report. Boxes below remain unchecked deliberately:

- Full research period ingestion is not done — B-02 (purchasable history depth) is unresolved, and
  the only reachable adapter is the synthetic fixture one (B-01). "Full research period" has no
  answer until a real vendor is confirmed.
- L2 candles cannot become `verified` from any adapter registered today: the fixture adapter is
  P-11-tagged `synthetic`, structurally excluded from `verified`; the vendor adapter
  (`LondonStrategicEdgeAdapter`) is boundary-only and never returns data. Double-ingestion
  idempotency (AC-04-1) and the lineage walk (AC-04-2) **are** demonstrated, on fixtures, per this
  milestone's explicit instructions.
- Session service / DST-safe boundaries: **not implemented at all** — `docs/07-sessions-and-time.md`
  (B-08) does not exist; DST property tests (AC-04-5) accordingly do not exist either. This is a
  reported blocker, not a gap in this milestone's effort.
- Spread capture: not implemented — B-03 (bid/ask availability) is unresolved and no adapter in this
  milestone supplies bid/ask.
- Vendor adapter swap test: both adapters conform to the same `HistoricalMarketDataAdapter` protocol
  (proven) and the fixture adapter's actual data is exercised end-to-end; the vendor adapter's
  *data-shape* equivalence cannot be demonstrated because it cannot fetch any data (B-01).
- Daily (`"D"`) candles are out of scope this milestone: the daily-boundary convention (docs/04 §5)
  depends on the same unresolved vendor decision record.

### Phase 3 — Deterministic analytics core

Objective: the versioned computation layer strategies will consume.
Deliverables: **feature engine** framework (versioned, registered, lineage-stamped L3) with the initial indicator set required by the (not-yet-implemented) strategy specs; **MarketView** implementing the full behavioural contract (DOC-03 §6) including source-candle capture; **simulated clock** + historical event replayer emitting the same event types as live.
Depends on: P2.
Exit criteria:

- [ ] MarketView passes its complete test plan (AC-03-4); look-ahead audit harness operational in CI.
- [ ] Golden-file tests pin initial feature outputs on fixtures; version-bump workflow demonstrated.
- [ ] Replayer streams the research period through the skeleton pipeline deterministically (two runs byte-identical, AC-04-4).

Tests introduced: T-LOOKAHEAD, golden-file T-UNIT, expanded T-REPLAY.

### Phase 4 — Research spine: backtester, risk engine, regime engine

Objective: everything needed to evaluate a strategy honestly, before any strategy exists.
Deliverables: **event-driven backtester** (replayer + execution simulation per the fill-model doc, B-09) with experiment tracking (MLflow) and snapshot-manifest enforcement; **risk engine** — full structure (rule evaluation, approval/veto records, hash binding, risk-state ledger) with provisional PD-12 profile; sizing arithmetic implemented only if B-04/B-05 resolved, else the engine deterministically refuses approval (fail-closed, no fake sizing); **regime engine** v1 per regime-definitions doc (B-06), classifications persisted over the full research period.
Depends on: P3; fill-model, regime-definitions, risk-rules docs (§8).
Exit criteria:

- [ ] Backtest of a trivial *reference behaviour* (e.g., "never trade") over the research period: deterministic, fingerprinted, replayable. (This validates plumbing without inventing a strategy.)
- [ ] T-VETO adversarial suite green; publication without approval record structurally impossible.
- [ ] Regime stream published over full period with distribution report (no quality claim — descriptive only).
- [ ] Backtest/live parity harness runs (same events through both clock modes on fixtures) — T-PARITY baseline.

Tests introduced: T-VETO, T-PARITY, backtest-determinism T-REPLAY.

### Phase 5 — First strategy + performance analytics → **MVRS**

Objective: one strategy, specified then implemented then validated — the Minimum Viable Research System.
Deliverables: **first strategy implementation** (Trend Pullback assumed first — confirm) built 1:1 from its approved spec (B-07); **performance analytics**: expectancy, drawdown, hit rate, regime-conditional distributions, trade counts, all deterministic; full validation battery per the gates doc (B-11): in-sample/OOS, walk-forward, parameter perturbation, Monte Carlo (seeded), stress scenarios; generated validation report with "insufficient evidence" as a possible verdict.
Depends on: P4; strategy spec approved; promotion-gates doc.
Exit criteria:

- [ ] Two engineers/agents reading the spec independently would implement identical logic — checked via spec review sign-off before coding starts.
- [ ] Strategy runs only in its declared regimes; No Trade dominates as expected by spec.
- [ ] Validation report generated from experiment records, reproducible from manifests.
- [ ] Look-ahead audit green over strategy decisions; no profitability claim appears in any report template (P-14).

Tests introduced: strategy-level T-UNIT/T-PROP, validation-pipeline T-INT.

### Phase 6 — Live operation → **MVLS**

Objective: live data, shadow first, then published signals.
Deliverables: **live data adapter** (same vendor contract, streaming); live integrity/staleness/spread gating; **live signal state machine** (pending→active→stopped/target/expired/cancelled, DOC-03 §5.2) driven by market data; **dashboard** v1 (signal feed, risk panel, system health, regime panel; auth per B-13); alert delivery channel (B-12); shadow mode (full pipeline, no publication, segregated records).
Depends on: P5; alert-delivery and auth docs; observability/runbooks doc.
Exit criteria:

- [ ] ≥ 4 weeks clean shadow: zero risk violations, zero replay mismatches, all halts correct (T-FAIL conditions exercised in staging).
- [ ] Weekly scheduled live-sample T-REPLAY operational.
- [ ] Every DOC-03 §10 failure condition demonstrated in staging (AC-03-7).
- [ ] Restore drill passed (AC-04-7).
- [ ] Then: live publication enabled for exactly one validated strategy.

Tests introduced: T-FAIL full suite, live T-PARITY (shadow window replays).

### Phase 7 — AI Agent Plane + Temporal re-evaluation

Objective: attach interpretation, without touching numbers.
Deliverables: `ai_gateway` with prompt versioning, cost/latency capture, redaction; Devil's Advocate (structured objections), News Summariser, User Communicator per the AI I/O schemas doc; deterministic hold-rules consuming objection enums (configured, audited); **Temporal decision gate** (PD-11): adopt only if durable multi-day workflows (promotion campaigns, shadow orchestration) demonstrably exceed the state machine — recorded as an ADR either way.
Depends on: P6.
Exit criteria:

- [ ] T-SCHEMA proves AI-writable schemas contain no decision-path numerics (AC-03-5).
- [ ] LLM outage in staging: pipeline proceeds, advisory recorded `unavailable` (DOC-03 §7.4).
- [ ] Prompt templates carry P-14 constraint text (prompt-template tests).
- [ ] Temporal ADR written.

Tests introduced: AI contract T-SCHEMA, gateway T-INT.

### Phase 8 — Learning systems

Objective: close the loop from outcomes to better candidates — under human control.
Deliverables: **mistake intelligence**: deterministic decision-quality checks + AI mistake classification (fixed taxonomy) + 2×2 records (P-12); strategy health monitoring and drift detection against validation baselines; **adaptive strategy laboratory**: hypothesis documents (AI-proposed, human-approved) → candidate strategy versions → full validation battery; champion/challenger with **shadow trading** for challengers; controlled promotion and automatic rollback rules per gates doc; remaining three strategies enter through this same pipeline as specs are approved (B-07, B-08).
Depends on: P7; mistake-taxonomy section of AI I/O doc.
Exit criteria:

- [ ] Every closed signal receives both quality axes; unclassifiable cases queue for review, never default.
- [ ] A challenger has completed a full shadow campaign with segregated records.
- [ ] Rollback demonstrated in staging (health breach → automatic demotion → alert).
- [ ] No path exists for a hypothesis to reach live without human approval + full validation (NG-06).

Tests introduced: learning-pipeline T-INT, rollback T-FAIL.

### Phase 9 — Broker integration + production hardening

Objective: optional execution layer and operational maturity.
Deliverables: **broker integration** (read-only account link first; order routing only after a separate go/no-go ADR — B-14) — this retires NG-01 only by explicit decision, not drift; **production hardening**: warm standby evaluation, key rotation drills, dependency/image scanning gates, load/latency verification, prop-firm rule profiles, retention policy ADR.
Depends on: P8; broker docs (B-04, B-14).
Exit criteria:

- [ ] If execution enabled: every executed order traces to a published signal + approval record; T-VETO extended to order paths.
- [ ] Incident runbooks exercised; Sev-1 drill completed.
- [ ] Security review of broker credentials path.

Tests introduced: execution-path T-VETO/T-FAIL extensions.

## 3. Cross-Phase Rules

- Blockers gate phases; they never gate documentation of alternatives. Writing the fill-model doc (B-09) can proceed in parallel with P1–P3.
- A test type, once introduced, runs in CI forever; phase exits are cumulative.
- No phase may implement a "temporary" violation of DOC-02 principles to hit a gate.
- Strategy modules beyond the first enter at Phase 8 discipline regardless of when their specs are approved.

## 4. Explicit Non-Goals of This Roadmap

- No calendar dates or effort estimates — sequencing and gates only; estimates belong in project tracking, not in a versioned gate document.
- No parallel "fast path" to live signals that skips shadow (the 4-week gate is not compressible by decision of P-08 posture).
- No commitment that all four strategies reach live — each independently earns promotion or does not (a validated "insufficient evidence" outcome is a success of the system).
- No profitability milestones anywhere (P-14).

## 5. Failure Conditions (roadmap-level)

- A phase gate failing repeatedly triggers scope review, not gate softening.
- Discovery of a P-02/P-05 violation in any later phase reopens the phase that owned the mechanism, and the affected strategy/component is disabled meanwhile.
- Vendor withdrawal (B-01 dependency) mid-project: adapter replaceability (PD-09) is the designed mitigation; research artifacts referencing old manifests remain valid history but new validation reruns on new-vendor manifests are required before further promotions.

## 6. Unresolved Decisions (roadmap-scoped)

- Which strategy is implemented first in P5 (Trend Pullback assumed — confirm).
- Shadow duration: 4 weeks is the working minimum; the promotion-gates doc (B-11) may lengthen it.
- Whether MVLS includes AI advisory (currently: Phase 7, i.e. post-MVLS) — confirm this ordering is acceptable.
- Hosting target for staging/prod (affects P6 entry).
- All B-01…B-14 as registered in DOC-01 §7.

## 7. Acceptance Criteria for This Document

- [ ] AC-05-1: All 21 mandated capability items appear in exactly one owning phase (verified against the list: documentation; repository/tooling; data adapter interface; historical ingestion; candle generation; feature engine; MarketView; simulated clock; event-driven backtester; risk engine; regime engine; first strategy; performance analytics; live data adapter; live signal state machine; dashboard; AI Agent Plane; mistake intelligence; adaptive strategy laboratory; shadow trading; broker integration; production hardening).
- [ ] AC-05-2: Every phase lists depends-on, exit criteria, and tests introduced.
- [ ] AC-05-3: Every blocker B-01…B-14 gates at least one phase or checklist item.
- [ ] AC-05-4: Temporal decision explicitly appears in Phase 7 (PD-11).
- [ ] AC-05-5: The Documentation Completion Checklist (§8) covers every unresolved blocker with a target document.

## 8. Documentation Completion Checklist

Every document still required before strategy implementation (Phase 5) begins, plus later-phase documents shown for completeness. "Gate" = the phase that cannot start/exit without it.

### Blocking strategy implementation (must be approved before Phase 5 coding)

| # | Document | Resolves | Gate |
|---|---|---|---|
| 1 | `docs/06-vendor-decision-record.md` — vendor evaluation matrix, licensing, purchasable depth, bid/ask availability, daily-candle boundary convention | B-01, B-02, B-03 | P2 |
| 2 | `docs/07-sessions-and-time.md` — session definitions, DST cases, Opening Drive session definition | B-08 (+DOC-04 §5 note) | P2 (sessions), P5 (Opening Drive spec dependency) |
| 3 | `docs/08-broker-and-account-model.md` — contract specs, quote basis, account/sizing model, currency | B-04, B-05 | P4 (risk sizing) |
| 4 | `docs/09-risk-rules.md` — final deterministic rule set from PD-12 defaults; prop-firm profile placeholder structure | B-05 (with #3) | P4 |
| 5 | `docs/10-regime-definitions.md` — approved regime taxonomy configuration (activates ADR-0002's ten-regime, two-tier scheme), validated RP parameter values, regime reason codes, validation evidence references, per-regime activation status (Tier A active / Tier B disabled). Does not restate DOC-17's engine architecture. | B-06 | P4 |
| 6 | `docs/11-backtest-execution-model.md` — spread source, slippage, stop/limit fill rules, parity tolerance | B-09 | P4 |
| 7 | `docs/12-news-blackout-rules.md` — event classes, tiers, windows; calendar vendor | B-10 | P4 |
| 8 | `docs/13-strategy-spec-template.md` — mandatory template (regimes, conditions, invalidation, stop/target rules, parameters + ranges, required data, validation criteria) | prerequisite for B-07 | P5 |
| 9 | `docs/14-strategy-trend-pullback.md` | B-07 | P5 |
| 10 | `docs/24-strategy-failed-breakout.md` (renumbered from displaced `docs/15` per ADR-0001) | B-07 | P5/P8 |
| 11 | `docs/25-strategy-opening-drive.md` (requires #2; renumbered from displaced `docs/16` per ADR-0001) | B-07, B-08 | P5/P8 |
| 12 | `docs/26-strategy-range-reversion.md` (renumbered from displaced `docs/17` per ADR-0001) | B-07 | P5/P8 |
| 13 | `docs/27-validation-and-promotion-gates.md` — min trades, OOS tolerance, walk-forward/robustness/Monte Carlo criteria, holdout policy, shadow duration, rollback triggers (renumbered from displaced `docs/18` per ADR-0001) | B-11 | P5 |

### Blocking live operation (before Phase 6 exit)

| # | Document | Resolves | Gate |
|---|---|---|---|
| 14 | `docs/19-observability-and-runbooks.md` — metrics, alerts, dashboards, Sev definitions, halt/recovery and restore runbooks | DOC-02 §6 note | P6 |
| 15 | `docs/20-auth-and-user-model.md` | B-13 | P6 |
| 16 | `docs/21-alert-delivery.md` | B-12 | P6 |

### Blocking later phases

| # | Document | Resolves | Gate |
|---|---|---|---|
| 17 | `docs/22-ai-io-schemas.md` — full read/write contracts per agent role, prompt versioning policy, mistake taxonomy | AI plane detail | P7, P8 |
| 18 | `docs/23-broker-integration-and-live-execution-governance.md` — broker selection criteria, unverified-facts disclosure, live-execution prerequisites, deployment stages, absolute prohibitions, and a go/no-go checklist with human sign-off (written, Milestone 15; filename corrected from the originally-reserved `docs/23-broker-integration-decision.md` — see that document's §10; a future ADR records the actual broker decision once this checklist is completed) | B-14 (further informed, not resolved) | P9 |

Strategy implementation begins only when items 1–9 and 13 are approved (items 10–12 may follow per-strategy). Until then, Phases 1–4 provide the entire deterministic substrate with no strategy content.

---
*End of DOC-05.*
