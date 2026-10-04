# P820 — Expansion intelligence, friction reality, and the search for monetisable information

**Published report:** https://claude.ai/artifact/JiUAf89EmWQc8t3fiSfE9C

**The question.** P819 ended on verdict C: the auction contains
information and the information is not economically tradeable. It said
the binding constraint was friction, and that friction was the one
quantity in the milestone never measured. P820 measures it, and asks
whether the surviving information can be turned into a payout.

**Three things changed.**

1. **Friction is roughly half what P819 assumed** — at a wide stop,
   0.019 to 0.033 R against the assumed 0.046. Measured from trade
   prints, not guessed.
2. **A structure exists whose outcome rises with predicted magnitude**,
   where the reference rule's falls. The information is convertible.
3. **It still does not pay.** The structure that converts the
   information best pays more friction than the information is worth,
   and the one that pays least converts it worst. Net on measured
   costs is +0.011 R at t = 1.43.

**One thing did not change.** Direction remains unknowable, now
measured a fourth way: the full causal feature set reduces the entropy
of session direction by **0.02%** and explains **0.0000** of its
out-of-sample variance.

---

## 1. Phase 1 — six aspects of an outcome, and which are knowable

The brief asks for the surviving information to be decomposed into six
aspects. They are defined separately in `targets.py` because they are
not one quantity in six costumes — range extension can be large while
excursion is small, and volatility can expand inside a band that never
widens.

Each gets its own model on the same causal feature set, the same
rolling origin, the same 48,609 out-of-sample sessions. Mutual
information is reported beside the null its own estimator produces on
shuffled data, because plug-in MI is biased upward and an unqualified
figure cannot be read.

| aspect | IC | excess MI | entropy reduced | out-of-sample R² |
|---|---|---|---|---|
| **volatility expansion** | **+0.6277** | **0.23706** | **11.40%** | **+0.1971** |
| range extension | +0.5166 | 0.14934 | 7.18% | +0.1655 |
| excursion | +0.4793 | 0.12646 | 6.08% | +0.1403 |
| liquidity consumption | +0.3726 | 0.10160 | 5.98% | +0.1340 |
| magnitude | +0.2565 | 0.03961 | 1.90% | +0.0896 |
| **direction** | **+0.0070** | **0.00038** | **0.02%** | **+0.0000** |

Every p-value in this family came back at 0.0244, which is exactly the
floor at forty permutation draws — so the p-values carry no resolution
and the **excess** column is the one to read. It spans a factor of
**624** from direction to volatility expansion.

The last row is the fourth independent measurement of the same thing.
P819 found direction at IC +0.0061 failing both controls; here it is
+0.0070 with an entropy reduction of two hundredths of one percent and
an out-of-sample R² that rounds to zero at four decimals. **The
feature set explains none of the variance of session direction.**

### 1.1 Three channels, not six

The redundancy matrix asks whether the six aspects are really one.
Each row is a model trained on one aspect and scored against all six;
the numbers are excess mutual information.

| trained on ↓ scored on → | direction | magnitude | excursion | vol. exp. | liquidity | range ext. |
|---|---|---|---|---|---|---|
| direction | 0.00040 | 0.00026 | 0.00075 | 0.00330 | 0.00257 | 0.00118 |
| magnitude | 0.03426 | **0.03957** | 0.12312 | 0.05261 | 0.03373 | 0.14356 |
| excursion | 0.03498 | 0.04013 | **0.12641** | 0.06083 | 0.03266 | 0.14720 |
| **volatility expansion** | 0.00692 | 0.00889 | 0.02456 | **0.23704** | 0.00885 | 0.03017 |
| **liquidity consumption** | 0.00575 | 0.00703 | 0.01636 | 0.00919 | **0.10158** | 0.01815 |
| range extension | 0.03518 | 0.04035 | 0.12764 | 0.06265 | 0.03275 | **0.14935** |

Read the off-diagonal. **Magnitude, excursion and range extension are
one channel**: a model trained on any of them scores on the other two
about as well as on itself, and in fact every one of them scores
*higher* on range extension (0.143–0.149) than on the target it was
fitted to. They are three names for how far the session travels.

**Volatility expansion is a separate channel.** Its own model reaches
0.23704 on it, while the magnitude model manages 0.05261 — a fifth. And
the volatility model gets only 0.00889 on magnitude. The two know
different things.

