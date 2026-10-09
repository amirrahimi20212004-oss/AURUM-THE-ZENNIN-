# P815 — ORB state intelligence and conditional edge discovery

**The question.** Can trade quality be measured *before* entry, using only
information available at the decision point?

**The answer.** Yes — for the first time in this programme. Market state
alters this strategy's expectancy by a factor of several, the effect
survives a family-wise correction over 369 interaction cells and again
over the 38 univariate cells, it holds on a holdout the model never saw,
and it replicates across fifteen instruments. Seven of eight declared
findings survive every destruction test.

**And it does not yet convert into capital.** Every filter built on
those states raises expectancy and *lowers* payout probability. The
mechanism is not subtle: selectivity costs trade frequency, and a prop
evaluation is a race against a clock. The one exception — dropping two
weekdays — is the mildest filter tested.

---

## 0. The object, and the brief's premise

P815 names a different rule from P804's. This is not the published
five-minute paper strategy; it is a thirty-minute opening range with a
2R target and an 11:00 entry cutoff, which the brief asserts sits near
the efficient frontier.

| | |
|---|---|
| opening range | 09:30–10:00 Eastern, the first six five-minute bars |
| entry | a resting stop order at either edge, live from 10:00 |
| stop | the opposite edge of the range — so **risk = OR width** |
| target | 2R |
| cutoff | no new entries after 11:00 |
| exit | stop, target, or the session close |
| population | **58,363 trades**, 15 US equity ETFs, 2008–2026 |

Unlike P804's rule, this one does not always trade: **6,475 sessions
(10.0%) never broke the range before 11:00**, and 554 more had a range
narrower than a cent. Trade count is therefore a result, not a constant,
and it becomes the decisive quantity in §9.

### 0.1 The premise, tested once

The brief says to assume this rule is near-efficient and not to
re-optimise it. That instruction is followed, but a conditional study
must know what it is conditioning, so the baseline was measured once
against P804's rule on the **52,514 sessions where both trade**:

| | P804: 5m OR, 10R, close | P815: 30m OR, 2R, 11:00 |
|---|---|---|
| gross expectancy | **+0.0692** | +0.0265 |
| win rate | 22.6% | **44.5%** |
| median R | −1.00 | **−0.21** |
| median stop width | 14.0¢ | **38.5¢** |
| cost burden (R per cent) | 0.113 | **0.0386** |
| breakeven cost | 0.61¢ | **0.69¢** |
| **net at 2.1¢** | **−0.168** | **−0.054** |

Paired on the same sessions, the thirty-minute rule earns **0.0426 R
less per trade (t = −4.30)**. It is worse at predicting and three times
better after costs, and the entire difference is the stop width: a
range 2.75 times wider divides the cost burden by 2.9.

**The premise is confirmed on the metric that matters and refuted on
the one most people quote.** That distinction recurs through the whole
milestone.

The baseline also improves across the splits rather than decaying —
breakeven 0.39¢ on discovery, 0.70¢ on validation, **1.47¢ on
holdout** — because stop widths widened as prices and volatility rose.
Nothing in P810–P814 behaved that way.

### 0.2 Eight decisions the brief does not make

All eight are recorded in `orb30.UNSTATED` with their direction of bias.
Two could plausibly have mattered and were measured rather than argued.

**The ambiguous-entry convention is provably irrelevant.** When one bar
breaches both edges, live trading would have filled whichever resting
order was hit first and five-minute OHLC cannot say which. It happens
226 times (0.39%). Running the entire study both ways gives *identical*
population expectancy to five decimal places — because a bar wide enough
to breach both edges also reaches the opposite edge, which is the stop,
so every such trade returns exactly −1R whichever side is taken.

**The cutoff reading is not irrelevant.** "11:00 cutoff" can mean no new
entries or liquidate everything. Taking it as an entry cutoff (the
reading chosen on interpretation, before the numbers were seen) gives
gross +0.0293 and a 0.63¢ breakeven; liquidating at 11:00 gives +0.0140
and 0.30¢. The close exit carries the expectancy here exactly as P814
found it does on the five-minute rule.

---

## 1. Deliverable 1 — the state feature inventory

**63 features, 49 numeric and 13 categorical**, in six families:
calendar, opening range, prior session, liquidity sweep, session
archetype, and regime.

### 1.1 The causal boundary moved, and it moved earlier

