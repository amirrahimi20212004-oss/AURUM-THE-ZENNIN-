# M84 PHASE 6 — RESEARCH EFFICIENCY AUDIT

## What was analysed

| quantity | count |
|---|---|
| **States analysed** (clean, contamination-free labels) | **677,429** |
| — XAU/USD 5m (M81) | 243,676 |
| — EUR/USD 5m (M83) | 262,950 |
| — NAS100 5m (M83) | 67,056 |
| — XAU/USD 15m / 1h / 4h | 81,258 / 19,319 / 3,170 |
| — plus EDC-01's superseded contaminated pass | 243,690 |
| **Grand total state-observations** | **921,119** |
| **State × horizon labelled outcomes** (clean, 6 horizons) | **4,064,574** |
| **Trades analysed** | **290** (M76 discovery 130 + M77 validation 160) |
| — of which losses | 193 |
| **Features tested** | 13 in the engine; 11 screened × 6 horizons = 66 cells |
| **Conditions tested** | ~1,020 (EDC-02) + 130 (M81) + ~100 (M83 partitions) + 31 (M84) ≈ **1,280** |
| **Hypotheses pre-registered and adjudicated** | **8** (H-M76-1…8), Bonferroni α = 0.00625 |
| — PASS | 2 — **both about execution, neither about signal** |
| — FAIL | 3 |
| — INCONCLUSIVE | 1 |
| — UNTESTABLE (sample never reached) | 1 |
| — negative control, correctly failed | 1 |

## How much uncertainty remains?

Very little about the **magnitude** of what has been measured, and almost all of
what remains is not statistical.

The binding conclusion of M76–M83 is not "the effect is indistinguishable from
zero" — several effects clear their permutation null. It is **"the effect is one
to two orders of magnitude too small to pay measured friction."** That is a
statement about effect *size*, and sample size does not move effect size.

## If another 1,000,000 states were analysed tomorrow?

| horizon | observed IC | required IC | distance now | distance after +1,000,000 |
|---|---|---|---|---|
| 5 min | 0.00836 | 0.17200 | 80.8 σ | **182.5 σ** |
| 15 min | 0.01359 | 0.09808 | 41.7 σ | **94.2 σ** |
| 60 min | 0.01124 | 0.04654 | 17.4 σ | **39.4 σ** |
| 360 min | 0.00801 | 0.01721 | 4.5 σ | **10.3 σ** |

More states move every cell **further** from break-even, because they shrink the
error bar around an effect that is already too small. For the conclusion to
reverse, the true IC at h=12 would have to be 0.047 while 243,676 observations
reported 0.011 — a 17-standard-error error.

**Probability the conclusion changes materially: below 5%, and essentially none
of that 5% is statistical.**

The residual uncertainty lives in four places, none of which "more states of the
same kind" addresses:

1. **New instruments** (~3%). The market-type sign reversal in M83 rests on a
   single exchange-traded instrument, n=67,056, with two sessions. A second one
   could overturn that specific finding — though not the economics.
2. **The unmeasured spread** (~1%). 0.15 of the 0.25 friction has never been
   measured. A materially smaller true spread moves the h=72 shortfall from 2.2×
   toward 1.3×. It cannot close 4.2× at h=12.
3. **Volume, present and never used** (~1%). It could decompose M83's
   non-monotone hump. It cannot change the required-IC arithmetic.
4. **Long horizons** (~0%, but for an instructive reason). Multi-day horizons
   are where friction becomes affordable — and reaching a measurable signal
   there needs **20 to 244 years** of history. Another million 5m states does
   nothing for it; the constraint is calendar time, not observation count.

## The nonlinearity objection, answered

A rank correlation only sees monotone relationships, so a natural rescue is
"the edge is there but Spearman cannot see it." M84 Phase 4 tests this directly
with mutual information, which is non-parametric and captures nonlinear
dependence of any shape.

The result: the highest-MI feature at every reliable timeframe is **`atr`** —
information about the *magnitude* of the next move, not its direction. The
directional features that occupied M82 and M83 never win a cell. The edge is not
hiding behind a nonlinearity; the informative channel is real, well known
(volatility clustering), and not directional.

## Efficiency verdict

The programme spent 921,119 state-observations and 290 trades to establish, at
high confidence, that **the effects in this data are 18–357× too small to
trade**. That is an expensive way to reach a negative result, and it was reached
mostly by fixing the instrument rather than by gathering data: M81 changed one
label anchor, cost nothing, and destroyed 78% of the headline finding in 114
seconds.

The cheapest experiment in the programme was the most decisive one.