**Liquidity consumption is a third.** Its own model reaches 0.10158;
the magnitude model gets 0.03373; it returns 0.00703 on magnitude.

So there are **three roughly independent information channels**, not
six and not one, and direction belongs to none of them.

### 1.2 The answer to the brief's Phase 1 question

> *How much unique information survives once direction is removed?*

**All of it.** Conditioning the magnitude model's information on the
realised sign of the move — handing the direction over for free —
changes its mutual information from 0.03963 to **0.03971**, a retention
of **100.2%**.

That is not a rounding artefact with a convenient reading. It is what
orthogonality looks like: knowing which way the session went tells you
nothing about whether the magnitude forecast was any good. The
information that survives is not a weakened form of directional
information. It is a different quantity, and the whole of Phase 2
follows from that.
## 2. Phase 2 — a payoff that pays for movement

Direction is unknowable and magnitude is partly knowable. A rule whose
payoff is linear in the **signed** move cannot use that, which is
exactly why P819 measured the reference rule performing *worse* in the
sessions its own model predicted would move most: a bigger move with a
random sign is a faster stop-out half the time.

What can use it is a payoff that is a function of the **unsigned**
move. On a futures or CFD account there are no options, so a symmetric
payoff has to be built from stop orders, and there is one way to do
it:

> **Stop and reverse.** Rest a buy-stop above the range and a sell-stop
> below it. Whichever fills, trade it. If it stops out, price has by
> construction travelled back across the range, so the other order is
> now live — take it. Repeat to a leg limit.

The payoff is approximately |move| minus one range width per reversal:
a synthetic straddle that wins on any session that goes somewhere and
loses on sessions that oscillate.

Its control is `continue`, which re-enters the **same** side after a
stop. It pays the same number of commissions and makes the opposite
bet, so anything `reverse` gains that is really just "more trades"
shows up there too.

### 2.1 The test that decides it

Not "which structure earns most" — which structure's outcome is
**positively related to predicted magnitude**. Fifty-four structures,
every one scored against an out-of-sample magnitude forecast fitted on
the same rolling origin.

| structure | ρ with predicted magnitude | t |
|---|---|---|
| **reverse / 1.5w / 1R / close** | **+0.0643** | **+14.21** |
| reverse / 1w / 1R / close | +0.0533 | +11.76 |
| reverse / 1w / 1R / 11:00 | +0.0447 | +9.87 |
| continue / 1w / 1R / close | +0.0317 | +6.99 |
| first / 1w / 2R / close | −0.0774 | −17.12 |
| first / 0.5w / 3R / 11:00 | −0.1696 | −37.94 |

**The sign inverts.** Every `first` structure at a 2R or 3R target runs
negative against predicted magnitude, as P819 found. The `reverse`
structures at a **1R target** run positive. The 1R target matters: at
2R or 3R the structure needs a sustained move in one direction and the
directional dependence comes back, which shows up as the correlation
collapsing to zero.

So the information is convertible. A structure exists that pays more
when the auction says the session will travel further.

### 2.2 And the wide stop is worth more than the structure

| stop width | gross R (first/1R/close) | net at 1bp per leg |
|---|---|---|
| 0.5 × range | −0.16773 | −0.26224 |
| 1.0 × range | +0.01262 | −0.03463 |
| 1.5 × range | +0.01087 | **−0.02063** |

A stop at half the range width is a catastrophe: −0.17 R gross before
any cost, because it is inside the noise the range itself generated.
And the cost falls by a factor of three from 0.5w to 1.5w, which is
the burden identity — cost in R is entry ÷ stop width ÷ 10⁴ — visible
in a backtest rather than derived on paper.

That observation is what made Phase 3 worth doing properly.
## 3. Phase 3 — friction, measured

P819's verdict rested on a cost of 0.04607 R that was never measured.
The vendor serves no quotes, so an effective spread cannot be read off
a book — but it can be estimated from trades alone, and two components
can be observed directly.

**Roll's estimator.** If a traded price is a true value plus a bid-ask
bounce of ±s/2 with independent signs, consecutive price changes carry
a serial covariance of exactly −s²/4, so s = 2√(−cov). Everything in
that comes from trade prints. It breaks when the covariance is
positive — the true value is trending and the bounce is swamped — and
those windows are reported unmeasurable rather than clamped to zero,
because clamping biases the estimate downward precisely when the
market is moving.

