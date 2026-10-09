# ATTACK 3 — CAUSALITY AND CONSTRUCTION (corrected)

## 3.0 RETRACTION

An earlier version of this file claimed the effective sample size is ~N/h, giving
a ceiling of 0.0192 that would have killed the h=12 finding. **That claim was
wrong and is retracted.** Overlapping forward windows inflate the variance of the
*mean* of Y, but the permutation null of a *correlation* depends on the joint
dependence of X and Y — and the feature series are nearly serially uncorrelated
in rank space (measured: lag-12 rho ~ +0.06, lag-144 and beyond ~ 0.00). A
near-white X means the overlap in Y barely inflates the correlation null.

Empirical block permutation confirms it. Ceilings are flat across block lengths
of 1, 5 and 20 trading days — the signature of dependence that is NOT being
under-modelled:

| horizon | feature | real IC | 1d block | 5d block | 20d block | vs 20d |
|---|---|---|---|---|---|---|
| 1 | candle_return | -0.0318 | 0.0038 | 0.0050 | 0.0050 | **6.4x** |
| 1 | distance_from_prev_low | -0.0296 | 0.0039 | 0.0048 | 0.0045 | **6.5x** |
| 12 | distance_from_prev_low | -0.0182 | 0.0064 | 0.0059 | 0.0060 | **3.0x** |
| 12 | candle_return | -0.0142 | 0.0044 | 0.0040 | 0.0038 | **3.7x** |

**The overlap attack failed.** It was the strongest attack I could construct on
the statistics, and the finding survived it.

## 3.1 THE SHARED-PRICE ATTACK — this one succeeds

`candle_return` at t is (C_t - C_t-1)/C_t-1. The h=1 forward return is
(C_t+1 - C_t)/C_t. **Both contain C_t, with opposite signs.** If C_t carries any
measurement noise e_t — bid-ask bounce, a stale print, rounding to the vendor's
wire precision — then e_t enters the feature positively and the label negatively,
manufacturing negative correlation from nothing. This is Roll (1984)'s bid-ask
bounce, and it is a property of the arithmetic, not of gold.

Decisive test: recompute the IC against a forward return that starts one bar
later (C_t+1 -> C_t+2), which shares NO price with the feature.

| feature | IC (shares C_t) | IC (no shared price) | destroyed |
|---|---|---|---|
| candle_return | -0.0318 | **-0.0071** | **78%** |
| distance_from_prev_low | -0.0296 | **-0.0083** | **72%** |
| distance_from_prev_high | -0.0292 | **-0.0093** | **68%** |

**68-77% of the headline effect is a shared-price artifact.** The residual
(-0.007 to -0.009) sits only ~1.5-2x above the block ceiling, versus 6-8x before.

### Why this cannot be resolved with the current corpus

The residual cannot be cleanly attributed, because the LSE payload carries **no
bid/ask** (B-03 open; DOC-11 §11, confirmed empirically in M77). Without a quote
series there is no way to separate genuine mid-price mean reversion from residual
microstructure noise. The question is not open pending analysis — it is
**unanswerable with this data**.

## 3.2 Other alternative explanations, tested

| alternative | verdict |
|---|---|
| Volatility clustering | Rejected as driver: IC(atr) ~ -0.003 at h=12, 0.25x its own ceiling. |
| Drift | Rejected: baseline drift is POSITIVE at every horizon; the finding is negative. |
| Session effects | Rejected: conditioning on session did not strengthen anything (Phase 3). |
| Regime imbalance | Rejected: conditioning on regime did not strengthen anything (Phase 4). |
| Lookback construction | **Not rejected** — `distance_from_prev_high/low` are mechanically ~0 when price is at an extreme, and the same shared-price logic applies. Their collapse (72%, 68%) matches `candle_return`'s (77%). |
| Survivorship | Not applicable: one instrument, no selection on outcome. |
