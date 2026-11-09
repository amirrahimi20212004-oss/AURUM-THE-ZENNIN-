# EX1 Preregistration — DRAFT (requires owner approval; becomes FROZEN only then)

No EX1 outcome has been computed. The draft is fixed in this file's commit. Any change before approval is visible in
git; no change is allowed after approval.

## 1. Data and periods

* CME `GLBX.MDP3` `ohlcv-1m` `NQ.c.0`, DEV 2017-04-02 → 2021-12-31 (held). Frozen exclusions: roll window
  (roll − 1 … roll + 8), cross-contract prior day, Databento-degraded days, sessions with < 380 RTH bars.
* Walk-forward (expanding, annual refit):
  * Fold 1: train 2017-04 → 2018-12, test 2019.
  * Fold 2: train → 2019-12, test 2020.
  * Fold 3: train → 2020-12, test 2021.

  Embargo: 1 session between train and test.
* Confirmatory periods are **not part of EX1**: VAL 2022–2023 (CF1, separate approval); holdout 2024–2026 (locked).

## 2. Features (decision-time stamped; `regime/features.py`, prefix-invariance tested)

`rv20, vol_exp, gap, on_range, open_vs_va, va_width, prev_eff, fb5, dow` (09:30/09:31) and
`or_width, or_drive, relvol30, eff30` (10:00). Hindsight descriptors are outcomes only.

## 3. Strategies (fixed; no parameter search)

Common rules:
* One NQ contract; entry at the next 1m open after the signal bar's close.
* Costs: $4.50 RT, 1 tick entry, 1 tick on stop/market exits, +1 tick on spike bars.
* Pessimistic intrabar ordering; flat by 15:59.
* Unit: net P&L ÷ prior-20 median RTH range (RNG), plus $/contract.

| ID | Rule |
|---|---|
| S1 ORB | OR = high/low of bars 09:30–09:59. From 10:00 to 14:00, first 1m close > OR high → long (< OR low → short). Stop = OR midpoint; no target; exit 15:55. ≤ 1 trade/day |
| S2 Momentum | Signal = sign(close 09:59 − prior RTH close). Enter long/short at the 15:30 open; exit at the 15:59 close; no stop |
| S3 VWAP reversion | 11:00–15:00: 1m close − session VWAP ≥ +0.25 RNG → short (≤ −0.25 RNG → long). Target = VWAP touch (through-fill 1 tick); stop = entry ± 0.25 RNG; exit 15:55; ≤ 2/day; one position at a time |
| S4 Gap fade | \|open − prior close\| ≥ 0.25 RNG → fade at the 09:31 open. Target = prior close; stop = entry ∓ 0.5·\|gap\|; exit 12:00 |

## 4. Hypotheses (primary; Holm over 4, one-sided α = 0.05)

* H1: S2 net mean > minimum effect in the highest rv20 tercile.
* H2: S1 in the lowest or_width tercile.
* H3: S3 when the open is inside prior value (0 ≤ open_vs_va ≤ 1).
* H4: S4 in the low/mid rv20 terciles.

Terciles are computed on each fold's training data only.

## 5. Selectors (secondary; every variant logged; SPA vs no-trade over all variants)

* **Cell-mean:** family × rv20 tercile, with training-fold mean P&L.
* **Ridge:** per family, regression of net P&L on standardised features; λ chosen by inner time-series CV within
  training only.
* **Decision rule:** trade the family with the highest predicted value, only if
  (prediction − 1 × training SE) > minimum effect; otherwise abstain.

## 6. Controls

* No-trade.
* Each unconditional family.
* Regime labels permuted across days (200 permutations).
* Features shifted by +1 year.
* Random selector with matched daily trade frequency.

All under identical costs.

## 7. Inference and thresholds

* Day-block bootstrap (B = 10,000) for OOS means and CIs (OOS = 2019–2021 concatenated).
* **Minimum economically meaningful effect: net ≥ +0.03 RNG per trade** (≈ 6 NQ points at a 200-pt median range,
  ≈ $120/contract), **and** positive OOS net in ≥ 2 of 3 test years.
* **GO to CF1** if any H survives Holm at α = 0.05 with its OOS mean ≥ the minimum effect, beats its placebo
  distribution (permutation p < 0.05), and is positive in ≥ 2/3 years. Or if the best selector passes SPA vs no-trade
  (p < 0.05) with the same effect and year conditions.
* **STOP the regime programme** otherwise.
* EX1 results are exploratory; CF1 re-tests the frozen survivors on VAL with no refitting.
