# Aurum Existing Capability Map (GMIS)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Status | PROPOSED (audit) |
| Scope | All 45 `aurum_core` modules (docstrings and READMEs) and the research lab (`research/`), mapped onto the eight GMIS capabilities |
| Method | Read-only. Platform module purposes from each module's `__init__` docstring [V]; lab facts from reports, the registry and code [V/R] |

**Status legend:**

| Status | Meaning |
|---|---|
| **IMPL-F** | Implemented, tested on fixtures |
| **IMPL-R** | Implemented and run on real data |
| **STUB** | Stub |
| **DESIGN** | Design only |
| **FROZEN** | Frozen research code |

"Tested" means unit / integration tests exist [R README / test counts]. **The platform suite (10,874 tests) was not
re-run in this audit.**

---

## 1. Observation Engine (OBS)

| Component | Location | Status | What it gives GMIS |
|---|---|---|---|
| `marketdata`: vendor adapters, ingestion, L0 / L1 / L2 layers, integrity, `MarketView`, deterministic replay, dataset import / certification / resampling, LSE adapter (ADR-0024) | `apps/core/.../marketdata` (45 files, 9.6k lines) | IMPL-F; LSE XAU / EUR / NAS100 import live-verified [R docs/39] | The governed observation substrate. `MarketView` time bound; fingerprints |
| `common.clock` (`RealClock`, `SimulatedClock`), typed time, event bus | `common` | IMPL-F | The time plane |
| `intelligence.features`, `feature_registry`, `snapshots`, `sessions` | `intelligence` | IMPL-F (XAU-oriented) | Versioned feature engine (DOC-18); sessions are FX/XAU (docs/07), not futures |
| `intelligence.news` (fail-closed blackout context) | `intelligence/news.py` | IMPL-F interface; **no calendar vendor** | "Unavailable ≠ clear" semantics |
| `feature_mining` (30 research features) | `feature_mining` | IMPL-F; quarantined from `MarketView` | Research-namespace features |
| `market_universe` (instrument metadata, cross-market relationships) | `market_universe` | IMPL-F | Instrument registry |
| **`mr1` bitemporal PIT store** (`pit_store.py`: event_time / published_at / available_at / vintage / revision_of; sealed, content-hashed; `view(as_of)` is the only read path; protected ≥ 2022 refused) | `research/market_intelligence/mr1` | IMPL-R (DEV 2017–21; pinned hash `8ab31e57…28ff`) | **The working PIT prototype** |
| `mr1/sources.py`, `fetch_sources.py` (CME session calendar, ALFRED vintages, FOMC schedule / release, source-status facts) | same | IMPL-R | Availability rules per source |
| Futures sessions, DST, rolls, early closes, cost model | `research/two_model/src/engine.py`, `data.py`; `research/joint/jdata.py` (calendar front); `research/tpi/framework/build_catalogue.py` (`guard`, `load_nq`, `build_sessions`, `vol_units`) | FROZEN, validated by tests and audits | **The futures session / roll contract** (MBIL D1) to extract |
| Gated, cap-safe Databento fetchers; free quote client | `research/two_model/e1`, `mech` | IMPL-R (several purchases) | Acquisition with caps |
| Guards (protected / contaminated refusal) | TPI `guard`; `conditional/cee/guard.py`; `e1/fetch.py`; `mr1` PIT refusal | IMPL-R | Not yet a shared library (MBIL S0) |
| Held data | `/home/user/aurum_data` (998 files, 2.96 GB; dossier inventory) | — | CME NQ 1m 2010–2016 and 2017–2021; mbp-1 windows; LSE NQ / ES 1m; OPRA QQQ 2013–16 |

* **Research findings:**
  * LSE ≠ CME tape (69% of prints; > 1 tick on 9.5% of minutes);
  * LSE tick-rule signing invalid (< 90%);
  * `ts_event` = bar open;
  * roll and integrity lessons (joint gate failed 3/11, then amended).
