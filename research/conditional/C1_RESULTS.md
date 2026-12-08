# Pilot C1: EX1 Intraday Family, Results (2026-11-12)

**What was run**
* **Run:** once, at frozen commit `fccb4f1` (`C1_SPEC.md`), under `APPROVAL_C1.json`.
* **Data:** CME NQ DEV 2017-04 → 2021-12 only. $0. No VAL or holdout.

**Provenance**

| Item | File |
|---|---|
| Results | `out/c1_results.json` (SHA-256 in `out/logs/c1_results.sha256`) |
| Run log | `out/logs/c1_run.log` |
| Pre-run tests (29 passed) | `out/logs/pre_run_tests.log` |
| Frozen-code hashes | `out/logs/frozen_code_sha256.txt` |
| Ledger | `conditions_ledger.csv`: 219 rows (16 prespecified, 201 exploratory, 2 chronological checks) |
| Post-run descriptive summary | `out/c1_overall.json` |
| Exploratory log | `out/c1_exploratory_log.json` |
| Mechanism registry | `mechanism_registry/CM-EX1-*.json` |

**Evidence status.** Everything here is **development evidence** on data explored by many earlier tests. Nothing is
independently validated.

---

## 1. Headline
* **All 16 prespecified conditions are `NOT_SUPPORTED`.** None reaches significance in its hypothesised direction;
  the smallest pilot Holm p is 1.00.
* **Three conditions point the opposite way to their hypothesis:**

  | Condition | Difference (pts/trade) | 95% interval | Reversed one-sided raw p |
  |---|---|---|---|
  | S1 after a trend-efficient prior day (C1-S1-d) | −10.7 | [−19.9, −1.8] | 0.011 |
  | S1 on high opening volume (C1-S1-a) | −8.6 | [−17.0, +0.2] | 0.028 |
  | S2 after a strong first half hour (C1-S2-b) | −4.2 | [−8.3, −0.1] | 0.022 |

  These directions were not hypothesised. Across the 52-test family none would survive correction. They are logged
  as `OBSERVED_CORRELATION` only.
* **The exploratory scan found one rediscovery, and it failed.** S4 in a high-volatility tercile gained +11.9
  points per trade in 2017–2019 (92% of it from 2018). In 2020–2021 it was **−6.7** [−20.4, +8.0].
* **No profitable or losing period in any strategy exceeds what re-timed sessions produce by chance** (20- and
  60-session scan statistics).

---

## 2. Overall net performance (descriptive, base EX1 costs; from `out/c1_overall.json`)

| Strategy | Trades | Net pts per trade | Gross | Cost | Stress net | Win rate | Median | 5% expected shortfall | Excl. 2020 | Excl. Feb–Jun 2020 |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 ORB | 945 | **+0.55** | +1.30 | 0.75 | −0.03 | 33% | −15.4 | −85.3 | +0.18 | +0.16 |
| S2 momentum | 967 | **−1.05** | −0.30 | 0.75 | −1.63 | 48% | −0.7 | −67.0 | −2.23 | −2.11 |
| S3 VWAP reversion | 1,411 | **−2.61** | −1.96 | 0.65 | −3.18 | 43% | −10.0 | −56.6 | −3.07 | −2.85 |
| S4 gap fade | 599 | **+1.15** | +1.84 | 0.69 | +0.58 | 41% | −10.6 | −90.2 | +1.72 | +1.35 |

**Cost sensitivity.**
* The break-even extra cost per trade equals the net mean: +0.55 (S1) and +1.15 (S4). Both are about one to two
  ticks.
* S1 turns negative at stress costs, and S4 stays barely positive.

**Statistical uncertainty.** The strategies' published intervals all include zero (EX1). C1 confirms the same picture
on all 2017–2021 trades.

### Mean net points per trade by year (descriptive)

| | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| S1 | +0.55 | −2.57 | −1.22 | +1.92 | +4.02 |
| S2 | −0.50 | +0.64 | −1.14 | +3.43 | −7.34 |
| S3 | −1.92 | −2.87 | +0.41 | −0.72 | −7.50 |
| S4 | +1.35 | **+8.57** | −0.50 | −1.24 | −2.62 |

---

## 3. Prespecified conditional results (A)

**Definitions.**
* **Difference:** net points per trade when the condition holds, minus when it does not.
* **Interval:** 95%, session block bootstrap.
* **p:** one-sided, in the hypothesised direction.
* **p_shift:** the matched-frequency circular-shift control.