| instrument | sessions | windows usable | spread (bp) | p25 | p75 |
|---|---|---|---|---|---|
| SPY | 101 | 67% | **0.179** | 0.150 | 0.207 |
| NQ.F | 257 | 68% | 0.272 | 0.216 | 0.364 |
| ES.F | 257 | **90%** | 0.321 | 0.298 | 0.345 |
| QQQ | 101 | 73% | 0.331 | 0.251 | 0.457 |
| GC.F | 247 | 79% | 0.469 | 0.396 | 0.569 |
| SI.F | 226 | 82% | **1.196** | 0.953 | 1.779 |

Median **0.331 bp**. These are tight — tighter than most cost
assumptions in this programme — and they are a measurement.

**The stop gap, bracketed.** A stop becomes a market order at a level
and the cost is how far past the level it fills. Inside a one-second
bar the fill price is not observable, so one number here would be a
guess dressed as a measurement. Two are reported and the truth is
between them: the distance to the crossing second's **close**
(optimistic — the spike already reverted) and to its **extreme**
(pessimistic — the worst price printed in that second). A strategy is
only worth deploying if it survives the pessimistic bound.

### 3.1 The round trip, and what it does to P819's verdict

Spread crossed twice plus one stop gap, converted to R by the burden
identity:

| stop width | optimistic | **pessimistic** | vs P819's 0.04607 |
|---|---|---|---|
| 0.5 × range | 0.2118 | 0.3918 | **4.6× to 8.5×** |
| 1.0 × range | 0.0358 | 0.0626 | 0.78× to 1.36× |
| **1.5 × range** | **0.0194** | **0.0327** | **0.42× to 0.71×** |

P819 said: *"If realised cost comes in below assumed, verdict C moves
toward A on evidence rather than on hope."* At a wide stop it does —
even on the pessimistic bound, friction is 71% of what was assumed,
and optimistically 42%.

At a tight stop it goes the other way by a factor of eight. The
programme's long-standing habit of tight stops was not a neutral
choice; it was the most expensive one available.

### 3.2 What this measurement does not cover, which matters

**Queue position and market impact are not estimated.** Both are
defined over the order book, no book is served, and a proxy for them
would be a number with a name it had not earned.

**And the coverage is narrow in the way that hurts most.** The
one-second archive holds six instruments — four CME futures and two
ETFs. The panel's **ten deepest instruments are all FX pairs**, and
none of them has one-second data. So the measured spread is a
measurement for the instruments it covers and an extrapolation for the
ones that dominate the sample. Every result downstream is therefore
reported with a spread stress rather than a single number, and §5
shows the candidate dying between 0.33 bp and 2 bp.
## 4. Phase 4 — microstructure, rebuilt and controlled

P818 reported microstructure as the weakest of five feature families.
That claim was made at five-minute resolution, and P819 then corrected
a leak that left the microstructure columns untouched — so the ranking
moved for reasons that had nothing to do with microstructure and the
claim was never independently verified. This verifies it on one-second
data P818 never had.

### 4.1 What this feed can and cannot carry

The brief names twelve variables. Before measuring any:

| grade | n | variables |
|---|---|---|
| **MEASURABLE** | 7 | sweep size, sweep velocity, sweep depth, failed auction, unfinished auction, liquidity vacuum, trapped traders |
| **PROXY** | 2 | volume imbalance, absorption |
| **UNAVAILABLE** | 3 | delta imbalance, bid/ask pressure, iceberg activity |

The three unavailable ones are not approximated and reported under the
brief's names. Delta imbalance needs each print classified against a
quote and no quote endpoint is served; bid/ask pressure is defined
over resting size in a book that is not served; iceberg activity needs
order-level refills, not trade aggregates.

### 4.2 The control, and a column that failed it only after being fixed

Each feature is shuffled **within its own instrument**, 200 draws, so
the marginal, the instrument mix and the session count all survive and
only the alignment to the outcome is destroyed.

