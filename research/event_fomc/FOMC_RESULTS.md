# H-FOMC-IND v1.1: Results of the Single Frozen Run (2026-11-15)

## Verdict: **NEGATIVE**

The pre-FOMC drift **did not occur** in NQ over 2010–2016, under the frozen v1.1 rules.

**Run facts.**
* Run once with `python3 run_fomc.py` on 2026-11-15, after owner approval (`APPROVAL_FOMC_RUN.json`). Exit code 0;
  console log `run_fomc.log`.
* Nothing was changed after the run: specification, windows, costs and method are exactly v1.1, with frozen
  commit `09e9ccc` and an approval commit on top.
* Results file `fomc_results.json` (write-once), SHA-256 `9fc2361f5977b21a584ab68d1631a17b806c8a07e0209cb6b82467b8487b8268`.

**Spend and data.**
* Spend **$0**: the only market data read was the local `NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst`. The runner
  checked its SHA-256 (`1aa81ebb…`) before loading.
* No download, no API call, no protected or holdout data.

## Integrity (all pass)

| Check | Result |
|---|---|
| Prices positive and on the 0.25 tick | pass |
| Events included / priced | 53 / 53 (0 unusable, 0 excluded) |
| Windows overlapping | none |
| Every exit before the official release | pass |
| Every contract expires after its statement | pass |

## Primary result (53 events, long 1 NQ, 24 h ending 15 min before the statement)

| Statistic | Value |
|---|---|
| Mean gross return | **−6.1 bp** |
| Mean net return, base costs (mean cost 2.37 bp) | **−8.4 bp** |
| Mean net return, stress costs | −10.3 bp |
| s.d. of net returns | 69.6 bp (the design assumed 106 bp: pre-FOMC windows were quieter, so the test was more precise than planned) |
| SE: iid / Newey–West lag 2 | 9.6 / 10.2 bp |
| One-sided p (H₁: mean > 0): iid / HAC / **primary (larger)** | 0.809 / 0.793 / **0.809** |
| One-sided 95% upper bound: net / gross | **+8.7 / +11.1 bp** |
| Moving-block bootstrap 95% CI (blocks of 4 meetings) | [−23.6, +15.9] bp |
| Median / 5% trimmed mean | −7.9 / −10.0 bp |
| Share of positive events; sign test p | 39.6%; 0.951 |
| Years with a positive mean | **2 of 7** (2011 +2.0, 2012 +35.1); 2010 −61.1, 2013 −2.7, 2014 −24.8, 2015 −9.7, 2016 −17.6 |
| Two largest observations | 2012-04-25 +204.4 bp; 2012-03-13 +119.5 bp. **Without them, the mean is −15.1 bp** |

**SUPPORTED criteria:** p < 0.05 no; mean ≥ 25 bp no; ≥ 4 of 7 years positive no; leave-two-out > 0 no; stress mean
> 0 no. **None met.**

**Verdict precedence.** The mean is ≤ 0, so the verdict is **NEGATIVE**.

**The bounds also exclude more than the frozen labels say** (descriptive; the label stays NEGATIVE by precedence):
* the gross upper bound (11.1 bp) is far below the published **49 bp**;
* the net upper bound (8.7 bp) is below the **15 bp** economic threshold.

Because volatility was lower than assumed, this run *was* able to exclude economically meaningful drifts. The design
had expected that to be impossible at n = 53.

## Secondary tests (Holm, m = 2)

| Test | Estimate | p | Holm |
|---|---|---|---|
| S1 FOMC mean − non-FOMC same-window mean (1,435 control windows; control mean +3.9 bp) | **−12.4 bp** | 0.891 | 1.00 |
| S2 intraday only (09:31 → exit on the statement day), 53 events | **−15.6 bp** | 0.995 | 1.00 |

## Controls (descriptive)

* **Random non-FOMC sets:** 81.6% of 10,000 random sets of 53 windows have a mean at least as high as the FOMC mean.
  FOMC windows were, if anything, worse than ordinary days.
* **NFP/CPI placebo** (08:15 → 08:15, 141 releases): mean +3.7 bp. As predicted, there was no event effect, about
  the same as ordinary days.

## Pre-specified sensitivity analyses (descriptive; cannot change the verdict)

| Subset | n | Mean net | SE | p (one-sided) | 95% upper bound |
|---|---|---|---|---|---|
| Excluding the nine meetings unverified in v1.0 | 44 | **−18.3 bp** | 9.5 | 0.97 | −2.3 bp |
| v1.0 conservative windows | 53 | −9.0 bp | 9.9 | 0.82 | +7.7 bp |
| Meeting-specific official page times only | 24 | +4.8 bp | 15.4 | 0.38 | +31.2 bp |

