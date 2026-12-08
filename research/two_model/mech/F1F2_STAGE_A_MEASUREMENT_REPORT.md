# F1/F2 Stage A Measurement Report (2026-11-09)

## Decision: **PASS** — measurement is feasible

Every frozen Stage A criterion (spec §13) is met.

Stage A was run as a **measurement and feasibility pilot only**:
* No F1-P slope or partial correlation, F2a mean, F2b slope, cross-fitted forecast, negative control on a primary
  statistic, or trading P&L was computed.
* The locked module `f1f2_final.py` was not imported; there is no `FINAL_UNLOCK.json`.
* `stage_a.py` asserts that its output contains no efficacy or P&L keys.
* No hypothesis, feature definition, horizon or decision rule was changed.

## 0. Preconditions and spend

| Owner requirement | Status |
|---|---|
| 1. Spec + executable code frozen, committed, reproducible | Freeze commit `74d4f35` (pushed) before any download. The spec has a §13 freeze addendum |
| 2. Synthetic tests | **22 / 22 pass** (`test_f1f2.py`); see §1 below. EX1 tests still pass (18 / 18) |
| 3. Stage A cannot compute efficacy statistics or P&L | Enforced in three ways: the PermissionError lock in `f1f2_final.py` for market data; AST tests (no import of `f1f2_final`; no call to the slope, mean, cross-fit or execute functions); an output-key assertion |
| 4. Frozen hypotheses / definitions preserved | Unchanged since `74d4f35`. The issues found below are reported, not acted on |
| 5. Exact 20-session re-quote ≤ $6.20 | **$5.90** at 04:34 UTC (3.52 GB, 43,993,522 records). Manifest SHA-256 `2ab461fb…a2a2` unchanged |
| 6. Credit and monthly limit | Confirmed by the owner from the portal (not readable through the API). Recorded in `APPROVAL_USED_f1f2_stage_a.json` |

**Download:**
* Only the 20 manifest sessions were downloaded, all DEV 2017–2021.
* There were **0 interruptions**.
* **Worst-case spend: $5.8999 ≤ $6.20.**
* The approval file has been retired (renamed), so the fetch gate is locked again.
* Cumulative Aurum worst case is about $25.00 (E1 ≤ $19.10 + F1/F2 Stage A $5.90).
* No 2022–2023 or 2024–2026 data was requested or opened.

## 1. Synthetic test coverage (requirement 2)

| Area | Tests |
|---|---|
| Order-book reconstruction | Only F_LAST records form states; locked, crossed, undefined and zero-size books are invalid; the book is invalid while an invalid state prevails |
| OFI | Hand-computed Cont–Kukanov–Stoikov increments for bid/ask moves and size changes; the half-open window boundary [t − W, t) |
| Exchange vs receive timestamps | `ts_event` out of order is ignored; F_BAD_TS_RECV is dropped; unsorted `ts_recv` is rejected; strict "before t" vs "prevailing at t" |
| Causal cutoffs | F1 features recomputed after deleting every record with `ts_recv` ≥ t are identical (25 random t). F2 events and features are identical after deleting every record with `ts_recv` ≥ t_c |
| Missing / interrupted data | A 30-s gap invalidates exactly the overlapping windows (others stay > 95% valid); MAYBE_BAD_BOOK and R (book-clear) intervals; a file truncated at 14:00 makes later predictions invalid |
| Contract roll | Two `instrument_id`s in a session are rejected |
| Positive / negative controls | PC2 detects an injected queue-imbalance effect (t > 5) and stays quiet under a martingale; the PC1 contemporaneous sign. NC1 derangement is same-year with no fixed points; the NC2 shift preserves the series; a swapped predictor destroys a real relation |
| Session boundaries | DST (14:30 vs 13:30 UTC opens); 2,148 grid points from 10:00:00 to 15:57:50; exits ≤ 15:59; pre-09:30 records dropped; the warm-up and late points are invalid |
| Cross-fitting / clustered inference | A session's prediction is unchanged when its own outcomes change; CR1 SE equals the explicit sandwich; null size 0.02–0.09 under session dependence |
| Economic execution | Fill at the live quote at t + L (including a state exactly at t + L), never at the pre-decision quote; the exit quote; the fee; one position at a time; the threshold; stress = +1 tick per fill and $5.50; F2 entry from the post-confirmation quote |
| Stage A lock, fetch gate, sample-size rule | Locked functions refuse market data; Stage A AST checks; the fetch refuses without approval; the manifest is DEV-only; the rule maps deff 4.05 → 60 and 8.1 → 80 |

