# Aurum Continuous Intelligence (ACI): Architectural Integration Proposal

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Authority | Owner message "AURUM — ARCHITECTURAL DIRECTIVE: Integrate Continuous Intelligence into the Upcoming GMI Build" |
| Status | **PROPOSED. Design only. Nothing is implemented or authorised by this document** |
| Spend | £0. No data accessed, downloaded or purchased; no engine code; no broker; no frozen file changed |
| Builds on | Ratified GMI baseline (`research/mission/AURUM_*.md`, `GMI_RATIFICATION_RECORD.md`); Market Intelligence Blueprint and its replay, relevance and failure-learning designs (`research/market_intelligence/`); MBIL-1 v1.1, coherence review C1–C4, ADR-MBIL-001 v1.1 (`research/mbil/`) |

**Evidence labels** (as in the GMI baseline):

| Label | Meaning |
|---|---|
| [V] | Verified in the repository during this review |
| [R] | Reported by a committed document |
| [I] | Inferred or proposed by this document |
| [U] | Unknown |

---

## 0. Summary

1. **ACI is not a ninth engine.** GMI already defines all eight engines named in the directive, with one owner per
   record type (`AURUM_MISSION_ARCHITECTURE.md` §1.1) [V]. ACI adds three things that GMI lacks:
   * a **binding lifecycle contract**: OBSERVE → INTERPRET → REMEMBER → HYPOTHESIZE → PREDICT → EVALUATE → LEARN. Every
     stage is owned by an existing engine;
   * a **Lifecycle & Operations Plane**: a fifth cross-cutting plane, next to the deterministic, AI, time and
     governance planes. It runs the loop incrementally and event-driven, and owns no market calculation and no
     market data;
   * **four genuinely new capabilities**, each placed inside an existing engine:
     * market memory with analogue retrieval (EME);
     * news and macro event intelligence (OBS plus the AI plane);
     * stratified prediction evaluation and drift monitoring (EME);
     * evidence-mode separation: REPLAY / LIVE_OBSERVATION / FORWARD_INDEPENDENT (governance plane).
2. **Most of the loop is already designed and partly prototyped:**
   * `mr1` runs observe → forecast → decide → evaluate → investigate, point-in-time and hash-chained, on 2017–21
     replay [V `research/market_intelligence/mr1`];
   * the platform has the record stores, scheduler, orchestrator, knowledge graph, registry, shadow monitoring and the
     fail-closed news interface [V `apps/core/src/aurum_core`].

   **The genuinely missing pieces:**
   * the prediction ledger and evaluator-only outcome store (GMI-3; **not authorised**, ratification R5);
   * incremental watermark processing;
   * the episode / analogue index;
   * news ingestion;
   * the `learning` and `ai_gateway` modules (both stubs);
   * a forward data feed (D12, absent).
3. **The binding constraint is independent evidence, not engineering.**
   * Continuous observation over explored history (2010–2021) can demonstrate mechanics only.
   * The only evidence that can show ACI *understands* markets is **forward predictions recorded before their
     outcomes**. That needs a forward feed, an always-on host and, for AI interpretation, an API budget. **None of
     these exists at £0 today.**
4. **The honest expected behaviour at launch:**
   * many observations, many recorded predictions, mostly baseline-level skill;
   * WAIT / NO TRADE almost always;
   * the system's first real output is **calibrated knowledge of what it does not know**. That is the design intent
     (directive §7), not a defect.
5. **Conflicts with standing decisions that need explicit owner resolution** (§12.1):
   * the ratified prohibition on the prediction ledger, forecasting and GMI-3;
   * the "no LSE data" constraint (LSE is the only connected live vendor);
   * the pending SUI-2 audit decisions B1–B4 (the intraday Market State Engine depends on them);
   * the £0 ceiling versus continuous operation.

---

## 1. ACI's precise position within GMI

### 1.1 Placement

| Question | Answer |
|---|---|
| Is ACI an engine? | **No.** It owns no market calculation, no model and no evidence verdict |
| What is it? | (a) the **lifecycle contract** every engine implements; (b) the **Lifecycle & Operations Plane** that advances the loop; (c) four capability extensions inside existing engines (§4) |
| Who owns ACI's records? | Existing engines, unchanged (MBIL C3: one owner per record type). The plane owns only operational records: watermarks, job runs, health |
| Relation to the Blueprint and MBIL-1 | The Blueprint's cycle (observe → forecast → decide → evaluate → investigate) and MBIL-1 §6 (learning loop) are **the same loop**. ACI makes it the operating mode of GMI rather than a replay demonstration |
| Relation to MTI / SUI | MTI is the MSE transition layer. SUI-1 (frozen v1.2) and SUI-2 (frozen v1.0) are MSE implementations. ACI consumes their records; it never changes them |

### 1.2 The loop, stage by stage

| Stage | Owner | Records (existing GMI types unless marked new) | What "done" means |
|---|---|---|---|
| **OBSERVE** | OBS | `ObservationRecord`, `SourceStatus`; **new subtypes** `ScheduledEvent`, `NewsItem` (§7) | Fact stored with event, available and recorded times; `UNAVAILABLE` is a value |
| **INTERPRET** (deterministic) | BRE, MSE, XMR | `EventRecord`, `EpisodeRecord`, `StateVector`, `TransitionEvent`, `RelationshipRecord`, `DivergenceEvent` | Context derived `as_of(T)` from versioned code |
| **INTERPRET** (contextual) | AI plane (`ai_gateway`) | **new** `InterpretationRecord` (text + enums; label INTERPRETED; contamination flag) | Advisory narrative; never a number, never a fact |
| **REMEMBER** | EME memory | `FindingRecord`; **new** `EpisodeIndexEntry`, `AnalogueQuery` / `AnalogueResult` (§6) | Searchable `as_of` memory, negatives included |
| **HYPOTHESIZE** | HDE (drafts) → EME (registration) | `HypothesisDraft` (PROPOSED), ledger row | Draft passes the mandatory fields and the repackaging check; it is prioritised, not run |
| **PREDICT** | PIE | `PredictionRecord` (extended, §8) | Immutable, hashed and appended before the target interval starts |
| **EVALUATE** | EME evaluator (sole outcome writer) | `OutcomeRecord`, `EvaluationRecord` (**extended** with strata, §8.4) | Scored against baselines once the outcome is available |
| **LEARN** | EME (reliability monitor, investigation, memory) + governance | `ReliabilityFlag`, `InvestigationRecord`, new `FindingRecord` versions, `HypothesisDraft`s; **model changes only through preregistered releases** | Knowledge updated; no silent rule or model change |
| (consumer) **DECIDE** | DIE | `DecisionRecord` | BUY / SELL only above the validated evidence tier; otherwise WAIT / NO TRADE |