| feature | grade | magnitude | range extension | direction | survives |
|---|---|---|---|---|---|
| **liquidity vacuum** | MEASURABLE | **+0.251** (t 8.9) | **+0.427** (t 16.3) | −0.014 | **yes** |
| **sweep size** | MEASURABLE | **+0.224** (t 7.9) | **+0.374** (t 13.9) | −0.067 (t −2.3) | **yes** |
| **sweep count** | derived | −0.187 (t −6.6) | −0.297 (t −10.7) | +0.027 | **yes** |
| absorption | PROXY | −0.119 (t −4.1) | −0.183 (t −6.4) | +0.041 | yes |
| sweep depth | MEASURABLE | +0.080 (t 2.8) | +0.107 (t 3.7) | −0.002 | yes |
| unfinished auction | MEASURABLE | −0.013 | −0.050 | +0.073 (t 2.5) | yes (direction only) |
| sweep velocity | MEASURABLE | +0.016 | +0.020 | +0.008 | **no** |
| trapped traders | MEASURABLE | +0.029 | +0.063 | −0.030 | no |
| failed auction | MEASURABLE | −0.059 | −0.066 | +0.018 | no |
| volume imbalance | PROXY | +0.018 | −0.002 | +0.010 | no |

**Six of ten survive, and P818's claim is overturned.** On one-second
data, microstructure is the *strongest* thing in this milestone against
range extension: a liquidity vacuum — the share of the opening range
covered by seconds that moved far on little volume — reaches ρ = +0.427
at t = 16.3 on 1,186 sessions.

**One row of that table changed because of a defect I introduced.**
The first version defined sweep velocity as the largest single-second
extension and sweep depth as the largest extension — with one bar per
second those are the same number, and the two columns came out
identical to four decimals and both "survived". Velocity is now
extension per second of quiet preceding it, which is the only time
dimension a one-second bar leaves available, and it **fails all three
controls** at p > 0.95. A survivor was an alias.

### 4.3 And still nothing on direction

The best directional result in the table is sweep size at ρ = −0.067,
and the only two that clear their controls on direction do so at
ρ = −0.067 and +0.073. On 1,186 sessions that is detectable; it is
also three decimal places short of mattering. Phase 4 adds a third
independent dataset to the same conclusion.

---

## 5. Phase 5 — the opening auction, on the corrected tape

The same control, 71,802 sessions, twelve auction variables, three
targets.

| variable | magnitude | volatility expansion | direction |
|---|---|---|---|
| **participation** | **−0.155** (t −28.6) | **−0.265** (t −49.9) | −0.011 |
| **relative volume** | **−0.111** (t −20.4) | **−0.176** (t −32.5) | −0.008 |
| gap fill prior | −0.023 (t −5.7) | −0.043 | +0.006 |
| overnight London return | +0.021 (t 5.0) | +0.017 (t 4.1) | −0.006 |
| overnight gap | +0.017 (t 4.5) | +0.009 | +0.001 |
| overnight return | +0.017 (t 4.1) | +0.002 | +0.000 |
| overnight inventory | +0.008 | +0.015 (t 3.6) | +0.002 |
| microstructure imbalance | −0.001 | +0.007 | **+0.018** (t 3.2) |
| aggression | +0.002 | +0.007 | **+0.023** (t 6.0) |
| Asia/London alignment | −0.001 | −0.004 | −0.003 |

**What enters the market at the open is a statement about
participation, and participation is a statement about volatility.**
How busy the opening range is relative to its own history predicts
whether the session gets noisier afterwards at ρ = −0.265 — the
largest single correlation anywhere in this milestone. Busy opens are
followed by quieter sessions.

That lines up with Phase 1, which ranked volatility expansion the most
knowable of the six aspects at an 11.4% entropy reduction. The two
measurements are independent and they agree on which channel carries
the information.

**The overnight variables are now small.** Post-leak-correction they
sit at ρ = 0.008 to 0.021. P818 ranked overnight second of five
families on the strength of columns that contained the session's own
afternoon; corrected and re-measured here against a proper control,
the overnight window carries real but minor information about
magnitude and almost none about anything else.

**Two variables clear their control on direction**, at ρ = +0.018 and
+0.023. With 71,802 sessions a correlation of 0.02 is comfortably
detectable and comfortably worthless — a sixth independent arrival at
the same place.
## 6. Phase 6 — parameters as latent variables, and why learning fails

Nine milestones searched for fixed opening-range parameters and each
found a different best cell. The brief says stop doing that and learn
them. So: 216 cells — three opening-range lengths, four stop widths,
three targets, three cutoffs, two modes — scored quarter by quarter
across 43 quarters, with two learners that may only read the arm they
chose.

