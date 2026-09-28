# P814 — Edge concentration, trade quality and deployment intelligence

**Object of study.** The published five-minute opening-range breakout of
Zarattini and Aziz (2023), reconstructed verbatim in P804 and unchanged
since: buy if the 09:30–09:35 bar closes up, sell short if it closes
down, enter at the open of 09:35, stop at the opening bar's opposite
extreme, target ten times the entry-to-stop distance, liquidate at the
close. Fifteen US equity ETFs, 2008–2026, **58,459 trades**.

**What is different about P814.** Every milestone from P810 to P813 was
forbidden to change the rule and forbidden to measure its own costs.
P814 lifts both constraints, and they turn out to be the two that
mattered. The exit is now a variable with forty-nine candidates; the
cost is now a measurement rather than an assumption.

**The one-line answer.** The exit can be improved and the improvement is
real in sign, too small to survive its own multiplicity correction, and
irrelevant to the verdict: the best exit found raises the breakeven cost
from 0.55 cents per share to 0.75, and a realistic all-in cost is 2.1.
Trade quality cannot be measured before entry by anything this study
could build. Trade quality *can* be measured thirty minutes after entry,
extremely well, and that information has no use, because acting on it
loses money. **Recommendation: D — Reject**, with one narrow exception
recorded in §13.

---

## 0. The engine, and why it can be trusted

An exit rule cannot be evaluated from a trade's outcome; it needs the
trade's path. The tape was therefore walked once and each trade stored
as three sequences in risk units — best, worst and closing R for every
five-minute bar from entry to the session close — signed by direction so
that a long and a short read identically.

| check | result |
|---|---|
| trades reconstructed | 58,459 |
| bar records stored | 4.1 million |
| replaying the published rule over the stored paths | **0 mismatches in 58,459** |
| tie convention | P804's: the stop wins a bar containing both levels |

The verification is the load-bearing part. Replaying the published 10R
target, the 1R stop and the close exit over the stored paths must return
P804's own answer for every trade, or the paths do not describe the
trades and every exit conclusion built on them is unfounded. It does,
exactly.

Two things went wrong on the way there and are recorded because they
would have been invisible in the results:

* **Single-precision storage produced 11,816 false mismatches** in the
  ninth significant digit (8.442307472 against 8.442307692), with exit
  reasons agreeing in every case. `array('f')` halves the memory and
  destroys the exactness guarantee; storage is `array('d')`.
* **`slots=True` on the path record** silently blocked the split
  assignment that joins P814's paths to P812's population. It raised
  rather than corrupting, which is the good failure.

---

## 1. Exit atlas — the assumption that had never been tested

Forty-nine structures: eight target multiples, no target, ten time cuts,
six breakeven variants, eight trailing rules, six chandeliers, eight
partials, two scale-outs. Nothing is fitted. The target grid is a grid,
not a search, and every rung is reported including the bad ones.

Ranked by breakeven cost in cents per share, which is the only ranking
that matters when cost decides the outcome:

| exit structure | gross R | net @2.1¢ | breakeven ¢ | win % | t |
|---|---|---|---|---|---|
| trail 1R | +0.0831 | −0.1509 | **0.75** | 39.4% | +9.46 |
| trail 1.5R | +0.0790 | −0.1550 | 0.61 | 36.1% | +6.81 |
| breakeven after 1R, no target | +0.0707 | −0.1632 | 0.60 | 14.5% | +4.58 |
| trail 2R | +0.0726 | −0.1614 | 0.58 | 32.7% | +5.61 |
| no target (stop and close only) | +0.0709 | −0.1631 | 0.55 | 23.0% | +3.60 |
| target 8R | +0.0595 | −0.1744 | 0.47 | 23.6% | +3.69 |
| **target 10R (published)** | +0.0609 | −0.1730 | **0.55** | 23.3% | +3.26 |
| target 3R | +0.0361 | −0.1979 | 0.17 | 29.4% | +1.78 |
| target 2R | +0.0193 | −0.2147 | 0.03 | 35.3% | +0.36 |
| target 1R | −0.0175 | −0.2515 | −0.33 | 49.1% | −5.73 |

**Every structure is a loss at 2.1 cents.** The best is −0.15 R per
trade; the worst is −0.25. The exit question is a question about which
losing variant loses least.

### 1.1 The chandelier family was inoperative, and that is a finding

At the conventional two to four ATR multiples the chandelier never
binds. The daily ATR on this universe is a median **7.5 times the ORB
stop width**, so a trail two ATRs below the high-water mark sits further
away than the whole day's range, and the rule silently degenerates into
"no target" — a different structure wearing a chandelier's name. The
first run of this study reported three identical chandelier rows and I
read them as a coincidence rather than a collapse. Tight multiples
(0.25×, 0.5×, 1×) were added so the family says something; the
conventional ones are kept so the degeneracy is on the record.

### 1.2 Paying for the selection

A winner is guaranteed. Forty-nine candidates measured on one sample
produce a best one whose measured advantage is its true advantage plus
whatever noise favoured it. Four payments, in ascending order of how
much they hurt:

**Paired differences.** Each candidate is scored against the published
10R target on the same trades, so the strategy's own enormous variance
cancels. `trail 1R` gains **+0.0221 R per trade, t = +2.64**. It is
better on 56.2% of trades, worse on 19.2%, identical on 24.6%.

**Family-wise null.** The maximum studentised paired difference against
a month-block sign flip, the same sign pattern applied to all 45
candidates so their mutual correlation survives into the null:

| | |
|---|---|
| observed max t | +2.643 (`trail 1R`) |
| null max t, median | +1.859 |
| null max t, p95 | **+4.150** |
| **family-wise p** | **0.263** |

**It does not clear.** The observed maximum is well inside what 45
correlated candidates produce from noise alone. A month-block bootstrap
agrees: the 95% interval on `trail 1R`'s advantage is
**[−0.0027, +0.0477]**, straddling zero, with 95.9% of resamples above
it.

**The pre-registered split.** Discovery (2008–2016) was allowed to
choose unaided. It picked **`trail 1.5R`, not `trail 1R`** — the
selection is not even stable across the sample it was made on. Its
advantage over the published rule was +0.0199 on discovery, +0.0207 on
validation, **+0.0126 on holdout**: positive throughout, decaying, and
against a base of −0.1029 R on holdout.

**Walk-forward.** The exit re-chosen every year from the past alone and
applied to the year that followed, 2010–2026:

