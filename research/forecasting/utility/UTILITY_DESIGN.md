# MMF Economic Utility Experiment: Design (U-MMF v0.1, not frozen, not run)

**Status.** Design only. $0 spent. No utility outcome has been computed on any data. The power study uses
**synthetic returns**: the forecast errors are the real, already-reported 2010–2016 MMF T2 forecast errors, but no
real price path enters it (`power_utility.py`, `power_utility.json`).

**Question.** Does MMF's better T2 forecast (10:00–16:00 realised variance) produce better *decisions*, measured in
money and risk, than an EWMA forecast or no daily forecast? The answer must keep forecasting skill separate from
trading profitability.

## 1. Policy (identical in every arm)

**Opportunities.** Every MMF-eligible DEV session, 2017-04 to 2021-12. Eligibility follows the frozen MMF rules:
roll windows excluded, ≥ 380 RTH bars, `prev_ok`, features available. That is about 930–960 sessions.

**Entry.** Market at 10:00 ET, at the close of the 09:59 bar.

**Direction (fixed, outside the comparison).**
* **OD10, primary.** sign(C09:59 − O09:30): the opening-drive rule B1 from the S1-tail study. No trade if the drive is
  0. It is DEV-derived, so its mean is optimistic, but every arm shares it.
* **RD, control.** Random direction with frozen seeds (200 draws). It isolates the risk channel, since the expected
  edge is 0.
* **LONG, robustness.** Always long.

**Exit.**
* **U1 (primary family):** time exit at the 15:55 bar open; no price stop.
* **U2 (secondary family):** U1 plus a protective stop at 1.0·σ̂ₜ from entry, filled at the stop with 1 tick of extra
  slippage. The stop rule is identical in every arm; its width scales with the arm's forecast.

**Size.** qₜ = R / (σ̂ₜ · Pₜ · $20) contracts, where σ̂ₜ is the forecast sd of the 10:00→15:55 log return and Pₜ is the
10:00 price.
* R = 0.5% of the account K per session (equal ex-ante 1σ risk).
* Identical cap for every arm: qₜ ≤ 3 × arm A's qₜ.
* Analysis uses fractional contracts. Integer-MNQ rounding with K = $250k is reported as a realism check.

**Costs.** Per contract round turn: **base 0.725 NQ points, stress 1.3 points** (the Aurum standard), plus 1 tick on
stop fills.

## 2. The three comparisons: only σ̂ₜ differs

| Arm | σ̂ₜ (forecast sd of 10:00→15:55) | Daily volatility information |
|---|---|---|
| **A** constant risk | median realised sd of the trailing 252 eligible sessions (slow level only) | none |
| **B** EWMA | √(M2 T2 forecast · 71/72); EWMA λ = 0.94 of the 10:00–16:00 RV | past sessions' RV |
| **C** MMF | √(M4 T2 forecast · 71/72); H23 plus 10:00 opening features | past RV plus the opening 30 minutes |

Descriptive decomposition arms (not tested): **C-M5** (EWMA + features), which isolates the opening information
given EWMA, and **C-M3** (H23 alone), which isolates long memory.

**Forecast production on DEV.**
* The **frozen** MMF code (`mmf_data`, `mmf_models`; unchanged hashes) is run walk-forward on one panel: 2010-06 →
  2016-12 (the joint data, used **only as training history**) followed by 2017-04 → 2021-12 (DEV, NQ.c.0).
* Only DEV sessions are scored.
* The 2017-Q1 gap is handled at $0 by a 20-session feature warm-up. Alternatively it can be filled for $0.38, which
  needs approval.
* One new piece is needed: an adapter mapping NQ.c.0 bars to contract identity by the expiry calendar, so that the
  frozen `prev_ok` and contract-change rules apply. It needs its own tests and an integrity gate, including checks
  that c.0 rolls exactly as the calendar-front rule.

## 3. Exposure normalisation (frozen before any outcome)

**Why level normalisation is needed.** In the power study, the arms' forecast *levels* drove the raw comparison, not
their skill:
* with zero edge, raw C beats A by +1.9 points of account per year at γ = 10, simply because A runs more realised
  risk;
* the oracle forecast loses to EWMA under raw levels.