No subset is close to significance. The release-time choices do not drive the result.

## Missing data, exclusions, deviations

* **Missing / excluded:** none. All 53 included meetings were priced; 3 meetings (January–April 2010) predate the
  data and were never in the sample.
* **Deviations from the frozen v1.1 specification:** none. The only post-freeze artefacts are the approval file, the
  run log and this report.

## All 53 event observations

Entry and exit prices are the close of the selected contract's bar starting one minute before each stamp, i.e. the
last trade before it. Net figures subtract 0.725 pts (base) or 1.30 pts (stress) per round turn.

| # | Statement | Release (ET) | Contract | Entry (ET) | P entry | Exit (ET) | P exit | Gross bp | Net base bp | Net stress bp | Intraday net bp |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2010-06-23 | 14:15 | NQU0 | 2010-06-22 14:00 | 1903.50 | 14:00 | 1877.50 | -137.5 | -141.3 | -144.4 | -23.8 |
| 2 | 2010-08-10 | 14:15 | NQU0 | 2010-08-09 14:00 | 1910.75 | 14:00 | 1885.50 | -133.0 | -136.8 | -139.8 | -65.9 |
| 3 | 2010-09-21 | 14:15 | NQZ0 | 2010-09-20 14:00 | 1977.50 | 14:00 | 1984.50 | +35.3 | +31.7 | +28.8 | -3.7 |
| 4 | 2010-11-03 | 14:15 | NQZ0 | 2010-11-02 14:00 | 2151.75 | 14:00 | 2141.25 | -48.9 | -52.3 | -55.0 | -40.7 |
| 5 | 2010-12-14 | 14:15 | NQH1 | 2010-12-13 14:00 | 2218.50 | 14:00 | 2217.75 | -3.4 | -6.6 | -9.2 | +26.1 |
| 6 | 2011-01-26 | 14:15 | NQH1 | 2011-01-25 14:00 | 2293.75 | 14:00 | 2316.75 | +99.8 | +96.6 | +94.1 | +48.8 |
| 7 | 2011-03-15 | 14:15 | NQM1 | 2011-03-14 14:00 | 2280.25 | 14:00 | 2251.50 | -126.9 | -130.1 | -132.6 | +134.3 |
| 8 | 2011-04-27 | 12:30 | NQM1 | 2011-04-26 12:15 | 2400.25 | 12:15 | 2393.00 | -30.3 | -33.3 | -35.7 | -21.8 |
| 9 | 2011-06-22 | 12:30 | NQU1 | 2011-06-21 12:15 | 2239.50 | 12:15 | 2245.25 | +25.6 | +22.4 | +19.8 | +30.2 |
| 10 | 2011-08-09 | 14:15 | NQU1 | 2011-08-08 14:00 | 2096.25 | 14:00 | 2101.50 | +25.0 | +21.6 | +18.8 | +33.5 |
| 11 | 2011-09-21 | 14:15 | NQZ1 | 2011-09-20 14:00 | 2321.75 | 14:00 | 2301.75 | -86.5 | -89.6 | -92.1 | -17.3 |
| 12 | 2011-11-02 | 12:30 | NQZ1 | 2011-11-01 12:15 | 2296.25 | 12:15 | 2314.50 | +79.2 | +76.0 | +73.5 | -22.6 |
| 13 | 2011-12-13 | 14:15 | NQH2 | 2011-12-12 14:00 | 2280.25 | 14:00 | 2293.00 | +55.8 | +52.6 | +50.1 | -64.0 |
| 14 | 2012-01-25 | 12:20 | NQH2 | 2012-01-24 12:05 | 2432.50 | 12:05 | 2449.25 | +68.6 | +65.6 | +63.3 | -7.0 |
| 15 | 2012-03-13 | 14:15 | NQM2 | 2012-03-12 14:00 | 2642.50 | 14:00 | 2675.00 | +122.2 | +119.5 | +117.3 | +52.6 |
| 16 | 2012-04-25 | 12:35 | NQM2 | 2012-04-24 12:20 | 2639.75 | 12:20 | 2695.00 | +207.1 | +204.4 | +202.2 | +24.2 |
| 17 | 2012-06-20 | 12:35 | NQU2 | 2012-06-19 12:20 | 2616.75 | 12:20 | 2611.25 | -21.0 | -23.8 | -26.0 | -43.8 |
| 18 | 2012-08-01 | 14:15 | NQU2 | 2012-07-31 14:00 | 2640.25 | 14:00 | 2633.75 | -24.6 | -27.4 | -29.6 | -85.0 |
| 19 | 2012-09-13 | 12:35 | NQU2 | 2012-09-12 12:20 | 2786.50 | 12:20 | 2798.00 | +41.2 | +38.6 | +36.5 | +12.6 |
| 20 | 2012-10-24 | 14:15 | NQZ2 | 2012-10-23 14:00 | 2673.75 | 14:00 | 2659.00 | -55.3 | -58.0 | -60.2 | -70.2 |
| 21 | 2012-12-12 | 12:30 | NQZ2 | 2012-12-11 12:15 | 2689.25 | 12:15 | 2679.75 | -35.4 | -38.1 | -40.2 | -51.1 |
| 22 | 2013-01-30 | 14:15 | NQH3 | 2013-01-29 14:00 | 2738.25 | 14:00 | 2741.50 | +11.9 | +9.2 | +7.1 | -9.0 |
| 23 | 2013-03-20 | 14:00 | NQM3 | 2013-03-19 13:45 | 2761.00 | 13:45 | 2794.75 | +121.5 | +118.9 | +116.8 | -36.5 |
| 24 | 2013-05-01 | 14:00 | NQM3 | 2013-04-30 13:45 | 2879.50 | 13:45 | 2866.25 | -46.1 | -48.6 | -50.6 | -54.7 |
| 25 | 2013-06-19 | 14:00 | NQU3 | 2013-06-18 13:45 | 2992.00 | 13:45 | 2985.00 | -23.4 | -25.8 | -27.8 | -30.0 |
| 26 | 2013-07-31 | 14:00 | NQU3 | 2013-07-30 13:45 | 3071.75 | 13:45 | 3087.50 | +51.1 | +48.8 | +46.9 | -5.6 |
| 27 | 2013-09-18 | 14:00 | NQZ3 | 2013-09-17 13:45 | 3187.25 | 13:45 | 3185.50 | -5.5 | -7.8 | -9.6 | -14.8 |
| 28 | 2013-10-30 | 14:00 | NQZ3 | 2013-10-29 13:45 | 3384.25 | 13:45 | 3382.25 | -5.9 | -8.1 | -9.8 | -42.0 |
| 29 | 2013-12-18 | 14:00 | NQH4 | 2013-12-17 13:45 | 3469.50 | 13:45 | 3433.00 | -105.8 | -107.8 | -109.5 | -95.6 |
| 30 | 2014-01-29 | 14:00 | NQH4 | 2014-01-28 13:45 | 3487.75 | 13:45 | 3474.75 | -37.3 | -39.4 | -41.1 | +19.5 |
| 31 | 2014-03-19 | 14:00 | NQM4 | 2014-03-18 13:45 | 3698.50 | 13:45 | 3697.50 | -2.7 | -4.7 | -6.2 | -2.6 |
| 32 | 2014-04-30 | 14:00 | NQM4 | 2014-04-29 13:45 | 3563.50 | 13:45 | 3564.75 | +3.5 | +1.5 | -0.1 | +44.4 |
| 33 | 2014-06-18 | 14:00 | NQU4 | 2014-06-17 13:45 | 3782.00 | 13:45 | 3759.50 | -59.7 | -61.6 | -63.1 | -53.0 |
| 34 | 2014-07-30 | 14:00 | NQU4 | 2014-07-29 13:45 | 3967.75 | 13:45 | 3965.50 | -5.7 | -7.5 | -8.9 | -25.8 |
| 35 | 2014-09-17 | 14:00 | NQZ4 | 2014-09-16 13:45 | 4059.50 | 13:45 | 4057.00 | -6.2 | -7.9 | -9.4 | -7.3 |
| 36 | 2014-10-29 | 14:00 | NQZ4 | 2014-10-28 13:45 | 4079.50 | 13:45 | 4071.25 | -20.2 | -22.0 | -23.4 | -33.0 |
| 37 | 2014-12-17 | 14:00 | NQH5 | 2014-12-16 13:45 | 4142.50 | 13:45 | 4119.75 | -55.1 | -56.8 | -58.2 | +70.7 |
| 38 | 2015-01-28 | 14:00 | NQH5 | 2015-01-27 13:45 | 4190.25 | 13:45 | 4202.75 | +29.8 | +28.1 | +26.7 | -43.9 |
| 39 | 2015-03-18 | 14:00 | NQM5 | 2015-03-17 13:45 | 4366.25 | 13:45 | 4339.25 | -62.0 | -63.7 | -65.0 | -45.9 |
| 40 | 2015-04-29 | 14:00 | NQM5 | 2015-04-28 13:45 | 4523.75 | 13:45 | 4478.50 | -100.5 | -102.1 | -103.4 | -21.1 |
| 41 | 2015-06-17 | 14:00 | NQU5 | 2015-06-16 13:45 | 4450.00 | 13:45 | 4439.75 | -23.1 | -24.7 | -26.0 | -39.8 |
| 42 | 2015-07-29 | 14:00 | NQU5 | 2015-07-28 13:45 | 4546.50 | 13:45 | 4559.00 | +27.5 | +25.9 | +24.6 | -6.5 |
| 43 | 2015-09-17 | 14:00 | NQZ5 | 2015-09-16 13:45 | 4360.75 | 13:45 | 4386.50 | +58.9 | +57.2 | +55.9 | +37.2 |
| 44 | 2015-10-28 | 14:00 | NQZ5 | 2015-10-27 13:45 | 4621.75 | 13:45 | 4647.00 | +54.5 | +52.9 | +51.7 | +11.4 |
| 45 | 2015-12-16 | 14:00 | NQH6 | 2015-12-15 13:45 | 4617.50 | 13:45 | 4594.75 | -49.4 | -51.0 | -52.2 | -84.5 |
| 46 | 2016-01-27 | 14:00 | NQH6 | 2016-01-26 13:45 | 4231.00 | 13:45 | 4187.50 | -103.3 | -105.1 | -106.4 | -35.7 |
| 47 | 2016-03-16 | 14:00 | NQM6 | 2016-03-15 13:45 | 4354.25 | 13:45 | 4356.25 | +4.6 | +2.9 | +1.6 | +9.2 |
| 48 | 2016-04-27 | 14:00 | NQM6 | 2016-04-26 13:45 | 4442.75 | 13:45 | 4389.50 | -120.6 | -122.2 | -123.5 | -44.8 |
| 49 | 2016-06-15 | 14:00 | NQU6 | 2016-06-14 13:45 | 4402.00 | 13:45 | 4425.75 | +53.8 | +52.2 | +50.9 | -6.7 |
| 50 | 2016-07-27 | 14:00 | NQU6 | 2016-07-26 13:45 | 4652.75 | 13:45 | 4687.50 | +74.4 | +72.9 | +71.6 | -36.7 |
| 51 | 2016-09-21 | 14:00 | NQZ6 | 2016-09-20 13:45 | 4802.25 | 13:45 | 4801.75 | -1.0 | -2.6 | -3.7 | -40.0 |
| 52 | 2016-11-02 | 14:00 | NQZ6 | 2016-11-01 13:45 | 4739.50 | 13:45 | 4728.50 | -23.2 | -24.8 | -26.0 | -60.0 |
| 53 | 2016-12-14 | 14:00 | NQH7 | 2016-12-13 13:45 | 4955.75 | 13:45 | 4949.50 | -12.6 | -14.1 | -15.2 | +9.1 |

