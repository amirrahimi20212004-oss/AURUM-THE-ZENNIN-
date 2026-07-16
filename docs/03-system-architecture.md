# /docs/03-system-architecture.md

# Project Aurum — System Architecture

| Field | Value |
|---|---|
| Document ID | DOC-03 |
| Status | APPROVED-DRAFT |
| Version | 0.1.0 |
| Normative for | Module layout, import rules, schema ownership, event model, AI plane contract |

Principles referenced as P-xx (DOC-02); blockers as B-xx (DOC-01); data layers as L0–L3 (DOC-04).

---

## 1. Architectural Style

Approved: a **modular monolith** — one Python 3.12+/FastAPI deployable (`aurum_core`) containing strictly bounded modules, a separate Next.js frontend, and an **AI Agent Plane** reachable only through the `ai_gateway` module. Boundaries are enforced by import-linter (P-09) and per-schema DB roles (P-10), keeping later service extraction safe. Temporal is deferred to Phase 7 (PD-11); v1 orchestration is a persisted synchronous state machine per candle-close.

## 2. Module Map

```mermaid
flowchart TD
    subgraph CORE["aurum_core (deterministic plane)"]
        COM[common\nevent bus, clocks, typed time]
        MD[marketdata\ningest, candles, integrity,\nsessions, spread]
        INTEL[intelligence\nfeature engine, regime,\nstructure, levels, calendar]
        PIPE[pipeline\nUltron Coordinator\nstate machine]
        STRAT[strategies\nframework + 4 modules]
        RISK[risk\nRisk Engine - VETO]
        SIG[signals\npublisher, trade states]
        LEARN[learning\noutcomes, health, drift]
        RES[research\nbacktester, replayer,\nexperiments]
        SHADOW[shadow\nobservation-only live run,\ndecision log, monitoring]
        PAPER[paper\nsimulated brokerage,\nportfolio ledger, positions]
        CHALLENGER[challenger\nchampion/challenger records,\nvalidation orchestration]
        EDGE[edge\ntrade observations,\ncalibration + edge metrics,\nevidence pipeline]
        PROB[probability\nBayesian win probability,\nconfidence intervals]
        EXEC[execution_analysis\ncost/edge attribution,\nexecution quality]
        DISC[discovery\nresearch units, feature\nexperiments, promotion lifecycle]
        FMINE[feature_mining\nresearch-quarantined feature\ncomputation, no schema]
        REG[registry\nversions, configs]
        AUD[audit\nappend-only log]
        API[api\nREST + WebSocket]
        AIG[ai_gateway\nonly LLM egress]
    end
    WEB[web\nNext.js frontend]
    LLM[(External LLM APIs)]
    VENDOR[(Market data vendor)]

    VENDOR -->|ticks/quotes| MD
    MD -->|CandleClosed| INTEL
    INTEL -->|features, regime| PIPE
    PIPE --> STRAT
    PIPE --> RISK
    PIPE --> AIG
    AIG --> LLM
    PIPE --> SIG
    SIG --> LEARN
    RES -.->|same events,\nsimulated clock| PIPE
    SHADOW -.->|same events,\nreal clock, no publish| PIPE
    SHADOW -.->|similarity refs| RES
    PAPER -.->|same events,\nreal clock, simulated fills| PIPE
    PAPER -.->|fill-rule reuse| RES
    PAPER -.->|margin/account types| RISK
    CHALLENGER -.->|orchestrates backtests| RES
    CHALLENGER -.->|risk evaluator passthrough| RISK
    CHALLENGER -.->|validation_status writes| REG
    EDGE -.->|reads completed trades| RES
    EDGE -.->|reads completed positions| PAPER
    PROB -.->|reads observations,\nmetrics, calibration| EDGE
    EXEC -.->|reads evidence grading| EDGE
    DISC -.->|hypothesis registration,\nwalk-forward, bootstrap| RES
    DISC -.->|reads evidence grading| EDGE
    WEB --> API
```

