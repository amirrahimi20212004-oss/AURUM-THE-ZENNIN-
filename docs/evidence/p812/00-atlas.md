# P812 — Edge Concentration Atlas v1

**Question.** Which market states contain the edge, and which destroy
it?

**Answer, in one line.** The edge concentrates in one identifiable
state — mornings that open on a large overnight gap — and that
concentration is real, robust and out-of-sample, but it doubles a
friction tolerance of 0.9 basis points to 1.9 and a realistic round trip
costs three.

Six findings carry the atlas.

**1. The rule is not a ten-to-one lottery. It is a survive-the-day
trade.** Across 58,459 trades the time exit contributes **+0.550 R per
trade taken** against the 10R target's **+0.257**. A trade that reaches
the close pays a median **+2.0 R** and is negative only about five
percent of the time. And the two channels behave differently through
time: the 10R channel falls from +0.318 to +0.206 per trade across the
three pre-registered splits while the time exit does not move at all
(+0.537, +0.565, +0.554). **All of the decay P810 measured lives in the
10R channel.**

**2. The two payout channels are born in opposite states, in the same
variable.** 10R winners sit at position **0.290** of stop width within
their own instrument; time-exit winners sit at **0.625**. A narrow stop
puts a ten-times target within a day's reach; a wide stop is what lets a
trade survive the session. Since stop width is also what sets friction
burden, every filter faces the same trade-off, and no filter can feed
both channels.

**3. The one state that survives everything is a large overnight gap.**
Selecting the wider half of |gap| lifts expectancy by **+0.157 R**
(t = 7.96) against the half it rejects, is positive in **16 of 18
years**, survives leaving out any year, any instrument and any regime,
and in walk-forward — re-derived each year from the past alone — is
positive in **13 of 14 years** with a pooled lift of **+0.078 R**. Two
near-identical formulations of the same idea (gap percentile, gap
against ATR) behave the same way.

**4. Losses concentrate in crisis volatility.** The worst decile of
trades sits at position 0.711 on the crisis flag, 0.764 on ATR
percentile, 0.753 on market realised volatility. This is the plainest
result in the milestone and the least surprising.

**5. The strongest statistical finding in the study is a false
discovery.** Exactly one feature of eighty clears the family-wise
permutation maximum: **week of month** (t = −4.355, p = 0.0005, against
a null maximum of 3.844). It then fails the gauntlet — negative in
validation, negative in one regime, and a walk-forward lift of +0.003.
The feature that best survives the strictest statistical test does not
survive contact with out-of-sample data.

**6. Selective participation improves the edge by about a factor of two,
and two is not enough.** A pre-trade quality score built only from
discovery-year information and evaluated on data it never saw raises
holdout expectancy from **+0.0284 to +0.0616 R** and raises the friction
it can absorb from **0.51 to 1.30 basis points**. The best single
condition reaches **1.87 bps**. P810 measured a realistic retail round
trip at about **3 bps**. The improvement is real, replicable, and
insufficient.

Discovery only. No rule modification was made, no parameter was tuned,
no filter is recommended for deployment, and every number below is
reported gross **and** net of friction because the net column is the one
that decides.

