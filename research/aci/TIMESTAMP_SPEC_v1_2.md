# ACI Timestamp, Provenance and Ingestion Specification v1.2 (governing)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner master authorisation, Phase 1 (ACI defects D-1 … D-4) |
| Supersedes | `TIMESTAMP_SPEC.md` v1.1 (kept unchanged as the record of the previous rule); audit `TIMESTAMP_AUDIT.md` |
| Code | `research/aci/store.py`, `research/aci/ingestion_log.py`, `research/aci/coordinator.py`, `research/aci/stream.py` |

## 1. Timestamps (unchanged from v1.1)

| Field | Set by | Mutable? |
|---|---|---|
| source_event_time | Source | **Never** |
| source_available_time | The source's availability rule | **Never** |
| received_at | Store, at delivery | Never after delivery |
| effective_available_at | Store, at delivery (§2) | Never after delivery |

## 2. Effective availability, with a store-owned frontier (D-1)

```
e0 = max(source_available_time, received_at)
effective = frontier + 1 ns      if the store frontier is set and e0 <= frontier    (LATE_AFTER_FRONTIER)
          = e0                   otherwise                                          (DELAYED_RECEIPT if received_at > source)
```

**The frontier belongs to the store** (`FactStore.frontier`) and is logged. A caller cannot supply or omit it:
`add()` has no frontier argument. Consumers (`Coordinator.advance`) call `commit_frontier(target)` **before** processing
up to target.

**Shared stores.** With several consumers on one store, the frontier is the maximum committed by any of them. Every
consumer therefore sees late facts only after its own processed interval.

**Ingestion states:**

| State | Condition | Behaviour |
|---|---|---|
| INITIAL | No frontier committed yet | effective = e0 |
| NORMAL | e0 > frontier | effective = e0 |
| LATE | e0 ≤ frontier | effective = frontier + 1 ns; quality LATE_AFTER_FRONTIER; source times kept |
| REPLAY | `FactStore.open(log)` | Every logged decision is **re-derived** with the same rules from the logged frontier history and must match byte-for-byte (§4) |

**Consistency of incremental and full computation.**
* The frontier is committed before processing, so no admitted copy can have effective ≤ a committed watermark unless
  it was admitted before that commit.
* Hence, for the final store, `full_recompute` reproduces every committed record exactly. Committed outputs are never
  rewritten.
* A workflow refuses a store whose frontier is behind its watermark (`MissingFrontierContext`), or whose log lacks the
  entry pinned in the workflow manifest (`LogCorrupted`).

## 3. Corrections and lineage (D-2)

| Rule | Behaviour |
|---|---|
| A vintage-v > 1 fact must cite (`revision_of`) the content id of an **admitted** delivery of the **same datum** with vintage **v − 1** | Otherwise REJECTED_INVALID_CORRECTION (logged, never visible) |
| A vintage-1 fact citing anything | REJECTED_INVALID_CORRECTION |
| The cited version is not yet ingested | PENDING_CORRECTION (logged, never visible). Promoted when the target is admitted; at promotion the frontier rule is re-applied. A correction whose target never arrives stays pending and invisible |
| Circular chains | Impossible to construct: `revision_of` is part of the content id, and vintages strictly decrease along a chain. Same-vintage and forward citations are rejected |
| Lineage | `lineage(cid)` walks back to vintage 1. `provenance(base)` lists every delivery with its status. Originals are never modified |
| Reconstruction at T | `visible(base, T)` returns the highest vintage with an effective copy at T |

## 4. Durable ingestion log (D-3)

**Persistence.** The existing project evidence format (`research/market_intelligence/mr1/ledger.py` ChainLog,
reused unchanged) is used: one canonical-JSON line per event, SHA-256 hash-chained.

ACI adds:
* a contiguous sequence number;
* an fsync per append;
* an in-memory mode with the identical chain (tests);
* pinning of (seq, hash) in each workflow manifest.

It is single-writer, local-file storage, with no new infrastructure.

**Events:**

| Event | Fields |
|---|---|
| DELIVERY | Raw delivered fact; received_at; frontier at delivery; status; reason; effective time; quality; receipt basis; content id |
| PROMOTION | Pending correction admitted (or rejected) |
| FRONTIER | A commit |

**Detection:**

| Corruption | Detected by |
|---|---|
| Byte edit, deleted entry, reordered entry, duplicated entry | Hash chain plus sequence check → `LogCorrupted` |
| Partially written final line | `LogCorrupted` (no automatic repair; manual truncation is a documented operator action) |
| Semantically altered entry with a re-computed chain | The replay re-decision mismatches → `LogCorrupted` |
| Tail truncation (a valid prefix) | The workflow refuses it: frontier behind the watermark, or the pinned entry absent |

**Restart.** `FactStore.open(log)` reconstructs the identical store: counts, conflicts, pending items, frontier.

## 5. Identity, duplicates and conflicts (D-4)

* **Identity:** (source, series, key, source_event_time, vintage).
* **Content id:** a hash of the content (including source times and `revision_of`), excluding delivery fields.

| Delivery | Status | Effect |
|---|---|---|
| Same identity, same content | DUPLICATE | Kept. Visibility uses the copy with the earliest (effective, received_at). **Idempotent** |
| Same identity, different content | CONFLICT | Kept. While ≥ 2 distinct contents of the highest visible vintage are effective at T, the datum is **CONFLICTED** at T: withdrawn from `as_of(T)`, reported by `conflicts()` with every version and the time it became conflicted |
| Resolution | — | A correction (vintage + 1) citing exactly one of the conflicting versions. **Never arrival order** |

## 6. The four guarantees, precisely

| Guarantee | Exact statement | Conditions | Tests |
|---|---|---|---|
| **Replay determinism** | The same ingestion log gives an identical store state and byte-identical derived outputs. Two identical delivery sequences give byte-identical log files | Same code and version vector | `test_phase1_corrections.py::test_byte_identical_replay`, `::test_persistent_ingestion_across_restart`; `test_timestamps.py::test_2_reprocessing_deterministic`; `test_inv1_*` |
| **Arrival-order independence** | For a fixed set of deliveries, each with a fixed received_at, ingested **between two frontier commits**, these are independent of insertion order: visible state at every T, conflict records, pending set, and all derived outputs. **The log itself records the actual order** and differs | Same receipt stamps; no frontier commit interleaved within the reordered set. **Across commits**, results depend on when deliveries occur relative to commits: deterministic given the log, but **not** order-independent | `::test_arrival_orders_with_conflicting_duplicates` (5 shuffles with conflicts, duplicates and corrections); `test_timestamps.py::test_3_*`; `test_inv9_*::test_delivery_order_irrelevant_given_receipts` |
| **Live causal availability** | No visible fact at T has recorded received_at > T or source_available_time > T | Relative to the **recorded** receipt stamp. A live adapter must stamp receipt from the system clock; replay uses ASSUMED_AT_SOURCE_AVAILABILITY | `test_timestamps.py::test_1_*`; `test_inv9_*::test_delayed_fact_effective_at_receipt` |
| **Frontier protection** | No fact becomes effective inside an interval that a consumer has committed. Committed outputs equal a full recompute of the final store | All consumers use `Coordinator` (frontier committed before processing). Single writer per store | `::test_late_fact_after_frontier_advancement`, `::test_missing_frontier_context_rejected`, `::test_incremental_equals_full_under_late_duplicates_conflicts_corrections`, `::test_ingestion_modes_initial_normal_late_replay` |

**Not guaranteed:**
* that a source's data or a caller's receipt stamp is truthful;
* concurrency (multiple writers);
* automatic repair of a damaged log.