* **Duplication:** two PIT paths (`marketdata` L0–L3 vs `mr1/pit_store`); three loader families (`two_model`,
  `jdata`, `tpi`).
* **Risks:**
  * the holdout co-located on disk (LSE 2024–26 PREVIOUSLY ACCESSED);
  * no access logs;
  * an ephemeral data directory (no backup).

## 2. Behaviour Recognition Engine (BRE)

| Component | Location | Status | Notes |
|---|---|---|---|
| TPI Stage I trap-event catalogue (breach / acceptance / failure / displacement / rapid rejection; 173,910 rows, content hash `dc225a13…`) | `research/tpi/framework` | FROZEN; 0 / 12,495 truncation mismatches | First registered detector family |
| TPI Stage I.5 taxonomy, causal episode clustering, volatility-scaled placebo | `research/tpi/stage1_5` | FROZEN | Episodes; placebo contamination 7.9% |
| TPI Stage II matching / footprint (locked) | `research/tpi/stage2_design` | FROZEN; execution NO-GO | Control design |
| Zone detectors (SDZ, ONZ) | `research/two_model/sdz`, `onz` | FROZEN | Outcome-tested: no incremental edge |
| Order-flow / absorption detectors (E1), causal OFI library | `research/two_model/e1`, `mech` | FROZEN | mbp-1 coverage ≈ 3.9% of events |
| `behavioural_finance` (records evidence of behavioural phenomena) | `aurum_core/behavioural_finance` | IMPL-F | Platform record store; never run on futures |
| `edge.observations` fields such as `fvg_present`, `order_block_present`, `liquidity_sweep_status` | `aurum_core/edge` | Fields exist; **"no computation anywhere in this codebase"** [V docs/31 l.24] | Never implemented |
| MBIL BRE design (event vs state ownership; detector registry) | `research/mbil` | DESIGN | Contract |

* **Findings:**
  * sweeps, reclaims and fades rejected (A1–A4, B-*, V2);
  * L1 random-entry benchmark P(+1R first) = 0.4995;
  * E1 no absorption effect detected (underpowered).
* **Missing:**
  * FVG, BOS / MSS detectors (never implemented);
  * a generic detector registry.
* **Risks:**
  * inferred cohort annotations (TPI) mislabelled as observed;
  * full-sample strata (TPI I.5 / II) reused as inputs.

## 3. Market State Engine (MSE, including transitions / MTI)

| Component | Location | Status | Notes |
|---|---|---|---|
| `intelligence.RegimeEngine` v2: 10-regime taxonomy, Transition / Uncertain, hysteresis RP-19 / 21, flap rate RP-20 | `aurum_core/intelligence/regime.py` | IMPL-F; thresholds "activated, not validated" (B-06) | Composite label |
| `analytics.regime`: six-state classifier (docs/61) | `aurum_core/analytics/regime` | IMPL-F | Separate dimensions plus a lossy composite |
| `research.regime_validation` | `aurum_core/research` | IMPL-F | Regime validation tooling |
| `mr1/conditions.py` (session-scale, point-in-time percentiles) | `research/market_intelligence/mr1` | IMPL-R | Stateless |
| EX1 ex-ante features (`regime/features.py`) | `research/two_model/regime` | FROZEN | Regime strategies: STOP |
| **ADR-MBIL-001** canonical factorised StateVector + projections | `research/mbil` | PROPOSED | Reconciles the three regime notions |
| **SUI-1 / MTI-01 preregistration** (30-min RTH; vol_change, directionality; 2-evaluation confirmation; SYN-1…10; F1–F6) | `research/mbil/SUI1_PREREGISTRATION.md` | PREREGISTERED; **not authorised** | First MSE implementation |

* **Findings:**
  * move size is predictable (S1-TAIL ρ 0.15–0.31; MMF);
  * regime-conditioned strategies did not survive (EX1 all Holm 1.0).
* **Duplication:** three regime notions (resolved by projection, nothing deleted).
* **Risks:**
  * retrospective onsets (t₀) leaking into real-time state;
  * hysteresis implemented with look-ahead.

