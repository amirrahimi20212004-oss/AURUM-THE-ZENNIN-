# M85 — Edge Discovery Reset

Design for Aurum as a **Market Participant Intelligence Engine**: a move from
`price → features → prediction` to
`participants → behaviour → flows → impact → prediction`.

The premise, carried from M76–M84: the research process succeeded and the
candidate edges failed. Simple OHLC-derived feature discovery was exhausted in a
measurable way — break-even needs 18×–357× more explained variance than it
produces, more data widens the gap, and the horizons where friction becomes
affordable need 20–244 years of history. That is a verdict on **one discovery
surface**, not on markets.

## Contents

| file | what it settles |
|---|---|
| [`00-foundation.md`](00-foundation.md) | What the reset does **not** change — the break-even arithmetic is surface-independent, and it fixes the programme's success bar in advance |
| [`01-data-reality.md`](01-data-reality.md) | What Aurum actually has, what each pillar needs, and the acquisition tiers — which put the pillars in a very different order from 1→10 |
| [`02-engine-architecture.md`](02-engine-architecture.md) | The L-A…L-F layer model, Pillar 7's taxonomy made falsifiable, and Pillar 8's governance codified from what worked |
| [`03-first-measurements.md`](03-first-measurements.md) | Concrete, pre-registerable first questions per pillar, each with the result that would kill it |
| [`04-risks-and-criteria.md`](04-risks-and-criteria.md) | Quantified success criteria, per-pillar stopping rules, and the five failure modes specific to this direction |

## The three numbers that govern the design

| | |
|---|---|
| **Required IC at 60 minutes** | **0.047** — the bar any participant signal must clear |
| Best contamination-free OHLC result | 0.0112 — so the target is **~4× stronger** |
| Required monotone decile steps | **≥ 7 of 9** — M83's survivor managed 4, against 4.5 by chance |

An IC without a monotone decile profile is not tradeable at any cost level.
M83's entire Grade F verdict turned on this.

## The recommended sequence

```
NOW       volume semantics → volume analysis      (data Aurum already owns, never used)
          regime transitions                      (no new data)
          governance + edge-source taxonomy       (framework)
   ↓
NEXT      COT positioning                         (free, public, needs decades of history)
          cross-market expansion                  (same vendor, 10 more symbols)
   ↓
THEN      quotes / bid-ask (B-03)                 (the only path to MEASURED friction)
   ↓
LATER     order flow → options                    (new vendor AND new data model)
   ↓
TERMINAL  portfolio → participant atlas
```

## Two things to do first

1. **Confirm `volume_semantics` with the vendor.** 247,737 populated XAU/USD
   volume values are uninterpretable until someone answers whether they are tick
   count, notional or contracts. One email; unblocks the only Tier 0 item with
   genuine participant content.

2. **Run V-1.** Partition the surviving OHLC relationship by volume decile. If
   |IC| falls monotonically with volume, M83's quote-process interpretation is
   confirmed directly rather than by proxy. If it is flat, that interpretation —
   which M84's decision rests on — is falsified. It is the cheapest test of the
   programme's own central claim, and it should be run regardless of the reset.

## Inherited discipline, non-negotiable

The **formula audit**: before computing any feature on any new dataset, write
down its formula and its label's, and predict the sign of their correlation from
the algebra alone. M80 did this and was right 10 times out of 10 with no market
data. It cost nothing and caught the largest error in the programme's history.

Every pillar in this reset can rebuild that error on a new surface —
`spread_t = ask_t − bid_t` against a forward return anchored on `mid_t` is the
original error with two prices instead of one.
