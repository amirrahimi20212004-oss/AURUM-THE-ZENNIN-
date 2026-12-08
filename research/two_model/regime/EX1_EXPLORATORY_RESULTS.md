# EX1 Exploratory Results — adaptive regime walk-forward (2026-11-09)

The run followed `EX1_PREREG_FROZEN.md` / `ex1.py` exactly as frozen in commit `9961f71`, which was pushed before any
EX1 outcome existed. It was run once.
* Raw output: `ex1_results.json`, `ex1_log.txt`; per-session outcomes in `ex1_daily_outcomes.csv`.
* Data: CME `GLBX.MDP3` `NQ.c.0` `ohlcv-1m`, DEV 2017-04 → 2021-12, already held. Spend: **$0**.
* No validation (2022–2023) or holdout (2024–2026) data was loaded; `assert_dev_only` passed.
* **Nothing was changed after outcomes were seen.**

## Decision: **STOP**. No candidate passes; do not buy the $2.56 VAL confirmation bars.

None of the 10 candidates meets the frozen pass rule. None reaches even nominal significance: the smallest raw
bootstrap p is 0.103, and Holm over the 36-hypothesis research history gives 1.00 for every candidate. No candidate is
a frozen survivor, so there is nothing to confirm on 2022–2023.

## 1. Sample, calendar, timing (correction 1)

| Check | Result |
|---|---|
| RTH dates in raw data / full sessions (≥ 380 bars) | 1,207 / 1,163 (44 early-close or short sessions dropped, e.g. day after Thanksgiving, Christmas Eve, 2020-03 halt days) |
| Tradeable DEV (roll window, cross-contract prior, degraded excluded) | 992 |
| Dropped: prior exchange session not a full session (prior 16:00 close undefined) | 24 |
| **EX1 sample** | **968** (2017: 147, 2018: 207, 2019: 204, 2020: 201, 2021: 209) |
| DST | First RTH bar: 14:30 UTC (Jan) and 13:30 UTC (Jul), both 09:30 ET |
| OOS sessions (2019–2021) | 614 |
| Fold train sizes after 1-session embargo | 353 / 557 / 758 |

* Entries are always at the next bar open with 1 tick adverse.
* S2 uses the 09:59-bar close versus the prior 15:59-bar close (the 10:00 decision). It enters at the 15:30 open and
  exits at the 15:59 open.
* The 18 synthetic, timing and leakage tests pass (`test_ex1.py`). Leakage tests confirm two things: test-year outcomes
  never change actions, and later features never change earlier actions.

## 2. Unconditional net expectancy per strategy (U1–U4, OOS 2019–2021, full cost model)

| | Trades | Net pts/trade [95% CI] | Net R/trade [95% CI] | $/trade | Gross pts | Cost pts | Win % | p (mean > 0) |
|---|---|---|---|---|---|---|---|---|
| U1 S1 ORB | 596 | **+1.61** [−3.63, +6.87] | +0.027 [−0.098, +0.152] | +32 | +2.36 | 0.75 | 35.7 | 0.270 |
| U2 S2 momentum | 614 | **−1.75** [−4.36, +0.89] | −0.102 [−0.191, −0.013] | −35 | −1.00 | 0.75 | 47.9 | 0.903 |
| U3 S3 VWAP reversion | 864 | **−2.68** [−5.29, −0.00] | −0.068 [−0.138, +0.002] | −54 | −2.04 | 0.64 | 44.3 | 0.976 |
| U4 S4 gap fade | 378 | **−1.43** [−6.87, +4.01] | +0.030 [−0.097, +0.158] | −29 | −0.74 | 0.69 | 39.2 | 0.693 |

* No strategy has positive net expectancy distinguishable from zero.
* S2 and S3 are significantly negative in R. S2's net loss is consistent with the gross intraday-momentum effect being
  absent in 2019–2021 NQ (gross −1.0 pt).
* For S4, points and R disagree: R is small-positive and points negative. Large gaps lose more points but carry
  proportionally larger R.

## 3. Conditional expectancy by regime

### Preregistered conditionals (H1–H4)

| | Rule | Trades | Net pts/trade [95% CI] | Net R/trade | Years + | Feature-shift p | p | Holm p |
|---|---|---|---|---|---|---|---|---|
| H1 | S2, rv20 ≥ train ⅔-q | 286 | +2.98 [−1.60, +7.70] | +0.034 | 2/3 | 0.129 | 0.103 | 1.00 |
| H2 | S1, or_width ≤ train ⅓-q | 225 | −0.71 [−7.76, +6.94] | −0.121 | 1/3 | 0.746 | 0.565 | 1.00 |
| H3 | S3, 0 ≤ open_vs_va ≤ 1 | 231 | −6.18 [−11.34, −0.89] | −0.187 | 0/3 | 0.945 | 0.989 | 1.00 |
| H4 | S4, rv20 ≤ train ⅔-q | 214 | +2.26 [−4.79, +9.58] | +0.112 | 2/3 | 0.055 | 0.259 | 1.00 |

