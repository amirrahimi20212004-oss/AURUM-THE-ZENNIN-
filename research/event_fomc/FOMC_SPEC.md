> **v1.1 note.** Release times, the exit definition, the published-size verdict and the power tables are superseded by
> `FOMC_AMENDMENT_1.md`. Where this text and the amendment differ, the amendment governs.

# H-FOMC-IND: Pre-FOMC Drift, Independent Historical Test. Frozen Specification v1.1 (2026-11-15; Amendment 1 applied: see `FOMC_AMENDMENT_1.md`, which takes precedence)

**Authority.** Owner message "design preparation only; do not execute". $0.

**Not done.** No FOMC-window return, control-window return or other outcome of this hypothesis has been computed. The
event audit (`fomc_events.py`) loads **volume and timestamps only**: prices are dropped on load. The power audit uses
**synthetic returns**.

**Status.** `run_fomc.py` refuses to run without `APPROVAL_FOMC_RUN.json`.

## 1. Independent power audit (`power_audit.py` → `power_audit.json`)

**What differs from the reset report's quick calculation:**
* the s.d. is re-estimated from two independent sources, with event-adjacent days removed;
* each event's costs come from its own price level;
* the analytic power uses the exact noncentral-t, not a normal approximation;
* a simulation applies **the exact frozen decision rule** (including max(iid, HAC) p-values, the year rule, the
  leave-two-out rule and stress costs) under fat tails, heteroskedasticity and within-year clustering.

**Sample.** **53 meetings verified** (§2): all scheduled statements 2010-06-07 → 2016-12-30, none excluded. Years:
2010 5, 2011–2016 8 each.

**Return s.d.: assumptions.** The primary window is 24 hours, from the clock time on the previous trading day to the
same clock time on the statement day.

| Source | Estimate | Notes |
|---|---|---|
| (a) 16:00 → 16:00 close-to-close returns, 2010–2016, all panel days **except** statement days and the day before and after (159 days removed) | **106.2 bp** | Same 24-hour span, different clock time |
| (b) √(mean 18:00 → 16:00 30-minute realised variance), same exclusions | **102.7 bp** | Omits 16:00–18:00, so slightly low |
| (c) Stress | 1.25 × (a) = **132.8 bp** | Crisis meetings, model error |

* The literature reports *lower* volatility before FOMC statements, so (a) is probably conservative.
* Per-event heteroskedasticity: σᵢ ∝ the ex-ante rv20 at each entry day (the first event, with < 10 sessions of
  history, gets the average).
* Shocks: Student-t(4) (fat tails) or normal.

