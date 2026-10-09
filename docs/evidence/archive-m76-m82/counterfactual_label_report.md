# M80 PHASE 4 — COUNTERFACTUAL LABELS

Each feature's IC recomputed against forward returns starting k bars after the
state. k=0 shares C_t with the feature; k>=1 shares no price at all.

| feature | k=0 (shared) | k=1 | k=3 | k=6 | destroyed by k=1 |
|---|---|---|---|---|---|
| `atr` | +0.0020 | +0.0020 | +0.0020 | +0.0018 | -4% |
| `candle_body` | +0.0015 | -0.0018 | +0.0011 | +0.0004 | -23% |
| `candle_lower_wick` | -0.0056 | +0.0013 | +0.0027 | -0.0009 | 76% |
| `candle_return` | -0.0337 | -0.0086 | -0.0086 | -0.0029 | 74% |
| `candle_upper_wick` | +0.0059 | +0.0033 | -0.0008 | +0.0033 | 43% |
| `close_price` | +0.0016 | +0.0019 | +0.0020 | +0.0021 | -19% |
| `distance_from_prev_high` | -0.0325 | -0.0118 | -0.0095 | -0.0032 | 64% |
| `distance_from_prev_low` | -0.0305 | -0.0092 | -0.0073 | -0.0013 | 70% |
| `rolling_range` | +0.0026 | +0.0018 | +0.0008 | +0.0013 | 31% |
| `true_range` | +0.0014 | +0.0011 | +0.0022 | -0.0005 | 21% |

## Which findings survive label redesign?

**None at full strength.** The three features EDC-01 ranked highest lose 64-74%
of their IC the moment the shared price is removed, and `candle_lower_wick`
reverses sign entirely.

A residual survives at k=1 (-0.009 to -0.012) and decays to ~-0.003 by k=6. That
residual is the only candidate for genuine short-horizon structure in the entire
programme. It is 3-4x smaller than what was reported, and its magnitude sits near
the block-permutation ceiling.

**It cannot be attributed.** Residual microstructure noise in C_t+1 would produce
exactly this decay profile, and separating that from real mean reversion requires
a quote series the corpus does not contain.
