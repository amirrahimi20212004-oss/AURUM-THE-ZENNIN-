# Market Movement Forecasting (MMF): Frozen Experiment Proposal v1.0 (2026-11-12)

**Status:** DESIGN, frozen for review. Not implemented, not run.
* **Spend:** $0. Free metadata quotes only (`data_audit.json`).
* **Simulation:** a synthetic power simulation (`power_sim.json`).
* **No market outcome was computed for this proposal.**

**Question.** Do point-in-time observable market conditions improve forecasts of later NQ movement beyond simple
volatility baselines, on data no Aurum study has used?

**Origin of the hypothesis.** Two **previously explored** findings on 2017–2021 DEV data. Neither is claimed as
validated:
* **AP-H23:** a long-memory realized-volatility model beat GARCH out of sample in 2020–21 (QLIKE 0.220 against 0.283).
* **S1 tail investigation:** before 10:00, vol_exp, or_width, relvol30 and |gap| correlated with the size of the
  10:00 → 15:55 move beyond rv20 scaling (ρ 0.15–0.31; Holm 0.032).

**Evaluation data.** CME NQ 2010-06 → 2016-12. It has never been used by any Aurum family, so this would be the
first **independent** evaluation of these mechanisms. Nothing from 2017–2021 counts as validation.

---

## 1. Sessions, timestamps and leakage control

**Sessions.**
* A session is the CME Globex trading day ending at 17:00 ET. Regular hours are 09:30–16:00 ET.
* A price "at time X" is the close of the 1-minute bar that starts at X − 1 minute (the Aurum convention).
* **Excluded:**
  * roll windows (the day before the second Thursday of the roll month to 8 days after; the DEV rule);
  * sessions with fewer than 380 regular-hours bars;
  * the 8 Databento-degraded days (2014-06-11 to 06-15 and 2014-09-22 to 09-25);
  * any target interval that spans a contract change.

**Two forecast origins:**

| Origin | Forecast time | Information used | Executable decision time |
|---|---|---|---|
| **A, daily** | 16:00:00 ET on session t−1, after the 15:59 bar closes | All bars starting before 16:00 on t−1 | 16:00 on t−1 (e.g. size the next session) |
| **B, intraday** | 10:00:00 ET on session t, after the 09:59 bar closes | All bars starting before 10:00 on t, and earlier sessions | An order at 10:00 fills on the open of the 10:00 bar plus 1 tick (for the later utility study only) |

**Targets.** All four are fixed now.

| ID | Origin | Target | Interval |
|---|---|---|---|
| **T1** | A | Absolute close-to-close move. Scored as variance: r_t² with r_t = log(C_t / C_{t−1}), C = the 15:59-bar close | (16:00 on t−1, 16:00 on t] |
| **T2** | B | Intraday realized variance: Σ of squared 5-minute log returns, 10:00 → 16:00 (72 returns). Sensitivity: 1-minute returns | [10:00, 16:00) on t |
| **T3** | B | Intraday high–low range: log(max H / min L) over bars 10:00 … 15:59 | [10:00, 16:00) on t |
| **T4** | B | Exceedance event: \|log(P₁₅:₅₅ / P₁₀:₀₀)\| ≥ 2 · σ_base,t, where σ_base,t = rv20_t · √356. rv20 is EX1's definition: the mean of the prior 20 sessions' standard deviation of 1-minute regular-hours log returns. P₁₅:₅₅ is the open of the 15:55 bar. This is the S1-tail definition. Sensitivities: thresholds 1.5 and 2.5 | 10:00 → 15:55 on t |

**Leakage control.**
* **Non-overlapping targets.** Each session contributes one interval per target. T1 intervals are adjacent and never
  overlap. T2–T4 lie inside one session.
* **Features use only data before the origin.** At origin B, or_width and relvol30 use 09:30–09:59 of t only. gap =
  open of t − the 15:59 close of t−1. vol_exp = RV of t−1 / rv20, where rv20 covers sessions up to t−1.
