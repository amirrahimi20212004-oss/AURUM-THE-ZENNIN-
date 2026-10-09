# PHASE 1 — M83's MECHANISM IS FALSIFIED

M80 recorded this question as unanswerable:

> *"Whether the residual mean reversion is genuine or microstructure noise
> requires bid/ask. The corpus has none. The question is not open pending
> analysis — it is **unanswerable with this data**."*

M85 called settling it *"the single highest-information measurement in the
entire reset."* The LSE audit found bid and ask in the tick tape. This is that
measurement.

## What was being tested

M83 concluded the surviving OHLC effect was **Roll (1984) bid-ask bounce**. The
LSE audit then proved Aurum's corpus is a pure **bid** series — and a bid-only
tape *cannot* exhibit Roll bounce, because bounce requires transaction prices
alternating between bid and ask. M83's mechanism could not be right as stated.

Two candidates remained, with opposite predictions:

| candidate | prediction on MID prices |
|---|---|
| **Spread-driven** (bounce-like) | effect **weakens materially** — it lives in the quote side |
| **Price-process** (quote revision) | effect **survives** — mid inherits it |

## Method

11,959,456 unique XAU/USD ticks, 2026-04-27 → 2026-08-07 (3.4 months), each
carrying bid, ask and timestamp. Three 1-minute OHLC series were built from
**the same ticks over the same window**, differing only in price definition:
BID (`price`), MID (`(bid+ask)/2`), ASK.

On each: M83's subject `distance_from_prev_low = C_t − L_{t−1}`, with the M81
contamination-free label anchored at `C_{t+1}`. Ceilings are block permutations
(block = horizon, 400 draws, 95th percentile of |IC|). Bars are required to be
contiguous; no comparison crosses a gap.

Measured spread over the window: median **0.6100**, p05 0.4560, **p95 2.5500**.

## Result

| series | h | bars | n | IC | ceiling | ratio |
|---|---|---|---|---|---|---|
| **BID** — what Aurum's corpus is | 3 | 77,556 | 76,941 | **−0.00884** | 0.00782 | 1.13 |
| **BID** | 12 | 77,556 | 75,956 | **−0.01042** | 0.00918 | 1.14 |
| **MID** — (bid+ask)/2 | 3 | 77,556 | 76,941 | **−0.00882** | 0.00772 | 1.14 |
| **MID** | 12 | 77,556 | 75,956 | **−0.01041** | 0.00920 | 1.13 |
| **ASK** | 3 | 77,556 | 76,941 | −0.00882 | 0.00791 | 1.12 |
| **ASK** | 12 | 77,556 | 75,956 | −0.01040 | 0.00911 | 1.14 |

**The effect is invariant to which side of the quote the series is built from.**
BID → MID changes the IC by **0.2%** at h=3 (−0.00884 → −0.00882) and **0.1%**
at h=12 (−0.01042 → −0.01041). All three ratios sit at 1.12–1.14.

## Verdict

**M83's bid-ask-bounce mechanism is FALSIFIED**, not merely weakened. A
spread-driven effect must attenuate when the spread is averaged out. This one
does not move at all.

The effect is a property of **the price process itself**, present identically in
the bid, the mid and the ask.

## What this does and does not change

**Does not change M83's Grade F.** That verdict rests on a sign reversal across
market type and a non-monotone decile profile — neither depends on the
mechanism. The effect remains real, tiny (1.13× its own noise ceiling) and
untradeable.

**Does change the explanation.** Under M85's Pillar 7 taxonomy the effect moves
out of **class H (measurement artifact)** — where M83 put it — and back to
**class I (Unknown)**. Aurum does not currently have a mechanism for it. Under
M85's own rule, class I expires after one milestone, and the honest position is
that the programme spent M83 confident about a mechanism it has now disproved.

**An incidental replication.** These ICs (−0.0088, −0.0104) were measured on a
different period (2026 vs 2021–24), a different timeframe (1m vs 5m) and a
different price construction than M83's (−0.0136, −0.0112) — and agree in sign
and order of magnitude. The effect's *existence* replicates out of period even
as its *explanation* collapses.

## Method note worth keeping

The bid series reproduces the vendor's own candles exactly (verified: the 1m bar
for 2026-04-27 00:00 matches the tick `price` OHLC to the digit, with volume =
tick count = 224). So the MID series is the first price series in this
programme's history that Aurum constructed itself rather than consumed — and it
is the one that answered a question the vendor's candles could not.