### 1.3 What "learning" means here (precise)

Learning has exactly four permitted forms:

| Form | Mechanism | Automatic? |
|---|---|---|
| L-1 Memory update | New `FindingRecord` versions, outcomes, episodes and evaluations become visible at their `learned_at` / `available_time` | Yes (append-only) |
| L-2 Frozen adaptive models | A model whose *adaptation rule* is part of its frozen specification (for example a rolling refit or a recalibration window declared in advance). Its parameter updates are the model working as specified. Its evaluation is prequential: every forecast uses only data available before issue | Yes, within the frozen rule |
| L-3 Flags and investigations | Reliability flags, drift flags, rule-triggered failure investigations, hypothesis drafts | Yes (flags only) |
| L-4 Rule or model changes | A new model version, detector, threshold or feature | **No.** Only through preregistration, a test on independent data and owner approval (GR-18, GR-22) |

**Prohibited:**
* any feedback path that changes a rule, threshold or model because of outcomes it is then evaluated on;
* any "learning" that rewrites a stored prediction or decision (GR-03, GR-28).

---

## 2. Architecture

### 2.1 Engines, planes and stores

```mermaid
flowchart TB
  subgraph LOP[Lifecycle & Operations Plane - ACI runtime]
    WM[(Watermarks /<br/>checkpoints)] --- SCH[research_scheduler<br/>job queue]
    SCH --- ORC[research_orchestrator<br/>workflows]
    HLT[Health + data-quality<br/>monitor - shadow.monitoring]
  end
  CLK[Time plane:<br/>SimulatedClock / RealClock] --> LOP

  subgraph OBS[OBS - Observation Engine]
    SRC[Source adapters:<br/>futures bars, calendars,<br/>ALFRED vintages, news, COT] --> PIT[(Bitemporal store<br/>as_of only)]
  end
  LOP -->|advance as_of T| OBS
  PIT -->|as_of T| BRE[BRE events<br/>and episodes]
  PIT -->|as_of T| MSE[MSE StateVector<br/>and TransitionEvents]
  PIT -->|as_of T| XMR[XMR relationships<br/>and divergences]
  BRE --> CTX[(Context records)]
  MSE --> CTX
  XMR --> CTX

  subgraph EME[EME - Evidence and Memory Engine]
    MEM[(Market memory:<br/>findings, episodes,<br/>analogue index - as_of)]
    LED[(Registry, exposure<br/>and multiplicity ledgers)]
    EVL[Evaluator:<br/>sole outcome writer]
    OUT[(Outcome store)]
    REL[Reliability and<br/>drift monitor]
    INV[Failure investigation]
  end
  CTX --> MEM
  CTX --> PIE[PIE forecasts:<br/>direction / magnitude /<br/>volatility / timing]
  MEM -->|analogue retrieval as_of| PIE
  PIE --> PRED[(Prediction ledger:<br/>immutable, pre-outcome,<br/>mode-labelled)]
  PRED --> EVL
  PIT -->|after available_time| EVL
  EVL --> OUT --> REL
  OUT --> INV
  REL -->|ReliabilityFlag| PIE
  REL -->|ReliabilityFlag| DIE
  INV --> HDE[HDE hypothesis<br/>drafts]
  MEM --> HDE
  HDE --> LED
  LED -->|preregistered tests| PIE

  PRED --> DIE[DIE decision assessment:<br/>BUY / SELL / WAIT / NO TRADE]
  CTX --> DIE
  MEM -.->|advisory only| DIE
  DIE --> DEC[(Decision ledger)]
  DEC --> EVL

  AI[AI plane - ai_gateway:<br/>text and enums only] -.->|InterpretationRecord| MEM
  AI -.->|proposals| HDE
  AI -.->|briefing text| DIE
  CTX -.-> AI
```

**Forbidden edges** (the GMI §4 list, plus four ACI additions):

| # | Forbidden edge | Reason |
|---|---|---|
| F-1 | Outcome store → any OBS / BRE / MSE / XMR / PIE input, except outcomes with `available_time ≤ T` | Look-ahead |
| F-2 | `retro_labels` → anything except the detection-quality evaluator | Retrospective leakage |
| F-3 | AI plane → any numeric field, threshold or model parameter | Two-plane rule |
| F-4 | HDE → detectors, thresholds, memory writes | Single ownership |
| F-5 | DIE → broker, order or `signals` paths | No execution authorisation |
| **F-6** (new) | Lifecycle plane → any market calculation | The plane schedules work; engines compute |
| **F-7** (new) | Analogue retrieval → episodes whose outcome `available_time > T` | An analogue's "what followed" must have been knowable at T |
| **F-8** (new) | `InterpretationRecord` → `FindingRecord`, except via an HDE draft and an EME test | AI text never silently becomes fact |
| **F-9** (new) | Evaluation results → the parameters of the model being evaluated, except inside a frozen L-2 adaptation rule | No optimisation against its own scored outcomes |

### 2.2 The lifecycle contract every engine implements

