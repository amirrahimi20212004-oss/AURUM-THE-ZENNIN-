# M81 PHASE 1 — FORMAL DEPENDENCY AUDIT

Every row derived from `intelligence/features.py` source, not from memory or
documentation. `latest_price_used` is the newest price the feature touches when
computed at state t. `safe_for_label_start` is the first candle index whose
prices the label may use without violating M81's non-negotiable rule.

| feature | exact formula | price dependencies | latest price used | safe_for_label_start |
|---|---|---|---|---|
| `close_price` | `C_t` | C_t | **C_t (candle t close)** | t+1 |
| `candle_return` | `C_t - O_t` | C_t, O_t | **C_t** | t+1 |
| `candle_body` | `abs(C_t - O_t)` | C_t, O_t | **C_t** | t+1 |
| `candle_upper_wick` | `H_t - max(O_t, C_t)` | H_t, O_t, C_t | **C_t** | t+1 |
| `candle_lower_wick` | `min(O_t, C_t) - L_t` | O_t, C_t, L_t | **C_t** | t+1 |
| `true_range` | `max(H_t-L_t, abs(H_t-C_t-1), abs(L_t-C_t-1))` | H_t, L_t, C_t-1 | **H_t/L_t (candle t)** | t+1 |
| `distance_from_prev_high` | `C_t - H_t-1` | C_t, H_t-1 | **C_t** | t+1 |
| `distance_from_prev_low` | `C_t - L_t-1` | C_t, L_t-1 | **C_t** | t+1 |
| `rolling_range` | `max(H, 20) - min(L, 20)` ending at t | H,L over t-19..t | **H_t/L_t** | t+1 |
| `atr` | `mean(true_range, 14)` ending at t | H,L,C over t-14..t | **H_t/L_t** | t+1 |
| `ema_close_1h` | `EMA_50` over 600 closed 1h candles | 1h closes <= t | **last closed 1h close <= t** | t+1 |
| `rolling_data_availability` | `count(available)/lookback` | none (counts) | none | t |
| `session_id` | `classify_session(close_time_t)` | none (timestamp) | none | t |

## Binding constraint

Eleven of thirteen features touch a price inside candle t, and the newest such
price is always **C_t** or a same-candle extreme (H_t/L_t), all stamped at
candle t's close. `rolling_data_availability` and `session_id` touch no price at
all, but they cannot relax the constraint: the corpus is shared, so the label
must be safe for the *most* dependent feature.

**Therefore `safe_for_label_start = t+1` for the corpus as a whole.** No label
may use any price from candle t or earlier.