**Costs.** Mean base 2.37 bp, stress 4.24 bp per event (0.725 / 1.30 NQ points at each event's price level).

**Analytic check** (exact noncentral-t, iid, mean-net effect):

| σ | Power at 15 bp | 20 | 25 | 30 | 37 | 49 bp (gross) | MDE 80% (net) |
|---|---|---|---|---|---|---|---|
| 102.7 | 0.22 | 0.34 | 0.48 | 0.61 | 0.78 | **0.95** | 35.5 bp |
| 106.2 | 0.22 | 0.33 | 0.46 | 0.59 | 0.76 | **0.93** | **36.7 bp** |
| 132.8 | 0.17 | 0.25 | 0.34 | 0.44 | 0.59 | 0.81 | 45.9 bp |

These reproduce the reset report's figures (0.95 / 0.51 / 37 bp) only approximately. **Its 0.51 at 25 bp was
optimistic**: it ignored costs and used a normal approximation.

**Simulation under the frozen rule** (20,000 replications per cell). The main scenario is S2: σ = 106 bp, t(4),
heteroskedastic. "Rejects" = primary p < 0.05.

| True gross effect | 0 | 15 | 20 | 25 | 30 | 37 | 49 bp |
|---|---|---|---|---|---|---|---|
| Primary rejects | 0.032 | 0.21 | 0.32 | 0.44 | 0.59 | 0.75 | **0.91** |
| **SUPPORTED_INDEPENDENT** | 0.023 | 0.17 | 0.27 | 0.39 | 0.53 | 0.71 | **0.90** |
| NEGATIVE (mean ≤ 0) | 0.56 | 0.20 | 0.12 | 0.07 | 0.04 | 0.01 | 0.00 |
| PUBLISHED_SIZE_EXCLUDED | 0.38 | 0.55 | 0.51 | 0.44 | 0.34 | 0.20 | 0.05 |
| **INCONCLUSIVE** | **0.04** | **0.08** | **0.09** | **0.10** | **0.09** | **0.08** | **0.05** |

**Robustness of the simulation:**

| Scenario | SUPPORTED at 49 bp | SUPPORTED at 25 bp | Size (SUPPORTED at 0) |
|---|---|---|---|
| S1 normal, homoskedastic | 0.92 | 0.41 | 0.03 |
| S3 RV-based σ | 0.91 | 0.39 | 0.02 |
| S4 year-common component τ = 10 bp | 0.89 | 0.39 | 0.03 |
| S5 τ = 20 bp (clustering) | 0.87 | 0.39 | **0.04** |
| S6 σ × 1.25 | 0.79 | 0.32 | 0.03 |

**Dependence and clustering.**
* Meetings are ≥ 5 weeks apart. Heteroskedasticity and t(4) tails change power by ≤ 0.02.
* A shared within-year drift component (τ = 20 bp, as large as the effect) lowers power by about 0.03 and raises the
  false-support rate from 0.023 to about 0.04, still below α.
* The primary p is the **larger** of the iid-t and Newey–West (lag 2) p-values.

**Design finding that changed the rule (before any data).**
* In the draft rule, **NOT_ECONOMIC (upper bound < 15 bp) is unreachable** at n = 53. The bound sits about 26 bp
  above the mean, so a mean that low is already NEGATIVE.
* With the draft rule, the probability of INCONCLUSIVE was 0.63 / 0.61 / 0.55 / 0.43 / 0.28 / 0.10 at 15 / 20 / 25 /
  30 / 37 / 49 bp.
* The frozen rule therefore adds **PUBLISHED_SIZE_EXCLUDED** (positive mean, but one-sided 95% upper bound < 49 bp).
  This is an informative negative against the literature's claim with a calibrated false-exclusion rate of 5% when
  the effect is truly 49 bp. INCONCLUSIVE falls to **0.04–0.10** at every effect size.

**What the test cannot do.** It **cannot separate 0 from 15–20 bp** (SE ≈ 15 bp). A true 15 bp effect is SUPPORTED
17% of the time, and its sample mean then exceeds 25 bp by chance. A SUPPORTED result is therefore historical evidence
consistent with a sizeable drift, not a precise estimate.

## 2. Event and data audit (`fomc_events.json`, `FOMC_EVENT_LIST.md`)

**Every one of the 56 scheduled 2010–2016 meetings is listed:** 3 OUT_OF_DATA_WINDOW (2010-01-27, 03-16, 04-28), **53
INCLUDED, 0 EXCLUDED**. Each includes date, press-conference flag, policy release time, volume-detected time, the time
used, entry and exit stamps, contract and expiry, volume share, roll-week flag and bar availability.

**Release times.**
* Documented policy: 14:15 ET through 2012, except press-conference meetings (2011-04 → 2012-12) at 12:30 ET;
  14:00 ET from 2013.
* Each is verified against a volume surge in the selected contract (volume only).
* 44 of 53 verified. The 9 unverified meetings use the **earlier** candidate, so a window can end early but never
  contain a release (details in `FOMC_EVENT_LIST.md`).
* Notably, **2013-01-30 was evidently still a 2:15 pm release**. The rule exits at 13:45 there.

**Data availability.**
* All 53 have a traded bar in the selected contract **exactly** at the entry and exit stamps (staleness 0).
* All 53 have the 09:30 bar for the intraday variant.

**Roll weeks.** 20 meetings fall 1–9 days before front expiry (every quarter-month meeting from 2013-06 onward
except 2016-09-21, plus 2010-12, 2011-03, 2011-12, 2012-03, 2012-09 and 2012-12; 2013-03-20 and 2016-09-21 fall after
that quarter's expiry). The frozen rule selects the next contract, which already
had 67–99% of the selection-day volume. No roll happens inside any window. DEV's AP-H08a had *excluded* such meetings;
here none are excluded.

## 3. Exact trading specification (frozen)

| Item | Definition |
|---|---|
| Event set | The 53 INCLUDED scheduled FOMC statements in `fomc_events.json` (hash-frozen) |
| Release time T | **Official** statement time per event (`time_used`, evidence class in `fomc_events.json`; Amendment 1) |
| **Exit timestamp** | T − 15 min on the statement day, uniformly (13:45 for 14:00; 14:00 for 14:15; 12:05 for 12:20; 12:15 for 12:30; 12:20 for 12:35) |
| **Entry timestamp** | The same clock time on the **previous trading day** (`entry_day`) |
| Entry / exit price | Close of the selected contract's last 1-minute bar starting in [ts − 6 min, ts − 1 min], i.e. the last trade by ts, at most 5 minutes stale. None → the event is unusable (reported) |
| Direction | **Long**, 1 contract |
| Contract | The outright with the largest total volume on the trading day before `entry_day`, among outrights expiring strictly after the statement date. The same contract at entry and exit. No rollover inside the window |
| Execution | Market orders at the stamped prices. Spread, slippage and fees are in the cost model; no fill uncertainty is modelled for 1 contract in NQ at these times |
| Costs per round turn | **Base 0.725 NQ points; stress 1.30 points** (Aurum standard), converted to bp at the entry price |
| Primary outcome yᵢ | 10⁴ · ln(P_exit / P_entry) − 10⁴ · cost_base / P_entry |
| Secondary S2 (intraday only, **explicitly secondary**) | Long from the 09:31 stamp (close of the 09:30 bar) on the statement day to the same exit stamp; base costs. No overnight hold |

## 4. Statistical design (frozen)

**Primary.**
* **H₀:** E[yᵢ] ≤ 0; **H₁:** E[yᵢ] > 0, over the usable events in chronological order.
* **Test statistic:** one-sample t of mean yᵢ. **p_primary = max(p_iid-t, p_Newey–West lag-2 t)**, both on t(n − 1),
  one-sided.
* **CI:** one-sided 95% upper bound = mean + t₀.₉₅,ₙ₋₁ · max(SE_iid, SE_HAC). Reported alongside: a moving-block
  bootstrap 95% CI (blocks of 4 consecutive meetings, B = 20,000), median, 5% trimmed mean, sign test.

**Verdict** (precedence order; any criterion unmet means no SUPPORTED):

| # | Verdict | Condition |
|---|---|---|
| 1 | INVALID | < 45 usable events, or any data-integrity check fails (`run_fomc.integrity`) |
| 2 | **SUPPORTED_INDEPENDENT** | All of the criteria below |
| 3 | NEGATIVE | Mean ≤ 0 |
| 4 | NOT_ECONOMIC | Upper bound < 15 bp (kept; almost unreachable at n = 53) |
| 5 | **PUBLISHED_SIZE_EXCLUDED** | **Gross**-mean upper bound (net bound + mean base cost) < 49 bp (Amendment 1) |
| 6 | INCONCLUSIVE | Everything else |

**SUPPORTED_INDEPENDENT requires all of:**
* p_primary < 0.05;
* mean ≥ 25 bp;
* ≥ 4 of 7 calendar years with a positive mean;
* the mean is still > 0 **after removing the two largest observations**;
* the stress-cost mean is > 0.

**Two largest observations.** They are removed for the leave-two-out criterion and reported by date with their
values. The primary mean keeps them; no winsorising.

**Secondary family (Holm, m = 2; does not affect the primary verdict):**
* **S1:** FOMC mean minus the mean of all non-FOMC control windows (Welch one-sided).
* **S2:** the intraday-only variant > 0 (one-sided t).

**Controls (descriptive):**
* **Non-FOMC:** the same rule and the 13:45 → 13:45 window on every trading day that is not a statement day, an
  entry day or the day after.
* **Random sets:** the share of 10,000 random sets of 53 non-FOMC windows with a mean ≥ the observed mean.
* **Economic-announcement placebo:** 08:15 → 08:15 windows before NFP/CPI releases. AP-H08b found the predicted null
  on DEV; reported, never used to rescue a result.

**Multiplicity.**
* One primary test.
* Within this experiment, the secondary family is Holm-adjusted.
* **Across Aurum's program, separate corrections do not control the overall false-discovery probability.**

## 5. Research independence

| Category | 2010–2016 status |
|---|---|
| **Used to develop, select or modify this hypothesis?** | **No.** The hypothesis comes from Lucca & Moench (2015) and Aurum's AP-H08a on **DEV 2017–2021** (40.9 bp gross, n = 22). The window (T − 15 min, 24 h) generalises AP-H08a's 13:45 cut for 14:00 statements to 2010–2016's 12:30 and 14:15 schedules, using the **official release schedule and volume timing only** |
| **Data not previously used for this hypothesis** | All 53 event windows, plus every control and placebo window. No FOMC-window return has ever been computed on 2010–2016 |
| **Data not previously used anywhere in Aurum** | **None.** The whole 2010–2016 NQ.FUT minute file was loaded and analysed for MMF, M-R2, the joint integrity gate, the MMF audit and the options Stage 0 forecasts. It is **not an untouched holdout** |
| **Already examined for other purposes, with overlap** | (1) **MMF**: squared close-to-close returns, 10:00–16:00 RV and range, including statement days; magnitudes only, no signed event-window mean. (2) **M-R2**: signed 15:00 → 15:00 next-session returns for every day, stored in `mr2/out_2010_2016/forecasts.csv`, including the day before each statement. That window overlaps the pre-FOMC window but also contains the announcement. Its results were summarised by Brier score and by an `event_next` flag, **never as a mean return around FOMC** (disclosed). (3) **The structural event audit** here: volume only |
| **Untouched data** | VAL 2022–2023 and the 2024–2026 holdout. Not accessed; not part of this experiment |

## 6. Reproducibility and freeze

**Code:**
* `fomc_events.py`: event audit; volume only; write-once.
* `fomc_test.py`: frozen analysis, the scalar and vectorised classifiers.
* `power_audit.py`: synthetic power.
* `run_fomc.py`: the gated single run.

**Tests.** `tests/test_fomc.py`, **11 synthetic tests pass** (`fomc_tests.log`):
* the schedule and press-conference parse;
* every verdict branch;
* the leave-two-out and year rules blocking outlier-driven or single-year support;
* batch = scalar classifier on 3,000 samples;
* size under the null;
* HAC;
* event returns on synthetic minutes;
* the stale/missing price rule;
* the run refusing without approval;
* the event file accounting for all 56 meetings;
* the runner's integrity check with mixed DST offsets.

**Data-integrity checks done now** (structural):
* 56 meetings accounted for;
* exit < release for all 53;
* contract expiry > statement for all 53;
* no window overlap;
* staleness 0.

**At run time,** before any inference: prices positive and on tick, and the same structural checks.

**Freeze.** SHA-256 of every file above, plus the minute-data file hash from `fetch_log.json`, in
`FREEZE_RECORD_FOMC.json`. `run_fomc.py` refuses on any mismatch.

## 7. Approval checkpoint

To execute once, the owner would create `APPROVAL_FOMC_RUN.json`. $0: held data only, with no unlock and no purchase.

**After a run:**
* the verdict is final;
* no window, contract, cost or criterion may change;
* a SUPPORTED_INDEPENDENT result is **historical** evidence only. It would justify asking whether to spend VAL
  2022–2023 (about 16 meetings, low power alone) on confirmation, **never trading**.
