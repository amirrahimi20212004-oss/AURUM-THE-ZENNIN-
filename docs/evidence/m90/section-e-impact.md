# SECTION E — IMPACT ON AURUM METRICS

## The correction

M77 published a realised payoff of **+1.750R / −1.193R**, giving a break-even
win rate of **40.54%** against an observed **29.20%** — a shortfall of 11.34
percentage points.

Those R-multiples are **net of the cost model the backtest applied**, which
charged a configured round-trip 0.25. The measured median is 0.60. The
difference — **0.35 price units per round trip** — was never charged to any
trade in any Aurum backtest.

## Charging it

Converting a price-unit shortfall into R requires the risk unit, which M77 does
not record. It is therefore **swept, not assumed**:

| risk unit | stop | break-even @ measured median | @ p95 | shortfall vs observed 29.2% |
|---|---|---|---|---|
| 0.5314 | 0.5 ATR | **62.91%** | *200.38%* | 33.71 pp |
| 1.0629 | 1.0 ATR | **51.73%** | *120.46%* | 22.53 pp |
| 1.5943 | 1.5 ATR | **48.00%** | *93.82%* | 18.80 pp |
| 2.1258 | 2.0 ATR | **46.13%** | 80.50% | 16.93 pp |
| 3.1887 | 3.0 ATR | **44.27%** | 67.18% | 15.07 pp |

*Italicised values exceed 100% and are not win rates. They mean the trade is
**unwinnable at any win rate** — at a 0.5–1.0 ATR stop in the wide-quoting
regime, the round-trip cost exceeds the entire designed reward.*

**The risk unit changes how much worse it gets, never whether it gets worse.**
At every plausible stop distance, break-even rises above the published 40.54%,
and it was already above the observed 29.20% before this correction.

## Percentage change

| metric | published | corrected (1 ATR stop, median spread) | change |
|---|---|---|---|
| break-even win rate | 40.54% | **51.73%** | **+27.6%** |
| shortfall vs observed | 11.34 pp | **22.53 pp** | **+98.7%** |
| expectancy at 29.2% win rate | −0.334R | **−0.663R** | **98.7% worse** |

At a 2.0 ATR stop the expectancy distortion is smaller but still large:
−0.334R → **−0.498R**, 49.3% worse.

## Risk-unit distortion

This is the more structural finding. M77 established that the realised risk unit
is already not 1R — stops overshoot ~46% of the time by ≥0.15R. **Spread
compounds that in the same direction**: the entry is worse than modelled, and
the exit is worse than modelled, on every trade including the winners.

So Aurum's R-multiple has been distorted by two independent, additive,
same-signed errors:

1. **overshoot** — the stop fills further away than intended *(measured, M77)*
2. **spread** — the quote charged 2.4× what was modelled *(measured, here)*

Only the first was known. Every backtest R-multiple the platform has ever
produced is optimistic by the second.

## What this does to the programme's conclusions

**It strengthens them.** Every economic verdict from M82 to M86 concluded that
no measured effect came close to paying friction, using 0.25. At 0.60 those
conclusions hold by a wider margin.

Nothing in this milestone rescues a finding, and nothing in it overturns one.
It moves a boundary that had been drawn with an invented number — and it moves
it in the direction that makes the programme's negative results more secure,
not less.