| Requirement | Definition |
|---|---|
| `advance(from_watermark, to_watermark)` | Processes only facts with `available_time` in (from, to], from `as_of` reads. Emits records with the three times, versions and labels |
| Idempotent | Re-running the same interval yields byte-identical records (content hash), so retries are safe |
| **Batch equivalence** | For any interval, incremental output equals a from-scratch batch recomputation (hash equality). This is a CI test |
| Declared state | Any carried state (for example a rolling baseline or a confirmation history) is checkpointed with its watermark and code hash |
| Declared inputs / outputs | A static manifest used by the scheduler for dependency order and by import contracts |
| Fail-closed | Missing or degraded inputs → `UNAVAILABLE` / `insufficient_data` records, never a silent gap |

---

## 3. Existing components to reuse

The ownership choices are the ratified ones (gap analysis §3). **Nothing is rewritten or deleted.**

| ACI need | Reuse | Location | Status [V] |
|---|---|---|---|
| Bitemporal facts, `as_of`, protected-data refusal | `mr1/pit_store.py` (prototype); `marketdata` L0–L2 (promotion target) | lab / platform | IMPL-R (lab), IMPL-F |
| Availability timestamps and three-time records | `research/mbil/sui1/availability.py` (`RecordStore`) | lab (frozen GMI-1 code) | IMPL, frozen |
| Protected-data guard | `research/mbil/sui1/guards.py` (wraps the frozen TPI guard) | lab | IMPL, frozen |
| Futures sessions, rolls, DST | `sui1/sessions.py` re-exporting `jdata` / `tpi` rules | lab | IMPL, frozen |
| Source adapters and availability rules (CME calendar, ALFRED vintages, FOMC) | `mr1/sources.py`, `fetch_sources.py`, `source_status.json` | lab | IMPL-R |
| Fail-closed calendar / news semantics | `aurum_core.intelligence.news` (`calendar_status = unavailable ≠ clear`) | platform | IMPL-F, no vendor |
| Hash-chained append-only logs | `mr1/ledger.py` (`ChainLog`, `verify`); `aurum_core.audit` | lab / platform | IMPL-R / IMPL-F |
| Replay clock and step discipline | `mr1/replay.py`; `common.clock` (`RealClock`, `SimulatedClock` deferred) | lab / platform | IMPL-R / partial |
| Event bus | `common.eventbus` (in-process; Redis fan-out not built) | platform | IMPL-F |
| Job scheduling and workflows | `research_scheduler` (priority queue, insert-only jobs); `research_orchestrator` (multi-step workflows) | platform | IMPL-F |
| Operational monitoring and alerts | `shadow.monitoring`, `shadow.alerts`, `marketdata.providers.health` | platform | IMPL-F |
| State and transitions | SUI-1 v1.2 engine (frozen); SUI-2 v1.0 spec (frozen, **not implementable until audit B1–B4 are decided**); `mr1/conditions.py` (session-scale, descriptive); `RegimeEngine` / `analytics.regime` (projection targets) | lab / platform | Mixed |
| Behaviour events | TPI Stage I / I.5 catalogue (hash `dc225a13…`) | lab | FROZEN |
| Relationships | `relationship_discovery` + `analytics.{correlation, cointegration, lead_lag}`; `crossindex/xi_events.py` (NQ / ES divergence) | platform / lab | IMPL-F / FROZEN |
| Forecasters (observation mode) | AP-H23 (`academic/pilot/repro.py`), MMF M0–M5 (`research/forecasting`, frozen hashes) | lab | IMPL-R, frozen |
| Calibration primitives | `aurum_core.probability` (Beta-Binomial), `edge` calibration | platform | IMPL-F |
| Decision records with abstention | `mr1/cycle.py` (WAIT 21 / 21); `decision_engine`; `strategies.NoTrade`; `risk` veto | lab / platform | IMPL-R / IMPL-F |
| Failure investigation and repackaging check | `mr1/investigate.py` | lab | IMPL-R |
| Experiment memory | `EXPERIMENT_REGISTRY.csv` (118 rows [V]; 117 at the GMI audit); `FINDINGS_MAP.csv`; `mr1` knowledge base (9 findings); `research_registry`; `knowledge_graph_engine` | lab / platform | IMPL-R / IMPL-F |
| Hypothesis records and priority | `hypothesis_engine` (records; closed-form `priorities.py`); `research.hypotheses` (data gate) | platform | IMPL-F |
| Edge decay | `edge_intelligence`, `research.edge_lifecycle` | platform | IMPL-F |
| Forward observation without orders | `shadow` (structural no-op trade sink) | platform | IMPL-F, never run on futures |

**Not used by ACI** (so no parallel systems): `research_intelligence.relationship_discovery`, `discovery`,
`alpha_discovery`, `strategy_evolution`, `decision_graph`, the portfolio decision engine, `knowledge_graph` (the
non-engine copy), `research_runner` (XAU / LSE-oriented pipeline), `research.autonomous_orchestrator`. They stay
untouched.

---

## 4. New components that are genuinely necessary

Each is the smallest addition that closes a gap. Each lives inside an existing owner.

| # | Component | Owner | Why it cannot be reused | Size [I] |
|---|---|---|---|---|
| N-1 | **Prediction ledger + evaluator-only outcome store** | PIE / EME | Absent (D3, D10). `mr1` logs decisions, not typed predictions | Small. Already GMI-3; **not authorised** (R5) |
| N-2 | **Incremental watermark coordinator** | Lifecycle plane | `research_scheduler` queues jobs but has no notion of data watermarks, checkpoints or batch equivalence | Small: a table of (stream, watermark, state hash) plus an `advance` driver over the scheduler |
| N-3 | **Episode index and analogue retrieval** | EME memory | MBIL-1 §4.6 specifies the episode library; nothing implements it | Medium (§6) |
| N-4 | **Calendar, macro-release and news adapters** | OBS | `intelligence.news` is an interface with no vendor; `mr1/sources.py` covers FOMC + 3 ALFRED series | Medium (§7) |
| N-5 | **Stratified evaluation + drift monitor** | EME | `learning` is a stub; GR-10 rules are unimplemented | Medium (§8.4–8.5) |
| N-6 | **Evidence-mode labelling + external anchoring** | Governance plane | REPLAY vs FORWARD exists only as a principle (GR-03) | Small (§11.2) |
| N-7 | **`ai_gateway` text plane** | AI plane | Stub | Medium; last, needs an API budget |

