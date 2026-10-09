# M93 Part 1 — Order Book Reconstruction Specification

**Tagging:** [FACT] verified by measurement in this repository or read from a
live endpoint. [INFERENCE] reasoned from documented API behaviour, to be
verified in T-1. [SPECULATION] plausible, unverified, not relied upon.

---

## 0. The measurement that determines the design

**[FACT]** Two `/book?level=3` snapshots of BTC-USD taken 61.8 seconds apart,
diffed by `order_id`:

| Quantity | Value |
|---|---|
| Resting orders, snapshot A | 107,429 |
| Resting orders, snapshot B | 107,424 |
| Orders added (persisted to B) | 213 → **3.4/s** |
| Orders removed (present in A only) | 218 → **3.5/s** |
| Orders unchanged | **107,205 — 99.8%** |
| **Matching-engine sequence delta** | **20,269 → 328/s** |

**The book appears 99.8% static across a minute while the engine emitted 20,269
messages.** Snapshot-inferred churn (6.9/s) understates the true event rate
(328/s) by a factor of **48**.

**[INFERENCE]** The gap is orders placed and cancelled entirely between
snapshots. A periodic snapshot is structurally blind to them, and they are the
majority of order-book activity.

**Design consequence, and it is not negotiable:** cancellation behaviour,
replenishment, queue dynamics and spoofing are **invisible to snapshots by
construction**. M93 must consume the event stream. Snapshots serve exactly one
purpose — ground truth for validation — and are never a substitute for events.

## 1. Data sources

| Source | Auth | Status | Role |
|---|---|---|---|
| WS `full` channel | **required** | [FACT] error read verbatim: *"level2, level3, and full channels now require authentication"* | primary event stream |
| REST `/book?level=3` | none | [FACT] 6,624,180 B, 107,429 orders, `sequence` present | initial state + validation ground truth |
| WS `level2_batch` | none | [FACT] 16.3 msg/s carrying 118.0 changes/s | independent cross-check (Tier 3) |
| REST `/trades` | none | [FACT] maker-side semantics verified, permanent test in place | trade cross-check |

## 2. Event lifecycle

**[INFERENCE]** from Coinbase Exchange documented `full`-channel semantics.
Every field and transition below is **to be verified against the live stream in
T-1 before any reconstruction is trusted.**

```mermaid
stateDiagram-v2
    [*] --> PENDING: received
    PENDING --> RESTING: open
    PENDING --> [*]: done (filled / marketable, never rested)
    RESTING --> RESTING: match (maker side, size decrements)
    RESTING --> RESTING: change (size amended in place)
    RESTING --> [*]: done (filled or canceled)
    [*] --> PENDING: activate (stop order, not yet live)
```

**The rule that causes most reconstruction bugs:** `received` does **not** place
an order on the book. Only `open` does. An implementation that adds on
`received` will overstate depth by every marketable order that never rested.

| Event | Book effect | Key fields |
|---|---|---|
| `received` | **none** — record only | `order_id, order_type, side, price?, size?, sequence, time` |
| `open` | **insert** at price, `remaining_size` | `order_id, price, remaining_size, side, sequence, time` |
| `match` | **decrement** maker order by `size` | `maker_order_id, taker_order_id, size, price, side (MAKER), trade_id, sequence, time` |
| `change` | **replace** size with `new_size` | `order_id, price, new_size, old_size, side, sequence, time` |
| `done` | **remove** | `order_id, price?, remaining_size?, reason (filled\|canceled), side, sequence, time` |
| `activate` | none — stop order pending | `order_id, stop_price, side, sequence, time` |

**Edge cases that must be handled explicitly, not defensively ignored:**

1. **[INFERENCE]** `done` for a market order carries no `price` — it never
   rested. Removing by `order_id` alone handles this; removing by `(price,
   order_id)` will silently leak.
2. **[INFERENCE]** `change` for an order not on the book must be **ignored**,
   not treated as an insert. Self-trade-prevention amendments can reference
   orders in `PENDING`.
3. **[INFERENCE]** `match` against an order not in the book means state is
   already wrong — this is a **hard error**, not a warning. Count it and resync.
4. **[FACT]** `side` on a `match` is the **maker's** side. Verified empirically
   in M92: `side="sell"` precedes an uptick 89.5% of the time on live data,
   27.7% for `side="buy"`. Guarded permanently by
   `tests/test_orderflow_maker_side_semantics.py`.

## 3. Sequence handling

**[INFERENCE]** Sequence numbers are per-product, monotonically increasing, and
contiguous on the `full` channel. **T-1 must verify contiguity empirically** —
if they are not contiguous, every gap-detection rule below changes.

```
on message m:
    if m.sequence <= last_sequence:        # duplicate or out-of-order
        drop(m); counters.dropped += 1; continue
    if m.sequence != last_sequence + 1:    # GAP
        counters.gaps += 1
        counters.messages_missed += m.sequence - last_sequence - 1
        enter_resync(reason="gap", at=m.sequence)
        continue
    apply(m)
    last_sequence = m.sequence
```

**A gap is never bridged.** Aurum's Phase 1 failures were all cases where
something looked continuous and was not. A gap marks every downstream
measurement in that interval as invalid and the interval is excluded from
analysis, not interpolated.

## 4. Bootstrap and resync procedure

