# Aurum Mission Architecture: General Market Intelligence System (GMIS)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Status | **PROPOSED** (architecture and planning only; owner approval required) |
| Authority | Owner message "AURUM — MISSION ALIGNMENT: GENERAL MARKET INTELLIGENCE SYSTEM" |
| Spend | £0. No engine implemented, no module rewritten, no frozen experiment touched, no protected data accessed, no registry change |
| Companion documents | `AURUM_EXISTING_CAPABILITY_MAP.md`, `AURUM_GAP_ANALYSIS.md`, `AURUM_DEPENDENCY_GRAPH.md`, `AURUM_DEVELOPMENT_ROADMAP.md`, `AURUM_GOVERNANCE_REQUIREMENTS.md` |

**Evidence labels:**

| Label | Meaning |
|---|---|
| [V] | Verified in the repository during this audit (path given) |
| [R] | Reported by a committed document |
| [I] | Inferred by this audit |
| [U] | Unknown |

---

## 0. Position in one page

1. **The mission is already partly specified, twice.** Two earlier architectures cover most of it.
   * **Market Intelligence Blueprint** (2026-11-09, `research/market_intelligence/`): observe → forecast → decide →
     evaluate → investigate. Partly built as `mr1` (point-in-time replay kernel, knowledge base, 21 tests at M-R1, more added in M-R1.1).
   * **MBIL-1** (2026-11-19, `research/mbil/`): seven components, with a coherence review (corrections C1–C4) and a
     canonical state ADR. Its first implementation, SUI-1, is preregistered and **awaiting authorisation**.

   **GMIS is the umbrella over both, not a third parallel architecture** (§3). Nothing in either is superseded. The
   MBIL-1 coherence corrections C1–C4 are adopted as binding.
2. **The platform already has many of the parts, but they have not run on real futures data.** The governed platform
   (`apps/core/src/aurum_core`, 45 modules) has deterministic substrates for nearly every capability:
   * marketdata;
   * regime;
   * relationships;
   * hypotheses;
   * validation;
   * knowledge graphs;
   * decision records;
   * risk.

   It has **not been run on a certified real futures dataset** [R `docs/39`; MBIL-1 §0]. The research lab has the real
   data, the evidence and the point-in-time discipline, but runs as scripts.
3. **The scientific state is sobering, and the architecture must respect it** [V `research/two_model/EXPERIMENT_REGISTRY.csv`].
   * 74 completed outcome studies: no validated directional or economic edge.
   * The only independently replicated forecasting results are **volatility / magnitude**: MMF T2/T3 and AP-H23 (H23
     replication 6 of 6).
   * A correct GMIS will therefore output **WAIT / NO TRADE almost always** today. That is the intended behaviour,
     not a defect.
4. **The binding resource is clean independent data, not code.**
   * DEV 2017–2021 is exhausted.
   * 2010–2016 is partly used.
   * LSE VAL 2022–2023 has been viewed.
   * The LSE 2024–2026 copy is PREVIOUSLY ACCESSED / UNCERTAIN (VCOD-1 decision record).

   Genuinely independent evidence can now come only from **new instruments, never-viewed vendor tapes (by
   authorisation) or forward operation**. GMIS must treat independent data as a governed, spendable budget.

---

## 1. Mission and capability definitions

| # | Mission item (owner) | GMIS capability | Code |
|---|---|---|---|
| 1 | Observe markets across instruments, asset classes and horizons | **Observation Engine** | OBS |
| 2 | Understand structure, states, transitions and participant behaviour | **Behaviour Recognition Engine** (events) + **Market State Engine** (states and transitions) | BRE, MSE |
| 3 | Interpret relationships between markets and information events | **Cross-Market Relationship Engine** (with event context from OBS) | XMR |
| 4 | Generate and evaluate hypotheses about mechanisms | **Hypothesis Discovery Engine** (generation); evaluation is owned by EME | HDE |
| 5 | Forecast outcomes with calibrated uncertainty | **Predictive Intelligence Engine** | PIE |
| 6 | Produce BUY / SELL / WAIT / NO TRADE when justified | **Decision Intelligence Engine** | DIE |
| 7 | Learn from predictions, outcomes and failed experiments | **Evidence and Memory Engine** | EME |
| 8 | Recognise when models or explanations are no longer reliable | EME reliability monitor + PIE model monitoring (flags only) | EME / PIE |