| | |
|---|---|
| years traded | 17 |
| years the choice beat the baseline | **11** |
| pooled chosen | −0.1593 |
| pooled baseline | −0.1726 |
| **pooled lift** | **+0.0133** |
| distinct picks | 3 (`trail 1R` ×13, `trail 1.5R` ×3, `time cut 120m` ×1) |

Six years were worse, one by −0.0592. The lift is about 60% of the
in-sample estimate, which is what winner's curse looks like when the
underlying effect is real but small.

**Destruction.** The paired advantage of `trail 1R` survives every
leave-one-out: dropping the worst year leaves +0.0175, dropping the
worst instrument +0.0179, both time halves and both instrument halves
positive, 12 of 18 individual years positive.

**Verdict on exits.** The sign is robust and the magnitude is not
distinguishable from selection noise. A trailing stop is *probably* a
little better than a 10R target. It is not enough better to matter, and
reporting the raw 63% improvement in breakeven cents without the
correction would have been the single most misleading number this
programme could have produced.

### 1.3 What the exit table says about the strategy's shape

Reading the losers is more informative than reading the winner.

* **Low targets are actively destructive.** 1R loses 0.0785 R against
  10R (t = −8.94) despite a 49.1% win rate. Every partial and every
  scale-out loses, the worst by 0.10 R. Booking profit early on a
  positively-skewed payoff destroys the only thing that pays.
* **Every time cut loses**, monotonically in how early it cuts: 15
  minutes costs 0.036 R, 120 minutes costs 0.013.
* Both facts are the same fact, and it is the one P812 measured
  directly: the close exit, not the target, carries the expectancy. Any
  rule that shortens the holding period or caps the upside is taxing
  the part that works.

---

## 2. Survival atlas — a trade tells you what it is, very early

Expectancy of the published rule conditional on the trade still being
alive:

| checkpoint | share alive | already stopped | gross R | t | net @2.1¢ |
|---|---|---|---|---|---|
| entry | 100% | 0% | +0.0609 | +6.20 | −0.1730 |
| 15 min | 59.9% | 39.9% | +0.7321 | +48.80 | +0.5402 |
| 30 min | 48.5% | 51.0% | +1.0929 | +62.93 | +0.9069 |
| 60 min | 39.6% | 59.6% | +1.4499 | +75.30 | +1.2703 |
| 90 min | 35.1% | 63.8% | +1.6708 | +83.08 | +1.4945 |
| 120 min | 32.3% | 66.3% | +1.8281 | +89.04 | +1.6540 |

**Forty per cent of all trades are dead within fifteen minutes**, and
what remains is a different object: +0.73 R against +0.06 for the
population, positive even after cost.

The mark at a checkpoint is more informative than mere survival, and it
is monotone with no mean reversion anywhere:

| mark at 30 min | n | share of live | final R | t | ends at target | ends at stop |
|---|---|---|---|---|---|---|
| −1 to −0.5 | 1,640 | 5.8% | −0.6478 | −24.60 | 0.2% | 84.7% |
| −0.5 to 0 | 4,541 | 16.0% | −0.2081 | −9.21 | 0.3% | 67.2% |
| 0 to +0.5 | 5,645 | 19.9% | +0.2746 | +11.10 | 0.6% | 52.4% |
| +0.5 to +1 | 4,990 | 17.6% | +0.7298 | +23.26 | 1.1% | 45.4% |
| +1 to +2 | 6,299 | 22.2% | +1.5276 | +42.89 | 3.3% | 38.8% |
| ≥ +2 | 5,264 | 18.6% | +3.4588 | +61.23 | 18.1% | 31.8% |

The final outcome is roughly **1.5 times the current mark**, across two
orders of magnitude of mark. A trade at +2R after half an hour is not
"extended"; it is the best trade on the book.

### 2.1 And none of it can be used

The obvious inference — cut the laggards — is wrong, and the reason is
that the mark is already an *unbiased* estimate of the final outcome.
Closing every live trade below a threshold at a checkpoint, at a price
that existed, paying one extra round trip:

| checkpoint | cut below | share cut | if held | if cut | population gain |
|---|---|---|---|---|---|
| 30 min | −0.5R | 2.8% | −0.7909 | −0.8133 | **−0.00063** |
| 30 min | 0.0R | 10.6% | −0.4744 | −0.5027 | **−0.00299** |
| 30 min | +0.5R | 20.2% | −0.1935 | −0.2243 | **−0.00624** |
| 60 min | −0.5R | 1.6% | −0.8412 | −0.8041 | +0.00061 |
| 60 min | 0.0R | 6.5% | −0.4805 | −0.4914 | −0.00071 |
| 90 min | 0.0R | 4.8% | −0.4776 | −0.4808 | −0.00016 |

Nine thresholds; eight lose money, one gains 0.0006 R. This is a clean
negative answer to the brief's question — *can a trade be upgraded or
abandoned after entry?* — and a surprisingly strong one. The in-trade
mark is enormously informative about the outcome and carries **no
actionable information whatsoever**, because the price already contains
it. That is what an efficient intraday tape looks like from the inside.

---

## 3. Friction atlas — the measurement, not the assumption

P813 concluded that cost decides the outcome, and every milestone before
this one assumed a number. Four things are measurable from bars, and the
rest is named rather than invented.

### 3.1 The burden is the whole story

Net R at cost c is `gross − c × burden` exactly, with no interaction,
where `burden = 0.01 / stop_width`. A trade's entire cost sensitivity is
fixed at entry by its stop width and nothing else.

| | p5 | p10 | p25 | **p50** | p75 | p90 | p95 | p99 |
|---|---|---|---|---|---|---|---|---|
| stop width, cents | 3.0 | 4.0 | 7.4 | **14.0** | 30.0 | 67.0 | 103 | 199 |
| R lost per cent of cost | 0.0097 | 0.0149 | 0.0333 | **0.0714** | 0.135 | 0.250 | 0.333 | 0.667 |

The median trade loses 0.071 R per cent of round-trip cost; the mean
loses 0.111, because the mean is dragged by a tail of hair-thin stops.
**14.5% of all trades have a stop narrower than five cents** and 35.5%
narrower than ten. Those trades are not tradeable at any realistic
spread, and they are a third of the population.

### 3.2 What P804's flagged assumption was worth

P804 fills a stop that gaps through at the stop price, and flagged that
choice as one made deliberately *for* the strategy. Now it has a price.