Arrows show runtime data flow, not import permission (imports: §4). `shadow` (ADR-0013, Milestone 12) never draws an arrow into `SIG` or any live-execution node — it observes the same pipeline `research` drives in backtest, using `RealClock` instead of `SimulatedClock`, and records without publishing. `paper` (ADR-0014, Milestone 13) also never draws an arrow into `SIG` or any live-execution node — it drives the same pipeline with a simulated broker instead of a no-op observer, still never a real order, never real money. `challenger` (ADR-0015, Milestone 14) never draws an arrow into `SIG`, `SHADOW`, or `PAPER` — it only orchestrates `research`'s own backtest/validation primitives and never starts a shadow or paper session itself. `edge` (ADR-0017, Milestone 16; ADR-0018, Milestone 17) draws a read-only arrow **into** `RESEARCH` and `PAPER` only — its ingestion pipeline pulls already-persisted, already-terminal trade records from those two nodes to build observations, but nothing in this diagram calls `edge`, and `edge` draws no arrow into `SHADOW` (shadow never simulates a fill — nothing terminal to observe) or any other node. Every field beyond that read is still an explicit input a caller already has in hand, not a fact `edge` fetches on its own. `probability` (ADR-0019, Milestone 18) draws a read-only arrow **into** `EDGE` only — a deterministic Bayesian statistics layer over `edge`'s own already-persisted observations/metrics/calibration; nothing in this diagram calls `probability`, and `probability` computes nothing a database query could not already answer (it opens no database connection of its own — see docs/32). `execution_analysis` (ADR-0020, Milestone 19) draws a read-only arrow **into** `EDGE` only, for evidence-grading reuse — its own input (`TradeExecutionRecord`) is an explicitly caller-assembled shape, never autonomously read from `RES`/`PAPER`/`EDGE` (no `CostModel` value or financing rate is persisted anywhere in this platform to read — see docs/33); nothing in this diagram calls `execution_analysis`, and it never alters execution behaviour anywhere. `discovery` (ADR-0021, Milestone 20) draws read-only arrows **into** `RES` (hypothesis registration, walk-forward windows, bootstrap confidence intervals) and `EDGE` (evidence-grading reuse only) — nothing in this diagram calls `discovery`, and it never generates a trading signal, never executes, never modifies strategy logic, and never starts a shadow/paper session (its own `"shadow"` promotion status is a recorded label only — see docs/34). `feature_mining` (ADR-0022, Milestone 21) draws **no arrow at all**, into or out of any other node in this diagram — it computes reproducible quantitative features purely from a caller-supplied `MarketBar` series, imports only `common`, and is never called by anything shown here; a caller external to this diagram connects its output to `discovery` by assembling a `FeatureSample` from a `FeatureResult`, without either module importing the other (see docs/35).

## 3. Module Responsibilities and Schema Ownership

One schema per module; ownership is machine-audited (T-SCHEMA).

