# P806 — Residual Edge Report

**Question.** After accounting for target geometry, where does the ORB's
positive expectancy come from?

**Answer.** Not from geometry. A trader facing exactly the same opening
ranges, stops and targets, choosing direction at random, earns
**−0.0397 R** per trade. Geometry is a net cost.

What earns is a *choice inside* the geometry. The rule's entry picks the
side of the opening range whose stop is further away — on 84.5% of
sessions — and that single choice is worth **+0.1177 R**, three quarters
of everything the rule makes over a coin flip. The directional signal on
top of it is worth **+0.0395 R**, and its interval includes zero in all
three tests built to isolate it.

This explains. It changes no entry, no exit and no parameter, adds no
filter, and runs no tournament.

Published report: [The Wider Stop](https://claude.ai/artifact/MoWnrQhGzi14WpgPCZcWwf)

---

## 0. A correction to the brief's premise, and to P805's reach

The brief opens from P805's conclusion that "tail concentration is
primarily explained by distance-to-target arithmetic," and asks what
remains. P805's finding stands: narrow opening ranges do produce the 10R
hits, at a 7.15× concentration. But that explains **where the tail sits**,
not **where the money is**, and the two turn out to be different places.

The first exact decomposition shows it:

| exit | trades | share | mean R | contribution to E[R] | of the positive |
|---|---|---|---|---|---|
| stop | 3,503 | 76.59% | −1.0000 | −0.7659 | — |
| target | 120 | 2.62% | +10.0000 | +0.2624 | **30.0%** |
| time exit at the close | 951 | 20.79% | +2.9390 | **+0.6111** | **70.0%** |
| | 4,574 | | | **+0.1076** | |

Identity check: 0.0. Stops return exactly −1.0 and targets exactly +10.0,
every time, so only the close exits vary.

**Time exits contribute 2.33× what target hits contribute.** P804's
headline — the top 1% of trades carry 91.5% of total R — is arithmetically
true and substantively misleading: it is a ratio against a small net, and
any subset of large positives looks dominant against a number the
negatives have nearly cancelled. The informative decomposition is this
one, and it says the tail is not the engine.

## 1. Win rate against payoff

`E[R] = (w − w*) × (W + L)`, an exact rearrangement with `w*` the
break-even win rate:

| | |
|---|---|
| win rate | 0.2258 |
| break-even win rate | 0.2038 |
| **excess** | **+0.02207** |
| mean win | +3.8815 R |
| mean loss | −0.9934 R |
| **payoff span** | **4.8749 R** |
| excess × span | **+0.107565** (measured +0.107565) |

The strategy clears break-even by 2.2 points of win rate. Each point is
worth 0.049 R.

## 2. Cost

Charged trade by trade against each trade's own stop, anchored on P804's
measured MNQ round turn:

| | |
|---|---|
| mean cost | 0.02459 R |
| median | 0.01910 R |
| 90th percentile | 0.04518 R |
| gross expectancy | +0.1076 R |
| **net expectancy** | **+0.0830 R**, CI [+0.0134, +0.1561] |
| **share of gross taken by cost** | **22.9%** |

## 3. Geometry against direction — the first split, and why it is wrong

The obvious test is to run the rule against its exact opposite on the same
sessions. That gives an exact identity —
`E[signal] = (E[signal]+E[anti])/2 + (E[signal]−E[anti])/2` — and a
dramatic answer: geometry −0.0397 R, direction +0.1571 R, sign-flip
permutation p = 0.00005.

**That comparison is not clean, and the reason matters.** The entry sits
where the opening range closed. If the range closed up, the entry is near
the range high, so the rule's own stop reaches all the way across the
range while the opposite side's stop is a hair away:

| | rule's arm | opposite arm |
|---|---|---|
| median stop, % of price | 0.001960 | **0.000621** |

The opposite arm trades a stop about a third the width. It is not a
mirror image; it is a different trade. It shows in the exits — the
opposite arm hits the 10R target **more** often and still loses:

| | stop | close | target |
|---|---|---|---|
| the rule | 3,089 | 793 | 118 |
| its opposite | 3,649 | 104 | **247** |

That is, on its own, the cleanest disproof that target hits are the edge:
twice as many of them, and −0.1968 R per trade.

## 4. The corrected decomposition

Separating the two choices needs a ladder of benchmarks on the same 4,000
paired sessions. A coin flip faces the same distribution of opening ranges
and chooses nothing. "Always the wider stop" makes the geometry choice
without looking at direction. The rule makes both.

| strategy | E[R] | 95% CI |
|---|---|---|
| always the narrow stop | −0.1682 | [−0.2549, −0.0787] |
| always short | −0.0855 | [−0.1672, −0.0020] |
| **coin flip — geometry, choosing nothing** | **−0.0397** | [−0.0925, +0.0136] |
| always long | +0.0062 | [−0.0752, +0.0890] |
| **always the wider stop** | **+0.0780** | [+0.0030, +0.1532] |
| **the published rule** | **+0.1175** | [+0.0382, +0.1982] |

The rule picks the wider-stop side on **84.52%** of sessions.

### Expectancy attribution

| component | value | 95% CI | share of the lift |
|---|---|---|---|
| geometry alone, choosing nothing | **−0.0397 R** | [−0.0925, +0.0136] | — |
| **+ choosing the wider stop** | **+0.1177 R** | **[+0.0572, +0.1786]** | **74.9%** |
| + the direction signal on top | +0.0395 R | [−0.0147, +0.0941] | 25.1% |
| **= the published rule** | **+0.1175 R** | | identity check 0.0 |

The directional part lives entirely on the **619 sessions (15.5%)** where
the two rules disagree. There it is +0.2550 R with CI
[−0.1023, +0.6165] — **the interval includes zero**.

### A second, independent control

On the 800 sessions where the two arms happen to have nearly equal stops
(worst ratio kept 0.626, mean stops 0.001492 against 0.001411), the stop
asymmetry is neutralised:

| | |
|---|---|
| the rule | +0.1720 R |
| geometry | +0.0810 R |
| **direction** | **+0.0910 R**, CI [−0.0640, +0.2497] |

**The interval includes zero here too.** That subsample is biased toward
sessions where the signal had already faded by the entry, so it is not
decisive on its own — but it points the same way as the ladder.

## 5. Population decomposition

Gross R. An asterisk marks an interval clear of zero.

| partition | trades | share | mean R | 95% CI | contribution |
|---|---|---|---|---|---|
| long | 2,178 | 50.3% | +0.1347 | [+0.0347, +0.2368] * | +0.0678 |
| short | 2,150 | 49.7% | +0.0629 | [−0.0418, +0.1702] | +0.0313 |
| bull | 3,264 | 75.4% | +0.1144 | [+0.0307, +0.1980] * | +0.0863 |
| bear | 493 | 11.4% | +0.1497 | [−0.0752, +0.3786] | +0.0171 |
| sideways | 571 | 13.2% | −0.0326 | [−0.2193, +0.1718] | −0.0043 |
| low volatility | 1,144 | 26.4% | +0.1593 | [+0.0145, +0.3098] * | +0.0421 |
| middle volatility | 2,301 | 53.2% | +0.0818 | [−0.0165, +0.1831] | +0.0435 |
| high volatility | 883 | 20.4% | +0.0661 | [−0.0890, +0.2315] | +0.0135 |
| compressed open | 960 | 22.2% | +0.1522 | [−0.0287, +0.3344] | +0.0338 |
| normal open | 2,040 | 47.1% | +0.1185 | [+0.0108, +0.2307] * | +0.0559 |
| expanded open | 1,328 | 30.7% | +0.0307 | [−0.0789, +0.1417] | +0.0094 |

Four of eleven have intervals clear of zero. Sideways days are the only
population with a negative point estimate.

## 6. Residual information, geometry held fixed

Every pre-trade feature's rank correlation with the outcome, computed
**inside** stop-distance quintiles so the stratifying variable cannot be
what a surviving correlation is measuring, and scored against
permutations that shuffle the outcome within each stratum.

**Family test: 39 features, largest |ρ| = 0.1027, p = 0.00025.** Something
survives. Six features clear Bonferroni with |ρ| ≥ 0.05:

| feature | ρ | Bonferroni p | worth in R (bucketed in the same strata) | monotone |
|---|---|---|---|---|
| prior-day range | −0.1027 | 0.0097 | +0.213 | no |
| 14-day ATR | −0.0898 | 0.0097 | +0.049 | no |
| **20-day realised volatility** | **−0.0794** | **0.0097** | **+0.113** | **yes** |
| drawdown from the 252-day high | +0.0756 | 0.0097 | −0.001 | no |
| in a bull regime | +0.0548 | 0.0292 | −0.063 | binary |
| overnight gap | +0.0518 | 0.0390 | −0.164 | no |

The same six, plus `trend_200`, survive on the directional component
alone (family p = 0.00025).

**Passing a rank test is not the same as being usable.** Bucketed inside
the same strata, only **20-day realised volatility** is monotone: mean R
runs +0.160, +0.133, +0.106, +0.050, +0.046 from the calmest fifth to the
most volatile, a spread of +0.113 R. The others are non-monotone, and two
of them — the overnight gap and the drawdown from the high — produce a
bucket spread with the *opposite sign* to their correlation. Those are
noise wearing a significant p-value.

## 7. Execution mechanics

P804 flagged that the paper fills a stop at the stop price even when price
gapped through it. Pricing that assumption by filling at the bar's open
whenever a bar opened beyond the stop:

| | |
|---|---|
| as published | +0.1076 R |
| with gapped fills | +0.1076 R |
| **the assumption is worth** | **+0.0000 R** |
| trades affected | **0 of 4,574** |

Not a bug — verified. Five-minute regular-hours bars are continuous: only
269 of 359,359 bar transitions move more than 5 basis points from the
prior close, the largest being 2.02%, and **not one** of 3,503 stopped
trades had its exit bar open beyond the stop.

**This bounds gap risk between bars, not slippage inside one.** Five-minute
OHLC cannot see the distance between a stop triggering and a fill landing.
That cost is real and is carried by the cost term in §2, which takes
22.9% of gross.

## 8. Hypotheses

| | verdict | share of expectancy |
|---|---|---|
| **H1 pure target geometry** | **rejected as the source** | geometry choosing nothing earns **−0.0397 R**. It loses money. |
| **H2 directional market information** | **not established** | +0.0395 R, 25.1% of the lift, CI [−0.0147, +0.0941]. Zero is inside the interval in the ladder, in the disagreement subsample, and in the symmetric-geometry control. |
| **H3 volatility information** | **supported, small** | survives the family test at p = 0.00025; the one monotone relationship is 20-day realised volatility, worth +0.113 R across its range. |
| **H4 trend information** | **weakest survivor** | bull regime survives at Bonferroni 0.029 and is worth 0.063 R; `trend_200` survives on the directional component only. |
| **H5 execution mechanics** | **measured, subtractive** | cost takes 22.9% of gross. The favourable-fill assumption is worth exactly 0.0000 R at five-minute resolution. |
| **H6 mixed** | **supported, and it is the answer** | the edge is one geometry *choice* (75% of the lift, interval clear of zero) plus a directional component that is not established (25%), weakly conditioned by volatility. |

**A component the brief did not list, and which the evidence puts first:
selection of stop width.** It is not H1 — geometry handed to you loses
money. It is not H2 — it needs no view on direction. It is the rule
systematically taking the side of the opening range whose stop is further
away, which lowers cost per unit of risk and makes the position less
likely to be stopped by noise.

## 9. Rejected hypotheses appendix

- **That the tail explains the expectancy.** Target hits contribute
  +0.2624 R of the +0.1076 R total; time exits contribute +0.6111 R. The
  opposite strategy hits the target twice as often and loses 0.1968 R a
  trade.
- **That target geometry explains the expectancy.** Measured directly at
  −0.0397 R.
- **That direction is the whole story.** The first split said 133.8%; it
  conflated direction with a stop three times narrower. Corrected: 25.1%,
  interval across zero.
- **That the favourable stop fill flatters the result.** Worth 0.0000 R
  on five-minute data, on 0 of 4,574 trades.
- **Thirty-three of thirty-nine pre-trade features.** No association with
  the outcome that survives stratification and family-wise correction.
- **Four of the six that did survive.** Non-monotone once bucketed inside
  the same strata; two carry a bucket spread opposite in sign to their own
  correlation.

## 10. The final question

> After accounting for target geometry, where does the strategy's positive
> expectancy come from?

**From the entry rule's selection of the wider stop.** Geometry itself,
faced without choosing, returns −0.0397 R. Choosing the far side of the
opening range is worth +0.1177 R, three quarters of the rule's lift over a
coin flip, with an interval clear of zero. That choice also explains why
the strategy's return arrives through time exits rather than target hits:
a wider stop survives the session's noise, and a trade that survives gets
carried to the close.

**Directional prediction is not established.** It accounts for the
remaining quarter, +0.0395 R, and every test built to isolate it returns
an interval containing zero.

**A little of it is volatility conditioning.** Calmer sessions pay more,
monotonically, worth +0.113 R from the calmest fifth to the most volatile.

**And cost takes 22.9% of what is left.**

---

Measured on the same 2,391,926 five-minute candles as P804 and P805,
QQQ 2008–2026. The direction-forced walk is asserted to reproduce the
published rule exactly on all 4,574 sessions before anything is computed
from it, and all three decomposition identities check to 0.0. Scripts in
`apps/core/scripts/research/p806/`; full statistics in
`expectancy-decomposition.json` beside this file.
