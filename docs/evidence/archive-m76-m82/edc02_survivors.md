# EDC-02 SURVIVOR LIST (post-attack)

## CATEGORY A — likely artifacts

| finding | why it dies |
|---|---|
| h=1 mean reversion, headline magnitude (IC -0.032) | 68-77% destroyed by removing the shared price C_t (Attack 3.1). The remainder is unattributable without a bid/ask series that does not exist. |
| `regime=uncertain x close_price` (IC -0.096, the largest conditional IC found) | 100% of its states fall in 2021 and 76% in a single month; it is the `ema_close_1h` burn-in window. Failed leave-one-year-out with 0 usable folds. |
| `close_price` as a predictor generally | Simpson's paradox: sign-consistent within each year, pooled IC -0.0011. A non-stationary clock. |
| "Session effects are larger than feature effects" (EDC-01) | Sample-size illusion. Raw \|IC\| in `session=none` is 0.0700 (3.8x the unconditional 0.0182) yet only 2.70x its own size-matched ceiling vs 3.27x unconditional. Weaker evidence, larger number. |
| `balanced_range` expectancy (p 3.7e-04) | Fails program-wide correction (alpha 4.2e-05). |

## CATEGORY B — statistically real, economically weak

| finding | status |
|---|---|
| Residual short-horizon mean reversion after the shared-price correction (IC ~ -0.007 to -0.009) | Survives block permutation at ~1.5-2x ceiling and program-wide alpha at h=1. Friction exceeds edge by ~24x. |
| `distance_from_prev_low` at h=12 (IC -0.0182, 3.0x block ceiling) | Survives every statistical attack including leave-one-year-out. Friction/edge 2.6x. |
| `new_york x bear_trend` expectancy (+0.0812, d=+0.029) | Survives drop-worst-year with sign intact (delta falls to +0.0379). d = 0.029 is ~3% of a standard deviation. |
| Positive unconditional drift (+0.033 ATR at h=12) | The most robust number in the corpus, and it is a baseline, not an edge. |

## CATEGORY C — statistically real AND economically meaningful

**EMPTY.**

No relationship found in EDC-01 or EDC-02 has an expected edge exceeding the
execution friction Aurum has itself measured. Not one.

The honest Category C entry is a negative result:

**"Conditioning on market state does not materially strengthen predictive
structure in this corpus."** 0 of ~1,020 conditional cells beat the pre-registered
4.5x bar, and the best conditional cell (3.05x) is below the unconditional
reference (3.27x). This survived every attack because it is a null result with a
size-matched, empirically calibrated ceiling, pre-registered before any statistic
existed. It is economically meaningful in the only way a negative result can be:
it tells Aurum where not to spend the next year.
