# Joint MMF + M-R2 Independent Evaluation, 2010–2016: Results

**Authority.** Owner approvals "JOINT MMF + M-R2 DATA AUTHORIZATION" and "AURUM — APPROVE OPTION A" (2026-11-12).

**Runs.** Each study was run **once**, under its frozen specification:
* MMF: `research/forecasting/run_mmf.py` → `research/forecasting/out_2010_2016/`
* M-R2 v1.1: `research/market_intelligence/mr2/run_mr2_2010_2016.py` → `research/market_intelligence/mr2/out_2010_2016/`

**Unchanged.** No hypothesis, model, threshold, exclusion or GO/STOP rule was changed after the data arrived. The only
change was the integrity-check amendment (`INTEGRITY_AMENDMENT_1.md`), committed at `63c98d3` before the gate ran.

**Not done.** No post-hoc optimisation, no new experiment, no live trading.

## 1. Spend and credits

| Item | Value |
|---|---|
| Purchase (one time, before Option A) | re-quote **$9.0704** (cap $9.25); 2,478,045 records, exactly as quoted |
| Additional spend under Option A | **$0** |
| Billed amount and remaining credit | Not visible to Aurum (Databento portal only). Remaining credit should be **at least $0.18**, given the owner-confirmed credit of at least $9.25 |

## 2. Integrity

**Original gate (`integrity.py` @ `c9786c6`).** FAIL on 3 of 11 checks, preserved as `integrity_report_v1_FAIL.json`.

**Amended gate (`integrity_report.json`).** **PASS.**

| Check | Result |
|---|---|
| Timestamps (no bar starting 17:31–17:59 ET) | 0 bars in the halt. 21,011 bars at 17:00–17:30 ET: the historical schedule, 2010–2015, with 1 in 2016 |
| Coverage | 28 sessions missing out of 1,649. **27 are expected expiry-Friday gaps**, each independently verified (`expiry_friday_verification.json`): the expiring contract's last bar is at 09:28 or 09:29 and the next contract has 390 of 390 RTH bars. **1 is unexplained: 2014-12-31**, with no bars for any contract (0.06% of sessions) |
| Roll volume | Still FAIL, **accepted by the owner and disclosed**. See §9 |
| All other checks | PASS, identical to the original gate. This includes **0 mismatches** against 1,914 official hourly bars |
| Tests | 48 of 48 pass, each suite in its own process (`amendment1_tests.log`) |

## 3. MMF results against every baseline

**Sample.**
* **Out of sample: 2012-11-01 → 2016-12-30, n = 875 sessions per target.**
* **Deviation from the stated window, disclosed.** `MMF_AMENDMENT_1.md` stated "2012-09-27 → 2016-12-30, 932
  sessions". That was a calendar estimate. Under the frozen rule (126 feature-history sessions plus 378 training rows,
  monthly refits), the 504th eligible session is 2012-10-19, so the first refit is 2012-11-01.
* There are 1,384 eligible sessions against an estimated 1,436, because the panel excludes early closes, contract
  changes and missing days. The amendment had already anticipated "20–30 more" exclusions; the actual figure is 52.
* The design assumed about 900 sessions. All four scored years are present.

**Mean out-of-sample loss** (QLIKE for T1–T3, Brier for T4; lower is better; **best in bold**):

| Model | T1 \|close-to-close\| | T2 RV 10:00–16:00 | T3 log range | T4 P(move ≥ 2σ) |
|---|---|---|---|---|
| M0 expanding mean | 1.761 | 0.4554 | 3.8e-5 | 0.0520 |
| M1 rv20 | 1.668 | 0.2925 | 2.9e-5 | 0.0522 |
| M1b previous session | 582.6 † | 0.2304 | 3.0e-5 | 0.0495 |
| M2 EWMA 0.94 | 1.619 | 0.2834 | 2.8e-5 | 0.0518 |
| M3 H23 long memory | **1.488** | 0.1808 | 2.3e-5 | 0.0499 |
| HAR | 1.503 | 0.1801 | 2.3e-5 | 0.0499 |
| **M4 = M3 + features** | 1.824 | **0.1569** | **2.1e-5** | **0.0491** |
| M5 = M2 + features | 1.897 | 0.1681 | 2.1e-5 | 0.0492 |

† M1b's T1 QLIKE explodes when the previous session's squared return is close to zero. It is a naive baseline, kept
as frozen.

**Strongest baseline.** On T2, M4 beats **HAR** (the strongest feature-free baseline) by 12.9%, about the same as its
13.3% gain over M3.

### Primary family (Holm, m = 8; Diebold–Mariano with HAC lag 6; 95% stationary-bootstrap CI)