## 4. Cross-Market Relationship Engine (XMR)

| Component | Location | Status | Notes |
|---|---|---|---|
| `market_universe` (cross-market relationships, discovery, validation, monitoring) | `aurum_core/market_universe` | IMPL-F | Metadata plus relationships |
| `relationship_discovery` (statistically significant relationships: discover / validate / monitor / score) | `aurum_core/relationship_discovery` | IMPL-F | Never run on real cross-asset data |
| `analytics.cointegration` (M41), `analytics.lead_lag` (M42), `analytics.correlation` | `aurum_core/analytics` | IMPL-F | Statistics substrate |
| `research_intelligence.relationship_discovery` | `aurum_core/research_intelligence` | IMPL-F | **A second relationship-discovery implementation** |
| `causal_reasoning` (assumption tracking, interventions, counterfactual scaffolds) | `aurum_core/causal_reasoning` | IMPL-F | Explicit-assumption substrate; not a source of causal evidence |
| **PSP / SMT (NQ vs ES)**: event library (9 synthetic tests), Stage 0 audit (roll, sync, DST, correlation 0.90), H-XI-1 Stage 1 | `research/crossindex` | FROZEN | Primary +0.46 bp, upper bound 1.53 < 3 bp cost: **COST_EXCLUDED**. S2 SMT-alone +0.71 bp (Holm 0.032), not economic |
| Cross-asset quotes (ES, ZN, 6E, GC, CL daily $0.26 / hourly $4.51) | `research/market_intelligence/crossasset_quotes.json` | Quotes only; **not held** | — |
| Held cross-market data | LSE ES 1m 2017–2021 | Held | The only second instrument |

* **Findings:** cross-index divergence does not survive costs; the PSP/SMT audit refuses the "smart money"
  interpretation [V `PSP_SMT_DESIGN_AUDIT.md` l.12, 97].
* **Duplication:** three relationship modules plus `analytics` statistics.
* **Risks:**
  * correlation presented as causation;
  * relationship stability estimated on full samples;
  * an asynchronous-close bias across venues.

## 5. Hypothesis Discovery Engine (HDE)

| Component | Location | Status | Notes |
|---|---|---|---|
| `hypothesis_engine` (structured hypothesis records) | `aurum_core` | IMPL-F | Canonical record store (MBIL choice) |
| `research.hypotheses` (registration with a data gate) | `aurum_core/research` | IMPL-F | Kept as the gate |
| `hypothesis_generation` (candidate generation and ranking) | `aurum_core` | IMPL-F | Generates candidates only |
| `research_intelligence` (opportunity discovery from observations and documents) | `aurum_core` | IMPL-F | — |
| `discovery` (Research Discovery Framework), `alpha_discovery` (candidate-alpha lifecycle) | `aurum_core` | IMPL-F | — |
| `symbolic_reasoning`, `domain_models`, `knowledge_graph_engine` | `aurum_core` | IMPL-F | Reasoning substrates |
| `mr1/investigate.py` (mechanical attribution; deterministic falsifiable proposals, never accepted; duplicate check against the registry) | `research/market_intelligence/mr1` | IMPL-R | **Working anti-repackaging check** |
| Academic pilot extraction registry (paper registry, reproduction rules) | `research/academic/pilot` | IMPL-R | Literature → hypotheses |
| MBIL `FINDINGS_MAP.csv` (46 rejected, 3 positive in DEV only, 3 significant-not-economic, 9 inconclusive, 15 blocked) | `research/mbil` | IMPL-R | Seed for "never re-test cosmetically" |
| Programme syntheses (economic reset, opportunity assessment, conditional audit) | `research/*.md` | — | Human HDE outputs |

* **Duplication:** five generation / discovery modules (`hypothesis_generation`, `research_intelligence`,
  `discovery`, `alpha_discovery`, `strategy_evolution`).
* **Risks:**
  * repackaging rejected mechanisms;
  * HDE writing directly to the ledger;
  * LLM hindsight.

## 6. Predictive Intelligence Engine (PIE)

