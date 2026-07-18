# /docs/03-system-architecture.md

# Project Aurum — System Architecture

| Field | Value |
|---|---|
| Document ID | DOC-03 |
| Status | APPROVED-DRAFT |
| Version | 0.1.0 |
| Normative for | Module layout, import rules, schema ownership, event model, AI plane contract |

Principles referenced as P-xx (DOC-02); blockers as B-xx (DOC-01); data layers as L0–L3 (DOC-04).

**Amendment (ADR-0025, docs/41, 2026-07-24):** §2/§3/§4 below gained rows for four subsystems — `portfolio`, `knowledge_graph`, `meta_research`, and the Research AI Governor (module home undecided). **Amendment (ADR-0026, docs/42, Milestone 24):** `portfolio` is now implemented (schema, migration, and import-linter contract all real) — a narrowed foundation only (no VaR/ES, no portfolio-level veto). **Amendment (ADR-0027, docs/43, Milestone 25):** `knowledge_graph` is now implemented — a pull-based, read-only sync over `research`/`discovery`/`feature_mining`/`challenger`/`edge`/`execution_analysis`/`portfolio`/`marketdata` (refines the original `common`-only push/event-sourced design; see docs/43 §1 and ADR-0027 Context). `meta_research` and the Research AI Governor remain PLANNED, not implemented; see docs/41/docs/42/docs/43 for the full specifications and ADR-0025/ADR-0026/ADR-0027 for the decision records and identified contradictions. **Amendment (ADR-0028, docs/44, Milestone 26):** `research_scheduler` is added and implemented — a common-only, self-contained deterministic job/queue/priority/lifecycle foundation for future research engines (resolves docs/41 §9 item 7's open "module home" question: a new thin module, not a `pipeline` extension). **Amendment (ADR-0029, docs/45, Milestone 27):** `relationship_discovery` is added and implemented — a common-only, self-contained deterministic discovery/validation/monitoring foundation for statistically significant relationships between financial instruments (correlation, cointegration, lead/lag, relative strength, spread, distance); no trading signal, no execution logic, no AI/ML. **Amendment (ADR-0030, docs/46, Milestone 28):** `hypothesis_engine` is added and implemented — a common-only, self-contained deterministic foundation for creating, managing, and tracking structured research hypotheses (evidence references stored, never dereferenced; closed-form priority scoring); named `hypothesis_engine` rather than the bare `hypotheses` to avoid collision with the pre-existing `research.hypotheses` (Milestone 1/3, DOC-15 §4) — see ADR-0030 Context. **Amendment (ADR-0031, docs/47, Milestone 29):** `validation_evidence_engine` is added and implemented — a common-only, self-contained deterministic foundation for validating research hypotheses and grading evidence (six validation-type `Protocol` interfaces with zero concrete implementations; closed-form evidence-grading cascade); named `validation_evidence_engine` rather than the bare `validation` to avoid collision with the pre-existing `research.validation` (Milestone 4/11, DOC-15 §7) — see ADR-0031 Context. **Amendment (ADR-0032, docs/48, Milestone 30):** `monte_carlo_scenario_engine` is added and implemented — a common-only, self-contained deterministic foundation for stress-testing hypotheses via a Simulation record model and a Scenario Library (seven simulation-type `Protocol` interfaces with zero concrete implementations; closed-form Decimal statistics — mean/median/stdev/percentile/drawdown/VaR/CVaR); named fully to avoid conceptual confusion with the pre-existing `research.robustness`/`research.metrics.max_drawdown` (no import path exists) — see ADR-0032 Context. **Amendment (ADR-0033, docs/49, Milestone 31):** `behavioural_finance` is added and implemented — a common-only, self-contained deterministic foundation for recording and managing evidence of behavioural market phenomena (observation model, evidence references stored/never dereferenced, five-state lifecycle with a mandatory review step); no naming collision existed, so the bare name is kept, mirroring `relationship_discovery`'s own precedent rather than `hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`'s "keep 'Engine' in the name" correction — see ADR-0033 Context. **Amendment (ADR-0034, docs/50, Milestone 32):** `market_universe` is added and implemented — a common-only, self-contained deterministic domain model and persistence layer for market metadata (a `Market` registry) and a cross-market `Relationship` catalog (open relationship-type vocabulary, six-state lifecycle, evidence references stored/never dereferenced); no correlation calculations, no cointegration algorithms, no statistical models — `discover_relationship` has no strength/sample-size gate, unlike `relationship_discovery`'s own. Structurally similar to, but a deliberately separate entity from, `relationship_discovery.Relationship` (catalog vs. statistical-discovery layer) and from `marketdata.instrument_registry` (research-domain registry vs. data-import metadata) — see ADR-0034 Context. **Amendment (ADR-0035, docs/51, Milestone 33):** `research_registry` is added and implemented — a common-only, self-contained deterministic storage/lifecycle/repository/event-sourcing/monitoring foundation and the platform's first module-agnostic cross-cutting research ledger (a `ResearchExperiment` registry, seven-state lifecycle, plus a separate one-to-many `ExperimentResult` entity with no lifecycle of its own); no experiment execution, no optimisation, no AI, no statistical calculations. Deliberately separate from `research.experiments` (narrow, hypothesis-gated, backtest-pipeline-coupled, M4) and `registry` (strategy/config/risk-profile versioning, M1) — see ADR-0035 Context. **Amendment (ADR-0036, docs/52, Milestone 34):** `strategy_evolution` is added and implemented — a common-only, self-contained deterministic lifecycle/version-history/evaluation/promotion foundation for candidate research strategies (a `Strategy` registry, seven-state lifecycle, plus separate one-to-many `StrategyRevision` and `StrategyEvaluation` entities, neither with a lifecycle of its own); no trading algorithms, no parameter optimisation, no ML/AI, no backtesting, no alpha generation, no statistical calculations. Deliberately separate from `strategies` (real executable code), `registry.strategies` (deployment version/activation-state catalogue), `challenger` (champion/challenger promotion via real backtest execution), and `discovery` (an eight-stage research-unit promotion lifecycle fused to a hypothesis) — see ADR-0036 Context. **Amendment (ADR-0037, docs/53, Milestone 35):** `alpha_discovery` is added and implemented — a common-only, self-contained deterministic lifecycle/repository/event-sourcing/monitoring foundation for candidate alpha signals (an `AlphaCandidate` registry, seven-state lifecycle, plus a separate, first-class `AlphaEvidence` entity — the first evidence design in this arc with its own persisted table and `EvidenceRepository`, rather than an event-payload-only record — and a separate `AlphaAssessment` entity, neither with a lifecycle of its own); no alpha generation algorithms, no statistical calculations, no ML/AI, no trading decisions, no portfolio optimisation, no backtesting. Fulfils a future-consumer promise made by `market_universe`/`research_registry`/`strategy_evolution`; deliberately separate from `discovery` (Milestone 20, self-titled "Alpha Laboratory," which runs real statistics this module does not) — see ADR-0037 Context. **Amendment (ADR-0038, docs/54, Milestone 36):** `research_orchestrator` is added and implemented — a common-only, self-contained deterministic coordinator of research workflows (a `ResearchWorkflow` registry, seven-state lifecycle with a genuinely resumable `paused` state, plus a separate `WorkflowStep` entity deriving point-in-time status from the parent workflow's own shared event log — a first for a secondary entity in this arc — and a separate, purely declarative `WorkflowDependency` entity, queried never automatically enforced); no background workers, no scheduling, no research execution, no AI, no statistical calculations, no trading logic. Deliberately separate from `research_scheduler` (Milestone 26, self-titled "Research Scheduler & Orchestrator Foundation," a flat job-priority queue, not a multi-step/dependency-aware workflow) and from `challenger.run_challenger_validation`'s imperative one-shot orchestration — see ADR-0038 Context.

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
        PORT["portfolio — Milestone 24\nregistry, allocation, budgeting,\nexposure, correlation, concentration,\nhealth, stress (no VaR/ES, no veto)"]
        KG["knowledge_graph — Milestone 25\nread-only, pull-based sync;\n13 node/13 edge types"]
        RSCHED["research_scheduler — Milestone 26\ndeterministic job queue,\npriority, lifecycle, executor seam"]
        RDISC["relationship_discovery — Milestone 27\ncorrelation/cointegration/lead-lag\ndiscovery, validation, monitoring"]
        HYPENG["hypothesis_engine — Milestone 28\nhypothesis model, evidence refs,\npriority engine, lifecycle"]
        VEE["validation_evidence_engine — Milestone 29\nvalidation record model,\nevidence grading, six validator interfaces"]
        MCSE["monte_carlo_scenario_engine — Milestone 30\nsimulation + scenario library,\nseven simulator interfaces, VaR/CVaR"]
        BFE["behavioural_finance — Milestone 31\nbehavioural observation model,\nevidence refs, review workflow"]
        MUNI["market_universe — Milestone 32\nmarket registry,\nrelationship catalog, evidence refs"]
        RREG["research_registry — Milestone 33\nexperiment ledger,\nresult entity, evidence refs"]
        SEVO["strategy_evolution — Milestone 34\nstrategy lifecycle, revisions,\nevaluations, evidence refs"]
        ADIS["alpha_discovery — Milestone 35\nalpha candidate lifecycle,\nfirst-class evidence, assessments"]
        RORCH["research_orchestrator — Milestone 36\nworkflow lifecycle, steps,\ndependency tracking"]
        MRES["meta_research — PLANNED M28\nresearch yield/ROI/\nprocess drift"]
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
    PORT -.->|reads observations for\nperformance/correlation| EDGE
    PORT -.->|reads current champion| CHALLENGER
    PORT -.->|reads evidence/promotion status| DISC
    PORT -.->|reads cost-adjusted performance| EXEC
    PORT -.->|reuses robustness infra| RES
    PORT -.->|type reuse + budget helper,\nnot yet pipeline-wired| RISK
    KG -.->|pull sync: hypotheses,\nexperiments, trades, reports| RES
    KG -.->|pull sync: research units,\nevidence, lifecycle| DISC
    KG -.->|pull sync: feature\ndefinition catalogue| FMINE
    KG -.->|pull sync: champions,\nchallengers| CHALLENGER
    KG -.->|pull sync: observations| EDGE
    KG -.->|optional enrichment:\ncost attribution| EXEC
    KG -.->|pull sync: allocation,\nhealth, correlation| PORT
    KG -.->|pull sync: dataset\nmanifests, instruments| MD
    MRES -.->|PLANNED M28: reads| DISC
    MRES -.->|PLANNED M28: reads| EDGE
    MRES -.->|PLANNED M28: reads| CHALLENGER
    WEB --> API