| Test | Relative improvement [95% CI] | DM t | Holm p | Mincer–Zarnowitz slope of the feature model | Years positive (of 4) | GO checks |
|---|---|---|---|---|---|---|
| T1 M4 vs M3 | **−22.5%** [−27.9, −17.2] | −8.7 | 1.00 | 0.69 | 0 | fail |
| T1 M5 vs M2 | **−17.2%** [−23.8, −10.6] | −5.4 | 1.00 | 0.71 | 0 | fail |
| **T2 M4 vs M3** | **+13.3%** [+8.6, +17.2] | 4.6 | **< 0.0001** | 1.02 | 3 (2013 −) | **all pass** |
| **T2 M5 vs M2** | **+40.7%** [+29.4, +50.2] | 3.9 | **0.0004** | 1.02 | 4 | **all pass** |
| **T3 M4 vs M3** | **+9.0%** [+4.7, +12.5] | 3.4 | **0.002** | 0.95 | 3 (2013 −) | **all pass** |
| **T3 M5 vs M2** | **+23.9%** [+14.6, +30.3] | 3.2 | **0.003** | 0.95 | 3 (2013 −) | **all pass** |
| T4 M4 vs M3 | +1.7% [−0.6, +4.2] | 1.3 | 0.27 | calibration slope 0.92 | 3 | Holm fails |
| T4 M5 vs M2 | +5.1% [−0.7, +10.7] | 1.5 | 0.24 | calibration slope 1.02 | 3 | Holm fails |

The year is 2013 including 2012-11 and 2012-12. Effective sample sizes run from 318 to 1,211; the lowest is T3
M5 vs M2.

### Secondary family: H23 replication (Holm, m = 6)

**All 6 replicate.** M3 beats M2 and M1 on T1, T2 and T3:
* gains of +8.1% and +10.8% on T1, +36.2% and +38.2% on T2, and +17.5% and +20.6% on T3;
* Holm p ≤ 0.0084;
* positive in 4 of 4 years for every test.

The estimated long-memory parameter d varies by refit between about 0.39 and 0.78. With d fixed at the DEV value of
0.401, the loss is almost the same: T2 0.1811 against 0.1808.

### MMF decision under the frozen rule: **GO_TO_UTILITY_EXPERIMENT**
* **T2: meets every criterion. T3: meets every criterion.** Both have Holm p < 0.05, at least a 5% gain, a
  Mincer–Zarnowitz slope between 0.8 and 1.2 and at least 3 of 4 years positive.
* T1 fails. T4 fails Holm and cannot drive a GO in any case.

## 4. M-R2 results (frozen v1.1)

**Sample.** Forecast days 2013-02-27 → 2016-12-29, n = 903, 27 front contracts. The base rate of "up" was 55.7%.

| Model | Brier | Log loss | Calibration slope | ECE |
|---|---|---|---|---|
| **M0 base rate** | **0.2476** | **0.6883** | −1.96 | 0.052 |
| M1 | 0.2486 | 0.6904 | −0.24 | 0.047 |
| M2 | 0.2507 | 0.6946 | −0.39 | 0.084 |
| M3 | 0.2551 | 0.7599 | 0.02 | 0.080 |

| Primary test (Holm, m = 3) | Brier gain [95% CI] | DM t | Holm p | Years better (of 4) |
|---|---|---|---|---|
| H1 M1 vs M0 | −0.0010 [−0.0032, +0.0011] | −0.93 | 1.00 | 0 |
| H2 M2 vs M1 | −0.0021 [−0.0039, −0.0004] | −2.30 | 1.00 | 0 |
| H3 M3 vs M2 | −0.0044 [−0.0100, −0.0004] | −1.88 | 1.00 | 1 |

**Verdict: STOP.** Every added layer makes the forecast worse, and none beats the base rate. The probability models
show no discrimination: calibration slopes are at or below 0.

**Decision layer (descriptive).**
* M0-base nets +1.83 pts/day [−0.48, +4.05]. It is long on 839 of 903 days, so this is the 2013–2016 upward drift,
  not a forecasting edge.
* Every model's decision is at or below M0's. For example, M2-base is −1.65 pts/day against M0 [−3.11, −0.17].

## 5. Effect sizes and uncertainty

**Uncertainty methods.** Section 3 gives every CI. They come from a stationary block bootstrap; DM tests use HAC with
lag 6, and lag 10 gives the same conclusions.

**Size of the MMF gains.**
* Relative to H23, the gains are moderate: 9–13%.
* Relative to EWMA they are large (24–41%), because EWMA is a weak baseline.
* All four passing primary p-values remain below 0.05 even under a Bonferroni correction across all **17** tests in the
  joint programme (largest: 6.2e-4 × 17 = 0.011). This is descriptive, not a new decision rule.

**M-R2 effect sizes** are all within ±0.005 Brier, with signs against the hypotheses.

## 6. Calibration and year stability