P804 entered at a fixed minute, so "before 09:35" was a clean line.
P815's fill can land on any bar from 10:00 to 11:00, so the boundary
moves from trade to trade — and a feature that reads the first hour is
causal for a trade that fired at 10:55 and a leak for one that fired at
10:00.

Rather than track a per-trade boundary, **every feature reads only bars
0–5 plus completed prior sessions**. That is the earliest possible
entry, so it is safe for all of them. The cost is real: the 10:30
initial balance, which is the natural denominator for profile-style
range expansion, is unavailable and sits with the non-causal keys.

### 1.2 Two gates, and two wrong versions of the second one

| gate | construction | result |
|---|---|---|
| truncation | rebuild 300 rows from a history that stops at the trade | **300/300 identical** |
| corruption | triple bars 6–77 of one session at a time, rebuild | **0 of 60 features moved** |

The corruption gate took three attempts and the two failures are worth
recording, because both looked exactly like a leak.

* **Tripling every session** moved 29 features. They were prior-day
  features, and a prior day's type and range are *supposed* to change
  when that prior day's bars change. The test was wrong.
* **Tripling 400 consecutive sessions** moved 43. Session 200's
  prior-day features read session 199, which was also corrupted. Still
  the test.
* **Tripling one session at a time**, leaving every other session in the
  tape intact, moved nothing. That construction isolates the claim and
  there is no other explanation available for a feature that moves.

### 1.3 What is not derivable

FOMC decisions, CPI, PPI, retail sales, GDP, PCE, and the weight-weighted
earnings density of each ETF's holdings. These are published schedules
with no closed form. They are listed as unavailable rather than
approximated — and §9.2 shows the weekday result does not depend on
them, which is the only way to answer the question without them.

---

## 2. Deliverable 2 — feature redundancy

**Nine pairs of 1,081 exceed |r| = 0.70** on discovery:

| a | b | r |
|---|---|---|
| prev_expansion_over_ib | prev_range_pct | +0.951 |
| prev_range_pct | prev_range_vs_20d | +0.940 |
| prev_expansion_over_ib | prev_range_vs_20d | +0.910 |
| or_body_share | or_efficiency | +0.884 |
| dist_ma20_pct | dist_ma50_pct | +0.829 |
| or_width_pct | or_width_vs_20d | +0.757 |
| or_close_position | or_up | +0.745 |
| prev_close_position | prev_up_day | +0.745 |
| gap_abs_pct | nearest_pool_distance_pct | +0.736 |

A greedy independent set at |r| < 0.85 keeps **44 of 47**. This set is
much less redundant than P814's, where the top twelve screened features
contained an exact duplicate pair at r = 1.000 and thirteen of
sixty-six pairs exceeded 0.5. The difference is that these features were
designed as distinct descriptions rather than assembled from whatever
was available.

---

## 3. Deliverable 3 — conditional expectancy

### 3.1 Phase 1: day of week is the largest single effect

| weekday | n | gross R | t | win rate | discovery | **holdout** |
|---|---|---|---|---|---|---|
| Thursday | 11,629 | **+0.0496** | +4.83 | 44.9% | +0.0773 | +0.0570 |
| Tuesday | 11,932 | **+0.0490** | +4.90 | 45.5% | +0.0299 | +0.0790 |
| Friday | 11,450 | **+0.0458** | +4.56 | 45.6% | −0.0051 | +0.1137 |
| Monday | 10,668 | +0.0029 | +0.28 | 43.9% | +0.0006 | −0.0245 |
| Wednesday | 11,804 | **−0.0097** | −0.94 | 41.7% | −0.0011 | −0.0514 |

The spread between Thursday and Wednesday is **0.059 R per trade**,
which is twice the entire baseline expectancy. Tue/Thu/Fri against
Mon/Wed is +0.0519 (t = +5.58).

**On the holdout, across fifteen instruments:**

| weekday | instruments with positive expectancy |
|---|---|
| Tuesday | **15 of 15** |
| Friday | **15 of 15** |
| Thursday | 12 of 15 |
| Monday | 5 of 15 |
| Wednesday | **2 of 15** |

The fifteen instruments are not fifteen independent tests — P814
measured 14% of days losing across the entire book — so this table is
descriptive breadth, not a p-value. The p-value is in §4.3, and it
comes from a permutation that preserves exactly that cross-sectional
correlation.