## 2. Integrity, coverage, timestamps (all 20 sessions)

| Check | Result |
|---|---|
| Files present / decoded / record count = official `get_record_count` | **20 / 20 / 20.** SHA-256 per file in `stage_a_fetch_log.jsonl` |
| One `instrument_id` per session (no roll) | 20 / 20 |
| `ts_recv`-sorted; F_BAD_TS_RECV records | 20 / 20 sorted; 0 bad records |
| MAYBE_BAD_BOOK / book-clear records | 0 |
| Coverage | 09:30:00.00 → 16:00:00 ET in every session |
| Gaps > 5 s | 4 gaps in 3 sessions (2017-06-06: 2 gaps, 12.3 s total; 2017-10-06: 5.3 s; 2019-12-27: 6.2 s). They are excluded by the §3.6 rule |
| Valid book states | 100% in every session |
| **Valid prediction share** (features valid and book valid at entry and exit) | Median **1.000**, minimum 0.966 (2017-06-06) |
| Book valid at t + L and at t + 2L + h | 100% / 100% |
| Unsigned trade volume | ≤ 0.02% (maximum 2019-10-01) |
| Time-weighted mean spread at decision times | 1.10–1.42 ticks (2017–19); 1.55–2.01 ticks (2020–21) |
| Median top-of-book depth D̄ | 18–21 contracts (2017) → 2.4–4.9 contracts (2020–21) |

## 3. Positive controls (measurement validity)

| Control | Result | Rule | |
|---|---|---|---|
| **PC1:** contemporaneous Δmid[t − 60, t) on OFĨ₆₀ | Slope > 0; pooled R² **0.447**; per-session R² median 0.72, minimum 0.32 | Slope > 0 and R² ≥ 0.20 | **PASS** |
| **PC2:** queue imbalance → direction of the next mid change (event time) | Logistic slope 0.99; clustered **t = 9.37** (G = 20, n = 400,000); accuracy 0.582 | t > 5 | **PASS** |

The OFI construction, its sign convention and the book reconstruction behave as the literature predicts. These are
measurement checks, not evidence of 60-s predictability. PC1 is contemporaneous; PC2 works at the next price
change, with no latency.

## 4. Missing or unreliable measurements (reported; no rule changed)

1. **2018-05-16 capture-clock offset.**
   * `ts_recv − ts_event` is about **+1.000 s** for the whole session (median 1000.16 ms, p99.9 1007.4 ms), against
     0.1–0.9 ms in the other sessions.
   * Every predictor, target and fill uses the same `ts_recv` clock, so this creates **no look-ahead**.
   * It does mean the session's "receive" view is about 1 s stale. That is conservative for prediction, and
     unrealistic for execution timing only if the true feed was not delayed.
   * The frozen spec has no exclusion rule for it, so the session stays in.
   * *Recommendation for the full-study freeze (outcome-free):* add a prespecified sensitivity analysis excluding
     sessions whose median `ts_recv − ts_event` > 100 ms. It would be reported only, never decisive.
2. **2017 exchange timestamps.** In 2017-06-06, 2017-10-06 and 2017-08-18, 15–21% of records have
   `ts_recv` < `ts_event`, which is impossible for a true capture clock and means the 2017 `ts_event` is unreliable.
   Since `ts_event` is diagnostic only in the frozen design, this has no effect on F1/F2.
3. **F2 event counts are lower than the design assumption:**

   | Year | 2017 | 2018 | 2019 | 2020 | 2021 |
   |---|---|---|---|---|---|
   | Valid events per session | 33 | 67 | 63 | 118 | 118 |

   The mean is 81.4 (minimum 11, maximum 135), against the 150 assumed in the F2 power table. Events are rare in the
   low-volatility, deep-book 2017 regime.
