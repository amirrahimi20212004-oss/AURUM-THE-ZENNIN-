# Aurum Gap Analysis (GMIS)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Status | PROPOSED (audit) |
| Basis | `AURUM_EXISTING_CAPABILITY_MAP.md`; MBIL-1 coherence review §5 (dependencies D1–D8); Blueprint §1 "Missing" |

**Severity:**

| Rating | Meaning |
|---|---|
| **BLOCKING** | The capability cannot function |
| **MAJOR** | It functions only as a prototype or on explored data |
| **MINOR** | Improvement |

---

## 1. Cross-cutting gaps (affect every capability)

| ID | Gap | Severity | Evidence | Consequence | Resolution path |
|---|---|---|---|---|---|
| X-1 | **No independent evaluation data left for intraday NQ**. DEV 2017–21 is exhausted; 2010–16 partly used; LSE VAL viewed; LSE 2024–26 PREVIOUSLY ACCESSED / UNCERTAIN; CME VAL and CME 2024–26 not held | **BLOCKING** for any confirmatory claim | Registry; VCOD-1 decision record D3 | Replay can demonstrate mechanics, not skill | Treat clean data as a budget (GR-14). Sources of independence: new instruments, never-viewed CME tapes (authorisation + purchase), and **forward operation** |
| X-2 | **No forward / live data path** for futures. No forward NQ futures feed has been set up or verified. docs/39 records an LSE streaming endpoint for the platform's vendor integration [R], untested for NQ futures [U] | **BLOCKING** for truly pre-outcome predictions | docs/39; `signals` stub | Principle 3 can only be honoured in replay, where outcomes are already known to the data holder | An owner decision on a forward feed (cost); until then, "prediction ledgers" in replay are mechanics only |
| X-3 | **Platform and lab disconnected**: the platform was never run on a certified real futures dataset; the lab is scripts | MAJOR | docs/39; MBIL-1 §0 | The platform's lineage and one-code-path guarantees do not cover research results | MBIL S0–S1 (guards, observation core) then promotion ADRs |
| X-4 | **No futures session / roll contract** in the platform (docs/07 sessions are FX / XAU) | MAJOR | MBIL D1 | Each study re-implements sessions and rolls | Extract from `two_model`, `jdata` and `tpi` (behaviour unchanged) |
| X-5 | **No shared guard library**; protection is per study and by name; no access logs | MAJOR | Dossier D4; VCOD-1 §3 | Holdout status can only ever be "uncertain" | MBIL S0 guard library + read-audit log (GR-13) |
| X-6 | **Duplicated substrates** (regime × 3, relationships × 3, hypothesis generation × 5, validation × 4, edge health × 3, knowledge × 3, decision × 4, orchestration × 4) | MAJOR | Capability map §1–§8 | Conflicting definitions; unclear ownership | Choose one owner per role (§3); delete nothing |
| X-7 | **The AI plane is absent** (`ai_gateway` stub) | MINOR now (not needed before forward operation) | Module stub | No interpretation text | Defer. Any LLM use on pre-cutoff history is contaminated (GR-08) |
| X-8 | **"WTA" unidentified** | Unknown | `grep -rw WTA`: 0 hits | Cannot be preserved or mapped | Owner to identify |
| X-9 | **Data durability**: 2.96 GB of held data only in an ephemeral directory | MAJOR (operational) | Dossier D8 | Reproducibility at risk | Owner-chosen durable storage, hash-verified |

## 2. Per-capability gaps

### 2.1 OBS (Observation)

| Gap | Severity | Data requirement | Dependency |
|---|---|---|---|
| Bitemporal store in the platform (`marketdata` lacks `available_time`; `mr1` store is a lab prototype for session-close facts) | MAJOR | — | X-4 |
| Capability registry (what is measurable, where, from when, at what quality) | MAJOR | Metadata only | — |
| Multi-asset coverage: only NQ (CME / LSE) and ES (LSE 2017–21) bars held; cross-asset ES / ZN / 6E / GC / CL not held | MAJOR | Daily $0.26, hourly $4.51 (quotes; approval) | Owner purchase decision |
| PIT economic calendar and news (D7) | MAJOR | `mr1` has free FOMC schedule and release times plus ALFRED vintages; no general calendar or news feed | Owner decision |
| Order-book depth at scale (D8) | MAJOR (liquidity dimension) | mbp-1 coverage ≈ 3.9% of events; full DEV+VAL $94.50 (quote) | Owner decision |
| Measured positioning (CFTC COT) as OBSERVED; options open interest | MINOR / MAJOR | COT free (`mr1` allowlisted); OPRA `statistics` OI from 2013 (purchase barred by owner) | — |