| Component | Location | Status | What it forecasts |
|---|---|---|---|
| **AP-H23** long-memory RV model (AR(5) on fractionally differenced log RV) | `research/academic/pilot/repro.py` `h23_volatility` | IMPL-R; SUPPORTED_DEV (QLIKE 0.220 vs GARCH 0.283) | Next full Globex session variance, issued after the 16:59 close |
| **MMF** M0–M5 / HAR walk-forward (frozen code hashes match `research/joint/FREEZE_RECORD.json`) | `research/forecasting` | IMPL-R on 2010–16 | T1 close-to-close r² (M3 best; M4 / M5 **fail**), T2 10:00–16:00 RV (**GO**, +13.3%), T3 log range (**GO**, +9.0%), T4 2σ event (inconclusive) |
| MMF audit (independent code; no material defect) | `research/forecasting/audit` | IMPL-R | — |
| MMF utility design (U1–U3) | `research/forecasting/utility` | DESIGN; sizing power ≤ 12% | Economic use not shown |
| `mr1` baseline forecast and evaluator | `research/market_intelligence/mr1/cycle.py`, `outcomes.py` | IMPL-R; Brier 0.264 vs 0.25 (**no skill**) | Overnight direction (baseline) |
| MR2 (next-day direction, layered models) | `research/market_intelligence/mr2` | FROZEN; ran on 2010–16: **STOP** (base rate best every year) | Direction |
| `probability` (Beta-Binomial setup win probability), `edge` calibration | `aurum_core` | IMPL-F | Win-rate calibration for setups |
| `monte_carlo_scenario_engine` | `aurum_core` | IMPL-F | Stress scenarios |
| Dynamic relevance design (model ladder; each rung must beat the one below out of sample) | `research/market_intelligence/AURUM_DYNAMIC_RELEVANCE_DESIGN.md` | DESIGN | — |

* **Findings:**
  * **magnitude: yes**, replicated on independent 2010–16 data;
  * **direction: no** (M-R2 STOP; MR1 no skill; 74 completed outcome studies with no edge);
  * overnight risk: **no validated forecaster** (VCOD-1 decision record).
* **Missing:**
  * a prediction ledger (immutable, pre-outcome);
  * forecasts that separate direction, magnitude, volatility and uncertainty in one schema;
  * per-model monitoring and failure criteria in the platform (`learning` is a stub).
* **Risks:**
  * batch-generated "point-in-time" forecasts presented as real-time records (MMF forecasts were batch-produced on
    2026-11-12);
  * T2/T3 timing misuse (issued at 10:00).

## 7. Evidence and Memory Engine (EME)

| Component | Location | Status | Notes |
|---|---|---|---|
| **`EXPERIMENT_REGISTRY.csv`** (117 rows; append-only, owner-closed rows updated in place by precedent) | `research/two_model` | IMPL-R | The multiplicity ledger (K = 74 completed rows) |
| Conditions ledger (307 rows), freeze records (21 + VCOD), approval files (14), write-once outputs | `research/*` | IMPL-R | Audit trail |
| `mr1/ledger.py` (hash-chained JSONL), `knowledge.py` (time-scoped knowledge, `learned_at`, scope), knowledge base (9 entries) | `research/market_intelligence` | IMPL-R | Memory prototype |
| Failure-learning design (decision-quality attribution, anti-hindsight, learning metrics) | `research/market_intelligence/AURUM_FAILURE_LEARNING_DESIGN.md` | DESIGN | — |
| `research_registry` ("permanent institutional memory") | `aurum_core` | IMPL-F | Promotion target for the ledger |
| `audit` (append-only log), `registry` (immutable versions, insert-only) | `aurum_core` | IMPL-F | Immutability |
| `research.validation_science` (bias, decision, lifecycle, metrics…), `validation_evidence_engine`, `validation_intelligence`, `research.validation`, `challenger` | `aurum_core` | IMPL-F | Statistics and grades |
| `edge`, `edge_intelligence`, `research.edge_lifecycle` (decay / health) | `aurum_core` | IMPL-F | Inputs to the reliability monitor |
| `knowledge_graph`, `knowledge_graph_engine` | `aurum_core` | IMPL-F | Memory store (MBIL choice: `knowledge_graph_engine`) |
| `learning` (outcome tracking, drift detection) | `aurum_core/learning` | **STUB** | — |

