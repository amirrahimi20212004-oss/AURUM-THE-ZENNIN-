# EDC-01 FINDINGS

Corpus: 243,690 unconditional market states, XAU/USD 5m, certified LSE data,
2021-01-01 .. 2024-07-01. Holdout never read, directly or via forward labels.
No strategy, no coordinator, no candidate generation, no threshold tuning.
Outcome unit: forward_return / ATR. Seed 79079. All reports reproducible from
`edc01.json` via `phase123.py`, `phase4.py`, `phase5.py`, `phase6.py`.

---

## 1. Does predictive structure exist?

**Yes — and it is very small.**

Largest |Spearman IC| in the screen: **0.0318** (`candle_return`, h=1).
Empirical null ceiling from 40 label/feature permutations: **0.0071**.
Ratio: **4.5x the noise ceiling**, at p = 1.5e-55 over n = 243,690.

The structure is real in the statistical sense and negligible in the economic
sense. An IC of 0.03 is roughly 1/10th of what a tradeable single-factor signal
would typically need before costs.

The strongest evidence that this is structure rather than noise is not the
p-value — with n = 243,690 almost anything is significant — but the **shape**:

| feature | h=1 | h=3 | h=6 | h=12 | h=24 | h=72 |
|---|---|---|---|---|---|---|
| candle_return | -0.0318 | -0.0258 | -0.0208 | -0.0142 | -0.0125 | -0.0041 |
| distance_from_prev_low | -0.0296 | -0.0262 | -0.0231 | -0.0182 | -0.0169 | -0.0102 |
| distance_from_prev_high | -0.0292 | -0.0276 | -0.0222 | -0.0149 | -0.0113 | -0.0020 |

Three independent features decay **monotonically** toward zero as the horizon
lengthens. Permuted data produces no such ordering — a shuffled control has no
reason to decay in horizon order across three features at once. A decay profile
is a signature of a real, short-lived microstructure effect.

**Direction: negative at every horizon. This corpus exhibits short-horizon
MEAN REVERSION, not continuation.**

---

## 2. Which structures survive the negative controls?

| Control | Result | Verdict |
|---|---|---|
| A — permuted labels (20 reps) | max abs IC 0.0034-0.0071 | real screen **clears it 4.5x** |
| B — permuted features (20 reps) | max abs IC 0.0040-0.0070 | real screen **clears it 4.5x** |
| C — randomised timestamps (5 reps) | 3-6 features "year-sign-consistent" vs **4 real** | **CRITERION FAILS** |
| D — year-block shuffle (5 reps) | 4, 4, 4, 4, 4 vs **4 real** | **CRITERION FAILS** |

**Controls A and B pass: the IC magnitudes are not manufactured.**

**Controls C and D fail, and they falsify a criterion I used myself.** In Phase 4
I retained four features partly because their IC sign was consistent across all
four year buckets. Controls C and D show random data produces exactly the same
number of "sign-consistent" features (3-6, and 4 out of 4 respectively). With
only four year buckets and 11 correlated features, sign-consistency carries
**zero discriminating information**.

Consequence, stated plainly: the Phase 4 "survivors" list is **not** evidence,
and neither is the `stable` column in the Phase 6 scoreboard. Only the IC
magnitude versus the permutation ceiling survives. I am reporting the scoreboard
with its original pre-stated formula rather than silently rebuilding it after
seeing the controls — but its stability term should be read as decoration, not
evidence.

---

## 3. Which features consistently outperform baseline drift?

Baseline (unconditional) forward return per ATR: +0.0027 (h=1) rising to
+0.1729 (h=72), with %positive pinned near 50% at every horizon. The drift is
carried by asymmetric magnitude, not by hit rate.

Three features clear the permutation ceiling at multiple horizons:

1. `candle_return` — 4.5x null at h=1
2. `distance_from_prev_low` — 4.2x null at h=1, and the **only** feature still
   clearing the ceiling at h=72
3. `distance_from_prev_high` — 4.1x null at h=1

All three are the same mechanism seen three ways: **a state that has just moved
tends to give some of it back over the following 5-30 minutes.**

Two results are ARTIFACTS and are excluded from every conclusion above:

