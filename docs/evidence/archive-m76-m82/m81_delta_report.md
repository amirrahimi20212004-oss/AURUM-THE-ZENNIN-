# M81 PHASE 6 — DELTA REPORT

## Most destroyed

| rank | finding | contaminated | clean | change |
|---|---|---|---|---|
| 1 | `regime=bear_expansion` expectancy | +0.3363 | -0.1811 | **SIGN REVERSAL** |
| 2 | `candle_lower_wick` IC (h=1) | -0.0074 | -0.0005 | **-94%** |
| 3 | `regime=uncertain` expectancy | -0.3232 | -0.0678 | **-79%** |
| 4 | `candle_return` IC (h=1) | -0.0318 | -0.0071 | **-78%** |
| 5 | `distance_from_prev_low` IC (h=1) | -0.0296 | -0.0084 | **-72%** |
| 6 | `regime=balanced_range` expectancy | -0.1025 | -0.0312 | **-70%** |
| 7 | `distance_from_prev_high` IC (h=1) | -0.0292 | -0.0093 | **-68%** |
| 8 | unconditional reference multiple (h=12) | 3.27x | 1.92x | **-41%** |

## Most stable

| finding | contaminated | clean | change |
|---|---|---|---|
| Unconditional drift, all six horizons | +0.0027..+0.1729 | +0.0027..+0.1725 | **<0.3%** |
| `session=new_york` excess expectancy | +0.0812 | +0.0809 | **-0.4%** |
| `atr` IC (h=1) | -0.0008 | -0.0008 | **0%** |
| Cells beating the 4.5x bar | 0 | **0** | unchanged |
| i.i.d. null ceiling | 0.0071 | 0.0058 | -18% |

## Sign reversals

`regime=bear_expansion` (+0.336 -> -0.181, n=1,318, p=0.13 -- never significant
either way), `candle_body` and `rolling_range` ICs (both ~0 in both corpora;
noise flipping sign is not a finding).

## Significance gained

None. No relationship became significant that was not already.

## The organising principle

Every destroyed finding depends on a price-derived quantity that shares C_t with
the old label. Every stable finding either uses no price (`session_id`,
timestamps) or no feature at all (the unconditional baseline). The delta table
is not a list of surprises -- it is the M80 dependency map, applied.