### 3.2 Phase 2: OR width is a quality filter, and the obvious table is a trap

The stop is the opposite edge of the range, so **the stop width *is* the
OR width**, and burden is its reciprocal. Ranking width bands by
breakeven cost therefore ranks them by `gross × width`: a wide-range
band shows a high breakeven whether or not it has any edge. The gross
column is the only non-mechanical read.

| OR width percentile | n | **gross R** | t | stop rate | target rate | breakeven ¢ |
|---|---|---|---|---|---|---|
| 0–10% | 7,514 | +0.0366 | +2.52 | 52.5% | 22.9% | 0.49 |
| 10–20% | 6,158 | **+0.0516** | +3.40 | 46.8% | 18.7% | 0.88 |
| 20–40% | 11,464 | +0.0290 | +2.76 | 43.3% | 15.5% | 0.57 |
| 40–60% | 10,863 | +0.0307 | +2.99 | 39.0% | 12.6% | 0.73 |
| 60–80% | 10,311 | +0.0316 | +3.17 | 35.1% | 10.3% | 0.82 |
| 80–90% | 5,342 | +0.0086 | +0.65 | 32.7% | 8.2% | 0.27 |
| 90–100% | 5,831 | **−0.0048** | −0.39 | 31.1% | 7.3% | −0.20 |

**The hypothesis is confirmed: very large opening ranges degrade
performance.** Gross expectancy falls to zero in the top two deciles.
The stop and target rates fall monotonically with width, which is pure
geometry — a wider range is harder to travel 2R across and harder to
retrace — and the interesting part is that the gross expectancy falls
too, which geometry does not require.

Everything below the 80th percentile beats everything above it:
+0.0342 against +0.0016, and it survives every destruction test.

### 3.3 Phase 3: the prior session, and one coherent mechanism

| prior day type | n | gross R | t | discovery | holdout |
|---|---|---|---|---|---|
| neutral | 7,301 | **+0.0599** | +4.57 | +0.0328 | +0.0975 |
| normal variation | 20,104 | +0.0421 | +5.57 | +0.0292 | +0.0436 |
| normal | 8,910 | +0.0356 | +3.20 | +0.0414 | +0.0280 |
| double distribution | 7,210 | +0.0158 | +1.22 | +0.0222 | +0.0121 |
| trend down | 3,869 | +0.0031 | +0.17 | +0.0160 | −0.0013 |
| trend up | 4,615 | −0.0057 | −0.34 | −0.0218 | +0.0837 |
| balanced | 5,474 | **−0.0182** | −1.22 | −0.0161 | −0.0369 |

`prev_directional_efficiency` is the cleanest continuous feature in the
study — quintiles frozen on discovery, monotone, and stable:

| quintile of yesterday's efficiency | n | gross R | t | discovery | holdout |
|---|---|---|---|---|---|
| q1 (most inefficient) | 11,240 | **+0.0718** | +6.87 | +0.0678 | +0.0719 |
| q2 | 11,454 | +0.0551 | +5.38 | +0.0444 | +0.0580 |
| q3 | 11,774 | +0.0240 | +2.39 | +0.0339 | +0.0239 |
| q4 | 11,670 | −0.0020 | −0.20 | −0.0103 | +0.0030 |
| q5 (most directional) | 11,345 | −0.0085 | −0.85 | −0.0326 | +0.0294 |

And the binary flags agree:

| flag | without | with | difference |
|---|---|---|---|
| prior day inside | +0.0219 | **+0.0781** | **+0.0561** |
| prior day neutral | +0.0232 | +0.0599 | +0.0367 |
| prior day outside | +0.0312 | −0.0069 | −0.0381 |
| prior day a trend day | +0.0330 | −0.0017 | −0.0347 |

**All of Phase 3 says one thing.** The opening-range breakout works
after a quiet, contained, inefficient session and fails after a wide
directional one. That is range expansion following contraction — the
oldest idea in the literature this strategy comes from — and it is the
only place in five milestones where a mechanism and a measurement have
agreed.

### 3.4 Phase 4: the sweep hypothesis is refuted, in a useful direction

The brief hypothesises that liquidity interaction matters more than OR
parameters. It matters, and the sign is the opposite of the hypothesis:

| | n | gross R |
|---|---|---|
| no pool swept | 35,114 | **+0.0403** |
| some pool swept | 22,369 | +0.0084 |
| **difference** | | **−0.0319** |