**Explicitly not proposed:**
* a new database family (the platform target stays Postgres / Timescale per module schema; the lab stays Parquet +
  JSONL);
* a vector database;
* autonomous agents;
* a second knowledge graph;
* a new decision engine;
* a separate "ACI memory".

---

## 5. Continuous observation and learning lifecycle

### 5.1 Three evidence modes (never mixed in one evaluation)

| Mode | Definition | What it can show |
|---|---|---|
| **REPLAY** | Simulated clock over held history. Predictions are issued "as of T", but the data holder already knows the outcomes, and earlier research has explored the period | Mechanics, leakage-freedom, determinism. **Never skill** over explored periods (DEV 2017–21; 2010–16 partly used) |
| **LIVE_OBSERVATION** | Real clock and real incoming data, but at least one independence condition fails: the model was frozen after the period began; its parameters were touched mid-period; or the ledger head is not externally anchored | Operational readiness and indicative skill |
| **FORWARD_INDEPENDENT** | Real clock; model version frozen and hashed **before** the evaluation period; every prediction appended and its chain head externally anchored before its target interval starts; no parameter change outside a frozen L-2 rule; evaluation window and metrics preregistered | **The only mode that can support a skill claim** |

### 5.2 Operating cycle (event-driven, incremental)

| Trigger | Work | Engines | Typical cost [I] |
|---|---|---|---|
| New bar / source batch (watermark advance) | Ingest; quality flags; incremental state, events and relationships | OBS → BRE / MSE / XMR | Seconds; deterministic |
| Scheduled decision times (RTH close, Globex reopen, pre / post scheduled events) | Issue predictions for registered models; decision assessments | PIE, DIE | Seconds |
| Outcome becomes available (`available_time` of the target end) | Evaluate; score; update strata | EME evaluator | Seconds |
| Detected event (transition, divergence, release surprise proxy, headline burst) | Episode index update; analogue retrieval; optional AI interpretation (budgeted) | EME, AI plane | Deterministic part: seconds. AI: only if the trigger rule fires |
| Daily | Reliability / drift monitor; data-quality and health report; memory revisit triggers | EME, plane | Minutes |
| Weekly / monthly (scheduled research) | Hypothesis prioritisation; investigation batch (rule-triggered); memory maintenance | HDE, EME | Minutes; AI optional |
| Human authorisation | Preregistration, model release, data unlock, promotion | Governance | — |

**Efficiency rules:**
* Historical data is read once per code version. Derived streams are checkpointed and recomputed only on a version
  change, never on a schedule.
* AI is invoked only by explicit rules (event, flag, investigation, scheduled briefing), within a daily call budget.

---

## 6. Historical market memory design

### 6.1 Memory layers (one owner and one store each)

| Layer | Contents | Owner / store | Visibility rule |
|---|---|---|---|
| M-1 Facts | Observations, calendars, vintages, news items | OBS bitemporal store | `available_time ≤ T` |
| M-2 Derived context | States, transitions, events, episodes, relationships (versioned by spec / detector) | MSE / BRE / XMR record stores | `available_time ≤ T`; versioned, recomputable |
| M-3 Episode index | One entry per anchor (a transition, event, divergence or scheduled release): the state signature at the anchor (as of the anchor), plus outcome summaries, each with its own `available_time` | EME | Signature: anchor time. Each outcome: its own `available_time` (F-7) |
| M-4 Research memory | Hypotheses, experiments, findings (positive, negative, inconclusive, blocked), scope, limits, exposure, revisit triggers | `research_registry` + `knowledge_graph_engine` (lab: registry CSV, `FINDINGS_MAP.csv`, `mr1` knowledge base) | `learned_at ≤ T` |
| M-5 Prediction memory | Predictions, outcomes, evaluations, reliability flags | PIE / EME ledgers | Prediction at `issued_time`; outcome at its `available_time` |
| M-6 Interpretation memory | AI texts, labelled INTERPRETED, with contamination flag, prompt / model hash | `ai_gateway` schema `ai_advisory` | Never an input to M-1 … M-5 |

### 6.2 Analogue retrieval (deterministic; a PIE model when used to forecast)

| Element | Specification [I] |
|---|---|
| Signature | A frozen, versioned vector:<br>• confirmed MSE state labels;<br>• standardised continuous features (scales estimated only from data with `available_time ≤ T`);<br>• calendar context;<br>• active transition type |
| Similarity | Exact match on categorical labels, then a distance on continuous features. Frozen k and radius. No embeddings in v1 |
| Leakage controls | • Only episodes with outcome `available_time ≤ T` (F-7).<br>• An embargo excludes episodes overlapping the query's own horizon.<br>• Standardisation is as-of |
| Output | • The k analogues and their realised outcomes.<br>• **Effective sample size**, dispersion and the base rate over all episodes.<br>• An out-of-distribution flag when the nearest distance exceeds a frozen quantile of historical nearest distances |
| Ignorance behaviour | If effective N < a frozen minimum, or the query is out of distribution: `NO_COMPARABLE_HISTORY`. No forecast is derived |
| Status | **Retrieval is description** (OBSERVED statistics of past episodes). **An analogue forecast is a PIE model.** It is registered, benchmarked against climatology and must beat it out of sample (directive §7: "historical analogues are not guaranteed predictions") |

### 6.3 Research discoverability (avoid re-investigating rejected ideas)

* **Seed.** Every registry row (118 rows [V]; 74 completed at the GMI audit, with no validated directional or economic edge [R])
  and every findings-map row becomes a `FindingRecord`, citing ledger rows only. Negative findings come first.
* **Search.** By mechanism, feature family, instrument, horizon, data period, verdict and exposure. Full-text search
  uses the store's native index (Postgres full-text in the platform; SQLite FTS in the lab). No separate search
  service.
* **Repackaging check.** `mr1/investigate.py` is extended to the full registry. A draft overlapping a rejected
  mechanism is refused unless it documents a new mechanism or new data, and it counts in the same multiplicity
  family (GR-21).
