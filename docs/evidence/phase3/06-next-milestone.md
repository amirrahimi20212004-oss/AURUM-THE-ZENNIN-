# Phase 3 Part 6 — The Single Next Milestone

# M93 · Order Book Information Content Pilot

**Research proposal, ready for implementation.**

**This supersedes the Phase 2 roadmap's M93** (generalise F-10 on 17 years of
FX). The reason is a fact I did not check when writing that roadmap: **LSE FX
ticks carry `[ts, symbol, bid, ask]` and nothing else.** Depth of history is
worthless for any class whose required field is absent at every timestamp. The
FX programme remains correct and remains scheduled — it is Part 3 — but it opens
zero new edge classes, and this one opens eight to eleven.

---

## 1. Objective

Determine, in order:

> **Q1 (engineering).** Can Aurum reconstruct a correct order book from an event
> stream and validate it against ground truth?
>
> **Q2 (scientific).** Does order-book state carry information above a
> permutation null, and does it survive measured execution costs?

**Q1 gates Q2.** No predictive question is asked until the book reconstruction
is proven correct. This is the M92 discipline applied before the fact rather
than after: M86 Phase 1 published a price-definition result whose test could not
fail, and M90 published a bimodal-spread finding that was a vendor artifact.
Both passed review. **Validate the instrument, then trust the measurement.**

## 2. Why this milestone and not the other four

| Candidate | Opens new classes | Resolves the MBO decision | P(changes direction) |
|---|---|---|---|
| Generalise F-10 on 17 y FX | **0** | no | ~0.30 |
| Quote-rate channel | 0 | no | ~0.20 |
| Cost surface, 62 pairs | 0 | no | ~0 |
| Artifact archaeology | 0 | no | ~0.15 |
| **Order book pilot** | **8–11** | **yes** | **~0.70** |

Three further reasons:

1. **It is the cheapest resolution of the largest pending decision.** The MBO
   purchase is the only capital commitment on the table and its EV is
   incomputable (Part 4). This pilot resolves the dominant uncertainty term —
   whether Aurum can detect book structure at all — for the price of an API key.
2. **The dominant risk in an MBO purchase is engineering, not market structure.**
   Aurum has never processed order-level data. Book reconstruction, message-rate
   handling and sequence-gap recovery are unsolved here. Discovering that after
   paying is the expensive ordering.
3. **Both outcomes are decisive**, which is the signature of a well-chosen
   experiment. Structure found → price MBO with a measured prior. Nothing found
   on perfect free data → the order-book thesis closes and **Phase 3's premise
   fails**, which is the most important thing Aurum could learn this quarter.

## 3. Data — all verified available on 2026-09-13

| Source | Status | Verified |
|---|---|---|
| Coinbase REST `/book?level=3` | **free, unauthenticated** | 61,403 bids + 45,968 asks, each `[price, size, order_id]`, with `sequence` |
| Coinbase WS `level2_batch` | **free, unauthenticated** | `snapshot` + `l2update.changes` received |
| Coinbase WS `full` / `level3` | **free API key required** | error message read: *"level2, level3, and full channels now require authentication"* |
| Coinbase REST `/trades` | **free, unauthenticated** | maker-side semantics verified, permanent test in place |

**Instrument:** BTC-USD. **Window:** 14 consecutive days.
**Expected volume:** ~277,000 trades/day at the measured 3.21 trades/s →
**~3.9M trades** over the window. Book event volume to be measured in Week 1.

## 4. Method

### Week 1 — Q1, the engineering gate

1. Register a free Coinbase API key; subscribe `full`.
2. Extend `aurum_core.orderflow.recorder.DepthRecorder` from REST snapshots to
   the WS event stream. The JSONL sink, date partitioning and the maker-side
   guard already exist and are tested.
3. Reconstruct the book from `open` / `done` / `match` / `change` events, keyed
   by order ID, sequenced by `sequence`.
4. **Validate against ground truth:** every 60 seconds, pull `/book?level=3` and
   compare the reconstructed book to the snapshot at the aligned sequence.
5. Handle sequence gaps explicitly: on any gap, re-snapshot and record the
   event. Gaps must be counted, never silently bridged.

**Correctness gate — must pass before Week 2 begins:**

- reconstructed top-20 levels match the snapshot at **≥99.9%** of checkpoints
- every sequence gap is detected, logged and recovered
- book state is never negative-size or crossed