A systematically high forecast trades smaller and looks "safer". That is the case where lower volatility would be
mistaken for value.

**N1, primary (ex ante, point in time).** Equal ex-ante risk R per session, together with a **level calibration
applied identically to every arm**:
* σ̂ₜ ← σ̂ₜ × median over the trailing 252 completed eligible sessions of (|realised 10:00→15:55 log return| / σ̂ₛ) ÷
  0.6745;
* this uses only sessions whose returns ended before t;
* every arm then targets the same average realised risk, and only the day-to-day *allocation* of risk differs.

**N2 (descriptive).** Each arm rescaled ex post to the same realised daily P&L sd, which is the classic
volatility-timing comparison. Under N2 the CER difference equals the difference in mean net return.

**N3 (descriptive).** Equal average gross notional.

**Value rule.** Value counts only if it appears under N1 **and** does not reverse under N2. Lower volatility or a
higher Sharpe ratio is not counted as value on its own.

## 4. Endpoints

**Primary endpoint (one test).**
* **ΔCER(C − B)** under U1/OD10/N1 at base costs.
* CER = 252 × (mean daily account return − γ/2 × variance), with γ = 10. The account return is net P&L divided by K.
* Reported as percentage points of account per year, with its mean-return and variance components shown
  separately.

**Secondary family (Holm, m = 4):**
* ΔCER(C − A);
* ΔCER(B − A);
* ΔES97.5 of daily loss (C vs B);
* Δ maximum drawdown (C vs B).

**Descriptive (not tested):**
* net return, Sharpe and Sortino;
* worst day, 1% VaR and ES;
* exposure (mean and p95 leverage), turnover (Σ|q|·P / K), and cost drag;
* U2 stop-out frequency, compared with the Brownian benchmark of about 32% for a 1σ stop;
* capital efficiency: the net return available at a fixed ES97.5 budget of 1.5% of K;
* everything by year and by regime: rv20 terciles (trailing), 20-day trend sign, drawdown state.

**Translation metric** (labelled *forecasting skill in policy units*, **not** economic value): the dispersion of
zₜ = rₜ / σ̂ₜ, i.e. sd(log|z|) and mean(z²) − 1. It shows whether the forecast skill reaches the position.

**Sensitivities:** γ ∈ {2, 25}; stress costs; RD and LONG directions; integer MNQ.

## 5. Tests, minimum effect, stop conditions

**Tests.**
* Primary: one-sided H₁: ΔCER > 0.
* Stationary bootstrap of the daily series, mean block 10, B = 10,000, giving a 95% CI and p; cross-checked with the
  HAC t of the daily utility contributions (lags 6 and 20).

**Minimum economically meaningful improvement (MEI).** ΔCER ≥ **0.50 points of account per year**. That is about 6%
of the policy's roughly 8% annual risk budget, and well above the annual cost of running the forecast.

**GO conditions** (all required):
* primary one-sided p < 0.05;
* point estimate ≥ MEI;
* C's mean net return no lower than B's by more than 0.25 points per year;
* the sign survives stress costs and the N2 normalisation;
* at least 3 of 5 years positive (2017 is April–December);
* no single year contributing more than 60% of the gain.

**STOP** if any of these fails. A positive point estimate that falls short is reported as **INCONCLUSIVE** and is not
promoted.

**Integrity stops (before any outcome).**
* Adapter or integrity gate failure.
* The DEV forecasting pre-check: M4 must beat M2 on T2 QLIKE on DEV. This is descriptive, but a failure stops the
  utility analysis, because no economic channel could exist.
* Any hash mismatch.

## 6. Statistical power (synthetic returns; real forecast errors)

**Setup.** About 930 sessions, 1,000–2,000 simulations, Student-t(5) shocks, block resampling (20-session blocks) of
the real (y, M2, M4) triples.

| Scenario (U1, N1 level-normalised) | Mean ΔCER(C − B), pts/yr | Sampling sd | Power (one-sided 5%) | P(estimate ≥ MEI) |
|---|---|---|---|---|
| Edge 0 (pure risk channel) | +0.62 | 1.20 | **12%** | 52% |
| Edge 0.05 σ per trade | +0.42 | 1.14 | **9%** | 45% |
| Edge 0.10 σ per trade | +0.06 | 1.13 | **5%** | 34% |
| Oracle forecast vs B, edge 0 (upper bound) | +1.45 | about 1.2 | about 30% (normal approximation, not simulated) | — |