* **Duplication:**
  * four validation stacks;
  * three edge-health stacks;
  * three knowledge stores;
  * two ledgers (lab CSV vs `research_registry`).
* **Risks:**
  * memory used before `learned_at`;
  * findings without ledger citations;
  * separate familywise corrections presented as programme-level control.

## 8. Decision Intelligence Engine (DIE)

| Component | Location | Status | Notes |
|---|---|---|---|
| `pipeline` (UltronCoordinator: per-candle state machine, health gates, `MarketView`, fingerprints; owns `decisions`) | `aurum_core/pipeline` | IMPL-F | The governed decision loop (XAU) |
| `strategies.framework` (`SetupCandidate` / `NoTrade`) | `aurum_core/strategies` | IMPL-F | NO TRADE already first-class |
| `risk` (structural veto; `AlwaysVetoRiskEvaluator` placeholder default) | `aurum_core/risk` | IMPL-F | Veto authority |
| `decision_engine` (deterministic, explainable decisions; decision records with lifecycle) | `aurum_core` | IMPL-F | Decision-record store (Blueprint choice) |
| `decision_graph` (auditable graph execution, replay, provenance) | `aurum_core` | IMPL-F | Execution substrate (migration deferred) |
| `portfolio`, `portfolio_intelligence` (incl. a portfolio decision engine), `operator` (briefing / daily planning) | `aurum_core` | IMPL-F | Briefing; capital-allocation logic without an edge is vacuous |
| `paper`, `shadow`, `execution_analysis` | `aurum_core` | IMPL-F; **no campaign ever run** | Forward validation path |
| `signals` | `aurum_core/signals` | **STUB** (B-12) | No publication path |
| `ai_gateway` | `aurum_core/ai_gateway` | **STUB** | No interpretation text |
| `mr1/cycle.py` decision rule with abstention and data gates (WAIT on 21 of 21 nights) | `research/market_intelligence/mr1` | IMPL-R | **Working WAIT-first decision records** |
| Prop lifecycle simulator (`prop.py`, `prop2.py`) | `research/two_model/src` | IMPL-R with **unverified** rules | Constraint modelling |

* **Duplication:** four decision stacks (`pipeline`, `decision_engine`, `decision_graph`, the portfolio decision
  engine).
* **Risks:**
  * BUY / SELL emitted on evidence below its tier;
  * missing invalidation conditions;
  * unverified risk rules treated as verified.

---

## 9. Explicitly preserved work (owner list)

| Item | Where it sits | Preservation rule |
|---|---|---|
| MMF and AP-H23 | PIE (observation-mode models) | Frozen code and outputs untouched (hashes in `research/vcod/VCOD1_DEPENDENCIES.json`). Magnitude only; not an overnight risk forecaster (VCOD-1) |
| TPI | BRE detector family + TPI-owned INFERRED annotations | Stage I hash `dc225a13…` reproduced on registration; Stage II execution stays NO-GO |
| SUI-1 and MBIL-1 | MSE / OBS first implementation; component specs | Preregistration and freeze records unchanged; v1.0 / v1.1 preserved |
| Existing regime engines | MSE projection targets | Untouched and still running |
| PSP / SMT | XMR divergence family | Result COST_EXCLUDED preserved; no "smart money" label |
| **WTA** | — | **Not found in the repository [V]. Owner to identify** |
| Historical experiments (rejected, inconclusive) | EME memory | Registry rows cited, never re-defined; repackaging blocked by the HDE duplicate check |
| Deterministic replay and PIT architecture | OBS / time plane | `MarketView`, dual clock, docs/04 fingerprint, `mr1` PIT store reused; `mr1` is the prototype, not a third store |
