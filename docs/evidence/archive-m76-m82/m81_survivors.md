# M81 SURVIVORS

## SURVIVES — statistically, after contamination removal

| finding | clean value | evidence | economically viable? |
|---|---|---|---|
| Unconditional positive drift | +0.0027 (h=1) .. +0.1725 (h=72) | unchanged to 5 d.p.; n=243,676 | it is a baseline, not an edge |
| `session=new_york` excess expectancy | +0.0809 ATR, d=+0.0366, p=2.0e-16 | changed -0.4%; `session_id` touches no price so was never exposed | **no** -- d=0.037 is ~4% of one sd |
| `distance_from_prev_high` IC (h=1) | -0.0093, **1.62x** ceiling | above the clean null | **no** -- friction/edge **20.3x** |
| `distance_from_prev_low` IC (h=1) | -0.0084, 1.45x ceiling | above the clean null | **no** |
| `distance_from_prev_low` IC (h=12) | -0.0112, 1.92x ceiling | above the clean null | **no** -- friction/edge **4.5x** |
| `candle_return` IC (h=1) | -0.0071, 1.23x ceiling | marginal | **no** |
| Conditioning adds nothing (0 of 130 cells beat 4.5x) | unchanged | the EDC-02 null result is **strengthened** | n/a (negative result) |

## DISAPPEARS

- Short-horizon mean reversion **at the reported magnitude**. IC -0.032 was
  78% construction. What remains is -0.007 to -0.009.
- `regime=uncertain` expectancy: -0.323 -> -0.068 (-79%).
- `regime=balanced_range` expectancy: -0.102 -> -0.031 (-70%).
- `candle_lower_wick` / `candle_upper_wick` as predictors: now below the null.

## REVERSES SIGN

- `regime=bear_expansion` expectancy: +0.336 -> **-0.181**. It was never
  significant (p=0.13, n=1,318) in either corpus; a sign reversal here is noise
  changing its mind, not a discovery changing direction.
- `candle_body`, `rolling_range` ICs -- both ~0 in both corpora.

## Economic gate — all survivors

| horizon | best clean IC | expected edge | friction | friction/edge |
|---|---|---|---|---|
| h=1 | 0.0093 | 0.0123 | 0.25 | **20.3x** |
| h=12 | 0.0112 | 0.0550 | 0.25 | **4.5x** |
| h=72 | 0.0080 | 0.1061 | 0.25 | **2.4x** |

Not one survivor comes within a factor of 2 of paying Aurum's own measured
execution friction.
