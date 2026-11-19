# AURUM: Forensic System Extraction, Quantitative Audit and Capital-Acquisition Investigation

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Branch / HEAD inspected | `claude/wonderful-gauss-o1nb5r` @ `d087d60` (162 commits; `main` has 50) |
| Method | Read-only inspection of the repository, its research artefacts and the external data directory `/home/user/aurum_data`. No existing file was modified. Nothing was purchased, downloaded or traded. No protected data was opened (files were hashed as bytes for the inventory only) |
| New files | `research/dossier/` only: this dossier, `APPENDIX_A_EXPERIMENT_REGISTRY.md` (all 117 registry rows, verbatim), `APPENDIX_B_TWO_MODEL_VARIANTS.md` (stored per-variant statistics), `ARTEFACT_INVENTORY.csv` (3,595 files, SHA-256), `EXTERNAL_DATA_INVENTORY.csv` (998 files, SHA-256), and the two read-only generator scripts |
| Audience | An independent senior software engineer and quantitative researcher |

**Evidence labels** used throughout:

| Label | Meaning |
|---|---|
| **[V]** | Verified in this session from a file, log or command output (path given) |
| **[R]** | Reported by a committed repository document; not re-run in this session |
| **[I]** | Inferred by this audit from [V]/[R] evidence |
| **[U]** | Unknown: no evidence exists in the repository |

---

## Bottom line (read first)

1. **There is no validated, tradable edge.** 74 registry rows are completed outcome studies [V]. None has passed its
   own validation gate as a trading strategy, and the 2024–2026 holdout has never been opened, because nothing earned it.
2. **Every intraday price-path family failed with adequate power.** Random entries under Aurum's own brackets hit +1R
   before −1R with probability **0.4995** (n = 28,380), against a driftless theory of 0.5000 [V `two_model/results/tables.json` L1].
   Stops, targets, breakouts and fades applied to a martingale have zero gross expectancy. Costs make them negative.
3. **The only statistically strong results are not trading edges.**
   * Volatility-magnitude forecasting: AP-H23 and MMF.
   * A rule identical to buy-and-hold: AP-H04.
4. **No account has been bought and no trade has been placed.** There are zero paper trades, zero live trades and zero
   withdrawals [V: no record exists]. Recorded data spend is **≈ $34** of Databento usage against promotional credit, plus
   **£0** of BigQuery [V].
5. **The "10R target / stop / time-exit" payout structure named in the brief does not exist in this repository.** A
   search for every plausible spelling found nothing (§6.1). Either it was done outside Aurum, or it is misremembered.
   Under zero edge, a 10R/1R bracket hits its target 9.1% of the time and has zero gross expectancy (§6.3).
6. **The binding bottleneck is the absence of a signal, not software, data plumbing or capital.** Building more
   infrastructure does not address it (§12).

---

# PART 1 — Complete project history

## 1.1 Original concept [R]

* **Defining documents:** `VISION.md`, `docs/01-vision-and-scope.md` and `README.md`.
* **Original product:** an **auditable, deterministic trading-signal platform for XAU/USD (spot gold)**.
* **Division of labour:** deterministic code owns every number; AI agents own only language (P-04). The risk-engine veto
  is structural (P-05).
* **Design rules:**
  * no look-ahead;
  * one code path for backtest and live (P-02/P-03);
  * immutable versions (P-06);
  * "No profitability claims anywhere" (P-14).
* **Version 1.0 definition:** one validated, live, replayable strategy publishing signals (`ROADMAP.md`).
* **What the original concept did not include:**
  * funded-account (prop-firm) capital acquisition;
  * NQ futures;
  * Ethereum MEV.

  All three arrived as later changes of direction (§1.3).

## 1.2 Chronological timeline

| Period | Phase | Intended | Implemented / evidence | Incomplete | Contributed to capital acquisition? |
|---|---|---|---|---|---|
| Before 2026-07-19 | Milestones 1–40 (platform foundation, Phases 0–2) | XAU/USD platform: contracts, `aurum_core` modular monolith, market data, research pipeline, strategies, regime, risk, validation, shadow, paper, challenger, edge, probability, execution analysis, discovery, feature mining, historical import | **No git history**: root commit `ed9fa41` (2026-07-19) imports 1,063 files / 159,758 lines in one commit [V `git show --stat`]. README holds completion reports for M5–M20 and M23 [V `README.md` lines 153–2106] | README "Current phase" text is stale: it says "Milestone 23 … not yet committed" and "Milestone 21 … most recent committed" [V `README.md` l.3–7], while git shows M41–M72 | No |
| 2026-07-19 → 08-04 | Milestones 41–62 (analytics / "intelligence" engines) | Cointegration (M41), lead/lag (M42), regime detection (M43), edge lifecycle (M44), opportunity ranking (M45), autonomous research orchestrator (M46), explainability (M47), capital allocation (M48), portfolio risk/decision, validation science, operator briefing/planning, edge intelligence, hypothesis generation, validation/research intelligence, domain models, symbolic reasoning (M60), knowledge graph (M61), causal reasoning (M62) | 22 commits [V `git log`]. Code under `apps/core/src/aurum_core/*` [V] | None was ever run on a real validated strategy, because none exists [I] | No |
| 2026-08-04 → 08-06 | Decision graph | Auditable graph execution, replay, provenance | `decision_graph` 3,389 lines [V] | Migration of `UltronCoordinator` onto it explicitly deferred as "real architectural risk for zero Version 1.0 benefit" [R `ROADMAP.md` §review 5] | No |
| 2026-08-06 | Roadmap restructuring | Critical path to V1.0 = M64–M81 (18 milestones) | `ROADMAP.md`, `ARCHITECTURE.md`, `VISION.md` [V] | — | No |
| 2026-08-06 → 08-11 | M64–M72 (Phase A/B) | M64 vendor decision; M65 historical data; M66 Opening Drive; M67 venue framework; M68 regime thresholds; M69 news blackout phase 1; M70 split; M71 spec template; M72a Trend Pullback retrofit; M72b sign-off | Commits `7f9b5b4` … `c6d82ea` [V]. ROADMAP marks M71 ✅ and M72a ✅ [V `ROADMAP.md` l.358, 408] | **M72b BLOCKED — PENDING OWNER POLICY** [V l.410, 473]. M73–M81 not started (no implementation, paper campaign, predictive validation, live adapter, dashboard, alerts, shadow campaign or first live signal) [I] | No. The XAU/USD Version 1.0 path stalled on 2026-08-11 |
| 2026-08-29 | Governance documents | "AI council research framework", ADR documents | `e0e835c`, `0bffb52`, `a4cb5b1` (the `main` merge base) [V] | — | No |
| **2026-11-08** | **Change of direction 1: NQ futures and a trader's two models** | Reconstruct a discretionary NQ trader's Model A (sweep/breakout, 25-pt stop, +1.6R) and Model B (fade / failed auction) from a brief; preregistered DEV/VAL/HOLDOUT | `research/two_model/` [V]. 18 hypotheses rejected at G1; interview addendum; V2 skeletons rejected; P1/P2 prop economics; holdout never opened | The trader's central components (QQQ options level; order-flow absorption) are **BLOCKED by data**, not refuted [R `FINAL_RESEARCH_VERDICT.md`] | Direct attempt. **Negative** |
| 2026-11-08 → 11-09 | Order flow (E1, OF-F*, F1/F2, E-ECON-0) | Absorption / imbalance at failed auctions using Databento mbp-1 | E1 pilot, CME rebuild, Stage 1 interim (no effect); F1/F2 Stage A; E-ECON-0 STOP [V registry] | E1 Stage 2 never authorised; OF-F2/F3 designed only | Negative |
| 2026-11-09 | Regime programme (EX1); mechanism discovery; news design; market-intelligence blueprint; MR1 point-in-time replay | Regime-conditional intraday strategies; information-first designs | EX1 STOP; MR1 demo (Brier 0.264 vs 0.25: no skill) [V registry] | News study never executed (no news data) | Negative |
| 2026-11-10 → 11-11 | SDZ, ONZ zone studies; MR2 freeze; academic pilot | Supply/demand zones; overnight zones; published anomalies on NQ | SDZ / ONZ: NO INCREMENTAL EDGE; ONZ closed by owner; academic pilot 12 rows (AP-H23 / H04 supported in DEV only) [V] | — | Negative / not tradable |
| 2026-11-12 | Conditional edges (C1/C2/S1-TAIL); MMF + M-R2 on 2010–2016 (first purchase of independent data); options volatility Stage 0 | Conditioning; volatility forecasting; implied-vol edge | C1 16/16 NOT_SUPPORTED; C2-b plausible, not economic; MMF GO (magnitude only); M-R2 STOP; VE-R1 NO-GO [V] | MMF utility experiment designed, not run | No tradable result |
| 2026-11-15 | Economic edge reset; FOMC independent test; opportunity assessment; rebalancing feasibility | Find any economically motivated edge | H-FOMC-IND v1.1 **NEGATIVE** (mean net −8.4 bp) [V]; rebalancing NO-GO now | — | Negative |
| 2026-11-16 | NQ/ES PSP/SMT (H-XI-1) | Cross-index divergence | COST_EXCLUDED (upper bound 1.53 bp < 3 bp cost) [V] | — | Negative |
| 2026-11-17 → 11-18 | TPI (trapped positioning) | Outcome-blind trap catalogue, then a matched design | R1 Stage 0 NO-GO; Stage I catalogue 173,910 rows; Stage I.5; Stage II design **NO-GO for execution** (matching support 0.85%) [V] | No outcome was ever computed | No |
| **2026-11-19** | **Change of direction 2: Ethereum MEV (AMEV-1)** | DEX arbitrage / back-running profitability, measurement only | BigQuery June extraction, £0; frozen classifier **invalid** (391k ETH gross implausible) [V] | Classifier v2 proposed; no P&L | No |
| 2026-11-19 | MBIL-1 (market-behaviour intelligence architecture), ADR-MBIL-001, SUI-1 preregistration | Observation-only state ontology | Design documents only; implementation **not authorised** [V `SUI1_AUTHORIZATION_CHECKLIST.md`] | Everything | No (by design, observation only) |

## 1.3 Changes of direction [I from §1.2]

1. **XAU/USD signal platform → NQ futures research lab** (2026-11-08).
   * No ADR or roadmap update records this change.
   * The platform's instrument scope is still XAU/USD; `discovery` v1 is closed to Forex/Metals/Indices.
   * The NQ research runs entirely as stand-alone scripts under `research/`, outside `aurum_core`.
2. **Discretionary reconstruction → mechanism-first, outcome-blind research** (TPI, MBIL).
3. **Futures → Ethereum MEV** (AMEV-1, 2026-11-19). Phase 0 itself recorded that crypto lies "outside Aurum V1
   architecture" [V registry AMEV-1-P0].
4. **Capital acquisition via funded accounts.** This entered as an objective in the two-model brief (P1/P2). It has never
   had a platform milestone.

## 1.4 Abandoned or blocked features [V unless marked]

| Feature | Status | Evidence |
|---|---|---|
| Live signal publication (`signals`) | Stub, 4 lines: "Not implemented: arrives Phase 4/6; channel blocked by B-12" | `aurum_core/signals/__init__.py` |
| Learning loop (`learning`) | Stub: "Not implemented: arrives Phase 8" | `aurum_core/learning/__init__.py` |
| LLM egress (`ai_gateway`) | Stub: "Not implemented: arrives Phase 7" | `aurum_core/ai_gateway/__init__.py` |
| Frontend `apps/web` | Not stood up | README "What this repository contains" |
| MLflow / Prometheus / Grafana | Not stood up (`infra/prometheus`, `infra/grafana` hold one placeholder file each) | README; `git ls-files infra` |
| Broker integration | B-14 open: no broker selected | `docs/23`, README blockers |
| News blackout | B-10 open; phase-1 architecture only (`c2bce3c`) | README |
| Trend Pullback strategy sign-off (M72b) | BLOCKED pending owner policy | `ROADMAP.md` l.410 |
| MetaTrader 5 adapter | Investigated, **not recommended**: only `win_amd64` wheels exist, so it needs a Windows sidecar | `docs/28` §9, l.89, 118 |
| E1 Stage 2, OF-F2/F3, O1–O3, MD-F3, MR2-H1–H3 run, VE-R2, H-REB-1, H-LETF, MTI-01, SUI-1 | Designed / frozen / deferred, never run | Registry |