### 1.1 Capability contracts (what each owns; one owner per concept and record type, MBIL C3)

| Code | Owns | Emits (record types, §2) | Must never |
|---|---|---|---|
| **OBS** | Source adapters; the bitemporal store; session / roll / calendar contracts; capability registry (what is measurable where); data-quality flags | `ObservationRecord`, `SourceStatus` | Back-fill unavailable data; derive anything from outcomes |
| **BRE** | Frozen, versioned **event** detectors (breach, failure, displacement, sweep); relations; episodes | `EventRecord`, `EpisodeRecord` | Emit continuous state; change a detector without a new version |
| **MSE** | The factorised **StateVector** (ADR-MBIL-001); hysteresis; projections onto the legacy regime labels; **transition lifecycle** (MTI) | `StateVector`, `TransitionEvent` (versioned) | Use full-sample statistics; read retrospective onsets (t₀) |
| **XMR** | Cross-instrument relationship estimates (correlation, beta, lead / lag, cointegration, divergence events) with point-in-time stability | `RelationshipRecord`, `DivergenceEvent` | Label any relationship as causal; use future windows |
| **HDE** | Hypothesis **drafts** from memory, findings, literature and human or AI proposals; repackaging checks | `HypothesisDraft` (status PROPOSED) | Freeze, run or score a hypothesis (EME only) |
| **PIE** | Forecasting models per (instrument, horizon, quantity); calibration; model registry; per-model monitoring | `PredictionRecord` (direction, magnitude, volatility and uncertainty kept separate) | Write outcomes; revise a stored prediction |
| **EME** | Preregistration and freeze; the multiplicity and exposure ledgers; the **evaluator** (sole outcome writer); scoring; findings memory; reliability monitor; failure investigation | `OutcomeRecord`, `EvaluationRecord`, `FindingRecord`, `LedgerRow`, `ReliabilityFlag`, `InvestigationRecord` | Let a finding cite an unregistered run; expose memory before `learned_at` |
| **DIE** | The decision policy: expected net value under costs and uncertainty; evidence-tier gate; risk constraints (platform `risk` veto); WAIT / NO TRADE as defaults | `DecisionRecord` (BUY / SELL / WAIT / NO TRADE, plus evidence, confidence, invalidation, risk) | Act on any input below its evidence tier; place an order (no broker path) |

### 1.2 Cross-cutting planes (not capabilities)

| Plane | Scope | Rule |
|---|---|---|
| **Deterministic plane** | Every number: features, states, relationships, probabilities, sizes, scores | Versioned code; replayable; fingerprinted (docs/04 §9) |
| **AI interpretation plane** | `ai_gateway` (stub today) | Text and enumerations only: explanations, competing hypotheses, contradictions, questions. Output reaches a number only after it becomes an HDE draft that EME tests on independent data. Any LLM replay before the model's training cutoff is **contaminated** (Blueprint §2.3) |
| **Time plane** | Replay clock (`SimulatedClock`) / live clock (`RealClock`), `as_of(T)` | Every read is `as_of`; outcomes are revealed only after their `available_time` |
| **Governance plane** | Guards, labels, ledgers, approvals, freeze records | See `AURUM_GOVERNANCE_REQUIREMENTS.md` |

---

## 2. Core record types (one owner each; all carry the three times)

Every record carries:
* `event_time`: what the datum describes;
* `available_time`: the first time it could have been acted on;
* `recorded_time`: the wall clock when it was written;
* `versions`: code, spec, data-manifest and model hashes;
* an epistemic `label`: OBSERVED / PROXY / INFERRED / INTERPRETED / RETROSPECTIVE / METADATA (MBIL-1 §3.1).