**The reward is signal-to-friction, not gross R.** Phase 3 showed the
stop width moves gross and cost together, so a search rewarded on
gross walks straight to the tightest stop and the largest bill. The
ratio is what makes the search answer the brief's question.

### 6.1 The surface does not persist

| | |
|---|---|
| distinct quarterly winners | **33 of 43 quarters** |
| most frequent winner's share | 9.3% |
| **winner repeats the following quarter** | **2.4%** |

A cell that wins one quarter wins the next one 2.4% of the time. With
216 cells, chance alone gives 0.46%, so the surface is barely
distinguishable from a fresh draw each quarter.

### 6.2 Both learners lose to a constant

| | mean S/F | regret vs hindsight | switch rate |
|---|---|---|---|
| **static best (hindsight)** | **+0.356** | — | 0% |
| sliding-window argmax | +0.075 | 1.505 | 88.1% |
| **Thompson sampling** | **−0.105** | 1.686 | **95.2%** |

Thompson sampling is *negative*. It switches arms in 95% of quarters,
which is what a correctly-implemented explorer does when the posterior
never concentrates — and the posterior never concentrates because
there is nothing stable to concentrate on. The sliding-window argmax
does better only because it is less willing to explore.

This reproduces P818's finding that adaptive loses to static, on a
different reward, a different grid and a different learner. **The
parameter surface is not learnable, because by the time an arm is
identified it has stopped being best.**

### 6.3 But the marginals are stable, and they are about friction

The joint best cell is noise. Average over everything else and each
axis says something consistent:

| axis | levels (signal-to-friction) |
|---|---|
| **stop width** | 0.75w = **−0.574** · 1.0w = +0.031 · 1.5w = +0.084 · 2.0w = **+0.092** |
| opening range | 15 min = −0.167 · **30 min = +0.025** · 60 min = −0.133 |
| cutoff | 11:00 = −0.201 · 12:30 = −0.043 · **close = −0.032** |
| target | 1R = −0.098 · 2R = −0.093 · 3R = −0.085 |
| mode | first = −0.072 · reverse = −0.112 |

**Stop width dominates and the ordering is monotone.** Going from
0.75 to 2.0 range widths moves signal-to-friction by 0.67 — an order
of magnitude more than any other axis — and it flattens between 1.5
and 2.0, so the gain is nearly exhausted.

**Thirty minutes is the best opening range of the three.** That is the
one parameter the programme assumed from the start, and across 216
cells and 43 quarters it turns out to be right.

**The target barely matters** (−0.098 to −0.085 across 1R to 3R), which
is consistent with §1: the information is about how far, not which
way, so where the profit is booked matters less than whether the trade
survives to book it.

So Phase 6's answer is in two parts. The system cannot learn *when* a
parameter set works, because that does not persist. It can learn which
axes matter, and the one that matters is the one that sets the cost.
## 7. Phase 7 — five firms, six risk fractions

The candidate runs on a 1,650-day calendar through each firm's own
geometry **and its own withdrawal gate**. The gate is the part this
programme ignored for years: it is the profit that must be earned in
the *funded* account before any money comes out, and on a 6%
evaluation a 4.2% gate is most of a second evaluation.

| firm | grade | gate | risk | P(pass) | **P(payout)** | P(ruin) | days→payout |
|---|---|---|---|---|---|---|---|
| **FTMO** | PRIMARY_FULL | 1.00% | **0.25%** | 0.311 | **0.279** | **0.193** | 84 |
| **FTMO** | PRIMARY_FULL | 1.00% | **0.50%** | **0.501** | **0.429** | 0.542 | 40 |
| FTMO | PRIMARY_FULL | 1.00% | 0.75% | 0.395 | 0.309 | 0.691 | 19 |
| FTMO | PRIMARY_FULL | 1.00% | 1.50% | 0.364 | 0.252 | 0.748 | 7 |
| FundedNext | PRIMARY_FULL | 0.50% | 0.25% | 0.300 | 0.248 | 0.752 | 35 |
| Tradeify | UNVERIFIED | 0.50% | 0.25% | 0.300 | 0.248 | 0.752 | 35 |
| Topstep | PRIMARY_FULL | 0.75% | 0.25% | 0.204 | 0.149 | 0.851 | 29 |
| **Apex** | SNIPPET_ONLY | **4.20%** | 0.25% | **0.300** | **0.123** | 0.877 | 52 |
| **MyFundedFutures** | PRIMARY_FULL | **4.20%** | 0.25% | **0.300** | **0.123** | 0.877 | 52 |

