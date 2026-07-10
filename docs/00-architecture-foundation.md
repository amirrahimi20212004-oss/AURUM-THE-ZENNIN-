# PROJECT AURUM — Architectural Foundation v0.1

**Status:** DRAFT — for review
**Author role:** Lead Software Architect / Project-Planning Lead
**Date:** 2026-07-10
**Scope of this document:** Architecture and planning only. No production code. No strategy rules are decided here. Anything marked **[ASSUMPTION]** or **[DECISION NEEDED]** is not final.

---

## 1. Project Vision

Project Aurum is a deterministic, auditable trading-signal platform for XAU/USD that separates **computation** from **interpretation**. Deterministic code owns every number: prices, candles, indicators, structure, regime inputs, strategy conditions, position sizing, risk limits, and statistics. AI agents own only language: explanation, counterargument, news synthesis, hypothesis generation, and mistake classification. Every signal the system publishes can be replayed bit-for-bit from recorded inputs, every strategy is independently versioned and validated through a fixed promotion pipeline, and "No Trade" is a first-class output. The platform learns by classifying decision quality separately from outcome quality — it never confuses a losing trade with a mistake, and it never promises profit.

## 2. Project Goals

- **G1 — Deterministic core.** All market data processing, strategy evaluation, sizing, and risk checks are pure, versioned, deterministic code with identical behaviour in backtest and live modes.
- **G2 — Single source of strategy truth.** One strategy implementation runs in historical backtests, walk-forward tests, shadow trading, and live signal generation. No parallel "live rewrite."
- **G3 — Full auditability and replay.** Every decision (including No Trade) is reconstructable from persisted inputs: data snapshot reference, strategy version, config version, regime state, risk state.
- **G4 — Governed strategy lifecycle.** Strategies move draft → backtested → validated → shadow → live → (demoted/rolled back) through explicit, recorded gate criteria.
- **G5 — Risk Engine as final authority.** A deterministic Risk Engine performs the last check before publication and cannot be overridden by any AI agent or human-in-chat instruction.
- **G6 — AI as advisor, never calculator.** LLM agents produce text and classifications attached to decisions; their outputs are recorded, attributable, and structurally incapable of changing a price, size, or stop.
- **G7 — Honest measurement.** Performance tracking distinguishes decision quality from outcome quality (2×2 classification) and reports distributions, not promises.
- **G8 — Incremental delivery.** Start as a modular monolith with hard internal boundaries; extract services only when load or isolation demands it.

## 3. Explicit Non-Goals (Version 1)

- **NG1 — No order execution.** V1 publishes signals; it does not place, modify, or close orders at any broker. (Execution simulation exists only inside the backtester.)
- **NG2 — No multi-asset trading.** XAU/USD only. DXY, yields, and COMEX futures are contextual inputs at most, and only if a data source is confirmed.
- **NG3 — No machine-learning strategy generation.** V1 strategies are hand-specified deterministic rules. ML is limited (if used at all) to the regime engine, and only after the rule-based baseline exists. **[DECISION NEEDED — see §19]**
- **NG4 — No multi-user platform.** V1 is single-operator. Auth exists, but no tenancy, billing, or public signal distribution.
- **NG5 — No 1-minute or tick-level strategy logic.** 5-minute is the finest decision timeframe in v1; tick/1-second data is used only for execution simulation if available.
- **NG6 — No autonomous strategy self-modification.** The learning division proposes; humans approve promotion. No automatic parameter changes to live strategies.
- **NG7 — No mobile app, no notifications infrastructure beyond one channel** (web UI + one push channel, e.g. Telegram — **[DECISION NEEDED]**).
- **NG8 — No profitability targets.** V1 success is defined by system correctness, not P&L.

## 4. Functional Requirements

Grouped; identifiers are stable for traceability into `/docs` and tests.

### FR-DATA — Market Data Core
- FR-DATA-01: Ingest live XAU/USD price stream from one primary vendor; persist raw ticks/quotes immutably before any transformation.
- FR-DATA-02: Backfill and store historical XAU/USD data for all planned timeframes; record vendor, retrieval time, and revision for every batch.
- FR-DATA-03: Build candles (1m, 5m, 15m, 1h, 4h, D) deterministically from stored ticks/lower-timeframe data; candle-close events are the system's primary clock.
- FR-DATA-04: Data Integrity Service detects gaps, spikes, stale feeds, duplicate ticks, out-of-order timestamps, and weekend/holiday boundaries; flags data as `verified | suspect | bad`. Strategies may only consume `verified` data.
- FR-DATA-05: Session Service computes Asia/London/New York session boundaries and session-derived levels (session high/low/open) with Europe/London as display timezone and UTC storage. DST transitions must be handled explicitly.
- FR-DATA-06: Spread & Liquidity Monitor records spread continuously and exposes a deterministic "spread acceptable" predicate to the Risk Engine.
- FR-DATA-07: Live and historical data must be interchangeable behind one interface so strategy code cannot tell which mode it is in (except via an explicit, logged mode flag).