Published report: [The Half That Pays](https://claude.ai/artifact/MTMwotinkca5freWvw8CLh)

---
## 1. What is being studied, and what is not

The object is **P804's reconstruction of the published five-minute
opening-range breakout**, unchanged. The opening range is the
09:30–09:35 candle; direction is that candle's close against its own
open; entry is the 09:35 open; the stop is the opposite extreme of the
opening candle; the target is ten times the entry-to-stop distance;
anything unresolved liquidates at the close; a candle that touches both
barriers is resolved as a stop.

**No rule modification is permitted in this milestone and none was
made.** Nothing here changes an entry, an exit, a stop, a target or a
parameter. Every trade the frozen rule places is measured, and the only
new thing is a description of the world as it stood at the moment the
trade was taken.

The population is **P810's fifteen instruments over 2008–2026**: QQQ,
SPY, DIA, IWM, TQQQ, SOXL, SMH, XLF, XLE, EEM, GLD, SLV, GDX, TLT, HYG.
65,392 sessions produce 61,798 trades, of which **58,459 survive the
warm-up** — no trade is scored until its instrument has a full year of
history behind it, because a percentile computed against four sessions
is not a percentile.

P811 mapped where the edge lives across instruments, timeframes and
session clocks. P812 holds all three fixed at the place P811 found most
reliable — US equity products, five-minute bars, the New York open — and
asks the remaining question: **within that place, which states of the
world hold the edge and which destroy it?**

## 2. The causality discipline

Every feature must be knowable at **09:35 Eastern**, the moment of
entry. There are exactly two admissible sources:

- the sessions strictly **before** today, for any instrument; and
- **today's opening-range bar**, 09:30–09:35, which has closed.

Today's daily bar is never read for today's features. The feature walk
is written as a forward pass in which day *i* sees the accumulators as
they stood after day *i−1*, and is handed today's opening bar
separately.

That discipline is worth nothing asserted and everything tested, so it
is tested three ways against the real feature code:

| gate | what it does | result |
|---|---|---|
| **no future days** | rebuild a feature row from a history truncated at that day; the row must not change | 40/40 rows identical |
| **no same-day close** | corrupt today's daily high, low, close and volume — ×3, ×0.25, ×2.5, ×17 — leaving the opening bar alone; the row must not change | 40/40 rows identical |
| **market state causal** | the same corruption applied to the cross-asset block | passes |

Truncation is the only honest test of lookahead: a feature cannot pass
it by merely *looking* causal. The second gate matters because
truncation still leaves today's own daily bar in view, and that bar
closes at 16:00 — six and a half hours after entry. A gate failure
stops the run rather than reporting numbers built on a leak.

## 3. The pre-registered split

Declared before any result was read, and never changed:

| split | years | trades | role |
|---|---|---|---|
| **discovery** | 2008–2016 | 23,690 | the only place a candidate may be found |
| **validation** | 2017–2021 | 17,540 | read once a candidate exists |
| **holdout** | 2022–2026 | 17,229 | read once, at the end, with nothing chosen in view |

Every selection function in the code takes discovery rows and nothing
else. The split is a property of the row rather than an argument, so a
slip would have to be deliberate.

Leave-one-year-out and leave-one-instrument-out are run on the full
sample, and they are *not* out-of-sample tests — they are influence
tests, asking whether one year or one ticker is carrying a result.
Walk-forward is the only test that simulates use: the condition is
re-derived each year from everything known at the time and applied to
the next year alone.

## 4. The feature catalogue

Eighty pre-trade state variables, in the brief's seven groups.

| group | features |
|---|---|
| **volatility** | ATR(14) in %, its 252-day percentile; 20-day and 5-day realised volatility and the ratio between them; the 20-day realised-volatility percentile; overnight (gap) volatility; intraday (open-to-close) volatility; the share of total variance arriving overnight; previous day range; previous week range |
| **opening range** | width in %, its 252-day percentile, width against ATR; body ratio; close position in range; opening-bar volume against its 60-day median; entry against the range midpoint and against the range's typical price; the stop width itself |
| **gap** | signed and absolute size, its 252-day percentile, size against ATR, whether the gap agrees with the rule's direction, whether the opening bar extended it |
| **trend** | distance from the 20-, 50- and 200-day moving averages in % and in ATR units; 20- and 60-day log-price slope; Kaufman efficiency ratio; days since the last 50-day crossing; whether the rule's direction agrees with the 50-day trend |
| **location** | distance from the 21-day and 252-day high and low; position within each range; previous-day volume ratio |
| **market state** | the broad tape's 1-, 5- and 20-day return, distance from its 200-day average, its realised volatility and percentile, its drawdown from the year's high; three disjoint regimes — bull, bear, crisis; this morning's market-wide gap; this morning's cross-sectional opening-range width and breadth, and their percentiles |
| **overnight** | dollar move and its magnitude, currency range, imbalance, path efficiency |
| **calendar** | day of week, week of month, day of month, month, quarter; options-expiry day, days to expiry, expiry week; month-end week, quarter-end month; reporting-season proxy; days since the last session; post-long-weekend flag |

### Two substitutions, named rather than hidden

**No volatility index.** The vendor returns 404 for VIX, VIXY, VXX and
UVXY, so the brief's implied-volatility block cannot be answered as
written. In its place: trailing realised volatility and its percentile
for the level and the percentile; the ratio of five-day to twenty-day
realised volatility for the trend; and this morning's cross-sectional
opening-range width for a forward-looking reading of today. Realised
volatility is backward-looking and carries no risk premium, so these
are weaker instruments than VIX would be, and **the realised/implied
ratio cannot be formed at all**.

**No pre-market tape.** The US equity sessions begin at 09:30, and the
vendor's index CFDs turn out to carry only their own cash session before
2025 — seven distinct hours a day, checked rather than assumed. So the
overnight block is measured where it actually trades: hourly **EUR/USD
and USD/JPY**, which do carry all twenty-four hours back to 2008, over
the window from 16:00 Eastern to 09:30 Eastern. That is a market-wide
proxy and cannot say what happened overnight in gold or in credit; what
it can say is whether the night was quiet or violent, which way the
dollar went, and whether the move arrived in one direction or churned.

Two candidate features were **removed** rather than reported.
`open_instruments` counts how many of the fifteen were trading that
morning, which rises as ETFs launch, so it is a proxy for the date and
nothing else — and because the worst losses cluster in 2008 it produced
the largest apparent effect in the entire study before it was cut.
`on_fx_hours` is the same kind of thing for the currency tape.
## 5. Where the money actually is: the three exits

Before asking which states hold the edge, it is worth asking what the
edge is made of. The rule has three exits and they are not three shades
of one thing: a target is always exactly +10R, a stop is always exactly
−1R, and the time exit is whatever the day happened to leave.

**Per trade taken, across all 58,459 trades:**

| exit | trades | share | mean R | R per trade taken | share of total R |
|---|---|---|---|---|---|
| target (10R) | 1,502 | 2.6% | +10.00 | **+0.257** | +4.21 |
| stop | 43,626 | 74.6% | −1.00 | **−0.746** | −12.24 |
| **time exit** | 13,331 | 22.8% | **+2.41** | **+0.550** | **+9.03** |
| **net** | 58,459 | | | **+0.061** | |

The shares of total R are large and of opposite sign because the net is
a small difference between large numbers — that is the whole character
of this strategy.

**The time exit is the larger engine, and the only stable one.**

| split | target /trade | stop /trade | time exit /trade | net /trade |
|---|---|---|---|---|
| discovery 2008–2016 | +0.318 | −0.763 | **+0.537** | +0.092 |
| validation 2017–2021 | +0.225 | −0.739 | **+0.565** | +0.051 |
| holdout 2022–2026 | +0.206 | −0.731 | **+0.554** | +0.028 |

Across nineteen years the 10R channel falls by a third — +0.318 to
+0.206 per trade — while the time exit does not move at all: +0.537,
+0.565, +0.554. The stop channel is flat. **Every bit of the decay P810
measured lives in the 10R channel.**

A trade that reaches the close is almost never a loser:

| split | p05 | p25 | median | p75 | p95 |
|---|---|---|---|---|---|
| discovery | −0.21 | +0.93 | +2.22 | +3.94 | +6.83 |
| validation | −0.24 | +0.81 | +1.95 | +3.50 | +6.50 |
| holdout | −0.30 | +0.67 | +1.77 | +3.36 | +6.44 |

Only about five percent of time exits are negative, and the median pays
two units of risk. This reframes the strategy: it is not a ten-to-one
lottery with a low hit rate. It is a trade that loses one unit
three-quarters of the time and is paid, on the quarter of days it
survives, roughly two units for having survived.

## 6. Winner and loser concentration

Cohorts are defined by outcome and then looked up in each feature's own
within-instrument distribution, by mid-rank. A cohort sitting at 0.500
is telling us nothing about that feature; one sitting at 0.290 is
telling us a great deal.

**The 10R winners and the time-exit winners are born in opposite
states.** This is the single most important structural result in P812.

| feature | 10R winners | time-exit winners | time-exit losers | stop-outs |
|---|---|---|---|---|
| **stop width** | **0.290** | **0.625** | 0.737 | 0.473 |
| opening range vs ATR | 0.344 | 0.603 | 0.723 | 0.476 |
| opening range percentile | 0.348 | 0.591 | 0.699 | 0.479 |
| opening range width | 0.362 | 0.576 | 0.681 | 0.483 |
| opening bar body ratio | 0.368 | 0.597 | 0.655 | 0.478 |

A 10R event needs a **narrow** stop, because the target is ten times
that distance in price and a narrow stop puts it within a day's reach.
A time-exit gain needs a **wide** stop, because a wide stop is what lets
a trade survive the session at all. The two payout channels are not
merely different; they are opposed in the same variable, and the
variable is the one that also decides friction.

**Losses concentrate in high-volatility crisis states.** The worst
decile of trades sits at position 0.711 on the crisis regime flag, 0.764
on ATR percentile, 0.753 on market realised volatility and 0.738 on
trailing intraday volatility. That is the plainest finding in the
milestone and also the least surprising: the biggest losses happen when
the market is moving most.

Two cautions on reading these z-scores. The cohorts are defined by
*outcome*, and outcomes cluster heavily in time — the worst decile is
concentrated in 2008–2009 — so any feature that trends across the sample
will show a large z whether or not it has predictive content. The
z-values are therefore descriptive, not tests; the permutation and the
holdouts in §8 and §9 are what settle whether anything here is
actionable. The shift column is the one to read first, and the z second.
## 7. Edge decomposition: every feature, every decile

Each feature cuts its instrument's own trades into ten equal-count
buckets (or, for a flag, into its levels) and each bucket reports the
full metric set. Two statistics are carried: the **top-minus-bottom**
difference, which is what a trader would feel, and the **Spearman
correlation** between bucket rank and expectancy, which says whether the
ladder is ordered rather than merely having two odd ends.

The eighteen strongest by |t| on the discovery years:

| feature | kind | t | Spearman | top − bottom | net at 3bps, top | net at 3bps, bottom | 10R rate top/bottom |
|---|---|---|---|---|---|---|---|
| `cal_week_of_month` | ladder | -4.49 | -0.236 | -0.3173 | -0.3518 | -0.0095 | 2.08% / 3.41% |
| `cal_day_of_month` | ladder | -3.44 | -0.382 | -0.2487 | -0.2993 | -0.0282 | 2.75% / 3.49% |
| `prev_day_range_pct` | ladder | -3.21 | -0.333 | -0.2383 | -0.1597 | -0.0878 | 3.47% / 3.87% |
| `mkt_rv20` | ladder | -3.05 | -0.212 | -0.2326 | -0.1098 | -0.0192 | 3.35% / 4.34% |
| `gap_rank252` | ladder | +2.85 | +0.927 | +0.2033 | -0.0188 | -0.3073 | 2.88% / 2.99% |
| `cal_month_end_week` | categorical | -2.72 | — | -0.1071 | -0.2361 | -0.1102 | 3.00% / 3.23% |
| `atr14_pct` | ladder | -2.69 | -0.491 | -0.1951 | -0.1804 | -0.1583 | 3.09% / 3.58% |
| `intraday_vol20` | ladder | -2.67 | -0.685 | -0.1948 | -0.1592 | -0.1214 | 3.17% / 3.49% |
| `on_fx_efficiency` | ladder | +2.62 | +0.430 | +0.1923 | -0.0013 | -0.1949 | 3.60% / 3.03% |
| `gap_abs_pct` | ladder | +2.57 | +0.855 | +0.1859 | +0.0068 | -0.2896 | 3.22% / 2.90% |
| `rv20` | ladder | -2.29 | -0.673 | -0.1678 | -0.1474 | -0.1310 | 3.30% / 3.62% |
| `range_position_21d` | ladder | -2.22 | -0.503 | -0.1539 | -0.3521 | -0.1429 | 2.12% / 3.54% |
| `on_dollar_ret` | ladder | -2.22 | -0.042 | -0.1668 | -0.1369 | +0.0419 | 3.26% / 3.58% |
| `overnight_vol20` | ladder | -2.21 | -0.697 | -0.1668 | -0.0873 | -0.0547 | 3.77% / 3.70% |
| `cal_earnings_season` | categorical | +2.17 | — | +0.0730 | -0.0917 | -0.1646 | 3.46% / 3.00% |
| `gap_vs_atr` | ladder | +2.06 | +0.842 | +0.1454 | -0.0923 | -0.2869 | 2.71% / 2.90% |
| `trend_duration` | ladder | -2.04 | -0.115 | -0.1535 | -0.1696 | -0.0053 | 3.43% / 3.41% |
| `prev_week_range_pct` | ladder | -2.01 | -0.855 | -0.1502 | -0.0995 | -0.0989 | 3.51% / 3.75% |

Three things to read from that table.

**The net columns are negative almost everywhere, at both ends.** Of the
eighteen strongest features, the number whose *best* decile is still
profitable after three basis points of friction is one. Whatever the
edge concentration is, it is mostly a rearrangement of losses.

**The most ordered relationships are the gap family.** `gap_abs_pct`
(Spearman +0.855), `gap_vs_atr` (+0.842) and `gap_rank252` (+0.830) are
the only strong effects that are also monotone across the whole ladder,
which is what distinguishes a relationship from two odd ends.

**Everything that raises gross expectancy narrows the stop.** Low
trailing volatility, a narrow previous-day range and a quiet market all
raise gross R and all shrink the risk unit, so the same basis point of
cost buys a larger fraction of it. That is why the gross and net columns
disagree so often, and it is the same mechanism P811 found across
instruments, now visible within one.

## 8. Multiple-testing defence

Eighty features, each cut ten ways, is a great many looks, so every
statistic is read against a null in which the features are real, the
outcomes are real, and only the link between them has been destroyed.
The null is a **circular block shift**: within each instrument the
outcome series is rotated by a whole number of months while the feature
rows stay put, with the same offset applied to every instrument at once.
Rotation preserves each feature's serial correlation, each outcome's
clustering of good and bad stretches, and the fact that fifteen
instruments share a bad Tuesday. Shuffling trades one at a time would
destroy all three and produce a null far too easy to beat. Two thousand
draws.

| | gross (0 bps) | net (3 bps) |
|---|---|---|
| features tested | 80 | 80 |
| null max \|t\|, median | 2.92 | 7.882 |
| **null max \|t\|, 95th pct** | **3.844** | **10.011** |
| Bonferroni threshold | 3.421 | 3.421 |
| **clearing the permutation maximum** | **1** | **0** |
| Benjamini-Hochberg discoveries at 5% | 7 | 8 |
| expected false among them | 0.35 | 0.4 |
| expected to beat p=0.05 if all were null | 4.0 | 4.0 |

**Exactly one feature of eighty clears the family-wise permutation
maximum**, and only at zero friction: `cal_week_of_month`, t = −4.355,
permutation p = 0.0005. §13 shows it is a false discovery anyway.

At three basis points the null maximum rises to **10.011**, which
deserves an explanation rather than an eyebrow. Net R is gross minus the
cost times a burden that is a property of the trade's own stop, and
therefore known before entry. The null shifts the gross component and
leaves the burden with its row — as it must, since shuffling the burden
would destroy the very link being tested — so any feature that predicts
stop width predicts net R *mechanically*, under the null as much as
under the data. The high threshold is the test correctly refusing to
credit that as an edge.

**Benjamini-Hochberg discoveries at 3 bps** (8 of 80, expected false
0.4): `cal_day_of_month`, `cal_month_end_week`, `cal_week_of_month`, `gap_abs_pct`, `gap_rank252`, `on_dollar_ret`, `on_fx_efficiency`, `rv5_over_rv20`.

Those eight are fewer ideas than they look. `cal_day_of_month`,
`cal_week_of_month` and `cal_month_end_week` are one thing measured
three ways; `gap_abs_pct` and `gap_rank252` are one thing measured
twice; `on_dollar_ret` and `on_fx_efficiency` are both the overnight
currency session. **Four distinct ideas survive Benjamini-Hochberg: the
calendar position within the month, the size of the gap, the character
of the overnight session, and the ratio of short-run to long-run
volatility.**

A note on the Spearman family: 66 of 80 features produced a
defined Spearman statistic. The other 14 are two-level flags, which
have a difference between their groups but no ordering, and they are
excluded from the Spearman correction rather than given a p-value.
§13 records what happened when they were not.

## 9. The gauntlet

Nine candidate conditions were derived — one per feature that cleared
Benjamini-Hochberg on the discovery years — each of the form *keep the
better half of this feature*, with "better" fixed by its discovery-set
direction and the cut fixed at each instrument's discovery-set median.
Halves rather than deciles, because a condition that trades one day in
ten is not a strategy and because the half is the least selective cut
that could show anything.

Each was then put through every test the brief names. All figures net of
three basis points.

| condition | selects | selected | rejected | difference | t | years + | LOYO | LOIO | regimes | walk-forward | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `cal_day_of_month_low_half` | 52% | -0.1376 | -0.1498 | +0.0121 | +0.61 | 10/18 | **no** | yes | **no** | 9/14, +0.0064 | rejected |
| `cal_month_end_week_low_half` | 79% | -0.1334 | -0.1822 | +0.0488 | +2.02 | 12/18 | yes | yes | yes | 8/14, +0.0027 | rejected |
| `cal_week_of_month_low_half` | 69% | -0.1361 | -0.1596 | +0.0235 | +1.11 | 12/18 | yes | yes | **no** | 9/14, +0.0030 | rejected |
| `gap_abs_pct_high_half` | 52% | -0.0676 | -0.2245 | +0.1569 | +7.96 | 16/18 | yes | yes | yes | 13/14, +0.0784 | **SURVIVES** |
| `gap_rank252_high_half` | 51% | -0.0746 | -0.2166 | +0.1420 | +7.20 | 17/18 | yes | yes | yes | 11/14, +0.0575 | **SURVIVES** |
| `gap_vs_atr_high_half` | 52% | -0.0737 | -0.2186 | +0.1449 | +7.35 | 17/18 | yes | yes | yes | 13/14, +0.0681 | **SURVIVES** |
| `on_dollar_ret_low_half` | 50% | -0.1406 | -0.1463 | +0.0057 | +0.29 | 10/18 | **no** | **no** | **no** | 8/14, +0.0022 | rejected |
| `on_fx_efficiency_high_half` | 52% | -0.1235 | -0.1647 | +0.0412 | +2.08 | 11/18 | yes | yes | yes | 7/14, +0.0013 | **SURVIVES** |
| `rv5_over_rv20_high_half` | 50% | -0.1288 | -0.1580 | +0.0292 | +1.48 | 11/18 | yes | yes | **no** | 9/14, +0.0134 | rejected |

**Four survive, and three of them are the same idea.** `gap_abs_pct`,
`gap_rank252` and `gap_vs_atr` are three ways of asking how large the
overnight gap was; they select the same 52% of mornings and produce the
same answer. `on_fx_efficiency` — whether the overnight currency move
arrived in one direction or churned — is a genuinely separate variable.

**The walk-forward column separates them.** Gap size is positive in 13
of 14 walk-forward years with a pooled lift of +0.078 R; overnight
efficiency is positive in 7 of 14 with a pooled lift of +0.001, which
is nothing. The verdict column does not include walk-forward — it was
defined before the results were seen and asks only about splits,
holdouts and regimes — so `on_fx_efficiency` passes the letter of the
gauntlet and fails its spirit. **The honest reading is that one state
survives: a large overnight gap.**

### The surviving condition in detail

`gap_abs_pct_high_half` — keep the mornings whose gap, in percent, is
above that instrument's own discovery-median.

| split | selected | rejected | difference |
|---|---|---|---|
| discovery | -0.0321 | -0.2398 | +0.2077 |
| validation | -0.0859 | -0.2305 | +0.1446 |
| holdout | -0.0948 | -0.1948 | +0.0999 |

The lift shrinks from +0.208 in discovery to +0.145 in validation to
+0.100 in the holdout — about half survives the move out of sample,
which is what an honest effect looks like. It is positive in 16 of 18
years, its worst year is −0.075, dropping any single instrument leaves
at least +0.147, and the most influential instrument is DIA.

## 10. A pre-trade quality score

Built in three declared steps, none of them fitted.

1. Rank features by **mutual information** between their decile and the
   trade's exit class, and by **information value** against a binary
   "did this make money" target — on the discovery years only.
2. Keep only features that cleared **Benjamini-Hochberg** at three basis
   points, so a feature cannot enter by being the best of eighty.
3. Combine by **rank averaging with declared signs**: each feature
   contributes its own within-instrument percentile, flipped if its
   discovery-set association was negative. No weights are estimated,
   because an estimated weight is a fitted parameter.

Five features were admitted:

| feature | sign | mutual information (bits) |
|---|---|---|
| `gap_vs_atr` | + | 0.002184 |
| `gap_rank252` | + | 0.001687 |
| `gap_abs_pct` | + | 0.001321 |
| `on_fx_efficiency` | + | 0.000936 |
| `on_dollar_ret` | − | 0.000880 |

Four of the five are gap or overnight measures. The mutual information
is tiny in absolute terms — thousandths of a bit — which is itself the
headline: **the pre-trade state of the world carries very little
information about what this trade will do.**

### Evaluated where it was not built

| split | slice | n | gross (0 bps) | lift | at 1 bp | at 3 bps | breakeven bps |
|---|---|---|---|---|---|---|---|
| **discovery** | *all trades* | 23,690 | +0.0918 | — | +0.0159 | -0.1359 | **1.21** |
| | top 10pct | 2,369 | +0.1828 | +0.0910 | +0.1208 | -0.0031 | **2.95** |
| | top 20pct | 4,739 | +0.1769 | +0.0851 | +0.1118 | -0.0184 | **2.72** |
| | top 30pct | 7,107 | +0.1944 | +0.1026 | +0.1274 | -0.0065 | **2.90** |
| | top 50pct | 11,846 | +0.1816 | +0.0898 | +0.1115 | -0.0286 | **2.59** |
| **validation** | *all trades* | 17,540 | +0.0513 | — | -0.0181 | -0.1570 | **0.74** |
| | top 10pct | 1,755 | +0.0587 | +0.0075 | +0.0042 | -0.1049 | **1.08** |
| | top 20pct | 3,508 | +0.1006 | +0.0493 | +0.0419 | -0.0755 | **1.71** |
| | top 30pct | 5,263 | +0.1000 | +0.0487 | +0.0401 | -0.0797 | **1.67** |
| | top 50pct | 8,771 | +0.0965 | +0.0452 | +0.0334 | -0.0929 | **1.53** |
| **holdout** | *all trades* | 17,229 | +0.0284 | — | -0.0278 | -0.1401 | **0.51** |
| | top 10pct | 1,721 | +0.0603 | +0.0319 | +0.0157 | -0.0736 | **1.35** |
| | top 20pct | 3,446 | +0.0584 | +0.0301 | +0.0128 | -0.0786 | **1.28** |
| | top 30pct | 5,166 | +0.0616 | +0.0333 | +0.0140 | -0.0811 | **1.30** |
| | top 50pct | 8,616 | +0.0698 | +0.0414 | +0.0189 | -0.0829 | **1.37** |

**The score works, out of sample, and is not enough.** On the holdout it
roughly doubles gross expectancy (+0.0284 → +0.0616 for the top thirty
percent) and roughly two-and-a-half times the friction the edge absorbs
(0.51 → 1.30 basis points). The in-sample figure overstates: discovery
says 2.90 bps, the holdout says 1.30.

**Selectivity barely matters.** Top ten, twenty, thirty and fifty
percent all give nearly the same lift on every split. The signal is
coarse — essentially "large gap or not" — and cutting it finer adds
nothing. A score that cannot distinguish its top decile from its top
half is not ranking trades; it is splitting them in two.

**The score selects against 10R events.** On the holdout the baseline
target rate is 2.05% and the top-decile rate is 1.92%. The score is
buying time-exit gains, which is consistent with §6: it selects wide
stops, and wide stops put the ten-times target out of reach.

## 11. Interactions

Ten state-by-geometry pairs were declared in advance — five state axes
crossed with two geometry axes — rather than searched, because an
exhaustive two-way sweep over eighty features is three thousand pairs
and would find plenty. Each pair is cut at each instrument's own median
and must hold at least 200 trades per cell. The quantity of interest is
the interaction contrast, which is zero when the axes simply add.

| state axis | geometry axis | spread | interaction | t | reading |
|---|---|---|---|---|---|
| `mkt_rv20_rank252` | `or_width_rank252` | +0.1575 | -0.0748 | -1.11 | additive |
| `mkt_rv20_rank252` | `stop_pct` | +0.2494 | -0.0845 | -1.28 | additive |
| `atr_rank252` | `or_width_rank252` | +0.1706 | -0.0784 | -1.14 | additive |
| `atr_rank252` | `stop_pct` | +0.2552 | -0.0933 | -1.40 | additive |
| `mkt_drawdown252` | `or_width_rank252` | +0.1983 | +0.1738 | +2.61 | **interaction** |
| `mkt_drawdown252` | `stop_pct` | +0.2524 | +0.0628 | +0.93 | additive |
| `on_fx_range` | `or_width_rank252` | +0.2051 | -0.1712 | -2.60 | **interaction** |
| `on_fx_range` | `stop_pct` | +0.2688 | -0.1371 | -2.07 | **interaction** |
| `on_fx_efficiency` | `or_width_rank252` | +0.1994 | +0.1517 | +2.32 | **interaction** |
| `on_fx_efficiency` | `stop_pct` | +0.2874 | +0.0796 | +1.22 | additive |

Four of ten pairs show |t| ≥ 2 against **0.45 expected by chance**, and all
four involve the opening-range width or the stop. None reaches |t| = 3.
The reading is that concentration is **mostly additive with a suggestion
of interaction around range width** — the overnight state matters more
when the opening range is wide — but that suggestion did not go through
the family-wise machine and should not be treated as established. It is
recorded as a direction for a future milestone, not a finding.

## 12. Execution robustness

Every condition is reported on a friction ladder. Net R at cost *c* is
gross minus *c* times a burden that is a property of the trade's own
stop, so the ladder is exact rather than simulated: a trade whose stop
is twenty basis points wide pays a fifteenth of its risk unit for every
three basis points of round trip, and one whose stop is two hundred
basis points wide pays a hundred-and-fiftieth.

| condition | 0 bps | 1 bp | 3 bps | 5 bps | **breakeven** |
|---|---|---|---|---|---|
| *all trades, no condition* | +0.0609 | -0.0072 | -0.1435 | -0.2797 | **0.89 bps** |
| `gap_abs_pct_high_half` | +0.1119 | +0.0521 | -0.0676 | -0.1872 | **1.87 bps** |
| `gap_rank252_high_half` | +0.1124 | +0.0501 | -0.0746 | -0.1992 | **1.80 bps** |
| `gap_vs_atr_high_half` | +0.1237 | +0.0579 | -0.0737 | -0.2054 | **1.88 bps** |
| `on_fx_efficiency_high_half` | +0.0774 | +0.0104 | -0.1235 | -0.2575 | **1.16 bps** |
| *the half gap size rejects* | +0.0065 | -0.0705 | -0.2245 | -0.3785 | **0.08 bps** |

**The gap condition roughly doubles the friction the edge can absorb**,
from 0.89 basis points to 1.87. The half it rejects absorbs 0.08 — that
half of all mornings is, in cost terms, worthless. P810 measured a
realistic retail round trip at about **3 basis points**, and a single
penny of spread on a fifty-dollar share is 2 bps before any slippage.
**No condition in this study reaches three.**

A caution on the ladder's realism. One uniform friction in basis points
is applied to every instrument, which P811 flagged as its largest
limitation and which applies here too: SOXL's real spread is wider than
SPY's, and the ladder does not know that. The ordering between
conditions on the same population is sound; the absolute breakeven is an
optimistic reading, because a per-share cost falls hardest on exactly
the narrow-stop trades that the gross figures favour.

## 13. False discoveries: what appeared significant and was not

The brief asks for this explicitly, and the list is not short.

**1. Week of month.** The only feature of eighty to clear the
family-wise permutation maximum (t = −4.355, permutation p = 0.0005,
null maximum 3.844) — later in the month is worse. It then fails the
gauntlet: discovery +0.103, **validation −0.067**, holdout +0.008; one
regime negative; walk-forward pooled lift +0.003. The strongest
statistical finding in the study does not survive out-of-sample data.
The two features measuring the same thing, `cal_day_of_month` and
`cal_month_end_week`, fail the same way.

**2. Everything the low-volatility cluster promised.** Low trailing
volatility, a narrow previous-day range, a quiet market and a low ATR
all raise gross expectancy with t between −2.2 and −3.2. Every one of
them narrows the stop, and every one has a worse net column than its
opposite end. They are real relationships with gross R and useless
against friction.

**3. The overnight dollar move.** `on_dollar_ret` clears
Benjamini-Hochberg at both friction levels and then fails
leave-one-year-out, leave-one-instrument-out and the regime test, with a
holdout difference of −0.075. A Benjamini-Hochberg discovery is a
statement about a *set* having a low false-discovery rate, not about any
member of it.

**4. Three of my own bugs**, each of which manufactured findings larger
than anything real in the data, and each caught before any result was
read:

- **Chronological tie-breaking.** Buckets were formed by sorting on
  (value, position), so for a binary flag the zeros spread across nine
  deciles *in date order*. `regime_bear` and `cal_is_opex` showed
  z-scores past 70 — they were measuring 2008, not the flag. Ties now
  break on a hash of the trade.
- **A feature that was a clock.** `open_instruments` counts how many of
  the fifteen ETFs were trading that morning, which rises as ETFs
  launch. Because the worst losses cluster in 2008 it produced the
  largest apparent effect in the entire study. Removed.
- **A p-value for a statistic that does not exist.** A two-level flag
  has no ordering, so its Spearman is NaN; the counter that records "the
  null beat the observation" can never fire against a NaN, so every
  binary feature received p = 1/2001, the best p-value obtainable.
  **Sixteen of seventeen Spearman discoveries were that bug.** Undefined
  statistics now report None and are excluded from every correction.

The register matters because it calibrates the rest. Of the apparent
findings this study generated, most were artifacts of how the study was
built, and they were larger than the one finding that survived.

## 14. Edge Concentration Atlas v1

**1. Conditions where the edge is strongest.** A large overnight gap.
Selecting the wider half of |gap| against the instrument's own median
lifts expectancy +0.157 R over the half it rejects, holds in 16 of 18
years, survives every holdout and every regime, and is positive in 13 of
14 walk-forward years. Measured three ways — raw, percentile, against
ATR — with the same answer.

**2. Conditions where the edge is weakest.** Small-gap mornings: the
rejected half absorbs 0.08 basis points of friction against 0.89 for the
population. Late in the calendar month, on gross numbers only. High
trailing volatility, on net numbers.

**3. Where losses concentrate.** Crisis volatility. The worst decile of
trades sits at position 0.711 on the crisis flag, 0.764 on ATR
percentile, 0.753 on market realised volatility, 0.738 on trailing
intraday volatility.

**4. Where 10R events concentrate.** Narrow stops — position 0.290 on
stop width, 0.344 on range-against-ATR. A ten-times target is a smaller
price move when the range is narrow, so it is reachable within one
session. This is geometry, not edge, and it runs opposite to where the
time-exit gains live (0.625).

**5. Conditions surviving all adversarial testing.** One: **a large
overnight gap**. Three formulations of it, plus overnight path
efficiency, which passes the stated gates but has a walk-forward lift of
+0.001 and should not be counted.

**6. False discoveries.** §13 — week of month, the low-volatility
cluster, the overnight dollar move, and three bugs of my own.

**7. Is a pre-trade quality score possible?** **Yes, weakly.** Built
from discovery years alone and evaluated where it was never fitted, it
raises holdout expectancy from +0.0284 to +0.0616 R and friction
tolerance from 0.51 to 1.30 basis points. But its mutual information is
thousandths of a bit, and its top decile performs the same as its top
half — it splits trades in two rather than ranking them.

**8. Does selective participation improve things?**

| | improves? | measured on the holdout |
|---|---|---|
| expectancy | **yes** | +0.0284 → +0.0616 R, top 30% |
| payout probability (10R rate) | **no** | 2.05% → 1.92%; the score buys time exits, not targets |
| drawdown | yes, mechanically | fewer trades taken, so a smaller absolute drawdown; per-trade depth is not improved |
| risk-adjusted performance | **yes, and still negative** | friction tolerance 0.51 → 1.30 bps against a 3 bps round trip |

**9. How much improvement is realistically available through
filtering?** **Roughly a factor of two in friction tolerance, and no
more.** The population absorbs 0.89 basis points; the best single
condition absorbs 1.87; the quality score's holdout slices absorb 1.28
to 1.37. The in-sample figures (2.6–3.0 bps) overstate by about 2.2×.
To deploy at a realistic 3 basis points the edge would need to roughly
triple again, and nothing in eighty pre-trade features offers that.

**10. Recommendation.**

> **B — trade only high-quality signals — is the correct answer to the
> question as posed, and it does not make the strategy deployable.**

Not **A**: the filter is real and the rejected half is worthless, so
trading all signals wastes the edge that exists. Not **C**: no *market
state* survived on its own — the survivor is a property of the morning,
not a regime, and the regime variables produced nothing that held up.
Not **D**: robust concentration does exist and it cleared every test the
brief set.

But **B with the friction attached**: after selection the edge still
does not clear a realistic round trip, so the operational answer to
"should this be traded" remains no, on the same ground P810 established
and P811 confirmed. What P812 adds is that the ground has now been
searched properly — eighty pre-trade variables, a pre-registered split,
a family-wise permutation, five holdout designs and a friction ladder —
and the best available improvement is a doubling that leaves the edge a
third of the way to viable.

## 15. What would change this answer

**A cheaper round trip.** Every conclusion here is a race between an
edge of about 0.06 R per trade and a cost of about 3 basis points. At 1
basis point the filtered edge is positive on every split. Institutional
execution, or an instrument whose stop is structurally wide, changes the
answer without changing the strategy — which is exactly what P811 found
with the leveraged ETFs.

**A volatility index.** The brief's market-state block asked for VIX
level, percentile, trend and the realised/implied ratio, and this vendor
serves none of it. Realised volatility is a weak substitute because it
carries no risk premium and looks only backwards.

**Instrument-level overnight data.** The overnight block is measured in
two currency pairs because the US equity tape starts at 09:30 and the
vendor's index CFDs carry only their own cash session before 2025. Since
the one surviving finding *is* an overnight-information finding,
measuring the overnight session in the instrument itself rather than in
a market-wide proxy is the most direct way to sharpen it.

---

## Artefacts

| file | contents |
|---|---|
| `docs/evidence/p812/atlas.json` | every phase's full output: ladders, concentration, information, interactions, multiplicity, the gauntlet and the score |
| `apps/core/scripts/research/p812/panel.py` | the session panel, split at the moment of entry |
| `apps/core/scripts/research/p812/features.py` | eighty causal pre-trade features and the pre-registered split |
| `apps/core/scripts/research/p812/crossasset.py` | the overnight window, from hourly EUR/USD and USD/JPY |
| `apps/core/scripts/research/p812/gates.py` | the three leakage gates |
| `apps/core/scripts/research/p812/partition.py` | decile and categorical decomposition |
| `apps/core/scripts/research/p812/concentration.py` | cohort positions and the payout channels |
| `apps/core/scripts/research/p812/nulls.py` | the circular block-shift null, Bonferroni and Benjamini-Hochberg |
| `apps/core/scripts/research/p812/holdout.py` | splits, leave-one-out, regimes and walk-forward |
| `apps/core/scripts/research/p812/score.py` | mutual information, information value and the rank-average score |
| `apps/core/scripts/research/p812/interactions.py` | the ten declared state x geometry pairs |
| `apps/core/scripts/research/p812/run.py` | the driver, in the brief's phase order |

Seeds are fixed: 812 2026 for the gates, 812 0001 for the permutation.
Re-running `run.py` on the same cache reproduces `atlas.json` exactly.