| | |
|---|---|
| trades stopped out | 43,626 (74.6%) |
| stops where the bar opened beyond the stop | **133 (0.3%)** |
| median extra loss when it happens | 0.089 R / 1.0¢ |
| p95 / p99 extra loss | 1.00 R / 7.49 R |
| expectancy as published | +0.0609 |
| expectancy with honest fills | +0.0595 |
| **cost of the assumption** | **−0.0015 R, worth 0.013¢ of round trip** |

The assumption that flattered the strategy most is worth about a
seventieth of a cent per share. It was worth flagging and it was not
worth worrying about.

**Re-checked at one-minute resolution.** A five-minute bar opening
beyond the stop might be a bar-boundary artefact. P809 had fetched a
full one-minute QQQ tape for exactly this kind of question, and it was
useless here for the best possible reason: **QQQ never gapped through
its stop in 3,306 stop-outs.** The gaps live in the thin end of the
tape — 74 of 133 are HYG. One-minute bars were therefore fetched for all
133 gap days, whatever the instrument, and every one of them was
re-walked minute by minute from 09:35 Eastern:

| | |
|---|---|
| gap days checked at one minute | 133 of 133 |
| still a real gap | **133** |
| bar-boundary artefacts | **0** |
| mean depth, five-minute estimate | 5.32¢ |
| mean depth, one-minute measurement | 5.32¢ |

The proxy was exact. This is the only place in four milestones where a
convenience assumption survived being measured without changing at all.

### 3.3 Breakeven, in both units, because they are not interchangeable

| instrument | n | expectancy | breakeven ¢ | breakeven bps | median stop ¢ |
|---|---|---|---|---|---|
| SOXL | 2,285 | +0.2023 | **2.51** | 21.68 | 26.5 |
| IWM | 4,344 | +0.0953 | **2.15** | 1.80 | 31.0 |
| SMH | 3,252 | +0.1311 | 1.76 | 3.76 | 28.0 |
| QQQ | 4,321 | +0.0989 | 1.70 | 1.53 | 27.0 |
| GLD | 4,296 | +0.0744 | 0.87 | 0.62 | 16.0 |
| TLT | 4,234 | +0.0970 | 0.78 | 0.69 | 10.1 |
| TQQQ | 2,660 | +0.1334 | 0.62 | 7.55 | 10.7 |
| HYG | 3,628 | +0.0811 | 0.57 | 0.72 | 10.0 |
| EEM | 4,193 | +0.0829 | 0.51 | 1.20 | 7.5 |
| GDX | 4,173 | +0.0352 | 0.40 | 1.34 | 16.0 |
| XLE | 4,324 | +0.0209 | 0.21 | 0.60 | 13.0 |
| DIA | 4,337 | +0.0089 | 0.18 | 0.10 | 30.0 |
| SLV | 3,901 | −0.0051 | −0.02 | −0.10 | 5.0 |
| SPY | 4,357 | −0.0065 | −0.15 | −0.06 | 30.0 |
| XLF | 4,154 | −0.0293 | −0.16 | −0.66 | 7.0 |
| **pooled** | **58,459** | **+0.0609** | **0.55** | **0.89** | **14.0** |

The two columns disagree by a factor of 200 between DIA (0.10 bps) and
SOXL (21.68 bps) — the same cent is a fifth of a basis point on a
$400 ETF and five on a $21 one. Ranking by one unit and deploying
against the other is how a real account discovers the difference.

**Two instruments clear 2.1 cents on the published rule** — IWM at 2.15
and SOXL at 2.51 — and both by less than half a cent. With `trail 1R`,
QQQ joins them at 2.21. Three of fifteen, at the margin, in sample.

### 3.4 What bars cannot answer

These are named rather than approximated, because a guessed cost is
worse than a missing one — it manufactures a null result that looks like
evidence.

| quantity | why bars cannot | what would settle it | how much it matters |
|---|---|---|---|
| quoted spread at 09:35:00 | tape is trade-derived OHLC, no quotes at any resolution | level-1 NBBO history, one-second, opening minutes | **decisive** — half the spread is paid twice; a one-cent spread on a median 14¢ stop is 0.07 R, more than the entire measured edge |
| queue position of a resting stop | fill at the level depends on depth there, which bars do not record | level-2 depth, or a real fill log | bounded below by §3.2's gap audit |
| market impact at the sizing rule's size | impact depends on share of contemporaneous volume; intended size is an account choice, not a market observable | minute volume plus intended share count | negligible in QQQ at $100k; material in SOXL or GDX |
| short borrow and locate | about half of all trades are short; borrow is bilateral and no price tape carries it | broker borrow-rate history | one day's borrow; small for these ETFs, not zero for GDX and SLV |

The first row is the whole study's largest unknown and is restated in
§14.

---

## 4. State atlas — the descriptions P812 did not have

P812 built eighty causal features and found almost nothing. The honest
reading is either that state does not matter or that the eighty were the
wrong eighty. P814 adds **56 new features** in the four families the
brief names, all obeying P812's rule that only days up to i−1 plus day
i's opening range may be read.

**Leakage gate: 400 probes rebuilt from a history truncated at the
trade; 400 of 400 identical.**

### 4.1 Calendar events, derivable and not

Derived: first Friday of the month (the employment report, *usually* —
it slips for holidays and reference-period reasons, so the flag is an
approximation with a known error rate and is labelled one), the week
around it, third Friday of March/June/September/December (triple
witching — exact, by contract specification), witching week, turn of
month, first session of month, the Santa window, summer.

**Not derivable, and not approximated:** FOMC decisions and minutes,
CPI, PPI, retail sales, GDP, PCE, and the weight-weighted earnings
density of each ETF's holdings. These are published schedules with no
closed form; they move; the tape does not carry them. Each would need
its own source (the Fed's calendar, the BLS and BEA release calendars,
historical ETF constituent weights plus an earnings calendar). A wrong
event date is worse than no event date.

---

### 4.2 What the new features found

Two of the four new families replicate weakly, and neither survives
being ranked.

**Previous-day structure.** On discovery the ordering is clean and
plausible — an inside day precedes the best ORB (+0.2605, t = +5.02),
an expansion day the worst (−0.2557, t = −1.99). On holdout the
ordering falls apart: `ordinary` is best (+0.1699), `inside_day` drops
to third (+0.0881, t = +1.55), and `gap_down_day` flips from +0.1017 to
**−0.0903**. Eleven categories, and the rank correlation between the
two samples is not worth computing.

