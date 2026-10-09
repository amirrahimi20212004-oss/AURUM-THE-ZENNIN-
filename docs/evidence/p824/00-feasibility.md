# P824 — Execution Feasibility Programme

**Question.** P823 left a gap of +0.00695 R between what the double holdout
delivers and what significance requires, and suggested execution engineering
could close it. Is the remaining cost physically removable?

**Decision: C — COST GAP PARTIALLY REMOVABLE.** Execution driven to its
physical floor closes **59%** of the gap and stops at t +1.73. The shortfall
is **0.00289 R**, and it is not a budget that can be squeezed harder.

*(A note on the brief's framing: +0.02118 R is the effect **needed** for
t = 2, not the information value. The measured information value is the
double-holdout +0.01423 R. The gap of +0.00695 R is correct.)*

---

## The ladder

| execution quality | cost R | double holdout | t | P(pass) | P(payout) | P(ruin) |
|---|---:|---:|---:|---:|---:|---:|
| 0% — today | 0.01579 | +0.01423 | +1.34 | 52.0% | 45.70% | 52.4% |
| 25% | 0.01433 | +0.01511 | +1.43 | 52.8% | 45.85% | 52.3% |
| 50% | 0.01287 | +0.01627 | +1.54 | 53.5% | 46.62% | 51.6% |
| 75% | 0.01142 | +0.01747 | +1.65 | 54.2% | 47.23% | 50.6% |
| **100% — the floor** | **0.00996** | **+0.01831** | **+1.73** | 54.6% | 47.80% | 50.2% |

t = 2 requires **+0.02120 R**. The floor reaches +0.01831. **Shortfall
+0.00289 R.** Perfect execution buys two points of payout probability and
leaves ruin at a coin flip.

## Q3 — why the floor is a floor

P823 reported passive entry "undetermined" because the stop-market outcome
fell inside its queue bracket. That framing missed the cost that decides it.

A resting order at a breakout level does not get a better price on the same
trade. It gets a **different and worse set of trades**: it fills when the
breakout hesitates and misses when it runs.

| | R per trade |
|---|---:|
| price improvement from resting | **+0.00343** |
| adverse selection it buys | **−0.01397** |
| net | −0.01053 |

Adverse selection is **4.1× the price improvement**. The 8.6% of breaks a
resting order misses would have returned **+0.13375 R** taken aggressively —
the misses are the runs.

The textbook measure agrees. Post-fill drift, in R, negative means picked off:

| horizon | 1s | 5s | 10s | 30s | 60s |
|---|---:|---:|---:|---:|---:|
| drift | −0.00777 | −0.00976 | −0.01053 | −0.01313 | −0.01624 |
| t | −8.23 | −7.95 | −6.77 | −6.12 | −5.32 |

This needs no order book: the selection effect is the *same aggressive rule*
measured over all breaks and then over the subset a resting order would have
caught. It survives a year split (−0.01718 in 2025, −0.01134 in 2026), every
leave-one-instrument-out (−0.01742 to −0.00761, never positive), and a
placebo that resamples same-sized subsets at **p = 0.0030**.

So perfect *placement* does not mean passive placement. The entry must cross.

## Q1, Q2 — the ledger and the floor

Thirteen components: **8 measurable, 1 bounded, 4 unavailable**.

| component | grade | R/trade |
|---|---|---:|
| spread | MEASURABLE | +0.00495 |
| entry slippage | MEASURABLE | +0.00407 |
| adverse selection | MEASURABLE | +0.01397 |
| opportunity cost | MEASURABLE | +0.01151 |
| stop slippage | MEASURABLE | +0.00122 |
| exit slippage | MEASURABLE | +0.00015 |
| market impact | BOUNDED | carried at 0 |
| queue / requote / partial fill / cancellation | UNAVAILABLE | — |

The aggressive and passive paths are **alternatives**; charging both double
counts. Aggressive costs 0.01024 R, passive 0.02205 R.

The floor is one half-spread on a liquidity-taking entry plus one half-spread
on the exits that are market orders: **0.00470 R**, 46% of current lab cost.

**Market impact** is carried at zero as an *assumption*, not a finding. At 1%
risk on a 50,000 account the position is 0.5–2.6 futures contracts or ~140 SPY
shares — retail size — but that is 8.7% of one second's median volume on ES
and 47% on gold. Volume is not depth, and this programme cannot see depth. It
is the one unmeasured term that could still be material.

## Q7 — the cost nobody charged

**No milestone from P813 to P823 charged commission.**

| instrument | contracts | $ round turn | R | vs spread |
|---|---:|---:|---:|---:|
| ES | 2.61 | 3.27 | **0.00654** | **132%** |
| GC | 1.42 | 1.77 | 0.00355 | 72% |
| NQ | 0.99 | 1.24 | 0.00248 | 50% |
| SI | 0.47 | 0.58 | 0.00117 | 24% |
| SPY / QQQ | — | 0.00 | 0.00000 | 0% |

On ES, commission alone is 132% of the entire measured effective spread. It
is the one cost no execution engineering touches — a tighter venue, a better
fill and a wider stop all leave a fixed fee per contract untouched.

| venue floor | R |
|---|---:|
| retail CFD / ETF (no commission) | 0.00470 |
| institutional futures | 0.00566 |
| retail micro futures | 0.00813 |
| **prop firm futures** | **0.01293** |

A prop-firm futures account — the entire point of this programme — cannot
execute below 0.01293 R against a current panel cost of 0.01579 R.