Yesterday's close is the pool that carries it, and the ordering is
stable across all three splits:

| state of yesterday's close | n | gross R | t | discovery | holdout |
|---|---|---|---|---|---|
| **untouched** | 38,590 | **+0.0466** | +8.20 | +0.0477 | +0.0504 |
| held below | 5,019 | +0.0074 | +0.53 | +0.0062 | +0.0526 |
| swept down | 5,128 | +0.0064 | +0.42 | −0.0192 | +0.0430 |
| held above | 4,167 | −0.0184 | −1.21 | −0.0569 | −0.0304 |
| **swept up** | 4,579 | **−0.0409** | −2.56 | −0.0646 | −0.0411 |

An opening range that never touches yesterday's close is the best state
available. One that trades up through it and falls back is the worst.
The distinction between a **sweep** and a **breach** — which the brief
runs together and which an earlier version of this module collapsed — is
what makes the table readable: holding above and sweeping up differ by
0.0225 R and point in opposite directions.

A caution: "no sweep of any pool" is the one declared finding that
**fails** its destruction test, flipping to −0.0076 on holdout. The
prev-close pool specifically survives; the aggregate does not. Nine
pools offer nine chances and the aggregate is the one that took them.

### 3.5 Phase 5: session archetype

The four open types are causal — decided inside the opening range,
before the earliest possible entry. They separate, modestly:

| open type | n | gross R | t | discovery | holdout |
|---|---|---|---|---|---|
| open test drive up | 5,390 | +0.0566 | +4.00 | +0.0328 | +0.0668 |
| open drive down | 5,473 | +0.0494 | +3.69 | +0.0571 | +0.0177 |
| open rejection reverse up | 3,097 | +0.0406 | +2.06 | +0.0026 | +0.0355 |
| open drive up | 5,651 | +0.0394 | +3.06 | +0.0089 | −0.0145 |
| open test drive down | 4,925 | +0.0226 | +1.48 | +0.0305 | +0.0359 |
| open rejection reverse down | 2,591 | +0.0225 | +1.02 | +0.0086 | +0.0633 |
| **open auction** | 30,356 | **+0.0168** | +2.57 | +0.0150 | +0.0424 |

**Is ORB simply a proxy for session-type identification?** No. The
question presumes the session types carry the edge, and the largest
category — the featureless open auction, 53% of all sessions — is the
*worst* one while still being positive. A named open shape is worth
about 0.02–0.04 R over an unremarkable one, which is real and is a
third of what the weekday is worth.

### 3.6 Regime

| regime | n | gross R | t | discovery | holdout |
|---|---|---|---|---|---|
| low volatility | 14,508 | **+0.0500** | +5.54 | +0.0406 | +0.0766 |
| high volatility | 11,999 | +0.0221 | +2.16 | −0.0018 | +0.0134 |
| chop | 24,830 | +0.0211 | +3.10 | +0.0248 | +0.0327 |

---

## 4. Deliverable 4 — the interaction matrix

Eight declared pairs, **369 cells** of at least 150 trades. Nothing was
optimised; every cell is reported.

### 4.1 The best cells

| pair | row | col | n | gross R | t | disc | val | **hold** |
|---|---|---|---|---|---|---|---|---|
| sweep × regime | untouched | low vol | 9,450 | **+0.0673** | +5.87 | +0.0721 | +0.0570 | **+0.0701** |
| regime × weekday | low vol | Thursday | 2,980 | +0.1071 | +5.29 | +0.1454 | +0.0283 | +0.1204 |
| regime × weekday | high vol | Friday | 2,404 | +0.0978 | +4.36 | −0.0058 | +0.1742 | +0.1746 |
| sweep × regime | untouched | high vol | 8,405 | +0.0503 | +4.00 | +0.0356 | +0.0690 | +0.0535 |
| instrument × sweep | TQQQ | untouched | 1,955 | +0.1007 | +4.00 | +0.0730 | +0.0873 | +0.1339 |
| weekday × OR width | Tuesday | q2 | 2,450 | +0.0895 | +3.97 | +0.0559 | +0.1078 | +0.1277 |
| sweep × regime | untouched | chop | 16,605 | +0.0331 | +3.89 | +0.0414 | +0.0122 | +0.0437 |