## Interpretation (per the frozen interpretation table)

**What this shows.**
* In 2010–2016 NQ, holding long over the 24 hours before scheduled FOMC statements earned **no premium**: −8 bp net
  per event.
* This is strong evidence against the published-size effect (the bound excludes 49 bp) and against any drift of
  about 15 bp or more net.
* The DEV result (AP-H08a, +40.9 bp gross, n = 22, 2017–2021) did **not** replicate on independent NQ data.
* The result is consistent with the post-publication decay reported in the literature, though this test cannot
  establish why.

**What it does not show.**
* The drift is not shown to be exactly zero: a small positive effect below about 9 bp net is not excluded.
* Nothing is shown about 2022 onward, about SPX/ES, or about other windows.

## Does it support further validation?

**No.** The frozen rule permits asking for VAL 2022–2023 only after a SUPPORTED result. **H-FOMC-IND is closed as
NEGATIVE.** Do not spend validation data or money on this hypothesis, and do not re-test variants (other windows,
instruments or subsets); that would be outcome-driven repackaging.

**Program status.** Per the reset report's fallback, Aurum now has **no remaining hypothesis with sufficient evidence
and power**: a **program-level NO-GO** for new intraday-edge experiments, pending any new mechanism the owner wishes
to propose.

## Reproducibility

| Item | Value |
|---|---|
| Frozen specification | `FOMC_SPEC.md` + `FOMC_AMENDMENT_1.md` (v1.1); freeze record `FREEZE_RECORD_FOMC.json` (53 hashes, all verified before the run) |
| Previous freeze record | `FREEZE_RECORD_FOMC_v1.0.json` (hash referenced) |
| Code | `run_fomc.py`, `fomc_test.py`, `fomc_events.py` (frozen) |
| Tests | 14 synthetic tests passing before the run; a synthetic end-to-end dry run of `main()` completed before approval |
| Input data | `NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst`, 34,265,811 bytes, SHA-256 `1aa81ebb…` (per `research/joint/fetch_log.json`) |
| Output | `fomc_results.json`, SHA-256 `9fc2361f…8268` |