| Record | Owner | Key fields | Notes |
|---|---|---|---|
| `ObservationRecord` | OBS | instrument, contract, field, value, vintage, quality flags | `UNAVAILABLE` is a value (fail-closed, `intelligence.news` semantics) |
| `EventRecord` / `EpisodeRecord` | BRE | detector id@version, level, direction, cluster id | TPI v1 detectors registered unchanged |
| `StateVector` | MSE | vol_level, vol_change, directionality, liquidity, stability (raw and confirmed) | ADR-MBIL-001. Liquidity = `unavailable` outside the mbp-1 windows |
| `TransitionEvent` | MSE | type, version, status ∈ {CANDIDATE, CONFIRMED, FAILED, CENSORED} | A new version per status change; no back-propagation |
| `RelationshipRecord` | XMR | pair, measure, window, estimate, CI, stability flag | Label = OBSERVED (statistic), never causal |
| `HypothesisDraft` | HDE | mechanism, falsification, controls, required data, exposure check, repackaging check | Status PROPOSED only |
| **`PredictionRecord`** | PIE | model id@version, target definition (quantity, interval), forecast distribution or point and interval, calibration version, `issued_time` | **Immutable. Written and hashed before the target interval starts** (G-3) |
| `OutcomeRecord` | EME evaluator | target id, realised value, `available_time` = end of the horizon | Never readable as an input before its `available_time` |
| `EvaluationRecord` | EME | scores (QLIKE, Brier, CRPS, MZ), calibration, comparison with baselines | — |
| **`DecisionRecord`** | DIE | action ∈ {BUY, SELL, WAIT, NO TRADE}, evidence references (prediction / state / finding ids), confidence, **invalidation conditions**, risk constraints, expected net value, costs | Persisted for every decision step, including WAIT (Replay design §5) |
| `FindingRecord` | EME memory | ledger refs, scope, `learned_at`, limits, revisit-by | Cites ledger rows only |
| `ReliabilityFlag` | EME | model / finding id, rule triggered, window | Flags only; never changes a model automatically |

**WAIT vs NO TRADE** (proposed definitions):
* **WAIT:** the system is operational and has evidence-qualified inputs, but no action clears the expected-net-value
  and evidence-tier thresholds now. A conditional plan may be stated.
* **NO TRADE:** action is **not permitted**, because of:
  * missing or degraded data;
  * an `UNAVAILABLE` calendar or news context;
  * a model under a ReliabilityFlag;
  * an evidence tier below the minimum;
  * a risk veto;
  * protected-period or governance blocks.

---

## 3. How the existing architectures fold in

| Existing architecture | Status | Its place in GMIS |
|---|---|---|
| **Governed platform** `aurum_core` (ARCHITECTURE.md; docs/00–83; 67 ADRs) | Implemented substrates, proven mostly on fixtures | The promotion target of every capability. Its two-plane rule, `MarketView`, dual clock, L0–L3 layers, fingerprints and risk veto are **binding infrastructure** |
| **Market Intelligence Blueprint** + replay / relevance / failure-learning designs (2026-11-09) | `mr1` built and tested; MR2 ran on 2010–16 (STOP) | **OBS** (bitemporal store, source adapters, replay clock), **PIE** (forecasters, relevance ladder), **DIE** (expected-net-value with abstention), **EME** (evaluator, failure investigation). The blueprint principles are adopted (Governance GR-01…GR-10) |
| **MBIL-1** v1.0 / v1.1 + coherence review + ADR-MBIL-001 (2026-11-19) | Design. SUI-1 preregistered; not authorised | **OBS** (MOE), **BRE**, **MSE** (MSE + MTI), **HDE**, **EME** (EEE + Market Memory), **DIE** (IDL = evidence-tier gate + briefing). Corrections C1–C4 and leak barriers are binding. **Roadmap stages S0–S8 are reused as GMIS milestones** |
| **TPI programme** | Stage I / I.5 frozen catalogue; Stage II design NO-GO for execution | A BRE detector family (registered unchanged) plus TPI-owned INFERRED cohort annotations |
| **MMF / AP-H23** | Independently replicated magnitude / volatility forecasters (2010–16; 2017–21 DEV) | The first PIE models, in **observation mode**. They forecast **magnitude / volatility only**, never direction (VCOD-1 decision: unsuitable for overnight risk) |
| **PSP / SMT (H-XI-1)** | Cost-excluded; no economic edge | An XMR divergence-event family. Kept as a measurable relative-strength phenomenon, **not "smart money"** |
| **Regime engines** (`intelligence.RegimeEngine`, `analytics.regime`, `mr1/conditions.py`) | Running / implemented | Untouched. MSE projects its StateVector onto their labels and measures agreement (ADR-MBIL-001 §2) |
| **The 117-row registry, conditions ledger, findings map, knowledge base** | Append-only lab records | The EME ledger source and memory seed. Rejected and inconclusive findings are first-class memory |
| **"WTA"** | **Not found.** No file, identifier, commit or document in the repository mentions "WTA" [V `grep -rw WTA`] | **[U] The owner is asked to identify WTA.** Not mapped; nothing assumed |

