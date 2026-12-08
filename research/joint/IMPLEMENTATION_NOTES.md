# Joint MMF + M-R2: Implementation Notes (frozen with the code, before any download) (2026-11-12)

Every interpretive choice made while turning the frozen specifications into code is listed here. **None was informed
by 2010–2016 data**: none exists locally. Hashes are in `FREEZE_RECORD.json`.

## MMF (`forecasting/mmf_data.py`, `mmf_models.py`, `mmf_eval.py`, `run_mmf.py`)

1. **Series.** MMF's series is the calendar front, reconstructed from every outright (`jdata.calendar_front`) and
   built into an `engine.Market` grid. The engine hard-codes 2017+ roll dates, so the roll windows (second Thursday
   −1 day to +8 days), tradeable flags and degraded days are re-derived for 2010–2016.
2. **Contract changes.** `prev_ok` also requires the same contract as the previous session. A contract-change
   session (the first session after expiry) is never eligible. The reason: EX1's `gap` and `vol_exp` use the
   previous close without a contract check, and when expiry is the second Thursday + 8 days, the next session falls
   outside the roll window.
3. **T1 proxy floor.** r² is floored at (1 tick / price)² so that log r² and QLIKE are defined when consecutive
   15:59 closes are equal. The same floor is used as the M4/M5 regression target and as the scored proxy.
4. **T1's H23 input** (Amendment 1 §B) is RV over 18:00 (d−1) → 16:00 (d) from 30-minute marks. The price at a mark
   is the close of the last minute bar *complete* by the mark; the first price is the session's first open. M3's
   variance forecast is mapped to the r² scale by the QLIKE-optimal factor mean(r²_floor / F) over the training rows.
   The same mapping is used for HAR and the d = 0.401 sensitivity.
5. **Filters and refits.**
   * M0, M1, M1b and M2 are daily filters of the target's own past values, with no fitted parameters.
   * M3, HAR, M4, M5 and every logistic map are refit at the first eligible session of each calendar month, on rows
     whose target ended before the refit time.
   * **Anchors for training rows.** M3's anchor forecasts on M4's training rows are one-step predictions made with
     the refit's parameters from data before each row. This is standard practice; refits never use data from after
     the refit.
6. **M4 and M5 features.** vol_exp, log or_width, log relvol30 and log(1 + |gap|), each clipped at the causal
   trailing 252-session 1st and 99th percentiles (minimum history 126). For T1, vol_exp only. M4's anchor is M3; M5's
   is M2. Variance targets use the lognormal correction exp(fit + ½σ²); T3 is fitted and scored on the log scale.
7. **HAR** (descriptive):
   * variance targets: log RV on log RV₋₁, log mean₅ and log mean₂₂;
   * T3: the log range on its own lag and on the means of its last 5 and 22 values.
8. **T4.**
   * Each model's T4 probability is a monthly-refit logistic map of log(√F_T2 / σ_base).
   * M4 and M5 add the four features.
   * M0 is the training event rate.
   * The 1.5 and 2.5 thresholds have their own fitted maps (descriptive).
9. **Scoring.** Each target is scored on its common sample: rows where all eight models (M0, M1, M1b, M2, M3, HAR,
   M4, M5) have finite forecasts. For T1 and T2 the forecasts and target must also be positive.
10. **Mincer–Zarnowitz regression:**
    * T1 and T2: log y on log F;
    * T3: log range on its forecast.
11. **GO rule.** A target "meets" if **either** of its two primary contrasts (M4 vs M3, or M5 vs M2) meets every
    requirement. The verdict is GO only if T2 or T3 meets. T1 and T4 are reported but cannot drive a GO.
12. **Inference.**
    * Diebold–Mariano: HAC lag ⌊4(n/100)^(2/9)⌋, with lag 10 as a sensitivity.
    * Stationary block bootstrap: mean block 10, B = 10,000, seed fixed.
    * n_eff is reported for each loss difference.

## M-R2 (`market_intelligence/mr2/run_mr2_2010_2016.py`)

13. Bars: `jdata.aggregate_hourly` on all outrights. They are passed to the frozen `run_mr2.main()` with only
    `load_bars` and `OUT` replaced. `mr2.py` and `run_mr2.py` are unchanged (hashes recorded).

## Shared gate (`joint/integrity.py`, thresholds fixed now)

14. **Thresholds.**
    * The record count must be within 1% of the quote.
    * At most 1% of calendar sessions may be missing.
    * At least 92% of calendar-front sessions must have ≥ 380 regular-hours bars. That is 95% with an allowance for
      early closes.
    * The calendar-front change must come after expiry every quarter, with 24–28 changes in total.
    * The previous-day-volume switch must come before the 10-day buffer in ≥ 90% of quarters.
    * Official hourly comparison:
      * any close or volume mismatch in a 14:00 or 15:00 ET bar is **material**;
      * otherwise, OHLCV mismatches on more than 0.5% of compared bars are material.
15. **Bars inside the 17:00–18:00 ET halt** fail the timestamp check.

## Purchase (`joint/fetch_joint.py`)

16. **Requests and gating.**
    * Exactly three hard-coded requests.
    * All are re-quoted immediately before download.
    * The limit is the minimum of the cap ($9.25), the owner-confirmed available credit and the owner-confirmed
      remaining monthly allowance.
17. **No double billing.**
    * The small samples are downloaded first.
    * There is no retry on any error, and existing files are never re-downloaded.
    * Every result is logged to `fetch_log.json`.

## Known limitation stated before the run

* **Joint familywise error.** Separate Holm corrections per family (MMF-primary, MMF-secondary, MR2-primary) control
  the familywise error **within** each family. They do **not** control the probability of at least one false
  discovery across the whole joint programme. If every null were true, that probability could reach about
  1 − 0.95³ ≈ 14%.