| ID | Strategy, condition | On / all trades | Condition mean | Not | Difference [95% CI] | p | p_shift | Stress | Excl. 2020 shock | Trimmed top 5% | Episodes (share +) | Holm 52 | Level |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1-S1-a | S1, relvol30 high | 281/837 | −5.15 | +3.44 | −8.59 [−17.0, +0.2] | 0.97 | 0.98 | −5.72 | −7.05 | −15.6 | 143 (0.34) | 1.00 | NOT_SUPPORTED |
| C1-S1-b | S1, 08:30 release | 88/945 | +0.63 | +0.54 | +0.09 [−12.8, +13.0] | 0.50 | 0.49 | +0.05 | +0.15 | −7.4 | 88 (0.41) | 1.00 | NOT_SUPPORTED |
| C1-S1-c | S1, \|gap\| high | 263/834 | +3.01 | −0.58 | +3.59 [−4.5, +11.5] | 0.21 | 0.23 | +2.43 | +3.00 | −7.1 | 172 (0.41) | 1.00 | NOT_SUPPORTED |
| C1-S1-d | S1, prev_eff high | 300/843 | −6.38 | +4.34 | **−10.72 [−19.9, −1.8]** | 0.99 | 0.995 | −6.96 | −5.04 | −14.9 | 203 (0.29) | 1.00 | NOT_SUPPORTED |
| C1-S2-a | S2, expiry week | 188/967 | −2.88 | −0.61 | −2.27 [−6.9, +2.4] | 0.83 | 0.85 | −3.46 | −4.00 | −6.0 | 42 (0.40) | 1.00 | NOT_SUPPORTED |
| C1-S2-b | S2, \|or_drive\| high | 289/870 | −3.90 | +0.28 | **−4.18 [−8.3, −0.1]** | 0.98 | 0.97 | −4.47 | −3.98 | −7.7 | 183 (0.43) | 1.00 | NOT_SUPPORTED |
| C1-S2-c | S2, 08:30 release | 91/967 | −3.57 | −0.79 | −2.78 [−10.5, +4.4] | 0.76 | 0.83 | −4.15 | −3.14 | −7.3 | 91 (0.48) | 1.00 | NOT_SUPPORTED |
| C1-S2-d | S2, relvol30 high | 296/860 | −1.03 | −1.16 | +0.13 [−4.4, +4.7] | 0.48 | 0.47 | −1.60 | −2.81 | −5.5 | 148 (0.46) | 1.00 | NOT_SUPPORTED |
| C1-S3-a | S3, on_range low | 359/1264 | −1.51 | −3.05 | +1.54 [−2.7, +5.7] | 0.24 | 0.22 | −2.08 | −1.93 | −4.8 | 123 (0.50) | 1.00 | NOT_SUPPORTED |
| C1-S3-b | S3, eff30 low | 408/1271 | −1.88 | −2.96 | +1.08 [−3.1, +5.1] | 0.31 | 0.29 | −2.46 | −2.69 | −5.8 | 177 (0.49) | 1.00 | NOT_SUPPORTED |
| C1-S3-c | S3, no release | 1234/1411 | −3.15 | +1.18 | −4.33 [−9.3, +1.0] | 0.95 | 0.96 | −3.73 | −3.34 | −7.0 | 113 (0.33) | 1.00 | NOT_SUPPORTED |
| C1-S3-d | S3, va_width high | 422/1266 | −2.39 | −2.69 | +0.30 [−3.7, +4.3] | 0.45 | 0.46 | −2.97 | −2.51 | −6.8 | 167 (0.48) | 1.00 | NOT_SUPPORTED |
| C1-S4-a | S4, no 08:30 release | 538/599 | +1.03 | +2.26 | −1.23 [−12.7, +10.5] | 0.58 | 0.56 | +0.45 | +1.43 | −5.2 | 65 (0.46) | 1.00 | NOT_SUPPORTED |
| C1-S4-b | S4, on_range low | 108/530 | +4.07 | +0.31 | +3.76 [−5.3, +13.2] | 0.22 | 0.24 | +3.50 | +5.24 | −1.1 | 63 (0.48) | 1.00 | NOT_SUPPORTED |
| C1-S4-c | S4, fb5 high | 339/532 | −0.85 | +4.45 | −5.30 [−13.6, +2.9] | 0.90 | 0.88 | −1.43 | −0.16 | −7.2 | 64 (0.47) | 1.00 | NOT_SUPPORTED |
| C1-S4-d | S4, vol_exp low | 143/527 | +0.55 | +1.30 | −0.75 [−10.4, +9.4] | 0.57 | 0.58 | −0.03 | +0.63 | −5.2 | 67 (0.45) | 1.00 | NOT_SUPPORTED |

* **Most positive point estimates:** C1-S1-c (+3.6, positive in both halves) and C1-S4-b (+3.8, three of four years
  positive). Neither is distinguishable from zero.
* **Both collapse when the top 5% of trades is removed** (trimmed means −7.1 and −1.1), as does every other
  condition.
