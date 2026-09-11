# M84 PHASE 5 — EXECUTION AUDIT

Assume **perfect prediction**. Inject M77's measured execution costs. How good
would a signal actually need to be?

Every input is measured, not assumed — with one exception, flagged because it
is load-bearing: the 0.15 spread inside the 0.25 friction has **never been
measured**.

> **Correction (M85 Phase 5).** This audit originally stated that slippage was
> measured on fills and only the spread assumed. That is wrong. `CostModel` in
> `research/execution.py` has **no defaults** on either component, and DOC-11
> §5/§11 defers both magnitudes to B-03: *"the actual numeric spread/slippage
> values for XAU/USD … remain explicitly deferred, not fabricated."* **The whole
> 0.25 is configured, not measured.** What M77 measured is stop *overshoot* — an
> intra-bar path property of the OHLC data, not broker friction.

| input | value | source |
|---|---|---|
| round-trip friction | 0.25 price units | **CONFIGURED, not measured** — DOC-11 §5/§11, B-03 open |
| realised win | +1.750R | M77, designed 2.0 |
| realised loss | −1.193R | M77, designed 1.0 — the stop-overshoot tax |
| stops overshooting ≥0.15R | ~46% | M77, replicated on two independent samples |
| median ATR | 1.0629 price units | M83, clean corpus |
| observed win rate | 29.2% | M76, Trend Pullback |
| observed expectancy | −0.335R | M76, CI wholly below zero |

## Required win rate

| payoff | break-even win rate |
|---|---|
| designed 2.0 : 1.0 | **33.33%** |
| **realised 1.750 : 1.193** | **40.54%** |
| observed | 29.20% |

**Shortfall: 11.34 percentage points.** Stop overshoot accounts for 7.21 of
those points; the remaining 4.13 points is signal. Even with flawless
execution — no overshoot, the designed 2:1 intact — a 29.2% win rate still
loses money. This is the arithmetic behind M84 Phase 2 classifying Trend
Pullback as **structural absence** rather than execution friction.

## Required expectancy

Break-even is +0.000R by definition. Observed is −0.335R, so **+0.335R per
trade** of improvement is required — against a realised risk unit that is
itself 19.3% larger than the designed one.

## Required IC

Trading the extreme decile of a signal with rank-IC *r* returns, per
observation, `r × sd(y) × E[z|decile] × ATR_median` price units. Break-even
sets that equal to 0.25.

| horizon | minutes | sd(y) | **required IC** | best measured IC | shortfall |
|---|---|---|---|---|---|
| 1 | 5 | 0.7627 | **0.17573** | 0.00930 | **18.9×** |
| 3 | 15 | 1.3381 | **0.10016** | 0.01360 | **7.4×** |
| 6 | 30 | 1.9412 | **0.06904** | — | — |
| 12 | 60 | 2.8428 | **0.04715** | 0.01120 | **4.2×** |
| 24 | 120 | 4.2437 | **0.03158** | — | — |
| 72 | 360 | 7.7663 | **0.01726** | 0.00800 | **2.2×** |

## In standard errors, and in variance

At n = 243,676 the standard error of a rank correlation is ≈ 0.00203.

| horizon | observed | required | distance | observed IC² | required IC² | ratio |
|---|---|---|---|---|---|---|
| 5 min | 0.00930 | 0.17573 | **82.2 σ** | 0.0086% | 3.09% | 357× |
| 15 min | 0.01360 | 0.10016 | **42.7 σ** | 0.0185% | 1.00% | 54× |
| 60 min | 0.01120 | 0.04715 | **17.7 σ** | 0.0125% | 0.22% | 18× |
| 360 min | 0.00800 | 0.01726 | **4.6 σ** | 0.0064% | 0.03% | 5× |

## How good would a signal actually need to be?

**It would need to explain between 18 and 357 times more variance than
anything Aurum has ever measured — just to break even.**

In plain terms: a signal at the 60-minute horizon must explain 0.22% of forward
return variance to cover costs. The best contamination-free relationship in
243,676 states explains 0.0125%. Break-even is not a near miss; it is a
different order of magnitude.

Three things are worth stating precisely because they cut against the
comfortable reading:

1. **Break-even is the floor, not the target.** Every number above buys zero
   profit. A signal worth deploying must clear it by a margin that pays for
   variance, drawdown and capital.
2. **The 2.2× at 6 hours is the closest Aurum has come**, and Phase 4 shows the
   gap keeps closing with horizon — until the measurement dissolves. Every cell
   beyond 6 hours where friction becomes affordable sits **below its own noise
   ceiling**.
3. **The spread is assumed.** If the true round-trip spread were 0.05 rather
   than 0.15, friction falls to 0.15 and the h=72 shortfall falls from 2.2× to
   ~1.3×. That single unmeasured number is the only input in this audit that
   could move a verdict, and measuring it requires quote data.