- **`close_price`** is sign-consistent within each year (-0.039, -0.012, -0.025,
  -0.046) yet has a pooled IC of only -0.0011. That is Simpson's paradox: a
  non-stationary price level tracking each year's local drift, cancelling when
  pooled. `close_price` is a clock, not a predictor.
- **`regime=UNRECORDED`** scores p = 6e-14 but is not a regime. It is the 62.5%
  of states where the pipeline never previously ran, so its "edge" is a property
  of which windows were historically backtested. This is precisely the
  strategy-conditioned bias EDC-01 exists to remove, surviving in the one column
  where it still could.

---

## 4. Which regimes exhibit persistent positive expectancy?

**None that survive scrutiny.**

| regime | n | baseline-adj (h=12) | p | Bonferroni | verdict |
|---|---|---|---|---|---|
| bear_expansion | 522 | **+0.336** | 3.1e-02 | fails | underpowered |
| bull_expansion | 517 | +0.134 | 3.8e-01 | fails | not significant |
| transition | 5,678 | +0.019 | 6.3e-01 | fails | not significant |
| bear_trend | 35,276 | -0.031 | 2.3e-02 | fails | negative |
| balanced_range | 6,326 | **-0.102** | 3.7e-04 | passes | **negative** |
| uncertain | 6,253 | **-0.323** | 2.2e-17 | passes | **negative** |

The only regimes that clear the corrected alpha are **negative**. The reliable
regime information in this corpus is about where NOT to be, not where to be.

`bear_expansion` is the one positive candidate with a consistent sign, but at
n = 522 (0.2% of states) it fails the corrected alpha and cannot be promoted.
It is the single most interesting thing to re-measure with more data.

The strongest bucket result overall is **session=new_york**, positive and
growing with horizon (+0.036 at h=6, +0.077 at h=12, +0.117 at h=24, +0.318 at
h=72; n = 56,418; p = 2.4e-41). Its year-sign-stability is weak, but per
Controls C/D that criterion was never informative anyway, so the effect stands
or falls on replication, not on the stability column.

---

## 5. Which relationships are robust enough to justify future strategy construction?

**None, individually.**

An IC of 0.03 at a 5-minute horizon does not survive contact with this
platform's own measured execution reality. M77 established, on two independent
samples, that ~46% of stops overshoot their intended level and that overshoot
consumed 41-96% of net loss. A signal explaining ~0.1% of forward-return
variance cannot pay that tax.

What the evidence does support is a **direction for the next campaign**, which
is what EDC-01 was for:

1. **The corpus is mean-reverting at short horizons, not trend-continuing.**
   Three independent features agree, with monotone horizon decay, at 4.5x the
   permutation ceiling. DOC-14 Trend Pullback is built on continuation. This is
   consistent with M76/M77's negative expectancy and offers a mechanism for it
   rather than merely another measurement of it.
2. **Session conditioning is the largest bucket effect measured** and deserves a
   pre-registered replication.
3. **`bear_expansion` and `compression` are the highest-value unknowns** — the
   two rarest regimes (0.2% and 0.1%), never traded by any strategy, and never
   before measured at all.

**Not supported by this evidence:** any entry rule, any exit rule, any threshold,
any parameter. Nothing here licenses a strategy. It licenses a measurement.

---

## Governance record

- No lookahead: labels read strictly forward; features read strictly backward.
- No holdout use: boundary applied to the furthest labelled instant, not the
  sampled one.
- No coordinator: enforced by import-linter (`research_runner` may not import
  `pipeline`/`strategies`/`risk`/`signals`).
- No strategy-conditioned sampling: every eligible candle became a state; 98.4%
  of the certified corpus.
- No hardcoded thresholds: every constant used for a verdict is declared in
  `edc_lib.py` (ANALYTIC_CI_MIN_N=5000, MIN_BUCKET_N=100, BOOT_RESAMPLES=2000).
- No hidden filtering: the 1.6% of candles not sampled are accounted for in the
  coverage report (warm-up, forward-label window, unverified holiday regions).
- Reproducible: single seed 79079; every statistic recomputable from the
  persisted corpus.
- Auditable: the criterion that failed (year sign-consistency) is reported as a
  failure rather than removed from the record.
