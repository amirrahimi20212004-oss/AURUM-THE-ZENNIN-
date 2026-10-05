# P823 — Execution Conversion Engine

**Question.** P822 found that the information transfers but lands on zero:
selection lifted net by +0.02132 R against friction of 0.02526 R. The brief
asked whether execution improvement can close that gap.

**Answer.** Most of the gap was never there. Two of P822's three cost terms
were wrong, and correcting them moves its in-sample band from t +1.08 to
between **t +2.18 and t +3.41**. The double holdout — the hardest test —
moves from +0.00090 to +0.01423 and **still does not clear t = 2**.

P823 adds no information. It corrected an accounting error.

---

## The laboratory, and what it cannot see

One-second OHLCV, six instruments, 1,194 instrument-days, 11.7M bars,
2025-09-22 to 2026-09-29. No order book, no quotes, no aggressor flag.

Of the 27 execution quantities the brief names: **14 MEASURABLE, 5 PROXY,
8 UNAVAILABLE**. Every quantity Q6 asks for — queue depth, queue
advancement, expected wait, partial fill probability — is defined on the
book and is unavailable. Fabricating a queue model would have made every
downstream number inherit the fabrication while looking measured, so Q5 and
Q6 are answered with a bracket instead (below).

Two checks confirm the lab is measuring the same thing as the earlier
milestones: the Roll spread in basis points replicates P820 at a ratio of
**1.01**, and the one-second opening range matches the five-minute panel day
by day (13.50 vs 13.75, 22.50 vs 22.50, 29.25 vs 29.25). The R units are the
same, so disagreements are methodological, not measurement differences.

## Q0 — the identity, and why its residual is not the test

The within-trade identity `net = gross − entry_slip − exit_slip − spread`
closes at **2.2e-16**. That is machine precision, and it is worth nothing as
evidence: the ideal prices cancel algebraically, so it would close whatever
the tape said. It tests the arithmetic.

The economically meaningful comparison is **assumed versus measured**, and
that one the tape can refute:

| term | P822 assumed | P823 measured | error |
|---|---:|---:|---:|
| spread | 0.01513 | 0.00495 | −0.01018 |
| stop gap | 0.01013 | 0.00015 | −0.00998 |
| entry slippage | *not charged* | +0.00407 | new term |
| **total** | **0.02526** | **0.00511** | **20.2% of assumed** |

### Error 1: the round trip was counted twice

Roll's estimator returns the **full** bid-ask spread. A market buy pays half
of it, a market sell pays half again: one full spread per round trip. P822
charged two. On the same 1,150 trades:

