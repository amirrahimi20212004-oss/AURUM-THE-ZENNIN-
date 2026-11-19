# MBIL-1: Market Behaviour Intelligence, Foundation Architecture and Existing-Research Integration

**Date.** 2026-11-19.

**Includes.** The MTI addendum (Market Transition Intelligence), integrated throughout and detailed in Appendix A.

**Revision 1.1 (2026-11-19).** The owner re-sent the MTI addendum. Coverage was checked point by point (A0). A10 was
added to consolidate reuse, new infrastructure and test requirements for MTI. Nothing else changed.

**Status.** DESIGN ONLY. Nothing new is implemented.

**Governance kept.**
* No outcome experiment, optimisation, indicator search, data access or purchase, paid service, or trade.
* No 2022+ data. Previously touched 2022–2023 files are treated as **contaminated** for independent validation.
* No frozen definition altered; no artefact overwritten.

**What was done.** Inspection of code, documentation, metadata and research reports only. One derived, read-only
artefact was produced: `FINDINGS_MAP.csv` (by `build_findings_map.py`, from the append-only registry).

---

## 0. The answer in one page

**What already exists.** Aurum already contains most of the *governance and determinism* a behaviour-intelligence
system needs. It does not yet contain a *working loop* that turns observations into behaviour, state and memory on
real futures data.

It has two worlds that do not talk to each other:

| World | Strengths | Weaknesses |
|---|---|---|
| **The governed platform** (`apps/core/aurum_core`): 40+ bounded modules, about 80 numbered design documents, about 65 ADRs | Deterministic plane vs AI plane; `MarketView` with a hard time bound; dual clock; the L0–L3 data model; reproducibility fingerprints; a regime engine with hysteresis and an explicit `Transition` state; registries, validation science, knowledge-graph and decision-graph substrates | Proven mostly on fixtures. **No certified real futures dataset is persisted** (`docs/39`). Several pieces are stubs: `learning`, `ai_gateway` |
| **The research lab** (`research/`) | Real CME and LSE data. Preregistration, freeze records, write-once outputs, approval gates, a 113-row multiplicity ledger. Causal event code (TPI) with real-data truncation tests. A working point-in-time replay with a time-scoped knowledge base (`mr1`) | Script-based, outside the platform's schemas and import contracts |

**MBIL-1 recommendation.**
* **Do not build a new system.**
* Build the seven capabilities as **thin, versioned layers that reuse the lab's validated research code and the
  platform's governance contracts**. Implement first in the lab, behind the platform's Protocol-style seams, then
  promote into `aurum_core` modules by ADR once each passes its acceptance tests.
* The first scientific study is **MTI-01** (outcome-blind transition definitions and real-time detection
  feasibility). It needs no new data and no outcome test.

**What Aurum has learned so far** (`FINDINGS_MAP.csv`):
* 46 tested specifications rejected;
* 3 positive in development data only (volatility forecasting; magnitude forecasting; one "timing" result identical to
  buy-and-hold);
* 3 statistically significant but not economic;
* 9 inconclusive or underpowered;
* 15 blocked or never tested.

**No validated economic edge exists.** Several **mechanisms have never been adequately tested** (§2.4). The
architecture is built to test mechanisms and transitions, not to generate more rules.

---

## 1. Existing architecture audit (Part 1)

State labels:
* **IMPL** = implemented and tested.
* **IMPL-FIX** = implemented, proven on fixtures or synthetic data only.
* **SPEC** = specified, not built.
* **STUB** = placeholder.
* **LAB** = research-lab code on real data.