* **Revisit triggers.** A finding states the condition under which it should be re-examined: new data class, new
  instrument, structural break. The trigger opens a draft; it never re-opens the finding automatically.

---

## 7. News and macroeconomic intelligence design

### 7.1 Sources and availability

| Class | Source (candidate) | `available_time` rule | Label | Status [V/R] |
|---|---|---|---|---|
| Scheduled events (FOMC statement, minutes, SEP; CPI, NFP, GDP …) | federalreserve.gov schedules (held for 2017–19 in `mr1`); BLS / BEA schedules | When the schedule was published (events are known in advance); the event time itself | OBSERVED | FOMC OK; **BLS 403** to automated clients (not circumvented); BEA [U] |
| Released values | ALFRED vintages (first release, then revisions as new facts) | Release time-of-day from the schedule, else conservative | OBSERVED | Graph CSV works for CPIAUCSL / PAYEMS / UNRATE; **FRED API needs a free key** (not configured) |
| Surprise | Consensus medians | — | **UNAVAILABLE** (proprietary) | Proxies only: pre-release drift (PROXY); market-implied policy path (ZQ futures; **not held**) |
| Measured positioning | CFTC COT (Tuesday positions, Friday 15:30 ET) | Publication time | OBSERVED | **CFTC 403** (not circumvented) |
| News headlines | GDELT (free, 15-min cadence) | First-seen + crawl lag; text immutable once stored | OBSERVED (the item); PROXY (dictionary tone); INTERPRETED (LLM classification) | Host not allowed [I]; licence terms to be reviewed [U] |
| Paid news / squawk feeds | — | — | — | Unaffordable at £0 |

### 7.2 Processing (deterministic first)

1. **Ingest and dedupe.**
   * Content hash per item.
   * Entity and instrument tagging from frozen keyword and entity lists (deterministic).
   * Event-type mapping from a frozen taxonomy.
2. **Event detection** (deterministic, as-of):
   * scheduled-event windows;
   * headline-burst detection (count above an as-of rolling baseline);
   * release arrival.

   Emits `EventRecord`s through the BRE detector registry, versioned like any detector.
3. **Macro context** (PROXY): as-of growth, inflation and policy states from first-release vintages and the
   schedule. These are evaluation strata and hypothesis context, never trading inputs until validated.
4. **Contextual interpretation** (AI plane, budgeted):
   * explanation candidates, contradictions and missing information;
   * which assets the item plausibly concerns, as enums;
   * written as an `InterpretationRecord`.

   An interpretation reaches memory as INTERPRETED. It reaches evidence only via F-8.
5. **Reaction measurement** (XMR / BRE, deterministic): the observed price and volatility response after the event
   time, across instruments, recorded as OBSERVED statistics. "Already priced in" stays UNAVAILABLE without
   consensus, unless a PROXY is declared.

### 7.3 Contamination

* Any LLM reading of a news item dated before the model's training cutoff is **CONTAMINATED_HISTORICAL**
  (GR-24).
* Deterministic tagging and dictionary tone are not contaminated.
* A model upgrade moves the cutoff, so a forward period interpreted by a newer model must be re-labelled
  contaminated for that model.

---

## 8. Prediction and feedback architecture

### 8.1 `PredictionRecord` (extends GMI §2; immutable)

| Field group | Fields |
|---|---|
| Identity and chain | `prediction_id`, `prev_hash`, `record_hash`, `mode` ∈ {REPLAY, LIVE_OBSERVATION, FORWARD_INDEPENDENT}, anchor reference (for forward) |
| Model | `model_id@version` (frozen code and parameter hash), L-2 adaptation state hash, training-data `available_time` bound (must be < `issued_time`) |
| Target | Instrument / contract rule; quantity ∈ {direction, magnitude, volatility, timing}; exact measurement rule; horizon `[target_start, target_end]`; `target_start ≥ issued_time + latency` |
| Forecast | Direction: P(up) and P(flat band) where defined. Magnitude / volatility: quantiles or a distribution. Timing: discrete-time hazard over declared bins, or a time-to-event distribution with censoring rule |
| Uncertainty | Predictive interval, plus estimation uncertainty (parameter or ensemble dispersion), kept separate |
| Confidence | Calibrated probability where the model has a calibration record. Otherwise **`UNCALIBRATED`** (never a made-up confidence) |
| Context | Snapshot hash of `as_of(issued_time)`; state labels at issue; data-quality status; `UNAVAILABLE` inputs listed |
| Invalidation | Observable, time-bounded conditions under which the forecaster would **withdraw** the view. A withdrawal is a new record; **the original is still scored** (no cherry-picking) |
| Labels | Per-field epistemic labels; AI contamination flag (if any interpretation was consulted) |

### 8.2 Evaluation (EME evaluator, sole outcome writer)

* **Gating.** Outcomes are written only after the target's `available_time`. The evaluator has its own read path.
  A planted future outcome must be invisible (mutation test).
* **Baselines.** Every model has registered baselines, scored on the same targets:

  | Quantity | Baselines |
  |---|---|
  | Direction | Climatology (base rate); random walk |
  | Volatility | Persistence; HAR / AP-H23 |
  | Magnitude | Unconditional quantiles |
  | Timing | Unconditional hazard |

* **Coverage.** All predictions are scored, including withdrawn and LATE ones. Missing outcomes are CENSORED with a
  reason, never dropped.

### 8.3 Measures (proper scoring first; accuracy as secondary)

| Directive item | Primary | Secondary |
|---|---|---|
| Directional accuracy | Brier and log score vs climatology (skill score) | Hit rate vs base rate, with interval |
| Magnitude accuracy | CRPS / pinball loss on quantiles; QLIKE for variance | Mincer–Zarnowitz slope and intercept; MAE of log range |
| Timing accuracy | Discrete-time hazard Brier score (per bin, censoring-aware); CRPS of time-to-event | Median timing error over the events that occur |
| Probability calibration | Calibration slope and intercept; reliability diagram; PIT histogram uniformity | Expected calibration error (binned, declared bins) |
| By instrument, timeframe | Stratified scores with block-bootstrap intervals | — |
| By market state | Strata = state labels **at issue time** (MSE / `mr1.conditions`), never at outcome | — |
| By economic conditions | Strata = macro PROXY states at issue time (§7.2) | — |
| Deterioration, drift | §8.5 | — |

