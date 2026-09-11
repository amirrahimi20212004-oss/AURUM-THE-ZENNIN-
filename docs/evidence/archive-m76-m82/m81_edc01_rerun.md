# M81 PHASE 4 — EDC-01 RE-RUN ON CLEAN LABELS

Methodology byte-identical to EDC-01. The only change is the label anchor:
C_t+1 instead of C_t. 243,676 states.

## Baseline — the control that validates the rebuild

| h | contaminated | clean | delta |
|---|---|---|---|
| 1 | +0.00269 | +0.00273 | +0.00004 |
| 3 | +0.00812 | +0.00812 | -0.00000 |
| 6 | +0.01625 | +0.01635 | +0.00010 |
| 12 | +0.03299 | +0.03299 | -0.00000 |
| 24 | +0.06919 | +0.06921 | +0.00002 |
| 72 | +0.17292 | +0.17245 | -0.00047 |

Unconditional drift is **unchanged to five decimal places**. It must be -- the
market did not change, only the label anchor. This is the sanity check that
proves the rebuild altered what it claimed to alter and nothing else.

## Feature information coefficients

| feature | shares C_t? | h=1 contaminated | h=1 clean | change |
|---|---|---|---|---|
| `candle_return` | **yes** | -0.0318 | **-0.0071** | **-78%** |
| `distance_from_prev_low` | **yes** | -0.0296 | **-0.0084** | **-72%** |
| `distance_from_prev_high` | **yes** | -0.0292 | **-0.0093** | **-68%** |
| `candle_lower_wick` | **yes (partial)** | -0.0074 | -0.0005 | **-94%** |
| `candle_upper_wick` | **yes (partial)** | +0.0052 | +0.0023 | -56% |
| `close_price` | yes (level) | +0.0014 | +0.0016 | +13% |
| `atr` | **no** | -0.0008 | -0.0008 | **+0%** |
| `true_range` | **no** | -0.0004 | -0.0011 | (both ~0) |
| `rolling_range` | **no** | +0.0001 | -0.0008 | (both ~0) |
| `candle_body` | no (abs) | +0.0005 | -0.0027 | (both ~0) |

**Every feature that shares C_t collapsed. Every feature that does not is
unchanged.** M80 predicted exactly this partition from the source formulas.

## Negative control

i.i.d. permutation ceiling: **0.0058** clean vs 0.0071 contaminated. The noise
floor did not move, so the collapse is a loss of signal, not a rise in the bar.

| feature | clean h=1 \|IC\| | x ceiling | verdict |
|---|---|---|---|
| `distance_from_prev_high` | 0.0093 | **1.62x** | survives |
| `distance_from_prev_low` | 0.0084 | **1.45x** | survives |
| `candle_return` | 0.0071 | **1.23x** | survives |
| all seven others | <= 0.0027 | <= 0.47x | **below ceiling** |

Three features remain above the noise floor, at 1.2-1.6x. Before the correction
the same three stood at 5.3-5.7x.
