# OIMSI-E0: Descriptive Calibration Probe of Implied-Volatility Walls (Specification v1.0)

| Field | Value |
|---|---|
| Authority | Owner decision AR-6 (2026-11-20): "APPROVED AS A DESCRIPTIVE CALIBRATION PROBE ONLY. Use the 107 existing QQQ observations already held. Do not download additional data." |
| Status | Frozen before the run (`FREEZE_RECORD_OIMSI_E0.json`). **One run.** Output is write-once |
| Label | **EXPLORATORY, DESCRIPTIVE.** Not a test of predictive value. Not a trading rule. No reversal profitability. No threshold optimisation |
| Cost | £0. No download. No purchase. No protected data (all dates are 2013–2016) |

## 1. Source requirements (the creator's claims; not Aurum facts)

| Item | Wording |
|---|---|
| Owner's statement of the creator's claim (AR-10) | "Historical volatility and options pricing produce expected daily ranges called IV walls, with the creator claiming approximately 90% containment probability. The proposed trading method takes reversals around these boundaries" |
| This probe tests | **Only the containment part, under Aurum's own exact definitions (§3)**. It cannot reproduce the creator's tool (formula, blend and expiry unknown). It does not test reversals |

## 2. Inputs (already held; nothing new acquired)

| Input | Path | Use |
|---|---|---|
| The 107 usable Stage 0 dates, with the frozen Stage 0 per-date implied quantities | `research/volatility_edge/stage0/stage0_results.json` → `per_date` | Option-derived inputs (from held QQQ same-day-expiry quotes at 10:01 ET, 2013–2016):<br>• `v_bs` = straddle-implied total log-variance to 16:00;<br>• `v_mf` = model-free total variance;<br>• `log_f_M4`, `log_f_M2` = frozen MMF T2 forecasts of 10:00–16:00 variance (non-option comparators) |
| CME NQ 1-min bars 2010-06 … 2016-12 | `/home/user/aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst` (held; the MMF / TPI source; passes the protected-data guard) | The realised NQ path 10:01–16:00 on the 107 dates |
| Market grid | `research/forecasting/mmf_data.py` `build_market` (frozen MMF data layer; imported unchanged) | Calendar-front contract, RTH 390-minute grid |

The raw QQQ quote files (`/home/user/aurum_data/databento/opra/qqq_cbbo1m_stage0/`) are **not re-read**. Their
frozen derived values are used.

**Path instrument (disclosed approximation).** QQQ underlying bars are not held. Containment is measured in
**log-return units on the NQ front-future path**; the walls are expressed as ± k·s in log return from the 10:01
price. NQ and QQQ both track the Nasdaq-100, so intraday percentage moves are close but not identical (basis,
tracking, dividends). **Results describe QQQ-implied ranges applied to NQ log returns. They are not a property of
NQ options and imply no NQ or ES predictive value.**

## 3. Definitions (frozen)

**Times and prices.**

| Term | Definition |
|---|---|
| Issue time | 10:01 ET (the Stage 0 quote snapshot) |
| P0 | Close of the 10:00 ET NQ bar (grid index 30) |
| Window | Bars 10:01 … 15:59 (indices 31 … 389) |
| Terminal price | Close of the 15:59 bar (16:00) |

**Scale.** s_V = √v_V for each volatility calculation V, in log-return units over the window:

| V | Definition | Role |
|---|---|---|
| V1 | v_bs, straddle-implied | **Primary** |
| V2 | v_mf, model-free | Sensitivity |
| V3 | exp(log_f_M4), MMF M4 | Sensitivity (non-option) |
| V4 | exp(log_f_M2), MMF M2 | Sensitivity (non-option) |

**Walls.** U = P0·exp(+k s), L = P0·exp(−k s), for **k ∈ {1.0, 1.645, 1.96}**. These are predeclared Gaussian
reference multipliers: ±1σ, the 90% terminal quantile and the ≈ 90% path quantile. **No other k is examined.**

**Measures per (V, k):**

| Measure | Definition |
|---|---|
| Terminal containment | \|ln(P_16:00 / P0)\| < k s |
| Never-touch containment | max High < U **and** min Low > L over the window |
| Touch frequency | Upper, lower, either, both |
| Close inside after touch | Among touched dates, terminal containment (descriptive only; no P&L) |
| Overshoot | Among dates touching a wall, the maximum excursion beyond it in s units: (ln(maxH/P0) − k s)/s for the upper wall (lower analogous). Report median, p90, max |
| First-touch time | Minutes after 10:01; report the median |

**Variance ratio.** RV / v_V, where RV = Σ(1-min log returns)² over the window. Report median and mean.

**Uncertainty and benchmark.**
* Wilson 95% intervals on every proportion.
* Gaussian benchmarks: terminal 2Φ(k) − 1; never-touch from the Brownian two-sided barrier series.

## 4. Exclusions (frozen)

* A date is excluded only if it is missing from the NQ grid, or has more than 30 zero-volume (flat-filled) minutes in
  the window.
* Exclusions are counted and reported.

## 5. Reporting rules

* n is reported for every figure. **The sample is small (≤ 107; proportions have SEs of about 3–5 points)** and
  covers only Friday and quarter-end same-day expiries, 2013–2016.
* No result may be described as predictive, as evidence of NQ / ES value, or as support for a trading method.
* All four volatility variants and all three k are reported. None is selected as "best".