### 2.2 BRE (Behaviour recognition)

| Gap | Severity | Data | Dependency |
|---|---|---|---|
| Generic detector registry with version, freeze hash and truncation harness | MAJOR | Held | OBS core |
| Detectors for FVG, BOS / MSS, equal highs / lows, order blocks (fields exist in `edge`, never computed) | MINOR | Held 1m bars | Registry. **Outcome tests of these on DEV are not recommended** (mechanism class refuted by L1) |
| Behaviour-vs-state ownership (events only) | MAJOR (design) | — | ADR-MBIL-001 |
| Participant-behaviour inference, always labelled INFERRED, with a separate store | MAJOR (governance) | — | GR-07 |

### 2.3 MSE (State and transitions)

| Gap | Severity | Data | Dependency |
|---|---|---|---|
| Canonical StateVector implemented (only proposed) | MAJOR | Held CME 2010–21 | ADR-MBIL-001 approval |
| Transition lifecycle (versioned events, retro-label isolation, synthetic generator) | MAJOR | Synthetic + held | SUI-1 authorisation |
| `vol_level` and `liquidity` dimensions | MINOR / MAJOR | Liquidity needs D8 | — |
| Multi-instrument and multi-timescale states | MINOR | Cross-asset data | OBS |

### 2.4 XMR (Cross-market relationships)

| Gap | Severity | Data | Dependency |
|---|---|---|---|
| Any relationship estimated point-in-time on real data | MAJOR | ES held 2017–21; others not held | OBS multi-asset |
| One relationship owner (three modules today) | MAJOR (design) | — | §3 |
| Causal-language guard: relationship records must carry the statistic label; causal claims need explicit `causal_reasoning` assumptions | MAJOR (governance) | — | GR-06 |
| Event-conditioned relationships (macro releases) | MINOR | PIT calendar (D7) | OBS |

### 2.5 HDE (Hypothesis discovery)

| Gap | Severity | Data | Dependency |
|---|---|---|---|
| One draft pipeline: mandatory fields (mechanism, falsification, controls, exposure, repackaging check) | MAJOR | — | EME ledger v2 |
| Repackaging check against all 117 registry rows plus the findings map (exists only in `mr1/investigate.py`) | MAJOR | — | — |
| Literature extraction at scale | MINOR | — | Academic pilot pattern |

### 2.6 PIE (Prediction)

| Gap | Severity | Data | Dependency |
|---|---|---|---|
| **Prediction ledger**: immutable `PredictionRecord`, hashed before the target interval starts, with issue time | **BLOCKING** for principle 3 | — | EME evaluator; X-2 for true forward use |
| Unified forecast schema separating **direction, magnitude, volatility and uncertainty** (today each study has its own) | MAJOR | — | — |
| Model registry with performance monitoring and failure criteria per model (`learning` stub) | MAJOR | — | EME reliability monitor |
| A validated **directional** forecaster | **BLOCKING** for BUY / SELL | Independent data (X-1) | Research outcome, not engineering |
| An overnight / multi-day volatility and downside-risk forecaster | MAJOR | Independent data | New model; separate authorisation (VCOD-1 D1a forbids it under VCOD-1) |
| Calibration of distributional forecasts (CRPS, PIT histograms) | MINOR | — | — |

### 2.7 EME (Evidence and memory)

| Gap | Severity | Data | Dependency |
|---|---|---|---|
| Separate outcome store with an **evaluator-only writer** (D3) | MAJOR | — | Guard library |
| Ledger v2 (typed, migration of 117 rows, K count, exposure ledger D6) | MAJOR | — | — |
| Findings memory in the platform (`knowledge_graph_engine`) with `learned_at` invisibility | MAJOR | — | Ledger v2 |
| Reliability monitor (flags only): calibration drift, loss vs benchmark, structural-break tests | MAJOR | — | Prediction ledger |
| Programme-level error control (online FDR or Bonferroni-K) recorded per new primary | MINOR | — | Ledger v2 |
| `learning` module beyond stub | MINOR | — | Reliability monitor |

### 2.8 DIE (Decision)

