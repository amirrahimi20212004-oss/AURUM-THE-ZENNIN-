# P819 — Auction intelligence, and a leak that reaches back into P818

**Published report:** https://claude.ai/artifact/Mn1FMyv6DNDMxJGSLdNf9S

**The question.** Is the opening-range breakout merely the surface of a
deeper auction process that has not been measured?

**What P819 found first.** A test of that question returned an
out-of-sample information coefficient of **+0.70 on directional
prediction**, which is not a finding. Hunting the reason exposed a
leakage bug in the shared session loader that has been in place since
P816 and that P818's own leakage gate was structurally incapable of
catching. Two of the three variables P818 promoted as surviving its
randomisation controls were built on the contaminated window.

**What P819 found second**, on the corrected data: the auction contains
a great deal of information about **how far** price will move and
almost none about **which way**. Every mechanism that survives testing
predicts magnitude. The one that predicts direction does so at a rank
correlation of +0.023. ORB is a directional bet.

**How to read this.** The sections run in the order the work
happened, not in the order of the brief's phases, because the leak in
§2 changed what every later phase was measuring and the document would
be misleading if it hid that. The phase each section belongs to is in
its heading.

---

## 1. Phase 1 — the auction inventory, and what this data cannot say

The brief names forty-three variables. Before measuring any of them,
every endpoint the vendor exposes was probed.

| | |
|---|---|
| **served** | candles at 1s, 5s, 15s, 30s and up; an options flow feed with full greeks; an options chain; a 22,966-instrument catalogue; a reference index |
| **absent** | `/quotes`, `/nbbo`, `/trades`, `/ticks`, `/book`, `/depth`, `/level2`, `/orderbook`, `/auction`, `/imbalance` — every one a 404 |

That produces a hard boundary rather than a soft one:

| verdict | count | examples |
|---|---|---|
| **MEASURED** | **31** | opening drive, rejection, rotation, expansion rate, gap efficiency, prior-day value migration, VWAP interaction, price acceptance |
| **PROXY** | **2** | absorption, overnight imbalance |
| **UNAVAILABLE** | **10** | order-flow imbalance, aggressive/passive ratio, delta in every form, delta acceleration, delta exhaustion, iceberg behaviour, queue depletion, bid-ask imbalance, opening auction volume, opening auction imbalance |

The ten are all definitions over **signed trades or the order book**.
Without a quote to compare a print against, no trade can be classified
as buyer- or seller-initiated, and each of those variables is undefined
rather than merely hard. They are not approximated and then reported
under their own names.

The two proxies say what they actually measure. `proxy_tick_signed_ratio`
is the Lee-Ready tick test with the quote leg removed — it signs each
second's volume by that second's own close-to-close direction, which is
wrong whenever a second contains trades on both sides, and at one
second on a liquid instrument that is most of them. It is never called
delta. `proxy_absorption_share` marks seconds with large volume and a
small net move, which is consistent with size being absorbed at a level
and equally consistent with two-sided churn; the book would separate
them and there is no book.

### 1.1 What did arrive, and how short its history is

Two things are genuinely better than P818 had, and both are narrow:

| archive | first | sessions |
|---|---|---|
| five-minute candles | 2016-01 | ~2,700 per instrument |
| **one-second candles, CME futures** | **2025-09-19** | **~250** |
| **one-second candles, ETFs** | **2026-04-27** | **~105** |
| **options flow with greeks** | **2026-06-26** | **~65** |

Every microstructure and dealer-hedging result below rests on the
short archives, and none of them can be walk-forward validated against
a ten-year panel. That is a property of the data, not a choice of
scope, and each claim carries its own session count.
## 2. The leak, and why the gate that should have found it could not

### 2.1 How it surfaced

The first run of the upstream-information test fitted a ridge model on
the full causal feature set and predicted the rest-of-session move on a
rolling origin. It returned an out-of-sample information coefficient of
**+0.70**. Financial direction prediction does not work like that, so
the feature set was scanned one variable at a time against the same
target:

| feature | rank correlation with the rest-of-session move |
|---|---|
| `on_inventory` | **−0.529** |
| `on_asia_return` | **+0.441** |
| `liqd_on_high` | **+0.358** |
| `liqd_on_low` | **+0.321** |
| everything else | below 0.03 |

All four are overnight variables. Nothing computed from before the
open should know the afternoon at a rank correlation of one half.

### 2.2 What the loader was doing

Bars were bucketed by Eastern date, and everything outside 09:30 to
16:00 **on that date** went into a single overnight pile. For a
twenty-four-hour instrument that pile therefore held two different
things: the bars from midnight to the open, which genuinely precede the
session, and the bars from 16:00 to midnight, which follow it.

NQ.F on 2018-06-07 is the clean case:

| | |
|---|---|
| bars in the overnight bucket | 195 |
| of those, at or after 16:00 | **81** |
| overnight low using all of them | **7142.25** |
| overnight low using only pre-open bars | 7205.75 |
| the session's actual close | 7154.50 |

The low of 7142.25 was printed after the close and sits below the
session close. A feature named *distance from the open to the overnight
low* therefore knew the session had fallen — which is the thing it was
being asked to predict.

### 2.3 Why P818's leakage gate passed it

P818 ran a leakage gate and reported it clean: corrupt one session's
afternoon, and check which features move. Nothing moved in the same
session and nothing moved backward in time.

That gate corrupted `s.o`, `s.h`, `s.l`, `s.c` and `s.v` — the
**regular-hours arrays**. The overnight bars live in `s.on_o`,
`s.on_h`, `s.on_l`, `s.on_c` and `s.on_v`, which are a separate set of
columns the gate never touched. **The one place the leak lived is the
one place the gate did not look**, and no amount of running it harder
would have found the bug.

### 2.4 The fix, and a gate that could fail

The bucket is now split three ways, and the overnight that *precedes* a
session is assembled from the previous date's post-close bars followed
by that date's pre-open bars, with the earlier day's minutes shifted
back by a day so the window reads in order.

The replacement gate corrupts three windows separately and states in
advance what each may move:

| corrupted window | same session | earlier sessions | later sessions | verdict |
|---|---|---|---|---|
| the session's own afternoon | **0** | **0** | 28 | ok |
| the previous evening | 11 | **0** | 0 | ok — genuinely before the open |
| the pre-open morning | 12 | **0** | 0 | ok — genuinely before the open |

Nothing moves backward, and no feature of a session responds to that
session's own afternoon. The eleven and twelve are the point of the
new gate: those features *should* move, and a gate that forbade them
would be testing the wrong thing.

### 2.5 What it costs P818