* **Noise reference.** The two simple alternative filters, fixed in advance, move S1 by similar amounts:
  * Monday or Tuesday: +3.0 points;
  * previous day up: +2.9 points.

  That is the noise level for this strategy.

---

## 4. Exploratory discovery (B) and chronological check

| Strategy | Candidates (2017–2019) | BH q < 0.10 | Chronological check 2020–2021 |
|---|---|---|---|
| S1 | 53 | none (best q 0.37) | — |
| S2 | 53 | none (best q 0.48) | — |
| S3 | 53 | none (best q 0.23) | — |
| S4 | 42 | rv20 high (+11.85 pts, q ≈ 0); fb5 low (+10.33, q 0.08) | rv20 high **−6.68** [−20.4, +8.0]; fb5 low +2.71 [−11.1, +16.6]. Both NOT_SUPPORTED |

**Both S4 discoveries fail the concentration checks:**
* rv20 high: **92%** of its discovery P&L comes from 2018;
* fb5 low: **83%** comes from 2018.

**Contradiction.** The exploratory fb5 *low* contradicts the prespecified fb5 *high* (C1-S4-c), which also failed.

They are kept in `out/c1_exploratory_log.json` with candidate mechanisms, as the owner instructed. They are **not**
graded as robust.

---

## 5. Winner and loser investigation (descriptive and exploratory)

**P&L concentration** (sensitivity to exceptional trades):

| Strategy | Total pts | Without top 1% | Without top 5% | Without bottom 5% |
|---|---|---|---|---|
| S1 | +516 | **−2,106** | −7,419 | +4,612 |
| S2 | −1,017 | −2,301 | −4,466 | +2,266 |
| S3 | −3,681 | −5,109 | −8,530 | +335 |
| S4 | +690 | **−238** | −2,839 | +3,397 |

* **S1 and S4 are profitable only because of a handful of trades.**
  * S1's 10 best trades (top 1%) supply 2,622 points, five times its total.
  * Nine of those ten are in 2020–2021, mostly high-volatility days (2020-09-03 +384, 2021-02-25 +311,
    2020-10-19 +272).
* **Exit type explains S1.** It wins only on trades held to the time exit (356 trades, +54.2 average). Stop-outs (589
  trades, −31.9) take everything else. It is a **payoff-skew strategy** whose result depends on rare trend days.

**Profitable and unprofitable periods.**
* Best and worst 60-session windows:

  | Strategy | Best window | Worst window | Chance band (2.5%–97.5%) |
  |---|---|---|---|
  | S1 | +997 | −683 | −1,286 to +1,555 |
  | S2 | +992 | −924 | −942 to +1,160 |
  | S3 | +405 | −1,471 | −1,503 to +888 |
  | S4 | +858 | −925 | −1,292 to +1,272 |

* **No period, in any strategy, lies outside its chance band.** The 20-session scan gives the same answer.
* The apparently good stretches are what these strategies' own trades produce when shuffled in time.
* Closest to the edge of its band:
  * S2's best window, +992 against a band edge of +1,160;
  * S3's worst window, −1,471 against −1,503.

**Drift attribution** (mean gross per trade = directional bias × market drift + timing):

| Strategy | Gross | Drift part | Timing part | Long share |
|---|---|---|---|---|
| S1 | +0.77 | +0.29 | +0.48 | 56% |
| S2 | −0.83 | −0.30 | −0.52 | 58% |
| S3 | −2.38 | −0.06 | −2.32 | 46% |
| S4 | +1.38 | −0.05 | +1.43 | 37% |

Market drift explains little in any strategy. S3's losses are timing losses.

**Winners against losers, and against all eligible opportunities.** These compare pre-entry features only, with a
permutation test inside each year and Holm across 28 features.

| Strategy | Feature | Winners | Losers | All eligible | Holm p |
|---|---|---|---|---|---|
| S1 | eff30 (directional opening half hour) | 0.238 | 0.194 | 0.211 | **0.022** |
| S1 | or_drive | 0.114 | 0.004 | 0.035 | 0.063 |
| S3 | ret5 (5-session return) | +0.005 | +0.001 | +0.006 | **0.022** |
| S3 | vol_exp (prior-session RV / rv20) | 1.02 | 1.135 | 1.015 | **0.022** |
| S2, S4 | — | — | — | — | no feature below Holm 0.27 |

* **What these mean:**
  * S1 wins come after a directional opening half hour.
  * S3 wins come after calm, rising markets.
* **They are not usable as filters.** The same features did not pass as filters in the exploratory scan: S1 eff30
  high q = 0.48; S3 vol_exp low q = 0.45.
* **Their level is exploratory.** They are recorded as `OBSERVED_CORRELATION` and are not tested conditions.

---