* **Walk-forward estimation.** Parameters are refit at the first session of each month. A refit uses only sessions
  whose target interval **ended** before the refit time (an embargo of one session for T1). The forecast for session
  t never uses session t's target.
* **Causal winsorising.** Features are clipped at their trailing-252-session 1st and 99th percentiles, computed before
  the origin.

**Tests required before any run** (synthetic data plus real timestamps):
* prefix invariance of every feature and forecast;
* future perturbation leaves forecasts unchanged;
* target intervals never overlap a feature window;
* refits never see the target being forecast;
* a planted incremental predictor is detected;
* a null predictor is not.

---

## 2. Models (a small number, chosen from development results; all frozen)

| ID | Model | T1 (origin A) | T2, T3 (origin B) | T4 (origin B) |
|---|---|---|---|---|
| **M0** | Historical unconditional | Expanding mean of r² | Expanding mean of the target (log mean for T3) | Expanding event rate |
| **M1** | Recent realized | Mean of the last 20 r² | Mean of the last 20 values of the target | Logistic on log(σ̂_M1 / σ_base) |
| **M2** | EWMA | λ = 0.94 on r² (RiskMetrics) | λ = 0.94 on the target's own past values | Logistic on log(σ̂_M2 / σ_base) |
| **M3** | **H23 specification** (AP-H23 code) | AR(5) on (1−L)^d log realized SD of the full-session 30-minute RV. d by GPH on the estimation window; sensitivity d = 0.401. Mapped to the close-to-close variance by an expanding QLIKE-optimal scale factor | The same specification on the target's own series: the 10:00–16:00 RV for T2, the log range for T3 | Logistic on log(σ̂_M3 / σ_base) |
| **M4** | **M3 + four S1-tail features** | **M4A** (only features known at 16:00 on t−1): log target = a + b·log ŷ_M3 + c·vol_exp | log target = a + b·log ŷ_M3 + c₁·vol_exp + c₂·log or_width + c₃·log relvol30 + c₄·log(1 + \|gap\| / median range) | Logistic on log(σ̂_M3 / σ_base) plus the same four features |

**Fitting rules.**
* **Variance forecasts** come from OLS on log targets with a lognormal correction, exp(fit + ½σ̂²ₑ). T3 is
  forecast on the log scale directly.
* **Estimation** uses an expanding window. The first forecast needs at least 504 eligible sessions; refits are
  monthly.
* **Features:** M4 uses exactly the four features named. No others are added, none is selected or dropped, and there
  are no interactions.

**Excluded, with reasons:**
* **HAR:** the source text (Corsi) was not accessed, and it would add a fifth comparison.
* **GARCH:** already beaten by M3 in development, and it is not requested.
* **Calendar and order-flow features.**
* **Any tuning of λ, the 20-session window or the 2σ threshold.**

---

## 3. Evaluation (frozen)

**Out-of-sample period.** From the first monthly refit after 504 eligible sessions (about mid-2012) to 2016-12-30.
That is about **1,000 sessions** for each target. The exact count follows from the rules and is reported; it is not
chosen.

### Loss functions and calibration

| Target | Primary loss | Secondary |
|---|---|---|
| T1 | QLIKE on the r² proxy (robust to proxy noise) | MSE on the log scale; Mincer–Zarnowitz (MZ) regression of log y on log ŷ (slope, intercept, R²) |
| T2 | QLIKE on RV | MZ; MAE |
| T3 | MSE of log range | MZ; MAE |
| T4 | **Brier score** | Log score; reliability over 10 bins; calibration slope and intercept (logistic recalibration); ECE; Brier decomposition into reliability, resolution and uncertainty |

### Inference (dependence-aware)
* **Diebold–Mariano** on daily loss differences, with Newey–West HAC: lag = ⌊4·(n/100)^(2/9)⌋, about 6. Sensitivity:
  lag 10.
* **Stationary block bootstrap** (mean block 10 sessions, B = 10,000) intervals for every loss difference and skill
  score. Effective sample size is reported.

### Multiplicity