P818's §7.2 reported three variables surviving its randomisation
control, and named them as the milestone's substantive finding: the
distance from the open to the overnight high, the distance to the
overnight low, and the count of untouched pools. **Two of the three
were built on the contaminated window.** Its §5.1 attribution ranked
liquidity first at a holdout quintile spread of 0.4243 and overnight
second at 0.2728, both families resting on the same arrays.

Those figures are re-measured on the corrected tape in §3 and reported
beside the published ones. The correction is stated rather than
substituted, because a number that changes is more informative than a
number that is quietly replaced.
## 3. What the leak was worth

Every measurement below is P818's own, re-run on the corrected tape
with the same code, the same splits and the same controls. Only the
overnight window changed.

### 3.1 P818's three survivors

P818's §7.2 tested its top twelve variables against a month-block
randomisation control and reported that three survived. It named them
as the milestone's substantive finding.

| feature | P818 t | **corrected t** | P818 contrast | **corrected** | control p now | still survives? |
|---|---|---|---|---|---|---|
| distance, open to overnight high | 18.81 | **−0.56** | +0.2837 | **−0.0082** | 0.092 | **no** |
| distance, open to overnight low | −15.12 | **−0.93** | −0.2326 | **−0.0140** | 0.683 | **no** |
| pools left untouched | 10.14 | **+3.69** | +0.1376 | **+0.0494** | **0.00125** | **yes** |
| Asia and London aligned | 14.98 | **+0.36** | +0.1545 | **+0.0034** | 0.876 | no (also failed in P818) |

**Two of the three survivors were the leak and nothing else.** A
t-statistic of 18.81 becomes −0.56; one of −15.12 becomes −0.93. The
third, the count of untouched reference levels, is real: it falls from
t = 10.14 to t = 3.69 and still clears its control at p = 0.00125,
because only two of its nine pools came from the overnight window.

### 3.2 The signature disappears

| feature | before the fix | **after** |
|---|---|---|
| `on_inventory` | −0.529 | **−0.005** |
| `on_asia_return` | +0.441 | **+0.006** |
| `liqd_on_high` | +0.358 | **+0.017** |
| `liqd_on_low` | +0.321 | **−0.009** |
| `on_return` | — | −0.008 |
| `on_london_return` | — | −0.014 |
| `on_gap` | — | −0.008 |

Rank correlations with the rest-of-session move fall from around one
half to around one hundredth. Nothing computed before the open knows
the afternoon any more.

### 3.3 P818's Phase 10 attribution reverses

This is the part that changes a published conclusion rather than a
published number. P818 §5.1 ranked five families by their out-of-sample
holdout quintile spread and wrote that opening-range profitability "is
not" a microstructure phenomenon and "by this measurement, yes" a
liquidity event, at fourteen times the microstructure spread.

| family | P818 published | **corrected** | change |
|---|---|---|---|
| **liquidity** | **0.4243** (1st) | **0.0208** (5th) | **−95%** |
| **overnight** | **0.2728** (2nd) | **0.0333** (3rd) | **−88%** |
| volatility | 0.0712 (3rd) | **0.0712** (1st) | unchanged |
| calendar | 0.0402 (4th) | **0.0402** (2nd) | unchanged |
| microstructure | 0.0302 (5th) | **0.0302** (4th) | unchanged |

The three families that contain no overnight variables are unchanged
to four decimal places, which is the control that shows the correction
did what it was supposed to and nothing else. The two that do are cut
by nine tenths.

**Corrected, liquidity is the weakest of the five families, below
microstructure.** P818's headline that the edge is a liquidity
phenomenon rather than a microstructure one was the leak talking. The
corrected ranking is volatility, then calendar, then overnight, then
microstructure, then liquidity — and the spread between the top and
bottom family is now 0.0712 against 0.0208, a factor of three rather
than fourteen.

What survives of P818's liquidity story is the narrower claim its
§7.2 also made: the **count of untouched reference levels** predicts
the size of the post-range excursion. That one is not built on the
overnight window, it survives its control at p = 0.00125, and it is
about magnitude rather than direction — which is the theme of §4.
## 4. Phase 3, first half — six explanations, each with a prediction that could fail

Each hypothesis was reduced to a statement about a sign or an ordering
before the number was computed, and the module records what would have
refuted it as well as what did.

| hypothesis | verdict | the evidence |
|---|---|---|
| **D** liquidity migration | **supported** | untouched pools vs post-range excursion ρ = **+0.130**, t = 33.8; bin means 1.888 → 2.181 → 2.257 → 2.295, monotone |
| **A** institutional repositioning | **supported** | the opening body vs the rest of the session ρ = +0.023, t = 5.9; continuation rises monotonically with participation, 0.0069 → 0.0291 → 0.0321 → **0.0577** |
| **F** opening volume carries information | **magnitude yes, direction no** | nested-model gain on magnitude **+0.0062** against a null 95th percentile of +0.0012; on direction the gain is **−0.0040**, i.e. adding volume made the directional model worse |
| **E** volatility clusters at the open | **partially** | opening volatility does predict session volatility, ρ = +0.110, t = 28.7 — but the ORB edge does **not** order by it: 0.0105, 0.0069, −0.0061, 0.0140 |
| **C** dealer hedging | **refuted** | gamma notional traded at the open vs subsequent magnitude ρ = **−0.228**, t = −2.5 — the opposite of the prediction; call-minus-put premium vs direction ρ = +0.050, t = 0.55, nothing. 124 sessions |
| **B** overnight inventory rebalancing | **no evidence either way** | ρ = −0.0008, t = −0.19 and ρ = −0.0008, t = −0.20. The predicted sign is met; a coin does that half the time |

### 4.1 The pattern, which is the answer

Read the column of what survives and one thing is true of all of it.

**D** predicts how far price will travel. **E** predicts how volatile
the session will be. **F** adds information about magnitude and
actively *subtracts* information about direction. **C** is a magnitude
hypothesis and it is refuted. **B** is a directional hypothesis and
there is nothing there.

**A is the only directional mechanism that survives, and it survives at
a rank correlation of +0.023.**

The auction contains a great deal of information about the *size* of
what is coming and very little about its *sign*. An opening-range
breakout is a directional bet sized in units of the range, so it is
positioned to harvest exactly the part that is not there.

### 4.2 Three defects in these tests, all mine

**The verdict rule asked only about the sign.** Hypothesis B's two
relations are −0.0008 at t = −0.19 and −0.0008 at t = −0.20, and the
first version of the rule called that "supported" because the minus
sign was the one predicted. It now requires the relation to be
distinguishable from zero as well, and B reads "no evidence either
way", which is what it is.