The best cell is also the most stable: `untouched × low volatility`
returns +0.072 / +0.057 / +0.070 across discovery, validation and
holdout. The `untouched` row is positive against every regime, which is
what a real conditional effect looks like as against a lucky cell.

`high vol × Friday` is the counter-example and worth flagging: −0.0058
on discovery, +0.1742 and +0.1746 afterwards. A cell that was absent for
nine years and then appeared is not a state, it is a period.

### 4.2 The worst cells

| pair | row | col | n | gross R | t |
|---|---|---|---|---|---|
| instrument × sweep | DIA | swept up | 352 | −0.1901 | −3.48 |
| instrument × sweep | SPY | swept down | 389 | −0.1659 | −3.01 |
| instrument × sweep | XLE | held above | 378 | −0.1113 | −2.63 |
| instrument × weekday | SLV | Monday | 790 | −0.0908 | −2.41 |

### 4.3 Both family-wise corrections clear

The maximum studentised cell mean against a month-block sign flip,
the same flip applied to every cell in a draw so that the cells' overlap
and their shared calendar both survive into the null:

| family | cells | observed max t | null median | null p95 | **p** |
|---|---|---|---|---|---|
| the 8-table interaction matrix | 369 | 5.868 | 3.452 | 5.073 | **0.0113** |
| the univariate family | 38 | 8.198 | 2.899 | 4.899 | **0.00025** (floor) |

**This is the first time in this programme that a state finding has
cleared its own family-wise correction.** P814's exit result failed the
equivalent test at p = 0.263, and P814's best deployable variant cleared
a correction and then evaporated out of sample. Here the correction
clears *and* the splits agree, which are different claims and both are
needed.

---

## 5. Deliverables 5–7 — the quality score, walk-forward and holdout

99 candidates: the 44 independent numeric features plus 55 one-hot
indicators for ten categoricals. Bin edges and shrunk bin means frozen
on discovery; nothing refitted.

Top of the discovery ranking:

| feature | band spread | t |
|---|---|---|
| dist_ma20_pct | +0.1321 | +6.04 |
| sweep_prev_close = untouched | +0.0792 | +5.48 |
| prev_directional_efficiency | +0.1004 | +4.51 |
| dist_ma50_pct | +0.0972 | +4.39 |
| cal_turn_of_month | +0.0765 | +4.34 |
| week_of_month | +0.0828 | +3.99 |
| weekday = Thursday | +0.0710 | +3.96 |
| pools_touched | +0.0632 | +3.77 |

### 5.1 Decile monotonicity

| | discovery | validation | **holdout** |
|---|---|---|---|
| 12-feature score | +0.930 | +0.770 | **+0.685** |
| 47-feature score | +0.965 | +0.883 | **+0.720** |

The 47-feature version is better everywhere, which is the opposite of
the usual overfitting story and happens because shrinkage by bin size
lets an uninformative feature contribute nearly nothing.

Holdout deciles, 12-feature score: bottom two negative (−0.014, −0.023),
top eight positive, best decile +0.088 at the sixth rather than the
tenth. The separation is bottom-two-against-the-rest rather than a clean
gradient.

**One difference from P814 matters.** There, the score predicted the
stop rate beautifully and profit not at all. Here the holdout stop rate
*rises* with score (0.363 → 0.400) while expectancy also rises — the
score is not picking trades that avoid their stop, it is picking trades
whose payoff justifies the stops they take.

### 5.2 What the filter is worth out of sample

| sample | take | baseline | selected | lift | share of the oracle gap |
|---|---|---|---|---|---|
| validation | top 25% | +0.0309 | +0.0681 | +0.0372 | 2.4% |
| validation | top 50% | +0.0309 | +0.0594 | +0.0285 | 3.1% |
| **holdout** | top 25% | +0.0364 | +0.0560 | +0.0195 | 1.3% |
| **holdout** | top 50% | +0.0364 | +0.0570 | +0.0206 | 2.3% |
| **holdout, net of 2.1¢** | top 50% | −0.0156 | **+0.0041** | +0.0197 | 2.2% |

Taking the better half of trades on the holdout turns a net loss into a
net profit. It is a profit of 0.004 R per trade, which is not a
business, but it is the right side of zero and it is out of sample.

### 5.3 Walk-forward, refit every year on the past