## Q6 — instrument selection, and why it does not rescue this

FX is dearest (EUR/CHF 0.02862 R); energy, metals and index futures cheapest.
Choosing the cheapest 21 instruments **on early-period cost** — legitimate,
since cost is knowable before the trade — gives t +2.34 at the floor and
t +2.02 today.

It does not survive. The set-size curve, all at current execution:

| size | 28 | 26 | 24 | 22 | **21** | 20 | 18 | 16 | 14 | 12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| t | 1.34 | 0.55 | 1.63 | 1.22 | **2.02** | 1.11 | 1.28 | 1.83 | 0.59 | 1.76 |

**21 is a spike, not a plateau.** One instrument either way halves the
statistic. Only 1 of 10 sizes clears, and Bonferroni over 10 puts it at
p = 0.43. **Refuted.**

## Q4, Q5, Q8 — the tuning does not survive either

Seven stop mechanisms, six entry delays, seven stop locations. The best of
each looked promising in sample: a trailing stop at −0.00421 R against
−0.01453 for a stop-market, a 30-second delay at +0.00121, a 3.0 ATR stop at
+0.00233.

Read together that is 84 configurations on 1,150 trades. Chosen on the early
period and scored on the late one:

| | early | late | t |
|---|---:|---:|---:|
| best configuration | +0.04341 | **−0.02911** | −1.26 |
| 2nd | +0.04030 | −0.02011 | −1.13 |
| 3rd | +0.03898 | −0.03059 | −1.33 |
| 4th | +0.03756 | −0.01546 | −0.67 |
| 5th | +0.03739 | −0.01579 | −0.68 |

**Mean shrinkage: −0.06174 R.** Every one is a winner's curse. The tuning
buys +0.00967 R out of sample against a baseline that is itself negative, at
t −1.26. None of it is deployable.

## Q10 — cost is forecastable

Fitted on the early period, scored on the late: rank correlation of predicted
with realised cost **+0.2177**.

| predicted band | n | predicted | realised |
|---|---:|---:|---:|
| cheapest 25% | 139 | −0.00290 | **0.00376** |
| 2nd | 139 | 0.00129 | 0.00806 |
| 3rd | 139 | 0.00460 | 0.01368 |
| dearest 25% | 141 | 0.01101 | 0.00924 |

The cheapest quartile costs 0.00376 R against 0.00924 for the dearest, a
spread of +0.00547 R — comparable to the entire removable amount. The top two
bands are not correctly ordered, so the forecast is directionally useful
rather than reliable.

## Q9 — when execution is dear

| tercile | n | cost bp | cost R | P(high cost) |
|---|---:|---:|---:|---:|
| range rate low | 297 | 2.666 | +0.01236 | 26.9% |
| range rate mid | 216 | 2.085 | +0.00648 | 16.2% |
| range rate high | 416 | 1.788 | +0.00844 | 17.1% |
| volume rate low | 291 | 2.228 | +0.00769 | 19.6% |
| volume rate mid | 208 | 1.595 | +0.00782 | 15.9% |
| volume rate high | 430 | 2.338 | +0.01097 | 22.3% |

Cost is shown in both R and basis points because they disagree: a quiet
session has a narrow range and so a small stop, which inflates every
R-denominated cost without anything happening in the market. In basis points
the pattern is a U — both extremes are dear, the middle is cheapest.

## The decision

**C — COST GAP PARTIALLY REMOVABLE.**

- execution can close **+0.00408 R** of a **+0.00697 R** gap — **59%**
- shortfall at the physical floor: **+0.00289 R**
- worst realistic case (prop commission, 2× markup on the 22 unmeasured
  instruments, today's execution): +0.01967 R, **t +1.59**

**Why not B.** The floor is one half-spread in and one half-spread out, and
the only way past it — resting instead of crossing — costs 4.1× what it
saves.

**Why not A.** 59% is not nothing, the selection engine survives every attack
at p = 0.0050, and 0.00289 R is smaller than two of the terms P823 corrected.
This is a near miss, not a dead end.

### What would decide it

1. **Commission**, never charged by any milestone, is 0.00823 R at prop-firm
   rates — larger than the entire remaining shortfall. Pricing it properly may
   flip this to A on a futures prop account.
2. **The 22 unmeasured instruments** carry the median spread of the six that
   were measured. Retail CFD spreads are wider, so the cost model is
   optimistic for 79% of the universe.
3. **More out-of-sample evidence**: at the floor's effect size, t = 2 needs
   about 1.34× the holdout trades available. That is time, not research.
4. **Order-book data** — the one measurement that would settle whether any
   passive execution is viable. Everything P823 and P824 can say about it is
   a bracket.

### What is not worth doing

- More parameter search on stops, delays and locations. 84 configurations
  were tried; the best shrank by 0.0617 R out of sample.
- Passive or maker execution. Measured, and it costs 4.1× what it saves.
- More prediction research. The information side has survived every test
  since P822 and is not the binding constraint.

---

## Reproduction

| what | where |
|---|---|
| the thirteen components and the floor | `apps/core/scripts/research/p824/costs.py` |
| adverse selection | `apps/core/scripts/research/p824/passive.py` |
| the decision | `apps/core/scripts/research/p824/feasibility.py` |
| eight atlases | `docs/evidence/p824/p824_atlas.json` |

Lab: one-second OHLCV, six instruments, 1,194 instrument-days, 11.7M bars.
Panel: 71,362 trades, 28 instruments. No numpy, scipy, pandas or sklearn.