## 1.5 Significant bugs and remediations (research lab) [V commit messages and registry]

| Bug | Where | Remediation | Evidence |
|---|---|---|---|
| `uint32` overflow in E1 prevalence | E1 pilot | Fixed before Stage 1 | `1441667`; registry E1-P0 "prevalence 19.5% after uint32 fix" |
| Simulator defect found by ground-truth tests | two_model engine | Fixed before results | `EXECUTION_VALIDATION.md` l.37 |
| C2 `KeyError` before any output | Conditional C2 | Owner-approved minimal fix; failed log preserved | `C2_DEFECT_2026-11-12.md`, `b10395f` |
| Joint 2010–16 integrity gate FAILED 3/11 | Joint MMF/M-R2 | Integrity Amendment 1 (owner option A); `v1_FAIL` report preserved | `research/joint/INTEGRITY_FAILURE_2026-11-12.md` |
| H-XI-1 Stage 1 crash (mixed-offset timestamp parse) | Cross-index S5 | v2 UTC fix only; v1 preserved | `e087ca9`, `48f65c9` |
| Ambiguous `USING` join; proxy resets; cap drift; token expiry | AMEV BigQuery | Explicit `ON` joins; retries; owner cap rules | `research/amev/bq/exec_june*.log` |
| User e-mail and project id in job JSON | AMEV logs | Redacted, and the unpushed commit amended before push | This session's history; `exec_june.json` |
| Python `hash()` used for placebo ids (non-deterministic) | TPI I.5 | Switched to `hashlib` before results | `research/tpi/stage1_5/placebo.py` |
| Registry row-count errors in reports | Audit, S1-TAIL | Corrected by commit | `b56be51`, `87a0296` |
| EMA warm-up for non-24/7 instruments; test isolation | Platform marketdata | Fixed | `c6bb8f0`, `67d497b` |

## 1.6 Current state (2026-11-19) [V]

* **Platform.** XAU/USD Version 1.0 stalled at M72b. No platform commit since 2026-08-29.
* **Research lab.** 117 registry rows: 74 completed outcome studies, 43 designed / frozen / blocked / proposed. The
  conditions ledger has 307 rows. Latest work: the SUI-1 preregistration, awaiting owner approval of A1–A4 (no implementation).
* **Money.** No account, no trading, no paper trading.

---

# PART 2 — Software architecture

## 2.1 Stack [V unless marked]

| Layer | Fact |
|---|---|
| Language | Python 3 (`apps/core/pyproject.toml`; `.venv`). The platform is typed (`py.typed`) |
| Code size | ≈ 318,495 lines of `.py` across the repository (platform, tests and research) [V `wc -l`]. Platform modules below |
| Backend | `aurum_core` **modular monolith**, 45 module directories under `apps/core/src/aurum_core/`. Import boundaries are enforced by `import-linter` (22 contracts per README) |
| Database | PostgreSQL + TimescaleDB, Redis (`make up`, `infra/compose`). Alembic at `0023` per README [R]. Not exercised in this session |
| Contracts | `packages/contracts` (`aurum-contracts`): JSON Schema plus a Python binding (31 files) |
| Frontend | **None** (`apps/web` not stood up) |
| CI | `.github/workflows/ci.yml` (1 workflow) |
| Deployment | `infra/docker`, `infra/compose`, `infra/deploy` (1 file). **No production deployment exists** [I] |
| Monitoring | Prometheus / Grafana placeholders only |
| Configuration | Versioned config / risk profiles in the platform (P-06). Research uses frozen spec files plus SHA-256 freeze records (21) and approval files (14) [V inventory] |
| AI components | Deterministic plane only. `ai_gateway` is a stub. The "AI council" is a documentation framework (`research_debates/`, `docs/Research`). No LLM is called by any code path that affects a number [R P-04; V stub] |
| Research lab | Stand-alone scripts in `research/` (3,343 tracked files, 174 code files, 31 test files) using numpy / pandas / databento / BigQuery clients. Raw data sits outside git in `/home/user/aurum_data` (998 files, 2.96 GB) |
| Tests | Platform: 692 `test_*.py` files with 10,874 test functions [V `grep`]. Research: 28 test files with 318 `def test_` [V]. **Not executed in this session**; the README says the M21 suite ran twice against real Postgres/Redis [R] |

## 2.2 Repository tree (tracked files, depth 2) [V `git ls-files`, 5,168 files]

```
AURUM-THE-ZENNIN-/
├── README.md (2,159 lines; stale status header)  ROADMAP.md (938)  VISION.md (294)  ARCHITECTURE.md
├── apps/core/                       1,621 files  aurum_core platform + tests
│   └── src/aurum_core/  (45 modules; lines of .py)
│       research 15,079 · marketdata 9,642 · portfolio 9,173 · analytics 7,077 · operator 6,683
│       decision_graph 3,389 · edge 2,962 · strategies 2,919 · intelligence 2,763 · research_intelligence 2,716
│       feature_mining 2,653 · discovery 2,466 · pipeline 2,446 · causal_reasoning 2,417 · paper 2,325
│       challenger 2,295 · research_runner 2,091 · hypothesis_generation 2,057 · risk 2,006 · edge_intelligence 1,977
│       knowledge_graph_engine 1,970 · shadow 1,821 · validation_intelligence 1,715 · knowledge_graph 1,657
│       research_orchestrator 1,498 · domain_models 1,467 · market_universe 1,429 · execution_analysis 1,391
│       symbolic_reasoning 1,378 · monte_carlo_scenario_engine 1,378 · decision_engine 1,365 · probability 1,339
│       portfolio_intelligence 1,335 · strategy_evolution 1,305 · relationship_discovery 1,305 · alpha_discovery 1,288
│       research_registry 1,175 · hypothesis_engine 1,112 · validation_evidence_engine 1,062 · research_scheduler 1,061
│       behavioural_finance 877 · registry 848 · common 807 · audit 137 · api 73
│       signals 4 (stub) · learning 3 (stub) · ai_gateway 2 (stub)
├── packages/contracts/                 31 files
├── docs/                               84 files + docs/adr (67 ADRs) + docs/Research, docs/evidence
├── infra/ (docker, compose, deploy, prometheus, grafana)   .github/workflows/ci.yml   scripts/   research_debates/
└── research/                        3,343 files (the NQ / crypto research lab)
    ├── two_model/        1,217  Model A/B, N1, V2, E1, OF, mech, regime (EX1), SDZ, ONZ, news, prop, EXPERIMENT_REGISTRY.csv
    ├── market_intelligence/ 1,720  blueprint, mr1 (PIT replay), mr2, knowledge_base (9 KB JSON), run outputs
    ├── tpi/                 78  R1 Stage 0, framework/Stage I, stage1_5, stage2_design
    ├── conditional/         70  C1, C2, S1-TAIL, cee engine, conditions_ledger.csv (307 rows)
    ├── amev/                53  Ethereum MEV (bq/, amev_sim/)
    ├── event_fomc/          51  H-FOMC-IND
    ├── joint/               36  2010–2016 purchase, integrity gate, MMF + M-R2
    ├── crossindex/          30  PSP/SMT (H-XI-1)
    ├── forecasting/         29  MMF, audit, utility design
    ├── volatility_edge/     25  VE routes, options Stage 0
    ├── academic/            18  academic pilot (AP-*)
    ├── mbil/                12  MBIL-1, ADR-MBIL-001, SUI-1
    ├── rebalancing/          1  · three programme-level syntheses (reset, opportunity, conditional audit)
    └── dossier/                 THIS DOSSIER (new)
```

## 2.3 Module status (platform) [V code / R README / I]

| Module | Responsibility | Status | Tested? | Known weakness |
|---|---|---|---|---|
| `marketdata` | Vendors, dataset import / certification / resampling, LSE adapter | Implemented; only the LSE vendor is real (ADR-0024) | Yes [R] | Built for XAU/USD. The NQ research does **not** use it (uses `research/two_model/src/lse3_fetch.py` and the databento client directly) [I] |
| `intelligence` (RegimeEngine v2) | 10-regime taxonomy with hysteresis | Implemented; thresholds "activated, not validated" (B-06) | Yes [R] | One of three regime notions (see 2.5) |
| `analytics.regime` | Six-state classifier | Implemented | Yes [R] | Conflicting vocabulary |
| `strategies` | Trend Pullback, Failed Breakout, Opening Drive (XAU) | Research-only hypotheses | Yes [R] | None validated; M72b blocked |
| `risk` | Deterministic sizing / veto | Research-scoped only | Yes [R] | B-04/05 open (no account model) |
| `research` (backtest/validation) | Backtest, walk-forward, gates | Implemented | Yes [R] | Never applied to NQ |
| `paper`, `shadow` | Simulated orders / observation | Implemented | Yes [R] | **No paper or shadow campaign has ever been run** [V: no outputs] |
| `challenger`, `edge`, `probability`, `execution_analysis`, `discovery`, `feature_mining` | Experiment / evidence machinery | Implemented | Yes [R] | Consume trade observations that do not exist for any validated strategy |
| M41–M62 engines | Cointegration, lead/lag, ranking, orchestration, capital allocation, KG, causal, symbolic… | Implemented code | Unit tests [R] | No real-data use evidenced; capital allocation without an edge is vacuous [I] |
| `signals`, `learning`, `ai_gateway` | Publishing, learning, LLM | **Stubs** | — | No live path exists |

## 2.4 Research-lab architecture [V]

* **Per-study package:**
  1. preregistration / spec (`*_PREREG*.md`, `*_SPEC*.md`);
  2. a freeze record (SHA-256 of code and data);
  3. an approval file;
  4. synthetic tests run **before** data;
  5. a single run;
  6. a write-once results file;
  7. a report;
  8. an append-only registry row.
* **Protections:** guards refuse 2022+ files by name; the `holdout.py` sentinel refuses a second opening.
* **Statistics:** session- or week-block bootstrap, cluster-t, Holm within family; programme Bonferroni proposed in TPI II.
* **Point-in-time replay kernel:** `research/market_intelligence/mr1/pit_store.py` (pinned `8ab31e57…28ff`).

## 2.5 Architectural inconsistencies [V/I]

1. **Two disconnected worlds.**
   * The governed platform (`MarketView`, dual clock, L0–L3 lineage, fingerprints, risk veto) has never processed one NQ bar.
   * The NQ lab re-implements its own loaders, simulator (`two_model/src/engine.py`) and cost model.
   * The platform's guarantees (P-02 one code path) therefore **do not cover** any research result [I].
2. **Three regime notions** with conflicting labels: `RegimeEngine`, `analytics.regime` and `mr1/conditions.py`
   (ADR-MBIL-001 proposes a reconciliation; not implemented).
3. **Two value-area definitions** (TPI catalogue vs BV2-VA): they reconcile 3,311/3,311 only under a documented mapping [V Stage I.5].
4. **Instrument scope drift.** The platform is XAU/USD-only; the research is NQ, ES, QQQ options and Ethereum. No ADR covers the change.
5. **Stale top-level status.** The README status header predates 30+ milestones.
6. **Several simulators with different conventions:**
   * two_model `engine.py`: 15:55 time exit; through-fill limits; pessimistic ordering;
   * `regime/ex1.py`;
   * ONZ / SDZ engines;
   * `conditional/cee`.

   Each was tested separately. Cross-simulator agreement was checked only for C2 R0: exact reproduction, with 99.5%
   same-sign trades between LSE and CME.

---

# PART 3 — Data infrastructure audit

## 3.1 Sources ever used or investigated

