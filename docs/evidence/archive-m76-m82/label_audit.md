# M80 PHASE 1 — LABEL AUDIT

All labels read from `research_runner/state_sampler.py` and `research/execution.py`.

| label | exact formula | timestamps | prices | shares with features |
|---|---|---|---|---|
| `forward_return` | `(C[t+h] - C[t]) / C[t]` | t, t+h | **C_t**, C_t+h | **C_t** |
| `forward_return_atr` | `(C[t+h] - C[t]) / ATR_t` | t, t+h, ATR window | **C_t**, C_t+h, ATR_t | **C_t AND ATR_t** |
| `max_favourable_excursion` | `max(H over t+1..t+h) - C[t]` | t+1..t+h | **C_t**, H window | **C_t** |
| `max_adverse_excursion` | `min(L over t+1..t+h) - C[t]` | t+1..t+h | **C_t**, L window | **C_t** |
| `r_multiple` (M76/M77) | `(exit - entry) / abs(entry - stop)` | fill, exit | entry, exit, stop | **stop_distance is a feature AND the label's denominator** |

## Classification

| label | class | reason |
|---|---|---|
| `forward_return` | **STRUCTURALLY SHARED** | C_t is the label's base AND an input to 6 of 13 features. |
| `forward_return_atr` | **STRUCTURALLY SHARED (doubly)** | shares C_t, and its denominator ATR_t is itself a feature under test. Correlating `atr` against a label divided by `atr` is not a clean test. |
| `max_favourable_excursion` | **STRUCTURALLY SHARED** | anchored on C_t. |
| `max_adverse_excursion` | **STRUCTURALLY SHARED** | anchored on C_t. |
| `r_multiple` | **PARTIALLY SHARED** | `stop_distance` is the denominator. Note the mechanical effect runs OPPOSITE to M76's observed finding (fixed-price-unit costs make large stops score BETTER in R, while M76 reported large stops scoring worse), so M76's stop-distance result is not explained by this artifact. It failed replication in M77 for other reasons. |

**No label in Aurum is independent of its features.** Every forward label is
anchored on C_t, and C_t appears in the majority of the feature set.
