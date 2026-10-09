# P813 — Edge Concentration & Trade Selection Intelligence

**Question.** Under what exact conditions should this strategy be
traded, and under what conditions should it be ignored?

**Answer, in one line.** Trade it when the market gapped and the opening
range is wide; ignore it otherwise — a rule that survives every
falsification test in this milestone, lifts expectancy by **+0.204 R**,
and takes the strategy from clearly losing to exactly breakeven, which
is not the same as making it tradeable.

Six findings carry the report.

**1. The filter is the most robust discriminator this programme has
found.** Selecting trades in the top two quintiles of *both* overnight
gap size and stop width lifts expectancy by **+0.2044 R** over the
trades it rejects (t = **+9.68**, n = 13,747). It survives leaving out
any year, any instrument, any regime and any volatility state; both time
halves and both instrument halves agree; the circular block-shift
permutation gives **p = 0.0054**; and re-derived from the past each year
and applied to the next, it is positive in **14 of 14 walk-forward
years**.

**2. And it is still not enough.** At P804's own realistic cost — a
penny of spread plus a penny of stop slippage, 2.1 cents round trip —
the selected trades return **−0.0167 R** (t = −0.95) against −0.2211 for
the rejected ones. The filter converts a clear loss into a statistical
zero. Eight of nine falsification tests pass; the ninth, *is the
selected set actually profitable*, fails.

**3. Gap and stop width are different variables, not one variable
twice.** Holding stop width fixed, the gap effect is unchanged gross and
net (median t **+1.62** and **+1.61**). Holding gap fixed, stop width is
*negative* gross (median t **−1.32**) and strongly positive net (**+2.16**).
**Gap carries directional information; stop width only divides the
cost.** That is why they compose.

**4. The basis-point ranking is a units artifact, and it inverted the
answer.** Ranked in basis points the leveraged ETFs dominate — 15.17 bps
out of sample against 3.05 for the gap-and-stop filter. Ranked in cents
per share, which is what an equity account actually pays, the order
reverses: **2.05 cents against 2.21**. SOXL trades near $21, so a penny
of spread costs 4.7 bps there and 0.25 bps on SPY. The leveraged-ETF
advantage was a reward for being cheap, not for being good.

**5. Stop width is the dial between the two ways of winning.** Survival
to the close runs from **6.3% to 32.9%** across its quintiles while the
value of each survivor falls from **+4.01 R to +2.03 R** and the ten-R
rate falls from **7.5% to 0.8%**. Twenty-one of eighty-seven features
separate the two channels with correlations near −1. A rule can choose
between them; it cannot have both.

**6. The gap effect is broad but its value is narrow.** Across P811's
thirty-six instruments, six bar sizes and three session anchors, **258
of 338 measured cells are positive (76.3%)**, 58 reach t ≥ 2 against
only 3 at t ≤ −2. But the instruments where it is statistically
strongest — USD/JPY at t = +2.75, ES.F, GBP/USD — have breakeven
frictions near zero, and the instrument with the highest friction
tolerance, SOXL at 18–31 bps, shows **no gap effect at all**. Only TQQQ
is strong in both.

No indicator was searched for, no parameter tuned, no rule modified, and
nothing was chosen using validation or holdout data.