Three things fall out and only one of them is about the strategy.

**The gate decides the firm ranking, not the evaluation.** Apex,
MyFundedFutures, FundedNext and Tradeify share an identical
evaluation — 6% target, 4% trailing drawdown — and pass at an
identical 0.300. Their payout probabilities are 0.123 and 0.248: a
factor of two, entirely from a 4.2% gate against a 0.5% one. Any firm
comparison that stops at the pass rate is comparing the wrong number.

**FTMO wins on drawdown shape.** A 10% static drawdown is far more
survivable than a 3–4% trailing one, which measures from the equity
peak and punishes the path rather than the balance. This reproduces
P813 and P814 on a different strategy and different costs.

**Risk of ruin is high everywhere.** The best cell in the table —
FTMO at 0.25% — still loses the account **19% of the time**, and every
other cell is between 54% and 91%. Raising risk from 0.25% to 0.50%
buys a payout probability of 0.429 against 0.279 and costs a ruin
probability of 0.542 against 0.193. Which of those is the better
trade depends on the price of an evaluation, which is a business
question and not a measurement.

Two of these rulebooks carry P800's own grades of `SNIPPET_ONLY` and
`UNVERIFIED`, and Tradeify's profit target was never located and is an
assumption. Their rows are reported with those grades attached rather
than silently averaged in.
## 8. The candidate, assembled and attacked

Three measured pieces meet here: Phase 2's structure, Phase 3's
friction, and P819's selection filter. None is a strategy alone.

**The cost model is stated, not hidden.** Per leg:

    cost_R = 2 × spread_bp × burden(session) + gap_R

`burden` is exact per session — its own price over its own stop width.
`spread_bp` and `gap_R` are measured on six instruments and applied to
thirty-seven, which is an assumption and is stressed at three levels
rather than asserted once.

### 8.1 The candidate on measured friction

| structure | arm | n | gross | t | cost | net | t | S/F |
|---|---|---|---|---|---|---|---|---|
| first / 1R | all signals | 48,609 | +0.01373 | +3.77 | 0.03700 | −0.02326 | −6.38 | 0.37 |
| **first / 1R** | **top 25%** | **11,444** | **+0.04512** | **+5.90** | 0.03421 | **+0.01092** | **+1.43** | **1.32** |
| reverse / 1R | top 25% | 11,330 | +0.04294 | +4.96 | 0.04688 | −0.00394 | −0.45 | 0.92 |
| continue / 1R | top 25% | 11,328 | +0.04329 | +5.47 | 0.03754 | +0.00576 | +0.72 | 1.15 |

The filter triples gross — +0.0137 unfiltered to +0.0451 selected — and
that part is solid at t = 5.90.

### 8.2 Spread sensitivity, which is the real uncertainty

| structure | 0.33 bp (measured) | 2 bp | 5 bp |
|---|---|---|---|
| **first / 1R** | **+0.01092** | **−0.08526** | −0.25804 |
| first / 2R | +0.00990 | −0.08172 | −0.24630 |
| continue / 1R | +0.00576 | −0.10105 | −0.29292 |
| reverse / 1R | −0.00394 | −0.13900 | −0.38163 |

Instruments with a measured spread keep it; the rest take the stress.
A finer sweep locates the breakeven exactly:

| spread applied to the unmeasured instruments | net | t |
|---|---|---|
| **0.33 bp** (the measured median) | **+0.01092** | +1.43 |
| **0.50 bp** | **+0.00113** | **+0.15** |
| 1.00 bp | −0.02767 | −3.60 |
| 2.00 bp | −0.08526 | −11.01 |
| 5.00 bp | −0.25804 | −31.60 |

**The candidate breaks even at 0.50 basis points.** The measured
median across the six instruments with one-second data is 0.331 bp,
and one of those six — silver — trades at 1.196 bp, where the
candidate is already well under water.

So the margin is not "roughly half the assumed cost" as §3 suggested
in isolation. It is **0.17 basis points of spread**, on instruments
whose spread has not been measured, which are the ones carrying most
of the sample. This is the single largest unknown in the milestone and
it is not close to second.