| Module | Responsibility | Owned schema | Writes | Notable rule |
|---|---|---|---|---|
| `common` | Event bus abstraction, Clock interface, typed time, config loading | — (stateless) | none | No business logic |
| `marketdata` | Vendor adapters, idempotent ingest, candle builder, integrity states, session service, spread monitor; historical dataset import/certification (provider-neutral `ImportedBar` contract, versioned instrument metadata registry, deterministic CSV import and never-repair anomaly detection, five-status certification cascade, content+identity fingerprinting, research-promotion guard, UTC-epoch-aligned resampling — Milestone 23, ADR-0023, `docs/36`–`docs/40`; separate from and does not resolve B-01/B-09 for the live/vendor-adapter path above) | `marketdata` | L0–L2 (DOC-04); dataset manifests/certification reports/instrument metadata versions (no raw imported bar persisted) | Only module touching vendor SDKs |
| `intelligence` | Versioned feature engine, regime engine, structure/levels, economic-calendar ingest, blackout predicate | `intelligence` | L3 | Regime thresholds blocked by B-06 |
| `strategies` | Strategy framework + one package per strategy | `strategies` (specs/state metadata only) | strategy metadata | No storage clients; consumes MarketView only. Rules blocked by B-07/B-08 |
| `risk` | Risk Engine: sizing, limits, veto; risk-state ledger | `risk` | risk state, approval records | No imports from `ai_gateway`, `api` |
| `pipeline` | Ultron Coordinator: per-candle state machine, health gates, MarketView construction | `decisions` | evaluation runs, setup candidates, No Trade decisions, veto decision records (reference the Risk Engine's own approval/veto artifact by ID/hash — not a duplicate ledger), reproducibility fingerprints, pipeline run state | Deterministic; never an LLM. Sole owner of `decisions`; `signals` does not write here (ADR-referenced split, see §3 note below) |
| `signals` | Signal Publisher, live signal state machine, delivery adapters | `signals` | approved published signal records, signal lifecycle state, publication records, status transitions | Publication requires risk-approval FK (P-05). Receives publish instructions only through `pipeline`'s declared public interface; may not read or write `pipeline`'s `decisions` tables directly (P-10). Channel blocked by B-12 |
| `learning` | Outcome tracking, 2×2 classification, strategy health, drift detection | `learning` | outcomes, classifications | AI narrative stored via `ai_advisory`, referenced not embedded |
| `research` | Event-driven backtester, replayer, experiment tracking, validation reports | `research` | experiments, reports | Reads only snapshot manifests (DOC-04 §6), never live tables |
| `shadow` | Shadow-mode pipeline orchestration (ADR-0013), decision/event log, operational monitoring, alerts, health/dashboard data structures, historical comparison references | `shadow` | shadow sessions, shadow decision/event log (append-only), alerts | Never places an order, never publishes a signal, never simulates a fill. No imports from `api`, `ai_gateway`, `signals`; no module imports `shadow` |
| `paper` | Paper Trading (ADR-0014): simulated brokerage (accept/reject/fill/cancel/expire orders), append-only portfolio ledger, position lifecycle, performance metrics, reports | `paper` | paper sessions, paper order/position/ledger event log (append-only) | Never places a real order, never routes outside this process, never carries real money. No imports from `api`, `ai_gateway`, `signals`, `shadow`; no module imports `paper` |
| `challenger` | Champion-Challenger Research Laboratory (ADR-0015): champion/challenger records, single-variable enforcement, experiment lifecycle, validation-pipeline orchestration, comparison reports, promotion recommendation | `challenger` | champions, challengers, challenger event log (append-only) | Never modifies a live strategy, never starts a shadow/paper session, never promotes automatically. No imports from `api`, `ai_gateway`, `signals`, `shadow`, `paper`, `pipeline`; no module imports `challenger` |
| `edge` | Edge Intelligence and Probability Calibration Engine (ADR-0017), extended by the deterministic evidence pipeline (ADR-0018): append-only trade observations, a pull-based ingestion pipeline that converts completed `research`/`paper` trades into observations idempotently, deterministic probability calibration, edge/robustness metrics, evidence-status grading (SUPPORTED/UNSUPPORTED/INSUFFICIENT_SAMPLE), recommendation-free reports, ORB research vocabulary | `edge` | edge observations (append-only) | Never generates a trade, never executes, never modifies strategy logic, never promotes anything, never changes fills/probabilities/regime classification. Imports `common`, `research`, `paper` (read-only, pull); `probability`/`execution_analysis`/`discovery` import it back (read-only) |
| `probability` | Probability Decision Engine (ADR-0019): deterministic Beta-Binomial Bayesian win-probability estimation, confidence intervals, conditional-probability reports (strategy/regime/session/weekday/ORB-type/confidence-bucket/risk-profile/time-window), ranking reports — over `edge`'s already-persisted observations only | none — no schema, no table, no migration (a pure computation layer, mirroring `edge.calibration`/`.metrics`/`.reports`'s own "no table of their own" shape) | none | Never generates a trade, never executes, never modifies strategy logic, never fabricates a probability below its own minimum-sample threshold (`INSUFFICIENT_SAMPLE`). Imports `common`, `edge` (read-only); no module imports `probability` |
| `execution_analysis` | Execution Attribution and Realised Edge Decomposition engine (ADR-0020): deterministic per-trade cost attribution (spread/slippage/commission/financing), a six-step trade-decomposition waterfall (Expected Edge through Net Realised Edge), execution-quality metrics, conditional/ranking reports — over an explicitly caller-assembled `TradeExecutionRecord` (no `CostModel` value or financing rate is persisted anywhere in this platform to read autonomously) | none — no schema, no table, no migration (pure computation layer, same precedent as `probability`) | none | An analytical layer only — never alters execution, broker, research, or strategy behaviour. Imports `common`, `edge` (read-only, evidence-grading reuse only); no module imports `execution_analysis` |
| `discovery` | Research Discovery Framework / Alpha Laboratory (ADR-0021): research-unit registration (reusing `research.hypotheses` for underlying hypothesis identity), a ten-category hypothesis vocabulary, a closed Version-1 instrument scope (Forex/Metals/Indices only), generic caller-supplied feature experiments, eight deterministic (non-ML) feature-importance statistics, a nine-method validation framework (including seeded permutation testing and reused walk-forward/bootstrap), a fifteen-field evidence report, an eight-stage human-gated promotion lifecycle | `discovery` | research units (immutable), discovery event log (append-only) | Never generates a trading signal, never executes, never modifies strategy logic, never starts a shadow/paper session, never promotes automatically. Imports `common`, `research`, `edge` (direct); no module imports `discovery` |
| `feature_mining` | Deterministic Feature Mining Engine (ADR-0022): a self-contained `MarketBar` input model, an in-memory version-pinned feature registry, centralised preflight validation (missing data, warmup, NaN/Infinity, look-ahead, timestamp alignment) and quality scoring, a never-stale dataset-fingerprint-keyed cache, and thirty registered v1 features across nine of twelve named categories — the "quarantined `research`-namespace" feature-computation surface `docs/18` §14 itself anticipates, structurally independent of `intelligence.features`'s own live Feature Engine | none — no schema, no table, no migration (every feature self-registers in-memory at import time) | none | Never generates a trading signal, ranks a strategy, executes anything, or optimises a parameter. No AI, no ML. Imports only `common`; no module imports `feature_mining` |
| `registry` | Immutable strategy/config/risk-profile versions, promotion states | `registry` | insert-only versions | P-06 |
| `audit` | Append-only event/audit log, correlation IDs | `audit` | append-only | No role has UPDATE/DELETE |
| `ai_gateway` | All LLM calls, prompt versioning, opinion/summary/hypothesis records, redaction | `ai_advisory` | text + enum records only | See §7 |
| `api` | AuthN/Z, REST/WS for frontend | `platform` | sessions, UI prefs | Auth model blocked by B-13 |