### FR-INTEL — Gold Intelligence (deterministic analytics)
- FR-INTEL-01: Indicator/feature computation (momentum, volatility, volume, structure, liquidity levels, higher-timeframe context) is versioned, pure, and computed only from candles closed at or before decision time. No feature may reference a candle that closes after the evaluation timestamp (hard architectural guarantee, see §6.4).
- FR-INTEL-02: Market Regime Engine classifies each 15m close into {bullish trend, bearish trend, balanced range, volatility expansion, transition, uncertain} using a versioned deterministic classifier; every classification is persisted with its inputs.
- FR-INTEL-03: Correlation Engine computes rolling relationships to contextual series (DXY, yields) if and only if those feeds are confirmed; otherwise the module exists but is disabled.

### FR-MACRO — Macro Intelligence
- FR-MACRO-01: Economic Calendar ingestion with event time, currency, and importance; deterministic "restricted news window" predicate derived from configurable rules.
- FR-MACRO-02: AI agents may summarise news/geopolitical context; summaries are advisory text only and are stored linked to the decisions they informed.

### FR-STRAT — Strategy Factory
- FR-STRAT-01: Four independent strategy modules (Trend Pullback, Failed Breakout, Opening Drive Continuation, Range Mean Reversion), each implementing a common StrategyInterface: `evaluate(market_view, regime, config) -> SetupCandidate | NoTrade`, with deterministic conditions defined in a per-strategy spec document before implementation.
- FR-STRAT-02: Each strategy declares its compatible regimes; the orchestrator only invokes strategies whose declared regimes match the current regime.
- FR-STRAT-03: Strategy code and strategy configuration are separately versioned; a (strategy_version, config_version) pair is immutable once referenced by any recorded decision.
- FR-STRAT-04: Per-strategy enable/disable switches, independent performance ledgers, and independent validation records.
- FR-STRAT-05: `NoTrade` outputs are persisted with reasons, at controlled granularity (per evaluation cycle summary), so absence of signals is auditable.

### FR-GOV — Governance and Review
- FR-GOV-01: Ultron Coordinator (deterministic orchestrator) sequences: data readiness → regime → permitted strategies → setup candidates → AI review → risk check → publish/reject. It is a state machine, not an LLM.
- FR-GOV-02: Devil's Advocate agent produces a structured counterargument for every setup candidate; the Consensus Layer records agent opinions as advisory metadata. Agent opinions can cause a candidate to be flagged or held for the operator, but only per deterministic, configured rules (e.g., "hold if confidence field < X") — never via freeform interpretation. **[DECISION NEEDED: exact hold rules]**
- FR-GOV-03: Risk Engine (deterministic) validates: per-trade risk %, daily/weekly loss limits, loss-count limits, concurrent-position limit, min R:R, news windows, spread/data health, martingale/averaging/stop-widening prohibitions. Any failure vetoes publication. No API exists for any agent to bypass it.
- FR-GOV-04: Signal Publisher emits versioned, immutable signal records (instrument, direction, entry logic, stop, targets, size basis, strategy+config versions, regime, risk-check hash) to the UI and configured channels.
- FR-GOV-05: Live Trade Monitor tracks published signal states (pending, active, stopped, target, expired, cancelled) from market data; state transitions are deterministic and logged.

### FR-LEARN — Learning and Mistake Intelligence
- FR-LEARN-01: Every closed signal receives a decision-quality classification: rule-conformance and data-quality checks are deterministic; interpretive root-cause narrative is AI-generated and marked as such. The 2×2 (good/bad decision × good/bad outcome) is recorded per trade.
- FR-LEARN-02: Strategy Health Monitor computes rolling deterministic metrics (hit rate, expectancy, drawdown, regime-conditional performance) and raises drift alerts against validation-time baselines.
- FR-LEARN-03: Hypothesis Generator (AI) may propose strategy variants only as structured hypothesis documents; Candidate Strategy Builder turns approved hypotheses into new versioned strategy code/config that enters the standard validation pipeline. Nothing skips the pipeline.
- FR-LEARN-04: Champion/Challenger and Shadow Trading: challengers run in shadow (full pipeline, no publication) with results segregated from live records. Promotion and rollback follow configured gates and are human-approved in v1.

### FR-RESEARCH — Research and Validation
- FR-RESEARCH-01: Event-driven backtester replays historical events (candle closes, calendar events) through the same orchestrator/strategy/risk code paths as live, with a simulated clock and an execution-simulation model (spread, slippage assumptions — **[DECISION NEEDED: fill model]**).
- FR-RESEARCH-02: Support in-sample/out-of-sample splits, walk-forward windows, Monte Carlo resampling of trade sequences, parameter-perturbation robustness tests, and defined stress scenarios; each run stores config, data snapshot ID, code version, and full results (experiment tracking).
- FR-RESEARCH-03: A validation report per strategy version is generated from experiment records and is a prerequisite artifact for promotion.

### FR-UI — User Platform
- FR-UI-01 (v1 subset): Command Centre, live chart with levels/regime overlay, Signal Feed, Risk Dashboard, Trade Journal, Backtesting Laboratory (run + inspect), Archive. Remaining panels (War Room, Learning Laboratory, Mistake Review, etc.) are later phases.
- FR-UI-02: The UI is read/inspect + configuration-change-request surface. Config changes go through versioned, audited apply steps; the UI can never mutate live state directly.

## 5. Non-Functional Requirements