**Rules for strata:**
* Strata are declared before scoring.
* Cells below a frozen minimum sample are reported as NOT_ASSESSABLE.
* Stratified results are descriptive unless preregistered, so they do not multiply hypotheses silently.

### 8.4 Feedback paths

1. **Evaluation → memory (L-1):**
   * `EvaluationRecord`s are visible from their `available_time`;
   * model scorecards are versioned findings.
2. **Evaluation → reliability monitor (L-3):** flags, consumed by PIE (marks the model) and DIE (NO TRADE for
   dependent decisions).
3. **Evaluation → investigation (L-3).** Rule-triggered per the failure-learning design §1:
   * misses outside the 95% interval;
   * large wins and losses;
   * a 5% random WAIT sample.

   Each investigation uses the mechanical attribution categories and the anti-hindsight rules (episode quarantine,
   recurrence ≥ 5, rate limit).
4. **Investigation → HDE draft → EME preregistration → test on independent data → model release (L-4).** Human
   approval is required.

### 8.5 Deterioration and drift monitor (frozen rules per model; flags only)

| Signal | Rule family [I] |
|---|---|
| Loss vs benchmark | CUSUM / Page–Hinkley on the loss differential against the registered baseline |
| Calibration | Rolling calibration slope outside a declared band (GR-10 example: [0.8, 1.2]) |
| Interval coverage | Rolling coverage of the 90% interval outside binomial bounds |
| Relationship decay (XMR) | Rolling estimate leaves its as-of stability band; breakpoint test on the rolling series |
| Finding decay | Out-of-sample effect sign or size outside the finding's stated scope; this opens its revisit trigger |
| Input drift | Distribution shift of key inputs vs the training window (OOD flag, as in §6.2) |

Flags never change a model. Thresholds are frozen in each model's registration before use.

---

## 9. Data requirements and missing dependencies

| Need | Required for | Held / available | Missing | Cost / path |
|---|---|---|---|---|
| NQ 1m CME 2010–2021 | REPLAY of the whole loop; analogue index; state | **Held** (explored; mechanics only) | — | £0 |
| NQ / ES LSE 1m 2017–21 | XMR v0 replay | Held | — | £0 (subject to the standing "no LSE data" constraint, §12.1) |
| Cross-asset bars (ZN, 6E, GC, CL, VIX proxy) | XMR beyond NQ / ES; macro reaction | Not held | D9 | Quotes only ($0.26 daily, $4.51 hourly, 2010–21); purchase barred now |
| **Forward futures feed** | LIVE_OBSERVATION / FORWARD_INDEPENDENT | **Absent** (D12). The only connected live vendor is LSE (proxy-authenticated) | Feed | Owner decision. LSE is barred by the standing constraint, and its tape ≠ CME (69% of prints match) [R] |
| Scheduled-event calendars | §7 | FOMC 2017–19 cached | BLS (403), BEA [U], forward schedules | Free; needs network allowances; BLS blocks automated clients |
| Macro vintages | §7 | 3 ALFRED series cached | Wider series set; FRED API key | Free key (credential request) |
| News headlines | §7 | None | GDELT ingest | Free; host allowance; licence review |
| Measured positioning | BRE / XMR context | None | CFTC COT | Free source, but 403 to automated clients |
| Order flow at scale | Liquidity dimension | mbp-1 ≈ 3.9% coverage | D8 | Paid; not proposed |
| Verified account / execution rules | DIE risk constraints | Missing (D11) | Official rule pages | £0 (owner supplies) |
| Always-on host | Continuous operation | **None.** This cloud container is ephemeral | Host | Owner decision (§10) |
| Durable storage | Reproducibility | Ephemeral `/home/user/aurum_data` (2.8 GB) [V] | Backup (X-9) | Owner decision |
| LLM API budget | AI plane (N-7) | None | Credential and budget | Paid; post-cutoff forward use only |
| MSE intraday state | Strata; analogues; transitions | SUI-1 v1.2 (frozen; D2 verdict INSUFFICIENT_EVIDENCE); SUI-2 v1.0 frozen | **SUI-2 audit decisions B1–B4** | £0 (owner decisions) |

---

## 10. Storage, computational and operating-cost implications

Figures are order-of-magnitude estimates [I]. Prices must be re-quoted before any approval (GR-15).

| Item | Estimate | Basis |
|---|---|---|
| Forward 1-min bars | ≈ 350k bars per instrument-year (23 h × 60 × 252). 8 instruments ≈ 2.8M rows / year ≈ 60–150 MB / year in Parquet | Arithmetic |
| Predictions | 10 models × 8 instruments × 3 horizons × 1 / day ≈ 60k records / year ≈ 100–200 MB / year (JSONL) | Arithmetic; 2–3 KB per record |
| Derived context (30-min state, events, relationships) | Tens of MB / year | Arithmetic |
| News (GDELT, filtered at ingest to the finance / macro subset) | [U]. The unfiltered feed is large; a filter is mandatory before storage | — |
| Historical replay compute | Daily / overnight loop 2010–21, 8 markets ≈ 72k decision records: minutes on one CPU [R Blueprint §7]. Intraday 30-min state: minutes | Blueprint; SUI-1 D2 run |
| Incremental daily compute | Seconds to minutes per day on one small CPU | Watermark design |
| LLM | Blueprint estimate ≈ $0.06 per daily note; forward shadow ≈ $15–25 per market-year [R 2026-11-09, **re-verify**]. Historical batch use is contaminated and not recommended beyond a small mechanics demo | Blueprint §5 |
| Host | Options: owner-provided computer; a small VPS; scheduled CI runners; scheduled cloud sessions. **Each has a cost or usage implication** [U]. None is free and suitable for 24 × 5 operation without owner choice | — |
| Forward data | The dominant cost [U]; unknown until the owner selects a vendor | D12 |

