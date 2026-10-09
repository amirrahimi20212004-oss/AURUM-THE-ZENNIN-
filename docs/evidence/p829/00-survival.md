# P829 — Survival Intelligence Discovery

**Question.** What causes a trade to survive? Does survival contain most of the
economic value? Can it be predicted earlier than outcome?

**Answers.** A wide opening range. No — surviving is a *losing* outcome. And
yes, far earlier and far better: held-out AUC **0.6858** against **0.5245** for
profitability.

**Survival is the most predictable quantity this programme has ever measured, and
it is worth exactly nothing** — for a structural reason that is now measured
rather than guessed.

---

## The premise, checked

The brief carries three claims forward as settled. Two are false.

| claim | verdict |
|---|---|
| "Target winners are rare" | **FALSE.** 24.4% of trades, supplying **72.6%** of all gross winnings |
| "Most value comes from trades that simply survive" | **FALSE, and backwards.** Survivors are 63.5% of trades, mean **−0.16175 R at t −14.74**, supplying **61.5%** of all gross losses |
| "Time exits contribute more than the nominal target" | **TRUE** — but the best one is the *shortest* |

### The five survival classes, held out

| class | n | share | mean R | % of gross wins | % of gross losses |
|---|---:|---:|---:|---:|---:|
| immediate death | 10 | 0.1% | −1.01178 | 0.0% | 0.3% |
| early death | 281 | 2.4% | −1.01115 | 0.0% | 7.6% |
| mid-life death | 1,137 | 9.6% | −1.00924 | 0.0% | **30.6%** |
| session survivor | 7,495 | 63.5% | **−0.16382** | 27.4% | **61.5%** |
| target winner | 2,887 | **24.4%** | +0.99041 | **72.6%** | 0.0% |

### Why a time exit still beats the target

If survivors were the source of value, cutting at sixty minutes would cut value
short. The reconciliation is that a time exit does not *hold* survivors — it
**disposes** of them.

| what a 60-minute exit does | trades | R per trade |
|---|---:|---:|
| cuts target winners short | 2,021 | **−0.11636** |
| disposes of survivors before they bleed | 7,460 | **+0.08633** |
| avoids deaths | 774 | +0.03363 |
| **net** | | **+0.00361** |

The net is the residual of two flows **thirty times its own size**. That is a
reason to distrust its stability before any statistic is computed.

## The trap, and the null built to avoid it

Phase 3 asks for expectancy given survival to 5, 15, 30 and 60 minutes. That
quantity rises with certainty on any data whatsoever, because a trade that has
survived has not hit its stop. Conditioning on survival is conditioning on the
absence of the loss. Phase 1's "early deaths carry the losses" is true by
definition of death. Phase 2's falling hazard happens for any process drifting
away from a barrier.

So every curve is read against two nulls built from the trade's **own** bar
returns:

- **bar shuffle** — the same returns reordered. Identical volatility, identical
  marginals, identical barriers; only the *order* destroyed.
- **sign flip** — the same magnitudes with random signs. The driftless benchmark.

Both are resolved on bar **closes**, and so is the real arm, because a reordered
sequence has no bars and therefore no intrabar extremes. Crediting the real arm
with touches the null cannot have would manufacture a finding out of the
comparison itself.

## Phase 2 — the hazard, and where it departs from its null

| minutes | at risk | real | bar-shuffled | real − shuffled |
|---:|---:|---:|---:|---:|
| 5 | 11,810 | 0.0000 | 0.0002 | −0.0002 |
| 20 | 11,626 | 0.0043 | 0.0014 | +0.0029 |
| 30 | 11,364 | 0.0060 | 0.0021 | +0.0039 |
| 45 | 10,899 | 0.0070 | 0.0029 | +0.0041 |
| **60** | 10,427 | **0.0081** | 0.0037 | **+0.0044** |
| 120 | 8,885 | 0.0054 | 0.0044 | +0.0010 |
| 180 | 7,853 | 0.0045 | 0.0047 | −0.0002 |
| 240 | 7,022 | 0.0034 | 0.0042 | −0.0007 |

**The real process kills trades faster than a reordering of itself through the
first hour, and at the same rate after three.** That is genuine path structure —
adverse resolution clusters early — and it lives entirely in the losses.

*A trade becomes statistically hard to kill after about three hours. Peak danger
is 45 to 60 minutes in.*

## Phase 3 — conditional expectancy falls, and falls below its null

| minutes | alive | real EV | bar-shuffled | real − shuffled |
|---:|---:|---:|---:|---:|
| 5 | 99.7% | +0.00995 | +0.00866 | +0.00129 |
| 30 | 95.2% | +0.00315 | +0.00894 | −0.00579 |
| **60** | 86.9% | **+0.00111** | +0.00941 | **−0.00830** |
| 120 | 74.5% | +0.00176 | +0.00499 | −0.00324 |
| 240 | 59.0% | +0.00286 | −0.00325 | +0.00611 |

