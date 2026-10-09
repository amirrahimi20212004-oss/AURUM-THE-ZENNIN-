# Phase 3 Part 3 — EUR/USD Research Programme

**Scope constraint, stated before the milestones: the 17-year EUR/USD dataset is
a quote feed.** `ts, symbol, bid, ask`. No trades, no sizes, no volume. Of the
fifteen edge classes in Part 1, it supports **class 14 fully and class 3
partially**. Everything below is built inside that constraint, and no milestone
claims more than the fields allow.

This is a smaller programme than the dataset's size suggests. That is the
honest consequence of S-1, not a lack of ambition.

---

## Sizing and cost, measured

| Quantity | Value |
|---|---|
| Ticks | **890,956,197** |
| Span | 17.0 years (2009-09-25 →) |
| Per trading day | **201,574** (260 d/y basis) |
| Mean rate | 2.3 ticks/second, 24-hour basis |
| Exports at the 2.5M-row cap | **356** |
| **Retrieval runtime** at 13 min/export | **77.2 hours ≈ 3.2 days continuous** |
| Storage at 6.16 B/row measured | **5.5 GB** (against a 50 GB/month cap) |
| Multiple of M91's in-sample varying subset | **363×** |

**Power is not the binding constraint and will not be.** The standard error of a
proportion falls from 0.00032 at M91's n to **0.000017** at full scale. M91's
largest measured effect was an excess of **+0.4182** — four orders of magnitude
above the noise floor at this sample size.

**What the extra data buys is not significance. It is regime coverage**: 17
years spans 2008's aftermath, the 2011 euro crisis, the 2015 SNB de-peg, 2020,
and the 2022 rate cycle. M91's finding rests on 52 days of one regime.

---

## M93 · Generalise or kill F-10 across regimes

| | |
|---|---|
| **Question** | Is execution-state long memory a property of dealer-quoted markets, or of XAU/USD in one 52-day window? |
| **Method** | M91's pipeline, **methodology frozen**: pinned-stretch exclusion, p75/p90 thresholds from a training slice, Markov-surrogate excess at k ∈ {1,5,30,60}, run-permutation null, full-shuffle negative control. Applied per year, then per regime. |
| **Sample** | 891M quotes → expect ~250M in the varying subset after pinning exclusion, based on M91's 28.55% ratio. |
| **Power** | Overwhelming. Every fold of one year has ~52M ticks, 21× M91's whole in-sample set. |
| **Runtime** | 3.2 days retrieval + ~2 days compute. |
| **Failure rate** | **P(kill) ≈ 0.30.** F-10 passed out-of-sample once, on an adjacent month in the same regime. Seventeen years is a materially harder test. |

**Success:** Markov excess retains sign in ≥90% of pair-years across ≥10 years,
on frozen thresholds.

**Kill:** excess collapses or reverses. F-10 is archived and **Phase 3 begins
with zero surviving findings** — which must be reported as the headline, not
softened.

## M94 · The quote-rate channel — class 3's testable half

| | |
|---|---|
| **Question** | Liquidity withdrawal has a quote-only signature: makers widen *and* slow down before they step away. Does quote-update **rate** carry information about subsequent spread state beyond what the spread itself carries? |
| **Why it is not price-path research** | The subject is the arrival process of quotes, not the path of prices. No OHLC feature, no candle, no directional label appears anywhere. |
| **Method** | Inter-arrival times as the primary series. Test whether rate adds to the M93 transition model — a nested-model comparison, which either improves on the spread-only baseline or does not. |
| **Sample** | 891M inter-arrival observations. |
| **Power** | Not binding. |
| **Runtime** | ~3 days compute on M93's retrieved data. No new retrieval. |
| **Failure rate** | **P(no improvement) ≈ 0.45.** |

**Kill:** rate adds nothing beyond the spread baseline in a nested comparison →
class 3's quote-only half is closed and only the depth version survives, which
LSE cannot supply.

## M95 · The execution cost surface, 62 pairs × 17 years

| | |
|---|---|
| **Question** | What does trading cost as a function of instrument, session, regime and time — measured rather than configured? |
| **Method** | M90's measurement at scale, with M91's two mandatory exclusions applied automatically through `validation_rules.yaml`. |
| **Sample** | 36.5 billion ticks across 62 pairs. |
| **Runtime** | **Retrieval dominates: ~14,600 exports ≈ 132 days at 13-min pacing.** This must be scoped down — 8–10 representative pairs, not all 62 — or run as a background accumulation over months. |
| **Failure rate** | n/a. Measurement, not hypothesis. |

**Success:** `CostModel` receives measured spread per instrument, closing
**B-03's spread half** — open since DOC-11 was written. Slippage stays open; it
needs fills.

**Scoping note:** the full 62-pair retrieval is a quarter of a year of continuous
pulling. The milestone as designed is 8–10 pairs; the rest is background.

## M96 · Seventeen-year artifact archaeology

| | |
|---|---|
| **Question** | M91 found two encoding artifacts in four months of 2026 data — hour-stamping and a foreign-quote block. Both were invisible until looked for. **What is in the other sixteen years?** |
| **Method** | Run `validation_rules.yaml` VR-001 (pinned fraction) and VR-002 (spread density gap) across every instrument-day of the retrieved history. Pure detection; no hypothesis. |
| **Sample** | Every day of every retrieved pair. |
| **Runtime** | Runs inside M93's ingestion at negligible marginal cost. |
| **Failure rate** | n/a. |

**Why this is not optional.** M90 published a bimodal-spread finding that was an
artifact. M86 published a price-definition result whose test could not fail
because 84% of its window was hour-stamped. Both passed review. **The base rate
of undetected vendor artifacts in this data is not low, and every M93–M95 result
inherits whatever is in the other sixteen years.**

This milestone costs almost nothing and protects all the others. It should run
*before* M93's results are believed, not after.

---

## Programme summary

| # | Milestone | New retrieval | Compute | P(kill) |
|---|---|---|---|---|
| M93 | Generalise or kill F-10 | 3.2 days | ~2 days | **0.30** |
| M94 | Quote-rate channel | none | ~3 days | 0.45 |
| M95 | Cost surface, 8–10 pairs | ~10 days | ~2 days | n/a |
| M96 | Artifact archaeology | none | marginal | n/a |

**Expected outcome of the whole programme, stated honestly.** Two of the four
milestones can fire a kill, and their kill probabilities are 0.30 and 0.45.
The joint probability that **both** hypothesis-bearing milestones survive is
roughly **0.7 × 0.55 ≈ 0.39**.

The most likely single outcome of the EUR/USD programme is **a better-measured
cost surface, a verified artifact history, and F-10 either generalised or
archived.** No new edge class opens, because the data does not contain the
fields any new class requires.

**That is the correct expected value to plan against**, and it is the reason
Part 6 does not choose any of these four milestones.