H1 and H4 point in the hypothesised direction, but neither is distinguishable from zero.
* **H4's apparent effect rests on 29 trades in 2020**, at +21.3 pts/trade. The other years give +0.02 (2019, 72
  trades) and −1.21 (2021, 113 trades).
* **H1's momentum-in-high-volatility effect** (the Baltussen et al. channel) is +4.5 pts in 2020 and −1.1 in 2019. In
  R it is +0.034, below the frozen +0.05 R minimum.

### Descriptive only: OOS net per trade by training-defined rv20 tercile

Not hypotheses: these may **not** be used to select anything. Selecting from them would be exactly the post-hoc
optimisation that is prohibited.

| | low rv20 | mid | high |
|---|---|---|---|
| S1 | +2.72 pts / +0.071 R (103) | +2.49 / +0.009 (214) | +0.53 / +0.025 (279) |
| S2 | −4.94 / −0.260 (108) | −6.34 / −0.201 (220) | +2.98 / +0.034 (286) |
| S3 | +0.84 / +0.041 (172) | −6.91 / −0.166 (330) | −0.49 / −0.030 (362) |
| S4 | +7.15 / +0.237 (67) | +0.03 / +0.054 (147) | −6.24 / −0.076 (164) |

## 4. Portfolio-level adaptive policies (correction 5)

The policies run one contract with no overlapping positions:
* a 09:31 S4 sub-decision;
* a 10:00 choice of S1, S2, S3 or none;
* S1/S3 re-evaluated after S4's exit;
* full costs on every trade.

| | Trades (days) | Net pts/trade [95% CI] | Net R/trade | Net pts/day [95% CI] | Years + | Feature-shift p | Action-shift p | p | Holm p |
|---|---|---|---|---|---|---|---|---|---|
| P-CELL | 313 (247) | −3.01 [−7.95, +1.88] | −0.039 | −1.54 [−4.03, +0.95] | 0/3 | 0.866 | 0.910 | 0.890 | 1.00 |
| P-RIDGE | 534 (392) | +0.35 [−4.17, +5.02] | +0.002 | +0.31 [−3.67, +4.35] | 1/3 | 0.199 | 0.104 | 0.438 | 1.00 |

Nested-selection outcomes (training data only):

| Test year | P-CELL | P-RIDGE |
|---|---|---|
| 2019 | k = 0 → 100 S4, 97 S2, 107 no-trade | λ = 1, k = 0.5 → 63 S4, 56 S1, 50 S2, 4 S3 |
| 2020 | k = 1 → 86 S4, no 10:00 trades | λ = 1000, k = 0 → 89 S4, 40 S1, 14 S2 |
| 2021 | k = 0 → 30 S4 only | λ = 1, k = 0 → 89 S4, 54 S1, 53 S2, 30 S3 |

In 2020, P-RIDGE's best inner-validation total was −8.4 R: no setting was profitable on the inner year.

Neither policy beats its placebos. The action-shifted versions of P-RIDGE (same frequency, mix and persistence,
re-timed) average −1.75 pts/trade versus the policy's +0.35. P-RIDGE beats that average but falls inside the
placebo's 95th percentile (+1.39). In short, the features add no reliable selection value.

## 5. Baselines

| Baseline | Net pts/trade | Net pts/day |
|---|---|---|
| No-trade | 0 | 0 |
| Best-in-training | −1.43 (S4 in all three folds, 378 trades) | −0.88 |

Every candidate's daily-P&L difference from best-in-training has a 95% CI that includes 0. The best is H4 at +1.67
pts/day [−0.64, +3.93]. **No candidate is distinguishable from no-trade either.**

## 6. Multiple testing (correction 6)

* Holm runs at familywise α = 0.05 over m = 36:
  * 26 prior Aurum outcome hypotheses, using their recorded p-values (smallest: N1-A2 0.245, N1-A3 0.263, A3 0.320);
  * the 10 EX1 candidates.
* The smallest EX1 raw p is 0.103 (H1); 36 × 0.103 > 1, so **every Holm-adjusted p = 1.00**. Holm needed a raw
  p ≤ 0.0014.
* Nothing passes even uncorrected at 0.05.

## 7. Year-by-year stability (net pts/trade; trades in parentheses)