The classic ordering bug is fetching the snapshot before buffering events. This
sequence avoids it:

```
1. open the websocket, subscribe `full`
2. BUFFER messages — apply nothing
3. fetch /book?level=3  -> snapshot S with S.sequence
4. discard buffered messages where sequence <= S.sequence
5. assert the first surviving message has sequence == S.sequence + 1
      if not: discard S, return to step 2   (bounded: 5 attempts, then FAIL)
6. load S into the book
7. apply the surviving buffer in order, then stream live
```

**Resync** on any gap, integrity violation, or disconnect uses the identical
procedure. Every resync is recorded with `(timestamp, reason, sequence_before,
sequence_after, messages_missed, wall_duration)`.

**[INFERENCE]** A resync costs one snapshot fetch — **[FACT]** measured at
1.1–1.8 s and 6.6 MB. Resyncs are therefore cheap in time and expensive in
bytes; the storage plan in Part 6 accounts for them.

## 5. Failure modes and required handling

| # | Failure | Detection | Handling |
|---|---|---|---|
| F1 | Sequence gap | `seq != last+1` | resync; mark interval invalid |
| F2 | Websocket disconnect | connection close | resync; record downtime |
| F3 | Crossed book (bid ≥ ask) | invariant check every N events | **hard error**, resync, count |
| F4 | Negative or zero size | invariant check on apply | **hard error**, resync, count |
| F5 | `match` against unknown order | lookup miss | **hard error**, resync, count |
| F6 | `done` for unknown order | lookup miss | **soft** — count; expected for orders that never rested |
| F7 | Duplicate sequence | `seq <= last` | drop, count |
| F8 | Clock skew (exchange `time` non-monotonic) | compare to previous | record both exchange and local receipt time; never reorder by `time` |
| F9 | Snapshot/stream mismatch at bootstrap | step 5 assertion | retry up to 5, then FAIL LOUDLY |
| F10 | Silent schema change | unknown `type`, or missing expected field | **halt ingestion** — the M92 maker-side lesson: a venue change that does not fail loudly corrupts everything downstream |

**F10 is the M92 lesson generalised.** Coinbase's `side` semantics would have
silently inverted every order-flow quantity had it changed. Every ingestion
path must assert its schema and halt rather than coerce.

## 6. Reconstruction algorithm

```
STATE
  orders : order_id -> (side, price_mantissa, price_scale, size, seq_opened)
  levels : (side, price) -> ordered list of order_id      # FIFO by open sequence
  last_sequence : int

APPLY(m):
  match m.type:
    received: record only; no book mutation
    open:     orders[m.order_id] = (...)
              levels[(side, price)].append(order_id)      # queue tail
    match:    o = orders[m.maker_order_id] or HARD_ERROR
              o.size -= m.size
              if o.size <= 0: remove(o)                   # `done` usually follows
    change:   o = orders.get(m.order_id)
              if o is None: ignore                        # PENDING amendment
              else: o.size = m.new_size                   # queue position retained
    done:     o = orders.pop(m.order_id, None)
              if o: levels[(o.side, o.price)].remove(order_id)
              else: counters.done_unknown += 1            # soft
    activate: record only
```

**Queue position is `levels[(side, price)].index(order_id)`** — the reason the
`levels` structure keeps insertion order rather than being a size aggregate.
**[INFERENCE]** Coinbase Exchange matches price-time FIFO; **T-1 must confirm**,
because a pro-rata venue makes queue index meaningless.

**Prices are integer mantissa + scale throughout (ADR-0003/0010), never float.**
Float price keys collide and mis-sort, and this project already has that rule.

## 7. Storage schema

Three stores. Events are the record; the rest is derived or auxiliary.

**`events/` — parquet, hour-partitioned, the immutable record**

| Column | Type | Note |
|---|---|---|
| `sequence` | int64 | primary order, per product |
| `exchange_time` | timestamp[us, UTC] | venue clock |
| `recv_time` | timestamp[us, UTC] | **local receipt — never omit; F8 needs both** |
| `type` | dictionary<string> | received / open / match / change / done / activate |
| `order_id` | string | |
| `maker_order_id`, `taker_order_id` | string, nullable | `match` only |
| `trade_id` | int64, nullable | `match` only |
| `side` | dictionary<string> | **maker side on `match`** |
| `price_mantissa`, `price_scale` | int64, int8, nullable | ADR-0003/0010 |
| `size_mantissa`, `size_scale` | int64, int8, nullable | |
| `old_size_mantissa`, `new_size_mantissa` | int64, nullable | `change` only |
| `reason` | dictionary<string>, nullable | filled / canceled |
| `ingest_run_id` | string | fingerprint — Part 5 |

**`snapshots/` — parquet, the validation ground truth**
`sequence, captured_at, side, price_mantissa, price_scale, size_mantissa, order_id, rank_in_level`

**`integrity/` — JSONL, one row per event-interval, never derived from events**
`run_id, window_start, window_end, messages, gaps, messages_missed, resyncs, hard_errors_by_type, crossed_book_count, checkpoints_run, checkpoints_passed, max_level_divergence`

**The integrity log is written by the recorder, not the analysis.** An analysis
that computes its own validity from the data it is analysing has no
independent check. Every M93 result must cite an integrity window, and any
window with a gap is excluded before analysis begins.