**The volatility test had the opening range on both sides.** The
magnitude target divided by the range and the volatility predictor
multiplied by it, so the correlation between them was arithmetic. The
same hypothesis reads:

| normalisation | ρ | t |
|---|---|---|
| range-normalised (the artifact) | **−0.232** | **−60.4** |
| ATR-normalised (correct) | **+0.110** | **+28.7** |

Opposite signs, both at enormous t. A t-statistic says nothing about
whether a test is well posed, and this is the cleanest demonstration of
that the programme has produced. Both are kept in the atlas, the first
labelled as the artifact it is.

**The permutation control could not have passed.** It ran at eight
draws, where the smallest attainable p-value is 1/9 = 0.111, so no
result could clear 0.05 however real. It duly reported Hypothesis F's
genuine magnitude gain as refuted. The floor is now forty draws.
## 5. Phase 2 — thirty minutes at one second instead of five

The brief asks whether ORB is the surface of a process visible at finer
resolution. The one-second archive answers it directly, because the
comparison can be made to hold everything else fixed.

**The design.** The baseline is not P818's feature set. It is *the same
thirty minutes, on the same sessions, from the same tape*, aggregated
into six five-minute candles — ten variables computable from six OHLCV
bars and nothing else. Against it stands the one-second view of the
identical window: eighteen variables that need the finer tape. Any
difference is therefore resolution and nothing else — not a different
window, not a different sample, not a different instrument set.

| | |
|---|---|
| instruments | ES.F, NQ.F, GC.F, SI.F, SPY, QQQ |
| sessions with a complete one-second opening range | **1,186** |
| history | CME from 2025-09-19, ETFs from 2026-04-27 |

That history is about one year at its longest. Nothing in this section
can be walk-forward validated across a regime change, and no claim here
should be carried at the weight of a ten-year result.

### 5.1 A defect found by the size of its own answer

The first run reported that the opening drive predicted session
direction at ρ = +0.228, close location at +0.236, and VWAP position at
+0.216, all at t above 8. Three correlations of that size on a
directional target, after everything P818 established, is not a
discovery — it is a bug with good manners.

The target was anchored on the **midpoint** of the opening range. Write
the move out and the reason is immediate:

    (P₁₁:₀₀ − mid)/w  =  (P₁₁:₀₀ − c_OR)/w  +  (c_OR − mid)/w

and the second term *is* close location, minus a half. A midpoint-
anchored target contains close location as an additive component with a
coefficient of one, before any market behaviour whatever. Re-anchored
on the range's close — the last price actually observed, which is what
the main panel already used — the three collapse:

| feature | mid-anchored | **close-anchored** |
|---|---|---|
| `sec_close_location` | +0.236 (t = 8.34) | **+0.010 (t = 0.35)** |
| `sec_drive` | +0.228 (t = 8.06) | **+0.036 (t = 1.22)** |
| `sec_vwap_position` | +0.216 (t = 7.62) | **+0.002 (t = 0.05)** |
| `proxy_tick_signed_ratio` | +0.101 (t = 3.51) | **−0.022 (t = −0.77)** |

The last line is the one worth keeping. The tick-rule proxy — the
closest thing this data has to order flow — appeared to carry real
directional information and carries none. Both columns are in the
atlas, the first labelled as the artifact.

This is the second time in P819 that a target and a predictor shared a
term (§4.2 was the first). The lesson is the same both times and it is
not about carelessness: **a large t-statistic is evidence about a
well-posed test and says nothing about whether the test is well posed.**

### 5.2 What one second actually adds

| target | five-minute IC | **one-second IC** | gain | null p95 | p |
|---|---|---|---|---|---|
| magnitude | +0.0371 | **+0.0855** | **+0.0484** | +0.0250 | **0.010** |
| ORB's own R | −0.0228 | **+0.0806** | **+0.1034** | +0.0620 | **0.005** |
| **direction** | +0.0651 | **+0.0190** | **−0.0461** | +0.0191 | 0.93 |

Two hundred shuffle draws, not the forty-draw floor — at forty the
smallest attainable p is 1/41 = 0.024, so a result reported at 0.024
is the floor rather than a measurement.

The finer tape **adds** information about how far price will go and
**subtracts** information about which way. This is the same result as
§4, reached from different data by a different route, and it is the
third independent time P819 has landed on it.

Univariately the surviving variables are all magnitude variables:
rotation count ρ = +0.147 (t = 5.12), trade density +0.135 (t = 4.70),
absorption proxy −0.090 (t = −3.12). Not one variable predicts
direction at t above 3 once the anchoring is right.

### 5.3 Whether it is worth money, which is a different question

The statistics clear their controls. The economics do not follow.

| | |
|---|---|
| out-of-sample IC on the ORB outcome | **+0.0806** over 786 sessions |
| top quartile | **+0.1040 R**, t = **+1.25** |
| bottom quartile | −0.1085 R |
| spread | +0.2124 R, t = **+1.85** |
| all sessions | −0.0082 R |

**Neither the spread nor the traded quartile reaches significance.** A
p-value of 0.005 on an information coefficient and a t of 1.25 on the
money are not in conflict: ranking 786 sessions slightly better than
chance is easy to detect and hard to monetise.

Cost closes what is left. The burden identity gives the R lost per
basis point of round-trip cost as entry / stop width / 10⁴:

| | ES.F | NQ.F | GC.F | SI.F | SPY | QQQ | mean |
|---|---|---|---|---|---|---|---|
| R per basis point | 0.070 | 0.047 | 0.025 | 0.011 | 0.074 | 0.044 | **0.045** |

The top quartile's +0.1040 R is **gone at 2.30 basis points** of
round-trip cost. One ES tick is 0.37 bp at these prices, so a crossed
spread each way plus commission is most of the budget.

And it is one instrument deep. Refitting with each instrument held out:

| held out | IC | top quartile |
|---|---|---|
| ES.F | +0.105 | +0.254 R |
| NQ.F | +0.104 | +0.187 R |
| GC.F | +0.053 | +0.218 R |
| QQQ | +0.088 | +0.083 R |
| SPY | +0.066 | +0.063 R |
| SI.F | +0.043 | **+0.037 R** |

Dropping one of six instruments moves the headline by a factor of
seven. A result that unstable on a leave-one-out is a result about a
handful of sessions.

**Phase 2's verdict: one-second resolution carries real, controlled,
statistically detectable information about magnitude, and no
deployable edge.**

### 5.4 One thing the finer tape settles outright

Across all 1,186 sessions, resolving the reference rule second by
second, the number of trades in which the stop and the target were both
touched **inside the same second** was **zero**.