### Week 2 — Q2, the measurement

**Pre-register hypotheses, thresholds and kill rules before looking at any
result.** Four classes, in Part 1's ranked order:

| Class | Statistic | Null |
|---|---|---|
| 11 · Trade clustering | self-excitation in inter-arrival times vs a Poisson baseline | time permutation |
| 4 · Replenishment | depth restoration half-life after a liquidity-consuming trade | block permutation |
| 2 · Book imbalance | top-of-book size asymmetry vs next-move direction | block permutation |
| 1 · Queue position | fill rate by position within a level | block permutation |

Every class additionally runs the M92 negative-control battery: **label shuffle,
full shuffle, and block permutation**, with KR-6's threshold — a control
reaching **≥50%** of the real statistic invalidates that campaign.

## 5. Success criteria

| Gate | Criterion |
|---|---|
| **Q1** | ≥99.9% reconstruction agreement; all sequence gaps detected and recovered |
| **Q2** | ≥1 of the 4 classes exceeds its permutation ceiling **and** survives all eight branches of the M92 invariance matrix |
| **Economic** | The surviving class's effect is stated against **measured** friction, not configured. M92 retracted the 0.25 constant; nothing in this milestone may use it. |

## 6. Failure criteria — both are informative, neither is softened

**F1 · Reconstruction fails the gate.** The blocker is Aurum's pipeline, not the
market. Report it as an engineering result, fix it, and **do not proceed to Q2**
— a predictive result on an incorrectly reconstructed book is worse than no
result, because it will look plausible.

**F2 · All four classes sit at or below their permutation ceiling on a correctly
reconstructed book.** This is the important one.

> Aurum would then have tested the price path exhaustively (Phase 1) and the
> order book on perfect free data (Phase 3) and found neither carries
> information it can detect. **The order-book thesis closes, the MBO purchase is
> refused, and Phase 3's founding premise — that remaining edge must come from
> execution behaviour — is falsified.**
>
> The correct conclusion at that point is that Aurum should not be in prediction
> at all, and should redirect entirely to execution measurement and, if the
> business permits, to liquidity provision at small scale.

**F3 · A control ranks ≥50%.** That campaign is invalidated, not reinterpreted.

## 7. Probability of changing the programme's direction

**≈ 0.70.**

| Outcome | P | Direction change |
|---|---|---|
| Reconstruction fails first attempt | 0.30 | **Partial** — engineering milestone inserted; MBO decision deferred |
| Clean reconstruction, ≥1 class clears null and survives invariance | 0.40 | **Yes** — price MBO with a measured prior; order-book programme opens |
| Clean reconstruction, nothing clears null | 0.20 | **Yes, decisively** — thesis closed, MBO refused, redirect |
| Clean reconstruction, a class clears null but fails invariance | 0.10 | **No** — a Phase 1-shaped result; continue as planned |

## 8. Known limitations, stated in advance

**It is crypto, not the asset class Aurum wants to trade.** A positive result
does not transfer automatically to FX or metals — market structure, participant
mix and regulation all differ, and crypto's weaker enforcement means the spoof
base rate is probably higher.

**It is still the right first step**, because the two questions it resolves are
**asset-agnostic**: can this pipeline handle order-level data, and can this
methodology detect book structure when the data is perfect? Both must be yes
before spending on MBO, and neither requires the target asset class to answer.

**A negative result is weaker than a positive one.** Finding nothing in crypto
does not prove nothing exists in FX. The proposal treats F2 as closing the
thesis anyway — because if Aurum cannot find structure in the most
microstructurally chaotic, least efficient, least policed market available with
perfect free order-level data, the prior that it will find it in institutional
FX with worse data is low enough to act on.

## 9. Effort

| | |
|---|---|
| **Engineering** | ~2 weeks — 1 for recorder and reconstruction, 1 for measurement |
| **Data cost** | **$0** |
| **Infrastructure dependency** | **A persistent host.** The recorder cannot run in an ephemeral container. This is critical-path item I-1 from the Phase 2 roadmap and is still not done. |
| **Reused from M92** | `orderflow.recorder`, `JsonlSink`, maker-side guard, negative-control battery, invariance matrix |

**The one blocker that is not research:** nothing is accumulating today, and this
milestone cannot start without somewhere to run a 14-day recorder. That should
be arranged before the milestone opens, not during it.