**With stops (U2).** C does not beat B in expectation: −0.24 points per year, with stop rates about 28% vs 29%.

**Raw levels without normalisation.** The effects are smaller still (−0.06 to +0.24 points), and the comparisons are
confounded by exposure level.

**Sample needed for 80% power** at the expected effect: about **42,000 sessions** (level-normalised), or about
480,000 (raw), against roughly 930 available.

**Why so little.** The realised 10:00–16:00 variance is mostly irreducible noise around its forecastable part (MZ R²
about 0.57 in logs). A 13% QLIKE gain moves the policy's realised risk by only about 1–7%. Risk-targeting value is
second-order in forecast accuracy, and directional edge interacts with sizing only through a small Jensen effect.

## 7. Expected information gain

**From the A/B/C sizing test: low.** At any plausible effect it will almost surely end **INCONCLUSIVE**: power is
5–12%, and P(estimate ≥ MEI) is 34–52% whether or not the effect exists.
* A "GO" would carry a high false-positive share.
* A "STOP" would not rule out the MEI.

**What is informative at $0 on DEV:**
* the translation metric (zₜ dispersion), which has high power because it is the forecasting result in policy units;
* the U2 stop-out calibration;
* descriptive effect sizes with honest intervals.

These tell us whether the forecast skill *reaches* the position, not whether it pays.

## 8. Data and costs

| Use | Data | Cost |
|---|---|---|
| DEV utility estimation | NQ.c.0 1-minute 2017-04 → 2021-12 (held) + `market_cme_dev.pkl` (1,163 sessions) | **$0** |
| MMF training history | NQ.FUT 1-minute 2010–2016 (held; used once already, so **training only**, never a holdout again) | $0 |
| 2017-Q1 continuity (optional) | NQ.FUT 1-minute 2017-01-01 → 2017-04-03 | **$0.38** (quote; 102,948 records) |
| Independent confirmation (later; VAL must be unlocked by the owner) | CME NQ.FUT 1-minute 2021-12-26 → 2024-01-01 | **$3.79** (quote; 1,037,057 records) |
| Alternative confirmation | NQ.c.0 1-minute, same window | $2.59 (quote) |

All quotes are free metadata calls (`data_quotes.json`); nothing was purchased.

**Independent data.** The LSE 2022+ continuous series is held locally but protected, and it differs from CME in
contract handling. The 2024–2026 holdout stays locked. The **only genuinely independent confirmation window is VAL
2022–2023**, and it has about 500 eligible sessions, so the power table applies with even less power. Spending it on
this test would use up Aurum's last pre-holdout independent window for very little information.

## 9. Multiple testing

* One primary test (α = 0.05 one-sided).
* Secondary family Holm m = 4; everything else descriptive.
* This experiment would add a fourth family to the programme. **Separate familywise corrections do not control the
  overall false-discovery probability across MMF, M-R2 and U-MMF.**

## 10. Recommendation

**NO-GO for running A/B/C as a confirmatory economic test**, on DEV or VAL. The design is valid and fair, but the
study cannot answer its question at the available sample sizes (power ≤ 12%, about 42,000 sessions needed).

**Conditional GO ($0, DEV only, labelled estimation, not confirmation).** If the owner wants the mechanics checked:
* build the adapter and freeze this design (v1.0) with hashes;
* run once on DEV, and report the translation metric, the stop calibration and the descriptive A/B/C effects with
  CIs;
* make no promotion and spend no VAL.

**Better use of MMF's demonstrated skill: a discrete decision with more leverage, designed separately.** The S1-tail
study found that S1's P&L is earned on large-move mornings, and that move size is predictable from the same opening
features. A forecast-gated *participation* rule (trade only when predicted move ≥ threshold) can change outcomes far
more per unit of skill than continuous sizing can. It needs its own preregistration, power study and owner approval.

**Classification.** MMF is a **forecasting component with demonstrated, independent out-of-sample skill**. Its
**economic value is unproven and, for continuous sizing, likely too small to detect**. It must not be promoted to any
trading or deployment role on the basis of the forecasting result.