4. **The replenishment ratio has usable variation.** The median is 1.00, but only 15% of values equal exactly 1
   (6% in 2017, up to 20% in 2020). There are 200 distinct values, IQR 0.5–2.0 and SD(log RR) = 1.05.
   Small-integer queue sizes make RR coarser in 2020–21, but it is not degenerate.
5. **Gaps** remove at most 3.4% of one session's predictions. That is negligible.

## 5. Blinded nuisance parameters and full-study feasibility (no primary outcome computed)

| Quantity | Stage A value | Design assumption |
|---|---|---|
| **Blinded deff̂** (separate ACFs; the cross-product is never formed) | **4.30** | 4.05 (synthetic) |
| Target-residual ACF, lags 1–6 (the overlap structure) | 0.83, 0.66, 0.50, 0.33, 0.17, 0.00 | Overlap-only ≈ 5/6 … 0 |
| OFĨ₆₀ residual ACF, lags 1–6 | 0.85, 0.71, 0.56, 0.41, 0.26, 0.12 | — |
| Median ŝ₆₀ by year (pts) | 0.95 / 1.73 / 2.43 / 4.66 / 4.22 | — |
| Between-session SD of log ŝ₆₀ | 0.64 | Vol-scaling handles this |
| F2 events per session | 81.4 | 150 |

The target ACF matches pure six-fold overlap almost exactly, so there is no extra serial dependence beyond the
overlap. deff̂ is 6% above the synthetic value.

**Frozen sample-size rule** (spec §13; deff ratio 1.062; F2 events clamped at 81.4):

| Total sessions | 40 | 60 | 80 |
|---|---|---|---|
| F1-P power at ρ_det = 0.03 (τ = 0.75) | 0.58 | **0.86** | 0.96 |
| F2b-P power (quintile spread 0.5 × cost) | 0.44 | 0.65 | **0.75** |
| F2a power (effect = 1 × cost) | 0.38 | 0.68 | 0.84 |

**Rule output: N_total = 80, flagged "not adequate"** (no N reaches 0.80 for both F1 and F2b).
* **F1 is adequately powered at 60** (0.86) and well powered at 80 (0.96).
* **F2b stays under-powered (0.75) even at 80** for half-cost-sized effects, because sweeps are rarer than assumed.
  Under the frozen scope rule, F2 results whose CI still contains ±cost will be reported as **inconclusive**,
  never as a null that closes the absorption hypothesis.

## 6. Next stage (separate approval required; nothing purchased)

The frozen rule recommends **80 sessions total**, meaning blocks B1 + B2 + B3 (60 more sessions, all DEV 2017–2021,
already drawn ex ante with seed 20261109 in `f1f2_sample_all_blocks.csv`).

Fresh official quote (`next_stage_quote.json`, 2026-11-09 04:46 UTC):

| Option | Sessions added | Official quote | Recommended hard cap (+5%) | F1 power | F2b power |
|---|---|---|---|---|---|
| **Recommended (frozen rule): B1 + B2 + B3** | 60 (total 80) | **$20.93** | **$22.00** | 0.96 | 0.75 |
| Minimum adequate for F1 only: B1 + B2 | 40 (total 60) | $14.28 | $15.00 | 0.86 | 0.65 (F2 likely inconclusive) |

The largest single session costs $0.87.

**Conditions before any next-stage download:**
1. separate owner approval of the option and the exact cap;
2. a fresh re-quote ≤ cap;
3. an owner confirmation of credit and monthly limit (cumulative worst case would be about $47);
4. optionally, approval of the outcome-free timestamp-offset sensitivity analysis (§4.1), added before the
   full-study analysis is unlocked.

The full-study primary analysis then requires a separate owner-approved `FINAL_UNLOCK.json`.

Artefacts: `stage_a_measurement.json`, `stage_a_log.txt`, `stage_a_rr_distribution.json`,
`stage_a_fetch_log.jsonl`, `stage_a_requote.json`, `next_stage_quote.json`, `APPROVAL_USED_f1f2_stage_a.json`. The
raw data is in `/home/user/aurum_data/databento/f1f2_stageA/` (not committed).
