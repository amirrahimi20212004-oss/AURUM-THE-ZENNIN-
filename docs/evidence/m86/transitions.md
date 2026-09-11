# M86 Tier 0 — REGIME TRANSITION FRAMEWORK (R-1, R-2)

No new data. XAU/USD, 243,676 states, regimes from the EDC-02 reconstruction
(97.1% definite coverage, byte-identical on re-run).

---

## R-2 — Transition structure

**29,868 transitions across 8 regime labels.**

| from | exits | median dwell (bars) | top destination | share |
|---|---|---|---|---|
| bull_trend | 5,111 | 11 | transition | 100.0% |
| bear_trend | 4,789 | 11 | transition | 100.0% |
| balanced_range | 3,453 | 3 | transition | 100.0% |
| bull_expansion | 690 | 2 | transition | 100.0% |
| bear_expansion | 622 | 2 | transition | 100.0% |
| compression | 269 | 2 | transition | 100.0% |
| **transition** | **14,933** | **1** | bull_trend | 34.2% |
| uncertain | 1 | 7,190 | bull_trend | 100.0% |

### Finding 1 — `transition` is not a regime, it is a connector

**Every regime exits to `transition` 100% of the time, and `transition` has a
median dwell of one bar.** The taxonomy is therefore not an 8-state process. It
is a 7-state process in which every change is routed through a mandatory
one-bar intermediate label.

This matters for anyone building on the regime series: a transition matrix
computed naively is trivially structured (X → transition → Y) and carries no
information. **The informative object is the X → Y matrix with `transition`
contracted out**, which is not what the raw records give you.

### Finding 2 — the regimes are short-lived

Median dwell is **11 bars (55 minutes)** for both trend regimes and **3 bars
(15 minutes)** for `balanced_range`. The expansion and compression states last
2 bars. A taxonomy described in DOC-10 in the language of market regimes
resolves, in practice, to states with median lifetimes under an hour.

### Finding 3 — `uncertain` is the burn-in, confirmed structurally

One exit, dwell 7,190 bars. This is the `ema_close_1h` cold start that EDC-02
flagged and M80 identified as the source of the spurious
`regime=uncertain × close_price` IC of −0.096. Its structure here is consistent:
a single contiguous block at the start of the corpus, not a recurring state.

---

## R-1 — What changes before a transition?

**Contamination constraint, recorded before measurement.** `RegimeEngine.classify`
consumes `close_price`, `atr`, `true_range`, `rolling_range`, `ema_close_1h`
and `rolling_data_availability`. A predictor built from those predicts the
*classifier*, not the market. R-1 therefore uses only quantities outside that
set: volume, candle body and the two wicks.

29,868 transitions against 14,935 **regime-matched** controls (a non-transition
bar in the same regime), 12-bar lookback.

| feature (outside classifier inputs) | pre-transition | control | Cohen's d |
|---|---|---|---|
| volume | 508.60 | 521.22 | **−0.015** |
| candle_body | 0.6729 | 0.6827 | **−0.021** |
| candle_upper_wick | 0.3024 | 0.3119 | **−0.044** |
| candle_lower_wick | 0.3099 | 0.3214 | **−0.050** |

### Verdict: the pre-registered abandonment condition is met

M85 fixed the stopping rule in advance (commit `b393fcf`):

> *"Regime transitions — abandon if pre-transition features drawn from outside
> the classifier's input set separate no better than matched controls."*

All four effect sizes are **|d| ≤ 0.05**. For calibration, M81's
`session=new_york` expectancy — described there as "~4% of one standard
deviation" and economically useless — is d = 0.037. These are the same order.

**Nothing outside the classifier's own inputs distinguishes a pre-transition
window from a matched control.** The condition fired; the pillar is abandoned
as specified rather than pursued with a different lookback or a wider feature
set.

### The one apparent signal, and why it is not one

Session composition does shift:

| session | pre-transition | corpus | lift |
|---|---|---|---|
| **london_ny_overlap** | 24.02% | 15.63% | **+8.39pp** |
| **new_york** | 15.00% | 23.15% | **−8.15pp** |
| asia | 36.48% | 34.98% | +1.50pp |
| london | 19.24% | 21.65% | −2.41pp |
| none | 5.26% | 4.59% | +0.67pp |

Transitions are 1.54× over-represented in the London/New York overlap.

This is almost certainly mechanical rather than behavioural. The classifier
consumes `atr`, `true_range` and `rolling_range`; the overlap is the corpus's
most active period (intraday volume median peaks at 14:00 UTC at 10.6× the
22:00 trough). More activity produces more classifier state changes. **The
correct reading is that the regime engine changes its mind most often when the
market is busiest** — a property of the classifier, not a participant
behaviour that could be traded.

Classifying it otherwise would be exactly the post-hoc narrative failure
Pillar 7 exists to prevent. **Edge-source class: H (Measurement Artifact).**
