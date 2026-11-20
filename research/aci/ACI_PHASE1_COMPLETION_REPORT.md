# ACI Phase 1 Completion Report: Defects D-1 … D-4

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Base | `e76fe3d` (review). Previous implementation `fbd2953` |
| Governing spec | `research/aci/TIMESTAMP_SPEC_v1_2.md` |
| Scope kept | Synthetic fixtures only (GMI-1 isolation hook active). No market data, no network, no GMI-3, no forecasting. Cost £0 |

## 1. Changes

| File | Change |
|---|---|
| `ingestion_log.py` | **New.** Durable hash-chained log reusing `mr1/ledger.py` ChainLog unchanged. Adds a sequence check, fsync per append, an in-memory mode, pinning and `LogCorrupted` |
| `store.py` | Rewritten:<br>• **D-1** store-owned frontier, logged `commit_frontier`; no frontier argument;<br>• **D-2** lineage validation, PENDING / REJECTED statuses, promotion, `lineage()`;<br>• **D-3** every event logged before it changes state, and `FactStore.open()` replays by re-deciding;<br>• **D-4** all copies kept, order-free visibility, CONFLICTED state, `conflicts()`.<br>`load_recorded()` is removed (replaced by log replay) |
| `coordinator.py` | Commits the frontier **before** processing. Processes `changes_at(t)`. Pins the ingestion-log (seq, hash) in its manifest. Refuses a store whose frontier is behind its watermark (`MissingFrontierContext`) or whose log lacks the pinned entry. `inputs_hash` comes from the change signatures. Health reports conflicts and pending items |
| `stream.py` | Contract changed from "facts at t" to "visibility changes at t": appear, replace, withdraw. Withdrawn sessions are emitted with `withdrawn=True` |
| `tests/` | **New** `test_phase1_corrections.py` (20 tests: 15 behavioural, 5 mutation). Existing tests adapted: no caller frontier; INV-4 conflict semantics (withdrawn, not first-copy-wins); log-based reprocessing; a planted future fact as a vintage-1 fact |
| Docs | **New** `TIMESTAMP_SPEC_v1_2.md` and this report. `README.md` updated. `TIMESTAMP_SPEC.md` v1.1 and `TIMESTAMP_AUDIT.md` kept unchanged as records |

## 2. Required tests → test names (`research/aci/tests/test_phase1_corrections.py`)

| Requirement | Test |
|---|---|
| Missing-frontier rejection | `test_missing_frontier_context_rejected` |
| Late fact after the frontier advanced | `test_late_fact_after_frontier_advancement`, `test_ingestion_modes_initial_normal_late_replay` |
| Incremental vs full consistency | `test_incremental_equals_full_under_late_duplicates_conflicts_corrections` (8 seeds) |
| Invalid correction references | `test_invalid_correction_references` (orphan → pending; wrong datum, vintage skip, citing original → rejected) |
| Circular correction references | `test_circular_correction_references_impossible_and_rejected` |
| Immutable correction lineage | `test_immutable_correction_lineage`, `test_pending_correction_promoted_when_original_arrives` |
| Persistent ingestion across restart | `test_persistent_ingestion_across_restart` |
| Byte-identical replay | `test_byte_identical_replay` |
| Corrupted-log detection | `test_corrupted_ingestion_log_detected` (edit, delete, swap, duplicate, partial line, re-hashed semantic forgery, tail truncation, foreign history) |
| Identical-duplicate idempotency | `test_identical_duplicate_idempotent`; `test_inv4_duplicates.py::test_exact_duplicates_noop` |
| Conflicting-duplicate detection | `test_conflicting_duplicate_detected_and_resolved`; `test_inv4_duplicates.py::test_conflicting_duplicate_withdrawn_and_reported` |
| Different arrival orders with conflicts | `test_arrival_orders_with_conflicting_duplicates` |
| Mutation tests (original defects restored) | `test_mutant_frontier_optional_is_detected` (D-1); `test_mutant_no_lineage_validation_is_detected` (D-2); `test_mutant_non_durable_log_is_detected` (D-3); `test_mutant_first_copy_wins_is_detected` (D-4); `test_mutant_receipt_ignored_is_detected` (v1.0 back-dating; caught by the schema invariant) |

## 3. Results

| Item | Result |
|---|---|
| ACI test suite | **57 passed** (38 adapted + 19 new) |
| Mutation tests | 5 / 5 mutants detected (inside the suite) |
| Audit probes P1–P5 (`TIMESTAMP_AUDIT.md`) re-run against the new code | All closed:<br>• P1 conflicting copies: order-free;<br>• P2 duplicate copies with different receipts: order-free;<br>• P3 late add after advance: effective = W + 1, incremental = full;<br>• P4 non-existent citation: PENDING, invisible;<br>• P5 persistence present |
| Memory seed | Unchanged (FindingRecord untouched). `test_memory.py` rebuild matches the pinned hash |

## 4. Remaining limitations (not defects of the authorised scope)

1. **Single writer, single process.** No concurrent ingestion.
2. **Receipt stamps are trusted.** A live adapter must stamp `received_at` from the clock plane.
3. **No automatic repair.** A partially written final line or a damaged log is refused, never silently fixed.
4. **Indefinite states.** Pending corrections whose target never arrives stay invisible indefinitely. A conflicted
   datum stays withdrawn until a correction resolves it. No time-out rule is defined.
5. **Order independence is per batch.** It holds between frontier commits (§6 of the spec). Across commits, results
   depend on the delivery timing recorded in the log.
6. **Scale.** Visibility is computed by scanning, which is adequate for research-scale stores. It has not been
   performance-tested at production volume.
7. **What determinism proves.** Deterministic replay proves reproducibility of what was recorded, **not** that the
   recorded data were true.
