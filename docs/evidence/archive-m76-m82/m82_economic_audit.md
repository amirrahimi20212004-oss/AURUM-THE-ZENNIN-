# M82 PHASE 8 — ECONOMIC REALITY AUDIT

Friction is M77's **measured** cost model, not a theoretical fill: spread 0.15
+ 2 x slippage 0.05 = **0.25 price units** round trip. M77 also measured that
~46% of stops overshoot their intended level by >=0.15R, consuming 41-96% of net
loss; that tax is NOT included below, so every figure here is optimistic.


Expected edge per observation, acting only on the top/bottom decile of the
feature (the most favourable honest reading):

```
E[move] = |IC| x sd(outcome) x E[z | decile] x ATR_median
```


| signal | IC | expected edge | friction | **friction / edge** | verdict |
|---|---|---|---|---|---|
| `distance_from_prev_low (h=12)` | -0.0112 | 0.0550 | 0.25 | **4.5x** | economically useless |
| `distance_from_prev_high (h=12)` | -0.0091 | 0.0446 | 0.25 | **5.6x** | economically useless |
| `candle_return (h=12)` | -0.0078 | 0.0380 | 0.25 | **6.6x** | economically useless |
| `distance_from_prev_high (h=1)` | -0.0093 | 0.0123 | 0.25 | **20.3x** | economically useless |
| `distance_from_prev_low (h=1)` | -0.0084 | 0.0111 | 0.25 | **22.6x** | economically useless |
| `candle_return (h=1)` | -0.0071 | 0.0093 | 0.25 | **26.8x** | economically useless |

## The session expectancy, in its own units

`session=new_york` carries **+0.0809 ATR** of excess expectancy per state (d=+0.0366, n=56,411).

At a median ATR of 0.969 price units that is **+0.0784 price
units per state**, against 0.25 of round-trip friction: **3.2x friction/edge**.


This is the most favourable reading available anywhere in the programme, and
it is still short by a factor of three -- before the overshoot tax, before
any assumption about actually capturing a session-average drift.


## Verdict

**Nothing in the survivor inventory exceeds Aurum's measured execution
friction.** The closest is the New York session expectancy at ~3.2x, and the
best correlation survivor is 4.5x. Under the friction the platform has
actually measured on its own fills, every survivor is economically useless.