| Family | Contrasts | Holm |
|---|---|---|
| **Primary** | **M4 against M3** on T1 (M4A), T2, T3 and T4 | One-sided, Holm m = 4, α = 0.05 |
| **Secondary** (does H23 replicate on new data?) | M3 against M2 and M3 against M1 on T1–T3 | Holm m = 6 |
| **Descriptive** | Everything else: M0 comparisons, by year, by volatility tercile, threshold and return-frequency sensitivities | — |

### Minimum improvement that justifies further research (frozen)

| Target | Required |
|---|---|
| T1–T3 | Primary Holm p < 0.05, **and** loss reduction against M3 of at least **5%**, **and** MZ slope of M4 between 0.8 and 1.2, **and** improvement positive in at least **4 of the 5** full out-of-sample years (2012-H2 counted with 2013) |
| T4 | Holm p < 0.05, **and** Brier skill against M3 of at least **0.01**, **and** calibration slope between 0.7 and 1.3 |

**Why 5%.** It is about a quarter of the H23-against-GARCH gap seen in development (22%). A smaller gain would not
change any downstream decision.

### Decision
* **GO to the economic-utility experiment (§5)** only if **T2 or T3** meets every requirement. T4 cannot drive a GO:
  it is underpowered (§4).
* **STOP** otherwise. The result is documented and the mechanism enters the knowledge base as not supported on
  2010–2016.
* **Secondary.** If M3 does not beat M2 on T1–T3, H23 is reported **not replicated**. The primary M4-against-M3 test
  still stands; M4 against M2 is reported descriptively.

---

## 4. Statistical power (synthetic; `power_sim.py` / `power_sim.json`)

**Simulation setup.**
* 480 estimation days and 1,000 evaluation days; 400 replications.
* Persistent baseline volatility, an unpredictable daily volatility shock (sd 0.35), and RV measurement noise (0.35).
* A predictable component known only to M4, with one-sided DM at α = 0.0125.

| Incremental predictability (ρ with \|scaled move\|) | Power, T2-type QLIKE | Mean QLIKE gain | Power, T4 Brier | Brier skill |
|---|---|---|---|---|
| 0.05 | 0.45 | 2% | 0.01 | 0.000 |
| 0.09 | **0.96** | 9% | 0.11 | 0.001 |
| 0.13 | 1.00 | 18% | 0.22 | 0.007 |
| 0.18 | 1.00 | 28% | 0.29 | 0.013 |
| 0.26 | 1.00 | 49% | 0.44 | 0.034 |
| 0.33 | 1.00 | 64% | 0.60 | 0.061 |

**What the power numbers mean.**
* **T2 (and T3, a similar design) is well powered.** For an incremental ρ of at least about 0.09 it is above 95%.
  The development single-feature ρ was 0.15–0.31, but the *incremental* part beyond M3 will be smaller: vol_exp
  overlaps with the long-memory model. So realistic power is somewhere between 45% and 100%.
* **T1** (the noisy r² proxy, origin A, one feature) has much lower power. From AP-H23's published Diebold–Mariano
  statistic (sd of the daily QLIKE difference about 0.35), n = 1,000 detects only about a 14% relative QLIKE
  improvement.
* **T4 is underpowered** (22–44% at plausible effects). It is reported, but it cannot drive the decision.
* **These figures are optimistic:** the simulated baseline knows its volatility component exactly.

---

## 5. Economic-utility experiment (separate, later; only after a GO; its own preregistration)

**Better movement forecasts do not imply profits.** The utility experiment asks whether M4's forecast adds
**dollars** over the **same rules driven by M2 (EWMA)**. That isolates the forecast's own value.

**Candidate uses:**

| ID | Use | Comparisons |
|---|---|---|
| U1 | Volatility-scaled stops and targets for S1 and S3 | Fixed-point versions |
| U2 | Strategy selection by forecast move size: S1 (breakout) when the forecast is high, S3 (reversion) when low | Each strategy unconditionally; equal mix; random frequency-matched selection |
| U3 | Inverse-forecast-volatility sizing for a fixed exposure | Fixed size |

