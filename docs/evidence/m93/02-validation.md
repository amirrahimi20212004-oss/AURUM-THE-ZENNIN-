# M93 Part 2 — Reconstruction Validation

**Pre-registered. No information-content test may run until every tier passes.**

The rule exists because Phase 1 produced two results that passed review and were
wrong about their own instrument: M86 Phase 1 ran a price-definition test on a
window that was ~84% hour-stamped, where the two series were affine shifts of
each other and the test **could not fail**; M90 published a bimodal-spread
finding that was a vendor artifact. **[FACT]** Both were caught later, by M92
and M91 respectively.

---

## How accuracy is measured

**The single headline number is `L20_agreement`.**

> At a **checkpoint**, fetch `/book?level=3`, take its `sequence`, replay the
> reconstructed book to exactly that sequence, and compare the **top 20 price
> levels per side**. A checkpoint **passes** when every one of the 40 levels
> matches on **price and aggregate size** to exact decimal equality.
>
> `L20_agreement = checkpoints_passed / checkpoints_run`
>
> **Target: ≥ 99.9%.**

Four properties of this definition matter:

1. **Checkpoint-level, not level-level.** One wrong level fails the whole
   checkpoint. Averaging over 40 levels would let a persistent deep-book error
   hide inside a 97.5% per-level score.
2. **Exact decimal equality**, via integer mantissa/scale. No tolerance. A
   tolerance would mask exactly the slow size drift that an unhandled `change`
   event produces.
3. **Replay to the snapshot's sequence**, not to wall-clock. Comparing at a
   timestamp compares two different book states and measures latency, not
   correctness.
4. **Top 20 per side is the reported gate; full-book agreement is measured and
   reported alongside** as `LFULL_agreement`. The top of book is what every
   feature in Part 3 depends on; the deep book is where errors accumulate
   unnoticed. Both numbers go in the report.

**[FACT]** A checkpoint costs 6.6 MB and 1.1–1.8 s. Part 6 sets the interval.

---

## Tier 1 — Book consistency (continuous, every event)

Invariants asserted on every applied event. Cheap, and they catch corruption at
the moment it happens rather than at the next checkpoint.

| # | Invariant | Failure |
|---|---|---|
| 1.1 | `best_bid < best_ask` | **hard** |
| 1.2 | every order size > 0 | **hard** |
| 1.3 | `sum(sizes at level) == aggregate level size` | **hard** |
| 1.4 | every `order_id` in `levels` exists in `orders` and vice versa | **hard** |
| 1.5 | `sequence` strictly increasing | **hard** |
| 1.6 | `match` maker order exists | **hard** |
| 1.7 | price on any event is a valid tick multiple | **soft**, counted |
| 1.8 | `done` for unknown order | **soft**, counted — expected |

**PASS:** zero hard violations per 1M events, across the whole window.
**FAIL:** any hard violation that is not immediately followed by a resync.

## Tier 2 — Replay validation (offline, deterministic)

Re-run the stored `events/` through the reconstruction engine from scratch and
compare against the live-computed state.

| # | Check | PASS |
|---|---|---|
| 2.1 | Replay is **byte-identical** to the live run at every checkpoint | 100% — anything less means the engine is not deterministic |
| 2.2 | `L20_agreement` at every checkpoint | **≥ 99.9%** |
| 2.3 | `LFULL_agreement` | **≥ 99.0%**, reported |
| 2.4 | Replaying twice gives identical output | 100% |
| 2.5 | Replay from a mid-window snapshot converges to the same state within 1 sequence | 100% |

**2.1 is the one that catches hidden state.** If live and replay disagree, the
engine depends on something not in the event log — wall-clock, arrival order,
or an uninitialised field.

## Tier 3 — Independent rebuild validation

A second, deliberately different implementation. **[INFERENCE]** Errors
correlated across two implementations of the same spec are spec errors, not code
errors, and only an independent path exposes them.

| # | Check | PASS |
|---|---|---|
| 3.1 | Price-level book from **`level2_batch`** (free, unauthenticated, different channel, different aggregation) agrees with the order-level book aggregated to levels | **≥ 99.5%** of compared checkpoints, top 20 |
| 3.2 | Trades reconstructed from `match` events agree with REST `/trades` on `trade_id`, price and size | **100%** on overlapping IDs |
| 3.3 | Maker-side semantics re-derived from reconstructed matches reproduce M92's result | separation **> 0.30**, sell→uptick **> 0.70** |
| 3.4 | Independent reimplementation by a different author/agent, spec only, no shared code | **≥ 99.9%** checkpoint agreement |

**3.1 is the strongest check available without auth**, because `level2_batch`
is produced by a different code path at the venue and carries no order IDs.
**3.3 re-uses an existing permanent test** rather than inventing a new one.

## Tier 4 — Adversarial corruption tests

Synthetic faults injected into a recorded event log. **Each must be detected;
the engine passes only if it fails loudly.** A test that the engine survives
silently is a **failure of the engine**, not a success.

| # | Injected fault | Required response |
|---|---|---|
| 4.1 | Delete a random 0.1% of events | gap detected, resync, interval marked invalid |
| 4.2 | Duplicate 1% of events | dropped by sequence rule, counted, state unchanged |
| 4.3 | Reorder adjacent events | detected as out-of-order, dropped |
| 4.4 | Corrupt a `size` to negative | invariant 1.2, hard error |
| 4.5 | Corrupt a price to cross the book | invariant 1.1, hard error |
| 4.6 | Drop all `done` events for one order | book grows unbounded → detected by level-size invariant or checkpoint |
| 4.7 | Swap `maker_order_id`/`taker_order_id` on matches | 1.6 hard error, or Tier 3.3 semantics check fails |
| 4.8 | **Invert `side` on every match** | **Tier 3.3 must fail** — this is the M92 failure mode, injected deliberately |
| 4.9 | Truncate the log mid-window | detected at replay; window ends cleanly, not silently short |
| 4.10 | Introduce a 30-minute blackout | resync recorded, interval excluded |

**PASS:** 10 of 10 detected. **FAIL:** any fault absorbed silently.

**4.8 is the most important test in M93.** M92 discovered that Coinbase's `side`
field is the maker's, and that a plausible-looking measurement inverts if it is
misread. Injecting that exact corruption and requiring detection makes the
guard permanent rather than historical.

---

## Gate

```
RECONSTRUCTION_VALID  ⇔
    Tier 1 : 0 hard violations per 1M events
  ∧ Tier 2 : L20_agreement ≥ 99.9%  ∧  replay byte-identical
  ∧ Tier 3 : all four checks pass
  ∧ Tier 4 : 10/10 faults detected
```

**If the gate fails, M93 reports Outcome D (Part 7) and stops.** No feature is
computed, no information test is run, and no statement is made about whether
order-book state contains information — because on an unvalidated book, such a
statement would be unfalsifiable.

**Every published M93 number cites the integrity window it came from, and no
window containing a gap enters any analysis.**