| # | Capability | Where | State | Assessment for MBIL |
|---|---|---|---|---|
| 1 | Deterministic data and replay | `marketdata` (ingest, integrity, candles, `replay.py`, lineage, certification, fingerprints; docs/04, 36–38); lab: `mr1/replay.py`, `pit_store.py` (strict replay clock, hash-chained logs) | IMPL-FIX (platform), LAB (mr1) | Platform replay is candle-close based and vendor-neutral, but has no futures sessions or rolls. `mr1` adds **availability time** and revisions. Both are needed: a bitemporal observation store is the missing link |
| 2 | L0–L3 pipeline | docs/04 §1: L0 raw (vendor ts + received ts) → L1 normalised → L2 candles (versioned build) → L3 features/regime; decisions read L2/L3 only via MarketView | L0–L2 IMPL-FIX; L3 IMPL (features, regime) | Correct model for MBIL. **Gaps:** no order-book/trade (L0/L1 tick) path for CME mbp-1; no futures session/roll layer; the LSE adapter is spot-candle only |
| 3 | MarketView and dual clock | `marketdata/market_view.py` (fixed `evaluation_time`, served-candle capture); `common` `RealClock`/`SimulatedClock` (ARCHITECTURE §4); ADR-0007 timestamp semantics (`close_time`, `evaluation_time`, `effective_at`, `occurred_at`) | IMPL | **Reuse as the binding look-ahead contract.** ADR-0007's `effective_at` / `occurred_at` distinction is exactly MTI's "true onset vs first detection" |
| 4 | Features and regime | `intelligence` (FeatureEngine, registry, FeatureView, about 12 descriptive features, `RegimeEngine` v2: ten-regime taxonomy incl. Compression, Expansion, Balanced Range, **Transition**, Uncertain; hysteresis, dwell, flap rate; thresholds = unvalidated research defaults, DOC-10); `analytics.regime` (separate six-state classifier; "transition" = change vs the previous run); lab `mr1/conditions.py` | IMPL (unvalidated thresholds) | **Three overlapping regime notions** with no reconciliation. MBIL must pick one state contract and treat the others as descriptive variants |
| 5 | TPI architecture and catalogue | `research/tpi/framework` (Stage I: 173,910 events, causal truncation 0/12,495 mismatches, identical rebuild hash); `stage1_5` (taxonomy, causal episodes, vol-scaled placebo, VA reconciliation); `stage2_design` (matching, locked footprint code) | LAB | **The best existing template for a Behaviour Recognition Engine:** frozen detectors, epistemic labels, causal tests, exposure labels |
| 6 | Hypothesis and experiment registries | Lab `EXPERIMENT_REGISTRY.csv` (113 rows, append-only); platform `research_registry`, `hypothesis_engine`, `hypothesis_generation` (proposal-only), `research.hypotheses` (no data before registration), `discovery` | Lab IMPL; platform IMPL-FIX | The lab CSV is the de-facto programme ledger. Its schema is ad hoc: status strings are free text, and the K count needs rules |
| 7 | Governance and evidence labels | Lab conventions: freeze records (SHA-256), approval files, write-once, versioned runners, defect docs; TPI OBSERVED / PROXY / INFERRED / INTERPRETED; `mr1` knowledge rules (learned_at, scope, advisory-only, no permanent rules); platform P-01…P-14, ADR-0016 holdout unlock | IMPL (lab, by practice) | Strong, but enforced by discipline and tests per study. It is not one shared library |
| 8 | Statistics and multiplicity | `research.validation_science` (walk-forward, bootstrap, Bonferroni, deflated Sharpe, White's reality check); `validation_evidence_engine` (grades); lab practice (day-block bootstrap, the larger of bootstrap and cluster-t p, Holm, programme Bonferroni 0.05/(K+1)) | IMPL | **No programme-wide online error control** (FDR or α-investing) across families. Bonferroni-K is conservative and its K is a heuristic |
| 9 | Fingerprints and audit | docs/04 §9 fingerprint (all versions, `source_candle_ids`, commit, clock mode, seed); `audit` append-only log; lab freeze records and content hashes | IMPL | **Reuse.** Extend the fingerprint with detector, ontology and state versions |
| 10 | AI Agent Plane and decisions | `ai_gateway` (**STUB**, README only; P-04: AI never computes a number); `decision_engine`, `decision_graph` (replayable, hashed plan), `risk`, `paper`, `shadow`, `operator` briefing | Decision substrate IMPL-FIX; AI STUB | Use the AI plane only for text (explanations, hypothesis proposals, journal classification suggestions) |
| 11 | Negative findings | Registry and per-study reports; `mr1` knowledge base (KB-ONZ, KB-AP-*) | LAB | Only 9 findings are in the knowledge base; most negatives live only as CSV rows |
| 12 | Structure, volatility, liquidity, cross-market research | `two_model` (failed auctions, sweeps, VA, ORB), `conditional`, `forecasting` (MMF), `volatility_edge`, `crossindex` (PSP/SMT), `e1`/`mech` (mbp-1 absorption, OFI), `event_fomc`, `rebalancing`, `amev` (Ethereum) | LAB | A rich body of tested specifications. Reuse the code and the *lessons*, not the rejected rules |

**Other modules** relevant as substrate: `knowledge_graph_engine` (domain-agnostic, provenance and time),
`edge_intelligence` (health and decay signals as evidence only), `edge.calibration` (probability and confidence drift),
`research_runner` (pipeline orchestration), `behavioural_finance` (evidence records, no signals).

### Why not build new

Every MBIL capability maps to an existing seam (§9). Four things are genuinely missing (§10):
* a bitemporal observation store inside the platform;
* futures and order-flow observation paths;
* a detector, ontology and episode layer;
* a programme-level exposure and multiplicity ledger.

---

## 2. Existing research and findings integration map (Part 2)

The machine-readable map is `FINDINGS_MAP.csv`: 113 rows, a class per row, the basis (rule or documented override),
the tested specification, exposure, and whether the mechanism was adequately tested.

### 2.1 Validated infrastructure and methods (reuse)

| What | Evidence |
|---|---|
| Futures engine: sessions, DST, rolls, causal bracket simulator, cost model | `two_model`, audits; X1 execution robustness |
| Point-in-time replay, strict clock, hash-chained logs, leakage audit | MR1-DEMO, M-R1.1 (21 tests) |
| Causal order-book library (`ts_recv` ordering, prefix-invariance and future-perturbation tests) | `mech`, 34 tests |
| Gated, cap-safe data fetchers (Databento, LSE, BigQuery dry-run / capped executor) | E1, AMEV |
| Causal trap-event catalogue, episode clustering, volatility-scaled placebo with contamination checks, VA reconciliation | TPI Stage I / I.5 |
| Method checks | L1 (random entries match driftless theory), P8-F1/F2 (profile approximation, resolution) |

### 2.2 Positive statistical findings: development data only, not validated

| ID | Finding | Caveat |
|---|---|---|
| AP-H23 | Long-memory realised-volatility forecasts beat GARCH out of sample 2020–21 (QLIKE 0.220 vs 0.283) | Not validated; volatility, not direction |
| MMF-2010-16 | Opening features improve move-**magnitude** forecasts (+9% to +41% loss improvement, Holm-significant) | Magnitude only. Economic value unproven: "forecasting skill demonstrated, economic value unproven" |
| AP-H04 | 12-month time-series momentum positive | Identical to buy-and-hold in sample: **no timing evidence** |

### 2.3 Significant but economically insufficient

| ID | Finding |
|---|---|
| H-XI-1 S2 | NQ/ES SMT-alone +0.71 bp, Holm 0.032; upper bound 1.18 bp, below the 3 bp cost |
| C2-b | Failed-auction condition +2.51 pts; +0.50 net, −0.08 under stress |
| S1-TAIL | Move-size clustering ρ 0.15–0.31; opening-drive direction ρ +0.10 |

### 2.4 Rejected tested specifications vs mechanisms never adequately tested

**Rejected:** 46 rows (`finding_class = REJECTED_TESTED_SPECIFICATION`, exact specifications in the CSV):

| Family | Rows |
|---|---|
| Model A / B sweeps and failed auctions (incl. N1 and V2) | A1–A4, B-*, N1-*, AV2*, BV2* |
| Regime-adaptive ORB / momentum / VWAP / gap | EX1 |
| Conditional variants | C1 |
| Overnight zones | ONZ |
| Displacement zones | SDZ post-hoc |
| Next-day direction | M-R2 |
| Literature replications | AP-H15b first-hour decline; AP-H20 volatility-managed |
| Pre-FOMC drift | FOMC |
| 60-s OFI | E-ECON-0 |
| Options route | VE-R1 |
| Round numbers (fixed 100-point spec) | R1 |
| Prop-firm claims | P1, P2 |

**A rejection applies to the tested specification on its sample.** It is not evidence that the underlying mechanism
does not exist.

**Mechanisms never adequately tested** (keep open; each needs a new, mechanism-specific design):

| Mechanism | Status | Blocker |
|---|---|---|
| **Forced-exit footprint** (TPI T1–T4) | Designed | Controls and coverage |
| **Absorption at scale** | E1 interim underpowered | — |
| **Order flow at scale** | 2017–21 coverage about 3.5% | — |
| **Market-state transitions as events** | Never studied (→ MTI-01) | — |
| **News-driven repricing** | No news data held | — |
| **Options / dealer positioning** | Blocked | Data |
| **Multi-day positioning crowding** (CFTC) | Not run | — |
| **Overnight multi-day SDZ variant** | Explicitly untested | — |
| **Round levels under a volatility-scaled spec** | R1 closed only under the fixed spec | — |
| **PSP/SMT at horizons other than 1 h** | — | — |

### 2.5 Inconclusive and underpowered

* AP-H02a, H05, H08a, H09, H15a, H16a/b (literature replications on development data).
* E1-S1.
* SDZ-PRIMARY (n = 7–10).

### 2.6 Data-quality problems (binding lessons)

| Problem | Source |
|---|---|
| LSE tape carries about 70% of CME volume; 9.5% of 1m closes differ by more than 1 tick → **CME bars required for microstructure** | E1-P0, E1-D0 |
| LSE ticks cannot be signed (< 90% agreement) | OF-F0 |
| LSE continuous futures are unadjusted with an early roll and a spread jump; ES roll minute unverifiable → expiry-week exclusion | — |
| Mixed DST offsets crashed H-XI-1 v1 (fixed in v2 with a DST test) | — |
| Databento `ts_event` = bar **open** | — |
| Value-area construction choices move levels about 0.3·u30; the two Aurum VA definitions agree only 8–9% | TPI I.5 |
| Fixed-point level spacing becomes non-stationary as volatility grows (R1 placebo contamination 60%) | — |
| 76% overlap among raw trap candidates; displacement rule near noise level | — |
| uint32 wrap in Databento sizes (fixed) | — |
| Log-only token accounting misses native ETH | AMEV |
| BigQuery estimates drift on live views | AMEV |

### 2.7 Look-ahead and leakage risks (each must become a CI test)

* Bar-time convention.
* Backward-fill at session start (TPI forbids it).
* Point-in-time thresholds (u30/u1 from prior sessions only).
* Regime and state labels computed with full-sample statistics.
* Cross-contract levels across rolls.
* Matching variables using post-completion data (TPI Stage II forbids it).
* Selecting controls on future events (TPI Stage II causal eligibility).
* Retrospective change-point labels used as features (MTI risk; Appendix A).
* **LLM training-data contamination** for any pre-cutoff replay (blueprint principle 3).
* Human journal hindsight (§7).

### 2.8 Coverage limitations and exposure ledger

| Dataset / window | Exposure state | Notes |
|---|---|---|
| CME NQ 1m 2017-04 → 2021-12 (NQ.c.0) | **OUTCOME_EXPOSED** (heavily) | Model A/B, V2, EX1, C1/C2, ONZ, SDZ; TPI structure |
| LSE NQ + ES 1m 2017–2021 | OUTCOME_EXPOSED (H-XI-1) | — |
| CME NQ.FUT 1m 2010-06 → 2016-12 | **PARTLY EXPOSED** | Outcomes: MMF, M-R2 (direction/magnitude), FOMC drift. Structure only: R1 counts, TPI catalogue. Still unseen for level-event *outcomes* |
| CME mbp-1: 20 Stage-A full sessions | OFI-outcome exposed | — |
| CME mbp-1: 587 E1 windows | BV2-VA outcome-exposed, event-selected | — |
| CME mbp-1 10 files and LSE tick 8 days, 2022–2023 | **CONTAMINATED** for independent validation (microstructure-exposed) | — |
| LSE NQ 2022–2026, all 2024–2026 | PROTECTED (never read) | — |
| OPRA QQQ snapshots 2013–16 | Feasibility-exposed | — |
| Ethereum June 2025 (BigQuery D) | Development-exposed | — |

**Coverage gaps:**
* no news or economic-calendar history (`intelligence.news` is an interface only);
* no ES order flow;
* no depth beyond top of book;
* no intraday open interest;
* no positions;
* single instrument focus (NQ).

### 2.9 Research requiring fresh independent evidence

* Any promotion of AP-H23 or MMF.
* Any TPI footprint claim (never on the 175 examined episodes).
* Any transition finding from MTI-01 that is to be used predictively.
* Any 2017–2021-derived hypothesis (it must confirm on 2010–2016 outcomes not yet used, or on new data).

---

## 3. Market behaviour ontology (Part 4)

### 3.1 Layers and epistemic labels (mandatory on every field)

| Layer | Content | Label |
|---|---|---|
| L-O Observation | Raw and normalised data facts: price, volume, trade, quote, time | **OBSERVED** |
| L-M Measure | Deterministic statistics of observations (u30, realised volatility, range ratio, spread) | OBSERVED (statistic) |
| L-M Approximation | Approximations of unobserved quantities (trapped-volume proxy, tick-rule sign, 1m price-impact proxy) | **PROXY** |
| L-B Behaviour event | Rule-based classifications of observed data (breach, acceptance, failed breakout, displacement, compression) | OBSERVED (rule-based) |
| L-R Relation | Typed relations among events (sequence, overlap, episode, cross-market counterpart) | OBSERVED (rule-based) |
| L-S State | Market-state records and transition events (rule- or model-based) | OBSERVED (rule-based) or MODEL (calibration-stated) |
| L-C Cohort | Statements about participants (trapped breakout buyers, stop holders) | **INFERRED** |
| L-X Mechanism | Causal readings ("forced exits drove the move") | **INTERPRETED**, permitted only with a stated evidence tier (§8) |
| L-H Human | Journal annotations | HUMAN_OBSERVATION / HUMAN_INTERPRETATION; never OBSERVED |

**Hard rule.** No Aurum dataset reveals positions, intentions or stop orders. CME stops are not disseminated, and
there are no account identifiers. Any field about them is INFERRED at best.

### 3.2 Concept catalogue (initial; definitions are versioned detector specs, never prose)

| Concept | Operational form (existing where marked ★) | Label | Pitfalls already learned |
|---|---|---|---|
| Price acceptance | ★ 5 consecutive 1m closes beyond L (TPI v1) | OBSERVED | Level-construction sensitivity (VA) |
| Price rejection / failed breakout | ★ Breach then close back inside within 30 bars before acceptance | OBSERVED | Overlap; repackaging of rejected strategies |
| Failed acceptance / reclaim | ★ TPI v1 | OBSERVED | — |
| Breakout | Breach + acceptance (C-ACC control) | OBSERVED | Accepted breaks overlap failures (72–84%) |
| Consolidation / compression | ★ Regime "Compression" (rolling_range/ATR ≤ RP-12); range ratio vs trailing | OBSERVED | Thresholds unvalidated |
| Displacement | ★ ≥ 3·u1 in ≤ 3 bars (TPI) | OBSERVED | **Near-noise frequency** under the current spec |
| Liquidity sweep | ★ Failed breakout after ≥ 2 prior touches | OBSERVED (event); "stops beyond the level" = INFERRED | — |
| Aggressive buying / selling | Signed aggressor volume (CME mbp-1); tick-rule on other tapes = PROXY | OBSERVED where mbp-1 exists, else PROXY | LSE signing invalid |
| Absorption | Aggressive volume per unit price progress; replenishment ratio (E1) | PROXY | E1's AR was non-discriminative (97% ≥ threshold) |
| Volatility expansion / compression | Realised vol vs trailing; ★ Expansion regimes | OBSERVED | — |
| Market-state transition | Appendix A lifecycle | OBSERVED (detector) + timing semantics | Real-time vs retrospective |
| Cross-market divergence | ★ SMT/PSP (`xi_events`) | OBSERVED | DST; roll alignment |
| News-driven repricing | Abnormal move/volume within a window of a scheduled release | OBSERVED only if a point-in-time calendar exists; **currently UNAVAILABLE** | — |
| Trapped-positioning proxy | ★ tv_beyond, underwater depth | PROXY (cohort INFERRED) | — |
| Continuation / exhaustion / reversal | ★ The Stage II five-class taxonomy (continuation, temporary displacement, exhaustion, reversal, no effect) | OBSERVED, **outcome-layer only** | Never used as a feature |

### 3.3 Relations and sequences

**Typed relations** (each stores source, target, relation version and the time it became knowable):

| Relation | Meaning |
|---|---|
| `PRECEDES(a, b, Δt)` | a happened before b |
| `OVERLAPS(a, b)` | Intervals intersect |
| `SAME_EPISODE` | ★ Causal clustering |
| `PARENT_CHILD` | ★ e.g. reclaim → failed acceptance |
| `COINCIDENT_LEVEL` | ★ Levels within 1 tick |
| `CONFIRMS` / `INVALIDATES` | e.g. acceptance invalidates a breakout-failure candidate |
| `IN_STATE(event, state_record)` | Event occurred while a state held |
| `DURING_TRANSITION(event, transition)` | Event occurred inside a transition |
| `CROSS_MARKET_COUNTERPART(a, b)` | Same event type on a related market |
| `CONDITIONAL_ON(event, information_event)` | Linked to an information event |

**Sequences.** Sequences are ordered paths over this graph, for example compression → breach → failure → reclaim. A
sequence pattern is a **declared, versioned query** over relations. It is never mined freely, because free mining is
an indicator-combination search by another name (§8.6).

---

## 4. The seven components (Part 3)

Shared contracts for all seven:
* reads only through MarketView or `as_of(T)`;
* deterministic and content-hashed outputs;
* the epistemic label on every field;
* the fingerprint extension (§5.3);
* lab first, then promotion by ADR into an `aurum_core` module with its own schema and role (P-10).

### 4.1 Market Observation Engine (MOE)

| Aspect | Specification |
|---|---|
| Responsibilities | Turn sources into point-in-time observations (L0–L3) with `event_time`, `available_time`, `recorded_time`, quality and lineage. Futures sessions, rolls, DST. Source-capability registry (what each dataset can observe). Missingness ledger |
| Inputs / outputs | Vendor files (Databento CME 1m / mbp-1, LSE 1m, BigQuery extracts) → ObservationRecords, MeasureRecords, Session/Contract records, DataQuality records |
| Reuse | `marketdata` (L0–L2, certification, fingerprints, MarketView); `intelligence.features`; `mr1/pit_store.py`, `sources.py`; `two_model/src` sessions/rolls; `joint/jdata` calendar front; `tpi/framework.build_sessions`; `mech` causal order-book library |
| New | Futures/roll layer as a shared library; mbp-1 L0/L1 path; a bitemporal store with `as_of`; the capability registry; protected-path and exposure guards as one library (today per-script) |
| Storage | Lab: Parquet partitioned by instrument/date plus manifest JSON with hashes; raw stays outside git. Platform: `marketdata` schema, plus a new `observation` schema for availability-stamped facts |
| Determinism | Byte-identical rebuilds from manifests; normalisation and build versions; no backward fill |
| Tests | Prefix invariance; DST/roll fixtures; tape-agreement checks (CME vs LSE); protected-date guard; capability-registry conformance |
| Failure modes | Vendor gaps (fail closed: UNAVAILABLE); silent tape differences; roll mis-mapping; estimate drift for cloud sources |
| Governance | Exposure state per window (§8.3); purchases and access need approval files |

### 4.2 Behaviour Recognition Engine (BRE)

| Aspect | Specification |
|---|---|
| Responsibilities | Versioned, frozen **detectors** that emit ontology events and relations; episode clustering; overlap and duplicate audit; placebo and control generators |
| Inputs / outputs | MOE observations and measures → BehaviourEvents, EventRelations, Episodes, ControlEvents |
| Reuse | `tpi_catalogue.py` (frozen v1), `s15lib` (episodes, placebo), `xi_events`, `r1_events`, ONZ/SDZ detectors, Stage II matching |
| New | Detector registry (id, version, spec hash, freeze record, owner); a **generic causal-truncation harness** (TPI's 0/12,495 check made reusable); detector-quality metrics (frequency, overlap, specificity vs placebo) |
| Storage | Event tables (Parquet / `behaviour` schema) keyed by `event_id` = hash(detector_version, instrument, session, params) |
| Determinism | Fixed parameters; event ids stable across rebuilds |
| Tests | Synthetic ground-truth paths; truncation equality on a real-data sample; label enforcement (no cohort field without INFERRED) |
| Failure modes | Low specificity; definition sensitivity (VA); noise-level detectors (displacement); repackaging rejected rules |
| Governance | A detector change = a new version, never an edit. Detectors never read outcomes (static import check) |

### 4.3 Market State Engine (MSE)

| Aspect | Specification |
|---|---|
| Responsibilities | Point-in-time state records at multiple timescales (intraday 15m, session, multi-day); transition events with lifecycle (Appendix A); state-dependent reliability bookkeeping |
| Inputs / outputs | Measures and events → StateRecords, TransitionEvents |
| Reuse | `intelligence.RegimeEngine` contract (taxonomy, `condition_trace`, hysteresis, dwell, `Transition` with `from_regime`, flap rate); `analytics.regime` as a descriptive variant; `mr1/conditions.py` |
| New | **One reconciled state contract**: the taxonomy and engine versions; dimensions volatility / directionality / balance / liquidity / stability; MTI transition detectors; detection-quality evaluation against retrospective segmentation (labelling only) |
| Storage | State and transition tables, append-only, bitemporal |
| Determinism | No full-sample statistics in labels; thresholds from prior data or a priori |
| Tests | Synthetic regime-switch series with known change points; flap-rate bounds; truncation equality; replay parity live vs backtest (dual clock) |
| Failure modes | Flapping; label leakage; three competing regime definitions; thresholds tuned to outcomes |
| Governance | Thresholds frozen per version. State is a **conditioning variable**, never an outcome |

### 4.4 Hypothesis Discovery Engine (HDE)

| Aspect | Specification |
|---|---|
| Responsibilities | Turn descriptive regularities, failure investigations, journal entries and literature into **registered, falsifiable, mechanism-stated hypotheses** with controls. Detect repackaging and duplicates against the ledger |
| Inputs / outputs | Memory, descriptive reports, journal, AI text proposals → Hypothesis drafts (status PROPOSED) |
| Reuse | `hypothesis_engine`, `hypothesis_generation` (generates, never promotes), `research_intelligence`, `behavioural_finance` evidence records, `mr1/investigate.py` (anti-hindsight tags), TPI overlap audits |
| New | Repackaging checker (concept and parameter similarity to rejected specifications); mandatory fields: mechanism, cohort, controls, falsification, data exposure, expected effect size, cost hurdle |
| Storage | `hypothesis_engine` schema; the lab registry row only at freeze |
| Determinism | Proposals are text and enums; no numbers from AI (P-04) |
| Tests | Rejects proposals missing falsification or controls; flags reuse of exposed windows |
| Failure modes | Narrative fitting; hypothesis inflation (multiplicity); AI contamination |
| Governance | No automatic promotion. Owner approval to freeze; each hypothesis counts in the programme ledger |

### 4.5 Evidence and Experiment Engine (EEE)

| Aspect | Specification |
|---|---|
| Responsibilities | Preregistration, freezing, controlled execution, statistics, evidence grading, ledgers |
| Reuse | `research_registry` lifecycle; `validation_science`; `validation_evidence_engine`; ADR-0016 holdout unlock; lab freeze records, write-once outputs, approval files, versioned runners, defect protocol; day-block bootstrap; the larger of bootstrap and cluster-t p; TPI matching and placebo; cost models |
| New | **Programme ledger** (structured registry v2: typed status, family, primary p, exposure); **programme-wide online error control** (α-investing or LORD-style FDR alongside Bonferroni-K); **exposure ledger** (dataset × window × outcome-type × study); a shared outcome-blind-stage enforcement library (static checks that a Stage 0 run imports no outcome code, as F1/F2 Stage A did) |
| Storage | Registry and ledger tables; immutable result files with hashes |
| Determinism | Seeds recorded; runs reproducible from the freeze record |
| Tests | Ledger integrity (append-only, hash chain); α accounting; exposure guard refuses the reuse of a confirmation window |
| Failure modes | Forking paths; post-hoc amendments; stale K; contaminated confirmation |
| Governance | Chronology (discovery → development → validation → untouched confirmation); a positive result is never permission to trade or purchase |

### 4.6 Market Memory (MM)

| Aspect | Specification |
|---|---|
| Responsibilities | Time-scoped institutional memory: findings (positive and negative) with scope, evidence window, `learned_at`, revisit triggers; episode library for "comparable historical episodes" retrieval; model and version archive |
| Reuse | `mr1/knowledge.py` (learned_at visibility, scope ≥ 10% rule, advisory-only, no permanent rules); `knowledge_graph_engine` (provenance, temporal graph); `research_registry` |
| New | Episode index (by state, transition, event sequence, instrument), queryable **as of T**; negative-finding records for all 46 rejected specifications; model archive with fingerprints |
| Storage | Graph store (`knowledge_graph_engine` GraphStore seam) plus JSON finding files (lab) |
| Determinism | Retrieval is a deterministic function of (query, as_of) |
| Tests | Invisibility before `learned_at`; scope enforcement; advisory-only injection test (decisions identical with and without memory, as M-R1.1) |
| Failure modes | Memory turning into rules; scope creep; stale findings |
| Governance | A finding needs coverage limits plus a review date; **memory never feeds a decision input directly** |

### 4.7 Intelligence and Decision Layer (IDL)

| Aspect | Specification |
|---|---|
| Responsibilities | Present current state, active transitions, relevant memory and evidence-graded opportunities. Recommend research. **Decisions only from validated evidence**; abstention by default |
| Reuse | `decision_engine`, `decision_graph` (hashed plan, replay), `risk` (veto), `paper` / `shadow`, `operator` briefing, `ai_gateway` (text only, once built) |
| New | Evidence-tier gate between memory and any decision; reliability monitor (Appendix A §A5) feeding flags, never automatic changes |
| Storage | Decision records (existing), briefing records |
| Determinism | Decision-graph replay |
| Tests | No decision path from a finding below the required tier; flags never alter rules without a versioned approval |
| Failure modes | Over-trust in descriptive patterns; AI-authored numbers |
| Governance | P-04, P-05, P-12, P-14. Live or paper trading only by separate owner authorisation |

---

## 5. Data model and event representation (deliverable 5)

### 5.1 Core entities

All entities are append-only. Times are UTC. Every record carries `schema_version`, `producer_version`, `label` and
`content_hash`.

| Entity | Key fields |
|---|---|
| ObservationRecord | obs_id, source_id, instrument, contract, `event_time`, `available_time`, `recorded_time`, payload ref, quality_flags |
| MeasureRecord | measure_id, definition_id@version, instrument, `as_of`, value, inputs ref (candle ids / obs ids), label (OBSERVED / PROXY), warmup status |
| SourceCapability | source_id, observable fields, resolution, coverage windows, known biases (e.g. LSE about 70% of CME volume), exposure state |
| BehaviourEvent | event_id, detector_id@version, instrument, session, `t_start`, `t_event` (known-at), level / params, cohort (INFERRED), proxies (PROXY), quality, exposure label |
| EventRelation | rel_id, type, a, b, Δt, relation_version, `known_at` |
| Episode | episode_id, rule@version, members, leader, span, concurrency counts |
| StateRecord | state_id, engine@version, taxonomy@version, instrument, timescale, `evaluation_time`, state, condition_trace, previous_state, dwell |
| TransitionEvent | Appendix A §A4 |
| Hypothesis / Experiment / EvidenceRecord | As the platform registries, plus mechanism, cohort, controls, exposure, freeze hash, α spent |
| Finding | finding_id, claim, evidence refs, scope (instrument, states, windows), `learned_at`, coverage limits, revisit triggers, tier, `permanent_rule = false` |
| OutcomeRecord | outcome_id, subject (event / transition / forecast), horizon, `available_at` (end of horizon), values. **Physically separate store**, written only by the evaluator |
| ReliabilityRecord | model_or_hypothesis@version, window, metric, baseline, drift statistics, state breakdown, flag |
| JournalEntry | §7 |
| ExposureEntry | dataset, window, outcome_type, study, date, label (STRUCTURE / OUTCOME / CONTAMINATED) |

### 5.2 Identity and time

* **IDs** are content hashes of the defining fields (as TPI `event_id`).
* **Three clocks per fact:**
  * `event_time`: when it happened in the market;
  * `available_time`: when Aurum could have known it;
  * `recorded_time`: when Aurum wrote it.
* Every query is `as_of(T)`: return facts with `available_time ≤ T`.
* ADR-0007 vocabulary is reused: `effective_at` (true onset, retrospective) vs `occurred_at` / first-detection
  (real-time).

### 5.3 Fingerprint extension

The docs/04 §9 fingerprint gains:
* `ontology_version`;
* `detector_versions[]`;
* `state_engine_version`;
* `transition_detector_versions[]`;
* `memory_snapshot_hash`;
* `exposure_ledger_hash`.

### 5.4 Storage

| Stage | Storage |
|---|---|
| Lab phase | Parquet + JSON manifests with SHA-256. Raw outside git (as now). Derived artefacts in git if small |
| Platform phase | Per-module Postgres schemas and roles (P-10). Timescale for observation series. No cross-schema reads |

Disk budget: the current container has about 27 GB free. Order-flow data must stay windowed or streamed.

---

## 6. Learning-loop specification (Part 5)

| Stage | Question | Rule | Output | Gate to next |
|---|---|---|---|---|
| **D: Descriptive** | What happened? | Detectors and state engines run **outcome-blind**. Counts, overlap, frequency, specificity vs placebo, transition timing | Catalogues, detector-quality reports | Reproducible, causal, specific enough (frozen criteria) |
| **P: Predictive** | What tends to follow under comparable conditions? | Preregistered, one primary per family; matched controls / placebo (TPI C1–C5); comparable episodes retrieved **as of T** from memory; out-of-sample chronology | Evidence records with CIs | Primary passes at programme α; stable across segments |
| **E: Explanatory** | Which mechanism explains it? | A mechanism-specific falsification design (e.g. TPI T1–T4: existence, specificity, dose-response, localisation). The data must be able to observe the mechanism's footprint | INTERPRETED claims with a tier | Independent confirmation |
| **V: Economic** | Is it worth anything? | Realistic costs, execution probability, competition; after-cost CIs | Economic verdict | Separate authorisation; never automatic |
| **M: Memory** | What do we now know? | Finding with scope, limits, `learned_at`, revisit triggers; negatives included | Finding records | — |
| **R: Reliability** | Is it still true? | Monitoring (A5); flags plus human review | Reliability records | Re-validation if flagged |

**Required properties:**
* Observations are recorded before outcomes exist; outcomes live in a separate store.
* Uncertainty and missingness travel with every record.
* Negative findings are stored as first-class findings.
* Prior model versions stay immutable and replayable.
* **No model changes automatically.** A change is a new version, frozen and validated, then approved.
* Pattern recognition (D, P) is never reported as causal explanation (E) without the E-stage evidence.

---

## 7. Human journal integration (Part 6)

| Element | Specification |
|---|---|
| Entry | entry_id (hash); author; `recorded_at` (wall clock, from the Clock); `refers_to_time` (market time being described); mode: LIVE (written before the outcome) or RETROSPECTIVE; free text; structured tags from the ontology; confidence; optional **pre-committed expectation** (direction / magnitude / horizon); links to machine events and states |
| Label | `HUMAN_OBSERVATION` or `HUMAN_INTERPRETATION`. **Never promoted to OBSERVED** |
| Context capture | At `recorded_at`, the system stores the MOE/MSE snapshot **as of** `recorded_at`, so later review compares the human's view with what the machine could see |
| Immutability | Entries are append-only and hash-chained. Edits create new versions linked to the original |
| Review | An optional outcome-blind review queue. Agreement statistics: human tag vs detector event (precision / recall); inter-rater agreement when there are several authors |
| Testing | A recurring human concept becomes a candidate detector (an operational definition, frozen) and goes through the D→P loop. **Incremental information:** do LIVE entries predict outcomes *beyond* machine features (nested comparison, out of sample)? RETROSPECTIVE entries are excluded from predictive tests |
| AI role | `ai_gateway` may suggest ontology tags for free text. Suggestions are labelled AI_SUGGESTED until a human confirms |
| Risks | Hindsight; selective journaling (only memorable days). Measured by journaling-rate statistics and LIVE-vs-RETRO share |

---

## 8. Governance and evidence framework (Part 7)

1. **Epistemic labels** on every field (§3.1). CI rejects any schema field lacking one.
2. **Evidence tiers:**

   | Tier | Meaning |
   |---|---|
   | E0 | Anecdote / journal |
   | E1 | Descriptive regularity |
   | E2 | Predictive in development data |
   | E3 | Validated out of sample, programme-α corrected |
   | E4 | Mechanism-specific evidence (E-stage) |
   | E5 | Independent confirmation plus economic value after costs |

   INTERPRETED needs ≥ E4; any decision use needs E5 and owner approval.
3. **Exposure states:** PRISTINE → STRUCTURE_EXPOSED → OUTCOME_EXPOSED → CONTAMINATED (§2.8). Confirmation only on
   PRISTINE data for that outcome type.
4. **Chronology:** a window that generated or revised a hypothesis never confirms it.
5. **Multiplicity:** every frozen primary enters the programme ledger. Bonferroni-K stays as the conservative bound.
   An online FDR / α-investing account is added and reported alongside.
6. **No indicator-combination search.**
   * Detectors and sequences are declared from mechanisms.
   * Exploratory scans (e.g. C1-EXPL) are labelled, ledgered and never confirm.
7. **Freeze records, approval files, write-once outputs, versioned runners and the defect protocol** are kept as
   today. They become a shared library.
8. **Protected and contaminated data guards**, unchanged: the 2022+ refusal; the 2022–2023 touched files contaminated.
9. **AI:** text and enums only; the contamination rule for pre-cutoff replays.

---

## 9. Existing components to reuse (deliverable 9)

| Need | Component |
|---|---|
| Look-ahead contract, dual clock | `marketdata.MarketView`, `common` clocks, ADR-0007 |
| Data layers, certification, fingerprints | `marketdata`, docs/04 |
| Features, state contract | `intelligence` (FeatureEngine, RegimeEngine taxonomy and hysteresis) |
| Futures sessions, rolls, costs, simulator | `research/two_model/src`, `research/joint/jdata.py` |
| Causal order-book handling | `research/two_model/mech` |
| Point-in-time store, replay, knowledge | `research/market_intelligence/mr1` |
| Detectors, episodes, placebo, matching, footprint code | `research/tpi/*`, `research/crossindex/xi_events.py` |
| Gated data access | `e1/fetch*`, `amev/bq/*` |
| Registries, hypotheses, validation | `research_registry`, `hypothesis_engine`, `hypothesis_generation`, `validation_science`, `validation_evidence_engine`, ADR-0016 |
| Memory substrate | `knowledge_graph_engine`, `mr1/knowledge.py` |
| Decay and drift evidence | `edge_intelligence` (health, decay), `edge.calibration`, `validation_science.monitoring` |
| Relationship statistics | `analytics.correlation`, `cointegration`, `lead_lag` |
| Decisions, risk, replay | `decision_engine`, `decision_graph`, `risk`, `paper`, `shadow`, `operator` |

## 10. Missing capabilities and implementation gaps (deliverable 10)

1. **A bitemporal observation store in the platform.** `mr1` has one in the lab.
2. **Futures and order-flow observation paths** in the governed L0–L3 (CME 1m, mbp-1).
3. **A detector registry and a generic causal-truncation harness.**
4. **One reconciled state contract.** Three regime notions exist today.
5. **Transition detectors and lifecycle** (MTI).
6. **Programme ledger v2, exposure ledger, online error control.**
7. **Episode index and as-of similarity retrieval.**
8. **Reliability and drift monitor.** The `learning` module is a stub.
9. **Journal.**
10. **`ai_gateway`** (text plane) — not needed for MTI-01.
11. **News and economic-calendar point-in-time data** (none held).
12. **Shared governance library:** exposure guards, freeze and approval helpers, outcome-blind static checks.

---

## 11. Proposed implementation roadmap (deliverable 11)

Each stage needs separate authorisation. None needs a purchase. All are $0 on held data.

| Stage | Scope | Acceptance (summary; §12) |
|---|---|---|
| **MBIL-0** Governance foundations | Shared governance library (labels, exposure guards, freeze/approval, outcome-blind static checks); registry v2 schema with migration of the 113 rows (read-only copy, original untouched); exposure ledger populated from §2.8; findings map (done) | Guards refuse protected / contaminated windows; ledger reproduces K; no artefact modified |
| **MBIL-1a** Observation core | Futures session/roll library extracted from `two_model` / `jdata` / TPI with tests; bitemporal Parquet store (`mr1` design) for CME NQ 1m 2010–2021; source-capability registry | Byte-identical rebuild; DST and roll fixtures; tape-agreement report |
| **MBIL-2** Behaviour core | Detector registry; TPI v1 detectors registered as-is (frozen); generic truncation harness; relation and episode store | 0 truncation mismatches; event-id stability; label CI |
| **MBIL-3** State core + **MTI-01** | Reconciled state contract (ADR); transition detectors and lifecycle; detection-quality evaluation (Appendix A) | MTI-01 report; synthetic change-point recovery; flap bounds |
| **MBIL-4** Memory | Finding records for all registry negatives and positives; episode index as of T; advisory-only tests | Invisibility-before-`learned_at`; injection-invariance test |
| **MBIL-5** Evidence upgrades | Online error-control account; shared matching / placebo library from TPI Stage II; reliability monitor (A5) on existing forecasts (AP-H23 / MMF) **in observation-only mode** | Monitors emit flags only; replay parity |
| **MBIL-6** Journal | Journal store, context snapshot, review queue | Immutability; LIVE vs RETRO separation |
| **MBIL-7** Hypothesis & decision integration | HDE checks (repackaging, mandatory fields); IDL evidence-tier gate; `ai_gateway` text-only (separate milestone) | No decision path below E5 |
| **Promotion** | ADRs to move stable layers into `aurum_core` modules (schemas, roles, import contracts) | Import-linter green; parity with lab outputs |

**MTI-01** is placed in MBIL-3. It depends only on MBIL-0 guards and MBIL-1a observations. It can start as soon as
those are approved, because it needs no new data.

## 12. Testing and acceptance criteria (deliverable 12)

| Category | Criterion |
|---|---|
| Determinism | Rebuilds give identical content hashes (as TPI `dc225a13…`); seeds recorded |
| Causality | Prefix invariance: every record recomputed with all later data deleted is identical (TPI harness generalised). Future-perturbation tests (mech) |
| No look-ahead | Every read goes through MarketView or `as_of`; static checks forbid outcome-store imports in D-stage code |
| Labels | Schema CI: every field labelled. INFERRED / INTERPRETED fields need their justification fields |
| Exposure | Guards refuse protected / contaminated paths (tested on names and dates). The confirmation-window reuse test fails closed |
| Synthetic ground truth | Detectors on constructed paths with known events; state and transition engines on regime-switch series with known change points (detection delay and false-alarm targets declared before running) |
| Replay parity | Same outputs under SimulatedClock replay and RealClock shadow on the same data |
| Memory | Advisory-only invariance; scope rules |
| Journal | Append-only; RETRO entries excluded from predictive tests |
| Governance | Ledger append-only and hash-chained; α accounting reproducible |

## 13. Risks, technical debt and unresolved questions (deliverable 13)

### Risks

| Risk | Note |
|---|---|
| **Two-world debt** | Lab scripts vs platform. Promotion costs are real, and duplication may grow if the bridge is postponed |
| **Ontology overreach** | Rich vocabulary invites narrative fitting. Mitigated by tiers, labels and declared-only sequences |
| **Researcher degrees of freedom** | Many detectors and states → multiplicity. Mitigated by the ledger and online error control |
| **Data scarcity** | Order flow about 3.5% of DEV; no news; a single instrument. Mechanism questions may stay unanswerable without purchases |
| **Exposure saturation** | 2017–2021 is heavily used; clean confirmation needs 2010–2016 outcome types not yet touched, or new data |
| **LLM contamination** | AI features cannot be validated by historical replay |
| **Compute and disk limits** | — |

### Technical debt

* Three regime implementations.
* Two value-area definitions.
* The free-text registry status field.
* Per-study guard code.
* The `learning` stub.
* `ai_gateway` unimplemented.
* Lab code paths that hard-code `/home/user/aurum_data`.

### Unresolved scientific questions

* Which state dimensions are stable enough to be useful?
* Can transitions be detected early enough to matter (detection delay vs false alarms)?
* Do transitions carry information beyond volatility level?
* Can trapped-positioning footprints be distinguished from ordinary flow with held data? (TPI says not yet.)
* Is any mechanism portable across instruments?
* How should value be measured when most findings are "no edge"?

---

## Appendix A. Market Transition Intelligence (MTI addendum)

### A0. Addendum coverage map

| Addendum point | Where answered |
|---|---|
| 1. Core principle (detect and understand changes point-in-time; transitions not assumed profitable) | A1; §6 learning loop; A7 non-goals |
| 2. Transition taxonomy (8 categories, not frozen) | A2 |
| 3. Observations: available vs missing vs proxy | A3; §3.1 labels |
| 4. Lifecycle (first signal vs confirmation; outcome recorded separately) | A4; §5.1 OutcomeRecord |
| 5. Adaptation and regime-change monitoring (flags only) | A5; §4.7 |
| 6. Integration with the 11 named components and studies | A6; §4.1–§4.7 |
| 7. MTI-01 in the roadmap | A7; §11 (MBIL-3) |
| 8. Foundational capability; reuse, new infrastructure, limitations, tests, open questions | A8; **A10**; A9 |

### A1. Principle

Aurum studies **changes** between market states as first-class, causally detected events.

**Central question:** *can Aurum detect and understand changes in market behaviour using only information available
at the time?*

Transitions are **not assumed to be trading opportunities.** MTI-01 has no outcome or return analysis.

### A2. Transition taxonomy (initial research categories; not frozen)

| Category | Candidate observable signature (point-in-time) | Existing anchor |
|---|---|---|
| Compression → expansion | Range / realised-vol ratio rises from below its trailing low quantile to above a high quantile; true-range / ATR spike | RegimeEngine Compression (RP-12) → Expansion (RP-07) |
| Expansion → compression | The reverse: vol and range ratio decay below the trailing median for a dwell | RegimeEngine dwell (RP-19) |
| Balanced → directional | Rising directional persistence (efficiency ratio, signed run length); acceptance beyond the balance range | Balanced Range → Trend; TPI acceptance |
| Directional → balanced | Falling efficiency; repeated failed extensions; rotation | TPI failures, repeated tests |
| Stable → unstable | Rising flap rate of state labels; disagreement across timescales; jump frequency | Flap-rate metric (RP-20); `Uncertain` |
| Unstable → stable | Dwell satisfied in one state across timescales | `Transition` → stable |
| Normal liquidity → liquidity stress | Spread widening and depth thinning (mbp-1 windows only); else PROXY: range per unit volume (impact proxy), volume spike with range | E1 / mech book library; Stage II S3/S4 metrics |
| Failed transition | A candidate transition whose new state does not confirm within the window, returning to the prior state | RegimeEngine `Transition` → `Uncertain` / back |

### A3. Observation availability (NQ, held data)

| Observation | Available | Coverage | Label |
|---|---|---|---|
| Realised volatility, candle range and range distribution | Yes | CME 1m 2010–2021 | OBSERVED (statistic) |
| Volume, volume acceleration | Yes | CME 1m. LSE partial (about 70% of CME) | OBSERVED (CME) |
| Trade arrival intensity | Partial | mbp-1 windows only (20 sessions + 587 windows; exposed). Elsewhere: 1m volume is a PROXY | OBSERVED / PROXY |
| Bid/ask spread | Partial | mbp-1 windows only | OBSERVED; **MISSING** elsewhere |
| Order-book depth | Top of book only | mbp-1 windows | OBSERVED (L1 only); depth beyond top **MISSING** |
| Aggressive buying / selling | Partial | mbp-1 aggressor flag | OBSERVED. LSE tick-rule invalid |
| Price impact | Partial | mbp-1 (Kyle-type per contract). 1m: \|return\| per unit volume = PROXY | OBSERVED / PROXY |
| Acceptance / rejection | Yes | TPI detectors, 2010–2021 | OBSERVED (rule-based) |
| Cross-market confirmation | Partial | ES (LSE 1m 2017–2021, roll caveats); QQQ OPRA snapshots only | OBSERVED (with caveats) |
| News / information events | **No** | FOMC schedule (Fed pages, 2010–2016 study) only; no calendar or headline history | MISSING (`intelligence.news` interface only) |

### A4. Transition lifecycle record (outcome-blind)

| Field | Meaning |
|---|---|
| `transition_id` | Hash(detector@version, instrument, timescale, candidate_time) |
| `previous_state` | State record ref (engine@version) at the candidate time |
| `candidate_time` (t₁) | **First detectable signal**: the first evaluation at which the frozen evidence rule fires, using data ≤ t₁ only |
| `evidence_at_t1` | Measure values and condition trace at t₁ (labels attached) |
| `new_state_candidate` | Candidate successor state |
| `confirmation_time` (t₂) | When the successor's entry conditions plus dwell are met (data ≤ t₂); null if never |
| `duration_detect_to_confirm` | t₂ − t₁ |
| `retrospective_onset` (t₀) | Change point estimated later with full-window data. Labelled **RETROSPECTIVE**; used only to measure detection delay; never a feature and never a real-time claim |
| `confidence` | Rule margin (as the RegimeEngine `scores`); **not a probability** unless calibrated and so labelled |
| `status` | CANDIDATE → CONFIRMED / FAILED_REVERTED (prior state resumes) / FAILED_OTHER (a different state) / SUPERSEDED / CENSORED (session or data end) |
| `data_quality` | Missing / imputed bars, source capability, roll / DST flags |
| `outcome_ref` | **Separate** OutcomeRecord, written only after its horizon by the evaluator; absent in MTI-01 |

**Rule.** Real-time claims use t₁ (and t₂) only. Any metric using t₀ is labelled RETROSPECTIVE.

### A5. Adaptation and regime-change monitoring (flags only; never automatic rule changes)

| Monitor | Method (pre-declared) | Reuse |
|---|---|---|
| Performance deterioration | Rolling out-of-sample loss differential vs a frozen baseline; CUSUM / Page-Hinkley on the differential; CIs by block bootstrap | `validation_science` decay, `edge_intelligence.decay` |
| Feature distribution shift | PSI / KS on rolling vs reference windows; drift detectors on feature streams; reported per feature | `edge.calibration` drift functions |
| Relationship change | Rolling coefficients / correlations with change-point tests | `analytics.correlation`, `lead_lag` |
| State-dependent reliability | Performance stratified by the state and transition status at forecast time | MSE records |
| Temporary vs persistent | A pre-declared persistence rule: a deterioration flag persists only if it holds for N consecutive windows and in ≥ 2 states. Otherwise it is TEMPORARY. Parameters frozen per monitor version | — |
| Recovery | The same tests, reversed; a recovered relationship returns to monitored status, never automatically to "valid" | — |

**Output.** ReliabilityRecords and flags go to the IDL and to human review. A flagged model is re-validated through
the EEE. Any rule change is a new frozen version.

### A6. Integration

| Component | Role of MTI |
|---|---|
| MOE | Supplies measures with availability times |
| BRE | Events become transition evidence (e.g. acceptance as balanced → directional evidence); events are tagged `DURING_TRANSITION` |
| MSE | Owns detectors and lifecycle |
| TPI | Trap episodes are stratified by state and transition (a natural Stage II matching key) |
| Volatility research | AP-H23 / MMF forecasts are monitored for state-dependent reliability |
| Order-flow research | Liquidity-stress transitions are only OBSERVED in mbp-1 windows |
| Cross-market research | ES confirmation of NQ transitions |
| News research | `CONDITIONAL_ON` information events once a point-in-time calendar exists |
| Deterministic replay | The `mr1` clock and the decision-graph replay reproduce t₁ / t₂ exactly |
| EEE | Transition definitions are frozen and ledgered |
| Market Memory | Episodes are indexed by transition type for as-of retrieval |

### A7. MTI-01: Market State Transition Discovery (first study; outcome-blind)

| Item | Plan |
|---|---|
| Objective | Can transitions be defined causally and detected in real time with acceptable delay and false-alarm rates on held NQ data? |
| Scope | Three categories first: compression → expansion, balanced → directional, stable → unstable. Plus failed transitions. Liquidity stress is descriptive only, on the exposed mbp-1 windows (exploratory) |
| Data | CME NQ 1m 2010–2016 (calendar front) and 2017–2021 (c.0); held; $0. **No forward returns, no P&L** |
| Method | (1) Freeze detector definitions in volatility units, using point-in-time thresholds from prior sessions only. (2) Build lifecycle records. (3) Compute the retrospective onset with an offline change-point method fixed in advance, for labelling only. (4) Measure: frequency; confirmation rate; failed-transition share; detection delay (t₁ − t₀, RETROSPECTIVE); false-alarm rate; flap rate; agreement across timescales and with the existing RegimeEngine labels. (5) Causal truncation and replay-parity tests. (6) Synthetic regime-switch validation with known change points before real data |
| Acceptance | Detectors causal (0 truncation mismatches); synthetic recovery within pre-declared delay and false-alarm bounds; real-data rates reported with CIs; no outcome store touched (static check) |
| Deliverables | Frozen spec, detector code and tests, lifecycle catalogue, detection-quality report, registry rows |
| Non-goals | Profitability, forecasting, strategy design |

### A8. Why transition intelligence is foundational, not another strategy

* **Shared conditioning layer.** Every study, forecast and monitor conditions on *state at the time* and *whether a
  transition is in progress*. TPI matching, volatility forecasts and order-flow studies all reuse one versioned
  record instead of re-deriving context.
* **Measured on detection quality.** Its quality is measured on detection delay, false alarms and stability, not
  returns. It can be validated without spending outcome data and without multiplicity cost.
* **The basis for monitoring.** The reliability monitor (A5) depends on it: "this model works in state X, not during
  transitions" is a statement Aurum can only make with transition records.
* **The memory index.** Market Memory is indexed by it: comparable episodes are retrieved by state, transition and
  sequence, as of the query time.

### A9. MTI limitations and unresolved questions

* Retrospective change points depend on the method chosen. Detection-delay numbers are relative to that reference.
* States are model-defined. There is no ground truth on real data, only on synthetic data.
* Liquidity-stress observation is window-limited and exposed.
* News-conditioned transitions are impossible without calendar data.
* Whether early detection carries **information** beyond volatility level is a later, outcome-based question needing
  its own preregistration and fresh data.

### A10. MTI: reuse, new infrastructure and test requirements (consolidated)

**Existing components to reuse**

| Need | Component |
|---|---|
| State contract | `intelligence.RegimeEngine`: taxonomy v1 (Compression, Expansion, Balanced Range, Trend, **Transition**, Uncertain), `condition_trace`, asymmetric entry/exit, minimum dwell (RP-19), transition timeout (RP-21), flap-rate metric (RP-20), `from_regime` |
| Transition-frequency and duration statistics | `analytics.regime` (`compute_transition_frequency`, `compute_longest_regime_duration`), as a descriptive variant only |
| Timing semantics | ADR-0007 `effective_at` (true onset) vs `occurred_at` (detection) → t₀ vs t₁ |
| No look-ahead, replay | `MarketView`; `RealClock` / `SimulatedClock`; `mr1` strict replay clock and hash-chained logs; `decision_graph` replay |
| Point-in-time volatility units | TPI u30 / u1 (prior 20 sessions only); futures sessions and rolls (`two_model`, `jdata`, `tpi/framework`) |
| Evidence events | TPI v1 acceptance / failure / repeated-test detectors; `xi_events` SMT/PSP (cross-market) |
| Liquidity measures | `mech` causal order-book library; Stage II footprint functions (spread share, minimum hit-side size, impact); mbp-1 coverage metadata |
| Monitoring | `edge_intelligence.decay`/`health`, `edge.calibration` drift, `validation_science` edge-decay trend, `analytics.correlation` / `lead_lag` |
| Governance | Freeze records, write-once outputs, the registry, exposure guards, causal-truncation harness pattern (TPI), outcome-blind static checks (F1/F2 Stage A pattern) |

**Required new infrastructure**

1. **Transition detector registry.** Versioned detectors per category, with frozen parameters in volatility units.
2. **Lifecycle store.** TransitionEvent (A4), append-only and bitemporal, plus a separate OutcomeRecord store written
   only by the evaluator.
3. **Retrospective segmentation module.** An offline change-point method fixed in advance. Its output carries the
   RETROSPECTIVE label and is physically separated from feature inputs.
4. **Detection-quality evaluator.** Measures delay, false-alarm rate, missed transitions, flap rate, failed-transition
   share and cross-timescale agreement.
5. **Reconciled multi-timescale state contract** (one ADR resolving the three regime notions).
6. **Reliability monitor** implementing A5. This replaces the `learning` stub for this purpose; it raises flags only.
7. **Synthetic regime-switch generator.** Known change points, volatility and liquidity regimes, failed transitions.
8. **Point-in-time news and economic-calendar source.** Not held, so news-conditioned transitions stay out of scope
   until one is approved.

**Test requirements**

| Test | Requirement |
|---|---|
| Causality | Every TransitionEvent recomputed with all later data deleted is identical (0 mismatches), applied to t₁ and t₂ |
| No future in real-time fields | Static and dynamic checks that t₀ and segmentation outputs never reach detector inputs, features or state records |
| Synthetic recovery | Detection delay and false-alarm rate within bounds **declared before running**, on series with known change points, including failed transitions and flapping regimes |
| Stability | Flap rate below the declared ceiling; dwell and hysteresis behaviour matches the RegimeEngine contract |
| Replay parity | Identical lifecycle records under SimulatedClock replay and RealClock shadow on the same data |
| Data quality | Gaps, imputed bars, rolls and DST produce CENSORED or flagged records, never silent transitions |
| Outcome blindness | MTI-01 code imports nothing from the outcome store (AST check); no return computed |
| Monitoring | Flags never alter a model or rule; a flag reproduces deterministically from logged inputs |
| Determinism | Identical content hash on rebuild |

