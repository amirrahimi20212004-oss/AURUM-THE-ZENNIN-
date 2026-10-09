# M84 PHASE 7 — DECISION MATRIX

One choice. No ranking.

## The choice

> ## **E — Stop market-edge discovery entirely.**

## Why the other four are not chosen

### A — Acquire quote-level data

The strongest rival, because the largest single term in the stopping criterion
is **assumed, not measured**: the 0.25 friction is slippage 0.10 (measured on
fills) plus a spread of 0.15 that nobody has ever measured. Concluding "stop"
from an assumed number would repeat exactly the failure M80 caught.

So it was quantified rather than argued:

| assumed spread | friction | h=12 shortfall | h=72 shortfall |
|---|---|---|---|
| 0.15 (current) | 0.25 | 4.14× | 2.15× |
| 0.10 | 0.20 | 3.31× | 1.72× |
| 0.05 | 0.15 | 2.48× | 1.29× |
| 0.02 | 0.12 | 1.99× | 1.03× |
| **0.00 (impossible)** | **0.10** | **1.66×** | **0.86×** |

At a **physically impossible zero spread**, the 60-minute horizon is still
1.66× short of break-even — and break-even buys zero profit. Only the 6-hour
horizon reaches 0.86×, at a spread that cannot exist. DOC-16 §5 puts gold
spreads at "tens of cents"; 0.15 sits inside that range, so the measurement
would most likely confirm it.

**Quote data would settle a question, not change a verdict.** It cannot be the
destination for a year of work.

### B — Acquire order-book data

Scored **None** in Phase 3. M83's failures are two sign reversals, a
non-monotone conditional mean, and a friction gap. Depth speaks to none of
them and does not enter the friction arithmetic. It would open a different
programme, not rescue this one.

### C — Shift to higher timeframes

**This is the option the evidence most clearly rules out**, and it is the one
that looks most attractive from the friction table alone. The required IC falls
81× from 5 minutes to 12 days, and seven cells cross below break-even.

Every one of those cells sits **below its own block-permutation noise ceiling**
(0.10×–0.84×, seven of seven). Block-permuted data routinely produces larger
correlations there than the real data does. Reaching a measurable signal at
those horizons requires **20 to 244 years** of history.

Shifting to higher timeframes means moving to where the economics might work
and the measurement provably cannot. It would produce results that cannot be
distinguished from noise, which is worse than producing none.

### D — Focus on execution research

The most defensible rival on track record: every finding Aurum scores 4–5 on
trust is about its own execution model, and both of the only two hypotheses
that ever passed (H-M76-3, H-M76-6) were execution. Stop overshoot accounts for
7.21 of the 11.34 percentage-point win-rate shortfall, and that answer is
inherited by every future strategy.

It fails on the same arithmetic as A. Execution research reduces friction;
friction reduction has a hard floor at 0.10 (measured slippage alone), and at
that floor the best measurable horizon is **still 1.66× short**. Worse, Phase 5
shows Trend Pullback's 29.2% win rate is below the **33.3%** it would need with
flawless execution and the designed 2:1 payoff intact. Execution research makes
a loser lose less. It cannot make a non-edge into an edge.

## Why E

Five independent lines, any two of which would be sufficient:

1. **Magnitude.** Break-even requires explaining 0.22%–3.09% of forward-return
   variance. The best contamination-free relationship in 243,676 states explains
   **0.0125%**. That is 18×–357×, not a near miss.
2. **More data makes it worse.** Another 1,000,000 states moves the h=12 gap
   from 17.4σ to 39.4σ. Sample size shrinks the error bar around an effect that
   is too small; it does not enlarge the effect.
3. **The affordable horizons are unreachable.** 20–244 years of history.
4. **No counterfactual scores High.** The best is volume at Moderate — and
   volume is already in the database, populated on all 247,737 XAU/USD 5m
   candles, and was used in none of M76–M83.
5. **Friction cannot be argued away.** Even at an impossible zero spread, the
   gap does not close.
6. **The two curves never overlap.** Signal-to-noise is flat at ~1.97× its
   block-permutation ceiling from 5 to 60 minutes — the whole range where
   friction is 20.6×–4.1× away — then collapses to 1.05× at six hours, where
   friction is still 2.1× away. Beyond that the effect is below its own noise
   floor. There is no horizon where the effect is both measurable and
   affordable.

## What E does and does not mean

**E is scoped to market-edge discovery.** It is not a verdict that Aurum is
without value, and it does not stop the platform.

It does mean: no further feature screens, no further conditional searches, no
further instruments added in the hope of finding predictive structure, no
strategy built on anything in M76–M83.

Three bounded closing actions remain, and none is a discovery programme:

- **Measure the spread.** Not to reopen the question — to replace the one
  assumed number in the stopping criterion with a measured one, so the
  conclusion rests entirely on measurement. Bounded task, definite end.
- **Confirm `volume_semantics`.** A populated channel with unverified units is
  an open governance item regardless of whether anyone searches it again.
- **Publish the methodological result.** It is the programme's only output with
  durable value, and it is currently spread across 50 scratch files.

## The honest form of this decision

Aurum did not fail to find an edge because it lacked data, lacked a timescale,
or lacked execution quality. It measured 921,119 state-observations and 290
trades carefully enough to establish that the effects present in this data are
one to two orders of magnitude too small to trade — and careful enough to catch
itself when 78% of its headline finding turned out to be subtraction.

The correct response to a well-measured negative result is to accept it.