**Implication.** At the £0 ceiling, ACI can be built and fully verified in REPLAY on held data and synthetic data.
LIVE_OBSERVATION and FORWARD_INDEPENDENT need owner spending decisions: a feed, a host and optionally an LLM budget.

---

## 11. Leakage prevention and research governance

### 11.1 Leakage controls (each a CI test, building on GR-02 … GR-04, GR-17, GR-20)

| # | Control | Test |
|---|---|---|
| LK-1 | `as_of(T)` is the only read path for every engine | Static import contract |
| LK-2 | Prefix truncation: deleting every fact with `available_time ≥ T` leaves all records up to T byte-identical | Truncation harness (0 mismatches) |
| LK-3 | Future perturbation invariance | Randomise facts after T; records up to T unchanged |
| LK-4 | **Batch equivalence** of incremental processing | Incremental vs batch hash equality |
| LK-5 | Training-window bound < `issued_time` on every model version | Assertion in the prediction writer |
| LK-6 | Prediction appended before `target_start`; chain head anchored (forward) | Hash-chain verification; anchor check |
| LK-7 | Evaluator isolation: planted future outcome invisible | Mutation test |
| LK-8 | Analogue outcome visibility (F-7) and embargo | Retrieval-time assertion; planted-outcome test |
| LK-9 | Memory invisible before `learned_at`; advisory-only invariance (decisions identical with and without memory, as in M-R1.1) | Injection test |
| LK-10 | Vintage discipline: a revision cannot change any record issued before its `available_time` | Vintage test |
| LK-11 | Strata from issue-time labels only | Schema rule and test |
| LK-12 | AI contamination flag mandatory; INTERPRETED never enters numeric fields (F-3, F-8) | Schema and import contract |
| LK-13 | Protected data refused (2022+ all instruments; contaminated files; the LSE 2024–26 copy) | Guard tests (GR-11) |
| LK-14 | Retrospective onsets and confirmations (`retro_labels`) isolated (F-2) | Mutation test (SUI pattern) |

### 11.2 Governance additions (proposed; for ratification, not yet binding)

| ID | Proposed requirement |
|---|---|
| GR-31 | **Evidence modes.** Every prediction, evaluation and report carries REPLAY / LIVE_OBSERVATION / FORWARD_INDEPENDENT. Skill claims only from FORWARD_INDEPENDENT; aggregates never mix modes |
| GR-32 | **External anchoring.** Forward ledger chain heads are published to a third-party timestamp at a declared cadence (for example a signed commit pushed to the remote repository; £0). This is outward-facing, so it needs its own authorisation |
| GR-33 | **Continuous-discovery multiplicity.** Primaries from the continuous loop use a predeclared online error-control procedure (for example alpha-investing or LORD), recorded in the ledger, within the existing rate limit (≤ k primaries per quarter, failure-learning §4) |
| GR-34 | **Claim promotion path.** INTERPRETED → HDE draft → preregistered EME test → finding. No other path makes an AI statement a fact |
| GR-35 | **Ignorance outputs are first-class:** `UNAVAILABLE`, `UNCALIBRATED`, `NO_COMPARABLE_HISTORY`, `NOT_ASSESSABLE`, `INSUFFICIENT_EVIDENCE` are valid results and are counted, not suppressed |
| GR-36 | **Batch equivalence** (LK-4) is part of the GMIS acceptance checklist |
| GR-37 | **No self-tuning on scored outcomes** (F-9). L-2 adaptation rules are frozen with the model |

### 11.3 Data-budget discipline

* Forward data is the only replenishing source of independent evidence.
* Each FORWARD_INDEPENDENT window is spent once per frozen batch of models: preregistered window, metrics and
  decision rule (GR-14). It is then recorded in the exposure ledger.
* Re-using a forward window to choose among models turns it into development data for those models.

---

## 12. Staged implementation roadmap

### 12.1 Owner decisions needed before any stage

| # | Decision | Why |
|---|---|---|
| OD-1 | Ratify ACI as the GMI lifecycle contract and the Lifecycle & Operations Plane (§1), and GR-31 … GR-37 | Architecture |
| OD-2 | **Lift or keep the ratified prohibition** on the prediction ledger, forecasting and GMI-3 (ratification R5; standing constraints) | ACI-2 onwards depends on it |
| OD-3 | SUI-2 integrity audit B1–B4 | The intraday MSE state used for strata and analogues |
| OD-4 | Forward feed choice and budget. The standing "no LSE data" constraint applies to the only connected live vendor | LIVE_OBSERVATION / FORWARD_INDEPENDENT |
| OD-5 | Always-on host and durable storage | Continuous operation; reproducibility (X-9) |
| OD-6 | Network allowances and free credentials (FRED key; federalreserve.gov; GDELT) | §7 |
| OD-7 | LLM budget (optional; last) | AI plane |

### 12.2 Stages

