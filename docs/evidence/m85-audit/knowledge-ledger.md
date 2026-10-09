# M85 PHASE 7 — FINAL KNOWLEDGE LEDGER

## A. Proven — would require extraordinary evidence to overturn

1. **A forward label anchored on C_t, paired with features that are
   rearrangements of C_t, manufactures negative correlation from arithmetic
   alone.** Predicted from source formulas before any result was consulted;
   10 of 10 feature IC signs correct; 78% of the headline effect destroyed when
   the anchor moved one bar, while the baseline moved <0.3%.
2. **Conventional validation does not detect it.** Permutation nulls, block
   permutation, negative controls, Bonferroni correction and out-of-time
   partitioning were all passed by a finding that was subtraction.
3. **Break-even arithmetic.** Realised payoff 1.750 : 1.193 gives a break-even
   win rate of 40.54%. Required IC = friction / (sd(y) × E[z|decile] × ATR).
   Both are definitions applied to measured inputs.
4. **More observations of the same kind cannot rescue an effect of this size.**
   SE ∝ 1/√n, so another 1,000,000 states moves the 60-minute gap from 17.4 to
   39.4 standard errors *away* from break-even.
5. **Volume is present on all 247,737 XAU/USD 5m candles and was used in zero
   analyses**, with `volume_semantics = 'unknown'`.
6. **Daily candles cannot be built for XAU/USD**: 538 windows considered, 0
   built — the 17:00–18:00 NY pause leaves 23 hourly bars in a 24-hour window.
7. **Bid and ask exist nowhere in the persistence layers.** B-03 has been open
   since the beginning and was not advanced by ingesting real data.

## B. Strongly supported — likely true, not yet immutable

1. **A small real regularity exists in dealer-quoted series**: IC ≈ −0.0136 at
   15 minutes, reproduced to three decimal places on XAU/USD and EUR/USD across
   four years and every market regime.
2. **It is non-monotone and therefore untradeable at any cost level.** Decile
   profiles are hump-shaped (4 of 9 descending steps against 4.5 by chance), and
   at h=3 the extreme deciles are ordered *against* the effect's own sign.
3. **It is a property of quoting, not of the market being quoted.** Magnitude
   tracks lag-1 return autocorrelation; the one centrally-matched instrument has
   positive autocorrelation and reverses. Prediction stated before measurement.
4. **`distance_from_prev_low`, `distance_from_prev_high` and `candle_return` are
   one relationship**, not three.
5. **Stops overshoot ~46% of the time by ≥0.15R**, consuming 41–96% of net loss.
   *(Replicated twice — but currently unauditable; see Phase 4.)*
6. **Conditioning on market state adds nothing**: 0 of ~1,020, then 0 of 130.
7. **Aurum measures itself reliably and the market unreliably.**

## C. Unresolved — cannot currently be answered

1. **Whether the residual −0.008 IC is genuine mean reversion or residual
   microstructure noise.** Requires a quote series. No amount of OHLC analysis
   closes it.
2. **What true execution friction is.** The 0.25 is configured, not measured —
   *both* components. Break-even would be reached below ~0.06 price units at
   h=12; DOC-16 §5 puts gold spreads at "tens of cents", which makes that
   implausible but not excluded.
3. **Whether multi-day horizons contain tradeable structure.** Not tested and
   failed — *unmeasurable*, needing 20–244 years of history.
4. **What `volume` counts.** Populated, unused, units unconfirmed.
5. **Anything about depth, queue position, or fill realism.** Liquidity-sweep
   behaviours are *undefinable* here, not merely unmeasured.
6. **Whether the market-type reversal generalises.** One exchange-traded
   instrument, two sessions.
7. **Everything the holdout would have told us.** Never read; every number in
   the programme is in-sample.

## D. Disproven — claims the programme now rejects

1. Short-horizon mean reversion in gold at IC −0.032. *(78% construction.)*
2. Impulse exhaustion (H-M76-1). *(A volatility effect wearing a structure
   costume.)*
3. Regime age, volatility direction and short asymmetry as predictors
   (H-M76-2/4/5).
4. "Session effects exceed feature effects." *(Sample-size illusion.)*
5. "`close_price` is predictive." *(Simpson's paradox.)*
6. "`regime=uncertain × close_price` carries IC −0.096." *(EMA burn-in window.)*
7. "Four of eleven features retained." *(Exactly the four sharing C_t.)*
8. "`distance_from_prev_low` is a distinct survivor." *(One of three readings of
   one relationship.)*
9. "Trend Pullback's losses are an execution problem." *(29.2% is below the
   33.3% it would need with flawless execution.)*
10. "Year-sign-consistency is evidence." *(Random data produced more of it.)*
11. "The L1 contract already models bid/ask." *(It does not.)*
12. "Effective sample size is N/h." *(Retracted; block permutation gave ~0.006.)*
13. "Friction is partly measured." *(Corrected by this audit: it is entirely
    configured.)*