Every simulator in this programme has carried an assumption about what
to do when a bar straddles both barriers, and P809 spent a phase on it.
At one-second resolution on these six instruments the case does not
arise, so the assumption has no influence on any result computed here.
That is a small finding and an unusually clean one: a modelling choice
retired by measurement rather than by argument.
## 6. Phase 3, second half — the upstream test, which the verdict turns on

Everything so far has tested one mechanism at a time. This section asks
the brief's question directly and without a mechanism: **give a model
everything that is knowable at 10:00 and see how much of the rest of
the session it can call.**

| | |
|---|---|
| sessions in the panel | 71,802 |
| causal features at 80%+ coverage | 64 |
| columns after one-hot encoding | 91 |
| rows carrying 90%+ of the vector | 60,609 |
| rows scored out of sample | **54,609** |

A ridge model on an expanding origin. Standardisation is fixed on the
first training block; no block predicts itself; nothing sees a later
block. Features are percentile-ranked inside each instrument, because
raw scales across this panel encode instrument identity rather than
market state.

### 6.1 The four targets

| what is being predicted | out-of-sample IC | shuffled target | shuffled features |
|---|---|---|---|
| **direction** of the rest of the session | **+0.0061** | p = 0.091 | p = 0.364 |
| **magnitude** of that move | **+0.2577** | — | — |
| **maximum favourable excursion** | **+0.4826** | — | — |
| ORB's own R | +0.0326 | — | — |

Read the first row and the last three together, because that contrast
is the finding.

**On direction, the entire causal feature set is indistinguishable from
noise.** Sixty-four variables, ninety-one columns, fifty-four thousand
out-of-sample sessions, ten years, thirty-seven instruments — an
information coefficient of +0.0061 that fails both of its controls. Not
"a weak edge". The shuffled-feature control puts it at p = 0.36, which
means a model handed the *same columns in the wrong order* does about
as well.

**On magnitude and excursion, the same feature set is strongly
informative**, at +0.26 and +0.48.

### 6.2 Half the magnitude result was arithmetic, and half was not

An information coefficient of +0.48 on any financial target deserves
suspicion, and here there is a specific reason for it. The magnitude
targets are normalised by *this session's own opening range*, and that
range is an **observed input** — `vol_expansion` is the same range
divided by a trailing median. A model can score on a ratio by
predicting its denominator, which it was told.

The trailing median makes the separation exact rather than approximate:

    y_abs x vol_expansion = (|move| / w) x (w / med) = |move| / med

and `med` is a median of *earlier* sessions, so the rewritten target has
no per-session denominator left to predict.

| | IC |
|---|---|
| magnitude, as published | +0.2570 |
| magnitude over a trailing constant instead | +0.2031 |
| **the denominator on its own** | **+0.9963** |
| magnitude, width-derived inputs removed | +0.1779 |
| **magnitude, both corrections** | **+0.1252** |
| excursion, as published | +0.4811 |
| **excursion, both corrections** | **+0.2413** |

The third row is the control that proves the mechanism is real: the
model reconstructs the denominator at an IC of **0.9963**, essentially
perfectly, because one of its inputs is that quantity.

And yet the magnitude result survives. Correcting both the target and
the inputs takes +0.2570 to **+0.1252** and +0.4811 to **+0.2413** —
roughly half of each. So about half of the published magnitude figure
was the model dividing by a number it had been given, and about half is
genuine knowledge of how far price is going to travel. Both halves are
reported; neither is quietly dropped.

### 6.3 What the directional knowledge is worth, which is nothing

An information coefficient is a statement about ordering. The decile
spread is the statement about money: take the tenth of sessions the
model most wanted, the tenth it least wanted, and look at what
actually happened.

| target | top decile | bottom | **spread** | ORB's R, top | ORB's R, bottom |
|---|---|---|---|---|---|
| **direction** | −0.0388 | −0.0323 | **−0.0065** | −0.0285 | +0.0202 |
| magnitude | +2.1629 | +0.8153 | **+1.3477** | −0.0624 | +0.0146 |
| excursion | +3.6096 | +1.2880 | **+2.3216** | −0.0455 | +0.0264 |
| ORB's own R | +0.0545 | −0.0765 | **+0.1310** | +0.0545 | −0.0765 |

**The directional spread is −0.0065 — the wrong sign.** Sorting 54,609
sessions by how much the model wanted them to rise produces a set that
fell slightly more than the set it wanted to fall. For scale, P818's
best anchor effect was +0.0061 R and did not survive its family-wise
correction; a single basis point of round-trip cost is worth several
times this on most of the panel.

This test was run twice on two estimators — one rebuilding the
cross-product matrix per block, one accumulating it — and the
information coefficients agree to four decimals (+0.0061 both times)
while the directional decile spread comes out **+0.0067 on one and
−0.0065 on the other**. That disagreement is not a defect in either
estimator. A quantity whose sign depends on an implementation detail
that leaves every other number unchanged is a quantity that is zero,
and this is the cleanest demonstration of it the milestone has.

Two further rows are worth a sentence each. **ORB performs worse in
the sessions the magnitude model liked most** (−0.0624 against
+0.0146), which §8.4 takes up. And the model predicting ORB's own R
directly achieves a decile spread of **+0.1310 R** — the one place in
this table where the auction information translates into something
that looks like money, and the thing §7 and §8 are about.

### 6.3.1 The one tuning constant, reported rather than hidden

| ridge penalty | IC on direction | IC on magnitude |
|---|---|---|
| 1 | +0.0060 | +0.2576 |
| 3 | +0.0060 | +0.2576 |
| 10 (used throughout) | +0.0061 | +0.2577 |

Flat. Neither conclusion depends on the regularisation.

### 6.4 What this settles

The brief asks what information exists before, during and after the
opening auction that ORB fails to capture. On this panel the answer
divides cleanly:

**Information about direction: there is essentially none to capture,
and ORB's failure to capture it is therefore not a defect in ORB.** An
opening-range breakout that called direction perfectly would be an
extraordinary strategy; the reason no version of it works is that the
directional information is not there to be had. Ten years and 54,609
sessions say so at an IC of +0.0061 failing both controls.

**Information about magnitude: there is a great deal, and ORB captures
almost none of it** — the rule's own R scores +0.0326 while a magnitude
model on the same rows scores +0.1252 after every correction.

That is the shape of the whole finding, and it is why §8 has to ask
whether anything can be built on the half that exists.
## 7. Phases 4 and 5 — the one legitimate use of magnitude information

Direction is unpredictable (§6) and magnitude is predictable (§4, §5,
§6). There is exactly one way a directional rule can use magnitude
information without pretending it is directional: let the rule choose
the side, and use the model to decide **whether to take the signal at
all**. That is meta-labelling, and it is Phase 4.

