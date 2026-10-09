# M81 FINAL VERDICT — MEASUREMENT INTEGRITY

## 1. Which findings survive M81?

The unconditional drift; the New York session's excess expectancy
(d = 0.037); a residual mean-reversion signal in `distance_from_prev_high`,
`distance_from_prev_low` and `candle_return` at 1.2-1.9x the clean null; and
EDC-02's negative result, which is strengthened rather than weakened.

## 2. Which findings disappear?

Short-horizon mean reversion at its reported magnitude (78% was construction),
and the regime-conditioned expectancies (`uncertain` -79%, `balanced_range`
-70%). `candle_lower_wick` and `candle_upper_wick` fall below the null entirely.

## 3. Which findings reverse sign?

`regime=bear_expansion` (+0.336 -> -0.181), plus two ~zero ICs. None was
significant in either corpus. No *significant* finding reversed.

## 4. Does any market structure remain after contamination removal?

**Yes, but barely.** Three features hold ICs of 0.007-0.011 against a clean
permutation ceiling of 0.0058. That is real in the sense that permuted data does
not produce it, and trivial in every other sense -- it explains roughly **0.01%**
of forward-return variance.

The most interesting survivor is not a feature at all. `session=new_york` carries
+0.081 ATR of excess expectancy at p = 2.0e-16, and it changed by **-0.4%** under
relabelling because `session_id` is computed from a timestamp and touches no
price. It could never have been contaminated. It is the cleanest measurement
Aurum has about the market.

## 5. Does any surviving structure exceed its corrected null ceiling?

Yes: `distance_from_prev_high` at 1.62x (h=1), `distance_from_prev_low` at 1.45x
(h=1) and 1.92x (h=12), `candle_return` at 1.23x. **No conditional cell exceeds
the pre-registered 4.5x bar -- 0 of 130, unchanged from EDC-02.**

## 6. Does any surviving structure exceed Aurum's measured friction burden?

**No. Nothing comes close.** Friction/edge is 20.3x at h=1, 4.5x at h=12, 2.4x at
h=72. The best case is off by more than a factor of two, and that is before
M77's ~46% stop-overshoot tax, which this calculation ignores.

## 7. Is further market discovery justified before obtaining bid/ask data?

**No.** Three independent reasons:

1. **The ceiling is now visible.** The strongest clean relationship in 243,676
   states sits at 1.9x its null and 0.01% of variance. Further screening of the
   same thirteen features on the same instrument cannot plausibly clear a 2.4x
   friction gap.
2. **The binding question is unanswerable here.** Whether the residual is real
   mean reversion or residual microstructure noise requires a quote series. The
   corpus has none, and no further OHLC analysis closes that gap.
3. **The one clean signal points away from features.** The New York session
   effect survived because it uses no price. If anything deserves the next look
   it is timestamp- and calendar-derived conditioning, not more price features --
   and that is a narrow, cheap question, not a discovery programme.

What *is* justified without new data: applying the C_t+1 convention to the
trade-level research (M76/M77 forensics were never re-measured under it), and
building L2 for EUR/USD and NAS100 so the New York result can be tested for
cross-asset persistence. Both are hours of work, not milestones.

## The methodological result

M81 changed one thing -- the label anchor -- and 78% of the platform's headline
market finding evaporated while its baseline moved by less than 0.3%. Every
destroyed result depended on a price-derived quantity sharing C_t with the label;
every stable result used no price or no feature. That is not a coincidence
discovered after the fact: M80 predicted the partition from source formulas, and
M81 confirmed it on a rebuilt corpus.

The measurement framework is now trustworthy. What it measures is very small.