Expectancy **falls** with survival, and falls *below* its own null. A trade still
open at an hour is selected for being slow — the ones that were going to work
have already worked.

### The survivor class alone, from fill to close

| minutes | 5 | 30 | 60 | 120 | 240 | close |
|---|---:|---:|---:|---:|---:|---:|
| mean open R | −0.00524 | −0.01368 | −0.02325 | −0.06319 | −0.14830 | **−0.17237** |

Monotone adverse drift from the first bar to the last, spread evenly across the
hold (−0.044, −0.061, −0.045, −0.024 R per quarter).

## The hindsight ceiling — why the prediction question was worth asking

| | payout | null | lift | ruin | mean R |
|---|---:|---:|---:|---:|---:|
| incumbent | 52.24% | 34.08% | +18.16% | 32.64% | +0.01606 |
| **without mid-life deaths** | **99.88%** | 31.60% | **+68.28%** | **0.08%** | **+0.12529** |

Mid-life deaths are 9.6% of trades and 30.6% of losses. Removing them with
hindsight gives a near-certain payout. **That is the ceiling on survival
knowledge**, and it is why Phases 4–6 mattered.

## Phase 5 — survival is far easier to predict than profit

Pre-entry features only. Held-out AUC:

| target | best AUC | \|AUC − 0.5\| |
|---|---:|---:|
| **survived to close** | **0.6858** (`or_rel`) | **0.1858** |
| died (any stop) | 0.5755 | 0.0755 |
| reached target | 0.5419 | 0.0419 |
| **net R positive** | **0.5245** | **0.0245** |

Survival is **7.6× more predictable** than profitability. And it is not a
different question — correlations with net R are −0.508 (died), −0.317
(survived), **+0.740** (reached target). Survival is the outcome, coarsened.

## The mechanism — and it is the milestone's real contribution

| `or_rel` quintile | survive | target | died | mean \|R\| | mean R | t |
|---|---:|---:|---:|---:|---:|---:|
| Q1 0.22–0.70 (narrowest) | 41.9% | 37.6% | 20.5% | 0.8140 | +0.02416 | +0.88 |
| Q2 0.70–0.88 | 53.1% | 30.4% | 16.5% | 0.7344 | +0.03208 | +1.34 |
| Q3 0.88–1.10 | 65.4% | 23.5% | 11.1% | 0.6423 | +0.03087 | +1.45 |
| Q4 1.10–1.42 | 73.3% | 18.8% | 7.9% | 0.5791 | +0.02327 | +1.14 |
| Q5 1.43–6.83 (widest) | **83.5%** | 12.0% | 4.5% | **0.4847** | −0.00454 | −0.23 |

```
the stop is 1.5x the opening range
the target is 1R, so also a multiple of the opening range
therefore R itself is denominated in the opening range
```

A wide opening range puts **both** barriers out of reach. Survival rises from
41.9% to 83.5%; mean |R| falls from 0.814 to 0.485. And **mean signed R is flat
and non-monotone** — +0.024, +0.032, +0.031, +0.023, −0.005.

> Predicting survival is predicting that the day's move will be small relative to
> barriers the rule set from that same quantity. It is a forecast about the rule's
> own denominator. It carries scale, and sign is the only thing that pays.

## Phase 6 — every rule built on it

### Exits conditioned on the in-trade state

Decided on bar *k*'s close, executed at bar *k+1*'s open, per P828's look-ahead
correction.

| decision at | best feature | gain R | t | p vs family-max null |
|---:|---|---:|---:|---:|
| 5 min | `mae` | −0.00455 | +0.45 | 0.983 |
| 10 min | `mae` | −0.00503 | +0.00 | 1.000 |
| 15 min | `mae` | −0.00435 | −0.00 | 1.000 |
| 30 min | `slope` | −0.00049 | +0.27 | 0.967 |
| 60 min | `range` | +0.00761 | +0.97 | 0.417 |
| 120 min | `range` | −0.00049 | +0.03 | 1.000 |
| 180 min | `range` | +0.00115 | +0.22 | 0.767 |

### A survival-conditional holding period

The one action the brief implies that nothing had run: flag likely survivors
*before entry* and give them a short leash.

| | mean R | t |
|---|---:|---:|
| incumbent (1R target) | +0.01134 | +0.90 |
| best **conditional** leash | +0.01532 | +1.53 |
| best **flat** leash (60 min for everyone) | **+0.01728** | **+1.97** |
| **conditioning is worth** | **−0.00196** | |

Pipeline placebo, survival score shuffled, 200 draws: median +0.01585, 95th
+0.02047 → **p = 0.585**. A survival-conditional holding period is **worse** than
the same leash applied to every trade.

## The exit menu, measured intrabar with a valid null

The close-only convention flatters any strategy, so the one surviving candidate
was re-measured the way a trade resolves.