**Schema-ownership note (`pipeline` / `signals` split):** `pipeline` and `signals` are separate schema-owning modules — `decisions` (pipeline) and `signals` (signals) — each with exactly one owner, per P-10. `pipeline` records that a candidate was vetoed (a *decision outcome*, part of its own run bookkeeping) without owning the Risk Engine's internal risk-state ledger or hash-bound approval/veto artifact, which remains solely `risk`'s (schema `risk`). Call direction is `pipeline` → `signals`: `pipeline` invokes `signals`' own declared public interface (a publish call) to send publication instructions; `signals` never imports `pipeline` or reads `pipeline`'s `decisions` tables directly (§4).

## 4. Import Dependency Rules (normative matrix)

"May import" means direct Python import of the target's public interface. Everything not listed is forbidden. Enforced by import-linter in CI (T-IMPORT).

| Module | May import | Explicitly forbidden |
|---|---|---|
| `common` | (stdlib only) | everything else |
| `marketdata` | `common`, `registry`, `audit` | `strategies`, `risk`, `ai_gateway` |
| `intelligence` | `common`, `marketdata` (interfaces), `registry`, `audit` | `strategies`, `risk`, `ai_gateway` |
| `strategies` | `common`, strategy-framework types (MarketView, Regime, SetupCandidate) | **any storage client, `marketdata` internals, `ai_gateway`, `api`, `risk`** |
| `risk` | `common`, `registry`, `audit` | **`ai_gateway`, `api`, `strategies` internals** |
| `pipeline` | `common`, `marketdata`, `intelligence`, `strategies` (framework), `risk`, `ai_gateway` (advisory interface), `registry`, `audit`, `signals` | `api` |
| `signals` | `common`, `risk` (approval-record types), `registry`, `audit` | `ai_gateway`, `strategies`, `pipeline` (any form — `signals` is invoked by `pipeline`'s publish call, it never imports `pipeline`; no direct access to `decisions` tables) |
| `learning` | `common`, `signals` (record types), `registry`, `audit`, `ai_gateway` (public advisory-read interface only) | `ai_gateway` internals |
| `research` | `common`, `pipeline`, `intelligence`, `strategies` (framework), `risk`, `registry` | `api`, `ai_gateway` |
| `shadow` | `common`, `marketdata`, `intelligence`, `pipeline`, `strategies` (framework), `risk`, `registry`, `audit`, `research` | `api`, `ai_gateway`, `signals` |
| `paper` | `common`, `marketdata`, `intelligence`, `pipeline`, `strategies` (framework), `risk`, `registry`, `audit`, `research` | `api`, `ai_gateway`, `signals`, `shadow` |
| `challenger` | `common`, `intelligence`, `registry`, `risk`, `strategies` (framework), `research` | `api`, `ai_gateway`, `signals`, `shadow`, `paper`, `pipeline` |
| `edge` | `common`, `research`, `paper` (direct; both transitively reach `pipeline`/`intelligence`/`strategies`/`risk`/`registry`/`audit` — `allow_indirect_imports`, the same exception already granted to `research`'s own `marketdata` contract below) | everything else, **directly** — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `registry`, `audit`, `ai_gateway`, `shadow`, `challenger` |
| `probability` | `common`, `edge` (direct; transitively reaches everything `edge` itself transitively reaches — `allow_indirect_imports`, same exception as `edge`'s own contract) | everything else, **directly** — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `research`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger` |
| `execution_analysis` | `common`, `edge` (direct; same `allow_indirect_imports` exception as `probability`'s own contract, one hop further out) | everything else, **directly** — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `research`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger`, `probability` |
| `discovery` | `common`, `research`, `edge` (both direct; `allow_indirect_imports`, since both transitively reach much of the rest of the platform — the same exception `edge`/`probability`/`execution_analysis`'s own contracts already need) | everything else, **directly** — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger`, `probability`, `execution_analysis` |
| `feature_mining` | `common` only (no `allow_indirect_imports` exception needed — `common` is stdlib-only and reaches nothing transitively) | everything else, **directly** — `api`, `marketdata`, `intelligence`, `strategies`, `risk`, `pipeline`, `signals`, `learning`, `research`, `registry`, `audit`, `ai_gateway`, `shadow`, `paper`, `challenger`, `probability`, `execution_analysis`, `discovery`, `edge` |
| `registry`, `audit` | `common` | everything else |
| `ai_gateway` | `common`, `registry` (version metadata), read-only context interfaces | **`risk`, `signals`, `pipeline` internals, `marketdata` internals** |
| `api` | public interfaces of any module | module internals; direct DB access outside `platform` |

Consequences (P-04): there is no import path by which AI output types reach `risk` or `strategies`; there is no import path by which strategies query stores and defeat MarketView time-bounding (P-02).

**`learning` ↔ `ai_gateway` (normative, resolves prior ambiguity):** `learning` MAY import `ai_gateway`'s documented public advisory-read interface (to attach recorded AI narrative to 2×2 records, per P-12 and §3's "AI narrative stored via `ai_advisory`, referenced not embedded"). `learning` MUST NOT import `ai_gateway` internals. In both cases, AI outputs remain restricted to free text and predefined enumerated classifications (§7.3); no AI output may influence any numeric trading, risk, eligibility, or execution field, in `learning` or anywhere else (P-04).

## 5. Event-Driven Core and Dual Clocks

### 5.1 Clock abstraction

A single `Clock` interface supplies time to all decision logic. Two implementations: **RealClock** (live/shadow — wraps system UTC time, injected, never called statically) and **SimulatedClock** (research — advanced by the replayer to each historical event's timestamp). Strategy, regime, risk, and pipeline code receive time only from the event context (P-01, P-03). Direct wall-clock calls in these modules are lint-banned.

### 5.2 Event catalogue (v1)

| Event | Producer | Consumers | Payload essentials |
|---|---|---|---|
| `TickReceived` | marketdata ingest | candle builder, spread monitor, integrity | vendor ts, received ts, price/quote, vendor ID |
| `CandleClosed(tf)` | candle builder / replayer | intelligence, pipeline (5m entry point) | candle ID, tf, OHLC, close time |
| `DataQualityChanged` | integrity service | pipeline (halt gate) | old→new state, reasons |
| `RegimeUpdated` | regime engine | pipeline | regime, inputs ref, version |
| `CalendarWindowChanged` | intelligence | pipeline (blackout gate) | window ID, event class, open/close |
| `RunCompleted` | pipeline | audit, learning | correlation ID, outcome, fingerprint ref |
| `SignalPublished` / `SignalVetoed` / `NoTradeRecorded` | signals / pipeline | learning, api (WS) | record IDs, reason codes |
| `SignalStateChanged` | signals monitor | learning, api | pending→active→stopped/target/expired/cancelled |
| `SystemHalted` / `SystemResumed` | pipeline | api, alerting | deterministic reasons |

The bus is in-process in v1 (Redis pub/sub fan-out to the API for WS updates only). The same event types drive live and replay paths — this equivalence is what T-PARITY tests.

### 5.3 Decision sequence (5m close, live mode)

```mermaid
sequenceDiagram
    participant CB as CandleBuilder
    participant UC as Pipeline (Coordinator)
    participant IN as Intelligence
    participant ST as Strategy
    participant AG as ai_gateway
    participant RK as RiskEngine
    participant SP as SignalPublisher
    participant AU as Audit

    CB->>UC: CandleClosed(5m)
    UC->>AU: run opened (correlation ID)
    UC->>UC: gates: data verified? spread ok? blackout? halted?
    alt any gate fails
        UC->>AU: NoTrade / halt (reason codes)
    else gates pass
        UC->>IN: regime + features (versioned, time-bounded)
        UC->>ST: evaluate(MarketView, regime, config)
        ST-->>UC: SetupCandidate or NoTrade
        opt candidate exists
            UC->>AG: advisory review (structured objections)
            AG-->>UC: opinion record (text + enums only)
            UC->>RK: validate(candidate, risk state)
            alt approved
                RK-->>UC: approval record (hash of exact params)
                UC->>SP: publish
                SP->>AU: immutable signal record
            else vetoed
                RK-->>UC: veto (reason codes)
                UC->>AU: SignalVetoed record
            end
        end
        UC->>AU: run closed + reproducibility fingerprint
    end
```

Advisory review (step AG) can flag/hold per deterministic configured rules only; it is not a gate the Risk Engine depends on, and its latency budget is unresolved (B-relevant: DOC-01 §7 note under B-12/AI placement — tracked in §11 below).

### 5.4 Canonical Event Metadata Matrix

Normative for every event in §5.2. Decided by ADR-0006 (correlation/identifier semantics) and ADR-0007 (timestamp semantics); this table is their consolidated, canonical reference — amend it only via a superseding ADR. Four lifecycle categories (ADR-0006): **Source/context** (precedes and is consumed by pipeline runs), **Pipeline-run** (one coordinator-orchestrated run's own journey and terminal outcome), **Signal-lifecycle** (a published signal's post-run state transitions), **System-wide** (platform-level conditions not attributable to one run). A fifth concept, **persisted records** (fingerprints, decision rows, signal rows, incident rows), is not an event category — it is what `*_ref`/`*_id` columns below point to; records carry full detail, events carry only what's needed to identify, order, and locate one.

| Event | Producer | Consumers | Lifecycle category | Correlation/run identifier | Timestamp field(s) | Referenced record ID(s) | Schema owner | Earliest phase (docs/05) |
|---|---|---|---|---|---|---|---|---|
| `TickReceived` | marketdata ingest | candle builder, spread monitor, integrity | Source/context | None | `vendor_ts`, `received_ts` | L0 natural key (vendor, instrument, vendor_ts, sequence/hash — docs/04 §3) | `packages/contracts` (not yet built) | Phase 2 |
| `CandleClosed` | candle builder / replayer | intelligence, pipeline (5m entry point) | Source/context | None (causally precedes any run's correlation ID) | `close_time` | `candle_id` (self-identifying) | `packages/contracts` (not yet built) | Phase 1 (fixture-driven); Phase 2 (live) |
| `DataQualityChanged` | integrity service | pipeline (halt gate) | Source/context | None (not attributable to one run) | `occurred_at` | Affected data region (docs/04 §4); field name deferred to implementation | `packages/contracts` (not yet built) | Phase 2 |
| `RegimeUpdated` | regime engine | pipeline | Source/context | None as an event — **see ADR-0006 "Conflict discovered" re: docs/17 §8's Regime Record** | `evaluation_time` | `feature_vector_ref` (docs/17 §8) | `packages/contracts` (not yet built) | Phase 4 |
| `CalendarWindowChanged` | intelligence | pipeline (blackout gate) | Source/context | None | `effective_at` | `window_id` | `packages/contracts` (not yet built) | Phase 4 |
| `RunCompleted` | pipeline | audit, learning | Pipeline-run | **Required** (`correlation_id`) | `evaluation_time` | `fingerprint_ref` | `packages/contracts` (not yet built) | Phase 1 |
| `SignalPublished` | signals | learning, api (WS) | Pipeline-run (terminal) | **Required** (`correlation_id`) + new `signal_id` | `evaluation_time` | `signal_id`; originating run reachable via `correlation_id` | `packages/contracts` (not yet built) | Phase 4 (structural/shadow); Phase 6 (live) |
| `SignalVetoed` | pipeline (risk veto) | learning, api (WS) | Pipeline-run (terminal) | **Required** (`correlation_id`) | `evaluation_time` | Risk Engine's veto record + `fingerprint_ref` | `packages/contracts` (not yet built) | Phase 4 |
| `NoTradeRecorded` | pipeline | learning, api (WS) | Pipeline-run (terminal) | **Required** (`correlation_id`) | `evaluation_time` | `record_id` | `packages/contracts` (not yet built) | Phase 1 |
| `SignalStateChanged` | signals monitor | learning, api | Signal-lifecycle | `signal_id` (not `correlation_id` — P-13's span ends at publication) | `effective_at` | `signal_id` | `packages/contracts` (not yet built) | Phase 6 |
| `SystemHalted` | pipeline | api, alerting | System-wide | New `halt_id` (not `correlation_id`) | `occurred_at` | `halt_id` | `packages/contracts` (not yet built) | Phase 1 (structural); Phase 6 (full T-FAIL suite in staging) |
| `SystemResumed` | pipeline | api, alerting | System-wide | Same `halt_id` as the `SystemHalted` it clears | `occurred_at` | `halt_id` | `packages/contracts` (not yet built) | Phase 1 (structural); Phase 6 |

All timestamp fields must be sourced from the active `Clock` (§5.1), never a hardcoded wall-clock call — see ADR-0007 "Ordering and deterministic replay" for why this is a correctness requirement, not a style preference, in `SimulatedClock` mode.

## 6. MarketView Contract (behavioural specification)

MarketView is the only market-data access surface for strategy and indicator code.

- Constructed by `pipeline` (or the backtester through the same factory) with an immutable `evaluation_time`.
- Serves only candles with `close_time <= evaluation_time`, only from `verified` datasets (DOC-04 §7), for the timeframes declared by the strategy version's manifest.
- Exposes session levels, structure primitives, and features **by version** — a strategy requests `feature(name, version)`; unversioned access does not exist.
- Provides no vendor identifiers, no mode flag (except the logged read-only flag of P-03), no wall clock, no mutation.
- Partial/live-forming candles are exposed only via a separate `PartialCandleView` type that closed-candle logic cannot accept (type-level separation, P-02).
- Every MarketView construction records the exact source candle IDs served — these become part of the reproducibility fingerprint (DOC-04 §9).

Acceptance for MarketView implementation: T-LOOKAHEAD passes with sampled future-data deletion; T-UNIT covers the `close_time == evaluation_time` boundary; T-IMPORT proves strategies have no other data path.

## 7. AI Agent Plane

### 7.1 Position

The plane consists of agent roles (Devil's Advocate, News Summariser, Mistake Investigator, Hypothesis Generator, User Communicator) executed via external LLM APIs. All traffic passes through `ai_gateway` — the only module with LLM egress. Model ID, prompt version, token cost, and latency are recorded per call (P-13).

### 7.2 Read contract (core → AI)

`ai_gateway` may read purpose-built, redacted context snapshots: candidate summary (direction, rationale codes, regime — numbers included *as display text within a rendered context document*, never as a writable channel back), recent performance aggregates, news items, closed-trade records. It never receives credentials, secrets, or raw DB rows.

### 7.3 Write contract (AI → core)

AI-writable record types, all in schema `ai_advisory`, all append-only:

| Record | Fields | Consumed by |
|---|---|---|
| ObjectionRecord | free text + objection categories (fixed enum) + confidence bucket (fixed enum) | pipeline hold-rules (deterministic, configured); UI |
| NewsSummary | free text + event refs | UI; attached to runs |
| MistakeClassification | fixed mistake-taxonomy enum + narrative text | learning (as *labels for review*, not metrics inputs) |
| HypothesisDocument | structured text document | human review → research pipeline |
| UserMessage | rendered text for UI/alerts | api |

No AI-writable record contains a price, size, level, threshold, or boolean that the decision path evaluates, other than fixed enums consumed by *configured deterministic* hold-rules (P-04). T-SCHEMA asserts this property over the contract definitions in `packages/contracts`.

### 7.4 Failure conditions

LLM timeout/error ⇒ advisory step is recorded as `unavailable` and the pipeline proceeds (advisory absence never blocks the Risk Engine or fabricates an opinion). Repeated failures raise an alert. Prompt-injection posture: agent outputs are data; nothing parses agent text into actions beyond the fixed enums above.

## 8. Risk Engine Placement and Veto Mechanics

- Runs last, after AI advisory, immediately before publication (§5.3).
- Deterministic inputs only: candidate parameters, versioned risk profile (registry), current risk-state ledger (its own schema), spread/data health predicates, blackout predicate.
- Emits either an **approval record** — content-hash bound to the exact candidate parameters; any tampering invalidates the FK relationship — or a **veto record** with machine-readable reason codes.
- Sizing arithmetic spec is blocked by B-04/B-05; the engine's structure (rule evaluation → approval/veto record) is not.
- Change control: risk profiles are registry versions (P-06); activation of a new profile is an audited operator action.

Verification: T-VETO adversarial suite is a release gate (P-05). Recommended (open): independent dual computation of size at publication time — decision pending cost review (§11).

## 9. Registry and Audit (cross-cutting)

`registry` holds immutable versions: strategy code versions (git commit + package hash), configuration versions, risk-profile versions, feature-engine versions, dataset snapshot manifests (with DOC-04), prompt versions. `audit` holds the ordered, append-only record of everything with correlation IDs. Both are required dependencies of the pipeline — unavailability of either is a halt condition (P-08).

## 10. Failure Conditions and Degraded Modes

| Condition | Detection | Response | Verified by |
|---|---|---|---|
| Feed stale / gap / spike | integrity service thresholds | `DataQualityChanged(suspect|bad)` → halt, alert | T-FAIL |
| Spread above threshold | spread monitor | entries blocked (risk predicate), recorded | T-VETO, T-FAIL |
| Audit log unwritable | write failure | immediate halt | T-FAIL |
| Registry unreachable | dependency check at run start | halt | T-FAIL |
| LLM unavailable | gateway timeout | proceed without advisory, record `unavailable` | T-INT |
| Redis down | health check | WS updates degraded; pipeline halts only if risk-state cache is authoritative — it is not (Postgres is) | T-FAIL |
| Replay mismatch | scheduled T-REPLAY | auto-disable affected strategy, Sev-1 | T-REPLAY |
| Process crash mid-run | run state persisted per step | on restart: run marked `aborted`, never resumed into publication; halt until operator clears | T-FAIL |

## 11. Unresolved Decisions (architecture-scoped)

- B-01/B-03: vendor adapter concrete implementation; whether quotes (bid/ask) or last-trade prices drive candles.
- B-05/B-04: Risk Engine sizing arithmetic spec.
- B-06: regime engine v1 thresholds.
- B-12: delivery channel adapter; B-13: auth mechanism for `api`.
- AI advisory latency budget and whether advisory review is mandatory-before-publish or parallel-and-attached in MVLS.
- Dual independent size computation at publication (recommended, unconfirmed).
- Exact Redis role boundaries (cache vs bus) — proposed above as non-authoritative; confirm during Phase 1.
- **Unresolved cross-document conflict (flagged by ADR-0006, not fixed here):** `docs/17` §8's Regime Record schema includes a `correlation_id` field, but §5.4 above establishes that `RegimeUpdated` (source/context, not a pipeline-run event) should not carry a pipeline correlation ID. `docs/17` is outside this document's amendment authority for this fix — needs a dedicated follow-up amending `docs/17` §8 to rename or reinterpret that field.

## 12. Explicit Non-Goals

No microservices, no Kubernetes, no Kafka, no Temporal (until Phase 7 gate), no multi-region, no horizontal scaling in v1 (NG-09). No component exists to serve NG-01–NG-08 (reviewer check per AC-01-5). The event bus is an internal abstraction — not a public integration surface.

## 13. Acceptance Criteria for This Document

- [ ] AC-03-1: Import matrix (§4) is implemented 1:1 in import-linter config; T-IMPORT green.
- [ ] AC-03-2: Schema ownership table (§3) is implemented 1:1 in DB roles/grants; T-SCHEMA green.
- [ ] AC-03-3: Every event in §5.2 has a versioned schema in `packages/contracts`, matching the identifiers and timestamp fields fixed in §5.4 (ADR-0006, ADR-0007).
- [ ] AC-03-4: MarketView behavioural spec (§6) has a corresponding test plan covering every bullet, mapped to T-LOOKAHEAD/T-UNIT/T-IMPORT.
- [ ] AC-03-5: AI write contract (§7.3) contract-tested to contain no decision-path numerics (T-SCHEMA).
- [ ] AC-03-6: Walking skeleton (DOC-05 Phase 1 exit) demonstrates §5.3 end-to-end on fixtures producing No Trade records with fingerprints.
- [ ] AC-03-7: Every failure condition in §10 has an implemented T-FAIL case before MVLS.

## 14. Traceability

| Section | Tests | Principles |
|---|---|---|
| §4 imports | T-IMPORT | P-09, P-04 |
| §3 ownership | T-SCHEMA | P-10 |
| §5 events/clocks | T-PARITY, T-REPLAY | P-01, P-03 |
| §6 MarketView | T-LOOKAHEAD, T-UNIT | P-02 |
| §7 AI plane | T-SCHEMA, T-IMPORT | P-04 |
| §8 Risk Engine | T-VETO | P-05 |
| §10 failures | T-FAIL | P-08 |

---
*End of DOC-03.*