**Metrics.**
* Net result after base and stress costs, Sharpe ratio, maximum drawdown, 5% expected shortfall, turnover.
* A deflated Sharpe ratio accounting for the number of uses tried.

**Data.** It cannot be judged on the data that produced the GO. It needs CME VAL 2022–2023 (about $2.56 at the
earlier quote; never used for the EX1 or academic-pilot families; the once-per-batch VAL rule applies), or paper
forward data. The holdout is used only as the programme rules allow.

---

## 6. Data requirements and cost (free metadata audit, 2026-11-12; `data_audit.json`)

**Coverage.**
* GLBX.MDP3 data starts on 2010-06-06 for every OHLCV schema.
* From 2010-06-06 to 2016-12-31 there are 2,050 available days and **8 degraded** days.
* Everything the design needs comes from 1-minute OHLCV: regular-hours and full-session bars, volume, the 30-minute
  RV for M3, and the opening range.
* No calendar, options or order-flow data is needed.

| Data, 2010-06-06 → 2017-01-01 | Records | Quote |
|---|---|---|
| **ohlcv-1m NQ.c.0** (calendar front month: the same feed and rules as the held DEV) | 2,040,902 | **$7.4509** |
| ohlcv-1m NQ.v.0 (volume roll) | 2,105,816 | $7.6879 |
| ohlcv-1m NQ.FUT (all contracts) | 2,478,045 | $9.0468 |
| ohlcv-1h NQ.c.0 | 39,423 | $0.3907 |
| ohlcv-1d NQ.c.0 | 2,028 | $0.0201 |
| Consistency check: the held DEV with the same query | 1,640,351 | $5.9886 (equal to the amount paid on 2026-11-08) |

**Recommended purchase:** ohlcv-1m **NQ.c.0**, **$7.45**. Approval cap: **$8.00**. The quote is repeated
immediately before purchase and must not exceed the cap. Download in one request; the guard rejects anything outside
the window.

**Shared-data note.**
* M-R2 (preregistered, never purchased) planned to use 2010–2016 hourly NQ.FUT as its discovery set.
* If both go ahead, this purchase could serve M-R2 too, through hourly bars aggregated from the 1-minute data. That
  needs an M-R2 amendment.
* The ledger would record that one slice serves two different mechanism families:
  * MMF: move size;
  * M-R2: direction.

---

## 7. Stopping rules and integrity gates
1. **Before purchase:**
   * owner approval of the purchase and of this frozen proposal;
   * re-quote at or below $8.00;
   * the implementation and its synthetic tests (§1) committed and passing **before** the data is downloaded.
2. **After download, before any target is computed:**
   * record count within 1% of the quote;
   * OHLC sanity checks;
   * roll mapping checked as in E1-R1;
   * degraded days excluded.

   **If any check fails:** stop and report.
3. **One run.** No model, feature, threshold or metric changes after outcomes.
4. **Defects.** A genuine implementation defect stops the run and is documented, with owner approval before any fix
   (C2 precedent).
5. **Decision** by §3. No further MMF experiment on 2010–2016 after the run: that slice is then used for this family.

---

## 8. Go / no-go recommendation for review

**Recommendation: GO, to request approval of the $7.45 purchase and then implement.**

**Reasons:**
1. **Independent data.** It is the first genuinely independent evaluation of two development findings, on a decade
   with different regimes from 2017–2021 (2011, 2015 and 2016 sell-offs, and calm 2013–14).
2. **Power.** The central target (T2, intraday RV) is well powered for realistic incremental effects.
3. **Low cost**, and the result is informative either way:
   * **positive:** a validated volatility-forecasting input for risk and strategy selection;
   * **negative:** it closes the S1-derived feature hypothesis.
4. **No trading claim depends on it.** Utility is tested separately, on other data.

**What would make it NO-GO:**
* The owner prefers to keep 2010–2016 untouched for M-R2 alone.
* Or the owner judges the expected utility too remote. A volatility forecast is an input, not an edge.