| Gap | Severity | Data | Dependency |
|---|---|---|---|
| `DecisionRecord` with evidence references, confidence, **invalidation conditions**, risk constraints, expected net value; WAIT vs NO TRADE distinguished | MAJOR | — | PIE, MSE, EME |
| Evidence-tier gate (no action below the validated tier) | MAJOR | — | EME |
| Futures-appropriate risk evaluator (the platform `risk` is XAU-candidate-specific; default always-veto) | MAJOR | — | Verified account rules |
| Verified execution and account constraints (prop rules unverified; no CFD data) | MAJOR | Official rule pages | Owner (VCOD-1 U-1) |
| Forward shadow / paper operation | BLOCKING for live claims | Forward feed (X-2) | Authorisation |

## 3. Duplication resolution (one owner per role; nothing deleted)

| Role | Candidates | Proposed owner | Others |
|---|---|---|---|
| State / regime | `intelligence.RegimeEngine`, `analytics.regime`, `mr1.conditions` | MSE StateVector (ADR-MBIL-001) with projections | Kept running; agreement measured |
| Relationships | `relationship_discovery`, `market_universe` relationships, `research_intelligence.relationship_discovery`, `analytics.{correlation, cointegration, lead_lag}` | `relationship_discovery` (records, lifecycle), with `analytics` as the statistics library and `market_universe` as instrument metadata | `research_intelligence` copy: read-only, not used by GMIS |
| Hypothesis records / generation | `hypothesis_engine`, `research.hypotheses`, `hypothesis_generation`, `research_intelligence`, `discovery`, `alpha_discovery`, `strategy_evolution` | `hypothesis_engine` (records); `research.hypotheses` (gate); HDE drafts via `hypothesis_generation` | Others untouched |
| Validation | `validation_science`, `validation_evidence_engine`, `validation_intelligence`, `research.validation`, `challenger` | `validation_science` (statistics) + `validation_evidence_engine` (grades) (MBIL choice) | — |
| Edge health / decay | `edge`, `edge_intelligence`, `research.edge_lifecycle` | `edge_intelligence` + `validation_science` monitoring → reliability monitor | — |
| Knowledge | `knowledge_graph`, `knowledge_graph_engine`, `mr1/knowledge.py` | `knowledge_graph_engine` (store) + `mr1` visibility rules | — |
| Ledger | Lab CSV, `research_registry` | CSV stays the append-only source until ledger v2; `research_registry` is the target | — |
| Decision records | `pipeline` (`decisions` schema), `decision_engine`, `decision_graph`, the portfolio decision engine | `decision_engine` (records) + `pipeline` (loop) + `risk` (veto) | `decision_graph` migration deferred (ROADMAP review 5) |
| Orchestration | `research_orchestrator`, `research_scheduler`, `research_runner`, `research.autonomous_orchestrator` | Not needed for the first milestones | — |
| PIT data | `marketdata` L0–L3, `mr1/pit_store` | `marketdata` extended with availability time; `mr1` is the prototype | — |

## 4. Leakage and governance risk register (by capability)

| Risk | Capability | Existing barrier | Gap |
|---|---|---|---|
| Future data in features (look-ahead) | OBS, MSE, BRE, XMR | `MarketView` time bound; truncation tests (TPI 0 / 12,495; MR1 leakage audit PASS) | Not a shared CI harness |
| Full-sample cut-points reused as real-time inputs | MSE, BRE | Identified (R1 S0, TPI I.5 / II) | RETROSPECTIVE label CI (GR-17) |
| Retrospective onset t₀ / confirmation leakage | MSE | Designed (separate `retro_labels`; versioned TransitionEvents) | Not implemented |
| Outcomes leaking into inputs | PIE, DIE | Evaluator-gated outcomes in `mr1` | Platform outcome store absent |
| Batch "point-in-time" forecasts treated as live predictions | PIE | — | `issued_time` vs `recorded_time` must both be stored and labelled (GR-03) |
| Correlation-as-causation | XMR | PSP/SMT audit language | Record-level label (GR-06) |
| Inferred positioning shown as observed | BRE, XMR | MBIL labels | Store separation (GR-07) |
| Repackaging rejected mechanisms | HDE | `mr1` duplicate check | Registry-wide check |
| Multiplicity across the programme | EME | Bonferroni-K introduced in TPI II | Recorded per primary in the ledger |
| LLM hindsight / training-data contamination | AI plane | Blueprint §2.3 rule | Enforcement once `ai_gateway` exists |
| Protected-period access | All | Name / date guards | Access logging; physical separation |
| Unverified rules treated as verified | DIE | VCOD-1 D4 | Rule-provenance field (GR-26) |