### 8.3 Eight attempts to kill it

**Shuffle controls.** The identical pipeline with the training targets
permuted produces gross between −0.001 and **+0.028** across draws —
the same placebo ceiling P819 measured. The candidate's +0.045 sits
above it. Shuffled features give +0.003 to +0.023.

**Leave one year out.** Eleven refits, each dropping a calendar year
and re-selecting:

| removed | gross | t | net | t |
|---|---|---|---|---|
| 2016 | +0.03417 | +4.30 | +0.00147 | +0.18 |
| 2017 | +0.03533 | +4.37 | +0.00230 | +0.29 |
| 2018 | +0.03913 | +4.93 | +0.00602 | +0.76 |
| 2019 | +0.03864 | +4.80 | +0.00664 | +0.82 |
| 2020 | +0.05033 | +6.15 | +0.01650 | **+2.01** |
| 2021 | +0.03954 | +4.84 | +0.00511 | +0.63 |
| 2022 | +0.04389 | +5.38 | +0.00836 | +1.02 |
| 2023 | +0.04058 | +4.93 | +0.00569 | +0.69 |
| 2024 | +0.03734 | +4.51 | +0.00262 | +0.32 |
| 2025 | +0.04260 | +5.16 | +0.00770 | +0.93 |
| 2026 | +0.04262 | +5.22 | +0.00822 | +1.01 |

**Leave one instrument out**, the ten deepest (all FX pairs): gross
t from +5.04 to +6.56, net t from +0.80 to +2.37.

**Synthetic control.** The same structure run on a driftless random
walk carrying each session's own realised volatility returns
**−0.02610 R** (t = −2.82) across 10,875 synthetic sessions, against
the real structure's **+0.01088** unfiltered. The structure is not
geometrically advantaged — if anything the geometry is against it, so
the real result is **+0.037 R above what the shape alone produces.**
(The synthetic bars reconstruct highs and lows from volatility rather
than observing them, so the level is approximate; the sign and the gap
are the usable part.)

**Grid dispersion.** Across the 216 parameter cells the best
signal-to-friction is 0.356, the median 0.003 and the worst −0.990.
That is the spread of the grid, not a family-wise null — a true
permutation maximum would need the whole 216-cell sweep re-run on
shuffled outcomes, which was not affordable here and is recorded as
not done rather than approximated.

### 8.4 What the battery says, which is what P819's said

Read the two columns separately, because they do not agree and the
disagreement is the finding.

**The gross selection is among the most robust results this programme
has produced.** Twenty-one leave-one-out refits — every calendar year,
each of the ten deepest instruments — and the gross outcome never
falls below t = **+4.30**. It is positive in all twenty-one. It clears
a placebo ceiling measured on its own pipeline.

**The net edge is not robust.** The same twenty-one refits put net
above t = 2 exactly **twice**. Net is positive in all twenty-one and
significant in two.

P819 measured this exact pattern with an *assumed* cost and concluded
the binding constraint was friction. P820 measured the friction,
found it roughly half as large, rebuilt the structure to suit it —
and the pattern did not change, because the wider stop that cuts the
cost cuts the gross in the same proportion. **Signal-to-friction is
the invariant, and it sits at 1.32.**
## 9. The deployment recommendation

> *If direction contains no information but magnitude does, what is the
> optimal way to convert that information into funded-account payouts?*

**The conversion that works is not a structure. It is a stop width.**

That is the one answer in this milestone that was not expected going
in, and it falls out of two independent measurements agreeing.

Phase 6's marginals: across 216 parameter cells and 43 quarters, the
stop-width axis moves signal-to-friction by **0.67** — from −0.574 at
0.75 range widths to +0.092 at 2.0. Every other axis moves it by less
than 0.17. Opening-range length, target multiple, cutoff and structure
together are worth a quarter of what the stop width is worth alone.

Phase 3's measurement says why. Round-trip cost in R is entry ÷ stop
width ÷ 10⁴, so halving the stop doubles the cost of every trade in
the units the account is judged in. Measured: 0.21–0.39 R at a
half-width stop, 0.019–0.033 R at one and a half. **A factor of
eleven, bought by one parameter.**

