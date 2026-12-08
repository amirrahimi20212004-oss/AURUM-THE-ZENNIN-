# S1 Tail Investigation: Amendment 1 (written before any new outcome is computed) (2026-11-12)

* **Base design:** `S1_TAIL_INVESTIGATION_DESIGN.md` (commit `51f47fa`). It is preserved unchanged. Its hypotheses,
  controls and two primary comparisons stand.
* **Authorisation:** the owner's "AURUM — S1 TAIL INVESTIGATION AUTHORIZATION" (2026-11-12). This amendment adds
  only what that authorisation requires, and fixes every new definition **before** outcomes are examined.
* **Outcomes already viewed before this amendment:**
  * the ten winners' dates and net points;
  * S1's aggregate statistics (`C1_RESULTS.md`).

  No market-move statistic, neighbour outcome or baseline policy result has been computed.

## A1. Definitions the design left open (now fixed)

| Item | Definition |
|---|---|
| Expected move (ex ante) | price × rv20 × √(minutes). rv20 is EX1's prior-20-session mean RTH 1-minute volatility, known at the open. For a trade, use the entry price and the minutes from entry to the 15:55 time exit. For the market, use the 10:00 price and 356 minutes |
| Scaled net (trade) | net points / the trade's expected move |
| Raw tail trade | net ≥ +150 points (as in the design) |
| **Scaled tail trade** | scaled net ≥ +2.0 (the design said "volatility-scaled versions" without a threshold) |
| Market move | 10:00 price, the close of the 09:59 bar (S1's first decision time), to the open of the 15:55 bar (S1's time exit) |
| Scaled market move | market move / the market expected move |
| **Large-move morning** | \|scaled market move\| ≥ 2.0. Prespecified neighbours 1.5 and 2.5 are reported as a surface |
| Eligible mornings | The 968 EX1 sample sessions. S1 traded on 945; the **23 no-trade mornings** are a group in their own right |
| Groups | **Exceptional winners:** the 10 largest S1 trades. **Ordinary winners:** the other trades with net > 0. **Losers:** net ≤ 0. **No-trade:** eligible mornings without an S1 signal |

## A2. Additions required by the authorisation

**1. Four-group environment comparison** (descriptive and exploratory).
* **Features:** each pre-entry feature of the design (§2b), compared across the four groups and against all eligible
  mornings.
* **Statistic:** the standardised difference.
* **Permutation p:** labels permuted within year; Holm across features.
* **Power:** the exceptional group has n = 10, so this has very low power. It is reported as such.

**2. Tail-move predictability, independent of S1.** Over all eligible mornings, two questions with prespecified
features:

| Question | Statistic | Features (each with its mechanism) |
|---|---|---|
| **(a) Magnitude:** does a feature predict the size of the scaled move? | Spearman correlation with the scaled move's absolute size | rv20_pct (volatility regime), vol_exp (expansion), eff30 (directional open), \|or_drive\| (strong first half hour), or_width (opening range), relvol30 (opening volume), \|gap\| (overnight information), \|ret_europe\| (European session), release_0830 and opex_week (calendar) |
| **(b) Direction:** does a signed feature predict the sign of the move? | Spearman correlation with the signed scaled move | or_drive, gap, ret_europe, ret_prev |

* **p-values:** the circular-shift null (the outcome sequence shifted by at least 20 sessions, which keeps the
  autocorrelation of both series).
* **Multiplicity:** Holm within (a) (m = 10) and within (b) (m = 4).
* **Raw points:** the magnitude of the move in raw points against rv20 is reported only as a check of the scaling
  (expected slope about 1). It is **not** a finding: volatility predicts volatility.

**3. S1 decomposition on large-move mornings.**
* the share of large-move mornings on which S1 traded;
* the share on which its direction matched the move;
* capture = S1 gross / |market move|;
* S1 net on large-move mornings and on other mornings.

S1's total is split into "tail-day gains" and "ordinary-day losses".

**4. Baseline policies** (same mornings, 10:00 → 15:55 open, EX1 cost model: commission plus 1 tick on entry and 1
on exit):

| Policy | Rule |
|---|---|
| B0 | No trade |
| B1 | Opening-drive momentum: enter at 10:00 in the sign of (10:00 price − open) |
| B2 | Random direction at 10:00: 1,000 draws, giving a distribution |
| B4 | Long only, 10:00 → 15:55 (market drift) |
| B3 | Oracle direction: **not tradeable**; the upper bound of what a 10:00 entry could capture |

For each policy: mean net, raw and scaled tail share, net on large-move mornings, and capture.

**5. Regime check.** Neighbour outcomes are split into 2017–2019 and 2020–2021. Primary statistics are also computed
with anchors restricted to 2020–2021 and to the remaining winner (2018-12-04): descriptive only.

**6. Hindsight anatomy of the ten days.** Labelled as hindsight:
* day range / expected move;
* breakout time;
* maximum adverse excursion between entry and the start of the trend;
* scaled market move;
* scheduled releases.

The losing twin is the closest neighbour that lost.

## A3. Unchanged from the design
* **Neighbours:** k = 20, Mahalanobis, excluding the anchor and ±3 sessions. Sensitivities: k = 10 and 40, and
  Euclidean distance on ranks.
* **Standardisation:** trailing-252 means and standard deviations, so it is causal. The Mahalanobis covariance is
  estimated from features only, never outcomes, over all classifiable sessions.
* **Controls:**
  * 1,000 random sets of ten S1 trades;
  * the ten largest losers;
  * the ten median trades.
* **Primary tests** (Holm m = 2): winners' neighbours minus random anchors' neighbours, in scaled mean net and in
  scaled tail rate. The p-value is the rank among the 1,000 random-anchor statistics.
* **Ceiling:** no result can exceed `OBSERVED_CORRELATION` (`PLAUSIBLE_MECHANISM` only for mechanisms listed in the
  design §3).
* **No thresholds are tuned for profit. No S1 filter is proposed as a strategy.**

## A4. Acceptance tests before the run (synthetic outcomes only)
1. Random-anchor null with no feature–outcome link: p roughly uniform; familywise error over 2 tests ≤ 5% (200
   runs).
2. Planted link (tail outcomes made more likely when eff30 is high): detected.
3. Planted pure volatility-level effect (outcomes proportional to the expected move): no scaled effect.
4. Every feature is available at or before 10:00; the market-move window starts at 10:00.
