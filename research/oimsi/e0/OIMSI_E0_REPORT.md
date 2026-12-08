# OIMSI-E0 Report: Descriptive Calibration of Implied-Volatility Walls

| Field | Value |
|---|---|
| Spec | `OIMSI_E0_SPEC.md` v1.0, frozen in commit `3ddf58b` (`FREEZE_RECORD_OIMSI_E0.json`) |
| Run | One run, 2026-11-20. Freeze-record hashes verified at start. Write-once output `out/oimsi_e0_results.json` |
| Data | The 107 held Stage 0 QQQ same-day-expiry observations (frozen per-date implied variances) plus the held CME NQ 1-min file (2013–2016 dates). **No download, no purchase, no protected data.** Cost £0 |
| n | 107 input, 107 used, 0 excluded, 0 flat-filled minutes in any window |
| Label | **EXPLORATORY / DESCRIPTIVE.** Small sample (proportion SE ≈ 3–5 points); Friday and quarter-end expiries only; QQQ-implied scale applied to NQ log returns 10:01–16:00 |

## 1. Results: primary volatility calculation (V1, straddle-implied)

| k | End-of-window containment [95% CI] | Gaussian | Never-touch containment [95% CI] | Gaussian | Upper touch | Lower touch |
|---|---|---|---|---|---|---|
| 1.0 | **0.738** [0.648, 0.812] | 0.683 | **0.533** [0.439, 0.625] | 0.371 | 0.215 | 0.252 |
| 1.645 | **0.897** [0.825, 0.942] | 0.900 | **0.850** [0.771, 0.906] | 0.800 | 0.047 | 0.103 |
| 1.96 | **0.944** [0.883, 0.974] | 0.950 | **0.907** [0.837, 0.948] | 0.900 | 0.019 | 0.075 |

**Realised / implied variance:** median 0.75, mean 0.82. Realised variance was below straddle-implied variance on
most dates, which is consistent with a variance risk premium. That is why the ±1σ walls contain more often than
Gaussian.

### Touches and overshoots (V1)

| k | Dates touching either wall | Of those, closed inside at 16:00 (descriptive) | Overshoot beyond the wall: median / p90 / max (s units) | Median first touch (minutes after 10:01) |
|---|---|---|---|---|
| 1.0 | 50 / 107 | 0.44 | 0.38 / 1.14 / 2.25 | 194 |
| 1.645 | 16 / 107 | 0.31 | 0.44 / 1.13 / 1.61 | 200 |
| 1.96 | 10 / 107 | 0.40 | 0.21 / 1.06 / 1.29 | 217 |

**Lower walls were touched more often than upper walls at every k.** Both walls were never touched on the same day.

## 2. Sensitivity to the volatility calculation

| Variant | RV / v (median) | k = 1: end / never-touch | k = 1.645: end / never-touch | k = 1.96: end / never-touch |
|---|---|---|---|---|
| V1 straddle-implied | 0.75 | 0.738 / 0.533 | 0.897 / 0.850 | 0.944 / 0.907 |
| V2 model-free implied | 0.85 | 0.701 / 0.495 | 0.860 / 0.785 | 0.916 / 0.869 |
| V3 MMF M4 forecast (no options) | 0.82 | 0.729 / 0.495 | 0.869 / 0.822 | 0.916 / 0.888 |
| V4 MMF M2 forecast (no options) | 0.77 | 0.673 / 0.486 | 0.869 / 0.822 | 0.925 / 0.897 |

**Differences between variants are within sampling error at n = 107.** The non-option MMF bands contain about as
often as the option-implied bands, which is consistent with the Stage 0 correlation of 0.83.

## 3. What this does and does not show

**Shows (descriptively, for this sample and these definitions):**
* **±1σ implied walls do not contain 90%.** End-of-window containment was 74% and never-touch 53%.
* About **90% end-of-window containment needs k ≈ 1.645** (0.897 observed).
* About **90% never-touch containment needs k ≈ 1.96** (0.907 observed).
* End-of-window and never-touch containment differ by 5–20 points depending on k. **Which one the creator's "90%"
  refers to matters as much as the band width.**

**Does not show:**
* Whether walls are reversal zones. "Closed inside after a touch" is a containment statistic, not a reversal test.
* Anything about NQ or ES options, other expiries, the full day or the creator's exact tool.
* Any predictive or economic value.

No threshold was optimised: k was predeclared and every variant is reported. No trading rule was formed.

## 4. Deviations and disclosures

* The realised path is the **NQ front future** (QQQ underlying bars are not held). This was disclosed in the spec
  before the run. Intraday percentage tracking error between NQ and QQQ is not measured here.
* The MMF variants (V3, V4) are frozen T2 forecasts issued at 10:00. The option variants use 10:01 quotes.
* Holm and other multiplicity adjustments do not apply: this is descriptive. No hypothesis test is claimed.
