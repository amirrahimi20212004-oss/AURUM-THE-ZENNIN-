# SUI-1 D2: Execution Specification (operational details only; frozen before any data is loaded)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Authority | Owner message "GMI-1 — D2 HISTORICAL EVALUATION AUTHORIZATION" |
| Governs | The single D2 run of the frozen SUI-1 v1.2 implementation (engine, state, transitions, bars30, sessions, availability, retro: D1 code record `FREEZE_RECORD_GMI1_D1_CODE.json`, unchanged) |
| Changes to definitions / thresholds / metrics | **None.** This document fixes operational details that the v1.1 preregistration left unspecified (truncation sample, bootstrap computation, M8 sampling, outputs). It is frozen before any data is loaded |

## 1. Data and sessions

| Item | Specification |
|---|---|
| Loader | Frozen `build_catalogue.load_nq()` (`308cbddf…`, via the frozen `guard` and `jdata`). It returns segment A (2010-06 → 2016-12, calendar front, NQ.FUT) and segment B (2017-04 → 2021-12, NQ.c.0) |
| Data files | SHA-256 verified before loading: `NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst` = `1aa81ebb…3390d8`; `NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst` = `ee2435ea…cfcf8c3`. The common guard and `assert_before_2022` are applied to every timestamp |
| Sessions | Frozen `build_sessions` per segment, plus `date` = trading day. Instrument `NQ`; segment labels `A_2010_2016`, `B_2017_2021` |
| **Count verification (STOP on any mismatch)** | (i) total sessions = 1,684 / 1,228; (ii) frozen-rule included (≥ 380 RTH bars, single contract) = 1,591 / 1,163; (iii) **evaluation set** = included **and** with a baseline (≥ 20 prior included sessions) = **1,571 / 1,143**; (iv) session-by-session equality of the evaluation set with the rows of `research/tpi/framework/session_audit.csv` whose `excluded` is empty |
| Engine | `engine.run(sessions, instrument="NQ", segment=label)`, unchanged, one call per segment |

## 2. Metric computation (prereg v1.1 §3 M1–M10, A4 F1–F6)

* **Evaluation set.** Metrics count only records whose session is in the evaluation set. Records of other sessions
  are stored, never counted (ADR G10).
* **Candidate attribution.** A candidate belongs to the session of its t₁. Terminal status comes from its version-1
  record.

**Metric definitions:**

| ID | Metric |
|---|---|
| M1 | Counts by status: per type, segment, year, `vol_stratum`; per 100 evaluation sessions |
| M2 | Confirmation rate = CONFIRMED ÷ (CONFIRMED + FAILED_REVERTED + FAILED_OTHER); CENSORED excluded |
| M3 | FAILED_REVERTED per 100 evaluation sessions |
| M4 | Mean confirmed-value changes per evaluation session per dimension (b = 1..12 within the session); raw changes likewise. **F3 = M4 (confirmed), diagnostic only** |
| M5 | Confirmation latency t₂ − t₁ |
| M6 | t₁ − t₀ for confirmed candidates with t₀ defined (RETROSPECTIVE). The NA share is reported |
| M7 | Distribution of t₁ by bar; LOW_QUALITY and INVALID_BAR shares of evaluation-set evaluations |
| M8 | See §3 |
| M9 | Signal dispositions per type |
| M10 | REVERTED_AFTER_CONFIRMATION count, share of CONFIRMED, delay |

**`vol_stratum`.**
* u30 from the frozen `vol_units` (prior 20 included sessions).
* Stratum = u30 ÷ median u30 of the previous 250 included sessions that have u30.
* Cuts: < 0.80 low, 0.80–1.25 normal, > 1.25 high; `insufficient` with fewer than 250.

**Bootstrap.**
* Unit: evaluation **sessions**, resampled with replacement within each segment (session blocks).
* B = 10,000; seed `SeedSequence(20261119)` child 11; percentile 95% intervals.
* Applied to M2, M3, M4 (both dimensions, confirmed), mean M5 and the M6 share ≤ 2 bars.
* Applied per cell (type × segment).

