# ATTACK 4 — ECONOMIC VALUE

Assume M77's measured execution reality: spread 0.15 + 2 x slippage 0.05 =
**0.25 price units round trip**, and ~46% of stops overshooting their
intended level (M77, replicated on two independent samples).


Expected edge per observation for a rank-IC `r`, acting only on the top/bottom
decile of the feature (the most favourable honest reading):

```
E[move] = r x sd(outcome) x E[z | decile] x ATR
```

with median ATR = 1.063 price units and E[z|decile] = 1.7549.


| horizon | best IC | sd(outcome) | expected edge | friction | friction / edge | label |
|---|---|---|---|---|---|---|
| 1 (5m) | 0.0318 (candle_return) | 0.763 ATR | **0.0452** | 0.25 | **5.5x** | statistically real / **economically useless** |
| 12 (60m) | 0.0182 (distance_from_prev_low) | 2.843 ATR | **0.0965** | 0.25 | **2.6x** | statistically real / **economically useless** |
| 72 (360m) | 0.0102 (distance_from_prev_low) | 7.766 ATR | **0.1478** | 0.25 | **1.7x** | statistically real / **economically useless** |

## Verdict

At every horizon the round-trip friction exceeds the entire expected edge, and
at the horizon where the signal is strongest (h=1, 5 minutes) it exceeds it by
**5.5x**. The signal is strongest exactly where it is least
affordable: IC decays with horizon while friction stays fixed in price units.


This calculation is generous three times over: it assumes decile selection, it
ignores the ~46% stop-overshoot tax M77 measured, and it uses median ATR rather
than the lower ATR typical of the compressed states where mean reversion is
strongest. A fairer estimate is worse.


**Every surviving EDC-02 relationship is statistically real and economically
useless.** None is economically uncertain; none is economically meaningful.
