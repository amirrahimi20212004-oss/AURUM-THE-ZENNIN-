# M80 PHASE 2 — FEATURE DEPENDENCY GRAPH

Formulas read verbatim from `intelligence/features.py`.

| feature | formula | contains C_t | form | shares with label |
|---|---|---|---|---|
| `close_price` | `C_t` | **+1** | level | C_t |
| `candle_return` | `C_t - O_t` | **+1** | difference | C_t |
| `candle_body` | `abs(C_t - O_t)` | +1 (sign destroyed by abs) | difference | weak |
| `candle_upper_wick` | `H_t - max(O_t, C_t)` | **-1** (when C_t>O_t) | difference | C_t |
| `candle_lower_wick` | `min(O_t, C_t) - L_t` | **+1** (when C_t<O_t) | difference | C_t |
| `true_range` | `max(H_t-L_t, abs(H_t-C_t-1), abs(L_t-C_t-1))` | none | difference | none |
| `distance_from_prev_high` | `C_t - H_t-1` | **+1** | difference | C_t |
| `distance_from_prev_low` | `C_t - L_t-1` | **+1** | difference | C_t |
| `rolling_range` | `max(H,20) - min(L,20)` | none | difference | none |
| `atr` | `mean(TR, 14)` | none | difference | **denominator of forward_return_atr** |
| `ema_close_1h` | `EMA_50 over 600 1h closes` | none (1h series) | level | none |
| `rolling_data_availability` | `count/lookback` | none | ratio | none (constant in this corpus) |
| `session_id` | `classify_session(close_time_t)` | none | categorical | timestamp only |

## The shared-observation cluster

Six features are built on C_t: `close_price`, `candle_return`, `candle_body`,
`candle_upper_wick`, `candle_lower_wick`, `distance_from_prev_high`,
`distance_from_prev_low`. Every forward label is also built on C_t. These are
not independent measurements of the market -- they are different arrangements of
the same number.

Three features share an ATR window with `forward_return_atr`'s denominator:
`atr`, `true_range`, and (indirectly) everything normalised by ATR.