| variant | years | helped in | pooled selected | pooled baseline | lift |
|---|---|---|---|---|---|
| top 25%, gross | 17 | 14 | +0.0611 | +0.0299 | **+0.0312** |
| top 50%, gross | 17 | 14 | +0.0555 | +0.0299 | +0.0256 |
| top 25%, net | 17 | 12 | −0.0411 | −0.0700 | +0.0289 |
| top 50%, net | 17 | 14 | −0.0434 | −0.0700 | **+0.0266** |

Helping in 14 of 17 years, with the score re-estimated each year from
the past alone, is the strongest validation in the milestone.

---

## 6. Phase 6 — instrument intelligence

| symbol | n | gross R | t | breakeven ¢ | breakeven bps | R/σ | max DD (R) | burden |
|---|---|---|---|---|---|---|---|---|
| IWM | 4,226 | +0.0381 | +2.28 | **2.77** | 2.33 | +0.035 | −40 | 0.014 |
| SMH | 2,971 | +0.0579 | +3.23 | 1.88 | 4.61 | +0.059 | −37 | 0.031 |
| GLD | 4,199 | +0.0423 | +2.40 | 1.77 | 1.27 | +0.037 | −80 | 0.024 |
| GDX | 3,880 | +0.0451 | +2.82 | 1.48 | 4.95 | +0.045 | −44 | 0.031 |
| TLT | 4,370 | +0.0513 | +2.73 | 1.47 | 1.32 | +0.041 | −42 | 0.035 |
| SOXL | 2,116 | **+0.0977** | +4.49 | 1.38 | 28.79 | +0.098 | **−16** | 0.071 |
| HYG | 3,370 | +0.0516 | +2.84 | 0.92 | 1.16 | +0.049 | −28 | 0.056 |
| QQQ | 4,261 | +0.0162 | +0.96 | 0.86 | 0.79 | +0.015 | −87 | 0.019 |
| EEM | 4,251 | +0.0328 | +1.93 | 0.57 | 1.34 | +0.030 | −42 | 0.058 |
| DIA | 4,201 | +0.0075 | +0.43 | 0.50 | 0.26 | +0.007 | −96 | 0.015 |
| XLE | 3,997 | +0.0142 | +0.93 | 0.39 | 1.13 | +0.015 | −46 | 0.036 |
| TQQQ | 3,067 | +0.0523 | +2.66 | 0.30 | 7.53 | +0.048 | −34 | 0.176 |
| SLV | 4,200 | +0.0046 | +0.26 | 0.05 | 0.26 | +0.004 | −136 | 0.093 |
| XLF | 4,001 | −0.0037 | −0.23 | −0.05 | −0.23 | −0.004 | −142 | 0.070 |
| **SPY** | 4,373 | **−0.0342** | −1.92 | **−2.56** | −1.12 | −0.029 | **−201** | 0.013 |

**IWM is the only instrument whose breakeven exceeds a realistic 2.1¢
all-in cost**, at 2.77¢. SPY is last for the second milestone running
and has a negative breakeven: there is no cost at which it pays.

TQQQ's breakeven of 0.30¢ against a 7.53 bps figure is a units artifact
worth naming — the instrument traded in low single digits for years
after launch, so a cents-denominated burden is dominated by an era in
which every cent was enormous in percentage terms. Basis points are the
era-robust unit; cents are what a broker charges. Both are reported and
they disagree by a factor of 100 across this universe.

### 6.1 Rank persistence and its decay

| | |
|---|---|
| lag-1 mean Spearman | **+0.2745** |
| against a label-shuffle null | mean −0.0005, p95 +0.1117, **p = 0.00033** |
| lag-2 | +0.1894 |
| lag-3 | +0.2694 |
| lag-5 | **+0.0089** |
| top-third turnover, year to year | 55.4% |

**The ranking persists for about three years and is gone by five.** That
is a usable horizon and a hard limit: an instrument list chosen in 2020
is worth having in 2023 and worthless by 2025. P814 measured +0.18 on
the five-minute rule; +0.27 here is the same finding, stronger.

---

## 7. Deliverable 9 — the survivorship report

Eight findings, each declared before this test ran, each subjected to
leave-one-year-out, leave-one-instrument-out, both time halves, both
instrument halves, all three splits, per-year sign, and a month-block
bootstrap.

