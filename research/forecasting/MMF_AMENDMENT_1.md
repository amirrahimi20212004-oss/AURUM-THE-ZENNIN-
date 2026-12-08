# MMF Amendment 1: Joint-Preflight Amendments (before any download) (2026-11-12)

**Base.** `MMF_PROPOSAL.md` v1.0 (commit `fe5a48c`). It is preserved unchanged. This amendment supersedes it only
where stated. No market data was downloaded or examined; no outcome was computed.

## A. Data source (joint plan)
* **Data:** CME **NQ.FUT ohlcv-1m** (every outright), shared with M-R2, replacing NQ.c.0 ohlcv-1m.
* **MMF's series:** MMF uses the **calendar-front** series reconstructed by `research/joint/jdata.calendar_front`.
  * The rule is Databento's c.0 rule as observed on DEV (`e1/cme_rebuild.json`): the nearest expiry on or after the
    trading day, so the expiring contract stays front through its expiry Friday.
  * Every DEV-identical definition therefore carries over.
* **Contract changes:** a session whose prior session is on another contract gets no prior-day features (the E1
  rule).
* **Roll windows:** excluded as before.
* **Why the volume-roll series was not used:** if the owner keeps the $8 cap and buys NQ.c.0 instead, MMF is
  unaffected. NQ.v.0 (volume roll) is **not** used: see `research/joint/JOINT_PLAN.md` §3.

## B. Timing fix (a v1.0 leak, caught by writing the timing table as code)
* **The leak.** v1.0 specified M3's input for **T1** on the full Globex session, which ends at 17:00 ET on d−1. That
  is after origin A (16:00 ET on d−1).
* **The fix.** The T1 H23 input series is realized variance over **18:00 (d−2) → 16:00 (d−1)**: 44 thirty-minute
  returns.
* **Every MMF input now has a frozen availability time** in `mmf_spec.py`. The tests assert:
  * known ≤ origin ≤ target start;
  * target intervals never overlap;
  * refits see only targets that ended before the refit.

## C. Baselines (owner item 5)

| ID | Model | Status | Justification |
|---|---|---|---|
| M0 | Historical unconditional | Unchanged | — |
| M1 | Recent realized (20 sessions) | Unchanged | — |
| **M1b** | Previous-session value of the same target | **New**, descriptive | Persistence floor: the simplest forecast a trader has |
| M2 | **EWMA**, λ = 0.94 | Unchanged | Requested |
| M3 | **H23** long-memory specification | Unchanged (with the timing fix) | Requested |
| M4 | M3 + the four opening features | Unchanged | — |
| **M5** | **Simple point-in-time regression: EWMA (M2) + the same opening features as M4.** For T1, only vol_exp is known at origin A | **New, primary** | Requested: the feature effect measured against the simplest volatility anchor, so the result does not depend on H23 |
| **HAR** | log RV_t = a + b₁ log RV_{t−1} + b₂ log mean(RV, t−5..t−1) + b₃ log mean(RV, t−22..t−1), fitted walk-forward like M3 | **New**, descriptive | The standard realized-volatility benchmark. Defined here in full; this is not a reproduction of a paper text Aurum has read |

**M5 fitting.** The same functional form and fitting rules as M4, with log ŷ_M2 in place of log ŷ_M3.

## D. Primary family (supersedes v1.0 §3)

| Family | Contrasts | Holm |
|---|---|---|
| **Primary** | M4 vs M3 and M5 vs M2, each on T1–T4 | **m = 8**, one-sided, α = 0.05 |
| Secondary: does H23 replicate? | Unchanged | m = 6 |
| Descriptive | M0, M1b, HAR, years, terciles, sensitivities | — |

The full ledger is in `research/joint/JOINT_LEDGER.csv` (SHA-256 recorded in the joint plan).

## E. Windows (corrects a v1.0 error; `research/joint/windows.json`)
* **The error.** v1.0 said "out of sample from about mid-2012, about 1,000 sessions". With v1.0's own burn-ins
  (252-session winsorisation history plus 504 training sessions, after roll and degraded exclusions) the start is
  actually 2013-11-14, with **680** sessions.

**Amended burn-ins.**
* Winsorisation and feature history: a **minimum of 126** sessions (trailing window up to 252).
* Minimum training: **378** eligible sessions (as M-R2). Refits stay monthly.

**Resulting windows.**

| Item | Value |
|---|---|
| Calendar sessions 2010-06-07 → 2016-12-30 | 1,656 |
| Roll-window sessions excluded | 216 |
| Degraded sessions excluded | 7 |
| **Eligible sessions** | **1,436** |
| Out of sample | **2012-09-27 → 2016-12-30: 932 sessions** (2012: 56, 2013: 220, 2014: 216, 2015: 220, 2016: 220) |

Early closes (fewer than 380 regular-hours bars) and contract-change sessions remove an estimated 20–30 more.

**Effective sample size.** Reported per contrast from the autocorrelation of the loss differences. The design
assumes about **900** sessions.

**Year rule.** "Improvement positive in at least **3 of the 4** full out-of-sample years, 2013–2016, with 2012-Q4
counted with 2013." This replaces "4 of 5", which assumed the erroneous window.

## F. Conservative power, and the smallest relevant improvement (owner item 8; `research/joint/power_conservative.json`)

**Synthetic setup:**
* the baseline sees its own volatility only with log-error sd 0.20;
* the unpredictable daily volatility shock has sd 0.40 and AR(1) persistence 0.3;
* RV measurement noise sd 0.50;
* 378 estimation and 900 evaluation sessions;
* α = 0.05/8.

| Expected QLIKE gain (T2-type) | Implied ρ | Power, T2 | Power, T4 (Brier) |
|---|---|---|---|
| 0.7% | 0.04 | 0.09 | 0.02 |
| 3.3% | 0.09 | 0.42 | 0.06 |
| **7.8%** | **0.13** | **0.81** | 0.12 |
| 12.8% | 0.17 | 0.93 | 0.20 |
| 25% | 0.25 | 0.99 | 0.34 |
| 38% | 0.32 | 1.00 | 0.44 |

### Smallest economically relevant forecast improvement (frozen): **5% loss reduction against the anchor model** on T2 or T3

**Rationale.**
* **Decision use.** Any decision use (volatility-scaled stops, size, or breakout-versus-reversion selection) depends
  on the forecast error of log variance. QLIKE is about half the mean squared error of log variance for small errors.
* **Size of the effect.** A 5% QLIKE reduction is roughly a 5% reduction in that error variance.
* **Relative to development results.** In development, H23 beat GARCH by 22% and RiskMetrics by 39%. 5% is a
  quarter or less of those gaps.
* **This is a programme convention, not a derived economic value.** The dollar value of a given forecast gain is
  exactly what the separate utility experiment measures. With one-contract positions, a sizing use only matters
  through discrete decisions: trade or not, breakout or reversion, and the stop distance. 5% is the smallest gain
  judged worth that experiment's cost and data. Any GO is still only a GO to test utility.

**Power at that minimum.** Interpolating the table, 5% has **about 55–60% power** under these conservative
assumptions, and about 8% is detectable with 80% power. **The test can miss a real but marginal improvement.**

**Interpretation of a STOP:** "not shown above about 8%", not "no improvement".

**T4 remains underpowered** (≤ 44%) and cannot drive a GO (v1.0 rule unchanged).

## G. Unchanged
Targets T1–T4, losses, calibration measures, the Diebold–Mariano / HAC and block-bootstrap inference, the GO rule
other than the year count, the economic-utility design, and the stopping rules.
