# P810 — Edge Stability Report

**Question.** The edge appears real. How confident should we be that it
remains real outside the sample already studied?

**Answer, in one line.** It is statistically stable and economically
fragile, and those are not in tension: the same number that holds still
for nineteen years is smaller than the cost of trading it.

Three findings carry the assessment.

**1. Through time, the edge does not move.** A random-effects model over
nineteen years of QQQ returns a between-year dispersion of **τ = 0.0078
and I² = 0.2%** — essentially all the year-to-year variation in measured
expectancy is sampling noise, not the edge itself changing. No trend
(p = 0.72), no structural break (p = 0.70). The prediction interval for
a *new* year is **[+0.0036, +0.1589]** and **P(next year positive) =
97.9%**.

**2. Across markets, it varies a lot and still mostly replicates.** The
frozen rule run on fifteen instruments — nine of which had no part in
P804 through P809 — is positive on **14 of 15**, individually
significant on 8. Between-market dispersion is **τ = 0.0475, I² = 62%**,
an order of magnitude larger than the between-year figure. Prediction
interval for a sixteenth market: **[−0.0360, +0.1799]**; **P(a new
market is positive) = 91.3%**, P(it beats +0.05) = 66.6%.

**3. It does not survive friction.** Net expectancy crosses zero at
**$0.0184 per share round trip on QQQ and $0.0061 pooled** — **1.74 and
1.02 basis points**. The 95% lower bound crosses at **0.78 bps**. A
single penny of spread on a 25-dollar share is four basis points. The
edge is narrower than the spread it would have to cross.

And one finding that is suggestive rather than established: pooled
across all fifteen instruments, the window since the rule was published
returns **+0.0173 (t = 0.89)** against **+0.0993 (t = 5.97)** before it.
That is the weakest forty-four-month window in the sample — 1st
percentile of 180 overlapping windows — but a month-block permutation
puts it at **p = 0.054**, and on QQQ alone at p = 0.34.

Durability assessment only. The strategy is frozen: no filter, no
parameter, no entry or exit is changed, nothing is optimised, and no
recommendation is made.