**MMF calibration.**
* Feature models are well calibrated on T2 and T3: Mincer–Zarnowitz slopes of 0.95–1.02, and 0.99 against the
  independent 1-minute RV.
* On T4, ECE is 0.025 for M4 and 0.015 for M5, with calibration slopes of 0.92 and 1.02.

**MMF year stability.**
* **2013 (including 2012-Q4) is the weak year.** M4 vs M3 is slightly negative there on both T2 and T3, and M5 vs M2
  on T3. The gains come from 2014–2016.
* This passes the frozen "at least 3 of 4" rule with no margin: one more bad year would fail it.

**M-R2.** The base rate beats the models in every year (H1 and H2 better in 0 of 4 years, H3 in 1 of 4).

## 7. Failed and inconclusive hypotheses

* **MMF T1 (close-to-close at the 16:00 d−1 origin). FAILED, and significantly the wrong way.** Adding the d−1
  features makes the forecast 17–23% worse in every year. This points to overfitting in the feature model; H23 alone
  is the best T1 model.
* **MMF T4 (2σ intraday-move probability). INCONCLUSIVE.** Gains of +1.7% and +5.1% with CIs that include 0; Holm p
  0.24–0.27.
* **M-R2 H1, H2 and H3. FAILED.** No layer beats the base rate.
* **MMF T2 and T3. SUPPORTED** under the frozen criteria, with the 2013 weakness noted above.
* **H23 replication. SUPPORTED** (6 of 6).

## 8. Frozen advancement criteria

| Study | Frozen criterion | Met? |
|---|---|---|
| MMF | T2 or T3 meets every GO check | **Yes, both**, so **GO_TO_UTILITY_EXPERIMENT** |
| M-R2 | At least one primary hypothesis passes Holm, then the candidate rules | **No**, so **STOP** |

**Familywise error across the programme.** The three families (MMF primary m = 8, MMF secondary m = 6, M-R2
primary m = 3) are each Holm-corrected **separately**. **Separate familywise corrections do not control the overall
probability of at least one false discovery across the joint MMF + M-R2 programme.** That probability can be up to
about 3 × 0.05 under the nominal levels. The MMF GO results do survive the 17-test Bonferroni bound in §5.

## 9. Contract-roll limitations

* **M-R2 buffer-forced sessions** (`buffer_forced_manifest.csv`, 107 sessions). The previous day's volume leader
  expires within 10 days, so the frozen rule trades the next contract, which carried a **median 1.9%** of the previous
  day's volume.
  * M-R2's own front selection agrees with the manifest on all 104 sessions in its table.
  * The other 3 failed its 14:00-bar liquidity rule.
  * 60 buffer-forced days fall inside the forecast window.
  * Descriptively (`mr2_buffer_forced_descriptive.json`, outside GO/STOP), Brier is worse on those 60 days for every
    model (M0 0.257 against 0.247).
  * On the 843 other days the ranking is still M0 < M1 < M2 < M3, so **the STOP does not depend on the roll issue**.
  * The 1-tick cost assumption may be optimistic on buffer-forced days. That only strengthens the STOP.
* **MMF** uses the calendar front and excludes roll windows (169 panel sessions) as frozen, including all 27 expiry
  Fridays. Its results are about non-roll sessions only.
* **2014-12-31 vendor gap.** The 2015-01-02 T1 target spans 2014-12-30 16:00 → 2015-01-02 16:00 (two trading days),
  kept as frozen. This affects one T1 observation, and T1 failed regardless.
* **Out-of-sample shortfall.** The window is 57 sessions shorter than the amendment's estimate (§3).

## 10. Is a utility experiment justified?

**Yes under the frozen rule, with limits on what it may claim.**

* **What MMF shows.** At 10:00 ET, the 09:30–10:00 information (opening-range width, relative volume and the gap)
  improves forecasts of the **size** of the rest-of-day move, beyond long-memory and HAR baselines. That is
  out-of-sample, independent evidence. It also agrees with the S1-tail DEV finding that move size is predictable.
* **What it does not show.** Anything about **direction** or profit. Better variance forecasts do not by themselves
  produce a trading edge. M-R2's failure, and the T1 and T4 results, show that direction and tail probability did not
  carry over.
* **A justified utility experiment would be**:
  * preregistered and $0;
  * built on the frozen M4 T2/T3 forecasts;
  * a test of a *use* of the volatility forecast, such as position sizing or stop width for an existing DEV strategy,
    against a constant-risk baseline;
  * designed and calibrated on DEV 2017–2021 only, with any confirmation needing the protected VAL 2022–2023 under its
    own approval.
* **Reuse.** The 2010–2016 joint dataset has now been used once. It cannot serve as independent confirmation again.
* **Next step.** The design itself needs owner approval. Nothing is built or run until then.