**Volatility state.** This one half-replicates. The *level* holds —
quiet beats loud in both samples — but the *direction* does not:
discovery's best is `quiet_and_expanding` (+0.1364) and holdout's is
`quiet_and_contracting` (+0.0750), with `loud_and_expanding` going from
+0.0845 to −0.0290.

| vol state | discovery | holdout |
|---|---|---|
| quiet and expanding | +0.1364 (t +4.29) | +0.0462 (t +1.28) |
| quiet and contracting | +0.0790 (t +2.73) | +0.0750 (t +2.18) |
| loud and expanding | +0.0845 (t +2.28) | −0.0290 (t −0.84) |
| loud and contracting | +0.0626 (t +1.84) | +0.0174 (t +0.53) |

The one statement that survives both samples is **quiet beats loud**,
which P812 already had as `rv20` and `atr_rank252`. The split into four
states added nothing the two-state version did not have.

**Extended trend and derivable calendar contributed nothing.** No
weekly, monthly or quarterly alignment feature, no moving-average stack
count, and neither NFP-week nor witching-week reached the top of the
screen on any of the three statistics.

### 4.3 A duplicate I introduced

`realised_vol20_annualised`, added by this milestone, correlates
**r = +1.000** with P812's `rv20`. They are the same quantity computed
twice, and both appear in the screen's top twelve. `or_entry_vs_mid`
and `or_entry_vs_vwap` are at r = +0.996, `stop_pct` and `or_width_pct`
at +0.905. Thirteen of the top twelve's sixty-six pairs exceed
|r| = 0.5.

This matters beyond tidiness: an additive score that sums bin tables
over both members of a duplicate pair silently doubles that variable's
weight. The scorer in §6 therefore drops any feature correlating above
0.9 with one already accepted.

---

## 5. Elite and catastrophic trades — and why the screen's yield is an illusion

Outcome classes: **elite** is a final R at or above +3 (10.2% of
trades), **stopped** is the −1R atom (74.6%), **middling** is the rest.
Two information statistics per feature — credit-scoring information
value and mutual information in bits — each measured against a
month-block shuffle of the outcome, because both are positive for every
feature on any finite sample and a raw ranking of them ranks noise.

**Fifty-seven of 122 features beat the MI null at p ≤ 0.05, against six
expected by chance.** That looks like a rich field. It is not, for two
reasons that have to be stated together.

**First, the top of the list is one variable.** The eight highest-MI
features are `or_width_vs_atr`, `or_entry_vs_mid`, `stop_pct`,
`or_entry_vs_vwap`, `or_close_position`, `or_body_ratio`,
`or_width_rank252`, `or_width_pct` — every one of them a description of
the opening five-minute bar's geometry, which is to say a description
of the stop width.

**Second, the statistic is partly tautological.** `stop_pct` *is* the
distance to the stop. Mutual information between the distance to a
barrier and whether that barrier was touched is a fact about geometry,
not about edge. A wide stop is harder to hit; the MI is real and it is
not news.

The profile tables say the same thing in plainer language. What a
stopped-out trade looks like at entry, by standardised difference:

| feature | stopped | rest | d | t |
|---|---|---|---|---|
| or_body_ratio | +0.4648 | +0.5522 | **−0.344** | −22.36 |
| or_width_vs_atr | +0.1826 | +0.2325 | **−0.315** | −22.28 |
| or_width_rank252 | +0.4575 | +0.5490 | −0.315 | −20.48 |
| stop_pct | +0.2360 | +0.3224 | −0.310 | −18.98 |
| or_width_pct | +0.3194 | +0.3926 | −0.210 | −13.84 |
| or_volume_ratio | +1.1687 | +1.2665 | −0.106 | −6.38 |

Trades that stop out had a narrower, weaker-bodied opening range. Five
of the six largest effects are the same measurement.

And what an elite trade looks like is a much fainter picture — the
largest standardised difference is **−0.119**, against −0.344 for the
stopped class:

| feature | elite | rest | d | t |
|---|---|---|---|---|
| or_width_vs_atr | +0.1776 | +0.1965 | −0.119 | −8.96 |
| gap_rank252 | +0.5126 | +0.4846 | +0.097 | +4.61 |
| timeframes_up | +1.6751 | +1.7612 | −0.081 | −3.85 |
| prev_inside_day | +0.1330 | +0.1093 | +0.075 | +3.36 |
| gap_abs_pct | +0.7020 | +0.6383 | +0.073 | +3.37 |
| mkt_gap_pct | +0.0611 | +0.0167 | +0.068 | +3.19 |

**The asymmetry is the finding.** The losers are describable; the
winners are nearly not. That is the signature of a strategy whose
downside is set by a mechanical barrier and whose upside is set by
whether a trend happened to occur — and nothing observable at 09:35
says much about the second.

### 5.1 The ceilings

| if a perfect classifier could... | expectancy | share of trades kept |
|---|---|---|
| baseline, take everything | +0.0609 | 100% |
| avoid every stop-out | **+3.1814** | 25.4% |
| take only elite trades | +6.1658 | 10.2% |
| take only the top decile | +6.2182 | 10.0% |

These are not achievable and are not meant to be. They exist so that
§6's numbers have a denominator: a filter recovering 2% of an available
gap is a different object from one recovering 60%, and without the
ceiling neither figure means anything.

---

## 6. The quality score — can a trade be graded before entry?

The construction is deliberately the dullest that could work: score =
sum of shrunk bin means over the twelve surviving features, bin edges
and bin means frozen on discovery, each bin shrunk toward the discovery
grand mean by its own sample size. A dull model cannot overfit in ways
that are hard to see, and if additive bin means carry nothing out of
sample, a gradient-boosted ensemble on the same features will not find
signal — it will find a better way to memorise discovery.

| decile | discovery E | validation E | **holdout E** | holdout stop rate |
|---|---|---|---|---|
| 1 (worst) | −0.2755 | −0.0817 | −0.0312 | 0.790 |
| 2 | −0.0878 | +0.0642 | −0.0276 | 0.773 |
| 3 | −0.0299 | +0.0237 | −0.0332 | 0.761 |
| 4 | +0.0897 | +0.0410 | +0.0064 | 0.740 |
| 5 | +0.0493 | +0.0396 | +0.1020 | 0.720 |
| 6 | +0.1325 | +0.0521 | +0.1130 | 0.715 |
| 7 | +0.1922 | −0.0228 | +0.0640 | 0.707 |
| 8 | +0.1961 | +0.2412 | +0.0348 | 0.707 |
| 9 | +0.2267 | +0.0948 | +0.0338 | 0.711 |
| 10 (best) | **+0.4246** | +0.0607 | **+0.0216** | 0.686 |