**A4 F-criteria:**

| ID | Computation |
|---|---|
| F1 | 200 evaluation-set sessions (100 per segment; seeded draw, child 12), truncated at **all 13 evaluations** (2,600 truncations). For each: rerun the engine on the segment's sessions up to the truncated session, with minutes after the cut set to NaN and `upto` = (session, b). The canonical records must equal the full run's records with `available_time` ≤ T (multiset of canonical JSON), and the truncated run must emit nothing later than T. Any difference = mismatch. 0 required |
| F2 | CONFIRMED in the evaluation set ≥ 100 per cell |
| F3 | Diagnostic (M4) |
| F4 | Per sufficient cell: median(t₁ − t₀) ≤ 2 **and** share ≤ 2 ≥ 0.50, over confirmed candidates with t₀ defined |
| F5 | An independent second pipeline (fresh `load_nq`, `build_sessions`, engine). Per-segment content hashes (`RecordStore`) must be identical |
| F6 | (i) AST allow-list violations 0; (ii) mutation: retro t₀ rows + injected t₀ + injected "outcomes" in side stores, engine rerun, content hash identical (both segments); (iii) side-store rows visible `as_of` the last record time: 0; (iv) F1 passed |

**Verdict.** The A4 table, first matching row: NOT_FEASIBLE / INSUFFICIENT_EVIDENCE / PARTIAL / FEASIBLE.

## 3. M8 agreement diagnostic (UNVALIDATED adaptation)

* **Sample.** 2,000 evaluation-set evaluations per segment (seeded, child 13).
* **SUI-1 label.** The ADR v1.1 §2 projection onto the governed 10-regime taxonomy, from confirmed values and
  stability. Mapping:

| SUI-1 state | Governed label |
|---|---|
| any dimension transitioning | `transition` |
| any insufficient | `uncertain` |
| directional_up / directional_down, vol_change ≠ expanding | `bull_trend` / `bear_trend` |
| directional_up / directional_down, vol_change = expanding | `bull_expansion` / `bear_expansion` |
| balanced + contracting | `compression` |
| balanced + neutral / expanding | `balanced_range` |
| intermediate | `uncertain` |

* **Governed raw label.** The governed feature functions (`true_range`, `average_true_range` period 14, `rolling_range`
  lookback 20, `ema_close` period 50, **governed burn-in 12**) and `regime._classify_raw`. They are applied to the
  chain-local 30-min bars up to the evaluation (from the state records' bar fields), read-only.
* **Insufficient data.** If fewer than 600 chain bars, or any bar in the window is invalid, the governed label is
  `uncertain` (reason recorded).
* **Reporting.** Cross-tab and simple agreement share only. Never used to change anything.
* **Not computed.** `analytics.regime` (DB-backed lifecycle) and `mr1.conditions` (session timescale). Their
  comparison is outside prereg M8.

## 4. Outputs and isolation

| Item | Specification |
|---|---|
| Small outputs | `research/mbil/sui1/out_d2/` (write-once): summary JSON, metrics JSON, session-count verification, exclusions, hashes, execution metadata |
| Large outputs | `/home/user/aurum_data/mbil/sui1_d2/` (write-once, outside git): full record JSONL per segment, retro rows. SHA-256 recorded in the summary |
| D2 isolation hook | Python-level opens under `/home/user/aurum_data` are allowed only for the two pinned data files and the D2 output directory. Every other path is refused and recorded |
| Runs | **One.** A STOP (count mismatch, hash mismatch, isolation violation) produces a write-once STOP record and no metrics |

## 5. Governance disclosure (carried into the report)

The D1 synthetic validation was **not entirely blind**. The SYN-4 v1.2 expectation was derived after the v1.1 observed
value (0.734) was known: independent code and seed, but known outcome (v1.2 report §3).