- **NFR-01 Determinism & reproducibility.** Same inputs + same versions ⇒ identical outputs, byte-stable where feasible. All randomness (e.g., Monte Carlo) is seeded and the seed recorded.
- **NFR-02 Auditability.** Append-only decision/audit log; no UPDATE/DELETE on decision, signal, or version records. Corrections are new records referencing the old.
- **NFR-03 Latency.** Signal pipeline (5m candle close → publish/veto decision) completes in ≤ 5 s excluding AI review, ≤ 30 s including AI review. **[ASSUMPTION — confirm; generous because v1 is signals, not execution.]**
- **NFR-04 Availability.** Target 99.5% during trading hours for v1 single-node deployment; graceful, alert-raising degradation to "No Trade / system halt" on any component failure. Fail-closed, never fail-open.
- **NFR-05 Data durability.** Raw market data and audit log backed up automatically; restore procedure tested. RPO ≤ 15 min for market data, ≤ 5 min for audit records. **[ASSUMPTION]**
- **NFR-06 Security.** Secrets never in code or logs; least-privilege DB roles; encrypted at rest and in transit; authenticated UI/API.
- **NFR-07 Testability.** Every deterministic module unit-testable in isolation without network, DB, or wall clock (injected time, injected data).
- **NFR-08 Observability.** Structured logs, metrics, traces from day one; every pipeline run has a correlation ID spanning data → decision → publication.
- **NFR-09 Evolvability.** Module boundaries enforced (import rules) so any module can later be extracted into a separate service without rewriting domain logic.
- **NFR-10 Cost.** Runs on one modest cloud VM + managed Postgres in v1. **[ASSUMPTION — confirm budget]**

## 6. High-Level System Architecture

### 6.1 Style: modular monolith + separated planes

One deployable Python backend (the **Aurum Core**) containing strictly bounded internal modules, plus a separate Next.js frontend, plus a distinct **AI Agent Plane** that communicates with the core only through a narrow, typed, one-directional-per-purpose API. Rationale: a solo/small team gets transactional simplicity, one deploy, and easy refactoring; boundaries are kept honest by package structure, import-linting, and per-module DB schema ownership, preserving later extraction.

```
                        ┌────────────────────────────────────────────────┐
                        │                 FRONTEND (Next.js)             │
                        └───────────────▲───────────────▲────────────────┘
                                        │ REST/WS       │
┌───────────────────────────────────────┴───────────────┴───────────────────┐
│                          AURUM CORE (modular monolith)                    │
│                                                                           │
│  ┌───────────────┐   ┌──────────────────┐   ┌──────────────────────────┐  │
│  │ Market Data    │──▶│ Intelligence     │──▶│ Decision Pipeline        │  │
│  │ Core           │   │ (indicators,     │   │  Ultron Coordinator      │  │
│  │ ingest, candle │   │ regime, structure│   │  Strategy Factory        │  │
│  │ integrity,     │   │ levels, macro    │   │  ┌─────────────────────┐ │  │
│  │ sessions,      │   │ calendar)        │   │  │ RISK ENGINE (VETO)  │ │  │
│  │ spread         │   │                  │   │  └─────────────────────┘ │  │
│  └───────┬───────┘   └──────────────────┘   │  Signal Publisher        │  │
│          │                                   └──────────┬───────────────┘  │
│          │            ┌──────────────────┐              │                  │
│          └───────────▶│ Research &       │   ┌──────────▼───────────────┐  │
│   (same interfaces,   │ Backtesting      │   │ Outcome Tracking,        │  │
│    simulated clock)   │ (event-driven)   │   │ Learning, Health Monitor │  │
│                       └──────────────────┘   └──────────────────────────┘  │
│                                                                           │
│  Cross-cutting: Event Bus • Audit Log • Config/Version Registry • Auth    │
└──────────▲────────────────────────────────────────────────▲───────────────┘
           │ typed advisory API (text in, text out)          │
┌──────────┴───────────────┐                    ┌────────────┴─────────────┐
│ AI AGENT PLANE           │                    │ DATA STORES              │
│ Devil's Advocate,        │                    │ PostgreSQL + Timescale   │
│ News Summariser,         │                    │ Redis (cache/bus)        │
│ Mistake Investigator,    │                    │ Object storage (backups, │
│ Hypothesis Generator     │                    │  data snapshots, MLflow) │
└──────────────────────────┘                    └──────────────────────────┘
```

### 6.2 The two-plane rule (enforcement of principle 4–6)

The Deterministic Plane exposes to the AI Plane only: read-only structured context (JSON snapshots of regime, setup candidate, recent stats) and write endpoints that accept **text and enumerated classifications only** (opinion records, summaries, hypothesis documents). There is no endpoint through which an agent can submit a number that flows into sizing, stops, entries, indicators, or risk state. This is a schema-level guarantee, not a convention.

### 6.3 Event-driven core with dual clocks

All decision logic is driven by events (`CandleClosed`, `CalendarEventApproaching`, `DataQualityChanged`, `SignalStateChanged`) on an internal event bus abstraction. Live mode: events come from the ingest layer on the real clock. Backtest mode: the same events are emitted by the replayer on a simulated clock. Strategy, regime, and risk code receive time only from the event context — never from `datetime.now()`. This is the single most important mechanism for principle 1–2 and goal G2.

### 6.4 Look-ahead prevention (architectural, not disciplinary)

- Strategy/indicator code receives a `MarketView` object whose accessors can only return candles with `close_time <= evaluation_time`. The view is constructed by the framework; strategies cannot query stores directly.
- The backtester runs a **look-ahead audit mode** in CI: it re-runs sampled decisions with all future data physically absent and asserts identical outputs.
- Features are computed on candle-close events only; partial candles are represented as an explicitly different type that strategy code cannot consume for closed-candle logic.