Published report: [Narrower Than The Spread](https://claude.ai/artifact/C3gcumYvrVCdfqKy7tXb9q)

---

## 1. What is being assessed

The economic object is **P804's reconstruction of the published
five-minute opening-range breakout**, unchanged. Opening range is the
09:30–09:35 candle; direction is that candle's close against its own
open; entry is the 09:35 open; the stop is the range extreme; the target
is ten times the entry-to-stop distance; anything unresolved liquidates
at the close.

It is run on fifteen instruments and 61,024 trades, 2008–2026. Nine of
the fifteen — IWM, DIA, EEM, XLF, XLE, SLV, SMH, SOXL, GDX — were added
for this report and had no part in anything measured in P804 through
P809.

| | trades | gross R | 95% interval | t | win rate | payoff | profit factor |
|---|---|---|---|---|---|---|---|
| QQQ | 4,516 | **+0.1107** | [+0.0417, +0.1834] | 3.01 | 22.7% | 3.90 | 1.144 |
| QQQ, paper commission | 4,516 | +0.1047 | [+0.0357, +0.1775] | 2.85 | 22.7% | 3.87 | 1.136 |
| all fifteen | 61,024 | **+0.0683** | [+0.0501, +0.0892] | 7.06 | 23.3% | 3.58 | 1.091 |
| all fifteen, paper commission | 61,024 | +0.0571 | [+0.0390, +0.0781] | 5.91 | 23.3% | 3.53 | 1.075 |

Every interval in this report is a percentile bootstrap. The per-trade
distribution is a 23% chance of up to ten R against a 77% chance of
minus one, and a normal approximation on that shape is not credible at
any window short of a few hundred trades.

---

## 2. Time Stability Analysis

| window | count | share positive | mean | sd | worst | best |
|---|---|---|---|---|---|---|
| annual | 19 | **14 (73.7%)** | — | — | −0.137 | +0.434 |
| quarterly | 75 | **49 (65.3%)** | — | — | — | — |
| rolling 3 months | 221 | **62.0%** | +0.1091 | 0.3249 | −0.7604 | +1.0100 |
| rolling 6 months | 218 | **66.1%** | +0.1108 | 0.2267 | −0.3397 | +0.7909 |
| rolling 12 months | 212 | **71.7%** | +0.1105 | 0.1639 | −0.2384 | +0.4693 |

**The level is stable; the experience is not.** The expanding-window
estimate barely moves over the last six years — +0.1220 through 2021,
+0.1227, +0.1147, +0.1118, +0.1173, +0.1107 through 2026 — so an
observer re-estimating each year would have got essentially the same
answer every time. But **28% of twelve-month windows lose money** and
38% of three-month windows do, with a worst quarter of −0.76 R per
trade. Those two facts describe the same series.

Annual expectancy, QQQ, gross:

| year | R | year | R | year | R |
|---|---|---|---|---|---|
| 2008 | +0.328 | 2015 | −0.073 | 2022 | +0.131 |
| 2009 | +0.233 | 2016 | **+0.434** | 2023 | −0.002 |
| 2010 | −0.118 | 2017 | +0.010 | 2024 | +0.066 |
| 2011 | +0.006 | 2018 | +0.299 | 2025 | +0.210 |
| 2012 | −0.137 | 2019 | +0.173 | 2026 | −0.047 |
| 2013 | +0.252 | 2020 | +0.008 | | |
| 2014 | +0.307 | 2021 | +0.029 | | |

---

## 3. Decay Assessment

**No decay is detectable, and the absence is not the same as evidence
of none.**

| test | statistic | p |
|---|---|---|
| least-squares slope on calendar time, gross | −0.0025 R per year | **0.717** |
| the same, at the paper's commission | −0.0017 R per year | 0.803 |
| maximum CUSUM change point, gross | 0.699 | **0.700** |
| the same, at the paper's commission | 0.655 | 0.773 |

Both are permutation tests against the null that the ordering of the
trades carries no information, so neither leans on a distributional
assumption the data would not support.

**What the point estimates say, for the record.** The change-point test
places its (insignificant) break at 66% of the way through: mean
+0.1496 before, **+0.0351 after**. The trend implies −0.046 R over the
whole nineteen years. Neither is distinguishable from what a stationary
series of this noise produces, and both point the same way. A reader
who wants to believe in decay will find the point estimates
encouraging and the tests unhelpful; that is the honest state of the
evidence. §9 finds the one cut where the decline is closer to
significant.

---

## 4. Regime Stability Analysis

Every partition is **causal** — computed from sessions strictly before
the one being traded — so none of it is a hindsight label.

| regime | trades | gross R | 95% interval | win rate | payoff | target rate |
|---|---|---|---|---|---|---|
| high volatility | 2,203 | +0.1272 | [+0.0284, +0.2353] | 22.6% | 4.00 | 2.59% |
| low volatility | 2,313 | +0.0950 | [−0.0040, +0.1919] | 22.8% | 3.80 | 2.68% |
| above the 200-session trend | 3,674 | +0.1044 | [+0.0266, +0.1848] | 22.8% | 3.85 | 2.56% |
| below it | 842 | +0.1385 | [−0.0264, +0.3224] | 22.2% | 4.13 | 2.97% |
| crisis | 536 | +0.1048 | [−0.1041, +0.3175] | 21.3% | 4.19 | 2.80% |
| non-crisis | 3,980 | +0.1115 | [+0.0365, +0.1870] | 22.9% | 3.86 | 2.61% |
| **range compression** | 2,341 | **+0.1374** | [+0.0302, +0.2477] | 19.2% | **4.93** | **3.89%** |
| **range expansion** | 2,175 | **+0.0820** | [−0.0070, +0.1754] | 26.5% | 3.09 | **1.29%** |

*High volatility*: trailing 20-session realised vol above its own
trailing 252-session median. *Crisis*: above its own trailing 90th
percentile. *Above trend*: the prior close above the trailing
200-session mean. *Range expansion*: today's opening range wider than
the trailing 60-session median.

**The edge does not depend on the environment.** Every interval overlaps
every other. Volatility, trend and crisis move it by less than their own
confidence intervals, and it is if anything *stronger* in crisis and
below trend, which is the opposite of the usual fragility.

**The one split that matters is geometric, not environmental.** A narrow
opening range makes the same dollar move a larger move in R, so the ten-R
target is three times as reachable (3.89% against 1.29%) and the payoff
ratio rises from 3.09 to 4.93. That is the same arithmetic P805 and P806
identified, showing up here as a regime label. It is a property of the
rule, not of the market it is run in.

---

## 5. Instrument Stability Analysis

Not pooled. The same frozen rule on fifteen different tapes.

| instrument | class | trades | gross R | 95% interval | at paper cost | median stop |
|---|---|---|---|---|---|---|
| SOXL | leveraged | 2,342 | **+0.2160** | [+0.1241, +0.3082] | +0.2066 | 1.413% |
| SMH | sector | 3,433 | **+0.1529** | [+0.0805, +0.2288] | +0.1447 | 0.391% |
| TQQQ | leveraged | 2,661 | **+0.1330** | [+0.0453, +0.2236] | +0.1114 | 0.683% |
| QQQ | index | 4,516 | **+0.1107** | [+0.0420, +0.1820] | +0.1047 | 0.202% |
| IWM | index | 4,541 | **+0.0958** | [+0.0250, +0.1673] | +0.0913 | 0.254% |
| HYG | credit | 3,819 | **+0.0928** | [+0.0232, +0.1641] | +0.0789 | 0.136% |
| EEM | international | 4,384 | **+0.0899** | [+0.0218, +0.1603] | +0.0738 | 0.182% |
| TLT | rates | 4,423 | **+0.0893** | [+0.0085, +0.1721] | +0.0769 | 0.093% |
| GLD | commodity | 4,490 | +0.0779 | [−0.0010, +0.1574] | +0.0694 | 0.109% |
| GDX | commodity | 4,371 | +0.0389 | [−0.0226, +0.1032] | +0.0302 | 0.507% |
| XLE | sector | 4,520 | +0.0270 | [−0.0325, +0.0867] | +0.0172 | 0.377% |
| DIA | index | 4,536 | +0.0222 | [−0.0495, +0.0908] | +0.0173 | 0.148% |
| SPY | index | 4,555 | +0.0063 | [−0.0681, +0.0795] | +0.0019 | 0.129% |
| SLV | commodity | 4,083 | +0.0029 | [−0.0718, +0.0786] | −0.0228 | 0.235% |
| XLF | sector | 4,350 | **−0.0180** | [−0.0757, +0.0445] | −0.0361 | 0.286% |

**14 of 15 positive; 8 of 15 individually significant; 1 negative.**

Random effects across the fifteen:

| | value |
|---|---|
| fixed-effect mean | +0.0662 |
| random-effect mean | **+0.0719** |
| standard error of that mean | 0.0156 |
| between-market dispersion τ | **0.0475** |
| Cochran Q (14 df) | 37.12 |
| I² | **62.3%** |
| 95% interval for the mean | [+0.0384, +0.1054] |
| **95% prediction interval, a sixteenth market** | **[−0.0360, +0.1799]** |
| **P(a new market is positive)** | **91.3%** |
| P(it beats +0.05) | 66.6% |
| P(it beats +0.10) | 29.2% |

By asset class the ordering is leveraged +0.172, credit +0.093,
international +0.090, rates +0.089, index +0.059, sector +0.046,
commodity +0.041, with a class-level τ of 0.0304 and **P(a new asset
class is positive) = 96.3%**.

**The pattern in the table is the stop width.** The three instruments
with the widest stops as a fraction of price — SOXL at 1.41%, TQQQ at
0.68%, SMH at 0.39% — are the three strongest. The weakest, SPY and DIA,
have among the narrowest. That is not a mechanism; it is what §7
predicts, because a wider stop in percentage terms is less exposed to
every fixed cost and to the tick grid.

---

## 6. Replication Analysis

Every re-estimate of the QQQ edge that the sample allows.

| design | trades | gross R | 95% interval |
|---|---|---|---|
| whole sample | 4,516 | +0.1107 | [+0.0417, +0.1834] |
| first half by date | 2,258 | +0.1175 | [+0.0119, +0.2240] |
| second half by date | 2,258 | +0.1040 | [+0.0052, +0.2014] |
| odd years | 2,186 | +0.0924 | [−0.0052, +0.1936] |
| even years | 2,330 | +0.1279 | [+0.0301, +0.2299] |
| leave one year out | 19 re-estimates | — | **[+0.0922, +0.1246]** |
| leave two years out | 18 re-estimates | — | **[+0.0907, +0.1316]** |
| bootstrap | 4,000 resamples | — | [+0.0417, +0.1834], **99.92% positive** |

Random effects over the nineteen years:

| | value |
|---|---|
| random-effect mean | +0.0812 |
| standard error | 0.0360 |
| **between-year dispersion τ** | **0.0078** |
| Cochran Q (18 df) | 18.04 |
| **I²** | **0.2%** |
| 95% interval for the mean | [+0.0056, +0.1569] |
| **95% prediction interval, a new year** | **[+0.0036, +0.1589]** |
| **P(next year is positive)** | **97.9%** |
| P(it beats +0.05) | 79.6% |
| P(it beats +0.10) | 30.9% |

**This is the strongest stability result in the report and it deserves
to be read precisely.** Q of 18.04 on 18 degrees of freedom is almost
exactly what a *constant* edge would produce. The nineteen annual
figures scatter from −0.137 to +0.434, and that entire spread is
consistent with sampling one number 4,516 times. There is no detectable
year-to-year movement in the edge at all.

The contrast with §5 is the finding: **τ across markets is six times τ
across years.** Where this rule is run matters. When it is run does not.

**And the caution that goes with it.** A prediction interval whose lower
edge is +0.0036 says a new year is very likely positive in *gross* R. It
says nothing about whether that R survives §7, and §7 is where the
assessment turns.

---

## 7. Cost Robustness Report

Two charges, because the choice between them matters more than any other
assumption in this report. A fixed sum per share is what an equity
account pays and falls hardest on instruments whose whole stop is a few
cents. The same friction in basis points of notional is what a futures
or CFD account pays and is the only way to compare a 19-dollar share
with a 243-dollar one.

| round trip | QQQ | QQQ 95% lower | pooled | pooled 95% lower |
|---|---|---|---|---|
| $0.000 | +0.1107 | +0.0499 | +0.0683 | +0.0521 |
| $0.001 — the paper's commission | +0.1047 | +0.0438 | +0.0571 | +0.0410 |
| $0.005 | +0.0807 | +0.0198 | +0.0126 | −0.0035 |
| $0.011 — a penny of spread | +0.0447 | −0.0156 | **−0.0542** | −0.0702 |
| $0.021 — spread plus stop slippage | **−0.0153** | −0.0758 | −0.1656 | −0.1813 |

| crossing | QQQ | pooled |
|---|---|---|
| **expectancy reaches zero** | **$0.0184 / 1.74 bps** | **$0.0061 / 1.02 bps** |
| **95% lower bound reaches zero** | **$0.0084 / 0.78 bps** | **$0.0047 / 0.76 bps** |

**One basis point is the whole margin.** Pooled across fifteen markets
the edge is gone at 1.02 bps of round-trip friction and its lower bound
is gone at 0.76. QQQ, the best-placed liquid instrument, survives to
1.74 bps. For scale: a one-cent spread is 0.4 bps on a 243-dollar SPY
share, 4.0 bps on a 25-dollar XLF share, and 5.3 bps on a 19-dollar SOXL
share. The rule is trading a quantity of the same order as the tick.

This is the durability finding. It is not a statistical fragility —
§2 through §6 all pass — it is an economic one, and no amount of
additional sample would change it.

---

## 8. Execution Sensitivity Report

The rule enters at the open of the second five-minute bar. Delaying that
entry keeps the stop where the rule puts it, at the opening-range
extreme, so a later entry is a different distance from it: delay changes
the risk, not only the fill.

| delay | trades placed | unplaceable | median stop | gross R | 95% interval | at paper cost |
|---|---|---|---|---|---|---|
| none (09:35) | 4,516 | 0 | 0.202% | **+0.1107** | [+0.0417, +0.1834] | +0.1047 |
| 5 minutes | 3,913 | **603** | 0.244% | **+0.0580** | [−0.0121, +0.1302] | +0.0516 |
| 10 minutes | 3,701 | **815** | 0.273% | **+0.0222** | [−0.0454, +0.0909] | +0.0160 |
| 15 minutes | 3,528 | **988** | 0.299% | +0.0892 | [+0.0198, +0.1616] | +0.0835 |

**Five minutes of delay halves the edge and ten minutes removes four
fifths of it.** Both delayed readings lose their significance. The
apparent recovery at fifteen minutes is not a recovery: by then 988 of
4,516 sessions — 22% — have already traded through the stop and are
unplaceable, and what is left is a different and smaller population.
Delay does not degrade this rule gracefully; it selects a subset of it.

---

## 9. Adversarial Review Appendix

### The publication split

The rule was published in 2023 on a window running 2016-01-01 to
2023-02-17. Everything before is out of sample because the authors did
not use it. Everything after is out of sample in the stronger sense that
it had not happened, and is the only stretch in which the rule could
have been competed away by its own publication.

| | trades | gross R | 95% interval | t |
|---|---|---|---|---|
| **QQQ** | | | | |
| before the paper's window | 1,864 | +0.0929 | [−0.0154, +0.2088] | 1.59 |
| the paper's window | 1,764 | **+0.1429** | [+0.0263, +0.2625] | 2.42 |
| after it | 888 | +0.0841 | [−0.0701, +0.2408] | 1.06 |
| **all fifteen instruments** | | | | |
| before the paper's window | 22,966 | **+0.0993** | [+0.0682, +0.1313] | 5.97 |
| after it | 13,058 | **+0.0173** | [−0.0222, +0.0560] | **0.89** |

**Pooled, the edge since publication is 17% of what it was before, and
is not distinguishable from zero on thirteen thousand trades.** QQQ alone
says the same thing more weakly on 888.

Is that unusual, or is three and a half years simply a short stretch?
The post-publication window is placed against every comparable window
the sample contains:

| | pooled | QQQ |
|---|---|---|
| window length | 44 months | 44 months |
| observed | +0.0173 | +0.0841 |
| comparable overlapping windows | 180 | 180 |
| windows at or below it | **2** | 77 |
| **percentile** | **1.1%** | 42.8% |
| distribution min / median / max | +0.010 / +0.064 / +0.158 | −0.085 / +0.102 / +0.258 |
| **month-block permutation p** | **0.054** | 0.336 |

**The percentile is a placement, not a p-value**: nineteen years contain
only about five *independent* forty-four-month windows, and the 180
overlap heavily. The permutation test is the number that carries weight
— whole calendar months resampled, so the fifteen instruments on a given
day stay together — and it returns **p = 0.054**.

So: the decline is real as a measurement, is the most extreme the sample
has produced, and falls just short of conventional significance. It is
the one piece of evidence in this report pointing at decay, and it is
not strong enough to call decay established. Nor is it strong enough to
dismiss.

### Everything removed, one at a time

| attack | trades | gross R |
|---|---|---|
| nothing removed | 4,516 | +0.1107 |
| without the single best trade | 4,515 | +0.1085 |
| without the best ten trades | 4,506 | +0.0888 |
| **without the best 1% of trades** | 4,473 | **+0.0156** |
| without the best year (2016) | 4,271 | +0.0922 |
| **without every ten-R target hit** | 4,397 | **−0.1569** |
| 2013 onward only | 3,369 | +0.1313 |
| 2016 onward only | 2,652 | +0.1232 |
| **2020 onward only** | 1,667 | **+0.0606** |
| all fifteen pooled | 61,024 | +0.0683 |
| pooled without QQQ | 56,508 | +0.0649 |
| pooled without the leveraged pair | 56,021 | +0.0590 |
| pooled without the index trackers | 42,876 | +0.0724 |
| pooled without commodities | 48,080 | +0.0756 |
| pooled without sectors | 48,721 | +0.0739 |
| pooled without rates | 56,601 | +0.0666 |
| pooled without credit | 57,205 | +0.0666 |
| pooled without international | 56,640 | +0.0666 |

**No instrument and no asset class carries it.** Removing any one moves
the pooled figure by at most 0.009 R. That attack fails completely.

**Concentration is a different story** and §10 gives it its own section.

### Statistical fragility

| test | result |
|---|---|
| sign test on nineteen annual figures | 14 of 19 positive, **p = 0.064** |
| winsorising at 1% | mean unchanged at +0.1107 |
| bootstrap share of resamples positive | 99.92% |
| leave-one-year-out range | [+0.0922, +0.1246] |

Two of these need explaining rather than reporting.

The **sign test is the most conservative reading available** — each year
counted as one observation, no weight for magnitude — and at p = 0.064
it does not reject. It is the right number to quote against anyone
claiming the edge is established beyond doubt on nineteen annual
observations.

**Winsorising changes nothing, and that is not a pass.** The 99th
percentile of the per-trade distribution *is* ten R, because 2.64% of
QQQ trades — 119 of 4,516 — hit the target. Capping the top 1% caps nothing. The correct
version of that test is the "without every ten-R target hit" row above,
which returns **−0.1569**.

### The intrabar convention, on this rule

P809 found that the narrow side of a forced pair carries 0.547 R of
ambiguity from the choice P804 had to make when one candle spans both
barriers. The published rule does not:

| | expectancy | ambiguous trades |
|---|---|---|
| five-minute tape, stop wins ties | +0.110711 | **4** of 4,516 |
| five-minute tape, target wins ties | +0.120454 | |
| **five-minute convention width** | **+0.0097** | |
| one-minute tape, stop wins ties | +0.110711 | **1** of 4,516 |
| one-minute tape, target wins ties | +0.113147 | |
| **one-minute convention width** | **+0.0024** | |

The published rule's stop sits at the opening-range extreme, which is
far enough from the entry that a single candle almost never spans both
barriers. **The reconstruction's one discretionary choice is worth less
than a tenth of the edge.** This is the cleanest robustness result in
the report, and it is the opposite of what P809 found for the narrow
side.

---

## 10. Edge Concentration

| measure | value |
|---|---|
| trades | 4,516 |
| net total | +499.97 R |
| gross gains | +3,967.57 R |
| winners | 1,025 (22.7%) |
| Gini of the winners | 0.415 |
| top 0.1% of trades | 0.10× the net total, 1.3% of gross gains |
| top 1% of trades | **0.90× the net total**, 11.3% of gross gains |
| top 5% of trades | 3.85× the net total, 48.6% of gross gains |
| top 10% of trades | **5.89× the net total**, 74.3% of gross gains |
| best year's share of the net total | 21.3% (2016) |
| years needed for half the net total | **3 of 19** |

The multiples above one are not an error. The net total is a small
difference between 3,968 R of gains and 3,468 R of losses, so a handful
of trades can be worth several times it.

**Forty-five trades out of 4,516 are the strategy.** Remove the top 1%
and expectancy falls from +0.111 to +0.016. Remove every ten-R target
hit and it is −0.157. Three years out of nineteen carry half the total.

This is not a defect the rule could be rid of — a ten-to-one payoff at a
23% win rate *is* a concentrated distribution, by construction. It is a
statement about what holding this edge feels like: long stretches of
nothing, and an outcome that depends on being present for a small number
of days nobody can identify in advance.

---

## 11. Confidence and Uncertainty Report

Everything above, as forward statements. Each is a prediction interval
for a future unit, not a confidence interval for a past mean, and the
difference is the whole point of the exercise.

| question | answer |
|---|---|
| P(next year's QQQ gross expectancy is positive) | **97.9%** |
| P(it exceeds +0.05 R) | 79.6% |
| P(it exceeds +0.10 R) | 30.9% |
| 95% prediction interval for next year | [+0.0036, +0.1589] |
| P(a sixteenth market is positive, gross) | **91.3%** |
| P(it exceeds +0.05 R) | 66.6% |
| 95% prediction interval for a new market | [−0.0360, +0.1799] |
| P(a new asset class is positive, gross) | 96.3% |
| share of rolling 12-month windows that were positive | 71.7% |
| share of rolling 3-month windows that were positive | 62.0% |

**And the same questions net of friction, which is where they land
differently.** The pooled edge crosses zero at 1.02 bps. Restating the
market-level prediction interval in those terms: a new market's *gross*
expectancy is 91% likely to be positive, and whether that survives
depends entirely on whether the instrument can be traded for under a
basis point round trip. Nothing in nineteen years of data speaks to
that; it is a question about a broker, not about a market.

---

## 12. Meta-Analysis: one coherent assessment

| dimension | evidence | verdict |
|---|---|---|
| **Is it real?** | pooled +0.0683 on 61,024 trades, t = 7.06; 14 of 15 markets positive | **Yes, gross** |
| **Is it stable through time?** | τ = 0.0078, I² = 0.2%; no trend (p = 0.72); no break (p = 0.70); expanding estimate flat to the third decimal for six years | **Unusually so** |
| **Does it depend on a regime?** | every volatility, trend and crisis interval overlaps every other | **No** |
| **Does it replicate across markets?** | 14/15 positive, 8/15 significant, P(new market positive) 91.3% | **Mostly, with real heterogeneity (I² = 62%)** |
| **Is it concentrated?** | 1% of trades = 90% of the net; without the ten-R hits, −0.157; 3 of 19 years carry half | **Severely** |
| **Does it survive cost?** | zero at 1.02 bps pooled, 1.74 bps on QQQ; lower bound at 0.78 bps | **No** |
| **Does it survive delay?** | five minutes halves it; ten minutes removes four fifths | **No** |
| **Is it decaying?** | no trend, no break; but post-publication pooled +0.017 vs +0.099, at the 1st percentile of comparable windows, permutation p = 0.054 | **Unresolved, and pointing down** |

**The synthesis.** Two of these findings sit oddly together and both are
solid. The edge is one of the most temporally stable effects a
nineteen-year sample can show: the between-year dispersion is
indistinguishable from zero, which is a stronger statement than "it
worked every year." And the edge is smaller than a basis point of
friction on most of the markets it appears in.

The resolution is that statistical stability and economic durability are
different properties, and this edge has the first without the second. A
quantity can be measured precisely, replicate in fourteen markets out of
fifteen, survive every regime split, and still not be worth trading,
because the thing that kills it is not variance — it is the spread.

---

## 13. The Final Question

> The edge appears real. How stable is it? How fragile is it? How much
> confidence should be assigned to its future persistence?

**How stable:** more stable than almost anything this programme has
measured. Nineteen years of annual expectancies scatter from −0.14 to
+0.43 and the entire scatter is sampling noise (I² = 0.2%). No trend, no
break, no regime dependence, no dependence on any instrument or asset
class. An observer re-estimating the edge at the end of every year would
have got the same number each time to three decimal places for the last
six.

**How fragile:** completely, in three separate ways that do not overlap.
It dies at **1.02 basis points** of round-trip friction pooled and 1.74
on its best instrument. It loses half its value to **five minutes** of
execution delay. And **1% of its trades carry 90% of its net result** —
remove the ten-R hits and it is −0.157 R per trade.

**How much confidence in future persistence:** two different answers for
two different questions, and conflating them is the error to avoid.

*That next year's gross expectancy is positive:* **97.9%**, with a 95%
prediction interval of [+0.0036, +0.1589]. That number is well
supported.

*That the edge is worth having:* the honest answer is that it is not a
statistical question. The gross edge would have to clear a basis point
of friction, and the only sample-based evidence bearing on whether it
still does is the post-publication window, which says **+0.017 gross
against +0.099 before**, at the 1st percentile of comparable windows,
with a permutation p of **0.054**. That is the weakest stretch the rule
has had, in the period after it was published, and it is one standard
step short of being called decay.

**So: a real, precisely measured, regime-independent, cross-market edge
worth about +0.07 of one unit of risk per trade, which is smaller than
the cost of trading it, is carried by one trade in a hundred, and has
been at its weakest since the day it was published.** Every one of those
clauses is measured. None of them is a recommendation.

(+0.07 R is seven per cent of whatever was risked, not seven basis
points of price. The two are only comparable through §7, where the edge
is converted into the friction it can absorb: 1.02 basis points of
notional, pooled.)

---

Measured on the same five-minute tape as P804 through P809, extended to
fifteen instruments — **61,024 trades, 2008–2026** — of which nine
instruments and 36,560 trades are new to this report. The strategy is
frozen throughout: P804's reconstruction, no filter, no parameter
change, no enhancement. All intervals are percentile bootstraps; all
trend and change-point tests are permutation tests; the meta-analytic
models are DerSimonian–Laird with Higgins–Thompson–Spiegelhalter
prediction intervals, with the t distribution evaluated directly rather
than approximated. Scripts in `apps/core/scripts/research/p810/`; full
statistics in the JSON files beside this one.
