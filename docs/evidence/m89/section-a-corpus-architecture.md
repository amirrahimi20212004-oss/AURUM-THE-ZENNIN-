# SECTION A — CORPUS ARCHITECTURE

## What was built

**`m89_participant_corpus.json`** — 243,676 XAU/USD 5m states,
2021-01-03 → 2024-07-01, each carrying participant state alongside the M81
contamination-free price features and six forward horizons.

| layer | source | coverage |
|---|---|---|
| market state | M81 corpus (`state_sampler`, `label_start_offset=1`) | 243,676 (100%) |
| **positioning** | LSE `/ref/cot`, gold (GC), joined on **`release_date`** | **243,676 (100.00%)** |
| **tick activity** | `candles.volume` (= tick count on spot), trailing 20-session percentile | **243,476 (99.92%)** |
| **cross-market** | EUR/USD + NAS100 5m contemporaneous returns | **68,180 (27.98%)** |
| dealer quote state | — | **0 — structurally impossible, see below** |
| options / gamma / term structure | — | 0 — requires recorder accumulation |

## The structural fact that shapes everything

**Spread cannot be attached to this corpus, and no amount of engineering
changes that.**

XAU/USD tick bid/ask begins **2026-04-27**. The state corpus ends
**2024-07-01**. The two windows do not overlap by a single day.

This is not a gap to be filled — it is a disjoint. Dealer-quote features and the
deep state corpus describe different eras of the same instrument. Any study
wanting both must either wait for the tick tape to grow, or move to an
instrument where they coexist.

**They do coexist on EUR/USD.** FX tick history runs to 2009, and the FX tick
schema is *different* from commodity:

| dataset | schema | implication |
|---|---|---|
| commodity (XAU) | `ts, symbol, price, volume, ask` | `price` **is** the bid; `volume` is a tick count |
| **fx (EUR/USD)** | `ts, symbol, bid, ask` | **explicit bid and ask, 100% populated back to 2010** — but **no volume column at all** |

Verified on a 2010 export: 386,354 ticks, `ask` non-null in **100.00%**. So
EUR/USD supports 17 years of dealer-quote research and **zero** tick-activity
research, while XAU/USD supports the reverse. No single instrument supports both
deeply.

## Corpus tiers this forces

| tier | instrument | span | carries | states |
|---|---|---|---|---|
| **T1 — deep** | XAU/USD 5m | 2021-01 → 2024-07 | positioning, tick activity, cross-market | **243,676 (built)** |
| **T2 — quote** | EUR/USD | 2009 → present | spread, quote dynamics; **no tick volume** | not yet built |
| **T3 — recorded** | crypto / options | starts when a recorder starts | order flow, OI, gamma | 0 |

T1 exists now. T2 is the substrate M88 recommended and is buildable today. T3
accrues one day per day from whenever recording begins.

## Cross-market coverage is 28%, and that is correct

NAS100 trades roughly 14:30–21:00 UTC; XAU/USD trades nearly around the clock.
A state during the Asia session has no contemporaneous NAS100 bar, and the
attacher returns **None** rather than the nearest available — forward-filling
across a closed market would import a later price.

So 28% is not a defect to be repaired. It is the honest overlap, and any
cross-market study is confined to it.

## Storage note

246 MB JSON. Adequate for research at this scale, and deliberately the same
format as every prior corpus so existing analysis code reads it unchanged. A
columnar format becomes worthwhile at T2 scale (EUR/USD ticks number in the
hundreds of millions), not here.
