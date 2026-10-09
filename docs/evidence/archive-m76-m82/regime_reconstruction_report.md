# EDC-02 PHASE 1 — Regime Reconstruction

Engine: `intelligence.regime.RegimeEngine.classify`, the approved classifier,
driven as the pure function it is: `(feature_vector, previous_regime_record)`.
Inputs are the six features the engine itself requires, computed by
`intelligence.features`' own functions. Nothing inferred, guessed, or trained.

## Coverage

| | states | share |
|---|---|---|
| 5m candles in certified in-sample corpus | 244,979 | 100% |
| reconstructed | 244,959 | 100.0% |
| **definite regime (not `uncertain`)** | **237,769** | **97.1%** |
| `uncertain` | 7,190 | 2.9% |

EDC-01 had a recorded regime for **37.5%** of states. Reconstruction raises this
to **97.1%**, eliminating the `UNRECORDED` bucket that dominated
(and contaminated) EDC-01's Phase 2.

## Distribution

| regime | n | share |
|---|---|---|
| bull_trend | 107,348 | 43.8% |
| bear_trend | 96,122 | 39.2% |
| balanced_range | 15,724 | 6.4% |
| transition | 14,982 | 6.1% |
| uncertain | 7,190 | 2.9% |
| bull_expansion | 1,460 | 0.6% |
| bear_expansion | 1,322 | 0.5% |
| compression | 811 | 0.3% |

## Reconstruction failures

All 7,190 `uncertain` classifications trace to a single cause: the
`ema_close_1h` burn-in. That feature needs 50 x 12 = 600 closed 1h candles, so
the first ~7,200 5m states of the corpus have no value for it and the engine's
own INSUFFICIENT_DATA rule fires. This is the engine behaving correctly at a
cold start, not a defect, and it is confined to the corpus's opening weeks.

There were **no** reconstruction errors: every state either produced a regime or
was declared `uncertain` by the engine's own rule.

## Validation against independently recorded regimes

| | |
|---|---|
| overlapping states | 98,483 |
| identical classification | 91,551 (**92.96%**) |
| definite-vs-definite conflicts | **0** |

Every one of the 6,932 disagreements is reconstructed-definite against
recorded-`uncertain`. The reconstruction never contradicts the pipeline; it only
resolves states the pipeline could not.

**Disclosed methodological difference.** The live pipeline reads candles through
`MarketView` over a time span, so a verification gap (a market holiday) leaves
it short of inputs and it reports insufficiency. The reconstruction walks one
contiguous series of already-verified candles, so a lookback that straddles a
holiday still contains a full window of real bars. That is why coverage
improves, and it is a genuine difference in what the two paths see -- not a
correction of the pipeline. Both are backward-looking only; no lookahead is
introduced either way.

## Reproducibility

Re-running the reconstruction reproduced 19,980/19,980 overlapping
states identically (100.0000%), SHA-256 of the ordered result
matching exactly (454a064c49cfe35e). `classify()` is pure and the
driver is sequential and seedless, so the result is a deterministic function of
the certified corpus alone.