| charging model | R per trade | vs P822 |
|---|---:|---:|
| 2× full spread (P822's charge) | 0.00991 | 1.00× |
| 1× full spread (textbook round trip) | 0.00495 | 0.50× |
| half in, half out only if market exit | 0.00461 | 0.47× |

The factor is exactly 2.0 by algebra. A further 10.3% of exits are resting
target limits, which cross no spread at all. **This correction is arithmetic
and holds on every instrument in the panel.**

### Error 2: the stop gap was scaled from the wrong width

P822 charged 0.01013 R, scaled from a figure measured at a one-times stop.
Measured directly at the 1.5× stop, across 143 stop exits:

- **4.9%** fill exactly at their level
- **38.5%** fill worse
- **56.6%** fill **better** — price oscillates around the level within the second

Mean +0.00122 R, median **−0.00337** (a credit), p99 +0.17808, max +0.29551.
The cost lives entirely in a thin tail. P820's own table had already recorded
0.0 at this stop width.

## Q1 — where the money leaks

| component | R per trade | share | total R |
|---|---:|---:|---:|
| spread | +0.00495 | 51.1% | +5.7 |
| entry slippage | +0.00407 | 42.0% | +4.7 |
| target credit | −0.00053 | 5.4% | −0.6 |
| stop slippage | +0.00015 | 1.6% | +0.2 |

**Spread and entry slippage are 93% of all leakage. The stop, which P822
charged most for, is 1.6%.**

## Q3, Q8 — slippage falls as you wait

| latency | entry slippage |
|---:|---:|
| 1s | +0.00407 |
| 2s | +0.00399 |
| 5s | +0.00340 |
| 10s | +0.00119 |
| 30s | **−0.00385** |

Entry slippage turns into a *credit* by thirty seconds. This is the
execution-side echo of P822's Q4 finding that waiting three bars beat
entering at the break: a breakout that is going to pull back usually does so
quickly.

## Q5, Q6 — the queue bracket

Queue position is unmeasurable, so the limit order is resolved twice. A
resting limit is live for 60 seconds and then the chance is gone; leaving it
live to the close made P(fill) 98.5% and tested nothing.

| mechanism | P(fill) | net, all attempts |
|---|---:|---:|
| stop-market (always fills) | 100.0% | −0.01453 |
| stop-limit, front of queue | 100.0% | −0.00874 |
| stop-limit, back of queue | 91.4% | −0.02291 |

**The stop-market outcome lies inside the bracket.** Which mechanism is
better cannot be settled without order-book data, and is reported as
undetermined rather than resolved.

## Q9 — ATR does not beat the opening range

| basis | mult | gross | cost | net | t | signal/friction |
|---|---:|---:|---:|---:|---:|---:|
| OR | 3.00 | +0.00346 | 0.00490 | **−0.00144** | −0.15 | 0.71 |
| OR | 2.00 | −0.00159 | 0.00707 | −0.00866 | −0.64 | 0.23 |
| ATR | 1.00 | −0.00666 | 0.00450 | −0.01116 | −0.87 | 1.48 |
| ATR | 0.75 | −0.01336 | 0.00666 | −0.02002 | −1.24 | **2.00** |

P821 suggested ATR is the better volatility forecaster. It does not translate
into better execution economics: the widest **opening-range** stop nets best.
ATR 0.75 wins on signal-to-friction and loses on net, which is the familiar
trap of ranking by a ratio whose denominator is shrinking.

## Q7, Q14 — the execution states did not survive

A six-state taxonomy was built (SWEEP, VACUUM, ABSORPTION, INITIATIVE, QUIET,
NORMAL) and then destroyed by its own placebo. Shuffling the state labels
produces a **larger** spread of entry slippage across states than the real
labels do:

- real spread across states: +0.00450
- shuffled 95th percentile: +0.01372
- **p = 0.7325**

Discarded. Q14 is unanswerable with these states.

## Q15 — the conversion frontier

P822's pipeline re-run unchanged, under six cost models:

| cost model | cost R | band net | t | double holdout | t | perm p |
|---|---:|---:|---:|---:|---:|---:|
| A — P822 as published | 0.03113 | +0.00731 | +1.08 | +0.00090 | +0.09 | 0.0050 |
| B — round trip corrected | 0.02063 | +0.01491 | **+2.18** | +0.00930 | +0.88 | 0.0050 |
| C — + measured stop | 0.01172 | +0.02331 | **+3.41** | +0.01793 | +1.69 | 0.0050 |
| D — + measured entry slip | 0.01579 | +0.01916 | **+2.80** | +0.01423 | +1.34 | 0.0050 |
| E — spread only | 0.01050 | +0.02440 | +3.57 | +0.01879 | +1.77 | 0.0050 |
| F — execution is free | 0.00000 | +0.03062 | +4.40 | **+0.02636** | **+2.46** | 0.0149 |

The frontier, precisely:

- double holdout today: **+0.01423 R (t +1.34)** on 5,571 trades
- effect needed for t = 2: **+0.02118 R**
- gap: **+0.00695 R**
- remaining execution cost: **0.01579 R**
- **44% of all remaining execution cost must go**
- ceiling if execution were free: +0.02636 R, t +2.46

## Q12 — the payout

| cost model | firm | risk | P(pass) | P(payout) | P(ruin) |
|---|---|---:|---:|---:|---:|
| A — as published | FTMO | 0.50% | 43.0% | 36.33% | 61.8% |
| D — measured | FTMO | 0.50% | **51.4%** | **44.20%** | **53.8%** |

The cost correction alone moves P(payout) by nearly eight points and takes
P(ruin) below a coin flip for the first time in this programme.

## Refutation

**The improvement is a pure level shift.** Mean cost falls 0.01534 R; band net
rises 0.01185 R; −0.00349 R is unexplained by the shift. Dispersion is
untouched. The whole of it is arithmetic.

| component | n | mean | 95% CI | crosses 0 |
|---|---:|---:|---|---|
| spread (1×) | 1,150 | +0.00495 | [+0.00470, +0.00522] | no |
| entry slippage | 1,150 | +0.00407 | [+0.00233, +0.00569] | no |
| stop slippage | 143 | +0.00122 | [−0.00656, +0.00948] | **YES** |
| target credit | 1,150 | +0.00053 | [−0.00046, +0.00182] | **YES** |

Stable across a year holdout (spread 0.00511 in 2025 vs 0.00490 in 2026;
entry slip +0.00301 vs +0.00440, both significant) and across
leave-one-instrument-out (spread 0.00437–0.00565, entry 0.00251–0.00542).
The stop slip is **not** stable: −0.00224 to +0.00598 across the six drops.

**What survives:** the round-trip correction (algebra, universal); the spread
level; entry slippage.
**What fails:** the execution-state taxonomy; the stop-slip point estimate.

**The weakest link:** the lab is six instruments chosen *because* one-second
data exists for them, which is the same as choosing them for liquidity. The
panel has 28. Correction 1 holds everywhere. Corrections 2 and 3 are
measurements on six liquid instruments applied to 22 that were never
measured.

## Q16 — can execution improvement alone do it?

**Not yet, but the gap is now a cost-engineering target rather than an
information problem.**

Free execution would put the double holdout at +0.02636 R and t +2.46, which
clears the bar — so execution alone is sufficient **in principle**. In
practice 44% of all remaining execution cost has to go. The two routes are
both engineering rather than research:

1. **Remove entry slippage** (+0.00407 R, 59% of the gap) with a stop-limit
   at the break level. P823 measured this: front-of-queue it is worth
   +0.00579 R. But back-of-queue it costs −0.00838 R, and which one obtains
   is exactly what the missing order-book data would tell us.
2. **Halve the spread** (+0.00525 R) through venue, instrument selection, or
   resting rather than crossing.

Either one alone is not enough. Together they overshoot. **No further
information is required to reach significance; what is required is a cheaper
fill — and the one measurement that would settle how to get it is the order
book this programme does not have.**

---

## Reproduction

| what | where |
|---|---|
| data reality grades | `apps/core/scripts/research/p823/reality.py` |
| order fills on the 1s tape | `apps/core/scripts/research/p823/fills.py` |
| the leakage identity | `apps/core/scripts/research/p823/leak.py` |
| the execution states (discarded) | `apps/core/scripts/research/p823/exstate.py` |
| the live engine | `apps/core/scripts/research/p823/ece.py` |
| ten deliverables | `docs/evidence/p823/p823_atlas.json` |

No numpy, scipy, pandas or sklearn.
