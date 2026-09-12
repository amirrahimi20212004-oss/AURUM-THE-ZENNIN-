# SECTION C — ATTACHMENT RULES

One rule governs: **a state may only carry information that was public at that
state's own evaluation time.**

Three timestamps are tracked per source, because conflating them is exactly how
positioning data leaks.

| source | timestamp_of_observation | timestamp_of_public_availability | effective_timestamp | leakage risk |
|---|---|---|---|---|
| **COT** | CFTC Tuesday snapshot (`date`) | **Friday release (`release_date`)** | = release | **CRITICAL — quantified below** |
| **Tick activity** | bar close | bar close | = bar close | Low — same-bar, no revision |
| **Cross-market** | peer bar close | peer bar close | = peer bar close | Moderate — forward-fill across a closed market imports a later price |
| **Spread** *(T2)* | tick timestamp | tick timestamp | = tick timestamp | Low |
| **Options OI** *(T3)* | prior session settle | next-day publication | = publication | HIGH — OI is settled overnight, never intraday |

## The COT guard, and proof it is load-bearing

The snapshot precedes publication by three days. Joining on `date` uses
information nobody had.

The validator measures the size of that error directly, by comparing which
report each join selects:

```
naive snapshot-date join would differ : 148,264 / 243,676 states = 60.84%
when it differs, it imports a report published 2 days in the FUTURE (median)
```

**Nearly two-thirds of the corpus would have carried future information.** The
`release_date` field the vendor supplies is what makes this avoidable, and this
is the second time it has proved decisive — M86 Phase 1's COT study used it for
the same reason.

Measured staleness of the attached report: min 0 days, **median 4**, p90 6,
max 7 — exactly the profile of weekly data with a Friday release, and a useful
standing check that the join has not silently shifted.

## Normalisation rules, both forced by prior failures

**N-TRAIL** — level-like quantities become strictly trailing percentiles,
ranked against `[i−window, i−1]`, never against themselves or anything later.
Aurum's tick-activity series is non-stationary by **14× across adjacent
quarters**; a global rank would encode calendar rather than participation, which
is precisely the Simpson's paradox that destroyed `close_price` in EDC-01.

Sanity check that it worked: `tick_activity_pct` occupies its own tail
symmetrically — **10.53%** above 0.90 and **10.79%** below 0.10, as a trailing
percentile should.

**N-RAW** — magnitude studies use raw returns, never `forward_return_atr`. M86
proved the ATR denominator inverts the sign of every volatility-correlated
relationship: four of four cells flipped, +0.32 raw becoming −0.05 normalised.
ATR normalisation remains permitted for *directional* work, where a positive
denominator cannot change a sign.

## Validation — six checks, all passing

| # | check | result |
|---|---|---|
| 1 | every attached COT report was public at the state's own time | **PASS** |
| 2 | COT staleness ≥ 0 (no future-dated report) | **PASS** |
| 3 | COT snapshot ≤ release (vendor sanity) | **PASS** |
| 4 | trailing percentile in [0,1] and **absent** at corpus open, never fabricated | **PASS** |
| 5 | cross-market absent when the peer market was closed, never forward-filled | **PASS** (28.0% populated) |
| 6 | **naive join would have leaked** | **60.84% of states, 2 days median lead** |

`validate_corpus.py` exits non-zero on any failure, so this is a gate rather
than a report.

## Known residual risks, stated rather than hidden

- **Revisions.** The CFTC revises COT occasionally. The vendor exposes one row
  per week with a `created_at`, not a revision history, so a revised value would
  silently replace the original. **Aurum cannot currently detect this**, and any
  long-horizon COT result carries that caveat.
- **`volume_semantics = 'unknown'`.** Tick-count semantics were verified
  empirically for spot (224 ticks → `volume: 224`), not confirmed by the vendor.
- **Synthetic candles.** Four of the twelve cross-market instruments (DXY, VIX,
  US2Y, US10Y) are `synth_candle_classes` — synthesised, not a native tape.
  None is in T1, but any extension must account for it.