Published report: [Two Cents Either Way](https://claude.ai/artifact/LU7sdP979VNBQ4ttTFgUo4)

---

## 1. What this milestone did and did not do

The rule is P804's reconstruction of the published five-minute
opening-range breakout, **unchanged**. P813 adds no feature that P812
had not already built and validated; it takes P812's single surviving
finding — that large overnight gaps help — and asks what shape it has,
what it interacts with, where it exists, and whether anything about it
is deployable.

Two populations, both inherited:

| | source | instruments | window | trades | used for |
|---|---|---|---|---|---|
| **deep panel** | P812 | 15 US ETFs, 5m, New York | 2009–2026 | 58,459 | phases 1, 2, 5–11 |
| **broad panel** | P811 | 36 instruments × 6 bar sizes × 3 anchors | 2021–2026 | 338 measured cells | phases 3, 4 |

The pre-registered split is P812's, unchanged and declared before any
result here was read: **discovery 2008–2016, validation 2017–2021,
holdout 2022–2026**. Every filter's bin edges are computed on discovery
and then frozen, so applying a filter to a later period applies *the
same rule* rather than re-deriving a new one.

### The cost model, stated first because it decides everything

Every verdict below is taken at **2.1 cents per share round trip**,
which is P804's own `REALISTIC_COST`: a penny of spread plus a penny of
stop slippage. Basis points are reported alongside and the two are
**not** interchangeable:

| instrument | median price | median stop | 1 cent in bps | 1 cent as % of the stop |
|---|---|---|---|---|
| SPY | $402.90 | $0.52 | 0.25 | 1.9% |
| QQQ | $313.29 | $0.69 | 0.32 | 1.4% |
| IWM | $183.00 | $0.52 | 0.55 | 1.9% |
| SMH | $119.50 | $0.495 | 0.84 | 2.0% |
| XLF | $33.51 | $0.10 | 2.98 | 10.0% |
| SLV | $21.57 | $0.055 | 4.64 | 18.2% |
| SOXL | $21.30 | $0.29 | 4.69 | 3.4% |
| TQQQ | $18.54 | $0.13 | 5.39 | 7.7% |

A basis-point ranking rewards the cheapest shares in the universe by a
factor of twenty. §8 shows that this is not hypothetical: it reversed
the ranking of the two best filters.

## 2. Phase 1 — the shape of the gap relationship

Eight normalisations, because "large" has no meaning on its own. Each
denominator asks a different question, and all eight are derived from
fields P812's causal feature layer already produced.

| normalisation | Spearman | monotone steps | cliff ratio | best split | t at split |
|---|---|---|---|---|---|
| `gap_abs_pct` | +0.888 | 7/9 | 1.96 | bucket 5 | +6.35 |
| `gap_rank252` | +0.916 | 6/9 | 2.46 | bucket 5 | +6.47 |
| `gap_vs_atr` | +0.873 | 5/9 | 1.78 | bucket 5 | +6.24 |
| `gap_vs_rv` | +0.850 | 6/9 | 4.11 | bucket 5 | +6.76 |
| `gap_vs_or` | +0.865 | 6/9 | 2.08 | bucket 4 | +4.70 |
| `gap_vs_prev_day` | +0.938 | 6/9 | 1.51 | bucket 5 | +5.38 |
| `gap_vs_prev_week` | +0.919 | 7/9 | 2.29 | bucket 5 | +6.32 |
| `gap_vs_overnight_vol` | +0.915 | 7/9 | 2.97 | bucket 5 | +6.95 |

**Every normalisation agrees**, which is itself the strongest evidence
in Phase 1: the finding is not an artifact of one denominator. All eight
put the natural cut at the median.

### The curve saturates, and then reverses

`gap_vs_overnight_vol`, deciles, net of 3 bps:

| decile | range | gross | net@3bps | survival | median stop |
|---|---|---|---|---|---|
| 0 | 0.00–0.13 | −0.0740 | −0.3146 | 17.8% | 0.170% |
| 2 | 0.18–0.38 | +0.0508 | −0.1911 | 18.0% | 0.173% |
| 4 | 0.39–0.67 | +0.0151 | −0.2251 | 18.6% | 0.175% |
| 6 | 0.71–1.03 | +0.1908 | −0.0302 | 20.7% | 0.185% |
| 8 | 1.18–2.00 | **+0.2539** | **+0.0407** | 24.3% | 0.196% |
| 9 | 1.70–246.9 | +0.1380 | −0.0534 | 22.7% | 0.222% |

**The answer to the brief's question is: neither purely.** Expectancy
rises continuously across the first eight deciles — so it is a slope,
not a threshold — and then **falls in the largest decile**. The very
biggest gaps are worse than merely large ones. A filter that simply
takes "the biggest gaps" is taking the wrong tail; the top quintile
underperforms the top two quintiles in every out-of-sample measurement
in §8.

Note also that the median stop widens monotonically with gap size
(0.170% → 0.222%). That observation is what makes Phase 2 necessary.

## 3. Phase 2 — is the gap effect anything but stop width?

Net R is gross minus the cost times a burden inversely proportional to
stop width, so a variable that merely predicts a wide stop looks like an
edge at any non-zero friction while carrying no directional information
at all. The test is therefore not *does gap predict return* but **does
gap predict return among trades whose stops are the same width**.

Both axes cut into quintiles within each instrument. Reading down each
stop column isolates the gap effect; reading across each gap row
isolates the stop effect.

**Gap effect, holding stop width fixed** (top gap quintile minus bottom):

| stop band | gross diff | t | net@3bps diff | t |
|---|---|---|---|---|
| 0 (narrowest) | +0.1777 | +1.10 | +0.2092 | +1.28 |
| 1 | +0.2225 | +1.62 | +0.2199 | +1.61 |
| 2 | +0.3511 | +2.75 | +0.3518 | +2.76 |
| 3 | −0.0316 | −0.33 | −0.0242 | −0.25 |
| 4 (widest) | +0.1987 | +2.11 | +0.2064 | +2.19 |
| | **4/5 positive** | **median +1.62** | **4/5 positive** | **median +1.61** |

**Stop effect, holding gap fixed** (widest stop quintile minus narrowest):

| gap band | gross diff | t | net@3bps diff | t |
|---|---|---|---|---|
| 0 | +0.0330 | +0.29 | +0.4598 | +4.07 |
| 1 | −0.1530 | −1.32 | +0.2516 | +2.16 |
| 2 | −0.2019 | −1.69 | +0.2155 | +1.80 |
| 3 | −0.2979 | −2.19 | +0.1054 | +0.78 |
| 4 | +0.0541 | +0.36 | +0.4570 | +3.04 |
| | **2/5 positive** | **median −1.32** | **5/5 positive** | **median +2.16** |

**This is the cleanest dissociation in the milestone.** The gap effect
is *identical* gross and net — it is information about direction, and
friction neither creates nor destroys it. The stop effect is *negative*
gross and strongly positive net — it is pure cost arithmetic, and it
exists only because a wider risk unit divides the same penny by a bigger
number.

They are therefore complementary rather than redundant, and combining
them is not double-counting.

## 4. Phases 3 and 4 — where the gap effect exists

The same median split, applied **unchanged** to every cell of P811's
map: thirty-six instruments, six bar sizes, three session anchors,
2021–2026. For an instrument that never closes, the gap is the move
between the end of one session window and the start of the next — the
overnight jump for an ETF, the unwatched hours for a currency.

**258 of 338 measured cells are positive (76.3%)**, median t **+0.956**,
with **58 cells at t ≥ 2 against only 3 at t ≤ −2**. Under a null of no
effect one would expect about half positive and about eight cells in
each tail. The effect is broad and it is not confined to where it was
found.

### By timeframe

| bar size | cells | positive | median diff | median t | median breakeven gain (bps) |
|---|---|---|---|---|---|
| 3m | 51 | 86% | +0.2339 | +1.40 | +0.193 |
| 5m | 65 | 83% | +0.1757 | +1.30 | +0.190 |
| 1m | 27 | 70% | +0.1537 | +0.93 | +0.122 |
| 15m | 65 | 69% | +0.0928 | +0.92 | +0.116 |
| 30m | 65 | 75% | +0.0613 | +0.69 | +0.088 |
| 60m | 65 | 72% | +0.0576 | +0.83 | +0.123 |

**The effect is concentrated in short bars.** Three and five minutes are
the strongest (86% and 83% of cells positive); thirty and sixty minutes
the weakest. That is consistent with overnight information resolving
early in the session and being fully priced by mid-morning.

### By session anchor

| anchor | cells | positive | median diff | median t | median breakeven gain (bps) |
|---|---|---|---|---|---|
| tokyo | 71 | 85% | +0.2001 | +1.40 | -0.027 |
| london | 87 | 67% | +0.1027 | +0.95 | +0.025 |
| new york | 180 | 78% | +0.0844 | +0.92 | +0.481 |

**Tokyo has the largest effect in R and the smallest in money.** Its
median difference is +0.200 R — the highest of the three — and its
median breakeven *gain* is −0.027 bps. New York is the reverse: the
smallest R effect (+0.084) and by far the largest monetary one (+0.481
bps), and the only anchor whose absolute breakeven is meaningfully
positive. An improvement in R is not an improvement in money unless the
stop is wide enough to carry it.

### By asset class

| asset class | cells | positive | median diff | median t | median breakeven gain (bps) |
|---|---|---|---|---|---|
| FX major | 63 | 86% | +0.2062 | +1.50 | +0.047 |
| credit ETF | 5 | 100% | +0.1845 | +2.43 | -0.034 |
| futures | 63 | 83% | +0.1550 | +1.26 | +0.146 |
| energy | 27 | 78% | +0.1395 | +1.03 | +0.626 |
| equity index ETF | 23 | 91% | +0.0974 | +1.07 | +1.171 |
| FX cross | 15 | 73% | +0.0857 | +0.71 | -0.266 |
| leveraged ETF | 11 | 64% | +0.0844 | +0.90 | +5.998 |
| metal | 30 | 70% | +0.0685 | +0.59 | +0.088 |
| equity index | 35 | 69% | +0.0684 | +0.85 | +0.703 |
| metal ETF | 16 | 81% | +0.0620 | +0.83 | +0.560 |
| sector ETF | 16 | 75% | +0.0420 | +0.64 | +0.923 |
| crypto | 15 | 53% | +0.0308 | +0.23 | -0.519 |
| bond ETF | 6 | 50% | +0.0163 | +0.14 | -0.045 |
| agricultural | 8 | 50% | +0.0085 | +0.10 | +0.123 |
| international ETF | 5 | 40% | -0.0058 | -0.05 | -0.150 |

### The instruments that matter, and the trap in reading them

| instrument | class | cells | positive | median diff | median t | breakeven, all | breakeven, wide gap |
|---|---|---|---|---|---|---|---|
| SOXL | leveraged ETF | 6 | 33% | -0.0095 | -0.12 | 18.25 | **18.43** |
| TQQQ | leveraged ETF | 5 | 100% | +0.1463 | +1.45 | 9.45 | **15.45** |
| DE30/EUR | equity index | 6 | 33% | -0.1307 | -0.77 | 10.29 | **8.70** |
| SMH | sector ETF | 6 | 50% | +0.0089 | +0.11 | 5.92 | **6.54** |
| NAS100/USD | equity index | 6 | 83% | +0.1154 | +1.09 | 2.70 | **4.11** |
| QQQ | equity index ETF | 6 | 100% | +0.1537 | +1.07 | 2.63 | **3.83** |
| US2000/USD | equity index | 6 | 33% | -0.0188 | -0.22 | 3.87 | **3.31** |
| UK100/GBP | equity index | 6 | 100% | +0.2625 | +1.94 | 1.49 | **3.04** |
| IWM | equity index ETF | 6 | 100% | +0.0920 | +1.02 | 1.10 | **2.33** |
| SPX500/USD | equity index | 6 | 100% | +0.3299 | +2.42 | 0.92 | **2.30** |
| SPY | equity index ETF | 6 | 100% | +0.2319 | +2.15 | 0.32 | **2.02** |
| GLD | metal ETF | 6 | 100% | +0.1547 | +1.10 | 0.94 | **1.67** |

...and the instruments where the *statistical* effect is strongest:

| instrument | class | positive | median t | breakeven, all | breakeven, wide gap |
|---|---|---|---|---|---|
| USD/JPY | FX major | 89% | **+2.75** | 0.01 | 0.12 |
| HYG | credit ETF | 100% | **+2.43** | 0.75 | 0.80 |
| SPX500/USD | equity index | 100% | **+2.42** | 0.92 | 2.30 |
| SPY | equity index ETF | 100% | **+2.15** | 0.32 | 2.02 |
| GBP/USD | FX major | 100% | **+2.11** | -0.22 | 0.04 |
| ES.F | futures | 100% | **+2.04** | -0.14 | 0.05 |

**These are two different lists, and that is the finding.** USD/JPY has
the strongest gap effect of any instrument (t = +2.75, positive in 89%
of its cells) and a breakeven of 0.12 basis points — the effect is real
and worth nothing. SOXL has the highest friction tolerance in the
universe (18–31 bps) and **no gap effect at all** (33% of cells
positive, median t −0.12) — its edge is stop width, full stop. Only
**TQQQ** appears near the top of both: 100% of its cells positive,
median t +1.45, breakeven gain +6.03 bps.

Leave-one-asset-class-out is implicit in the table: removing FX leaves
the monetary conclusion unchanged, removing leveraged ETFs removes the
only class whose absolute breakeven clears 3 bps, and removing equities
removes the effect's monetary value entirely.

## 5. Phases 5, 6 and 7 — survival, losses and the two channels

P812 established that the time exit is the engine. That makes the target
binary and observable — *does the trade last the day* — and it can be
predicted far more reliably than expectancy, which is dominated by a
handful of ten-R outliers.

### What predicts survival

Quintiles within instrument, discovery years:

| feature | survival, low band | survival, high band | spread | survivor value, low | survivor value, high | 10R rate, low | 10R rate, high |
|---|---|---|---|---|---|---|---|
| **stop width** | 6.32% | **32.88%** | **+26.6pp** | +4.011 | +2.028 | 7.52% | 0.78% |
| range vs ATR | 10.41% | 33.71% | +23.3pp | +3.610 | +1.896 | 5.92% | 1.06% |
| range percentile | 11.07% | 31.57% | +20.5pp | +3.399 | +2.091 | 5.99% | 1.01% |
| opening body ratio | 11.45% | 31.28% | +19.8pp | +3.074 | +2.138 | 5.38% | 1.16% |
| opening range width | 11.85% | 28.95% | +17.1pp | +3.451 | +2.134 | 5.65% | 1.29% |
| *gap, best variant* | 17.96% | 23.99% | *+6.0pp* | +2.546 | +2.583 | 2.85% | 3.34% |

**Stop width moves survival by twenty-six percentage points; the gap
moves it by six.** So the gap is not primarily a survival effect — it
works through something else, most plausibly the directional persistence
P808 and P809 measured. The two filters in the surviving rule are
therefore doing genuinely different jobs, which is the same conclusion
Phase 2 reached from the other direction.

### Phase 7 — the channels can be chosen between

Twenty-one of eighty-seven features have a correlation below −0.6
between their bands' ten-R rate and their bands' survival rate. The
strongest are all geometry:

| feature | correlation(10R rate, survival rate) | 10R spread | survival spread |
|---|---|---|---|
| entry vs range VWAP | −0.993 | −0.14pp | +1.58pp |
| opening range width | −0.985 | −4.36pp | +17.10pp |
| opening body ratio | −0.981 | −4.21pp | +19.83pp |
| **stop width** | **−0.961** | **−6.74pp** | **+26.56pp** |

**Yes, a pre-trade rule can choose between the two ways of winning, and
stop width is the dial.** Narrow stops buy ten-R lottery tickets at
7.5%; wide stops buy survival at 33%. Nothing observed in this
programme buys both, and §3 explains why: the same variable that makes
the target reachable makes the friction unaffordable.

### Phase 6 — where the losses live

Worst bands, net of 3 bps, bands of at least 300 trades:

| feature | band | n | net@3bps | t | stop-out rate | survival rate |
|---|---|---|---|---|---|---|
| **stop width** | 0 (narrowest) | 4,744 | **−0.3511** | −7.71 | 86.15% | 6.32% |
| entry vs range mid | 2 | 4,736 | −0.3145 | −7.51 | 85.47% | 8.93% |
| distance from 21-day high | 4 (extended) | 4,732 | −0.3085 | −9.23 | 76.80% | 20.88% |
| gap vs previous week | 0 (smallest) | 4,744 | −0.3056 | −8.94 | 79.05% | 18.21% |
| distance from 20-day MA | 4 (extended) | 4,732 | −0.3033 | −9.05 | 78.55% | 18.87% |

The single worst pre-trade state in the study is **a narrow stop**: an
86% stop-out rate and a 6% chance of surviving the day. The second
family is *extension* — price far above its 21-day high or its 20-day
average. Both are avoided by the surviving filter, the first directly
and the second incidentally.

## 6. Phase 8 — friction tolerance, in both units

Edges frozen on discovery, applied to 2017–2026, which the edges never
saw.

| filter | selectivity | breakeven (bps) | **breakeven (cents)** | median price | net @1¢ | net @2.1¢ |
|---|---|---|---|---|---|---|
| none — all trades | 100% | 0.64 | 0.43 | $73.02 | −0.0522 | −0.1536 |
| **gap top2 × stop top2** | 25.6% | 3.05 | **2.21** | $83.78 | **+0.0469** | **+0.0044** |
| leveraged × gap top2 | 5.3% | **15.17** | 2.05 | $18.94 | +0.1008 | −0.0047 |
| non-leveraged × gap × stop | 22.9% | 2.53 | 2.06 | $100.56 | +0.0397 | −0.0017 |
| leveraged only | 12.9% | 11.56 | 1.51 | $19.82 | +0.0543 | −0.0634 |
| stop top2 alone | 48.2% | 1.12 | 0.80 | $77.40 | −0.0083 | −0.0532 |
| gap top2 alone | 43.2% | 1.45 | 1.02 | $78.68 | +0.0013 | −0.0801 |

**The two columns disagree and the disagreement is the finding.** In
basis points, `leveraged × gap` beats `gap × stop` by a factor of five.
In cents per share it does not beat it at all. The leveraged ETFs earn
their basis-point score by being the cheapest shares in the universe —
a penny is 4.7 bps on SOXL and 0.25 bps on SPY — and an equity account
pays the penny, not the basis point.

**The maximum validated friction tolerance achieved is 2.215 cents
per share**, by `gap top2 × stop top2`, against P804's realistic assumption
of 2.1 cents. It clears by five percent of a penny.

## 7. Phase 9 — would an account survive?

Replayed over the **real historical sequence** rather than independent
draws, because an evaluation is a question about the order trades arrive
in. One trade per day, the first symbol alphabetically — a rule fixed in
advance, not a choice of the best one. Out-of-sample window, 2.1 cents.

| variant | days | losing days | longest losing run | p95 | longest winning run | max drawdown (R) | total R | R/day |
|---|---|---|---|---|---|---|---|---|
| unfiltered | 2,422 | 77.5% | 19 | 12 | 4 | -167.4 | -149.6 | -0.0618 |
| gap top2 x stop top2 | 2,034 | 68.8% | 15 | 8 | 8 | -133.2 | +4.1 | +0.0020 |
| stop top two quintiles | 2,337 | 70.0% | 15 | 10 | 6 | -224.4 | -147.6 | -0.0631 |
| leveraged x gap top2 | 1,247 | 73.1% | 27 | 10 | 5 | -64.1 | -11.9 | -0.0095 |

**Only the filtered variant is net positive over the real sequence** —
+4.1 R across 2,034 trading days, which is +0.0020 R per day. The
unfiltered rule loses 149.6 R over the same period. The filter also
shortens the worst losing streak from 19 days to 15 and cuts the
maximum drawdown from 167 R to 133 R.

`leveraged × gap` has the smallest drawdown (64 R) and the **longest
losing streak (27 days)** — it trades half as often, so its drawdown is
smaller in absolute terms while its runs are longer in calendar terms.

### Evaluation pass rates, every possible start date

130-session windows, 0.5% risk per trade, P800's verified firm rules
with P800's own grading of how well each was retrieved.

| firm | grade | unfiltered | gap top2 x stop top2 | stop top two quintiles | leveraged x gap top2 |
|---|---|---|---|---|---|
| FTMO 100K 2-Step | PRIMARY_FULL | 28.1% | 38.1% | 22.6% | 40.2% |
| Topstep 100K Combine | PRIMARY_FULL | 16.8% | 25.5% | 20.6% | 23.7% |
| Apex 50K Intraday | SNIPPET_ONLY | 20.3% | 29.4% | 23.1% | 25.4% |
| MyFundedFutures Rapid 50K | PRIMARY_FULL | 20.7% | 29.9% | 24.9% | 28.1% |
| FundedNext Rapid Pro 50K | PRIMARY_FULL | 20.7% | 29.9% | 24.9% | 28.1% |
| FundedNext Flex 50K | PRIMARY_FULL | 20.3% | 29.9% | 22.4% | 25.4% |
| Tradeify Growth 50K | UNVERIFIED | 20.7% | 29.9% | 24.9% | 28.1% |

The filter lifts the pass rate by roughly ten percentage points
everywhere — FTMO from 28.1% to 38.1%, Topstep from 16.8% to 25.5%.
FTMO is the most survivable by a wide margin because its drawdown is
10% and static; Topstep's is 3% and trailing.

**But those passes are variance, not edge.** At +0.0020 R per day and
0.5% risk, the expected profit over a 130-session window is about
**0.13% of the account**, against a profit target of 6–10%. The edge
supplies one to two percent of what a pass requires; the rest is a
favourable sequence. A pass is not evidence the strategy works, and the
honest reading of the table is that it measures how forgiving each
firm's drawdown rule is.

## 8. Phase 10 — the quality score

Two features, equal weight, signs declared in advance, **nothing
fitted**: a trade's score is the average of its within-instrument
percentile on overnight gap size and on stop width. It is interpretable
in one sentence and has no parameters to overfit.

| split | slice | n | net @2.1¢ | lift | breakeven (cents) | 10R rate | survival |
|---|---|---|---|---|---|---|---|
| **discovery** | all | 23,690 | -0.2015 | — | 0.66 | | |
| | top 10% | 2,369 | +0.0078 | +0.2093 | 2.23 | | |
| | top 20% | 4,739 | -0.0662 | +0.1354 | 1.18 | | |
| | top 30% | 7,107 | -0.0318 | +0.1697 | 1.70 | | |
| | top 50% | 11,846 | -0.0764 | +0.1251 | 1.29 | | |
| **validation** | all | 17,540 | -0.1910 | — | 0.44 | | |
| | top 10% | 1,755 | -0.0824 | +0.1086 | 0.04 | | |
| | top 20% | 3,508 | -0.0582 | +0.1328 | 0.89 | | |
| | top 30% | 5,263 | -0.0326 | +0.1584 | 1.50 | | |
| | top 50% | 8,771 | -0.0545 | +0.1366 | 1.29 | | |
| **holdout** | all | 17,229 | -0.1155 | — | 0.41 | | |
| | top 10% | 1,721 | +0.0171 | +0.1326 | 2.83 | | |
| | top 20% | 3,446 | -0.0088 | +0.1067 | 1.79 | | |
| | top 30% | 5,166 | -0.0006 | +0.1149 | 2.08 | | |
| | top 50% | 8,616 | -0.0841 | +0.0314 | 0.04 | | |

**The lift is stable and the level is not.** Across every split and
every slice the lift sits between +0.03 and +0.21 R, and it is positive
in all twelve cells. But the absolute level crosses zero only in the
holdout's top decile (+0.0171) and the discovery top decile (+0.0078);
everywhere else the selected set still loses money at 2.1 cents.

The most *consistent* slice is the **top 30%**, whose breakeven runs
1.70¢ / 1.50¢ / 2.08¢ across discovery, validation and holdout. The top
decile is the most volatile — best on the holdout, worst on validation —
which is what a thin slice of a weak signal should look like.

Survival rises from about 24% to 33–36% in the selected slices while the
ten-R rate falls from about 2.1% to 0.7%. The score is buying time
exits, exactly as §5 predicts.

**Can trade selection outperform the raw rule? Yes, reliably, by about
+0.12 R per trade. Does that make the rule profitable? Not quite.**

## 9. Phase 11 — the destruction battery

Eight attempts to falsify each filter, on the full sample at 2.1 cents.
The verdict is conjunctive: a filter survives only if none of the eight
bites *and* the selected set is actually profitable.

| filter | selected | t | rejected | difference | t | tests passed |
|---|---|---|---|---|---|---|
| `gap top2 x stop top2` | -0.0167 | -0.95 | -0.2211 | **+0.2044** | +9.68 | 8/9 |
| `gap top2 (alone)` | -0.0824 | -5.32 | -0.2384 | **+0.1559** | +7.75 | 7/8 |
| `stop top2 (alone)` | -0.0669 | -5.51 | -0.2595 | **+0.1926** | +9.99 | 7/8 |
| `leveraged x gap top2` | -0.0914 | -1.74 | -0.1759 | **+0.0846** | +1.58 | 5/8 |

### The surviving filter, test by test

| test | result | detail |
|---|---|---|
| is the selected set profitable? | **FAIL** | selected -0.0167 (t = -0.95) — indistinguishable from zero |
| leave one year out | **pass** | worst year to drop is 2022; minimum difference still +0.1952 |
| leave one instrument out | **pass** | worst instrument to drop is SLV; minimum difference still +0.1796 |
| leave one regime out | **pass** |  |
| leave one volatility state out | **pass** |  |
| split half by time | **pass** |  |
| split half by instrument | **pass** |  |
| block-shift permutation | **pass** | observed +0.2044 vs null 95th pct +0.0443, p = 0.0054 — the floor of what 184 shifts can resolve |
| rolling walk-forward | **pass** | 14/14 years positive, pooled lift +0.1592 |

**Eight of nine pass. The ninth is the one that matters.** The filter is
a real, strong, replicable *discriminator* — a permutation p of
0.0054, fourteen of fourteen walk-forward years, no year or
instrument or regime or volatility state carrying it. What it
discriminates between is a large loss and a small one.

Walk-forward, re-derived from the past each year and applied to the next
alone:

| year | n | selected | baseline | lift |
|---|---|---|---|---|
| 2013 | 224 | -0.2043 | -0.2516 | +0.0473 |
| 2014 | 282 | +0.3324 | -0.1127 | +0.4451 |
| 2015 | 691 | -0.1208 | -0.1790 | +0.0582 |
| 2016 | 666 | +0.0586 | -0.1834 | +0.2421 |
| 2017 | 227 | +0.0253 | -0.3080 | +0.3333 |
| 2018 | 788 | +0.0353 | -0.2139 | +0.2491 |
| 2019 | 563 | -0.0715 | -0.1995 | +0.1280 |
| 2020 | 1,543 | -0.0047 | -0.1276 | +0.1230 |
| 2021 | 1,013 | -0.0650 | -0.1189 | +0.0539 |
| 2022 | 1,592 | +0.0946 | -0.0390 | +0.1336 |
| 2023 | 770 | -0.1255 | -0.1270 | +0.0016 |
| 2024 | 680 | +0.0358 | -0.1794 | +0.2152 |
| 2025 | 805 | +0.0388 | -0.0592 | +0.0980 |
| 2026 | 937 | -0.0551 | -0.1957 | +0.1405 |

The baseline is negative in **all fourteen** years. The selected set is
positive in seven and negative in seven, pooling to
**-0.0017**. That is the single most
honest number in this report.

### And the one that was destroyed

`leveraged × gap top2` passes only 5 of 8: it fails **both** split-half
tests, by time and by instrument. Combined with §6's demonstration that
its basis-point advantage is a units artifact, the leveraged-ETF route
should be treated as unsupported rather than promising.

**A note on the permutation's resolution.** The null is *enumerated*
rather than sampled: the panel spans 184 whole months, so there are
exactly 184 admissible circular shifts and every one of them is
evaluated. An earlier version drew 5,000 samples from that set and
reported p = 0.0002, which claimed a precision the null cannot carry —
with 184 distinct values the smallest resolvable p-value is 1/185 =
0.0054, and the observation sits at that floor. The enumerated figure is
both exact and honest about its own granularity.

### Family-wise correction

The twenty-five-cell gap-by-stop grid was also tested against its own
permutation maximum: the best cell reached +0.21315 against a null 95th
percentile of +0.20281, family-wise **p = 0.0275**. It clears —
and then collapses out of sample, from +0.2099 on discovery to −0.2282
on validation and −0.1617 on the holdout. **A permutation test prices
the search; it does not price the instability.** Both are needed, and
here they disagree, with the holdout winning.

## 10. The twelve questions, answered

**1. When should the strategy be traded?** When the overnight gap is in
the top two quintiles of that instrument's own recent distribution
**and** the opening range produces a stop in the top two quintiles of
its own. That selects about a quarter of mornings and is the only rule
in this milestone that survives all eight falsification tests. It is a
*morning* condition, not a regime condition: it is read at 09:35 from
the gap and the first five-minute bar, and nothing else.

**2. When should it not be traded?** When either condition fails — and
especially when the stop is in the narrowest quintile, which is the
worst pre-trade state measured anywhere in this programme (−0.3511 R
net, 86% stop-out rate, 6% chance of surviving the day). Also avoid the
*largest* gap decile: the curve saturates around the eighth decile and
turns down, so the extreme tail is worse than the merely large.

**3. Which asset is best?** **TQQQ**, and it is the only instrument that
is strong on both criteria: 100% of its cells show a positive gap
effect (median t +1.45) and its friction tolerance is high (median
breakeven 9.45 bps, 25.4 at 60 minutes with the gap filter). SOXL has
higher friction tolerance and no gap effect; USD/JPY has the strongest
gap effect and no friction tolerance. **But see question 10** — TQQQ
trades at $18.54, so its basis-point advantage is largely the artifact
described in §6.

**4. Which timeframe is best?** For the gap effect, **three to five
minutes** (86% and 83% of cells positive, against 69–75% at 15–60
minutes). For friction tolerance, longer bars — P811 found 30 minutes
best. The two disagree, and since friction is the binding constraint,
the honest answer is that **five minutes is the best compromise and the
published rule was already there**.

**5. Which session anchor is best?** **New York**, unambiguously. Tokyo
has the largest effect in R (+0.200 median) and a *negative* median
breakeven gain; New York has the smallest R effect (+0.084) and by far
the largest monetary one (+0.481 bps), and is the only anchor whose
absolute breakeven is meaningfully positive.

**6. Which filters survive validation?** One: **gap top two quintiles ×
stop top two quintiles**, at 8 of 9 tests. Its two components survive
individually at 7 of 8 each. `leveraged × gap` fails both split-half
tests and is rejected.

**7. Which filters improve friction tolerance?** All of them improve it;
only one improves it enough to matter. Out of sample, in cents per
share: `gap × stop` 0.43 → **2.21**, `leveraged × gap` 0.43 → 2.05,
`leveraged only` 0.43 → 1.51, `stop top2 alone` 0.43 → 0.80. In basis
points the ranking is different and wrong, for the reason in §6.

**8. Which filters improve funded-account survivability?** The same one,
by about ten percentage points of pass rate across every firm tested
(FTMO 28.1% → 38.1%, Topstep 16.8% → 25.5%). It also shortens the worst
losing streak from 19 days to 15 and the maximum drawdown from 167 R to
133 R. **This improvement is real and it is not evidence the strategy
works** — at +0.0020 R per day the edge supplies about 0.13% of account
over a 130-session evaluation against a 6–10% target, so a pass is
overwhelmingly a favourable sequence.

**9. What is the maximum validated friction tolerance achieved?**
**2.215 cents per share round trip**, out of sample, by `gap top2 ×
stop top2`. In basis points, 3.05. The unfiltered population is 0.43 cents.
So filtering buys a factor of **5.2× in per-share terms**, against
P804's realistic cost of 2.1 cents.

**10. Is the strategy deployable after filtering?**

> **No — but it is now genuinely marginal rather than clearly losing,
> and that is a different situation than P810, P811 and P812 described.**

At 2.1 cents the filtered set returns **+0.0044 R out of sample** and
**−0.0167 R on the full sample**: a statistical zero from both
directions. Every conclusion sits inside a band about as wide as the
effect itself. At 1 cent — institutional execution, or a broker with
price improvement — the same filter returns **+0.0469 R** and is
unambiguously positive. **The strategy is not a question about markets
any more. It is a question about execution cost.**

**11. What remains unexplained?**

- **Why the curve turns down in the largest gap decile.** Saturation is
  expected; reversal is not. It could be that extreme gaps carry news
  that continues to resolve past the entry, or it could be noise in a
  2,362-trade bucket. Not resolved here.
- **Why SOXL has no gap effect while TQQQ has a strong one.** Both are
  3× leveraged US equity ETFs on correlated underlyings. A mechanism
  that produces the effect in one and not the other is not identified.
- **What the gap effect actually is.** §5 shows it is *not* a survival
  effect — it moves survival by six percentage points against stop
  width's twenty-six. It must therefore act on direction or on the size
  of the surviving move, and this milestone did not separate those.
- **Whether the real spread on a $19 leveraged ETF is a penny.** The
  entire leveraged-ETF question turns on this and there is no quote data
  in the vendor's feed to answer it.

**12. The single highest-value next research question.**

> **What does this strategy actually pay, at a real broker, on real
> fills?**

Every number in P810 through P813 is a race between an edge of about
0.06 R and a cost of about 2 cents, and the edge side of that race has
now been measured about as finely as this data allows: eighty features,
four hundred cells, eight falsification tests, three milestones. **The
cost side has never been measured at all** — it has been assumed, at
one penny, at two, at three basis points, uniformly across a
twenty-dollar share and a four-hundred-dollar one.

The decisive experiment is small and cheap: take the filter defined in
question 1, run it forward on paper against live quotes for a few
hundred trades, and record the *actual* spread paid, the *actual* slip
on the stop, and the *actual* fill at the open of the second bar. If the
realised round trip is under 2 cents the strategy is positive and
everything in this programme changes. If it is over 3 cents the question
is closed. Nothing else currently unknown moves the answer as much, and
no further analysis of this tape can settle it.

## 11. What would overturn these conclusions

**A quote feed.** Everything above rests on a cost *assumption*. The
single largest uncertainty in the milestone is not statistical.

**Instrument-level overnight data.** The gap is measured as an open-to-
previous-close jump. What happened *during* the night — the path, the
reversals, whether the gap was already fading by 09:00 — is invisible
here and is the most likely place a sharper version of the finding
lives.

**More holdout.** The filter's out-of-sample record is two periods, one
positive and one negative, pooling to zero. A third independent period
would move the answer materially in either direction, and only time
supplies it.

## 12. Honest limitations

- **The selected set's profitability is a coin flip.** +0.0044 R out of
  sample, −0.0167 R on the full sample, t = −0.95. Nothing here
  establishes that it is positive; what is established is that it is far
  better than the alternative.
- **One trade per day, first symbol alphabetically** is the sequencing
  rule in Phase 9. It was fixed in advance to avoid choosing the best
  one, but it is arbitrary and a different rule would give different
  streaks.
- **P800's firm rules carry P800's own grades.** Two of the seven are
  marked `SNIPPET_ONLY` or `UNVERIFIED`, and Tradeify's profit target
  was never located and is an assumption.
- **The broad panel is 2021–2026 only**, so the timeframe and asset
  conclusions rest on five and three-quarter years, not nineteen.
- **The gap effect's breadth is measured with one split.** 76% of cells
  positive is a strong signal, but the cells are not independent — six
  bar sizes share the same sessions, and instruments within a class move
  together — so that percentage is not 338 independent experiments.

---

## Artefacts

| file | contents |
|---|---|
| `docs/evidence/p813/atlas.json` | every phase's full output |
| `apps/core/scripts/research/p813/gap.py` | eight normalisations, ladders, the shape classifier |
| `apps/core/scripts/research/p813/grid2d.py` | two-way conditional maps |
| `apps/core/scripts/research/p813/validate.py` | frozen cells, frozen regions, the grid permutation |
| `apps/core/scripts/research/p813/breadth.py` | the same split across P811's whole map |
| `apps/core/scripts/research/p813/survival.py` | survival ladders, channel separation, worst states |
| `apps/core/scripts/research/p813/deploy.py` | friction in both units, account replay |
| `apps/core/scripts/research/p813/destroy.py` | the eight-test falsification battery |
| `apps/core/scripts/research/p813/run.py` | the driver |

Seeds fixed: 813 2026 for grid permutations, 813 0007 for the
destruction battery. Bin edges are always computed on discovery and
frozen before use elsewhere.