| Stage | Content | Engines | Depends on | Data / cost | Buildable now at £0? | Acceptance (all required) |
|---|---|---|---|---|---|---|
| **ACI-0** Contracts | Record schemas (§1.2, §8.1); lifecycle contract (§2.2); evidence modes; forbidden-edge contracts; GR-31 … 37 text | All (documents) | OD-1 | £0; documents | **Yes** (after OD-1) | Owner ratification; schema review |
| **ACI-1** Memory seed and discoverability | `FindingRecord`s for all registry and findings-map rows (negatives first); registry-wide repackaging check; `learned_at` visibility; search (= part of GMI-5) | EME, HDE | ACI-0 | £0; repository records only | **Yes** | Reproduces K and row hashes; known duplicates flagged; invisibility before `learned_at` |
| **ACI-2** Prediction ledger, outcome store, evaluator, reliability monitor (= GMI-3 + N-5) | Typed predictions; evaluator-only outcomes; scoring (§8.3); drift rules (§8.5); AP-H23 / MMF wrapped unchanged and re-emitted as REPLAY | PIE, EME | ACI-0; **OD-2** | £0; synthetic, then held data (REPLAY) | Technically yes; **blocked by R5** until OD-2 | Byte-identical forecasts vs frozen outputs; LK-5 / 6 / 7 pass; every record labelled REPLAY |
| **ACI-3** Incremental runtime | Watermark coordinator over `research_scheduler`; `advance` for OBS + the MSE projection; health monitor reuse; simulated-clock replay of held data | Plane, OBS, MSE | ACI-0; GMI-1 code | £0; held data | **Yes** | LK-1 … LK-4 pass (batch equivalence 100%); idempotent reruns; replay log hash stable |
| **ACI-4** Episode index and analogue retrieval | M-3 index from state / transition / event anchors; retrieval with effective N, OOD and ignorance outputs; the analogue forecaster registered as a PIE model | EME, PIE | ACI-1, ACI-3; OD-3 for intraday SUI-2 state (else session-scale `mr1.conditions` only) | £0; held data (REPLAY) | Partly (session-scale) | LK-8 pass; the analogue forecaster scored vs climatology in REPLAY (mechanics, no claim) |
| **ACI-5** Calendar and macro intelligence | Adapters for FOMC, ALFRED (wider set), BLS / BEA where reachable; scheduled-event registry; macro PROXY strata; event windows as BRE detectors | OBS, BRE, EME | ACI-3; **OD-6** | Free sources; network allowances and a free key | After OD-6 | Availability-rule tests per source; vintage test LK-10; `UNAVAILABLE` where unreachable |
| **ACI-6** Decision assessments in replay (= GMI-6) | `DecisionRecord` from PIE + context; evidence-tier gate; WAIT vs NO TRADE; invalidation on every record | DIE | ACI-2; D11 for any account-level output | £0 | After OD-2 | 100% of steps persisted; no BUY / SELL below the tier (expected: none) |
| **ACI-7** Live observation | Real clock; forward feed; the incremental loop running continuously; predictions labelled LIVE_OBSERVATION | All | ACI-2, ACI-3, ACI-6; **OD-4, OD-5** | Feed and host costs [U] | No | Uptime and data-quality targets; clock audit; zero leakage-test failures |
| **ACI-8** Forward independent evaluation | Frozen model batch; preregistered window and metrics; external anchoring (GR-32) | PIE, EME | ACI-7; anchoring authorisation | Feed / host | No | Anchored chain verified; preregistered evaluation run once per window |
| **ACI-9** News intelligence | GDELT ingest with filter; deterministic tagging and burst detection; reaction measurement | OBS, BRE, XMR | ACI-5; OD-6 (+ licence review) | Free; storage [U] | No | Dedupe and availability tests; burst detector truncation 0 mismatches |
| **ACI-10** AI interpretation plane (= GMI-9) | `ai_gateway` text and enums; `InterpretationRecord`; event-triggered and budgeted; forward-only value assessment | AI plane, HDE, DIE (text) | ACI-7; OD-7 | API cost | No | F-3 / F-8 contracts green; contamination flag 100%; call budget respected |
| **ACI-11** Cross-market expansion | XMR on multi-asset bars; relationship decay monitoring | XMR, EME | GMI-7; D9 purchase | Paid | No | Truncation 0 mismatches; no causal wording (lint) |

**Critical path:** OD-1 → ACI-0 → ACI-1 and ACI-3 (in parallel; £0 now) → (OD-2) ACI-2 → ACI-6 → (OD-4, OD-5) ACI-7
→ ACI-8.

**Independent of the paid path:** ACI-4 (session-scale), ACI-5 (after OD-6).

### 12.3 What can be built immediately vs what needs more

| Category | Stages |
|---|---|
| £0, held / synthetic data, no new authorisation beyond the stage approval | ACI-0, ACI-1, ACI-3, ACI-4 (session-scale) |
| £0, but blocked by a standing prohibition | ACI-2, ACI-6 (prediction ledger and forecasting: OD-2) |
| £0, needs network allowances or credentials | ACI-5, ACI-9 (OD-6) |
| Needs spending decisions | ACI-7, ACI-8 (feed, host), ACI-10 (LLM), ACI-11 (data) |
| Needs a research outcome, not engineering | Any BUY / SELL output (a validated directional forecaster does not exist) |

---

## 13. Research principles, restated as design behaviour

| Directive principle (§7) | Design behaviour |
|---|---|
| Continuous observation is not proof of intelligence | Skill claims only from FORWARD_INDEPENDENT (GR-31). REPLAY demonstrates mechanics |
| More data is not automatically better | Sources are added only through a stage with an availability rule and a declared use. Unfiltered news is not stored |
| Historical analogues are not guaranteed predictions | Retrieval is description; an analogue forecast is a PIE model that must beat climatology (§6.2) |
| A recognised pattern does not establish economic value | Findings carry scope and economic-materiality status. DIE requires the validated tier, costs and expected net value |
| Recognise uncertainty and refuse manufactured confidence | Ignorance outputs (GR-35); `UNCALIBRATED`; `NO_COMPARABLE_HISTORY`; WAIT / NO TRADE defaults |
| Do not optimise against contaminated historical outcomes | F-9, GR-37; explored periods labelled; data-budget discipline (§11.3); LLM contamination (GR-24) |

---

## 14. Preservation statement

* No frozen file was changed:
  * SUI-1 v1.2 and its D2 verdict INSUFFICIENT_EVIDENCE;
  * SUI-2 v1.0;
  * MMF, AP-H23, TPI, PSP / SMT;
  * every freeze record.
* No registry row was changed.
* The ratified mission documents are unchanged. This proposal is a new file.
* Not authorised by this document:
  * any implementation;
  * the prediction ledger, forecasting, GMI-3;
  * data downloads or purchases;
  * network or credential changes;
  * broker connectivity, live or paper trading.

**Stopped. Awaiting owner review and authorisation.**
