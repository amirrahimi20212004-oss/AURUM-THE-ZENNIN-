# M93 Part 6 — Pilot Data Collection

All rates measured on live BTC-USD, 2026-09-13. **[FACT]** unless marked.

---

## 1. Measured throughput

| Quantity | Measured | Method |
|---|---|---|
| **Matching-engine message rate** | **328 /s** | sequence delta 20,269 over 61.8 s |
| Price-level changes (`l2update`) | 118.0 /s | 90 s WS capture, 10,588 changes |
| `level2_batch` envelopes | 16.3 /s | same capture |
| Trades (`match`) | 2.6 /s | same capture |
| Resting orders on the book | **107,429** | `/book?level=3` |
| Snapshot size | **6,624,180 B** | same |
| Snapshot fetch latency | 1.1 – 1.8 s | two fetches |
| **Event-stream compression** | **4.39×** gzip-6 | 1,698 captured messages, 1.65 MB → 377 KB |
| Snapshot compression | 2.29× gzip-6 | 6.95 MB → 3.04 MB |

**The 328 /s figure is the planning rate for the `full` channel.**
**[INFERENCE]** — it assumes every matching-engine sequence corresponds to one
client-visible `full` message. **T-1 verifies this directly** by comparing
observed message count against sequence delta over an hour. If the ratio is
materially below 1.0, every storage figure below scales down with it.

## 2. The finding that changes the collection design

**[FACT]** Diffing two `level=3` snapshots 61.8 s apart by `order_id`:

| | |
|---|---|
| Orders added (persisted) | 213 → 3.4 /s |
| Orders removed | 218 → 3.5 /s |
| **Orders unchanged** | **107,205 — 99.8%** |
| **Sequence delta over the same window** | **20,269 → 328 /s** |

**Snapshot-inferred churn understates the true event rate by 48×.** The book
looks 99.8% static across a minute during which the engine emitted 20,269
messages. The missing activity is orders placed and cancelled entirely between
snapshots — **structurally invisible to any snapshot-based recorder.**

**Design consequences:**

1. **Snapshots cannot substitute for the event stream** for F2, F3, F4, F6, F7,
   F13, F14 — the seven features M93 exists to test.
2. A snapshot-only fallback (if authentication cannot be obtained) does **not**
   reduce M93's scope. It **cancels** it. That is a go/no-go, not a degradation.
3. Snapshot cadence is a **validation** parameter, traded off against storage
   in §4 — not a data-richness parameter.

## 3. Storage

At 328 msg/s with gzip at the measured 4.39×:

| Duration | Events raw | **Events gzipped** |
|---|---|---|
| 7 days | 43.6 GB | **9.9 GB** |
| 14 days | 87.3 GB | **19.9 GB** |
| 30 days | 187.0 GB | **42.6 GB** |

*(220 B/message, lean JSON. At a verbose 320 B/message: 14.5 / 28.9 / 62.0 GB
gzipped. **[INFERENCE]** — message size is measured in T-1 and the plan is
re-costed then.)*

Validation snapshots at 3.04 MB gzipped each:

| Cadence | Per day | 7 d | 14 d | 30 d |
|---|---|---|---|---|
| every 1 min | 4.37 GB | 30.6 | 61.2 | 131.2 GB |
| every 5 min | 0.87 GB | 6.1 | 12.2 | 26.2 GB |
| **every 15 min** | **0.29 GB** | **2.0** | **4.1** | **8.7 GB** |
| every 60 min | 0.07 GB | 0.5 | 1.0 | 2.2 GB |

**Recommended: every 15 minutes.** [INFERENCE] It yields 2,880 checkpoints over
30 days — enough that a 99.9% agreement target is measured against ~3 permitted
failures rather than being unfalsifiable, while costing 8.7 GB against the
event stream's 42.6.

**Total 30-day budget: ~51 GB gzipped** (42.6 events + 8.7 snapshots), before
parquet conversion. Parquet with dictionary encoding on `type`, `side` and
`reason` **[INFERENCE]** should land below the gzip-JSON figure.

## 4. Minimum duration — determined by power, not convenience

Effective independent samples at horizon `h` over `D` days ≈ `D × 86400 / h`.
With the Part 4 frozen design — 8 × 8 bins, `Z` as 3 principal components at 4
bins — the conditioning table has **4,096 cells**, requiring **40,960
observations** at a 10-per-cell floor.

| Horizon | 7 days | 14 days | 30 days |
|---|---|---|---|
| 1 s | 604,800 ✅ | 1,209,600 ✅ | 2,592,000 ✅ |
| 5 s | 120,960 ✅ | 241,920 ✅ | 518,400 ✅ |
| 30 s | 20,160 ❌ | 40,320 ⚠️ | 86,400 ✅ |
| 60 s | 10,080 ❌ | 20,160 ❌ | **43,200 ✅** |

**Minimum recording duration: 30 days.**

- **7 days** supports h ≤ 5 s only. The 30 s and 60 s horizons would be
  underpowered and must not be reported.
- **14 days** is marginal at 30 s and **short at 60 s**.
- **30 days** clears every frozen horizon.

**This corrects the 14-day figure I proposed in the Phase 3 roadmap.** That
number was chosen before the conditioning design was fixed; once the cell count
is known, 14 days does not support the longest horizons.

**If 30 days is not acceptable**, the honest alternatives are to drop the 60 s
horizon from the pre-registration *before recording* (not after seeing results),
or to coarsen the conditioning to 3 bins on `Z` — 1,728 cells, 17,280 required —
which brings 14 days into range at 30 s but still not at 60 s. **Either change
is a pre-registration amendment with a recorded reason.**

## 5. Minimum event counts

Over 30 days at measured rates:

| Stream | Count |
|---|---|
| Order-lifecycle events | **~850 million** |
| Trades | **~6.7 million** |
| Price-level changes | ~306 million |
| Validation checkpoints | 2,880 |

**[INFERENCE]** Feature-specific adequacy: F7 (cancellation cascades) and F4
(replenishment) are event-count-bound rather than horizon-bound and are
comfortably served at ~850M events. F14 (inventory proxy) is bound by
*participant* count, which is unobservable — it remains the weakest feature
regardless of duration, as Part 3 states.

## 6. Operational requirements

| Requirement | Detail |
|---|---|
| **Persistent host** | 30 days continuous. **[FACT]** This is critical-path item I-1 from the Phase 2 roadmap and is **not done**. M93 cannot start without it. |
| Disk | **~60 GB** with headroom |
| Network | 70–103 KiB/s sustained inbound |
| Uptime | Reconnect-and-resync on every disconnect; downtime logged, affected intervals excluded |
| Credential | Free Coinbase API key for `full`. **[FACT]** Verified requirement — the WS refuses the channel unauthenticated. |
| Monitoring | Daily integrity digest: gaps, resyncs, hard errors, checkpoint agreement. **A run that silently degrades is the M90 failure mode.** |
