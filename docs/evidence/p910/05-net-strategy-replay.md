# P910 Phase 3 — Net Strategy Replay: BLOCKED

## The strategy that was to be replayed

P909 named it as "the admissible FTMO 1-Step policy (1.4% per trade, one
trade a day, wide stops)" (`p909/00-capital-acquisition-reality-check.md`,
section 10).

## Why it cannot be replayed

That specification is a **sizing policy over a synthetic return
stream**:
- an i.i.d. Bernoulli trade with win rate 0.5 and a payoff chosen to hit
  a stated net edge;
- winners' MAE drawn U(0, 0.6 R).

It is missing the rules a replay needs:

| a replay needs | P909 provides |
|---|---|
| instrument(s) | none ("CFDs" generally) |
| entry rule (signal, time, order type) | none |
| stop rule ("wide stops" in what unit?) | none |
| exit and target rule | none (the payoff b is solved from the assumed edge) |
| session and holding rule | "one trade a day" |
| data with discovery, validation and holdout splits | none: no market data enters the engine |

Under the frozen rule in `01-preregistration.md`, Phase 3 is **BLOCKED**.
No strategy was invented, chosen or optimised to unblock it.

## Was any earlier milestone's strategy a candidate?

None is specified **and** validated. Each was checked:

| candidate | status | why it is not replayed |
|---|---|---|
| P834 ORB (opening-range breakout) | fully specified, preregistered | the verdict was A ("nowhere this study can defend"): +0.00140 R per trade, day-clustered t +0.36 on the evidence-grade subset. The 1-minute range's +0.036 R was a look-ahead artefact, as P834 itself found. Replaying it net of FTMO costs could only lower a figure that is already zero |
| P904 forced-flow mechanisms (7) | preregistered | all 7 FAIL. H1 (balanced-fund month-end) was not judged, and P907 found it has no risk capacity for a prop account |
| P908 trend replication | a degradation model, not a strategy ("Do not build a strategy") | no rules. Also terminated by measured swaps (04) and incompatible with 1-Step funded weekend flattening |

## What could be computed without a strategy

Because no specified strategy exists, the requested replays (gross, net,
stress, gap, breach and financing sensitivity on chronological splits)
have no input. What **can** be stated:

1. **Financing sensitivity** applies to any multi-day holding (04):
   - Long index CFD: 0.008–0.032 R per night at a 1-ATR stop.
   - Long FX: up to 0.020 R per night.
   - A 10-night hold at a 2-ATR stop costs roughly 0.04–0.16 R in
     financing alone on the long side of indices.
2. **Commission sensitivity** for intraday trading is negligible on
   index CFDs (0) and metals (0.0013 R).
3. **Spread and slippage** are UNOBSERVED. The break-even spreads in 04
   are the test any future observation must pass.
4. **Gap and breach.** The engine's losers lose exactly 1 R. With
   overnight holds, a gap through the stop can exceed 1 R and, under
   FTMO's equity-based daily limit, breach it. This is untested because
   there is no strategy and no FTMO tape.

## What unblocks Phase 3

A strategy with written entry, stop, exit, instrument and session rules,
preregistered before data are examined, with a chronological holdout.
Producing one is edge research. That is the "RESEARCH EDGE" direction in
07, not something P910 may do.