| Vendor / source | Instruments, coverage, resolution | Bid/ask? | Held / used | Cost | Quality findings |
|---|---|---|---|---|---|
| **London Strategic Edge (LSE) Data 3.0**, free plan, proxy-injected key | `futures/NASDAQ100` 1m 2017-04-02 → 2026-11-07; `SP500` (ES) 1m 2017-04 → 2021-12; XAU/USD (platform, ADR-0024) | **No** historical bid/ask on the free plan [R `EXECUTION_VALIDATION.md` l.3] | `raw/NQ_1m_2017_2021.parquet`, `raw/NQ_1m_2022_2026.parquet` (31.5 MB, sha256 `1dfa55dc…529b22`, retrieved 2026-11-08T04:27Z), `raw/ES_SP500_1m_2017_2021.parquet` [V] | $0 | LSE is a **different vendor tape**: 69% of CME prints; 7.2% of prints absent from CME at the same price within 1 s; ≈ 5 ms lag; LSE vs CME differ > 1 tick on 9.5% of minutes [V registry E1-D0, E1-P0]. Unadjusted; rolls at session open Mon–Wed of expiry week [V XI-PSP-SMT-S0] |
| **LSE tick** | NQ trades, 20 sessions (12 in 2017–2021, **8 in 2022–2023**) | No | `tick/*.parquet` [V] | $0 | Tick-rule signing vs exchange aggressor: 77% of trades / 84% of volume, so **unusable for signed flow** (< 90%) [V OF-F0] |
| **Databento GLBX.MDP3 (CME)** ohlcv-1m `NQ.c.0` | 2017-04-02 → 2022-01-01, calendar front month | No | `databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst` [V] | $5.99 [R `E1_CME_DEVELOPMENT_REBUILD.md` l.18] | `ts_event` = bar open (verified). One contract per day, held into its thin expiry week; roll handled by session exclusion [R] |
| Databento ohlcv-1m `NQ.FUT` (all contracts) | 2010-06-06 → 2017-01-01; 2,478,045 records | No | `databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst` | $9.0468 + 1h samples $0.0235 = **$9.0704** quoted (cap $9.25) [V `research/joint/fetch_log.json`] | Frozen integrity gate **FAILED 3/11**, then passed after Amendment 1. 2014-12-31 is the one unexplained gap; 107 buffer-forced sessions [V registry, joint docs]. **Partly used** (MMF, M-R2, FOMC, R1/TPI structure), so no longer a clean holdout |
| Databento **mbp-1** (top of book plus trades, ns timestamps) | 597 event windows 2017–2023 (pilot 119 + Stage 1 478), 1.3 GB | **Yes** (BBO) | `databento/mbp-1/` [V] | Pilot ≤ $2.69; Stage 1 official $10.3104 (worst case ≤ $10.42) [R `E1_STAGE1_RESULTS.md` l.22] | Pre-trade BBO confirmed 93%; side N 0% [V E1-P0]. **10 windows are in 2022–2023 (contaminated)**, plus 10 derived `trades_cache` files [V inventory] |
| Databento mbp-1 full sessions (F1/F2 Stage A) | 20 full DEV sessions, 901 MB | Yes | `databento/f1f2_stageA/` + `fetch_log.jsonl` | **$5.90** (5.89999 worst-case cumulative) [V `fetch_log.jsonl`] | Measurement pilot PASS |
| Databento **OPRA** `cbbo-1m` | QQQ options, 2013-04 → 2016-12, 169 requests, 153,520 records | Yes (NBBO) | `databento/opra/qqq_cbbo1m_stage0` | **$0.0229** quoted (cap $0.10) [R `volatility_edge/stage0/STAGE0_SPEC.md` l.177] | Usable 107/169; IFLY round trip ≈ 25% of credit [V VE-R1-S0-RUN] |
| Databento quotes never bought | mbp-1 full DEV+VAL $94.50 (56.4 GB); tbbo $104.76; DEV mbp-1 windows $49.98; full order book $51.72; CME VAL 2022–23 $2.56; NQ.FUT 2021-12 → 2024 $3.79 | — | Not held | — | [V registry OF-F1, E1-R1, E1-IE, EX1; R `UTILITY_DESIGN.md`] |
| **Google BigQuery** public `crypto_ethereum` / `goog_blockchain` | Ethereum 2025-06-02 → 06-15 (D) logs / transactions / traces | n/a | `aurum_data/amev/june` (177 MB) | **£0**: sandbox; billed bytes Q2 46.67 GB, Q3 1.69 GB, Q4 18.45 GB, within the free 1 TiB [V `research/amev/bq/exec_june*.json`] | Log-only classifier invalid (see §4) |
| **CME direct** (DataMine / Group Lite L3) | L3 history only from 2026-02 (inside holdout) | — | Never bought | Paid | [R `FINAL_RESEARCH_VERDICT.md` step 2] |
| **MetaTrader 5** | Broker-dependent XAUUSD | Broker quotes | Never integrated | — | Windows-only wheels; not recommended [V `docs/28` §9] |
| **Broker quotes** (any broker) | — | — | **None ever collected** | — | B-03 / B-14 open [V README] |
| Six other XAU candidates (OANDA etc.) | — | — | Adapter boundary only | — | `docs/28` |
| News / macro data | — | — | **None held** | — | News design never executed |
| Point-in-time options open interest | — | — | Not held (OPRA `statistics` exists from 2013; owner barred further option purchases) | — | [V reset §1] |

## 3.2 Handling

* **Timezones.** Bars are converted UTC → America/New_York, DST-aware (`market_cme_dev.pkl` RTH grid 09:30–16:00 ET).
  A DST synthetic test was added after the H-XI-1 crash. ADR-0007 defines the event / available / recorded time terms [R].
* **Roll.**
  * LSE: unadjusted. DEV studies exclude roll windows and cross-contract prior days (18 removed) [V E1-R1].
  * NQ.FUT 2010–16: all contracts, with a volume-roll rule plus a buffer [R joint].
  * No back-adjusted series is used for P&L. Trades never span a roll by construction [R].
* **Contract specs.** NQ $20/pt, MNQ $2/pt, tick 0.25 [V `MODEL_A_SPECIFICATION.md` l.14].
* **Storage.** Vendor-native `.dbn.zst` and parquet with JSON sidecar manifests (sha256, vendor checksum, retrieval time).
  Pickled derived grids (`market.pkl` 56 MB, `market_cme_dev.pkl` 169 MB, `bias.npy`, `onz_grid.npz`) [V].
* **Integrity checks.** Per-study gates: E1-R1 integrity, joint integrity gate, XI Stage 0 sync / DST / missing-bar
  audit, TPI repro checks (0/12,495 mismatches) [V].

## 3.3 Is the data good enough for realistic backtesting? [I]

| Use | Verdict |
|---|---|
| Testing whether a **price-path signal exists** at 1-min resolution (DEV 2017–2021, CME and LSE) | **Adequate**. Same-bar ambiguity ≤ 1% of trades; 1 s resolution unnecessary [V P8-F2] |
| Modelling realistic **fills, spread and slippage** | **Not adequate**. No continuous bid/ask history; costs are fixed ticks (PROVISIONAL). mbp-1 covers ≈ 3.5–3.9% of event windows [V TPI-FRAMEWORK 105 / 2,692] |
| Order-flow mechanisms | **Not adequate**. Coverage ≈ 3.9%; LSE signing invalid; L3 only in the holdout era |
| Options positioning | **Not possible** (no point-in-time open interest) |
| Clean out-of-sample confirmation | **Partly compromised**. See §9 (VAL viewed on the LSE tape; the holdout is physically on disk) |
| Durability | **At risk**. All 2.96 GB live in an ephemeral container directory outside git, with no backup evidenced [V/I]. Hashes allow verification, not recovery |

---

# PART 4 — Quantitative research history

**Completeness.** Every registry row (117) is reproduced verbatim in `APPENDIX_A_EXPERIMENT_REGISTRY.md`. The per-variant
trade statistics stored by the two-model studies (n, mean R, CI, total R, win rate, P(+1R first), exit shares,
controls, execution sensitivity) are in `APPENDIX_B_TWO_MODEL_VARIANTS.md`. Below, each study family lists its fixed
parameters and outcomes.

**Not computed.** Profit factor, maximum drawdown and Sharpe were **not computed** by most studies. They are given only
where a study reported them. Where a field was not reported, the table says **NR**.

**Not extended.** This audit computed no new outcome statistics.

## 4.1 Global conventions

| Item | Value | Source |
|---|---|---|
| DEV / VAL / HOLDOUT (two-model) | 2017-04-03 → 2021-12-31 / 2022-01-01 → 2023-12-31 / 2024-01-01 → 2026-11-06 | `MODEL_A_SPECIFICATION.md` l.102 |
| Gates | G1 DEV mean net R > 0 and beats controls; G2 VAL; G3 VAL Holm p < 0.05 vs both controls and ≥ 60% positive years; G4 holdout once, only for G3 survivors | l.96–99 |
| Base costs (NQ) | $4.50 RT + 1 tick adverse entry + 1 tick stop exit (+1 tick on spike bars ≥ 3× median range); gap-through stops fill at open −1 tick; limits fill only on a 1-tick trade-through; pessimistic intrabar ordering | `EXECUTION_VALIDATION.md` l.28–32 |
| Base / stress cost in points (academic, conditional) | 0.725 / 1.30 pts RT | `academic/pilot/PILOT_REPORT.md` l.98 |
| Time exit (two-model, SDZ) | 15:55 ET open −1 tick | `engine.py` l.23 |
| Risk per trade | Expressed in **R** (1 contract, or 1R = stop distance). No percentage-of-equity sizing was used except in P1/P2 (MNQ/NQ contract counts) | specs |
| Spread | Not modelled separately (no bid/ask); absorbed into the tick slippage | `EXECUTION_VALIDATION.md` l.3 |
| Multiplicity | Holm within family (e.g. Holm52 for C1; EX1 counted 26 prior tests). A programme-wide Bonferroni over K completed rows (K = 74 now, α = 0.05/75 = 6.7 × 10⁻⁴) was introduced only in TPI Stage II design | registry; `stage2_design` |

## 4.2 Model A family (liquidity sweep / consolidation breakout) [V `results/main_results.json`; Appendix B]

* **Common rules:**
  * NQ 1m, RTH;
  * entry at the next bar open +1 tick;
  * stop 25.00 pts (1R) stop-market;
  * break-even at +1R touch (next bar);
  * target +40 pts (1.6R) through-fill;
  * time exit 15:55.

  Controls are C-rand (random entries) and C-time (matched time), with identical exits and costs.
  [V `MODEL_A_SPECIFICATION.md` l.61–79]
* **CONS validity:** 60-min range ≤ 0.35 × median RTH range of the prior 20 sessions (l.40).

