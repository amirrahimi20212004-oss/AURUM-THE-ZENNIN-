# SECTION E — RECOMMENDED M88 STUDY

## Recommendation

> ## **M88 — Dealer Quote Behaviour and the Measured Cost of Trading**
> ### EUR/USD and XAU/USD tick-level bid/ask
> **Plus a same-day, non-blocking action: start the Coinbase and CBOE recorders.**

## The study

**Question.** Does dealer quoting behaviour — the spread and its dynamics —
contain information about what happens next, and what does trading actually
cost?

**Two deliverables, deliberately paired:**

1. **A measured friction model (PF-05, PF-01).** Round-trip cost by session, by
   volatility state, by tick-activity state — replacing a configured constant
   that no one ever measured.
2. **A participant-behaviour test (PF-02, PF-03).** Does spread expansion, or
   the frequency of spread-tail episodes, precede volatility expansion or
   directional moves — after the volatility control?

**Data.** Available today, no purchase, no waiting:

| instrument | ticks | span | carries |
|---|---|---|---|
| **EUR/USD** | **890,901,860** | **17 years (2009→)** | bid, ask, tick count |
| XAU/USD | 18,625,376 | 4.5 months | bid, ask, tick count |

EUR/USD is the primary instrument **because of its history, not its liquidity** —
17 years of tick-level bid/ask is by a wide margin the deepest data Aurum has
ever had. XAU/USD is the cross-instrument replication leg, and the one Aurum's
prior nine milestones were run on.

**First thing to verify, cheaply:** that the `ask` column is populated back
through the early FX history. One export settles it. If FX `ask` turns out to
be recent-only, the study narrows to the overlapping window and says so.

## Why this study

**Information gained — maximal.** Every economic verdict from M82 to M86 rests
on a round-trip friction of 0.25 that DOC-11 §5/§11 explicitly defers as
unmeasured. The measured median is **0.61** — 4.1× larger — with p95 at
**2.55**. M84's break-even shortfalls move from 7.2×/4.1×/2.1× to
**17.9×/10.3×/5.3×**. Aurum has been grading its own research against a number
it invented, and this study replaces it.

**Scientific validity — the highest available.** The friction half is an
*observation*, not a correlation: it cannot fail to replicate, because there is
nothing to replicate. The behaviour half is a genuine, falsifiable participant
question with a clean volatility control and a 17-year sample.

**Reusability — total.** Friction enters the denominator of every economic
verdict Aurum will ever issue. A liquidity-state variable feeds every future
conditional study. Neither is specific to a strategy, an instrument, or a
horizon.

**Cost efficiency — the best in the catalogue.** 8–12 hours for the friction
model, 16–24 for the behaviour test, **zero purchase, zero latency**, on data
already downloaded.

## Why not the alternatives

- **Order flow (PF-30/31)** — the best mechanism in the catalogue, and the
  reason the recorders start today. But its sample is currently zero and grows
  at one day per day. It cannot be the *study*; it can only be the *recording*.
- **GEX (PF-40)** — rests on an unobservable dealer-sign assumption, and has no
  free history. PF-42 (pinning) is the right first options test, and it needs
  recorded data too.
- **COT (PF-10)** — already run and rejected on power. Re-testing before the
  1986 backfill would be re-rolling a die and reporting the second throw.
- **Cross-market lead-lag (PF-20)** — strong and cheap, ranked #3. It loses to
  M88 only because friction is *load-bearing for results already published*,
  and lead-lag is not.

## Pre-registration requirements

Fixed before any M88 data is opened:

- Friction reported as the **full distribution** — median, p05, p95 — never a
  point estimate. The 3-week sample said p95 = 0.69; 3.4 months said **2.55**.
  A single number would have been wrong by 3.7×.
- Spread-behaviour tests run **within volatility terciles** and against
  **volatility residuals**. An effect surviving only in one tercile is a
  volatility effect.
- **Decile profile mandatory** alongside every IC.
- Sign must hold on **both** instruments, and in **every year** of the EUR/USD
  sample, unpooled.
- **Holdout: the most recent 12 months of EUR/USD, unopened** until discovery
  and validation are complete.
- Abandonment condition, fixed now: if spread state shows |IC| below its own
  block-permutation ceiling at both horizons on both instruments, PF-02/PF-03
  are **archived** and dealer-behaviour research stops. The friction model still
  stands — it does not depend on the behaviour result.

## What success looks like

**M88 succeeds if Aurum ends it knowing what trading actually costs**, as a
distribution across states, replacing a number it has been assuming for five
milestones.

Anything the behaviour half finds is upside. Given this programme's base rate —
**0 of ~1,280 conditions tested has ever beaten its pre-registered bar** — the
honest expectation is that PF-02/PF-03 are archived, and the friction model is
what M88 delivers.

That is still the highest-value study available, because it is the only one
whose primary deliverable **cannot fail**.