And the structure that converts the *information* best is not the one
that converts it into *money*. The synthetic straddle is the only
candidate whose outcome rises with predicted magnitude, and the only
one whose measured cost exceeds its gross:

| structure | gross | measured cost | net | signal/friction |
|---|---|---|---|---|
| **first, 1.5w, 1R** | +0.04512 | 0.03421 | **+0.01092** (t 1.43) | **1.32** |
| first, 1.5w, 2R | +0.04320 | 0.03330 | +0.00990 (t 1.13) | 1.30 |
| continue, 1.5w, 1R | +0.04329 | 0.03754 | +0.00576 (t 0.72) | 1.15 |
| **reverse, 1.5w, 1R** | +0.04294 | **0.04688** | **−0.00394** (t −0.45) | 0.92 |

`reverse` earns its correlation with predicted magnitude by *turning*,
and a turn costs a spread. The information is convertible; the
conversion mechanism is the expensive part.

### 9.1 The recommendation, stated as a configuration

| | |
|---|---|
| structure | one leg, no reversal |
| opening range | **30 minutes** (best of 15/30/60 on signal-to-friction) |
| stop | **1.5 × the opening range** (2.0 is marginally better and the gain has flattened) |
| target | 1R — the axis barely matters, so take the one that books soonest |
| cutoff | the close |
| signal | the causal model's **top quartile**, threshold from the previous block |
| firm | **FTMO-style**: a 10% static drawdown, not a 3–4% trailing one |
| risk | **0.25%** — 0.50% nearly doubles the payout probability and nearly triples ruin |

Expected: P(pass) 0.311, **P(payout) 0.279**, P(ruin) 0.193, median 84
trading days to a first withdrawal.

### 9.2 And by the brief's own criteria it is not deployable

The brief sets seven conditions and says everything else is research.

| # | criterion | verdict |
|---|---|---|
| 1 | out-of-sample positive | **pass** — +0.0109 R |
| 2 | survives all controls | **fail** — gross clears every attack; net clears 1 of 11 leave-one-year-out refits |
| 3 | signal exceeds friction | **pass, marginally** — S/F 1.32 |
| 4 | transfers across instruments | **partial** — gross t 5.0–6.0 holding out any of the ten deepest; net t 0.80–1.80 |
| 5 | improves payout probability | **pass** — 0.279 against a losing baseline |
| 6 | stable through time | **fail** — net positive in 11 of 11 but significant in 1 |
| 7 | realistic path to withdrawal | **partial** — 84 days, and a 19% chance of losing the account first |

**Three of seven pass. The rule is that all seven must.** So the
recommendation above is what to run *if* something is run, and the
answer to whether something should be run is no — not on this
evidence, not yet.

### 9.3 What would change it, in order of value

1. **Measure the spread on the instruments that actually dominate the
   sample.** The one-second archive holds four CME futures and two
   ETFs; the panel's ten deepest instruments are all FX pairs and none
   has one-second data. The candidate's net outcome goes from +0.011
   to **−0.085** between a 0.33 bp spread and a 2 bp one. That single
   unknown is worth more than every remaining modelling question
   combined, and it is answerable by fetching data rather than by
   thinking.
2. **Push the stop past 2.0 range widths.** The marginal is still
   rising at the edge of the grid and the gain is flattening, so the
   optimum is near but has not been bracketed. It is one sweep.
3. **A live test at minimum size**, whose only purpose is realised
   fills against the 0.33 bp estimate. P819 asked for this and it
   remains the only measurement no backtest can produce.

### 9.4 What P820 got wrong

| defect | found by | correction |
|---|---|---|
| **targets silently dropped** | every model reporting "did not run" | `encode()` kept only `_` and `y_` prefixed columns, so a target under a new prefix vanished with no error. The prefix list is now a parameter. |
| **sweep velocity was sweep depth** | two columns identical to four decimals | with one bar per second, distance and distance-per-second are the same number. Velocity is now extension per second of preceding quiet, and it fails all three controls. |
| **the portfolio sweep keyed on tuples** | a `TypeError` at the JSON dump | cost one full re-run of a 216-cell sweep. |

The second is the one that matters: it promoted an alias to a
surviving finding, and the only thing that caught it was that the two
numbers were *too* equal. The programme's recurring failure mode is
still a quantity appearing twice under different names — P819 found
four instances of it and P820 found one more.