Before the result, the objective had to be built. Every milestone in
this programme has been told to maximise P(pass) × P(reach first
withdrawal) and has reported expectancy instead, because expectancy is
one number and a payout probability needs a barrier simulator. P819
adds `payout.py`: two firm geometries from P814's rulebook survey, a
block bootstrap over **calendar days** so a day on which four
instruments stopped out counts as one bad day rather than four
independent draws, and a second stage simulated only on the paths that
cleared the first, so the product is a joint probability rather than
two marginals multiplied.

### 7.1 The result, and the control that makes it mean something

| arm | trades kept | gross R | t | net R | t |
|---|---|---|---|---|---|
| **no filter** | 60,609 | **+0.00056** | +0.12 | **−0.05443** | −11.53 |
| model, top 25% | 11,966 | **+0.06010** | +5.87 | **+0.02138** | +2.09 |
| model, top 10% | 4,997 | **+0.08563** | +5.48 | **+0.05033** | +3.22 |

Note the first row before anything else. **Unfiltered, across 60,609
trades, the reference rule's gross outcome is +0.00056 R at t = 0.12 —
indistinguishable from zero** — and its net outcome is −0.054 R because
cost is charged against no edge at all. That is the honest baseline
this milestone starts from.

A filter that trades less is a different strategy, so every filtered
arm is matched against a **random filter taking the same number of
trades on the same calendar**:

| arm | selected | random, same size |
|---|---|---|
| top 75% | −0.02146 | −0.04706 |
| top 50% | −0.00450 | −0.04508 |
| top 25% | **+0.02138** | −0.04504 |
| top 10% | **+0.05033** | −0.04608 |

The random control sits at −0.045 whatever its size. Trading less does
not do this; selecting does.

### 7.2 A suspicion, tested, and wrong

The meta-model scored an out-of-sample IC of **+0.1296** on the net
outcome against **+0.0390** on the gross one. A fourfold gap between
net and gross is suspicious in a specific way, because the two differ
by exactly one term:

    y_net = y_gross − c × burden,    burden = entry / stop width / 10⁴

`burden` is not a market quantity — it is arithmetic on two numbers the
model can read. A model that learns nothing about which trades *win*
can still score on the net outcome by learning which are *cheap*. This
is the §6.2 trap in a new place, and the implied cost per trade turns
out to vary sixfold across the panel (10th percentile 0.018 R, 90th
0.104 R), which is more than enough room for it.

Three arms separate the readings:

| filter, top 25% | gross R | t | net R | t | mean cost |
|---|---|---|---|---|---|
| model trained on **net** | +0.06010 | +5.87 | +0.02138 | +2.09 | 0.0387 |
| model trained on **gross** | **+0.06698** | **+6.23** | +0.02091 | +1.94 | 0.0461 |
| **no model** — keep the cheapest | +0.02515 | +2.89 | +0.00520 | +0.60 | 0.0200 |
| unfiltered | +0.00056 | +0.12 | −0.05443 | −11.53 | 0.0550 |

**The suspicion is refuted.** A model trained on the gross outcome —
which contains no cost term to find — selects at +0.06698 gross, t =
6.23, and does so on trades that are *more expensive* than the ones the
net-trained model picks. The selection is about the trades, not their
price. The naive cost filter is the control that shows the difference:
ranking by burden alone gets net +0.00520 at t = 0.60, which is
nothing.

I raised the objection, built the test that would have proved it, and
it came back against me. Both halves are on the record because the
test is what makes the conclusion worth anything.

### 7.3 In the objective the programme actually cares about

| arm | trades | daily R | P(pass) | P(breach) | P(expire) | **P(payout)** |
|---|---|---|---|---|---|---|
| unfiltered | 48,609 | −1.1331 | 0.325 | 0.675 | 0.000 | **0.126** |
| random, same size | 11,666 | −0.3148 | 0.312 | 0.688 | 0.000 | **0.116** |
| **meta-filtered top 25%** | 11,666 | **+0.1449** | **0.493** | 0.307 | 0.200 | **0.346** |

FTMO-style geometry, each arm at its own best risk fraction.

Look at the risk the optimiser chooses and at the expiry column,
because together they diagnose the arms better than the headline does.
The two negative-expectancy arms are pushed to the **highest** risk in
the grid and **never expire**: with a negative mean, variance is the
only route to a profit target, so the optimiser gambles and the account
breaches. The filtered arm is pushed to the **lowest** risk in the grid
and expires a fifth of the time — the signature of a book that does not
need luck and needs to survive. That contrast is the simulator
behaving correctly, and it is the clearest evidence in this milestone
that the filtered arm is a different kind of object from the others.

### 7.4 Phase 5 — the portfolio, and a curse I walked into

The first portfolio run built books from the instruments with the most
trades and found all of them breaching. That is a true statement about
a bad book rather than an answer: the deepest instrument carries a net
outcome of −0.19 R against the panel's −0.054, so "one instrument" was
a bad instrument rather than a small book.

The second run built books from the filtered trades **ordered by their
own realised net outcome**, and produced this:

| book | FTMO P(payout) |
|---|---|
| 1 instrument | 0.953 |
| 2 instruments | 0.911 |
| 4 instruments | 0.777 |
| 8 instruments | 0.670 |
| 28 instruments | 0.348 |

A payout probability of 0.953 is not a finding, it is a definition: a
book of one ordered by realised outcome *is* the best instrument in
hindsight, and a curve that starts there can only fall. The monotone
decline is the winner's curse drawn as a graph. It is reported because
the shape is instructive and it is not used for anything.

The breadth question asked without the curse — books of each size drawn
at random and averaged — is in §8, alongside the destruction battery,
because by this point the filter is the only positive result in the
milestone and everything else waits on whether it survives.
## 8. Phase 6 — attempted destruction of the one thing that worked

By this point the milestone has one positive result: selecting the top
quartile of ORB signals by a causal model turns a gross outcome of
+0.00056 R (t = 0.12, nothing) into +0.06698 R (t = 6.23), and a payout
probability of 0.126 into 0.346. The brief's rule is that nothing
survives because it is profitable, so this is the battery aimed at it.

### 8.1 Leave one year out

Refit and re-select with each calendar year removed. A result carried
by one era dies here.