| ID | Hypothesis | DEV n | DEV mean R [95% CI] | Win rate | P(+1R first) | Exits (stop/target/BE/time) | VAL n, mean R | Holm p | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| A1 | Sweep-and-reclaim of prior-day / overnight (PD + ON) levels, bias-aligned | 344 | −0.060 [−0.174, +0.060] | 0.328 | 0.490 | 0.462 / 0.247 / 0.160 / 0.131 | 165, −0.071 | 1.0 | REJECTED G1 |
| A2 | Sweep-and-reclaim of 60-min CONS high/low, bias-aligned | 491 | −0.096 [−0.184, −0.006] | 0.340 | 0.461 | 0.422 / 0.187 / 0.130 / 0.261 | 241, −0.010 | 1.0 | REJECTED G1 |
| A3 | Breakout continuation of 60-min CONS, bias-aligned | 400 | −0.003 [−0.105, +0.100] | 0.375 | 0.502 | 0.410 / 0.238 / 0.122 / 0.230 | 204, −0.094 | 1.0 | REJECTED G1 |
| A4 | Sweep-and-reclaim of PD + ON levels, no bias filter | 1,126 | −0.011 [−0.071, +0.052] | 0.349 | 0.513 | 0.439 / 0.258 / 0.162 / 0.141 | 562, −0.061 | 1.0 | REJECTED G1 |
| A5 | QQQ options level (trader's central condition) | — | — | — | — | — | — | — | **BLOCKED (data)** |
| N1-A1…A4 | Same as A1–A4, stops scaled to the trader-era price | 366–1,272 | −0.195 … −0.067 | NR | NR | stored | −0.150 … −0.066 | — | REJECTED G1 |
| AV2-S, AV2-SD | Interview-conforming short-only range-contained sweeps | 592 / 136 | −0.103 / −0.168 | 0.321 / 0.287 | 0.472 / NR | stored | 295, −0.118 / 88, −0.176 | 1.0 | REJECTED G1 |

**Execution sensitivity, DEV mean R** [V `execution_sensitivity.json`]:

| Scenario | A1 | A2 | A3 | A4 |
|---|---|---|---|---|
| Zero cost | −0.040 | −0.064 | **+0.025** | +0.012 |
| Stress | −0.072 | −0.125 | −0.023 | −0.032 |
| MNQ costs | −0.081 | −0.117 | −0.024 | −0.032 |

Neighbouring parameters (20/30-pt stops, 1R target, latency +1 bar) never produce a material positive.

## 4.3 Model B family (fade of 60-min extremes / failed auctions) [V; Appendix B]

* **Rules:**
  * stop 12.50 pts (1R);
  * 50% off at +1R (through-fill);
  * break-even on the remainder;
  * runner to VWAP if VWAP is ≥ 1R beyond entry, else per spec;
  * trigger = a 5m rejection candle at a 60-minute extreme (close in the top/bottom 40%). The trader **never described this trigger** [R audit B-5..7].

| ID | DEV n | DEV mean R [CI] | Win rate | VAL n, mean R | Verdict |
|---|---|---|---|---|---|
| B-A (base) | 2,723 | −0.132 [−0.172, −0.092] (random −0.062: significantly **worse** than random) | 0.448 | 1,265, −0.077 | REJECTED |
| B-B profile filter | 713 | −0.102 [−0.175, −0.026] | 0.467 | 171, −0.133 | REJECTED |
| B-Bt TPO filter | 760 | −0.107 [−0.179, −0.040] | 0.467 | 175, −0.097 | REJECTED |
| B-E failed-auction filter | 292 | −0.213 [−0.317, −0.100] | 0.418 | 136, −0.070 | REJECTED |
| B-F combined | 137 | −0.319 [−0.471, −0.156] (filter significantly harmful: diff −0.193 [−0.358, −0.029]) | 0.372 | 30, +0.068 | REJECTED |
| B-C options gamma, B-D absorption | — | — | — | — | **BLOCKED (data)** |
| N1-B-* | 50–2,915 | −0.544 … −0.253 | NR | −0.209 … +0.414 (n = 15) | REJECTED |
| BV2-VA-4R / VA-VW / PD-4R / PD-VW (80% at 4R or VWAP exits) | 1,234 / 1,234 / 1,228 / 1,228 | −0.085 / −0.106 / −0.061 / −0.050; 80%-target hit 0.094–0.138 | NR | 671, −0.013 / −0.023; 666, −0.129 / −0.157 | REJECTED |
| C2-RUN (BV2-VA on CME) | 1,267 | −0.083R; C2-b +2.51 pts [+0.21, +4.7] conditional diff; net +0.50 pts; stress −0.08 | NR | — | PLAUSIBLE_MECHANISM, not economic |

## 4.4 Supporting / benchmark studies [V registry]

| ID | Content | Result |
|---|---|---|
| X1 | Execution robustness, all variants | No variant positive under base / stress / MNQ; max zero-cost +0.025R; same-bar ambiguity ≤ 1% |
| P8-F1 / F2 | Profile approximation; 1 s resolution | POC/VAH/VAL error 0.88 / 0.63 / 0.50 pts; ≤ 1.0% of trades ambiguous |
| **L1** | Random entries under the A and B brackets, zero cost, DEV+VAL, n = 28,380 | P(+1R first) **0.4995** (theory 0.5); P(+1.6R \| +1R) 0.6343 (theory 0.625); gross **−0.0005R**; B: P(+4R \| +1R) 0.2409 (theory 0.25) |
| P1 | Prop lifecycle, generic templates T1–T3 (50K, $3,000 target, $2,000 max loss), 4/6/10 MNQ | See Part 8 |
| P2 | Zero-edge coin flip with the trader's sizing | Passes 12–30% of evaluations |

## 4.5 Order flow / microstructure [V registry]

| ID | Design | Result | Verdict |
|---|---|---|---|
| OF-F0 | LSE tick rule vs exchange aggressor | 77% trades / 84% volume; LSE ≈ 73% of CME volume | LSE unusable for signed flow |
| OF-F1 | Absorption, full mbp-1 | Quote $94.50 (56.4 GB); pilot $2.51 | Stopped at Stage 0 |
| E1-P0 / D0 / R1 / IE | Pilot, diagnostic, CME rebuild, information efficiency | Signal Jaccard 0.742; A1 MDE 0.31–0.37R; 3-stage OBF plan, power 74% | Stage 1 approved (cap $10.50) |
| **E1-S1** | Absorption at failed auctions, 478 windows | Base −0.138R (681 signals); A1 n = 38 Δ −0.039 [−0.49, +0.53]; A2 n = 70 Δ +0.017 [−0.38, +0.43] | No effect; large effect not excluded; Stage 2 never authorised |
| MD-F1/F2, **E-ECON-0** | 60-s aggressive OFI → next 60 s, 20 full sessions | ρ = −0.008, upper 95% 0.0067 vs break-even 0.104; forward net −0.28 pts/trade (stress −0.73) | **STOP** |

## 4.6 Regime and conditional [V registry]

* **EX1** (CME NQ.c.0 DEV 968 sessions; walk-forward OOS 2019 ∪ 2020 ∪ 2021; nested ridge and abstention tuning)
  [V `EX1_PREREG_FROZEN.md`].
  * Strategies: S1 ORB continuation; S2 intraday momentum (first half-hour → last half-hour); S3 VWAP reversion;
    S4 gap fade; with U (unconditional), H (regime-conditioned), P-CELL and P-RIDGE selectors.
  * OOS points per trade: U1 +1.61; U2 −1.75; U3 −2.68; U4 −1.43; H1 +2.98 (+0.034R); H2 −0.71; H3 −6.18;
    H4 +2.26 (+0.112R, driven by 2020 n = 29); P-CELL −3.01; P-RIDGE +0.35.
  * Minimum raw p 0.103; every Holm p 1.00. **STOP.**
* **C1-S1…S4** (16 prespecified conditions): every Holm52 p = 1.00; **NOT_SUPPORTED**. C1-EXPL: 92% / 83% of the
  apparent P&L came from 2018.
* **S1-TAIL:** winners not recognisable before entry; S1 is convex large-move capture (≥ 2σ mornings, 5.9%, made
  +2,849 pts vs −2,332 on other days); move size is predictable (ρ 0.15–0.31).

## 4.7 Zones and sequences [V registry]

| ID | Rules | Result |
|---|---|---|
| SDZ-PRIMARY | 15-min supply/demand zones; T1 = 5-min close break, stop at the opposite boundary ±1 tick, target 1.5R, time exit 15:55; $4.50 + 1 tick | 992 sessions → 10 primary breaks (≈ 2.5/yr). ret60 +0.71 ATR [−0.39, +2.17] (n = 7). **No incremental edge**; power-limited |
| SDZ-LOOSE-POSTHOC | Loosened | 98 breaks; ret60 +0.10 ATR [−0.16, +0.40]. No edge (post-hoc) |
| ONZ-SEQ, P1–P3 | Overnight multi-day zones (full Globex), entry next open +1 tick; stop 1 tick beyond the near boundary; target 1.5R; maximum hold 1 trading day; $4.50 + 1 tick per fill; stress $5.50 + 2 ticks [V `ONZ_PREREG.md` §7] | **P1:** n = 466; −1.97 pts/trade [−5.92, +2.13]; −0.04R; win rate 39.3%; **PF 0.90**; **max DD −1,012 pts**; 2/5 years positive. **P2:** n = 217; −0.13R; PF 0.92. **P3:** n = 338; −0.08R; PF 0.93. Holm p 1.00. **NO POSITIVE EXPECTANCY**; owner-closed |

## 4.8 Academic anomalies (AP pilot, NQ.c.0 DEV, base 0.725 pts, stress 1.30) [V registry]

| ID | Effect | Result | Verdict |
|---|---|---|---|
| AP-H02a | Intraday momentum | Net +0.95 pts [−0.95, +2.81]; stress +0.37; Holm 0.37 | INCONCLUSIVE |
| AP-H04 | Time-series momentum (monthly) | +238 bp/month, but long in 100% of months; correlation with buy-and-hold 1.00 | Supported, but **no timing content** |
| AP-H05 | Variant | 17 months only | INCONCLUSIVE |
| AP-H08a | Pre-FOMC drift | Event-only net +36.75 pts; 13:30 window +34.1 bp p = 0.038; Holm 0.54 | INCONCLUSIVE, then tested independently (§4.10) |
| AP-H08b | FOMC control | −15.32 bp, p = 0.31 | Control null as expected |
| AP-H09 | Announcement days | +7.74 bp; Holm 1.0 | INCONCLUSIVE |
| AP-H15a / b | Overnight vs intraday; first hour | Night +8.66 bp [+4.75, +12.56], night−day +4.81 [−1.78, +11.97]; first hour opposite sign | INCONCLUSIVE / NEGATIVE |
| AP-H16a / b | European-open hour (02:00 → 03:00 ET) | +0.89 bp; gross +0.74 pts vs cost 0.725; stress −0.56 | INCONCLUSIVE (cost-limited) |
| AP-H20 | Volatility-managed exposure | Sharpe 1.02 vs 1.86 (worse) | NEGATIVE |
| **AP-H23** | HAR-type volatility forecast vs GARCH | OOS 2020–21 n = 403: QLIKE 0.220 vs 0.283; DM t = 3.68; Holm 0.0013 | **Supported (DEV)**: a forecast, not a trade |

## 4.9 Forecasting and options (2010–2016 independent data) [V registry]

| ID | Result |
|---|---|
| **MMF-2010-16** | Move-magnitude models: T2 M4 vs M3 +13.3% [8.6, 17.2] (Holm < 1e-4); M5 vs M2 +40.7%; T3 +9.0% / +23.9%; T1 features fail (−17 … −23%); H23 replication 6/6. **GO to utility experiment** (magnitude only, not direction). Independent audit: no material defect |
| MR2-2010-16 | Next-day direction: H1–H3 all below the base rate (Holm 1.0); **STOP** |
| VE-R1-S0-RUN | QQQ implied vs MMF: corr(log IV, log MMF) 0.83; IFLY cost 25% of credit; favourable z 0.53. **NO-GO**; route closed |
| U-MMF utility | Designed; sizing utility power ≤ 12%. **Not run** |

## 4.10 Event, cross-index and flow [V registry]

* **H-FOMC-IND v1.1 RUN** (independent 2010–2016 sample, 53 meetings, frozen):
  * mean net **−8.4 bp** (gross −6.1, stress −10.3); SE 9.6–10.2; p 0.81; 95% upper bound net +8.7 bp;
  * 2/7 years positive; placebo +3.7.
  * **NEGATIVE**: the published 49 bp is excluded.
* **H-XI-1** (NQ/ES PSP/SMT, LSE 1m 2017–2021, 239 primary events / 208 days):
  * primary +0.46 bp [−0.79, +1.74]; upper bound 1.53 bp < 3 bp cost;
  * S2 SMT-alone +0.71 bp (Holm 0.032), not economic.
  * **COST_EXCLUDED.**
* **H-REB-1, H-LETF-DOSE:** NO-GO / DEFERRED (underpowered; no flow data).

## 4.11 Non-outcome research (no P&L by design) [V]

* **TPI:**
  * R1-S0: 3,242 events; placebo contaminated (69% / 60%); MDE ≈ 5 bp vs 2.5 bp cost; NO-GO.
  * Stage I: 173,910 rows.
  * Stage I.5: 11,511 episodes; placebo contamination 7.9%.
  * Stage II design: support 0.85%; propensity SMD −0.27; accepted controls 72% contaminated; NO-GO for execution.
* **MR1-DEMO:** frozen baseline WAIT 21/21; Brier 0.264 vs 0.25 (no skill); leakage audit PASS.
* **AMEV-1-JUNE-D** (Ethereum, 2025-06-02 → 06-15, 14 days):
  * the frozen log-only classifier C4 is **invalid** (implausible 391k ETH gross);
  * observed: 132 builder-paying contracts paid 358 ETH coinbase + 26 ETH priority + 40 ETH gas (≈ 25.6 ETH/day to builders);
  * no P&L can be computed.
* **MBIL-1 / SUI-1:** design only.

---

# PART 5 — Strategies and edges

**Legend:**
* **Impl / BT / Val / HO** = implemented / backtested / passed validation / passed holdout;
* **Costs** = survived realistic costs;
* **E+** = positive expectancy shown.

| Concept | What it exploits | Aurum experiments | Impl | BT | Val | HO | Costs | E+ | Prop-suitable | Evidence class |
|---|---|---|---|---|---|---|---|---|---|---|
| **Smart Money Concepts** (generic) | Institutional footprints | Only as the operationalised pieces below. The PSP/SMT audit explicitly refuses the "smart money" interpretation [V `PSP_SMT_DESIGN_AUDIT.md` l.12, 97] | Partly | Partly | No | — | No | No | No | Tested pieces failed |
| **Liquidity sweeps** | Stop-runs at obvious highs/lows reverse | A2, A4, AV2-S/SD, N1-A2/A4; TPI trap catalogue (outcome-blind) | Yes | Yes | **No** | Not opened | No | No | No | **Rejected** |
| **Fair Value Gaps** | Imbalance gaps get revisited | **Never implemented.** `fvg_present` exists only as a recorded field in `edge` observations, and docs/31 says such fields have "no computation anywhere in this codebase" [V `docs/31` l.24, 54] | No | No | — | — | — | — | — | **Idea only** |
| **Break of Structure / Market Structure Shift / CHoCH** | Trend-change confirmation | **No reference anywhere** in code or docs [V grep: 0 files] | No | No | — | — | — | — | — | **Never explored** |
| **Asia range** | Overnight range breakout / fade | Only the conditioning variable `ret_asia` (18:00 → 02:00 ET) in C1 [V `conditional/cee/environment.py` l.125]; overnight zones (ONZ); AP-H15a overnight drift | Partly | Yes (ONZ, C1) | No | — | No | No | — | Rejected / inconclusive |
| **London session** | European-open information | AP-H16a/b (02:00 → 03:00 ET) | Yes | Yes | No | — | **Cost-limited** (gross 0.74 vs cost 0.725 pts) | No | No | Inconclusive |
| **New York session** | Cash-open information, ORB, opening drive | EX1 S1 (ORB), S4 gap fade; AP-H15b first hour; platform Opening Drive (XAU) | Yes | Yes | No | — | No | No (S1 +1.61 pts, Holm 1.0) | — | Rejected |
| **Volatility expansion** | Expansion after compression; large-move capture | EX1 H-variants, S1-TAIL, MMF, AP-H23, VE-R1, SUI-1 (design) | Yes | Yes | **Forecast skill yes; trading no** | — | — | No | — | **Forecast validated (magnitude); no trade** |
| **Mean reversion** | Fades of extremes / VWAP / gaps | Model B (all), BV2, EX1 S3/S4, C2 | Yes | Yes | No | — | No | No | No | **Rejected** (B-A significantly worse than random) |
| **Trend following** | Persistence | AP-H04 (= buy-and-hold), AP-H20 (negative); Model A bias (bias hurt: A1 −0.060 vs A4 −0.011) | Yes | Yes | No | — | — | No timing evidence | — | Rejected / non-informative |
| **Momentum** | Intraday / TS momentum | AP-H02a, EX1 S2 | Yes | Yes | No | — | Weak | No | — | Inconclusive / rejected |
| **Statistical patterns** | Zones, sequences, conditions | SDZ, ONZ, C1 (307-row ledger), M-R2 | Yes | Yes | No | — | No | No | — | Rejected |
| **Calendar effects** | Pre-FOMC drift, announcements, rebalancing | AP-H08a/b, AP-H09, **H-FOMC-IND v1.1 (independent: NEGATIVE)**, H-REB-1, H-LETF | Yes | Yes | **Failed independent test** | — | — | No | Overnight-hold restrictions apply | Rejected |
| **Order flow / absorption** | Passive defence at levels | E1, OF-F*, E-ECON-0 | Yes | Yes (3.9% coverage) | No | — | No | No | — | Rejected / underpowered |
| **Options positioning** (GEX, QQQ levels) | Dealer hedging flows | A5, B-C, O1–O3 | No | No | — | — | — | — | — | **BLOCKED (data)** |
| **Cross-index (PSP/SMT)** | NQ/ES relative strength | XI-PSP-SMT, H-XI-1 | Yes | Yes | No | — | **Cost-excluded** | No | — | Rejected |
| **Trapped positioning (TPI)** | Trapped traders' forced exits | TPI R1, Stage I–II | Catalogue only | No outcomes | — | — | — | — | — | Infrastructure only |
| **Ethereum MEV** | Arbitrage / back-running | AMEV-1 | Measurement only | No | — | — | — | — | Not applicable | Measurement defect |

**Strategies with evidence of an edge:** none.

**Strategies that are only ideas:**
* FVG and BOS/MSS (never implemented);
* options positioning (blocked);
* rebalancing / LETF (deferred);
* MTI / SUI-1 (design).

**Statistically real but not tradable:**
* volatility-magnitude forecasting (AP-H23, MMF);
* AP-H04 (identical to holding the index).

---

# PART 6 — Current best-performing edge

## 6.1 The "10R target / stop / time-exit" structure: NOT FOUND [V]

**Search.** The whole repository (code, documents, results, logs; `.git` excluded) was searched for:
* `10R`, `10 R`, `10.0R`;
* `target_r = 10`, `tp_r … 10`, `rr = 10`, `1:10`;
* `time exit`, `time-exit`, `time_stop`.

**Findings:**
* Every `10R` hit is unrelated: the strings "−0.10R" and "+0.10 R" (an effect size).
* The largest target multiple in any Aurum experiment is **4R**: Model B V2, "80% at 4R" (BV2-*-4R); fixed-2R runner sensitivity.
* Time exits exist at the 15:55 ET open (two-model, SDZ) and the 1-trading-day maximum hold (ONZ).
* No experiment with a 10R target, and no breakdown of a 10R payout by exit type, exists in this repository.
* There are no Pine Script files (0 `*.pine`) and no notebook containing such a study.

**Conclusion.** The figures cannot be recovered from this repository and are **not** reconstructed here. **[U]** If the
study exists, it was done outside Aurum, for example on TradingView, in a separate repository or a spreadsheet. The
owner must supply its source before it can be audited. Until then it must be treated as **unverified**.

## 6.2 Strongest results actually on record [V registry]

| Rank | Result | Exact numbers | Discovery → validation → holdout | Tradable? |
|---|---|---|---|---|
| 1 (statistical) | **MMF move-magnitude forecasting** (2010–2016, independent of DEV) | T2 M4 vs M3 +13.3% [8.6, 17.2] (Holm < 1e-4); T3 +9.0% (Holm 0.002); weak in 2013 (3 of 4 years) | Built on DEV and replicated on 2010–16 (AP-H23 6/6). No VAL, no holdout | **No.** It forecasts the size of the move, not its direction. Its options use is NO-GO (VE-R1); sizing-utility power ≤ 12% |
| 2 (statistical) | **AP-H23** HAR vs GARCH | QLIKE 0.220 vs 0.283; DM t = 3.68; Holm 0.0013 | DEV OOS 2020–21 only | No (forecast) |
| 3 | AP-H04 TSMOM | +238 bp/month, correlation 1.00 with buy-and-hold | DEV only | No timing content (identical to long beta) |
| 4 (best trading-rule point estimate, two-model) | A3 breakout continuation | DEV −0.003R [−0.105, +0.100]; zero cost +0.025R; VAL −0.094R | Failed G1 | No |
| 5 (best regime OOS) | EX1 H4 | +2.26 pts, +0.112R per trade; driven by 2020 (n = 29); Holm 1.00 | Failed | No |
| 6 (best calendar in DEV) | AP-H08a pre-FOMC | DEV event-only net +36.75 pts (p 0.079, Holm 0.54) | **Independent 2010–16 test NEGATIVE**: −8.4 bp net, p 0.81 | No |
| 7 | C2-b, H-XI-1 S2 | +2.51 pts conditional (net +0.50, stress −0.08); +0.71 bp (Holm 0.032, upper bound 1.18 bp) | DEV only | No (below costs) |

**Exit-type contribution** (the closest structure on record: Model A's stop / 1.6R target / break-even / 15:55 time exit).

| Variant (DEV) | Stop | Target | Break-even | Time | Mean R |
|---|---|---|---|---|---|
| A1 | 46.2% | 24.7% | 16.0% | 13.1% | −0.060 |
| A3 | 41.0% | 23.8% | 12.2% | 23.0% | −0.003 |

[V `main_results.json`]

The stored results hold exit **shares**, not mean R per exit type. Recovering per-exit R needs a DEV-only read of
`results/trades_dev_val.pkl`, which also holds VAL rows. This audit did not perform that read, because it was not authorised.

**Sensitivity**:
* **Costs:** see §4.2; zero-cost maxima +0.025R (A3) and +0.012R (A4).
* **Volatility:** EX1 regime variants all Holm 1.0; the C1 volatility conditions are NOT_SUPPORTED.
* **Assets:** NQ only for trading rules. ES appears only in H-XI-1. QQQ options appear only in VE-R1.

## 6.3 What a 10R / 1R bracket does with zero edge (synthetic, [I])

Computed in this audit by Monte Carlo:
* 200,000 paths × 250 trades;
* P(win) = 1/(k+1), the driftless barrier probability;
* cost 0.03R per trade (≈ NQ base cost on a 25-pt stop);
* fixed risk as a percentage of the starting balance.

It uses **no market data**. It is a benchmark, not a result.

| Target (R) | P(target) | Gross EV | Net EV | Median longest losing streak (250 trades) | Risk/trade | P(drawdown ≥ 5%) | P(drawdown ≥ 10%) | P(+10% before −10%) |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.500 | 0 | −0.03R | 7 | 0.25% / 0.5% / 1% | 0.53 / 0.95 / 1.00 | 0.05 / 0.53 / 0.95 | 0.00 / 0.10 / 0.33 |
| 3 | 0.250 | 0 | −0.03R | 15 | 0.25% / 0.5% / 1% | 0.88 / 1.00 / 1.00 | 0.34 / 0.88 / 1.00 | 0.09 / 0.34 / 0.43 |
| 5 | 0.167 | 0 | −0.03R | 22 | 0.25% / 0.5% / 1% | 0.97 / 1.00 / 1.00 | 0.54 / 0.97 / 1.00 | 0.20 / 0.41 / 0.44 |
| **10** | **0.091** | **0** | **−0.03R** | **36** | 0.25% / 0.5% / 1% | 1.00 / 1.00 / 1.00 | 0.80 / 1.00 / 1.00 | 0.34 / 0.43 / 0.40 |

**Interpretation:**
* A 10R structure creates no expectancy by itself.
* It does create **convexity**: a zero-edge trader reaches +10% before −10% 34–43% of the time. That is why such
  structures can look attractive in evaluation statistics.
* The P2 result (a coin flip passes 12–30% of generic evaluations) is the same effect.
* Pass rates of this size are therefore **not evidence of an edge**. A 10R structure also guarantees long losing
  streaks (median 36), which collide with daily-loss and consistency rules.

## 6.4 Verdict

The strongest *validated* findings forecast **volatility**, not direction. Nothing on record is tradable. The
statistically interesting results (MMF, AP-H23) are inputs that might improve sizing or abstention. Their economic
utility is unproven, and an available design (U-MMF) has power ≤ 12%.

---

# PART 7 — Execution reality audit

| Item | Research assumption | Live reality | Evidence status |
|---|---|---|---|
| Bid/ask spread | Not modelled separately; absorbed into 1-tick slippage per market fill | NQ RTH is usually 1 tick wide; wider overnight and at news | **Not measured** outside the mbp-1 windows. LSE has no bid/ask [V `EXECUTION_VALIDATION.md` l.3] |
| Variable spreads | +1 tick on spike bars (range ≥ 3× the median of the prior 20) | Spikes at news and the open | Proxy only |
| Slippage | 1 tick entry, 1 tick stop / time exits; stress +1 more | Depends on size and liquidity | Not validated against fills (no fills exist) |
| Market impact | None (1 contract or ≤ 10 MNQ) | Negligible at this size [I] | — |
| Entry delay | Next-bar open after the signal bar; +1-bar latency sensitivity | Human or API latency of seconds | Sensitivity done (X1); results unchanged |
| Stop execution | Stop-market fills at stop −1 tick; gap-through fills at the bar open −1 tick | Same mechanics; worse at gaps | Reasonable [I] |
| Limit execution | Fills only on a 1-tick trade-through (queue-conservative); touch = no fill | Queue position unknown | Conservative |
| Intrabar ordering | Pessimistic (stop before target) | — | Ambiguity ≤ 1% of trades [V P8-F2] |
| Overnight financing | Futures: none. CFD (FTMO US100): ≈ 1–1.5 bp/night swap | **Untested.** No CFD price data was ever used | [R `NEWS_MACRO_RESEARCH_DESIGN.md` §6; unverified] |
| Session restrictions | RTH studies, flat by 15:55 | Most futures prop firms require a flat book by the daily cutoff | [R, third-party summaries, unverified] |
| Closures / hours | Excluded sessions; roll windows; weekend detection | Holiday sessions, early closes | Handled by exclusion |
| Contract specs | NQ $20/pt, MNQ $2/pt, tick 0.25 | Same | [V] |
| Cost per round trip | $4.50 + ticks; base 0.725 pts; stress 1.30 pts | Broker / prop commissions vary; **MNQ costs are ≈ 2× heavier in R** | [V `EXECUTION_VALIDATION.md` l.61] |
| Price source | LSE tape (two-model, V2, XI) or CME (E1, EX1, ONZ, C2, AP) | The broker / prop feed (often CFD for FTMO-style firms) | LSE ≠ CME on 9.5% of minutes; **CFD prices never examined** |
| Live fills | — | — | **Zero live or paper fills exist anywhere** [V] |

**Does the edge disappear under realistic execution?** There is no edge to disappear. **At zero cost, no variant is
materially positive** (max +0.025R). Costs only move results from ≈ 0 to negative [V X1]. The research's execution
model is adequate for the *negative* conclusions. It is **not** adequate to certify any future positive result (no
bid/ask history, no fills, no CFD data).

---

# PART 8 — Funded-account and capital-acquisition audit

## 8.1 Verified rules: none [V]

* **No firm rule has been verified.** Firm help-centre hosts (for example `help.topstep.com`, `intercom.help`) are
  outside the environment's network allowlist.
* Third-party sources contradicted each other: 50% vs 55% consistency; intraday vs end-of-day trailing.
  [V `PROP_FIRM_LIFECYCLE_RESULTS.md` §1]
* **FTMO:** one mention, in a design note, sourced from blogs: "FTMO 2-Step 'Swing' (CFD US100: overnight, weekend and
  news allowed)" [V `NEWS_MACRO_RESEARCH_DESIGN.md` l.104]. FTMO's profit targets, daily / maximum loss limits, minimum
  trading days, consistency rules, payout schedule and fees are **not recorded anywhere in the repository [U]**. They
  are not stated here, to avoid inventing them.
* **FTMO instrument mismatch:** FTMO trades CFDs. No Aurum study has used CFD prices, spreads or swaps, so **FTMO
  compatibility is untested [V/I]**.
* **QT INSTANT: zero mentions in the repository [V].** Rules, fees and compatibility are entirely **[U]**.
* **Accounts:** no account has ever been bought, attempted or simulated against a named firm's verified rules [V].

## 8.2 Simulated outcomes (generic templates; rules ASSUMED)

**P1 model:**
* Generic 50K futures templates T1–T3: $3,000 target; $2,000 max loss; end-of-day or closed-trade trailing; optional
  $1,000 daily limit; 50% consistency.
* Funded payouts every 5 winning days, 90% split.
* 60-day evaluation horizon; 250-day funded horizon.
* Model A DEV+VAL trade streams with MNQ costs, 5-session block resampling, 3,000 lifecycles per cell.

[V `PROP_FIRM_LIFECYCLE_RESULTS.md`]

| Strategy, size (risk per trade) | P(pass) | P(≥ 1 payout) | E[cash to trader] per attempt | Median evaluation days |
|---|---|---|---|---|
| A1, 4 MNQ ($200 = 10% of max loss) | 0.000 | 0.000 | $0 | 60 |
| A1, 10 MNQ ($500 = 25%) | 0.093 | 0.039 | $45 | 35 |
| A3, 10 MNQ | 0.155 | 0.067 | $92 | 31 |
| A4, 10 MNQ | 0.201 | 0.083 | $113 | 12 |
| **Random entries (zero edge), 10 MNQ** | **0.200** | **0.098** | **$197** | 38 |

* **Strategy vs random:** every Model A cell is below the zero-edge baseline at the same size.
* **Daily limit:** the $1,000 daily limit (T3) never binds at these sizes.
* **Fee comparison:** E[cash] per attempt is the break-even total fee. With fees "in the usual tens to hundreds of
  dollars" (not verified), every configuration is expected to lose money.
* **Decision:** no account recommended.

**P2** (zero-edge coin flip with the trader's 25-pt stop and +1.6R, 1/2/5 NQ, generic G50/G100/G150 templates)
[V `ORIGINAL_INTERVIEW_RECONSTRUCTION_AUDIT.md` §6.6]:
* P(pass) is 0.15–0.30 across feasible cells (for example 1 NQ, G50, base costs: 0.258).
* E[cash] per attempt is $212–$763.
* P(≥ 4 of 10 passes | p = 0.26) = 0.24.
* The trader's reported "~4/10 passes" and "40–50% ROI" are therefore **not distinguishable from zero edge**, and are
  unverified (no statements).

## 8.3 Answers to Part 8's fields

| Field | Status |
|---|---|
| Daily drawdown, maximum drawdown, profit target, minimum days, consistency, payout conditions | Generic templates only (§8.2); firm-specific **[U]** |
| Risk per trade | Simulated at 10–25% of max loss (P1) and 1–5 NQ (P2). The §6.3 benchmark gives 0.25 / 0.5 / 1% of balance |
| Expected time to pass | 12–60 trading days (P1 medians), driven by trade frequency |
| P(pass), P(payout) | ≤ 0.20 / ≤ 0.10, with or without the strategy, and **no better than random** |
| Expected net withdrawal after fees | **Negative** for every configuration once realistic fees apply [I from P1] |

**Ranking by probability of a withdrawal.** The best available configuration is a *random-entry* strategy at a
size that maximises convexity. That is not an edge: it is a lottery priced by the firm.

---

# PART 9 — Technical defects and research risks

**Ratings:**
* CRITICAL: invalidates important results;
* HIGH: materially weakens confidence;
* MEDIUM: requires remediation;
* LOW: improvement opportunity.

"Fixed" is stated only with evidence.

| # | Issue | Rating | Evidence | Status |
|---|---|---|---|---|
| D1 | **The claimed 10R payout-structure result has no artefact** and cannot be reproduced or audited | **CRITICAL** (for any decision based on it) | §6.1 search: 0 hits | Open: needs the owner's source |
| D2 | **AMEV-1 frozen classifier C4 invalid** (implausible 391k ETH gross); native ETH / WETH-unwrap flows invisible to a log-only classifier | **CRITICAL** for AMEV P&L (contained: no P&L claimed) | Registry AMEV-1-JUNE-D | Open: classifier v2 proposed, not approved |
| D3 | **VAL 2022–2023 already evaluated on the LSE tape** for 24 two-model / N1 / V2 hypotheses, plus the L1 / P1 / P2 benchmarks that used DEV+VAL trades (2026-11-08). "VAL protected" holds only for **CME** VAL (never bought, $2.56 quote) and for families never run on LSE VAL | **HIGH** | `main_results.json`, `n1_results.json`, `v2_results.json` VAL blocks (9 + 9 + 6); Appendix B | Already recorded for Model A/B in `conditional/READINESS_REPORT.md` l.228 and `C2_RESULTS.md` l.19; not reflected in the general "VAL protected" wording |
| D4 | **The 2024–2026 holdout is physically on disk**: `raw/NQ_1m_2022_2026.parquet` (2022-01-01 → 2026-11-07) and the derived `market.pkl` / `bias.npy` built from both exports. Protection is procedural (guards, the `holdout.py` sentinel; `results/HOLDOUT_OPENED.json` does not exist anywhere on disk [V], consistent with never opened) | **HIGH** | `EXTERNAL_DATA_INVENTORY.csv`; `FINAL_RESEARCH_VERDICT.md` "Reproduce" | No evidence of access. Not physically isolated |
| D5 | **DEV 2017–2021 is exhausted**: more than 60 outcome studies re-used the same ≈ 1,150 DEV sessions (CME DEV grid 1,163; TPI segment B 1,143) | **HIGH** | Registry | Any new DEV "positive" should be presumed false until independently confirmed |
| D6 | **Programme-wide multiplicity**: 74 completed outcome rows. Family Holm corrections do not control the programme error rate. α_prog = 0.05/75 = 6.7 × 10⁻⁴ (introduced only at TPI Stage II) | **HIGH** | Registry count | Only MMF, AP-H23 and AP-H04 clear it; none is a trading rule |
| D7 | **No bid/ask history; costs are fixed ticks** (PROVISIONAL) | **HIGH** for any positive claim; LOW for the negative conclusions | `EXECUTION_VALIDATION.md` | Open |
| D8 | **Raw data (2.96 GB, ≈ $34 of purchases) lives only in an ephemeral container directory**, outside git, with no backup evidenced | **HIGH** (operational) | `/home/user/aurum_data`; environment is a reclaimable container | Open. Hashes allow verification, not recovery |
| D9 | **Platform and lab disconnected**: P-02 "one code path" and the platform's lineage guarantees do not cover any NQ result; no live path (`signals`, `learning`, `ai_gateway` are stubs) | **HIGH** for capital acquisition | §2.5 | Open |
| D10 | Prop-firm rules unverified; CFD (FTMO) prices never used | **HIGH** for Part 8 conclusions | §8.1 | Open |
| D11 | Order-flow coverage ≈ 3.9% of events (105 / 2,692); E1 MDE 0.30–0.71R | **MEDIUM** (underpowered family) | TPI-FRAMEWORK, E1-IE | Open |
| D12 | Full-sample tercile strata (R1 Stage 0, TPI I.5 stratification, TPI II standardisation / propensity) must be labelled RETROSPECTIVE before reuse | **MEDIUM** (feature leakage if reused as state) | SUI-1 checklist B6 | Open; SUI-1 forbids import |
| D13 | Three regime notions; two value-area definitions | **MEDIUM** | §2.5; ADR-MBIL-001 | Proposed, not implemented |
| D14 | Small-n conclusions: SDZ n = 7–10; EX1 H4 driven by n = 29 (2020); AV2-SD VAL n = 88; B-F VAL n = 30 | **MEDIUM** | Registry | Reported as power-limited |
| D15 | Roll and integrity in 2010–16: gate failed 3/11, then amended; 107 buffer-forced sessions; the 2014-12-31 gap unexplained | **MEDIUM** | `research/joint/` | Amendment accepted by the owner; residual risk disclosed |
| D16 | LSE vs CME tape divergence (69% of prints; > 1 tick on 9.5% of minutes) | **MEDIUM** | E1-D0/P0 | Mitigated for E1 / EX1 / ONZ / C2 by CME rebuild; C2 R0: 99.5% same sign |
| D17 | Regime instability: the vol unit U rose from 6.9 pts (2017) to 30.2 (2020); 2024–26 untested | **MEDIUM** | `ONZ_PREREG.md` l.46 | Inherent |
| D18 | Edge decay of published anomalies (pre-FOMC: published 49 bp, independent test −8.4 bp) | **MEDIUM** (informative) | H-FOMC-IND | — |
| D19 | Researcher degrees of freedom: successive families chosen after earlier failures on the same data (a garden of forking paths), partly offset by preregistration | **MEDIUM** | Commit order | Inherent |
| D20 | Write-once outputs and append-only registry are **by convention**, not enforced by the filesystem or a database | **MEDIUM** | Files in git | Git history is the immutability record |
| D21 | Look-ahead: guarded by causal / prefix-truncation tests (TPI 0/12,495 mismatches), MR1 leakage audit PASS, `ts_event` = bar open verified. The two-model bias grid and pickles were built over all bars and are causal by spec, but not independently re-audited here | **LOW–MEDIUM** | Tests, audits | Mostly addressed |
| D22 | Past implementation defects (§1.5): all caught before results, by protocol | **LOW** (the process works) | Commits | **Fixed (evidence: commits and preserved failed logs)** |
| D23 | Stale README status; Milestones 1–40 have no git history | **LOW** | README l.3–7; root commit | Open |
| D24 | Databento credit balance unverifiable via the API (portal only) | **LOW** | `E1_READINESS_REPORT.md` §5 | Open |
| D25 | Personal identifiers leaked into a local AMEV log | **LOW** | This session | **Fixed** (redacted, and the unpushed commit amended before push) |
| D26 | Survivorship bias | **LOW** (single continuous futures instrument; not applicable in the usual sense) | — | — |
| D27 | Platform test suite (10,874 tests) not re-run in this audit | **LOW** (unknown current pass state) | — | [U] |

---

# PART 10 — Experiment and artefact inventory

## 10.1 Files (generated read-only; full lists with SHA-256 in the CSVs)

**`ARTEFACT_INVENTORY.csv`**: 3,595 tracked files under `research/`, `docs/` and the top-level `*.md`.

| Category | Count |
|---|---|
| Outputs / data (JSON, JSONL, CSV, parquet, npz) | 2,823 |
| Documents | 381 |
| Code | 174 |
| Logs | 89 |
| Other | 44 |
| Tests | 31 |
| Freeze records | 21 |
| Approval files | 14 |
| Figures | 13 |
| SQL queries | 5 |

By area: market_intelligence 1,720 · two_model 1,217 · docs 154 · tpi 78 · conditional 70 · amev 53 ·
event_fomc 51 · joint 36 · crossindex 30 · forecasting 29 · volatility_edge 25 · academic 18 · mbil 12.

**`EXTERNAL_DATA_INVENTORY.csv`**: 998 files, 2.96 GB, in `/home/user/aurum_data`. 38 are flagged by name as 2022+:

| Flagged files | Count |
|---|---|
| mbp-1 windows | 10 |
| Derived `trades_cache` files | 10 |
| LSE tick sessions, each with a JSON sidecar | 8 + 8 |
| The 2022–2026 LSE 1m file and its sidecar | 2 |

**Freeze records (21)**:
* `amev/FREEZE_RECORD_AMEV1_{DESIGN,REV1,JUNE}.json`
* `crossindex/FREEZE_RECORD_XI{,_STAGE1,_STAGE1_v1,_STAGE1_v2}.json`
* `event_fomc/FREEZE_RECORD_FOMC{,_v1.0}.json`
* `joint/FREEZE_RECORD.json`, `joint/frozen/FREEZE_RECORD_c9786c6.json`
* `mbil/FREEZE_RECORD_{MBIL1,MBIL1_v1_1,MBIL1_COHERENCE_REVIEW,SUI1_PREREG}.json`
* `tpi/FREEZE_RECORD_R1_STAGE0.json`
* `tpi/framework/FREEZE_RECORD_TPI_STAGE_I.json`
* `tpi/stage1_5/FREEZE_RECORD_TPI_STAGE_I5.json`
* `tpi/stage2_design/FREEZE_RECORD_TPI_STAGE_II_DESIGN.json`
* `volatility_edge/stage0/FREEZE_RECORD_STAGE0{,_v1.0}.json`

Earlier studies prove their preregistration by **commit order** instead of a JSON freeze record (for example "FREEZE …
before outcomes" commits `326f254`, `3e78ce5`, `9961f71`, `c9786c6`).

**Approval files (14)**:
* `amev/bq/APPROVED_CAPS_JUNE{,_Q3Q4}.json`
* `conditional/APPROVAL_{C1,C2,S1TAIL}.json`
* `crossindex/APPROVAL_XI_STAGE1{,_V2}.json`
* `event_fomc/APPROVAL_FOMC_RUN.json`
* `joint/APPROVAL_JOINT_PURCHASE.json`
* `two_model/e1/APPROVAL_USED_{pilot,dev_bars,stage1}.json`
* `two_model/mech/APPROVAL_USED_f1f2_stage_a.json`
* `volatility_edge/stage0/APPROVAL_STAGE0_PURCHASE.json`

**Ledgers:**
* `two_model/EXPERIMENT_REGISTRY.csv` (117 rows; Appendix A);
* `conditional/conditions_ledger.csv` (307 rows);
* `mbil/FINDINGS_MAP.csv`;
* `market_intelligence/knowledge_base/*.json` (9 entries).

**Absent artefact types:**
* Pine Script: none.
* Research database tables: none. The lab is file-based. Platform schemas (`edge`, `discovery`, `paper`, …) exist per
  README but hold no research rows [I].
* Sharpe / profit-factor outputs: only ONZ reports PF.

## 10.2 Missing or non-reproducible items

| Item | Problem |
|---|---|
| The 10R study (§6.1) | Absent |
| Milestones 1–40 development history | Absent (single import commit) |
| The trader interview | Supplied by the owner and audited (`ORIGINAL_INTERVIEW_RECONSTRUCTION_AUDIT.md`), but the raw transcript is not a committed artefact [I] |
| All raw data | Ephemeral container; re-purchase ≈ $34 (Databento); LSE re-downloadable free but vendor revisions are possible |
| AMEV BigQuery extracts | Live public views drift; re-execution gives different bytes. Raw hashes recorded |
| Prop simulations | Depend on unverified rule templates |
| Platform test pass state | Not re-run here |

---

# PART 11 — Financial and performance reality

| Category | What exists | Amount |
|---|---|---|
| **A. Backtested profits** | None positive. Best trading-rule DEV estimate −0.003R (A3); every two-model / V2 / N1 variant negative in DEV; ONZ P1 −1.97 pts/trade, PF 0.90 | **≤ 0** |
| **B. Paper-trading profits** | `paper` module built; **no paper campaign ever run** | **None (0 trades)** |
| **C. Simulated funded-account outcomes** | P1 / P2 lifecycle simulations under generic, unverified rules | E[cash] per attempt $0–$113 (Model A), below the zero-edge $197; not money |
| **D. Live trading profits** | No broker, no account, no order ever sent | **None** |
| **E. Withdrawals** | None | **$0** |

## Expenditure on record [V]

| Item | Date | Amount | Basis | Evidence |
|---|---|---|---|---|
| LSE Data 3.0 (NQ, ES, tick) | 2026-11-08 onward | $0 | Free plan | `FINAL_RESEARCH_VERDICT.md` l.3 |
| Databento E1 pilot, mbp-1 (119 windows) | 2026-11-08 | ≤ $2.69 (re-quote $2.6857; cap $2.70) | Quoted | `e1/E1_PILOT_REPORT.md` l.3, 50 |
| Databento NQ.c.0 ohlcv-1m DEV bars | 2026-11-08 | $5.99 | Quoted | `e1/E1_CME_DEVELOPMENT_REBUILD.md` l.18 |
| Databento E1 Stage 1, mbp-1 (478 windows) | 2026-11-09 | $10.3104 official (worst case ≤ $10.42; cap $10.50) | Official quote | `e1/E1_STAGE1_RESULTS.md` l.22 |
| Databento F1/F2 Stage A, mbp-1 (20 sessions) | 2026-11-09 | $5.90 | Per-file quotes | `aurum_data/databento/f1f2_stageA/fetch_log.jsonl` |
| Databento NQ.FUT 2010–2016 ohlcv-1m + 1h samples | 2026-11-12 | $9.0704 (cap $9.25) | Quoted | `research/joint/fetch_log.json` |
| Databento OPRA QQQ cbbo-1m (Stage 0) | 2026-11-12 | $0.0229 (cap $0.10) | Quoted | `volatility_edge/stage0/STAGE0_SPEC.md` l.177 |
| Google BigQuery (AMEV) | 2026-11-19 | £0 | Sandbox; 66.8 GB billed bytes inside the free tier | `research/amev/bq/exec_june*.json` |
| **Databento total** | | **≈ $33.98** (worst case ≤ $34.09) | | |

**Notes on payment:**
* The Databento usage was charged against **promotional credit** ($125 per team, expiring 6 months after issue) with an
  owner-confirmed monthly limit. That limit "prevents out-of-pocket charges" [R `E1_READINESS_REPORT.md` §5;
  `mr2/MR2_PREREG.md` l.41; joint and VE approval records].
* **Out-of-pocket cash is therefore $0 by design.** The portal Billing page is authoritative and was never read via
  the API [U].

**Costs not recorded in the repository [U]:**
* infrastructure (cloud sessions or subscriptions);
* software licences;
* LLM / API usage (the academic pilot records $0 of paid model calls);
* prop-firm fees (none paid per the records);
* capital deployed ($0).

**Outstanding financial bottlenecks:**
* There is no strategy whose expected withdrawal exceeds fees.
* Order-book purchases large enough for decisive order-flow tests ($49.98–$104.76) were deliberately not made, because
  power analyses showed only large effects were detectable.

---

# PART 12 — What is stopping us? (ranked)

Each barrier gives its evidence, financial consequence, the probability that it is genuine (P), the resolution, and
how resolution would be verified. P is the auditor's judgement [I].

| # | Barrier | Type | P |
|---|---|---|---|
| 1 | No genuine trading edge in the families tested | Lack of edge | 0.95 |
| 2 | Effect sizes below costs | Edge plus execution | 0.85 |
| 3 | The data needed for the trader's central mechanisms is missing or post-dates the holdout start | Inadequate data | 0.70 |
| 4 | The funding objective is mis-specified as "pass evaluations" rather than "positive expected net withdrawal" | Risk management / objective | 0.80 |
| 5 | Exhausted and partly spent validation data | Overfitting risk | 0.75 |
| 6 | Unverified firm rules, and the wrong instrument for FTMO | Operational | 0.70 |
| 7 | Unverified headline claims (10R study; the trader's 4/10 and 40–50% ROI) | Research process | 0.60 |
| 8 | Effort going to infrastructure and new domains instead of a funded-account-shaped hypothesis | Operational inefficiency | 0.65 |
| 9 | No forward (paper) evidence and no live path | Execution / software | 0.50 (binding only after barrier 1 is solved) |
| 10 | Fragile data custody | Operational | 0.30 as a profit bottleneck; high as an asset risk |

**1. No genuine trading edge.**
* *Evidence:*
  * 74 completed studies; 0 tradable survivors.
  * Random entries hit +1R first 49.95% of the time (theory 50%); gross −0.0005R.
  * Zero-cost best +0.025R.
  * The independent FOMC test was negative.
* *Consequence:* any account purchase has negative expectation.
* *Resolution:* find a hypothesis with an *economic* mechanism not already refuted, and test it once on independent data.
* *Verification:* passing preregistered DEV → VAL (CME) → holdout gates and beating the zero-edge benchmark.

**2. Effect sizes below costs.**
* *Evidence:*
  * H-XI-1 upper bound 1.53 bp vs 3 bp cost.
  * AP-H16a gross 0.74 vs 0.725 pts.
  * C2-b stress −0.08.
  * E-ECON-0 upper bound 0.0067 vs 0.104.
  * MNQ costs ≈ 2× NQ in R.
* *Consequence:* small intraday effects cannot fund fees.
* *Resolution:* target holding periods where gross effects are larger than round-trip costs (overnight, multi-day), or
  structures with fewer trades.
* *Verification:* a cost-stress test in which the net upper and lower bounds clear zero.

**3. Missing data for the central mechanisms.**
* *Evidence:*
  * no point-in-time options open interest;
  * CME L3 only from 2026-02;
  * order-flow coverage 3.9%.
* *Consequence:* the trader's actual method is untestable.
* *Resolution:* the owner decides between buying OPRA `statistics` (open interest from 2013) and lifting the
  options-purchase bar, or dropping those mechanisms.
* *Verification:* a data audit showing point-in-time availability before any test.

**4. Mis-specified funding objective.**
* *Evidence:*
  * zero-edge pass rates of 12–30% (P2);
  * §6.3 convexity;
  * random entries beat Model A on E[cash] in every P1 cell.
* *Consequence:* buying evaluations without an edge is a lottery with negative expectation.
* *Resolution:* make **E[net withdrawal − fees] > 0 with verified rules** the primary endpoint.
* *Verification:* the RP-1 / RP-2 benchmark (Part 13).

**5. Exhausted validation data.**
* *Evidence:*
  * more than 60 studies on DEV 2017–21;
  * LSE VAL 2022–23 already evaluated (24 hypotheses);
  * 2010–16 partly used;
  * holdout on disk.
* *Consequence:* any new "positive" in DEV is unreliable.
* *Resolution:*
  * restrict confirmation to never-viewed data (CME VAL 2022–23, $2.56; the holdout once);
  * add new instruments (ES, RTY, GC, CL) as independent replications;
  * physically isolate the holdout.
* *Verification:* access logs and sentinels; the registry shows one use per sample.

**6. Unverified firm rules; wrong instrument for FTMO.**
* *Evidence:*
  * firm domains blocked;
  * blogs contradict each other;
  * FTMO = CFD, never tested;
  * QT INSTANT never documented.
* *Consequence:* any pass-probability figure is conditional on guesses.
* *Resolution:* allowlist the official domains or have the owner supply the rule pages and fees, dated.
* *Verification:* rule files with source and retrieval date committed before simulation.

**7. Unverified headline claims.**
* *Evidence:* §6.1 (no 10R artefact); P2 (pass rate ≈ coin flip).
* *Consequence:* decisions risk resting on non-reproducible memories.
* *Resolution:* supply the source; otherwise retire the claim.
* *Verification:* a reproduced number with an artefact path.

**8. Effort spent on infrastructure and new domains.**
* *Evidence:*
  * 22 "intelligence" engine milestones (M41–M62) and the MBIL / SUI-1 / MTI architecture;
  * the AMEV pivot;
  * TPI built a 173,910-row catalogue that cannot be matched.
* *Consequence:* time and attention go to work that cannot produce a withdrawal.
* *Resolution:* freeze new infrastructure unless it is required by a specific preregistered test.
* *Verification:* every new build references the test it unblocks.

**9. No forward evidence and no live path.**
* *Evidence:* the `signals` stub; B-12 and B-14 open; 0 paper trades.
* *Consequence:* even a real edge would have no execution route.
* *Resolution:* only after barrier 1, run a three-month `paper` campaign with the frozen rule.
* *Verification:* paper fills reconcile with the backtest within the cost model.

**10. Fragile data custody.**
* *Evidence:* 2.96 GB held only in an ephemeral container.
* *Consequence:* about $34 of data and the reproducibility of results are at risk.
* *Resolution:* the owner chooses durable storage (outside git).
* *Verification:* restore and hash-match against the freeze records.

**Diagnosis by the brief's categories:**

| Category | Assessment |
|---|---|
| Lack of a genuine edge | **Primary** |
| Insufficient research | No: research is extensive and adequately powered for medium effects |
| Poor execution | Untested; not the cause |
| Poor risk management | Secondary, in the objective's framing |
| Inadequate data | Material for the options and order-flow mechanisms only |
| Overfitting | Controlled by preregistration, but the DEV sample is exhausted |
| Insufficient capital | Not a bottleneck: ≈ $34 spent; evaluations are cheap relative to the absence of an edge |
| Software defects | Minor and caught |
| Operational inefficiency | Real (barrier 8) |

---

# PART 13 — Recommended research programme (proposal only; each step needs separate owner approval)

**Design principle.**
* Under a martingale, no choice of TP, SL, time exit or risk percentage creates expectancy (optional stopping; §6.3).
* Exit and sizing grids are therefore **never searched for profit on historical data**. That would be p-hacking on an
  exhausted DEV sample.
* They are used to (i) compute the funded-account *benchmark* a strategy must beat, and (ii) fix one structure per
  hypothesis *a priori*.
* Endpoints are ordered by the brief's priorities: payout probability, speed, capex, avoiding termination, reliability.

| Step | Hypothesis / question | Method (preregistered) | Data, cost | Accept | Reject |
|---|---|---|---|---|---|
| **RP-0** Evidence recovery | (a) The 10R study exists and is reproducible. (b) The firm rules are knowable | (a) The owner supplies its source; re-run its frozen definition on DEV only. (b) Official FTMO and QT INSTANT rule and fee pages, dated, committed as rule files (allowlist the official domains or the owner uploads them) | $0 | Rule files with source and date; the 10R numbers reproduced from an artefact | No source → the 10R claim is retired; unverifiable rules → no firm-specific simulation |
| **RP-1** Zero-edge funded-account benchmark | Under each verified rule set, what P(pass), P(first payout), time to payout, P(termination) and E[net withdrawal − fees] does a **zero-edge** trader get? | Grid: risk {0.25, 0.5, 1.0}% of balance (§6.3 shows the shape) × target {1, 2, 3, 5, 10}R × stop {1R fixed, 1R = 0.5·u30 vol-scaled} × time exit {60 min, session end, none} × sessions {Asia 18:00–02:00 ET, London 02:00–09:30, NY RTH 09:30–16:00} × costs {zero, base 0.725 pts, stress 1.30 pts, MNQ} × instrument {NQ/MNQ futures; CFD only if CFD price and spread data is obtained}. Two engines: (i) synthetic martingale with the session's empirical volatility; (ii) random entries on **DEV CME NQ.c.0 only** (outcome use of DEV is already exhausted; this is a null, not a search) | $0 (held data) | Synthetic engine reproduces gambler's-ruin probabilities within Monte Carlo error; DEV random-entry results agree with the synthetic ones within the CI | Disagreement → simulator defect; stop and report |
| **RP-2** Fee hurdle | What minimum per-trade edge (in R) makes E[net withdrawal] > 0 for each rule × risk × structure, and is that effect size detectable on the data still unused? | Invert RP-1 with planted drift; power on the remaining confirmatory samples (CME VAL 2022–23 ≈ 500 sessions; holdout ≈ 715 sessions) | $0 | A cell where the required edge is ≤ the MDE of the confirmatory sample → it defines the target effect size | If every cell needs an edge > MDE → stop funded-account research until a larger independent sample exists |
| **RP-3a** Overnight drift (strongest unexplained DEV effect apart from FOMC) | NQ overnight return > 0 net of costs (AP-H15a DEV night +8.66 bp [+4.75, +12.56]) | One frozen rule: buy at 16:00 ET close, exit 09:30 open; fixed risk 0.25% / 0.5% / 1% chosen **a priori** by the RP-1 / RP-2 termination constraint. Controls: buy-and-hold and day returns. Confirm once on 2010–16 overnight (not yet used for this hypothesis; check the registry) then CME VAL | $0 (2010–16 held); CME VAL $2.56 (approval) | Net > 0, Holm and programme-α adjusted, positive in ≥ 60% of years, **and** clears the RP-2 hurdle under a verified swing-allowed rule set | Fails any of these. Note: this is likely the equity premium (beta). Gap risk p99 2.75% limits size to 1–2 MNQ under a $2,000 max loss [R news design §6] |
| **RP-3b** Volatility-scaled abstention / sizing with MMF | Using MMF forecasts to size or skip a fixed zero-edge structure raises P(payout) or lowers P(termination) versus the RP-1 benchmark (not mean R) | U-MMF U1/U2 design ([V] `forecasting/utility/UTILITY_DESIGN.md`), endpoint changed to the funded-account metrics; power stated before running | $0 | P(termination) reduced with CI excluding 0 **and** E[net] > 0 | Power ≤ 12% was already found for the R endpoint; if the funded-account endpoint is also underpowered → do not run |
| **RP-3c** Cross-asset replication | Any rule passing RP-3a/b replicates on ES, RTY, GC, CL (independent assets) | Daily / hourly bars | ≈ $0.26 daily / $4.51 hourly (quotes; approval) | Same sign and ≥ 50% of the magnitude on ≥ 3 of 4 assets | Otherwise NQ-specific; do not fund |
| **RP-4** One-shot confirmation | The surviving rule's net expectancy and funded-account E[net] | CME VAL 2022–23 once; then the 2024–26 holdout once (owner policy) | $2.56 + $0 | Pre-stated gates | Any failure ends the line; no re-specification |
| **RP-5** Forward paper (no money) | Live-like fills match the backtest | `aurum_core.paper` for ≥ 3 months with the frozen rule, against the prop firm's actual instrument feed | $0 | Fills within the cost model; P&L within the backtest CI | Cost gap > 50% of the edge → stop |
| **RP-6** First evaluation purchase | Only if RP-1…RP-5 pass | The single cell with the highest E[net withdrawal − fees] under verified rules | One evaluation fee (owner approval) | — | — |

**Explicitly not recommended:**
* new intraday price-pattern families on DEV 2017–21 (FVG, BOS/MSS, sweeps, zones): their mechanism class is refuted (L1);
* further order-flow purchases below decisive power;
* AMEV;
* new platform engines.

---

# PART 14 — Final executive diagnosis

1. **What is AURUM currently capable of doing?**
   * It can run preregistered, outcome-blind, leakage-audited quantitative studies on NQ (and on ES, QQQ options and
     Ethereum data) with frozen code, data hashes and an append-only registry.
   * Its platform can simulate signal → risk → paper-order flows for XAU/USD.
   * It **cannot** publish live signals, connect to a broker or trade.
2. **What has it demonstrably achieved?**
   * A rigorous negative map: 74 completed outcome studies; every tested NQ intraday family closed with evidence.
   * Two validated *forecasting* results: volatility magnitude, MMF and AP-H23.
   * Reproducible research infrastructure.
   * ≈ $34 total data usage, against credit.
   * No trading profit, no paper profit, no withdrawal.
3. **Does it possess a statistically validated trading edge?** **No.**
4. **Is that edge executable in live markets?** There is no edge to execute. The execution model is adequate only for
   the negative conclusions.
5. **Can it realistically pass funded-account evaluations?**
   * Only by chance. A zero-edge strategy passes 12–30% of generic evaluations, and Aurum's strategies did *worse* than
     random entries (P1).
   * Expected net withdrawal after fees is negative.
   * No firm's rules are verified. FTMO (CFD) was never tested; QT INSTANT is undocumented.
6. **What is the single biggest bottleneck?** **The absence of a genuine signal.** Intraday NQ price paths behave like a
   martingale at the resolution and costs tested. It is not software, data plumbing or capital.
7. **What should we stop doing immediately?**
   * Building new infrastructure or domains: intelligence engines, MBIL / MTI, AMEV.
   * Re-testing intraday pattern families on the exhausted 2017–21 sample.
   * Treating evaluation pass rates as evidence of edge.
   * Relying on unverified claims (10R, 4/10 passes, 40–50% ROI).
8. **What should we build next?**
   * Nothing large. Only:
     * the RP-1 zero-edge funded-account benchmark, driven by verified rule files;
     * durable storage for the held data.
   * Both are small and each removes a named bottleneck (barriers 4, 6, 10).
9. **What should we test next?**
   * RP-0: recover the 10R source; verify the FTMO and QT INSTANT rules.
   * RP-1 / RP-2: zero-edge benchmark and fee hurdle.
   * Then **at most one** economically motivated, longer-horizon hypothesis (RP-3a overnight drift, or RP-3b MMF
     abstention against funded-account endpoints), confirmed once on never-viewed CME data.
10. **What is the shortest evidence-based route to a first repeatable withdrawal?**
    1. RP-0, then RP-1 / RP-2. This establishes, at $0, whether any verified rule set offers positive expected net
       withdrawal for an achievable edge size.
    2. If none does, the honest answer is that funded accounts are not currently a route to capital for Aurum.
    3. If one does, run a single preregistered hypothesis that clears that hurdle (RP-3 → RP-4).
    4. Then three months of paper trading (RP-5), before buying one evaluation (RP-6).

    There is no shorter defensible route. Buying evaluations now is a negative-expectation lottery.

**Honest assessment.** Aurum's research discipline is strong, and its negative results are trustworthy. Its stated
objective — withdrawals from funded accounts — is not supported by any evidence it has produced. The next step is not
more engineering. It is two cheap verification steps (rules, and the 10R claim) and a decision on whether any
economically motivated, longer-horizon hypothesis is worth spending the remaining clean data on.