On discovery the score is close to perfectly monotone and spans 0.70 R
from bottom to top. On holdout it spans 0.05 R, is not monotone, and
**the top decile is not the best decile** — the fifth and sixth are.

The one thing that *does* survive is the stop rate: 0.790 down to 0.686,
monotone on holdout. The score genuinely predicts whether a trade will
be stopped out. **Predicting the stop rate turns out not to predict
profit**, because the same wide stop that avoids being hit also earns
fewer R per unit of price movement. The two effects very nearly cancel,
and what is left is inside the noise.

### 6.1 What the filter is actually worth

| sample | take | baseline | selected | lift | share of the oracle gap |
|---|---|---|---|---|---|
| discovery | top 10% | +0.0918 | +0.4246 | +0.3328 | 5.1% |
| discovery | top 50% | +0.0918 | +0.2344 | +0.1426 | **13.1%** |
| validation | top 10% | +0.0513 | +0.0607 | +0.0094 | 0.2% |
| validation | top 50% | +0.0513 | +0.0852 | +0.0339 | 3.2% |
| **holdout** | **top 10%** | +0.0284 | +0.0201 | **−0.0083** | **−0.1%** |
| **holdout** | top 25% | +0.0284 | +0.0392 | +0.0108 | 0.4% |
| **holdout** | top 50% | +0.0284 | +0.0540 | +0.0256 | 2.5% |

Discovery recovers 13% of what was available. Holdout recovers 2.5%,
and the most selective cut — the top decile, the one that would matter
most for a funded account — is **actively worse than taking everything**.

### 6.2 Walk-forward, refitting every year

The score re-estimated each year from every trade that had already
happened, then applied to the year that followed, taking the top half:

| | gross | net @2.1¢ |
|---|---|---|
| years traded | 16 | 16 |
| years the filter helped | 11 | 13 |
| pooled selected | +0.0871 | **−0.1207** |
| pooled baseline | +0.0632 | −0.1676 |
| **lift** | **+0.0239** | **+0.0469** |

This is the strongest pro-filter number in the milestone, and it is
worth about **0.42 cents per share of extra cost tolerance** (0.0469 R
divided by the mean burden of 0.111 R per cent). It survives every
leave-one-out — worst year to drop leaves +0.063, worst instrument
(QQQ) leaves +0.067, both halves positive, 16 of 18 individual years
positive.

And the selected half still loses 0.12 R per trade.

The gap between this (+0.047 net) and the fixed-split holdout (+0.021
net on the top half) is annual refitting. Refitting helps. It does not
help enough, and it cannot be claimed as a discovery: a filter that
must be re-estimated every year to hold up is describing drift, not
structure.

---

## 7. Gap intelligence, re-asked with the exit unfrozen

P813 established that gap size selects a better population without
making it a profitable one. With the exit now a free variable, it is
worth asking whether the two together clear what neither clears alone.
Gap quartiles frozen on discovery (edges at 0.169%, 0.405%, 0.831%
absolute gap):

| exit | gap q1 | q2 | q3 | q4 | holdout q4 |
|---|---|---|---|---|---|
| target 10R (published) | −0.22¢ | 0.29¢ | 0.95¢ | 1.04¢ | 1.17¢ |
| trail 1R | 0.45¢ | 0.74¢ | 1.01¢ | 0.77¢ | 1.13¢ |
| trail 1.5R | 0.26¢ | 0.65¢ | 1.01¢ | 0.87¢ | 1.24¢ |
| no target | −0.01¢ | 0.46¢ | 1.02¢ | 0.99¢ | 0.92¢ |
| breakeven after 1R, no target | 0.09¢ | 0.38¢ | 1.03¢ | 0.96¢ | 1.21¢ |

The gap effect is the strongest single pattern in the study: breakeven
roughly **quintuples** from the narrowest gap quartile to the widest,
and unlike almost everything else here it **replicates on holdout**
(0.92¢ to 1.24¢ in the top quartile). It is also the one thing P813
found and P814 confirms without amendment.

It is still not enough. The best gap-selected, exit-optimised cell
tolerates about 1.2 cents. The cost is 2.1.

---

## 8. Instrument atlas

| rank | symbol | n | expectancy | t | breakeven ¢ | breakeven bps | max DD (R) | longest losing streak | score |
|---|---|---|---|---|---|---|---|---|---|
| 1 | SOXL | 2,285 | +0.2023 | +4.21 | 2.51 | 21.68 | −47.0 | 16 | 0.967 |
| 2 | SMH | 3,252 | +0.1311 | +3.38 | 1.76 | 3.76 | −50.7 | 24 | 0.866 |
| 3 | TQQQ | 2,660 | +0.1334 | +2.89 | 0.62 | 7.55 | −51.0 | 19 | 0.771 |
| 4 | QQQ | 4,321 | +0.0989 | +2.66 | 1.70 | 1.53 | −95.9 | 36 | 0.711 |
| 5 | IWM | 4,344 | +0.0953 | +2.59 | 2.15 | 1.80 | −119.8 | 32 | 0.619 |
| 6 | EEM | 4,193 | +0.0829 | +2.26 | 0.51 | 1.20 | −89.0 | 25 | 0.574 |
| 7 | HYG | 3,628 | +0.0811 | +2.25 | 0.57 | 0.72 | −75.0 | 17 | 0.556 |
| 8 | GLD | 4,296 | +0.0744 | +1.80 | 0.87 | 0.62 | −110.0 | 37 | 0.506 |
| 9 | TLT | 4,234 | +0.0970 | +2.25 | 0.78 | 0.69 | −166.3 | 44 | 0.452 |
| 10 | XLE | 4,324 | +0.0209 | +0.68 | 0.21 | 0.60 | −90.7 | 24 | 0.362 |
| 11 | GDX | 4,173 | +0.0352 | +1.05 | 0.40 | 1.34 | −132.8 | 24 | 0.349 |
| 12 | DIA | 4,337 | +0.0089 | +0.25 | 0.18 | 0.10 | −113.3 | 28 | 0.272 |
| 13 | SLV | 3,901 | −0.0051 | −0.13 | −0.02 | −0.10 | −203.4 | 35 | 0.147 |
| 14 | SPY | 4,357 | −0.0065 | −0.17 | −0.15 | −0.06 | −147.5 | 38 | 0.124 |
| 15 | XLF | 4,154 | −0.0293 | −0.93 | −0.16 | −0.66 | −235.9 | 27 | 0.033 |