| year removed | kept | gross R | t | net R | t |
|---|---|---|---|---|---|
| 2016 | 10,657 | +0.05230 | +4.75 | +0.00975 | +0.88 |
| 2017 | 10,068 | +0.05046 | +4.39 | +0.00703 | +0.61 |
| 2018 | 10,419 | +0.06318 | +5.60 | +0.02021 | +1.79 |
| 2019 | 10,323 | +0.06088 | +5.38 | +0.01829 | +1.61 |
| 2020 | 10,287 | +0.07435 | +6.49 | +0.02883 | **+2.51** |
| 2021 | 10,288 | +0.06101 | +5.31 | +0.01460 | +1.27 |
| 2022 | 10,240 | +0.06094 | +5.35 | +0.01268 | +1.11 |
| 2023 | 10,119 | +0.04854 | +4.25 | +0.00126 | +0.11 |
| 2024 | 10,090 | +0.05316 | +4.61 | +0.00664 | +0.58 |
| 2025 | 10,036 | +0.05208 | +4.51 | +0.00494 | +0.43 |
| 2026 | 10,402 | +0.06918 | +6.06 | +0.02250 | +1.97 |

### 8.2 Leave one instrument out

The ten deepest instruments in the panel are all currency pairs, which
is itself worth knowing: depth here means FX, and P818 measured FX as
significantly *negative* for the reference rule.

| removed | kept | gross R | t | net R | t |
|---|---|---|---|---|---|
| EUR/GBP | 11,009 | +0.05420 | +4.93 | +0.00872 | +0.79 |
| USD/CHF | 10,914 | +0.05333 | +4.84 | +0.00827 | +0.75 |
| EUR/JPY | 10,947 | +0.05607 | +5.08 | +0.01207 | +1.09 |
| EUR/CHF | 10,907 | +0.06760 | +6.06 | +0.02327 | **+2.09** |
| AUD/USD | 11,012 | +0.05195 | +4.73 | +0.00742 | +0.68 |
| GBP/USD | 10,897 | +0.05580 | +5.05 | +0.01046 | +0.95 |
| USD/CAD | 11,002 | +0.05626 | +5.12 | +0.01269 | +1.15 |
| EUR/USD | 10,938 | +0.06104 | +5.52 | +0.01555 | +1.40 |
| AUD/JPY | 10,953 | +0.05836 | +5.29 | +0.01425 | +1.29 |
| GBP/JPY | 10,973 | +0.05170 | +4.70 | +0.00792 | +0.72 |

### 8.3 What the battery actually shows, which is two different things

Read the gross column and the net column separately, because they do
not tell the same story and the difference between them *is* the
finding.

**The gross selection is as robust as anything this programme has
produced.** Across twenty-one leave-one-out refits — every calendar
year, every one of the deepest instruments — the gross outcome of the
selected quartile never falls below +0.0485 R and its t-statistic never
falls below **+4.25**. Not one removal breaks it. After ten milestones
of findings that evaporated when a year or an instrument was taken
away, this one does not.

**The net edge is not robust at all.** The same twenty-one refits put
the net t-statistic above 2 exactly twice. It ranges from +0.11 to
+2.51 and sits below 1 in nine of them.

The gap between those two columns is cost, and it is not close:
selection produces about +0.066 R and cost removes about +0.046 R of
it, leaving roughly a third. The selected quartile's gross result
would need to survive a **1.45×** multiple of the cost already charged
before net reached zero — +0.06698 R of selection against +0.04607 R
of friction. That sounds like headroom until you notice the assumed
cost is itself the optimistic end of what these instruments trade at.

**So the binding constraint is not the signal. It is the friction.**
That is a different problem from the one nine previous milestones have
been solving, and it has a different solution: not better features,
but cheaper execution or a wider stop. A finding that is robust gross
and fragile net is a finding about the broker, not about the market.

### 8.4 Phase 6 — trying to kill ORB, and a hypothesis of mine that died

The upstream test left a loose end that looked like the mechanism. The
magnitude model separates sessions enormously, and ORB's realised R
across those deciles ran the wrong way for a breakout strategy. That
suggested a falsifiable claim: **the filter works by avoiding
high-magnitude sessions.**

First, the separation is real. Sorting sessions by out-of-sample
predicted magnitude, with the quartile cut taken from the previous
block:

| predicted magnitude | n | realised abs. move | ORB gross | t | ORB net |
|---|---|---|---|---|---|
| lowest quartile | 11,371 | 0.889 | **+0.01789** | +2.00 | −0.01225 |
| 2nd | 11,317 | 1.106 | +0.00183 | +0.18 | −0.04352 |
| 3rd | 10,924 | 1.349 | −0.00432 | −0.37 | −0.06179 |
| highest quartile | 10,997 | **1.774** | +0.00471 | +0.38 | −0.07111 |

The realised move doubles from the lowest quartile to the highest, out
of sample, which is the magnitude finding of §6 shown as a sort rather
than as a correlation. And the **net** column falls monotonically
across all four — because a session that moves far relative to its
opening range has a narrow range relative to its price, and the cost
burden is exactly that ratio. Even here, most of the ordering is
friction.

**But the hypothesis was wrong.** If the meta-filter worked by dodging
big sessions, its picks would concentrate in the low-magnitude
quartile. They do not:

| magnitude quartile | share taken by the filter |
|---|---|
| lowest | 22.9% |
| 2nd | 25.6% |
| 3rd | 26.8% |
| highest | **29.5%** |

Near-flat, and if anything tilted *towards* the biggest sessions. The
filter is using something other than predicted magnitude, and I do not
know what it is. That is the honest state of it.

Then the two alternative rules the data suggested, run rather than
argued about:

| rule | n | gross | t | net | t |
|---|---|---|---|---|---|
| reference ORB, every signal | 48,609 | +0.00299 | +0.57 | −0.05035 | −9.64 |
| **fade** — take the opposite side | 48,609 | −0.00299 | −0.57 | −0.05634 | −10.80 |
| ORB, lowest magnitude quartile only | 11,371 | +0.01789 | +2.00 | −0.01225 | −1.37 |
| fade, highest magnitude quartile | 10,997 | −0.00471 | −0.38 | −0.08053 | −6.47 |

**Nothing beats the meta-filter, and nothing kills ORB.** Fading is
the mirror image and loses by the cost of trading twice. The
low-magnitude filter is real but weak — +0.018 gross at t = 2.00
against the meta-filter's +0.067 at t = 6.23 — and still net negative.

### 8.5 A trap in the objective itself

One row of that table deserves its own warning. The fade rule has a
**worse** net outcome than the reference rule (−0.0563 against
−0.0504) and a **higher** payout probability (0.206 against 0.123).

That is not an error. When a book has negative expectancy, the only
route to a profit target is a lucky run, so the risk optimiser selects
maximum variance and the strategy with the fatter tails wins the
comparison. P(payout) is the right objective for a book that might
work and a misleading one for a book that does not.