---

## 4. End-to-end flow (target state)

```mermaid
flowchart LR
  subgraph OBSV[OBS - Observation]
    SRC[Sources: CME/LSE bars, mbp-1 windows,<br/>calendars, macro vintages, COT] --> PIT[(Bitemporal store<br/>event/available/recorded)]
  end
  CLK[Replay / live clock] -->|as_of T| PIT
  PIT -->|as_of| BRE[BRE events]
  PIT -->|as_of| MSE[MSE StateVector + TransitionEvents]
  PIT -->|as_of| XMR[XMR relationships]
  BRE --> CTX[(Context: state, transitions,<br/>episodes, relationships)]
  MSE --> CTX
  XMR --> CTX
  CTX --> PIE[PIE forecasts<br/>direction / magnitude / vol / uncertainty]
  PIE --> PRED[(Prediction ledger<br/>immutable, pre-outcome)]
  PRED --> DIE[DIE decisions<br/>BUY/SELL/WAIT/NO TRADE]
  CTX --> DIE
  MEM --> DIE
  DIE --> DEC[(Decision ledger)]
  EVAL[EME evaluator<br/>sole outcome writer] --> OUT[(Outcome store)]
  PRED --> EVAL
  DEC --> EVAL
  OUT --> EME[EME scoring, ledger,<br/>reliability monitor, investigation]
  EME --> MEM[(Findings memory, as_of)]
  MEM --> HDE[HDE drafts] --> EME
  AI[ai_gateway text only] -.-> HDE
  AI -.-> BRIEF[Decision briefing text]
  DEC --> BRIEF
  EME -->|ReliabilityFlag| PIE
  EME -->|ReliabilityFlag| DIE
```

**Forbidden edges** (import contracts; Governance GR-20):
* outcome store → OBS / BRE / MSE / XMR / PIE inputs, except earlier outcomes with `available_time ≤ T`;
* `retro_labels` → anything except the detection-quality evaluator;
* AI plane → any numeric field;
* HDE → detector or threshold changes;
* DIE → broker or order paths.

---

## 5. What GMIS does not do (scope boundaries)

* **No autonomous promotion.** Every promotion, confirmatory test, purchase and data unlock needs a human identity
  (the existing `challenger` / `discovery` precedent, NG-06).
* **No live trading or broker connectivity.** DIE emits records only. The `signals` module remains a stub until
  separately authorised (B-12, B-14).
* **No claim from replay that requires independence the data no longer has.** Replay over explored periods
  demonstrates mechanics only.
* **No causal claim from XMR statistics.** Causal language requires `causal_reasoning` assumptions to be explicit and
  a preregistered intervention-style test, which markets rarely allow.
* **No positioning claim from price data.** Inferred participant behaviour is always labelled INFERRED, and only
  measured sources (e.g. CFTC COT) may be labelled OBSERVED positioning.

---

## 6. Decision requested from the owner

1. Approve GMIS as the **umbrella mission architecture**, with the Blueprint and MBIL-1 as its component
   specifications and MBIL coherence corrections C1–C4 binding.
2. Identify **WTA**.
3. Choose the next implementation milestone (recommendation in `AURUM_DEVELOPMENT_ROADMAP.md` §4: **GMI-1 = SUI-1 step
   D1**, synthetic gates only, which still needs approval of ADR-MBIL-001 and SUI-1 checklist items A1–A4).