The score is the geometric mean of four **percentile ranks** within the
universe — expectancy, t, breakeven in cents, and shallowness of
drawdown. An earlier version took the geometric mean of shifted raw
values and was wrong: max drawdown reaches −236 R here, so any offset
large enough to keep XLF positive makes the component nearly constant
for everything else, and any offset small enough to discriminate sends
XLF negative and collapses the whole product to zero. That bug had
IWM scoring 0.057 against SOXL's 3.898 on the strength of the drawdown
term alone.

Notice **SPY**, the instrument the published paper's result is most
often generalised to, ranks fourteenth of fifteen and has a negative
breakeven — there is no cost at which it is profitable.

### 8.1 Does the ranking predict?

The only test of a ranking that matters is whether one year's order
survives into the next. Spearman between consecutive years'
per-instrument expectancy, against a null that shuffles the instrument
labels within each year:

| | |
|---|---|
| year pairs | 17 |
| mean Spearman | **+0.1818** |
| null mean | −0.0037 |
| null p95 | +0.1099 |
| **p** | **0.0025** |

**It persists.** This is a genuine positive result and one of only two
in the milestone. It is also modest: +0.18 means roughly that the
ranking is right about the direction of a pairwise comparison 59% of
the time. Useful for deciding which four instruments to trade; useless
for deciding whether to trade at all.

### 8.2 Tail dependence — fifteen instruments are not fifteen bets

The obvious measure does not work here, and finding out why was
instructive. The bottom-decile cut lands **inside the −1R atom**: three
quarters of all outcomes are exactly −1, so any decile threshold selects
all of them and the "bottom decile" comes out at 67% of days. The first
version of this statistic measured nothing at all.

The atom is therefore the event, which is also the operationally honest
one — a drawdown limit cares whether the instruments stop out on the
same mornings:

| | |
|---|---|
| pairs measured | 105 |
| mean stop-coincidence lift | 1.049 |
| median | 1.028 |
| worst pair | SMH given SOXL: 0.926 against a base rate of 0.671, lift 1.381 |
| soft-tail lift (bottom decile among **non-stopped** trades) | **2.946** |
| share of the book losing, median day | 80% |
| days on which every instrument loses | **14.0%** |

The lift looks close to independent until you notice its ceiling: with a
67% base rate the maximum possible lift is 1.49, and SMH-given-SOXL at
1.381 is **78% of the way to the maximum**. Meanwhile the continuous
tail — the large losses among trades that did *not* simply stop — has a
lift of 2.9.

Fifteen instruments running one rule on one calendar diversify far less
than their count suggests, and 14% of days are total losses across the
whole book. That is the number a drawdown limit actually sees.

---

## 9. Deployment atlas — the funded account

Every start date (428 of them, 130-day windows, stepped by 10), every
firm from P800's verified specification set, four risk fractions. One
trade per day, chosen alphabetically among that day's symbols — a bad
rule, but one fixed in advance, which is the only property that matters.

**Published rule, net of 2.1¢:**

| firm | 0.25% | 0.50% | 0.75% | 1.00% |
|---|---|---|---|---|
| FTMO (10% target, 10% DD, 5% daily) | 6.1% | 26.6% | 33.6% | 35.5% |
| Topstep (6% target, 3% DD) | 12.1% | 15.9% | 18.7% | 18.2% |
| Apex | 14.7% | 20.1% | 25.0% | 23.1% |
| MyFundedFutures | 14.9% | 20.3% | 25.7% | 23.8% |
| FundedNext | 14.9% | 20.3% | 25.7% | 24.8% |
| Tradeify | 14.9% | 20.3% | 25.7% | 24.8% |

The corresponding drawdown-breach rates are 59–65% for FTMO at 0.5% and
above, and **74–88% for every futures-style firm at every risk
fraction**.

Three things are worth reading off this table.

**Raising risk barely helps and then stops helping.** From 0.25% to
1.00% — a fourfold increase in size — FTMO's pass rate goes from 6% to
36% and then *falls* between 0.75% and 1.00%. The barrier geometry
saturates: past a point, more size reaches the target faster and
breaches the drawdown faster in the same proportion.

**Cost is not the binding constraint here.** Re-run at zero cost, FTMO
passes 44.2% at 1% risk against 35.5% net. The strategy fails the
evaluation on its **drawdown shape**, not on its friction. Those are
different problems and only one of them is fixable by finding a cheaper
broker.

**`trail 1R` makes the funded account worse, not better**, at low risk:
1.4% pass at 0.25% against the published rule's 6.1%, because the
trailing stop cuts the large winners that a 10% profit target needs and
leaves the account expiring (96.7% expired) rather than breaching. The
exit that maximises expectancy and the exit that maximises pass rate are
not the same exit, and the brief's Phase 3 question — *which exit
maximises stability* — has a different answer depending on which barrier
you are standing in front of.

---

## 10. The best deployable variant, chosen honestly

The temptation is to report the best cell of the whole search. On the
full sample that is **IWM with a 5R target at 2.93¢ breakeven** or
**SOXL with breakeven-after-2R at 2.92¢** — both above the 2.1¢ cost,
both apparently deployable.

That number is not admissible, because the search that produced it saw
the holdout. Done properly — 2,303 cells of exit × instrument × gap
band, scored on **discovery only**, then read off the later splits
without further choice:

**Discovery's pick: `breakeven after 1R, no target` on IWM, gap
quartile 3.**

| split | n | gross R | t | breakeven ¢ | net @2.1¢ |
|---|---|---|---|---|---|
| discovery | 499 | +0.5654 | +3.97 | **9.23** | +0.4368 |
| validation | 315 | +0.1197 | +0.97 | **3.47** | +0.0472 |
| **holdout** | **355** | **+0.0065** | **+0.06** | **0.35** | **−0.0323** |

A breakeven of 9.2 cents per share on discovery — four times the cost,
apparently decisive — decaying to 3.5, then to **0.35**. The variant
that looked most deployable in 2016 was worthless by 2022.

### 10.1 And it cleared its own multiplicity correction

This is the part worth dwelling on. A family-wise null over 400 of
those cells, month-block sign-flipped identically across all of them:

| | |
|---|---|
| observed best breakeven | 9.231¢ |
| null best, median | 3.122¢ |
| null best, p95 | 5.653¢ |
| **family-wise p** | **0.0005** |