| | 2019 | 2020 | 2021 |
|---|---|---|---|
| U1 | −1.22 (195) | +1.92 (198) | +4.02 (203) |
| U2 | −1.14 (204) | +3.43 (201) | −7.34 (209) |
| U3 | +0.41 (290) | −0.72 (276) | −7.50 (298) |
| U4 | −0.50 (138) | −1.24 (115) | −2.62 (125) |
| H1 | −1.06 (97) | +4.50 (161) | +8.19 (28) |
| H2 | −1.97 (85) | +1.29 (87) | −1.97 (53) |
| H3 | −1.77 (69) | −1.68 (77) | −13.83 (85) |
| H4 | +0.02 (72) | +21.33 (29) | −1.21 (113) |
| P-CELL | −0.27 (197) | −8.85 (86) | −4.25 (30) |
| P-RIDGE | −1.11 (170) | +4.29 (140) | −1.00 (224) |

## 8. Pass/fail reasons (frozen rule §7; all four required)

| | Effect ≥ +2.0 pts & +0.05 R | ≥ 2/3 years + | Holm p < 0.05 | Placebo p < 0.05 | Verdict |
|---|---|---|---|---|---|
| U1 | ✗ (+1.61 pts, +0.027 R) | ✓ | ✗ (1.00) | n/a | **FAIL** |
| U2 | ✗ (−1.75, −0.102) | ✗ (1/3) | ✗ | n/a | **FAIL** |
| U3 | ✗ (−2.68, −0.068) | ✗ (1/3) | ✗ | n/a | **FAIL** |
| U4 | ✗ (−1.43, +0.030) | ✗ (0/3) | ✗ | n/a | **FAIL** |
| H1 | ✗ R (+2.98 pts ✓, +0.034 R ✗) | ✓ | ✗ | ✗ (0.129) | **FAIL** |
| H2 | ✗ (−0.71, −0.121) | ✗ (1/3) | ✗ | ✗ (0.746) | **FAIL** |
| H3 | ✗ (−6.18, −0.187) | ✗ (0/3) | ✗ | ✗ (0.945) | **FAIL** |
| H4 | ✓ (+2.26, +0.112) | ✓ | ✗ (1.00; raw 0.259) | ✗ (0.055) | **FAIL** |
| P-CELL | ✗ (−3.01, −0.039) | ✗ (0/3) | ✗ | ✗ (0.866 / 0.910) | **FAIL** |
| P-RIDGE | ✗ (+0.35, +0.002) | ✗ (1/3) | ✗ | ✗ (0.199 / 0.104) | **FAIL** |

## 9. Interpretation and limitations

* **This is a clear negative within EX1's scope.** The four standard intraday mechanisms produce no net edge on CME
  NQ 2019–2021 under a realistic 1-tick, $4.50 cost model. That holds unconditionally, under prespecified regime
  conditions, and through adaptive portfolio policies, and both policy models fail to beat structure-preserving
  placebos.
* Costs are about 0.64–0.75 pt per trade. Gross per-trade edges are similarly small: −2.0 to +3.7 pts against bootstrap
  half-widths of 2.5–7 pts.
* **Power:** with roughly 200–600 OOS trades per candidate, per-trade CIs are about ±2.6–7 pts wide. EX1 can therefore
  exclude only large effects:
  * U2, U3 and H3 have upper bounds at or below about +1 pt (U2: +0.89), so they are effectively ruled out as edges;
  * U1, U4, H1, H4 and P-RIDGE cannot exclude modest positive effects of +5 to +10 pts.

  None is close to the Holm hurdle required by this research history.
* H4 and the descriptive S4 low-rv20 cell (+7.15 pts, 67 trades) are the only directional hints. Both are small-sample
  and driven by one year (H4) or by a post-hoc cut (the tercile table). Under the frozen rules neither may be promoted,
  tuned or retested on VAL. A future S4-specific hypothesis would need a new preregistration, and it would carry the
  now 36-strong research history into its multiplicity correction.
* **Limitations:**
  * no macro-event calendar (FOMC/CPI days included);
  * 1-minute bars with pessimistic intrabar ordering, not tick-level fills;
  * a continuous front-month contract with roll windows excluded;
  * 2017–2021 only;
  * the feature set is the 13 bar-derived features; no order-book or options data.
* E1 was kept fully separate: BV2-VA was excluded, and Stage-1 findings were not used. Its Stage-2 decision remains a
  separate approval.

## 10. Recommendation

**STOP the EX1 regime candidates. Do not purchase the 2022–2023 confirmation bars ($2.56).** No candidate survived, and
under the frozen rule a confirmation run requires exactly one frozen survivor. VAL 2022–2023 remains unused and
available for a future preregistered confirmation. Holdout 2024–2026 remains locked.