This matters because P(payout) is the objective the programme has been
given. It needs a guard, and the guard is simple: **a payout
probability is only meaningful once the arm's net expectancy is
positive with a standard error behind it.** By that test exactly one
arm in this milestone qualifies, and §8.3 has already shown that its
own net significance does not survive leave-one-out.

### 8.6 The placebo, which sets the scale

The identical pipeline with the training targets permuted. The model
still fits, still ranks, still selects a quartile; it just cannot know
anything. Whatever the placebo reproduces was machinery.

| draw | kept | gross | t | net |
|---|---|---|---|---|
| 0 | 10,362 | +0.01647 | +1.49 | −0.03497 |
| 1 | 10,769 | −0.01505 | −1.32 | −0.07740 |
| 2 | 10,435 | **+0.02803** | **+2.53** | −0.02049 |
| 3 | 10,777 | −0.00795 | −0.72 | −0.05931 |
| 4 | 10,726 | −0.00024 | −0.02 | −0.04767 |
| 5 | 10,753 | −0.00145 | −0.13 | −0.05205 |

Draw 2 is why this test is worth running. **The pipeline manufactures
+0.028 R at t = 2.53 out of permuted targets** — fit a ridge on
ninety-one columns, rank, take a quartile, and one time in six you get
something that would pass a naive significance check. Any result in
this family below about +0.03 R should not be believed.

The real selection is **+0.06698 R**, more than twice the largest
placebo draw and outside the range entirely. It clears, and now the
scale it has to clear is a measured quantity rather than an assumption.

### 8.7 Breadth, without the curse

Books of each size drawn at **random** and averaged over eight draws,
which removes the hindsight ordering of §7.4:

| instruments | mean daily R | FTMO P(payout) | Topstep P(payout) |
|---|---|---|---|
| 1 | −0.0344 | 0.328 | **0.127** |
| 2 | +0.0111 | 0.387 | 0.100 |
| 4 | +0.0409 | 0.379 | 0.092 |
| 8 | +0.0953 | 0.380 | 0.078 |
| 16 | +0.0740 | 0.340 | 0.062 |
| 28 (all) | +0.1449 | 0.354 | **0.074** |

Two different answers from the same rows, and the difference is the
drawdown rule.

**Under a static drawdown, breadth does nothing.** FTMO's payout
probability runs 0.328, 0.387, 0.379, 0.380, 0.340, 0.354 — flat
inside the noise of eight draws, while mean daily return rises
fourfold. All the extra return goes into extra size against the same
barrier.

**Under a trailing drawdown, breadth actively hurts**, monotonically,
0.127 down to 0.062 at sixteen instruments. A trailing limit measures
from the equity peak, so it punishes the *path* rather than the
terminal balance, and more instruments means more chances to be below
a recent high on any given day.

This is the answer to Phase 5 and it is not the intuitive one.
Diversification is good for a Sharpe ratio and irrelevant-to-harmful
for a prop evaluation, because an evaluation is a barrier problem and
a barrier does not care about variance per unit of return — it cares
about the shape of the path that gets there.

### 8.8 The selected quartile, year by year

| year | kept | gross | t | net | t |
|---|---|---|---|---|---|
| 2019 | 908 | +0.08523 | +2.09 | +0.00719 | +0.18 |
| 2020 | 1,607 | +0.03337 | +1.12 | −0.02387 | −0.80 |
| 2021 | 1,044 | +0.02003 | +0.60 | −0.02610 | −0.78 |
| 2022 | 1,431 | +0.05735 | +1.87 | +0.02264 | +0.74 |
| 2023 | 1,895 | +0.09616 | +3.58 | +0.05562 | **+2.07** |
| 2024 | 1,831 | +0.07148 | +2.67 | +0.02792 | +1.04 |
| 2025 | 1,686 | +0.10234 | +3.62 | +0.06179 | **+2.19** |
| 2026 | 1,264 | +0.04882 | +1.53 | +0.00785 | +0.25 |

Gross positive in **8 of 8** years; net positive in **6 of 8** and
significant in 2. The scoring window starts in 2019 because the first
twelve thousand trades are consumed by the initial training block.

The one encouraging pattern in the milestone is in the last four rows:
2023 and 2025 are the two strongest years and 2024 is third. If that
is real it would mean the selection is strengthening rather than
decaying, which is the opposite of what every edge in this programme
has done. Four years is not enough to claim it, and it is written
down here so that a later milestone can check it against data that
does not exist yet.
## 9. Phase 7 — where the edge is, as an identity

Three terms, each measured on the same rows over the same rolling
origin, so they add to the net outcome exactly rather than
approximately:

    net  =  gross base  +  selection  −  cost

| term | R | what it is |
|---|---|---|
| gross base, every signal | **+0.00056** (t = 0.12) | the breakout itself |
| selection | **+0.06642** | choosing which quarter of them to take |
| cost on the selected quarter | **−0.04607** | friction, already charged |
| **net** | **+0.02091** (t = 1.94) | what is left |

**The breakout contributes nothing.** Across 60,609 trades its gross
outcome is statistically indistinguishable from zero. Every unit of
measured edge in this milestone comes from selection, and friction
removes 69% of it.

That is a different decomposition from the one nine milestones have
been implicitly assuming. The programme has treated ORB as an edge
with a cost problem. On this measurement it is a **cost problem with a
selection edge attached**, and the breakout is the delivery mechanism
rather than the source.

### 9.1 Which families the selection draws on

P818's holdout attribution, re-measured on the corrected tape (§3.3):

| family | corrected spread |
|---|---|
| volatility | **0.0712** |
| calendar | 0.0402 |
| overnight | 0.0333 |
| microstructure | 0.0302 |
| liquidity | 0.0208 |

Volatility leads and liquidity is last, which is the reverse of what
P818 published before the leak was corrected. The spread between the
strongest and weakest family is now a factor of three rather than
fourteen — no family dominates, which is consistent with a selection
that §8.4 showed is not reducible to any single predicted quantity.

### 9.2 What the one-second layer adds to the identity

One second of resolution contributes **+0.0484** to the magnitude
information coefficient (p = 0.010) and **−0.0461** to the directional
one. In the terms above it can only act through the selection term,
and only on the six instruments and ~250 sessions where the data
exists. It is not part of the deployable identity today and is
recorded so that a later milestone with three years of one-second
history can test whether it becomes so.

---

## 10. Phase 8 — governance

Every rule below monitors a quantity this milestone measured and found
fragile. None is a generic risk limit, and the second list matters as
much as the first.

### 10.1 Monitor