| finding | selected | difference | t | D | V | H | verdict |
|---|---|---|---|---|---|---|---|
| Tue/Thu/Fri vs Mon/Wed | +0.0482 | +0.0519 | +5.58 | +0.035 | +0.012 | +0.122 | **survives** |
| prev close untouched | +0.0466 | +0.0568 | +6.03 | +0.079 | +0.034 | +0.043 | **survives** |
| untouched AND low vol | +0.0673 | +0.0471 | +3.77 | +0.062 | +0.031 | +0.040 | **survives** |
| prior day inside | +0.0781 | +0.0561 | +3.74 | +0.059 | +0.079 | +0.027 | **survives** |
| inefficient prior day (q1–q2) | +0.0551 | +0.0341 | +2.98 | +0.030 | +0.048 | +0.027 | **survives** |
| OR width below the 80th pctile | +0.0342 | +0.0326 | +3.15 | +0.021 | +0.063 | +0.019 | **survives** |
| low volatility regime | +0.0500 | +0.0296 | +2.83 | +0.027 | +0.012 | +0.053 | **survives** |
| no sweep of any pool | +0.0403 | +0.0319 | +3.44 | +0.047 | +0.046 | **−0.008** | **destroyed** |

Seven of eight. Every survivor stays positive dropping any single year,
dropping any single instrument, in both halves of time, in both halves
of the universe, and in all three splits. Bootstrap intervals exclude
zero for all seven.

### 7.1 The weekday effect is not a macro-event artifact

Wednesday is the weak day and FOMC statements land on Wednesdays.
Friday is strong and both the employment report and monthly expiry land
on Fridays. Those events are not derivable here — but their *weeks*
are, so the test is whether the effect survives removing them:

| sample | n | Mon | Tue | Wed | Thu | Fri |
|---|---|---|---|---|---|---|
| all trades | 57,483 | +0.003 | +0.049 | −0.010 | +0.050 | +0.046 |
| drop NFP week | 50,691 | +0.003 | +0.049 | −0.012 | +0.052 | +0.039 |
| drop expiry week | 38,967 | +0.004 | +0.056 | −0.005 | +0.056 | +0.059 |
| drop turn of month | 45,480 | −0.005 | +0.041 | −0.033 | +0.057 | +0.042 |
| **drop all three** | 23,524 | **−0.014** | **+0.041** | **−0.024** | **+0.089** | **+0.059** |

Removing 59% of the sample and every candidate event week leaves the
pattern intact and *stronger*. Whatever drives it is not the macro
calendar.

---

## 8. Deliverable 8 — the funded account, and the finding that reverses everything

Phase 9 says to stop optimising expectancy and to optimise payout
probability, and warns that a finding which improves the first while
reducing the second must be rejected. That is precisely what happened
to almost every filter in this milestone.

Payout is modelled in two stages, because both can kill it: pass the
evaluation, then survive the funded account long enough to reach the
firm's own withdrawal gate. Every figure is a distribution over 428
start dates across seven firms.

| variant | trades | gross R | net @2.1¢ | pass @0.5% | **payout @0.5%** | payout @1.0% |
|---|---|---|---|---|---|---|
| **baseline — take everything** | 57,483 | +0.028 | −0.069 | 0.168 | **0.105** | 0.134 |
| **no Monday/Wednesday** | 35,011 | +0.048 | −0.048 | **0.212** | **0.119** | **0.178** |
| top-5 instruments | 19,646 | +0.046 | **−0.009** | 0.188 | 0.115 | 0.130 |
| quality score, top 50% | 28,741 | +0.064 | −0.035 | 0.190 | 0.099 | 0.134 |
| prev close untouched | 38,590 | +0.047 | −0.052 | 0.142 | 0.071 | 0.113 |
| untouched + low/high vol | 17,855 | +0.059 | −0.038 | 0.118 | 0.061 | 0.100 |
| **quality score, top 25%** | 14,370 | **+0.076** | −0.024 | 0.118 | **0.055** | 0.092 |

**Read the first and last rows together.** The top-quartile quality
filter raises expectancy by 173% and *halves* payout probability, from
0.105 to 0.055. The best state filter in the study, `untouched +
low/high vol`, lowers payout probability against the baseline at every
one of six firms, by 0.018 to 0.051.

The mechanism is trade frequency. A prop evaluation is a race against a
clock with a minimum-trading-days requirement at the far end; a filter
keeping one trade in four does not have enough attempts to reach the
target inside the window, however good those trades are. Selectivity and
speed are in direct opposition and the barrier only rewards one of them.