### 6.5 Workflow engine

Temporal is deferred. **[RECOMMENDED CHANGE — CONFIRM]** V1's pipeline is a synchronous state machine per candle-close within one process, with state persisted per step; that is simpler, easier to make deterministic, and adequate for signal cadence ≥ 5m. Temporal (or equivalent) becomes justified when long-running, multi-day workflows (shadow-trading campaigns, promotion pipelines) need durable orchestration — planned for Phase 4. Adopting it on day one adds heavy operational surface for no v1 benefit.

### 6.6 Time-series storage

TimescaleDB (Postgres extension), not ClickHouse, for v1. **[RECOMMENDED CHANGE — CONFIRM]** One database engine for relational + time-series keeps transactions across "decision + data reference" atomic, halves operational burden, and is comfortably sufficient for single-instrument tick/candle volumes. ClickHouse is reconsidered only if multi-instrument tick analytics outgrow Timescale.

## 7. Recommended Monorepo Folder Structure

```
aurum/
├── docs/                          # See §20
├── apps/
│   ├── core/                      # The modular monolith (FastAPI app + workers)
│   │   ├── src/aurum_core/
│   │   │   ├── marketdata/        # ingest, candles, integrity, sessions, spread
│   │   │   ├── intelligence/      # indicators, regime, structure, levels, macro
│   │   │   ├── strategies/        # strategy framework + one pkg per strategy
│   │   │   │   ├── framework/
│   │   │   │   ├── trend_pullback/
│   │   │   │   ├── failed_breakout/
│   │   │   │   ├── opening_drive/
│   │   │   │   └── range_reversion/
│   │   │   ├── risk/              # Risk Engine (no imports from ai/, ui/)
│   │   │   ├── pipeline/          # Ultron Coordinator state machine
│   │   │   ├── signals/           # publisher, trade-state monitor
│   │   │   ├── learning/          # outcome tracking, health, drift
│   │   │   ├── research/          # backtester, replayer, experiment runner
│   │   │   ├── ai_gateway/        # ONLY module that talks to LLM APIs
│   │   │   ├── registry/          # strategy/config/version registry
│   │   │   ├── audit/             # append-only decision & event log
│   │   │   ├── api/               # FastAPI routers (REST + WS)
│   │   │   └── common/            # event bus, typed time, config loading
│   │   ├── tests/                 # mirrors src structure + integration/
│   │   ├── migrations/            # Alembic, one directory per schema
│   │   └── pyproject.toml
│   └── web/                       # Next.js frontend
│       ├── src/
│       └── package.json
├── packages/
│   └── contracts/                 # shared API/event schemas (OpenAPI + JSON Schema),
│                                  # generated TS + Python types
├── infra/
│   ├── docker/                    # Dockerfiles
│   ├── compose/                   # docker-compose.dev.yml etc.
│   ├── grafana/  prometheus/      # dashboards, alert rules (as code)
│   └── deploy/                    # cloud deployment definitions
├── scripts/                       # data backfill, snapshot, restore drills
├── .github/workflows/             # CI: lint, type-check, tests, look-ahead audit
├── Makefile
└── README.md
```

Import rules (enforced by import-linter in CI): `risk` and `strategies` may not import `ai_gateway` or `api`; `strategies` may not import storage clients directly (only `MarketView`/framework types); `ai_gateway` may not import `risk`, `signals`, or `pipeline` internals.

## 8. Major Service Boundaries

Boundaries below are module boundaries in v1 and candidate service boundaries later. Each owns its DB schema; cross-boundary access goes through Python interfaces (later: APIs), never through another module's tables.

| Boundary | Responsibility | Owns (schema) | Extraction trigger |
|---|---|---|---|
| Market Data Core | ingest, candles, integrity, sessions, spread | `marketdata` | ingest CPU/IO isolation; multi-instrument |
| Intelligence | indicators, regime, structure, levels, macro calendar | `intelligence` | heavy feature computation |
| Decision Pipeline | coordinator, strategy invocation, risk engine, publisher | `decisions` | rarely — keep with risk engine |
| Research | backtester, experiments, validation reports | `research` | long backtests starving live node (likely first extraction) |
| Learning | outcomes, health, drift, mistake records | `learning` | — |
| AI Gateway | all LLM calls, prompt versioning, agent opinion records | `ai_advisory` | cost/latency isolation |
| Registry & Audit | versions, configs, append-only audit log | `registry`, `audit` | never split from decisions lightly |
| API/Web | REST/WS for frontend, auth | `platform` | — |

## 9. Data Flow: Market Feed → Signal Publication