**The pick passes the multiplicity correction at p = 0.0005 and still
fails out of sample.** The null prices the search — how high the best of
400 correlated cells climbs on noise. It cannot price non-stationarity,
and non-stationarity is what killed this variant. Every milestone in
this programme has treated a family-wise correction as the hard test.
It is a necessary test and it is nowhere near sufficient, and this is
the cleanest demonstration of that I have produced.

### 10.2 The pick in a funded account

For completeness, replayed on its own 1,169 trades: FTMO passes 64.4%
at 0.5% risk, 65.4% at 0.75%. Those numbers are the discovery-inflated
edge being compounded, on a variant whose holdout expectancy is
+0.0065 R with a t of 0.06. They should be read as an illustration of
how convincing an overfit looks in a compounding simulation, not as a
result.

---

## 11. The destruction battery

| test | subject | result |
|---|---|---|
| leave one year out | `trail 1R` advantage | min +0.0175 (worst: 2010) — **survives** |
| leave one instrument out | `trail 1R` advantage | min +0.0179 (worst: DIA) — **survives** |
| both time halves | `trail 1R` advantage | +0.0186 / +0.0251 — **survives** |
| both instrument halves | `trail 1R` advantage | +0.0245 / +0.0197 — **survives** |
| per-year sign | `trail 1R` advantage | 12 of 18 positive |
| **family-wise permutation** | `trail 1R` vs 45 candidates | **p = 0.263 — FAILS** |
| block bootstrap 95% CI | `trail 1R` advantage | [−0.0027, +0.0477] — **straddles zero** |
| pre-registered split | discovery's exit pick | picked a *different* exit; holdout advantage +0.0126 |
| walk-forward | exit re-chosen yearly | +0.0133 pooled, 11 of 17 years — **survives, weakly** |
| leave one year out | quality filter (top half) | min +0.0628 — **survives** |
| leave one instrument out | quality filter | min +0.0674 (worst: QQQ) — **survives** |
| per-year sign | quality filter | 16 of 18 positive |
| holdout deciles | quality filter | top decile lift **−0.0083 — FAILS** |
| family-wise permutation | best variant of 400 | p = 0.0005 — **passes** |
| **out-of-sample** | best variant of 2,303 | 9.23¢ → 0.35¢ — **FAILS** |
| permutation | instrument ranking persistence | p = 0.0025 — **survives** |
| truncation leakage gate | 56 new features | 400/400 identical — **passes** |
| resolution check | 133 gapped stops at 1 minute | 0 artefacts — **passes** |

Two findings survive everything: the **instrument ranking persists**
year to year, and the **gap effect replicates** out of sample. Both are
real. Neither makes money.

---

## 12. Top ten findings

1. **Every exit structure loses money at 2.1 cents per share.** The best
   of forty-nine is −0.151 R per trade; the published one is −0.173; the
   worst is −0.252. The exit question is about which loss is smallest.
2. **The best exit's advantage does not survive its own multiplicity
   correction.** `trail 1R` gains +0.0221 R (t = +2.64) over the 10R
   target, family-wise p = 0.263, bootstrap CI straddling zero. The
   raw improvement in breakeven cost — 0.55¢ to 0.75¢, a 36% gain — is
   the most misleading number this study could have published unqualified.
3. **A trade reveals itself within fifteen minutes and the information
   is worthless.** Trades alive at 15 minutes are worth +0.73 R against
   +0.06 for the population; the final outcome is 1.5× the current mark
   across the whole range; and every one of nine abandon-the-laggards
   rules loses money. The mark is already an unbiased estimate of the
   outcome, which is what an efficient intraday tape looks like from
   the inside.
4. **Trade quality cannot be measured before entry.** A twelve-feature
   score spans 0.70 R across discovery deciles and 0.05 R across holdout
   deciles, where the top decile is not the best decile and its lift is
   **negative**. Out of sample the filter recovers 2.5% of the available
   gap at the top half and −0.1% at the top decile.
5. **What the score does predict is the stop rate** — monotone on
   holdout, 0.790 down to 0.686 — and predicting the stop rate does not
   predict profit, because the wide stop that avoids being hit also
   earns fewer R per unit of movement.
6. **The measured cost of P804's most-flattering assumption is 0.013
   cents per share.** Only 133 of 43,626 stop-outs gapped through; all
   133 were confirmed real at one-minute resolution with zero
   bar-boundary artefacts; the whole thing is worth −0.0015 R.
7. **Breakeven cost is 0.55¢ per share pooled and realistic cost is
   2.1¢.** Two instruments of fifteen clear it (IWM 2.15¢, SOXL 2.51¢),
   both by under half a cent, and SPY — the instrument the published
   result is most often generalised to — has a *negative* breakeven.
8. **Instrument ranking persists year to year** (Spearman +0.18,
   p = 0.0025) and **the gap effect replicates out of sample**
   (breakeven quintuples from the narrowest to the widest gap quartile,
   holding at 1.13–1.24¢ on holdout). These are the only two findings
   in the milestone that survive everything thrown at them.
9. **The funded account fails on drawdown shape, not on cost.** At zero
   cost FTMO's pass rate is 44% against 36% net — the friction is worth
   eight points and the barrier geometry is worth the other fifty-six.
   Raising risk from 0.25% to 1.00% raises the pass rate and then lowers
   it again.
10. **Fifteen instruments are close to one bet on the days that matter.**
    14.0% of days lose across the entire book, the median day loses on
    80% of it, and the worst instrument pair reaches 78% of the maximum
    possible stop-coincidence.

## 13. Top ten failures, mine included

1. **The chandelier family was inoperative and I read it as a
   coincidence.** Three identical rows at 2×, 3× and 4× ATR were a
   silent degeneration into "no target" — the daily ATR is 7.4× the ORB
   stop width, so a conventional chandelier never binds.
2. **The tail-dependence statistic measured nothing** on its first
   construction: a bottom-decile cut on a distribution with a 75% atom
   at −1R selects the whole atom, returning a "decile" of 67%.
3. **The instrument quality score collapsed** because a fixed offset
   cannot make max-drawdowns spanning −47 R to −236 R commensurable.
   The first table it produced ranked IWM at 0.057 against SOXL's 3.898
   on the drawdown term alone.
4. **I re-derived a feature P812 already had.** `realised_vol20_annualised`
   correlates r = 1.000 with `rv20`; both entered the screen's top twelve
   and would have double-weighted the same variable in the score.