**Only the mildest filter helps.** Dropping Monday and Wednesday keeps
61% of trades, raises expectancy by 73%, and raises payout probability
from 0.105 to 0.119 and pass probability from 0.168 to 0.212 — the best
figures in the table. Restricting to the top five instruments is second,
and is the only variant that is near breakeven net of cost (−0.009).

---

## 9. Deliverable 10 — recommendation

### 9.1 What was established

> **Market state measurably alters ORB expectancy before entry, and the
> effect is real.** It clears a family-wise correction over 369
> interaction cells (p = 0.011) and over the 38 univariate cells
> (p = 0.00025, at the permutation floor). Seven of eight declared
> findings survive every leave-one-out, both halves of time, both halves
> of the universe, and all three pre-registered splits. A quality score
> frozen on discovery is monotone on a holdout it never saw
> (Spearman +0.69 to +0.72) and helps in 14 of 17 walk-forward years.

That meets the brief's success criterion as written. It is also the
first affirmative state result in this programme after four milestones
of negative ones, and the difference is not statistical technique — it
is that P815 studies a rule whose stop is three times wider, which
lowers the friction floor enough for a 0.03–0.07 R effect to be visible
above it.

The single most useful statement is the mechanism, because it is the
only one in five milestones where a mechanism and a measurement agree:

> **This strategy is a range-expansion trade.** It works after quiet,
> contained, inefficient sessions — inside days, neutral days, low
> directional efficiency, low volatility, an opening range that does not
> reach yesterday's close — and it fails after wide directional ones. All
> of Phase 3, Phase 4 and the regime table are that one sentence
> measured five different ways.

### 9.2 What was not established

**A capital acquisition engine.** The baseline still loses 0.069 R per
trade at a realistic 2.1¢, only IWM clears that cost, and every filter
that raises expectancy lowers payout probability. The state knowledge is
real and does not yet pay.

### 9.3 The recommendation

**Adopt three findings, reject the rest, and change the objective
function before doing any more of this.**

1. **Drop Monday and Wednesday.** The only change tested that improves
   expectancy *and* pass probability *and* payout probability
   simultaneously (+73%, 0.168→0.212, 0.105→0.119). It replicates on
   15/15 instruments for Tuesday and Friday and 2/15 for Wednesday, and
   it survives removing every derivable macro event week.
2. **Trade IWM, SMH, GLD, GDX, TLT; never trade SPY.** The ranking
   persists at p = 0.00033 with a three-year half-life. This is the
   second milestone to put SPY last, and its breakeven is negative at
   any cost.
3. **Require an opening range below the 80th percentile of its own
   trailing year.** Costs nothing in trade frequency worth having (80%
   of sessions qualify) and removes the band where expectancy is zero.

**Reject** the aggressive quality filters. They are statistically sound
and economically backwards under the actual objective.

**Change the objective before the next milestone.** Every study in this
programme, including this one, has optimised something monotone in
expectancy and then discovered at the end that payout probability is not
monotone in expectancy. The two-stage payout model in `funded.py` should
be the *primary* metric from the start of the next study, not its last
section — a filter should be proposed only if it survives that metric,
and a filter that raises expectancy while cutting trade count should be
assumed guilty until it clears it.

### 9.4 The open question this raises

Selectivity and frequency conflict **only because the evaluation has a
deadline**. The natural response is not a better filter but more
instruments: the state signals here are cross-sectional (a weekday, a
volatility regime, a prior-day shape) and apply to every instrument at
once, so a filter that keeps a quarter of the trades on fifteen
instruments would keep the same *number* of trades on sixty. P811
already mapped thirty-six instruments across six timeframes. Whether
widening the universe restores the trade frequency that filtering
destroys is a well-posed question, it is the one this milestone's
failure points at, and nothing in the present data can answer it.

---

## Appendix

**Published report:** <https://claude.ai/artifact/GuCqF5L9xhd8Vw7ZtU4tYh>

**Machine-readable:** `atlas.json` — every table above, all 369
interaction cells, all ten deliverables.

**Code:** `apps/core/scripts/research/p815/` — `orb30.py` (the rule and
its eight unstated decisions), `archetype.py` (the profile taxonomy and
the causal line through it), `sweep.py` (pool states, sweep against
breach), `state.py` (the inventory), `conditional.py` (tables, frozen
bins, family-wise nulls), `funded.py` (two-stage payout probability).