1. **Ingest.** Vendor adapter receives tick/quote → writes raw record (immutable, vendor-stamped) → emits `TickReceived`.
2. **Integrity.** Data Integrity Service validates stream health; maintains `data_status`. If not `verified`, pipeline is halted fail-closed and an alert fires.
3. **Candle build.** Candle Builder aggregates ticks; on boundary, emits `CandleClosed(tf, candle)` for each affected timeframe.
4. **Feature/context update.** Intelligence modules consume `CandleClosed`, compute versioned features, session levels, structure; persist snapshots keyed by (timestamp, feature_set_version).
5. **Regime classification.** On 15m close, Regime Engine classifies and persists regime + inputs; emits `RegimeUpdated`.
6. **Strategy evaluation.** On 5m close, Ultron Coordinator starts a pipeline run (correlation ID): checks data health, restricted news windows, and active regime; invokes only enabled strategies whose declared regimes match, passing a time-bounded `MarketView`. Each returns `SetupCandidate` (with entry logic, stop, targets, rationale codes) or `NoTrade` (with reason codes). All outputs persisted.
7. **AI review (advisory).** For each candidate, AI Gateway requests Devil's Advocate critique and any configured agent opinions; responses stored as advisory records attached to the run. Deterministic hold-rules may flag the candidate for operator review.
8. **Risk check (veto).** Risk Engine deterministically computes size from configured risk %, validates every rule in FR-GOV-03 against current risk state. Failure ⇒ `SignalVetoed` with reason codes, recorded. No override path exists.
9. **Publication.** Signal Publisher writes the immutable signal record (all versions, hashes, risk-check result embedded) → pushes to UI via WebSocket and configured channel.
10. **Tracking.** Live Trade Monitor consumes subsequent market data, drives signal state transitions, records outcome; Learning module later attaches decision-quality classification.
11. **Audit.** Every step appended to the audit log under the run's correlation ID; the recorded inputs are sufficient to replay steps 5–8 offline and reproduce the identical decision.

Backtesting runs the same steps 3–8 (and simulated 10) from the replayer; step 7 is skipped or replayed from recorded advisories — AI review is never generated fresh inside backtests **[ASSUMPTION — confirm]**.

## 10. Database Categories and Ownership

Single PostgreSQL cluster with TimescaleDB, multiple schemas (owner = module; no cross-schema writes):

| Category | Store | Contents | Write policy |
|---|---|---|---|
| Raw market data | Timescale hypertables (`marketdata`) | ticks/quotes, vendor metadata | append-only |
| Derived series | Timescale (`marketdata`, `intelligence`) | candles, indicators, regimes, session levels | append-only; recomputation = new feature_set_version |
| Registry | Postgres (`registry`) | strategy versions, config versions, promotion states, risk-rule profiles | insert-only for versions; state transitions logged |
| Decisions & signals | Postgres (`decisions`) | pipeline runs, setup candidates, NoTrade records, risk-check results, signals, trade states | append-only |
| Audit log | Postgres (`audit`) | ordered event records, correlation IDs, config-change records | append-only, no delete role exists |
| AI advisory | Postgres (`ai_advisory`) | agent opinions, prompts + prompt versions, model IDs, token/cost logs | append-only |
| Learning | Postgres (`learning`) | outcomes, 2×2 classifications, mistake records, health metrics | append-only |
| Research | Postgres (`research`) + MLflow artifacts on object storage | experiments, runs, metrics, validation reports, data-snapshot manifests | append-only |
| Operational | Redis | pub/sub, caches, rate limits, UI presence | ephemeral; never authoritative |
| Snapshots/backups | Object storage (S3-compatible) | data snapshots for reproducible backtests, DB backups | immutable, versioned |

Data snapshots: a backtest never runs against "the live tables now"; it runs against a named, immutable snapshot manifest (time range + integrity status + content hash) so results are reproducible forever.

## 11. Security and Secrets Principles

- Secrets (vendor API keys, LLM keys, DB credentials, channel tokens) live only in a secrets manager (cloud-native or Doppler/Vault; local dev uses `.env` files that are gitignored and template-documented). Never in code, config files in git, logs, or AI prompts.
- Distinct DB roles per module schema with least privilege; the audit schema has no role with DELETE/UPDATE. Migrations run under a separate migration role.
- All external traffic TLS; internal services bind to private interfaces; UI/API behind authenticated sessions (single operator: OIDC or strong password + TOTP — **[DECISION NEEDED]**).
- AI Gateway is the only egress point to LLM providers; it redacts secrets/PII from context payloads and enforces an outbound schema (no raw DB rows to LLMs).
- Dependency scanning + lockfiles in CI; signed container images; encrypted disks/backups; documented key-rotation procedure.
- Prompt-injection posture: AI agents consume external text (news). Agent outputs are data, never instructions — nothing downstream executes or parses agent text into actions beyond fixed enum fields, which caps injection blast radius by design.

## 12. Logging, Monitoring and Audit Requirements

- **Structured logging** (JSON) with correlation ID, module, versions in every record; log levels separated from audit records — logs are for operators, the audit schema is the legal record. Shipped to a store with retention policy (≥ 1 year for decision-relevant logs — **[ASSUMPTION]**).
- **Metrics (Prometheus):** ingest lag, tick gap seconds, candle-build latency, data-status, pipeline-run duration, strategy evaluation counts (by outcome), veto counts by reason, AI latency/cost, signal state counts, DB/Redis health.
- **Dashboards (Grafana) + alerts:** page-level alerts for: data feed loss, `suspect/bad` data status, pipeline stall, risk-limit breach attempts, backup failure, cert/key expiry. Alerting channel decision needed.
- **Sentry** for exception tracking in core and frontend.
- **Audit requirements:** every signal must be traceable to: data snapshot references, feature_set_version, regime record, strategy+config versions, risk-rule profile version, AI advisory records, and the operator identity for any manual action. A `replay <run_id>` operation must reproduce the decision and diff it against the recorded one; scheduled replay spot-checks run weekly in CI/cron.