| exit | fit level | test level | paired Δ | t |
|---|---:|---:|---:|---:|
| target_1R (incumbent) | +0.01379 | +0.01354 | +0.00000 | +0.00 |
| target_1.5R | +0.02024 | +0.01960 | +0.00606 | +1.32 |
| **time_60m** | +0.01386 | **+0.02381** | +0.01027 | +1.06 |
| time_240m ← *fit pick* | **+0.03126** | +0.01853 | +0.00499 | **+0.64** |
| close | +0.03010 | +0.01522 | +0.00168 | +0.21 |

Family-max null, policy labels permuted within each day, 400 draws: median t
+0.92, 95th **+2.42**, max +3.56.

- the fit-chosen exit reaches t +0.64 → **p = 0.652**
- the best exit **in hindsight** reaches t +1.32 → **p = 0.350**

Payout tells the same story: `time_240m` raises the payout probability to 59.17%
but *lowers* the lift over its own null (22.73% vs 23.00%) and raises ruin from
29.0% to **34.6%**. It is faster, not better.

### A control that was run, found invalid, and is recorded

A first placebo permuted the **day labels** within each instrument and returned a
median null t of **+1.99** and p = 0.997. It is invalid: sixteen instruments on
one day move together, so a day mean has far less variance than sixteen
independent trades. Permuting day labels destroys that correlation *at the same
time* as the effect, inflating the null t's. The same class of error as P828's
undersized state family.

The valid replacement permutes **which policy** produced which outcome within
each day — every day keeps its own outcomes and its own clustering, and only the
policy identity is destroyed.

## The prescription the mechanism implied, tested and refuted

If the scaled denominator were the obstacle, a stop at a **fixed** number of
basis points would decouple it. P828 swept eleven stop policies and all eleven
were scaled — OR multiples, ATR multiples, realised-vol multiples, the structural
edge. **A fixed distance was untested.**

| stop | fit R | test R | t | survive | target | stopped |
|---|---:|---:|---:|---:|---:|---:|
| 1.5× OR | +0.01379 | +0.01354 | +1.06 | 49.0% | 27.0% | 24.0% |
| 20 bp | −0.27043 | **−0.28058** | **−19.90** | 1.3% | 36.8% | 62.0% |
| 45 bp | −0.02397 | −0.02150 | −1.48 | 17.9% | 40.9% | 41.3% |
| 90 bp ← *fit pick* | +0.01794 | +0.01182 | +0.99 | 54.5% | 23.4% | 22.1% |

Paired against the scaled stop: **−0.00172 R at t −0.26, p = 0.890.**

The quintile spread does widen (0.03995 → 0.06486 R), and one cell in ten reaches
t +2.04 — which is what a search of that size produces on nothing.

> **The scaled denominator was the explanation, not the obstacle.**

## Phase 9 — the verdict

**E — None**, with **D** as the strongest signal and the weakest value.

| | |
|---|---|
| **A, Prediction** | **REFUTED.** Best held-out AUC for profitability is 0.5245 over twelve pre-entry states |
| **B, Information** | **REFUTED** by P827: 311 states, 1.02 millibits, best gain p = 0.080 |
| **C, Actions** | **REFUTED** by P828, and again here: the exit menu's fit choice at p = 0.652, hindsight best at p = 0.350 |
| **D, Survival** | **The strongest signal in the programme and worth zero.** AUC 0.6858 before entry. Every rule built on it returns −0.005 to +0.008 R at p from 0.350 to 1.000 |
| **E, None** | **SUPPORTED** at the margin. The incumbent's held-out edge is +0.01354 R at t +1.06, and three consecutive milestones have failed to improve it |

## Ranked research directions

| # | direction | expected value | P(real) |
|---:|---|---|---:|
| 1 | **Stop searching this strategy; price the evaluation fee and solve the capital frontier** | +23.2 points of payout probability already in hand from risk fraction (P828) | **0.95** |
| 2 | Reduce friction toward P824's measured floor | up to +0.0053 R per trade | 0.80 |
| 3 | Raise statistical power — more instruments, longer history, finer tape | no new edge, but would settle whether +0.0135 R at t +1.06 is real | 0.70 |
| 4 | A different strategy family entirely | unknown by construction | 0.30 |
| 5 | More survival modelling | **zero** | 0.05 |
| 6 | More information or action search | **zero** | 0.03 |

Direction 1 is first because the risk-fraction and concurrency levers are
arithmetic on a barrier problem rather than market claims — they do not need a
null to be believed, only a fee to be priced, and no milestone has ever measured
the fee.

Direction 5 is near-zero not because it is unmeasured but because it is
**understood**: survival is predictable *because* it forecasts the barrier
denominator, and decoupling that denominator does not help.

---

> Profitable trades do not survive. They **resolve** — one in four reaches its
> target and supplies three-quarters of the winnings. The trades that survive are
> the ones whose barriers were set too far apart to reach, and they bleed −0.172 R
> from the fill to the close, monotonically, supplying three-fifths of all losses.
>
> Survival can be seen coming, long before profitability can. That is exactly why
> it is worthless: what makes it visible is the scale of the day, and scale has no
> sign.