```

Arrows show runtime data flow, not import permission (imports: §4). `shadow` (ADR-0013, Milestone 12) never draws an arrow into `SIG` or any live-execution node — it observes the same pipeline `research` drives in backtest, using `RealClock` instead of `SimulatedClock`, and records without publishing. `paper` (ADR-0014, Milestone 13) also never draws an arrow into `SIG` or any live-execution node — it drives the same pipeline with a simulated broker instead of a no-op observer, still never a real order, never real money. `challenger` (ADR-0015, Milestone 14) never draws an arrow into `SIG`, `SHADOW`, or `PAPER` — it only orchestrates `research`'s own backtest/validation primitives and never starts a shadow or paper session itself. `edge` (ADR-0017, Milestone 16; ADR-0018, Milestone 17) draws a read-only arrow **into** `RESEARCH` and `PAPER` only — its ingestion pipeline pulls already-persisted, already-terminal trade records from those two nodes to build observations, but nothing in this diagram calls `edge`, and `edge` draws no arrow into `SHADOW` (shadow never simulates a fill — nothing terminal to observe) or any other node. Every field beyond that read is still an explicit input a caller already has in hand, not a fact `edge` fetches on its own. `probability` (ADR-0019, Milestone 18) draws a read-only arrow **into** `EDGE` only — a deterministic Bayesian statistics layer over `edge`'s own already-persisted observations/metrics/calibration; nothing in this diagram calls `probability`, and `probability` computes nothing a database query could not already answer (it opens no database connection of its own — see docs/32). `execution_analysis` (ADR-0020, Milestone 19) draws a read-only arrow **into** `EDGE` only, for evidence-grading reuse — its own input (`TradeExecutionRecord`) is an explicitly caller-assembled shape, never autonomously read from `RES`/`PAPER`/`EDGE` (no `CostModel` value or financing rate is persisted anywhere in this platform to read — see docs/33); nothing in this diagram calls `execution_analysis`, and it never alters execution behaviour anywhere. `discovery` (ADR-0021, Milestone 20) draws read-only arrows **into** `RES` (hypothesis registration, walk-forward windows, bootstrap confidence intervals) and `EDGE` (evidence-grading reuse only) — nothing in this diagram calls `discovery`, and it never generates a trading signal, never executes, never modifies strategy logic, and never starts a shadow/paper session (its own `"shadow"` promotion status is a recorded label only — see docs/34). `feature_mining` (ADR-0022, Milestone 21) draws **no arrow at all**, into or out of any other node in this diagram — it computes reproducible quantitative features purely from a caller-supplied `MarketBar` series, imports only `common`, and is never called by anything shown here; a caller external to this diagram connects its output to `discovery` by assembling a `FeatureSample` from a `FeatureResult`, without either module importing the other (see docs/35). **`portfolio` (ADR-0026, docs/42, Milestone 24) is implemented**, narrowed to a foundation: registry, allocation, capital budgeting, exposure, correlation, concentration, health, and stress-test reporting only — no VaR/ES (PIE-07) and no portfolio-level veto (PIE-11), both still blocked on B-15. `portfolio` draws read-only arrows into `edge` (observations, for performance/correlation), `challenger` (current champion, for allocation eligibility), `discovery` (evidence/promotion status, informational), `execution_analysis` (cost-adjusted performance, optional), and `research` (reuses `research.robustness`'s seeded infrastructure for stress testing) — `allow_indirect_imports=True` covers all four, mirroring `discovery`'s own contract. It also imports `risk` for type reuse (`OpenExposure`, `RiskProfile`) and the new `with_assigned_capital_budget` helper (docs/09 §9a) — **`risk` does not import `portfolio` back** (would be a genuine cycle, since `portfolio`'s other imports transitively reach `risk`). `pipeline` is **not** modified this milestone — no live call site invokes `portfolio` yet; the budget-injection path is proven by direct test only (docs/42 §7/§9). Nothing in this diagram imports `portfolio`. **`knowledge_graph` (ADR-0027, docs/43, Milestone 25) is implemented** as a read-only, pull-based sync — it imports `research`/`discovery`/`feature_mining`/`challenger`/`edge`/`execution_analysis`/`portfolio`/`marketdata` directly (never `intelligence`; regime data is read via denormalised fields already on `edge`/`research` records) and calls only each module's already-existing public read functions, writing nothing back. This refines docs/41 §4's original design (subscribing to an EventBus none of those four modules were extended to publish onto, which this milestone's own instruction forbade doing) — the push/event-sourced version remains the documented long-term target for a future milestone. Nothing shown here ever imports `knowledge_graph` back for a decision (only `api`, for display, once built). **`meta_research` (ADR-0025, docs/41; Milestone 29) remains PLANNED** — not implemented; no schema, migration, or import-linter contract exists. `meta_research` will read `discovery`/`edge`/`challenger`/`research` read-only to score the research process itself (docs/41 §5), never the reverse. The Research AI Governor (docs/41 §6) is deliberately absent from this diagram — its module home (`ai_gateway` extension vs. a new `research_governance` sibling) is an open question, not yet decided (ADR-0025 Consequences item 4). **`research_scheduler` (ADR-0028, docs/44, Milestone 26) is implemented** and, like `feature_mining`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`, is never called by anything shown here, and any market-facing signal its priority formula could use (edge decay, regime change) is an optional, caller-supplied boolean, never fetched from `edge`/`portfolio`/`intelligence` directly. It resolves docs/41 §9 item 7's "module home" open question: a new, common-only thin module, not a `pipeline` extension. It builds the deterministic single *tick* (`ResearchScheduler.run_once()`) only — the repeating daemon *loop* around it remains a separate, not-yet-built item (docs/41 §11). **`relationship_discovery` (ADR-0029, docs/45, Milestone 27) is implemented** and, like `feature_mining`/`research_scheduler`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`; all price/return series it needs are caller-supplied `Sequence[Decimal]`, never fetched from `marketdata`. It discovers, validates, scores, and monitors statistically significant relationships between financial instruments through a six-state lifecycle (`candidate`→`validated`→`active`→`weakening`→`decayed`→`retired`, one-directional, no recovery path). Cointegration and half-life estimation are named `Protocol` interfaces with zero concrete implementations — a future Statistical Arbitrage Lab milestone supplies them without changing this module's call sites (docs/45 §5.5). **`hypothesis_engine` (ADR-0030, docs/46, Milestone 28) is implemented** and, like `feature_mining`/`research_scheduler`/`relationship_discovery`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`. It creates, manages, and tracks structured research hypotheses through a six-state lifecycle (`proposed`→`accepted`→`under_validation`→`confirmed`/`rejected`→`archived`); evidence references (to relationships, statistical metrics, market observations, research notes, Knowledge Graph entities) and `related_relationships` are stored as opaque pointers only, never dereferenced against `relationship_discovery`/`knowledge_graph` — "relationship confidence" (one of five priority inputs) is likewise an optional, caller-supplied `Decimal`, never fetched. Named `hypothesis_engine` rather than the bare `hypotheses` to avoid collision with the pre-existing `research.hypotheses` (ADR-0030 Context). **`validation_evidence_engine` (ADR-0031, docs/47, Milestone 29) is implemented** and, like `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`. It evaluates research hypotheses through a six-state lifecycle (`pending`→`running`→`passed`/`failed`→`rejected`→`archived`) and grades evidence (`grade_a`/`grade_b`/`grade_c`/`grade_d`/`rejected`) via a closed-form, weakest-link cascade over caller-supplied statistical/robustness/confidence scores and sample size; `related_hypothesis_id` is an opaque pointer, never dereferenced against `hypothesis_engine`. All six validation types (Statistical/Robustness/Walk-Forward/Cross/Out-of-Sample/Stability) are named `Protocol` interfaces with zero concrete implementations. Named `validation_evidence_engine` rather than the bare `validation` to avoid collision with the pre-existing `research.validation` (ADR-0031 Context). **`monte_carlo_scenario_engine` (ADR-0032, docs/48, Milestone 30) is implemented** and, like `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`. It stress-tests hypotheses through a five-state simulation lifecycle (`pending`→`running`→`completed`/`failed`→`archived`) and a separate two-state Scenario Library lifecycle (`active`→`archived`); `related_hypothesis_id`/`related_scenario_id` are opaque pointers, never dereferenced. All seven simulation types (Monte Carlo/Historical Scenario Replay/Volatility Shock/Correlation Breakdown/Liquidity Stress/Gap Risk/Custom Scenario) are named `Protocol` interfaces with zero concrete implementations — this module has no import path to `research.robustness`'s own already-real seeded Monte Carlo/bootstrap machinery and does not duplicate it. Named fully (not the bare `monte_carlo`) to avoid conceptual, not literal, confusion with that existing machinery (ADR-0032 Context). **`behavioural_finance` (ADR-0033, docs/49, Milestone 31) is implemented** and, like `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`. It records and manages evidence of behavioural market phenomena through a five-state lifecycle (`observed`→`reviewed`→`accepted`/`rejected`→`archived`, review mandatory before a verdict); `related_relationships`/`related_hypotheses` and evidence references are stored as opaque pointers only, never dereferenced against `relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`knowledge_graph`. `observation_type`/`market_regime` are both open, unvalidated strings — no closed vocabulary exists for either, satisfying "future categories/domains without modification" literally and avoiding a second, independently-drifting copy of `intelligence.RegimeEngine`'s own regime vocabulary. No naming collision existed, so the bare name is kept (ADR-0033 Context). **`market_universe` (ADR-0034, docs/50, Milestone 32) is implemented** and, like `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`. It is the authoritative registry of market metadata (a `Market` entity: symbol, name, asset class, exchange, currency, country) and a cross-market `Relationship` catalog through the same six-state lifecycle shape `relationship_discovery` already uses (`discovered`→`validated`→`active`→`weakening`→`decayed`→`retired`, one-directional, no recovery path), but is a deliberately separate entity from `relationship_discovery.Relationship` — this module performs no correlation/cointegration calculation and no strength/sample-size gate; every score (`confidence_score`, `stability_score`, `half_life`) is an opaque, caller-supplied `Decimal`. `relationship_type` and evidence-reference `kind` are both open, unvalidated strings, a disclosed divergence from `relationship_discovery`'s closed seven-value type vocabulary and `behavioural_finance`'s closed six-kind evidence vocabulary respectively. `market_a_id`/`market_b_id` are validated to exist against this module's own `Market` repository (safe, intra-context referential integrity, not a cross-module dereference) — evidence references remain opaque pointers, never dereferenced. No import path exists to `marketdata.instrument_registry` (a separate, data-import-facing metadata registry, ADR-0034 Context) or to `relationship_discovery`. **`research_registry` (ADR-0035, docs/51, Milestone 33) is implemented** and, like every module since `feature_mining`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`. It is the platform's first module-agnostic cross-cutting research ledger: a `ResearchExperiment` registry (seven-state lifecycle, `created`→`running`→`completed`→`reviewed`→`approved`/`rejected`→`archived`, `archived` reachable from every non-terminal status) plus a separate, one-to-many `ExperimentResult` entity with no lifecycle or event log of its own — a first for this arc. `source_module`/`outcome`/`validation_status`/`experiment_type` are all open, unvalidated strings; `related_hypothesis`/`related_relationship`/`related_strategy`/`dataset_reference`/`parameter_reference` are opaque pointers, never dereferenced. Deliberately separate from `research.experiments` (a narrow, hypothesis-gated tracker wired directly into `research.execution`/`research.hypotheses`/`research.metrics`, M4) and `registry` (strategy/config/risk-profile versioning, M1) — neither is imported. **`strategy_evolution` (ADR-0036, docs/52, Milestone 34) is implemented** and, like every module since `feature_mining`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`. It manages the deterministic lifecycle of candidate research strategies: a `Strategy` registry (seven-state lifecycle, `candidate`→`draft`→`under_review`→`validated`→`promoted`/`rejected`→`archived`, `archived` reachable from every non-terminal status) plus separate, lifecycle-less `StrategyRevision` (module-computed revision numbers, never caller-supplied) and `StrategyEvaluation` entities. `result` is an open, unvalidated string; `parent_strategy_id` is validated to exist within this same schema, while `source_hypothesis`/`source_relationship`/`experiment_id`/every evaluation reference remain opaque pointers, never dereferenced. Deliberately separate from `strategies` (real executable strategy code, M4+), `registry.strategies` (a deployment version/activation-state catalogue for that real code), `challenger` (champion/challenger promotion via real backtest execution, M14), and `discovery` (an eight-stage research-unit promotion lifecycle fused to a registered hypothesis, M20) — none of the four is imported. **`alpha_discovery` (ADR-0037, docs/53, Milestone 35) is implemented** and, like every module since `feature_mining`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`. It manages the lifecycle of candidate alpha signals: an `AlphaCandidate` registry (seven-state lifecycle, `discovered`→`candidate`→`under_review`→`validated`→`approved`/`rejected`→`archived`, `archived` reachable from every non-terminal status) plus a separate, one-to-many `AlphaEvidence` entity — the first evidence design in this arc that is a genuine, separately-persisted table with its own `EvidenceRepository`, rather than references embedded only in an event payload (M28 through M34's own pattern) — and a separate `AlphaAssessment` entity, neither with a lifecycle of its own. `signal_type`/`assessment_result` are open, unvalidated strings; all four origin pointers (`source_strategy`/`source_hypothesis`/`source_relationship`/`experiment_id`) and every evidence/assessment reference remain opaque, never dereferenced — the first milestone in this sub-arc with zero intra-context reference fields to validate. Fulfils a future-consumer promise `market_universe`/`research_registry`/`strategy_evolution` each already made; deliberately separate from `discovery` (M20, self-titled "Alpha Laboratory," which runs real statistics this module does not) — neither is imported. **`research_orchestrator` (ADR-0038, docs/54, Milestone 36) is implemented** and, like every module since `feature_mining`, draws **no arrow at all** into or out of any other node in this diagram — it imports only `common`. It coordinates research workflows: a `ResearchWorkflow` registry (seven-state lifecycle, `created`→`queued`→`running`→`paused`→`completed`/`failed`→`archived`, `paused`→`running` an ADR-added resumable edge, `archived` reachable from every non-terminal status) plus a separate `WorkflowStep` entity (its own event-derived `pending`/`running`/`completed` status, read from the parent workflow's shared event log) and a separate, purely declarative `WorkflowDependency` entity (tracked and queried via `list_outstanding_dependencies`, never automatically enforced — its own field model names no blocked step to gate). `workflow_type`/`current_stage`/`step_name`/`source_module` are all open, unvalidated strings. Deliberately separate from `research_scheduler` (M26, self-titled "Research Scheduler & Orchestrator Foundation," a flat job-priority queue with no step ordering or dependency concept) and `challenger.run_challenger_validation` (an imperative, one-shot, non-persisted orchestration of a fixed validation sequence) — neither is imported.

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
| `portfolio` (ADR-0026, docs/42, Milestone 24) | Portfolio Intelligence Engine foundation: registry, allocation, capital budgeting (closed-form inverse-volatility), exposure, correlation, concentration (reported, not enforced), health, stress testing, strategy performance aggregation — **no VaR/ES, no portfolio-level veto** (both blocked on B-15) | `portfolio` | `portfolio_registrations` (insert-only), `portfolio_events` (append-only, kind-discriminated) | Reports only — cannot block, veto, resize, or reject anything this milestone. Never imports `pipeline`; `pipeline` never imports it either (not yet wired, docs/42 §7). Imports `common`, `registry`, `risk`, `edge`, `challenger`, `discovery`, `execution_analysis`, `research` (read-only) |
| `knowledge_graph` (ADR-0027, docs/43, Milestone 25) | Read-only, pull-based intelligence projection of Hypothesis/Feature/Dataset/Instrument/Strategy/StrategyVersion/Experiment/ValidationResult/EvidenceReport/EdgeObservation/ExecutionResult/PortfolioDecision/RegimeClassification nodes (13 types) and their relationships (13 edge types) | `knowledge_graph` | `kg_nodes`, `kg_edges`, `kg_sync_runs` (all append-only) | Never a second source of truth; never a decision path; never computes a feature or re-derives a validation verdict — every field is a copy of an already-persisted upstream value. Sync is explicit and caller-triggered only (no continuous worker). Imports `common`, `research`, `discovery`, `feature_mining`, `challenger`, `edge`, `execution_analysis`, `portfolio`, `marketdata` (all read-only) |
| `meta_research` **(PLANNED, ADR-0025/docs/41 §5, Milestone 28 — not implemented)** | Meta-Research Engine: research yield, research ROI, process-drift detection, productivity ranking — scores the research process itself, not any one strategy | `meta_research` | `research_cycle_metrics` (append-only) | Recommends/ranks only; never auto-rejects or auto-retires a research line |
| Research AI Governor **(PLANNED, ADR-0025/docs/41 §6, Milestone 29 — module home undecided, not implemented)** | Research-agent registry, hallucination prevention, duplicate-research prevention, compute budgeting, research prioritisation, evidence enforcement, unified human-approval gate | TBD | TBD | Never registers a strategy, promotes a challenger, unlocks a holdout, allocates capital, or approves a trade — proposes/ranks/refuses only (docs/41 §6.3) |
| `research_scheduler` (ADR-0028, docs/44, Milestone 26) | Research Scheduler & Orchestrator foundation: five research domains, deterministic job/queue/priority/lifecycle model, `ResearchJobExecutor` Protocol seam for future engines — never generates a hypothesis, never touches strategy logic, no AI/ML/randomness | `research_scheduler` | `research_jobs` (insert-only), `research_scheduler_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`). Builds the deterministic single tick only — no continuous worker/daemon loop this milestone |
| `relationship_discovery` (ADR-0029, docs/45, Milestone 27) | Relationship Discovery Engine foundation: discovers/validates/monitors/scores statistically significant relationships (correlation, rolling correlation, cointegration, lead/lag, relative strength, spread, distance) between financial instruments — never a trading signal, never execution logic, no AI/ML | `relationship_discovery` | `relationships` (insert-only), `relationship_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`). Cointegration/half-life are `Protocol` interfaces with zero concrete implementations this milestone |
| `hypothesis_engine` (ADR-0030, docs/46, Milestone 28) | Hypothesis Engine foundation: creates/manages/tracks structured research hypotheses (evidence references stored, never dereferenced; closed-form priority scoring; six-state lifecycle) — never a trading signal, never execution logic, no AI/ML/LLM. Named `hypothesis_engine`, not the bare `hypotheses`, to avoid collision with the pre-existing `research.hypotheses` | `hypothesis_engine` | `hypotheses` (insert-only), `hypothesis_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`) |
| `validation_evidence_engine` (ADR-0031, docs/47, Milestone 29) | Validation & Evidence Engine foundation: evaluates research hypotheses via six named validation-type `Protocol` interfaces (zero concrete implementations) and grades evidence (grade A/B/C/D/rejected) via a closed-form, weakest-link cascade — never a trading signal, no AI/ML/optimisation. Named `validation_evidence_engine`, not the bare `validation`, to avoid collision with the pre-existing `research.validation` | `validation_evidence_engine` | `validations` (insert-only), `validation_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`) |
| `monte_carlo_scenario_engine` (ADR-0032, docs/48, Milestone 30) | Monte Carlo & Scenario Engine foundation: stress-tests hypotheses via a Simulation record model plus a Scenario Library, seven named simulation-type `Protocol` interfaces (zero concrete implementations), and closed-form Decimal statistics (mean/median/stdev/percentile/drawdown/VaR/CVaR) — never a trading signal, no AI/ML/optimisation/forecasting. Named fully to avoid conceptual confusion with the pre-existing `research.robustness`/`research.metrics.max_drawdown` | `monte_carlo_scenario_engine` | `simulations`/`scenarios` (insert-only), `simulation_events`/`scenario_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`) |
| `behavioural_finance` (ADR-0033, docs/49, Milestone 31) | Behavioural Finance Engine foundation: records/manages evidence of behavioural market phenomena as structured input for the Hypothesis Engine, five-state lifecycle with a mandatory review step, evidence references stored/never dereferenced — never a trading signal, no AI/ML/LLM. No naming collision, bare name kept | `behavioural_finance` | `observations` (insert-only), `observation_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`) |
| `market_universe` (ADR-0034, docs/50, Milestone 32) | Market Universe & Cross-Market Intelligence foundation: authoritative `Market` metadata registry plus a `Relationship` catalog through the same six-state lifecycle `relationship_discovery` uses — no correlation/cointegration calculation, no statistical model, no strength/sample-size gate; every score is caller-supplied. Deliberately separate entity from `relationship_discovery.Relationship` and from `marketdata.instrument_registry` | `market_universe` | `markets`/`relationships` (insert-only), `market_events`/`relationship_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`) |
| `research_registry` (ADR-0035, docs/51, Milestone 33) | Research Experiment Registry foundation: the platform's first module-agnostic cross-cutting research ledger — a `ResearchExperiment` seven-state lifecycle plus a separate one-to-many `ExperimentResult` entity with no lifecycle of its own; no experiment execution, no optimisation, no AI, no statistical calculations. Deliberately separate from `research.experiments` (narrow, hypothesis-gated, backtest-pipeline-coupled) and `registry` (versioning) | `research_registry` | `experiments`/`experiment_results` (insert-only), `experiment_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`) |
| `strategy_evolution` (ADR-0036, docs/52, Milestone 34) | Strategy Evolution Engine foundation: deterministic lifecycle/version-history/evaluation/promotion management for candidate research strategies — a `Strategy` seven-state lifecycle plus separate one-to-many `StrategyRevision`/`StrategyEvaluation` entities, neither with a lifecycle of its own; no trading algorithms, no optimisation, no ML/AI, no backtesting, no alpha generation. Deliberately separate from `strategies`, `registry.strategies`, `challenger`, and `discovery` | `strategy_evolution` | `strategies`/`strategy_revisions`/`strategy_evaluations` (insert-only), `strategy_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`/`research_registry`) |
| `alpha_discovery` (ADR-0037, docs/53, Milestone 35) | Alpha Discovery Engine foundation: deterministic lifecycle/repository/event-sourcing/monitoring for candidate alpha signals — an `AlphaCandidate` seven-state lifecycle plus a separate, first-class `AlphaEvidence` entity (its own `EvidenceRepository`, not event-payload-only) and a separate `AlphaAssessment` entity, neither with a lifecycle of its own; no alpha generation, no statistical calculations, no ML/AI, no trading decisions. Deliberately separate from `discovery` (self-titled "Alpha Laboratory") | `alpha_discovery` | `alpha_candidates`/`alpha_evidence`/`alpha_assessments` (insert-only), `alpha_candidate_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`/`research_registry`/`strategy_evolution`) |
| `research_orchestrator` (ADR-0038, docs/54, Milestone 36) | Research Orchestrator foundation: deterministic coordinator of research workflows — a `ResearchWorkflow` seven-state lifecycle (genuinely resumable `paused` state) plus a separate `WorkflowStep` entity (event-derived status from the parent's shared log) and a separate, purely declarative `WorkflowDependency` entity (queried, never enforced); no background workers, no scheduling, no research execution, no AI, no statistical calculations. Deliberately separate from `research_scheduler` and `challenger.run_challenger_validation` | `research_orchestrator` | `workflows`/`workflow_steps`/`workflow_dependencies` (insert-only), `workflow_events` (append-only, kind-discriminated) | Imports `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`/`research_registry`/`strategy_evolution`/`alpha_discovery`) |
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
| `research_scheduler` (ADR-0028, docs/44, Milestone 26) | `common` only, directly (strictest-leaf contract, same as `feature_mining`) | everything else, directly |
| `relationship_discovery` (ADR-0029, docs/45, Milestone 27) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`) | everything else, directly |
| `hypothesis_engine` (ADR-0030, docs/46, Milestone 28) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`) | everything else, directly |
| `validation_evidence_engine` (ADR-0031, docs/47, Milestone 29) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`) | everything else, directly |
| `monte_carlo_scenario_engine` (ADR-0032, docs/48, Milestone 30) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`) | everything else, directly |
| `behavioural_finance` (ADR-0033, docs/49, Milestone 31) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`) | everything else, directly |
| `market_universe` (ADR-0034, docs/50, Milestone 32) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`) | everything else, directly |
| `research_registry` (ADR-0035, docs/51, Milestone 33) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`) | everything else, directly |
| `strategy_evolution` (ADR-0036, docs/52, Milestone 34) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`/`research_registry`) | everything else, directly |
| `alpha_discovery` (ADR-0037, docs/53, Milestone 35) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`/`research_registry`/`strategy_evolution`) | everything else, directly |
| `research_orchestrator` (ADR-0038, docs/54, Milestone 36) | `common` only, directly (strictest-leaf contract, same as `feature_mining`/`research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance`/`market_universe`/`research_registry`/`strategy_evolution`/`alpha_discovery`) | everything else, directly |
| `registry`, `audit` | `common` | everything else |
| `ai_gateway` | `common`, `registry` (version metadata), read-only context interfaces | **`risk`, `signals`, `pipeline` internals, `marketdata` internals** |
| `portfolio` (ADR-0026, docs/42, Milestone 24) | `common`, `registry` (PF-xx parameter versioning), `risk` (type reuse + `with_assigned_capital_budget`), `edge`, `challenger`, `discovery`, `execution_analysis`, `research` (all read-only; `allow_indirect_imports=True`, same precedent as `discovery`'s own contract) | `api`, `ai_gateway`, `marketdata`, `intelligence`, `strategies`, `pipeline`, `signals`, `learning`, `shadow`, `paper`, `probability`, `feature_mining`, `knowledge_graph`, `meta_research` |
| `knowledge_graph` (ADR-0027, docs/43, Milestone 25) | `common`, `research`, `discovery`, `feature_mining`, `challenger`, `edge`, `execution_analysis`, `portfolio`, `marketdata` (all read-only; `allow_indirect_imports=True`, same precedent as `discovery`/`portfolio`'s own contracts) | everything else, directly — `api`, `ai_gateway`, `risk`, `strategies`, `pipeline`, `signals`, `learning`, `shadow`, `paper`, `probability`, `intelligence`, `registry`, `audit`, `meta_research` |
| `meta_research` **(PLANNED, ADR-0025/docs/41 §5.4, Milestone 28 — not yet in `pyproject.toml`)** | `common`, `discovery`, `edge`, `challenger`, `research` (direct; `allow_indirect_imports`) | `api`, `ai_gateway`/Research AI Governor, `risk`, `strategies`, `pipeline`, `signals`, `portfolio`, `marketdata`, `intelligence` |
| Research AI Governor **(PLANNED, ADR-0025/docs/41 §6.4, Milestone 29 — module home undecided, not yet in `pyproject.toml`)** | `common`, `registry`, `discovery`, `edge`, `feature_mining`, `knowledge_graph`, `meta_research` (read-only) | `risk`, `strategies`, `pipeline`, `signals` |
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