## 6. Market-mechanism hypotheses and failed-condition explanations

| Pattern (level) | Observed | Pre-entry information | Competing explanations | What would falsify it |
|---|---|---|---|---|
| S1 profits come from rare trend days (`OBSERVED_CORRELATION`) | Top 1% = 5 × the total; winners after a directional open (eff30) | eff30 and or_drive at 10:00 | Volatility expansion; trend momentum; **coincidence** (2020–21 regime) | S1 on high-eff30 days not beating low-eff30 days on unused data |
| S1 fails after a trend-efficient prior day or on heavy opening volume (`OBSERVED_CORRELATION`, sign opposite to hypothesis) | −10.7 and −8.6 pts per trade; negative in 4 of 5 years | prev_eff (prior close), relvol30 (10:00) | Exhaustion or mean reversion after a trend day; an already-priced breakout; **coincidence** (post hoc) | No underperformance in the frozen opposite-sign test on unused data |
| S2 continuation fails after a strong first half hour (`OBSERVED_CORRELATION`, opposite to Gao et al.) | −4.2 pts; 2021 dominant | \|or_drive\| at 10:00 | Overreaction then reversal; continuation (paper) is refuted here; **coincidence** | A positive frozen continuation effect on unused data |
| S3 wins in calm, rising markets (`OBSERVED_CORRELATION`) | Winners: lower vol_exp, higher ret5 | Prior close | Volatility contraction favours liquidity provision; up-drift (risk premium); **coincidence** | No difference between vol_exp terciles on unused data; the gap explained by long trades only |
| S4 gap fade in high volatility (`NOT_SUPPORTED`; exploratory log) | +11.9 in 2017–19 (2018 ≈ 92%), −6.7 in 2020–21 | rv20 at the prior close | Overshooting opens in sell-off regimes (2018); **coincidence** | Already contradicted chronologically |

**Why the prespecified mechanisms failed** (diagnosis only; no parameter changes):
* **Too little power.** The smallest detectable effect is 9–29 points, against plausible conditional effects of a
  few points.
* **The unconditional strategies are weak.** S2 and S3 are negative in most years, so a condition must reverse the
  sign, not just add.
* **Payoff skew.** S1 and S4 means are dominated by ±100-point days, so conditional means move by several points
  between any two subsets. The alternative filters show the same scale of movement.
* **For S2, the momentum premise itself appears reversed on NQ in 2017–2021.** This agrees with EX1 U2 and the
  academic pilot's H02a.
* **Expiry week (S2-a) does not show the gamma-hedging prediction.** The gamma channel cannot be tested properly
  without options positioning data.

---

## 7. Independent validation recommendations (not requested here)

**Test design.** Each candidate would be one frozen, one-sided test on data never used for EX1, with Holm across the
batch, t ≥ 3.0 and a deflated Sharpe ratio above 0.95.

**Power** at the DEV-estimated effect is **optimistic**: DEV effects are inflated by selection.

| Candidate | CME VAL 2022–2023 (~$2.56; VAL used once per batch) | CME 2010–2016 1-minute (~$9.05) |
|---|---|---|
| S1 after a trend-efficient prior day (−10.7) | MDE 18 pts; power 0.43 | MDE 10 pts; power 0.84 |
| S1 on heavy opening volume (−8.6) | MDE 18; 0.32 | MDE 10; 0.68 |
| S1 trend-day tail (eff30 high, about +8.7) | MDE 18; 0.33 | MDE 10; 0.68 |
| S2 after a strong first half hour (−4.2) | MDE 9; 0.31 | MDE 5; 0.65 |
| S3 calm-market filter (vol_exp low, about +3) | MDE 9; 0.21 | MDE 5; 0.43 |

**Recommendation.**
* **VAL is underpowered** for every candidate. Spending the once-per-batch VAL budget on them is not recommended.
* **If any is pursued**, 2010–2016 1-minute data is the only dataset with reasonable power, and only for the three
  S1 patterns.
* **Even then**, the observed DEV effects should be assumed to shrink: the program's prior is post-publication decay
  plus selection.
* **Better use of budget:** first decide whether any EX1 strategy is worth conditioning at all. Each is near zero or
  negative unconditionally, and its profitable tail is concentrated in a single regime (2020–2021).

---

## 8. Integrity notes
* No hypothesis, threshold, comparison rule or statistic was changed after viewing results.
* The run was executed once.
* `RuntimeWarning: All-NaN axis` in the log arises from leave-one-year-out within half-sample evaluations that have
  a single year. The value is NaN, as intended; it is not an error.
* `out/c1_overall.json` (§2) is a post-run descriptive summary of the same frozen trades, not a test.
* **C2 was stopped by an implementation defect** before producing any output (`C2_DEFECT_2026-11-12.md`).