| quantity | baseline | kill if | why this one |
|---|---|---|---|
| **gross R of the selected quartile** | +0.06698 (t = 6.23) | trailing 250 trades below zero | the selection is the entire edge; the breakout contributes +0.00056 at t = 0.12 |
| **realised round-trip cost in R** | 0.04607 assumed | realised exceeds assumed by 1.45× | that multiple is exactly where net reaches zero, and cost is the binding constraint |
| **out-of-sample IC of the filter on gross R** | +0.0390 | trailing 2,000 trades below zero | the filter is the deployable object, not the rule |
| **share of years net positive** | 6 of 8 | two consecutive years net negative | measured directly, §8.8 |
| **realised fill quality against assumed** | — | any persistent adverse gap | the only quantity no backtest can produce, and the one the verdict hinges on |

### 10.2 Do not monitor

| quantity | why not |
|---|---|
| **directional hit rate** | the full causal feature set predicts direction at IC +0.0061 and fails both controls. There is no directional signal to degrade, so a fall in hit rate carries no information and will generate false alarms. |
| **P(payout) on a negative-expectancy arm** | §8.5: when a book's expectancy is negative the risk optimiser selects maximum variance, and a *worse* strategy can score a *higher* payout probability. The fade rule does exactly this. P(payout) is only meaningful once net expectancy is positive with a standard error behind it. |
| **portfolio breadth as a diversification benefit** | §8.7: under a static drawdown breadth does nothing; under a trailing drawdown it monotonically hurts. Adding instruments to improve a Sharpe ratio will make the evaluation harder to pass. |

### 10.3 The one thing to check before any capital

The verdict is C because cost eats the edge. Every route out of C
runs through friction, and friction is the one quantity in this whole
milestone that was **assumed rather than measured**: the panel's
burden comes from an identity, not from fills.

So the single highest-value next measurement is not a feature, a
model, or a longer history. It is **a live test at minimum size whose
only purpose is to measure realised round-trip cost against the
assumed 0.04607 R**, on the instruments the filter actually selects.
If realised cost comes in below assumed, verdict C moves toward A on
evidence rather than on hope. If it comes in above, the programme has
its answer and should stop paying for features.
## 11. The verdict

The brief permits exactly four, and requires one.

> **(C) The auction contains information, but the information is not
> economically tradeable.**

### 9.1 Why C and not the others

**Not (A), a superior auction-based edge exists.** The best object
this milestone produced is not a new strategy but a filter on the old
one, and its *net* outcome is +0.0209 R at t = 1.94 — below the
threshold it would have to clear. Twenty-one leave-one-out refits put
that net t above 2 exactly twice. Nothing here is a superior edge.

**Not (B), ORB captures nearly all the available information.** This
is refuted decisively rather than narrowly. Across 60,609 trades the
reference rule's gross outcome is **+0.00056 R at t = 0.12** — it
captures nothing at all — while a model on the same rows at the same
moment predicts session magnitude at an out-of-sample IC of **+0.1252
after every correction**, and a selection built on it produces
+0.06698 R at t = 6.23. ORB does not capture nearly all of the
information. It captures approximately none of it.

**Not (D), terminate the programme.** Terminating would discard a
result that is, by this programme's own standards, unusually solid.
The gross selection survives every one of twenty-one leave-one-out
refits with t never below +4.25. After ten milestones of findings that
evaporated when a year or an instrument was removed, this one does
not. That is worth keeping.

**C, because the gap between those last two paragraphs is friction and
nothing else.** Selection produces about +0.066 R; cost removes about
+0.046 R of it. The information is real, robust and measurable, and it
is not currently worth money.

### 9.2 The brief's primary question, answered

> *What information exists before, during, and immediately after the
> opening auction that ORB fails to capture?*

**Magnitude information, and only magnitude information.**

| | out-of-sample IC |
|---|---|
| direction of the rest of the session | **+0.0061**, failing both controls |
| magnitude of that move | **+0.1252** after correcting target and inputs |
| maximum favourable excursion | **+0.2413** after the same corrections |

Three independent routes reached this and none was looking for it: six
pre-registered hypotheses of which every survivor predicted magnitude
(§4); a one-second tape that added to magnitude at p = 0.010 and
*subtracted* from direction (§5); and the full causal feature set,
which on direction cannot be distinguished from the same columns in the
wrong order (§6).

The directional finding is the more important half and the easier to
misread. It is not that this feature set fails to find the directional
signal. **On this panel, at this moment, there is no directional
signal to find** — and an opening-range breakout's inability to predict
direction is therefore not a defect in ORB. It is a property of the
market at 10:00.

### 9.3 What follows, which is a different problem from the one we had

The binding constraint is not the signal. It is the friction. Nine
milestones have searched for better features; this one says the search
was aimed at the wrong term.

A finding that is robust gross and fragile net has three routes out,
in order of how much evidence supports them:

1. **Cheaper execution.** Net reaches zero at 1.73× the cost already
   charged, and the assumed cost is the optimistic end of what these
   instruments trade at. The panel's implied burden varies sixfold
   across instruments, so instrument choice alone is a large lever —
   and unlike an edge, a spread is something you can shop for.
2. **A wider stop.** Burden is entry ÷ stop width ÷ 10⁴, so the cost
   in R falls with the stop. P814 established that the exit maximising
   expectancy is not the exit maximising pass rate; this adds that
   neither is the exit minimising friction, and the three should be
   optimised together rather than in sequence.
3. **A live test at minimum size.** The selection is the deployable
   object, not the rule. It should be validated on the one thing no
   backtest provides — realised fills — before any capital decision,
   because the whole question is now whether real cost matches assumed
   cost.

### 9.4 What this milestone got wrong, collected

Four defects were found by running the tests, not by inspecting the
code, and each is in the record with its correction:

| | found by | cost if unnoticed |
|---|---|---|
| **the overnight leak** (§2) | an IC of +0.70 on direction | two of P818's three headline survivors, and a reversed attribution |
| **the volatility artifact** (§4.2) | the sign flipping under renormalisation | ρ = −0.232 at t = −60.4, reported backwards |
| **the midpoint anchor** (§5.1) | three directional ρ above 0.21 | a false directional finding in the one-second layer |
| **the ratio denominator** (§6.2) | net IC four times gross IC | half the magnitude headline |

They share one shape: **a quantity appearing on both sides of a
comparison.** Three of the four were caught because the answer was too
large, which is the only reason any of them were caught at all. A
t-statistic is evidence about a well-posed test and says nothing about
whether the test is well posed — that sentence is the most portable
thing P819 produced.

One hypothesis of my own also died on contact (§8.4): the filter is
not avoiding high-magnitude sessions, and I still cannot say what it
is doing.