## 13. Testing Strategy

- **Unit tests:** all deterministic modules; property-based tests (Hypothesis) for candle building, session boundaries (incl. DST), risk arithmetic, and strategy condition edge cases. No network/DB/clock in unit scope (NFR-07).
- **Golden-file tests:** indicators and regime classifier outputs pinned against curated fixture datasets; any change requires an explicit version bump.
- **Look-ahead audit tests:** CI job re-evaluates sampled historical decisions with future data physically removed; any output difference fails the build (§6.4).
- **Backtest determinism tests:** identical backtest run twice ⇒ byte-identical results.
- **Integration tests:** dockerized Postgres/Redis; full pipeline run against fixture data from ingest to (mock) publication, asserting audit-log completeness.
- **Contract tests:** frontend/backend and core/AI-gateway schemas validated from `packages/contracts` in CI.
- **Risk Engine adversarial suite:** dedicated test pack attempting every prohibited path (override attempts, oversize, stop-widening, news-window entries, martingale sequences); the suite is a release gate.
- **Data-quality simulation tests:** injected gaps, spikes, stale feeds must produce fail-closed halts.
- **Strategy validation pipeline (not CI):** the historical → OOS → walk-forward → robustness → stress → shadow sequence is itself implemented as reproducible, recorded experiment runs (FR-RESEARCH), with pass criteria defined per strategy spec **[DECISION NEEDED: gate thresholds]**.
- **AI outputs:** schema-validated always; content evaluated by periodic human review rubric, not asserted in CI.

## 14. Development Environment Plan

- **Local:** Docker Compose brings up Postgres+Timescale, Redis, MLflow, Prometheus, Grafana, core (hot-reload), web (hot-reload). `make up`, `make test`, `make backtest FIXTURE=...` as the standard entry points. Seed scripts load fixture market data so the full pipeline runs offline with no vendor keys.
- **Python:** 3.12+, `uv` for dependency management, `ruff` + `mypy --strict` on core modules, import-linter for boundary rules. **[ASSUMPTION: uv acceptable]**
- **TypeScript:** pnpm, strict tsconfig, generated API types from contracts.
- **CI (GitHub Actions):** lint → type-check → unit → integration → look-ahead audit → build images. Trunk-based with short-lived branches; PR review required for `risk/`, `registry/`, `audit/` paths even for a solo operator (self-review checklist enforced by template).
- **Environments:** `dev` (local), `staging` (cloud, live data, shadow only), `prod` (signal publication). Staging and prod configs differ only by declared, versioned config — never by code branches.

## 15. Staged Implementation Roadmap

Phases end with verifiable exit criteria; no phase begins implementation of undecided rules.