5. **Two of P812's excluded clock artifacts leaked back in.**
   `open_instruments` and `on_fx_hours` — the largest false discovery in
   that milestone — reappeared in the first profile run because I passed
   every numeric column rather than P812's filtered list.
6. **Single-precision path storage produced 11,816 false verification
   mismatches**, all in the ninth significant digit.
7. **A units error made the measured cost of the gap assumption read as
   0.0001 cents** when it is 0.0132 — `burden_per_cent` is already per
   cent and was being scaled by a hundred again.
8. **The ATR feature was a hundred times too large** because `atr14_pct`
   is a percentage, which is what made the chandelier degenerate.
9. **The family-wise null as first written was 10¹⁰ operations.** It
   became tractable, and exact, only once I noticed that a sign flip
   constant within a month leaves the sum of squares invariant.
10. **`select.py` shadowed the standard library.** Cost one wasted run.

Five of these ten would have changed a reported number. That ratio has
been roughly constant across P811, P812, P813 and P814, and it is the
best argument I can make for why every finding here is reported with the
apparatus that killed the others.

## 14. The biggest unknown

**The bid-ask spread actually quoted at 09:35:00.**

Everything in this milestone is a comparison against a cost of 2.1 cents
per share, and that number is an estimate, not a measurement. The tape
this programme has is trade-derived OHLC at every resolution from one
second to one day; it carries no quotes. Half the spread is paid twice
per trade, and on the median 14-cent stop a one-cent spread is 0.071 R —
**larger than the entire measured gross expectancy of 0.061 R**.

The whole verdict turns on it. At 0.5¢ all-in the published rule is
roughly flat, at 1¢ it is clearly negative, at 2.1¢ it is decisively
negative, and at 3¢ nothing in the universe survives. A level-1 NBBO
history for these fifteen instruments over the opening minutes,
2008–2026, would settle the question the entire programme has been
circling since P804, and no amount of further work on the strategy's
structure can substitute for it.

Second and third: **short borrow cost** (about half of all trades are
short and no price tape carries a bilateral rate) and **the FOMC/CPI
calendar** (the only event class that plausibly matters and the only
feature family that arithmetic cannot generate).

---

## 15. Recommendation

### **D — Reject.**

Not "continue research". The distinction matters, so here is the
reasoning rather than the verdict alone.

**The measurements are no longer the bottleneck.** P814 lifted the two
constraints that P813 flagged as the open questions — the frozen exit
and the assumed cost — and neither produced a deployable result. The
exit can be improved by about 0.02 R, which does not survive
multiplicity correction and is worth 0.2 cents of cost tolerance. The
cost, where it could be measured, came in almost exactly where it was
assumed. There is no third constraint of comparable size left to lift.

**The pre-trade state has now been searched three times with three
different statistics** — P812's decile contrasts and Spearman
correlations, P813's conditional grids and gap ladders, P814's
information value and mutual information over 136 features including 56
new ones — and the answer has been the same every time. What is
predictable about a trade before entry is whether its stop will be hit,
which is geometry, and that prediction does not convert into profit.

**The gap between discovery and holdout is the finding.** Discovery's
best variant tolerated 9.2 cents; the same variant tolerated 0.35 on
holdout. It cleared a family-wise permutation at p = 0.0005 on the way.
When a correctly-specified multiplicity correction passes and the result
still evaporates, the problem is not the search procedure — it is that
the thing being searched for is not stable enough to be there.

**The funded-account result is structural, not frictional.** At zero
cost the best firm passes 44% of evaluations and breaches drawdown on
most of the rest. A strategy that loses on 75% of its trades, whose book
of fifteen instruments loses in concert on 14% of days, and whose
drawdowns reach 236 R, is the wrong shape for a 3–10% drawdown limit
regardless of its expectancy.

**What would reverse this.** One thing, and it is named in §14: a
measured spread. If level-1 quote history showed the true all-in cost at
09:35 to be under about 0.6 cents per share for IWM, QQQ, SOXL and SMH,
then the published rule on those four instruments in the upper two gap
quartiles is marginally positive rather than marginally negative, and
the question reopens — as a cost question, not a strategy question. That
is a data acquisition, not a research programme, and it is the only
remaining item I would fund.

**What should not be done.** No further exit search (forty-nine
structures, one weak winner that fails correction). No further feature
search (136 features, three statistics, three milestones, nothing
convertible). No further parameter optimisation of any kind on this
rule; the pre-registered splits are now thoroughly used and any new
result on them would be unfalsifiable.

### The narrow exception

There is one honest positive, and it is not a deployment:

> **The instrument ranking is real.** It persists year to year at
> Spearman +0.18 with p = 0.0025, and the ordering it produces —
> leveraged and semiconductor ETFs at the top, SPY and XLF at the
> bottom — is stable, interpretable, and the opposite of where most
> published ORB work looks.

If any successor strategy is built on opening-range geometry, it should
be tested on SOXL, SMH, TQQQ, QQQ and IWM, and it should *not* be
tested on SPY. That is a piece of reusable knowledge. It is worth
considerably more than the strategy it came from.

---

## Appendix — the seven atlases

| atlas | section | rows |
|---|---|---|
| Exit atlas | §1 | 49 structures × gross, net, breakeven, win rate, t, paired difference |
| Survival atlas | §2 | 6 checkpoints × 6 mark bands × final outcome, target rate, stop rate |
| Friction atlas | §3 | burden distribution, stop-fill audit, one-minute check, breakeven per instrument and year in two units |
| State atlas | §4 | 56 new features × 3 splits, 11 previous-day shapes, 4 volatility states |
| Elite & catastrophic atlas | §5 | 122 features × IV(elite), IV(avoid), MI, each against its own null |
| Instrument atlas | §8 | 15 instruments × 10 measures, plus 105 tail-dependence pairs |
| Deployment atlas | §9–10 | 7 firms × 4 risk fractions × 428 start dates × 3 cost regimes |

**Machine-readable:** `atlas.json` in this directory carries every table
above, including the rows that did not fit here.

**Published report:** <https://claude.ai/artifact/JAhkxJ1upCZsCSZkFw9kTK> —
the headline results on one axis, the breakeven cost in cents per share.

**Code:** `apps/core/scripts/research/p814/` — `paths.py` (path engine
and verification), `exits.py` (49 structures), `survive.py`,
`selection.py` (multiplicity), `friction.py` (measured costs),
`state.py` (new features), `profile.py` (IV and MI against nulls),
`quality.py` (the trade-level score), `rank.py` (instruments and funded
accounts).
