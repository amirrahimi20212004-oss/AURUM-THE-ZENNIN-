# M82 PRE-REGISTRATION

Written before any M82 statistic was computed. Fixed.

## Phase 2 — horizon decay: what each hypothesis predicts

Bid-ask bounce is a ONE-PERIOD effect: the noise in a single print reverses on
the next print and contributes nothing thereafter. Genuine structure decays
gradually as information is absorbed.

Let `ratio(h) = |IC(h)| / null(n_h)` using the size-matched ceiling.

- **MICROSTRUCTURE** if `ratio` falls below 1.0 by h=6 (30 minutes), i.e. the
  effect is gone within a few prints.
- **STRUCTURAL** if `ratio` stays above 1.0 through h=24 (2 hours) AND the
  sequence ratio(1) >= ratio(3) >= ... is monotone non-increasing.
- **AMBIGUOUS** otherwise (e.g. survives to h=24 but non-monotone, or dies
  between h=6 and h=24).

## Phase 3 — time aggregation: what each hypothesis predicts

Bounce lives inside one bar. Aggregating to a coarser bar averages it away at
roughly 1/sqrt(k) for a k-fold aggregation, and the label's own anchor moves
further from the contaminated print.

- **MICROSTRUCTURE** if `ratio` falls below 1.0 at 15m.
- **STRUCTURAL** if `ratio` remains above 1.0 at both 15m and 1h.
- **AMBIGUOUS** otherwise.

**Disclosed substitution:** the brief asks for 5/15/30/60-minute aggregation.
`marketdata.candles.TIMEFRAME_SECONDS` supports only {1m, 5m, 15m, 1h, 4h} --
**30m is not a timeframe this platform can build**, and inventing one would be a
new construction, which M82 forbids. Substituting **4h** as the coarsest rung
gives a wider aggregation range than requested (5m -> 15m -> 1h -> 4h, 48x)
rather than a narrower one.

## Phase 4 — cross-asset

- **GENERALISES** if the sign matches XAU/USD and `ratio` > 1.0 on at least one
  other certified instrument.
- **DOES NOT GENERALISE** if sign flips or ratio <= 1.0 on both.

## Phases 5-7 — leave-one-out

A signal is **CARRIED BY** a single stratum if removing that stratum alone drops
`ratio` below 1.0. A signal is **BROADLY DISTRIBUTED** if it stays above 1.0
with any single year, regime, or session removed.

## Phase 9 — grades (fixed definitions)

- **A** survives every attack AND friction/edge <= 1.0
- **B** survives every attack, friction/edge > 1.0
- **C** survives most attacks (fails 1-2)
- **D** survives few attacks (fails 3+)
- **F** fails horizon-decay or aggregation, i.e. is consistent with microstructure

No grade may be raised because a result is interesting.