- **Phase 0 — Foundations (docs + skeleton).** Repo, CI, compose stack, contracts package, audit log, config/version registry, structured logging. *Exit:* pipeline skeleton runs on fixture data end-to-end producing NoTrade records with full audit trail.
- **Phase 1 — Market Data Core.** Vendor adapter (decision required first), historical backfill, candle builder, integrity service, session service, spread monitor. *Exit:* verified multi-timeframe candles, live and historical, with integrity flags and tested DST handling.
- **Phase 2 — Intelligence baseline.** Indicator framework, session levels, structure primitives, rule-based Regime Engine v1, economic calendar ingest, restricted-window predicate. *Exit:* persisted regime stream over ≥ 2 years of history with documented distribution.
- **Phase 3 — Research spine (MVRS, §16).** Event-driven backtester, snapshot manifests, experiment tracking, one strategy (Trend Pullback) implemented from its approved spec, full validation battery. *Exit:* reproducible validation report for strategy v1.
- **Phase 4 — Decision pipeline + Risk Engine.** Coordinator state machine, Risk Engine + adversarial suite, signal records, trade-state monitor, shadow mode. *Exit:* 4+ weeks of shadow signals with zero risk-rule violations and successful weekly replay checks.
- **Phase 5 — MVLS (§17).** AI advisory (Devil's Advocate + news summary), Signal Publisher live, v1 UI subset, alerting. *Exit:* live signals to the operator with complete audit trail.
- **Phase 6 — Remaining strategies + learning.** Other three strategies through the same pipeline; outcome classification, health monitoring, drift detection; champion/challenger.
- **Phase 7 — Learning automation + hardening.** Hypothesis pipeline, controlled promotion/rollback tooling, Temporal (re-evaluated), possible research-service extraction, prop-firm profiles.

## 16. Minimum Viable Research System (MVRS)

The smallest system that can honestly answer "does strategy X have historical merit?":

- Historical XAU/USD data for D/4h/1h/15m/5m over an agreed period (**[DECISION NEEDED: depth; recommend ≥ 5 years]**), integrity-checked, snapshot-manifested.
- Deterministic candle/indicator/session/regime computation (rule-based regime v1).
- One strategy module implemented from an approved written spec.
- Event-driven backtester sharing the production strategy interface and risk arithmetic, with a documented conservative execution model.
- In-sample/OOS split + walk-forward + parameter-perturbation runs, recorded in experiment tracking.
- Generated validation report with distributions (expectancy, drawdown, regime-conditional results, trade count) and explicit "insufficient evidence" as a possible verdict.
- **Excludes:** live feed, AI agents, UI (CLI/notebook inspection is acceptable), signal publishing.

## 17. Minimum Viable Live Signal System (MVLS)

The smallest system that may publish a live signal:

- Everything in MVRS, plus: live vendor feed with integrity monitoring and fail-closed halts; Coordinator pipeline on 5m closes; Risk Engine with the full conservative rule set implemented and adversarially tested; restricted news windows active; immutable signal records; one delivery channel + minimal UI (signal feed, risk dashboard, system-health indicator); trade-state tracking; replayability verified; ≥ 4 weeks of clean shadow operation for the enabled strategy; AI Devil's Advocate attached as advisory (may be v1.1 if latency budget unresolved — **[DECISION NEEDED]**).
- Exactly one strategy enabled at MVLS launch.

## 18. Architectural Risks and Mitigations

| # | Risk | Mitigation |
|---|---|---|
| R1 | Backtest/live divergence (different code paths creep in) | Single strategy interface + dual-clock event bus (G2); backtest determinism tests; weekly live-decision replays diffed against recorded outputs |
| R2 | Subtle look-ahead bias in features | `MarketView` time-bounding at framework level; CI look-ahead audit; golden fixtures include boundary cases |
| R3 | Vendor data quality/revisions silently corrupt history | Immutable raw layer + vendor stamps; integrity flags; snapshot manifests with hashes; strategies consume `verified` only |
| R4 | AI outputs leak into calculations via "helpful" glue code | Schema-level text/enum-only write API; import-linter bans; adversarial risk suite; code review checklist for `ai_gateway` |
| R5 | Overfitting via research iteration (many strategy variants tested on same history) | Experiment registry counts trials per dataset; mandatory OOS/walk-forward; report includes number-of-attempts disclosure; final holdout period untouched until promotion decision **[process decision to confirm]** |
| R6 | Risk Engine bug publishes an oversized/invalid signal | Adversarial test suite as release gate; property-based sizing tests; independent recomputation of risk numbers at publication time (two implementations compared) **[recommended — confirm cost]** |
| R7 | Single-node failure during live hours | Fail-closed halt + alert (a missed signal is acceptable; a wrong signal is not); documented recovery runbook; later: warm standby |
| R8 | DST/session-boundary errors around London/NY transitions | UTC storage, explicit tz library handling, property-based session tests over transition dates |
| R9 | Scope explosion (huge target architecture vs. small team) | Phased roadmap with exit criteria; non-goals enforced; modular monolith avoids premature ops burden |
| R10 | Immutability rules broken by ad-hoc DB fixes | No UPDATE/DELETE grants on audit/decision schemas; corrections-as-new-records convention; migration role separated |
| R11 | LLM provider drift changes advisory behaviour silently | Model ID + prompt version recorded per opinion; periodic rubric evaluation; advisories never gate deterministically except via fixed enum fields |
| R12 | Regulatory/compliance exposure of publishing signals | Signals restricted to operator in v1 (NG4); disclaimers in UI; legal review flagged as open item — this document is not legal advice |

## 19. Unresolved Decisions Required Before Implementation

Blocking (needed in Phase 0–1):

1. **D1 — Primary market data vendor** for live + historical XAU/USD (candidates to evaluate: broker feed via API, Polygon, Databento, TwelveData, dxFeed…). Determines cost, tick availability, licensing, adapter design. *Blocks Phase 1.*
2. **D2 — Historical data depth and granularity** actually purchasable (tick vs 1m) and the agreed research period. *Blocks MVRS.*
3. **D3 — Account model for position sizing:** sizing relative to what balance? A configured nominal account? A linked broker account (read-only)? Prop-firm profile? *Blocks Risk Engine spec.*
4. **D4 — Signal delivery channel** (Telegram, email, web push) and operator alerting channel.
5. **D5 — "Opening Drive" definition:** which session opens qualify (London, New York, both)? *Blocks that strategy spec.*
6. **D6 — Backtest execution model:** spread source (recorded vs assumed), slippage assumptions, fill rules for stop/limit logic.
7. **D7 — Restricted news window rules:** which event classes, minutes before/after, per-importance tiers.
8. **D8 — Regime Engine v1 method:** pure rules (recommended for v1) vs ML classifier; and the exact deterministic definitions of the six regimes.
9. **D9 — Per-strategy deterministic condition specs** — the four strategy documents themselves (see §20). *No strategy code before its spec is approved.*
10. **D10 — Validation gate thresholds:** minimum trade counts, OOS degradation tolerance, walk-forward criteria, robustness bounds required for promotion.

Non-blocking but early:

11. **D11 — AI review placement:** advisory-only at MVLS vs deferred to v1.1; latency budget; which LLM provider(s).
12. **D12 — Contextual feeds** (DXY, yields, COMEX): included in v1 or stubbed?
13. **D13 — Auth mechanism** for the single operator; hosting target and budget (NFR-10).
14. **D14 — Timescale-vs-ClickHouse and Temporal-deferral recommendations** (§6.5, §6.6): confirm or contest.
15. **D15 — Final-holdout policy** for anti-overfitting (R5) and whether AI advisories are replayed or skipped in backtests (§9).

## 20. Proposed `/docs` Structure

```
docs/
├── 00-vision/
│   ├── vision.md                    # §1–3 of this document, maintained
│   └── glossary.md                  # regime, setup, signal, decision, run…
├── 01-architecture/
│   ├── architecture-overview.md     # §6, kept current
│   ├── module-boundaries.md         # §8 + import rules
│   ├── data-flow.md                 # §9 incl. sequence diagrams
│   ├── data-model.md                # §10, schema ownership, immutability rules
│   └── decisions/                   # ADRs: adr-0001-modular-monolith.md, …
├── 02-principles/
│   ├── determinism-and-lookahead.md # enforcement mechanisms (§6.3–6.4)
│   ├── ai-boundaries.md             # two-plane rule, allowed AI I/O schemas
│   └── risk-authority.md            # Risk Engine veto, no-override guarantee
├── 03-market-data/
│   ├── vendor-evaluation.md         # D1/D2 analysis and decision record
│   ├── sessions-and-time.md         # UTC/London rules, DST cases
│   └── data-integrity.md            # verified/suspect/bad semantics
├── 04-strategies/
│   ├── strategy-spec-template.md
│   ├── trend-pullback/spec.md       # written & approved BEFORE code
│   ├── failed-breakout/spec.md
│   ├── opening-drive/spec.md
│   └── range-reversion/spec.md
├── 05-risk/
│   ├── risk-rules.md                # deterministic rule definitions + D3
│   └── prop-firm-profiles.md
├── 06-research/
│   ├── backtester-design.md         # event model, execution simulation (D6)
│   ├── validation-pipeline.md       # gates & thresholds (D10)
│   └── anti-overfitting-policy.md   # trial counting, holdout (D15)
├── 07-operations/
│   ├── environments.md  runbooks/   # halt/recovery, backup-restore drills
│   ├── observability.md             # metrics, alerts, dashboards
│   └── security.md                  # §11 expanded
├── 08-learning/
│   ├── decision-quality.md          # 2×2 model, mistake taxonomy
│   └── promotion-and-rollback.md
└── 09-ui/
    └── ui-scope-v1.md
```

---

# Closing Deliverables

## A. Recommended First Repository Structure

As specified in §7 — created in Phase 0 with empty-but-real scaffolding: CI running, compose stack booting, contracts package compiling, audit log writing, and a walking-skeleton pipeline that emits `NoTrade` records on fixture data. No placeholder logic that pretends to trade; unimplemented modules raise explicit `NotImplemented` boundaries and are excluded from the pipeline configuration.

## B. First Five Documents to Create

1. `docs/00-vision/vision.md` — vision, goals, non-goals, core principles (source: §1–3 + the fourteen project principles, verbatim, as binding constraints).
2. `docs/02-principles/determinism-and-lookahead.md` — dual-clock event model, `MarketView` time-bounding, replay guarantee; this is the contract every future module implements against.
3. `docs/02-principles/ai-boundaries.md` — the two-plane rule, exact schemas of what AI may read and write, and the no-override guarantee of the Risk Engine.
4. `docs/03-market-data/vendor-evaluation.md` — D1/D2 evaluation matrix (coverage, tick availability, licensing, cost, historical depth) concluding in a decision record.
5. `docs/04-strategies/strategy-spec-template.md` — the mandatory template: compatible regimes, entry/invalidation conditions in deterministic pseudocode-free prose + truth tables, stop/target definitions, required data, parameters with allowed ranges, validation gate criteria.

## C. First Implementation Milestone After Documentation

**Milestone M1 — Walking Skeleton on Fixture Data (Phase 0 exit):** monorepo + CI + compose stack live; audit log and version registry functional; event bus with dual-clock abstraction; pipeline runs end-to-end on bundled fixture candles and produces persisted, replayable `NoTrade` decisions with full correlation-ID audit trails; look-ahead audit test harness passing on the skeleton. This proves the architectural spine (determinism, audit, replay) before any market-facing or strategy code exists.

## D. Exact Questions to Answer Before Any Strategy Code Is Written

1. Which market data vendor(s) will supply live and historical XAU/USD, and what tick/candle granularity and history depth does the licence actually provide? (D1, D2)
2. What balance does position sizing reference — a configured nominal account, a read-only linked broker account, or a prop-firm profile — and in what currency? (D3)
3. For each of the four strategies: what are the exact deterministic entry conditions, invalidation conditions, stop placement rule, and target rule, expressed precisely enough that two engineers would implement identical logic? (D9 — one approved spec per strategy)
4. What are the exact deterministic definitions of the six market regimes (thresholds, lookbacks, tie-breaking), and is v1 rule-based as recommended? (D8)
5. Which session opens define "Opening Drive" — London 08:00, New York 14:30 (London time), or both? (D5)
6. What execution model must the backtester assume: spread source, slippage, and fill rules for stops and limits? (D6)
7. Which news event classes trigger restricted windows, and how many minutes before/after each tier? (D7)
8. What quantitative gates must a strategy pass for promotion (minimum trades, OOS tolerance, walk-forward and robustness criteria), and what is the untouched final-holdout policy? (D10, D15)
9. Is AI advisory review required in the first live version, and what is its latency budget? Which LLM provider(s)? (D11)
10. Delivery/alerting channels, auth method, hosting target and monthly budget? (D4, D13)
11. Do you confirm the two recommended deviations: TimescaleDB over ClickHouse for v1, and deferring Temporal until Phase 7? (D14)

**Answers to questions 1–8 are hard blockers for strategy implementation. Questions 9–11 block MVLS but not MVRS.**
