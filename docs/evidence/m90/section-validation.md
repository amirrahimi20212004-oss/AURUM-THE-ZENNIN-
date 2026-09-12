# SECTION 8 — VALIDATION

The required checks, each with the evidence that satisfies it.

## No future information

Spread at tick *t* is `ask_t − bid_t` — both quoted at *t*. No forward-looking
quantity enters any figure in Sections A–E.

## No look-ahead in derived state

`spread_pct` and `spread_zscore` rank each tick against the **sorted previous
block**, never against its own block and never against anything later. The
reference window updates only after a block completes.

*This was a bug during development and is recorded rather than hidden.* The
first implementation carried a performance guard that silently returned `None`
once the rolling window exceeded 50,000 ticks — which would have disabled the
percentile for the overwhelming majority of the sample while appearing to work.
It was caught by a lint rule flagging an unused z-score variable, which prompted
a re-read of the function. The block-trailing design replaced it.

## No survivorship assumptions

Every tick in the exported window is used. Nothing is filtered on outcome, on
spread magnitude, or on session. The only exclusions are structural and counted:
rows with a null bid or ask (**0** in XAU, **0** in EUR) and exact duplicate
`(ts, bid, ask)` triples.

## Reproducible sample counts

| quantity | value |
|---|---|
| XAU/USD usable ticks | **9,554,056** |
| XAU/USD negative spreads | 0 |
| XAU/USD ticks in declared weekend closure | 0 |
| EUR/USD usable ticks (3 years retrieved) | **3,117,309** |
| EUR/USD negative spreads | 0 |
| EUR/USD ticks in declared weekend closure | **2,536 (0.081%)** |

Both instruments are reproduced by re-running `spread_analysis.py` against the
same exports; the export jobs are deterministic for a fixed `(dataset, symbol,
start, end)`.

## Two data-integrity findings this produced

**Zero negative spreads in 13.06 million ticks across two instruments.** Bid and
ask are not transposed anywhere in either schema — which matters, because the
commodity schema names its bid column `price` and a transposition would have
been easy to miss.

**EUR/USD has 2,536 ticks inside the declared weekend closure; XAU/USD has
none.** DOC-07 §2/§3 declares `[Friday 22:00 UTC, Sunday 22:00 UTC)` as expected
closure. Gold's tape honours it exactly. The FX tape does not, at a rate of
0.081%. Small, but it means any FX study assuming the closure window is empty
is wrong, and the exception should be handled explicitly rather than assumed
away.

## Known limitations, stated

- **Slippage is not measured and cannot be** without execution records. Every
  cost figure is the quoted spread and is therefore a **floor**, not an estimate.
- **XAU/USD has no year-over-year evidence.** 2.6 months in one year.
- **EUR/USD multi-year coverage was incomplete at the time of writing** — 3 of
  17 years retrieved, the rest still pulling against the 5-exports/hour cap.
- **Regime partitioning was not performed.** The regime reconstruction covers
  2021–2024; the XAU tick window is 2026. They do not overlap, so regime
  labels would have had to be manufactured. Deferred rather than estimated.
