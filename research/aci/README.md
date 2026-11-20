# ACI Foundation (AR-5, £0)

**Authority.** Owner decision AR-5 (2026-11-20), "APPROVED WITH STRICT BOUNDARIES". This package implements:
1. ACI record schemas and contracts;
2. memory seeding from authorised registry records;
3. incremental processing infrastructure;
4. the nine deterministic processing test families;
5. descriptive historical analogue retrieval.

**Boundaries kept:**
* No market data: tests run under the GMI-1 isolation hook, which refuses any open() under `/home/user/aurum_data`.
* No protected period: the fact store refuses timestamps from 2022-01-01.
* No historical evaluation.
* **No prediction ledger, forecasting or GMI-3 record types.** `PredictionRecord`, `OutcomeRecord`,
  `ForecastEvaluationRecord` and `DecisionRecord` are reserved and absent; a test enforces this.
* No paid services. No network. No hosting.
* No frozen SUI-1 / SUI-2 file touched.

## Modules

| File | Role | Reuses |
|---|---|---|
| `schemas.py` | Fact (ObservationRecord), DerivedRecord, WatermarkRecord, HealthRecord, FindingRecord, EpisodeIndexEntry, AnalogueResult, InterpretationRecord (schema only; no AI is called); label, evidence-mode and ignorance vocabularies | — |
| `canon.py` | Canonical JSON and content hashes | mr1 / sui1 convention |
| `store.py` | Bitemporal fact store (**`TIMESTAMP_SPEC_v1_2.md`**, governing). Behaviour: four timestamps with source times never modified; store-owned frontier (D-1); correction-lineage validation (D-2); every event in the durable log, with `FactStore.open()` replay (D-3); order-free duplicate and conflict handling with a CONFLICTED state (D-4); protected-period refusal | — |
| `ingestion_log.py` | Durable hash-chained ingestion log: sequence check, fsync, pinning | `mr1/ledger.py` `ChainLog` (unchanged) |
| `stream.py` | Derived-stream contract plus `SessionStatsStream`, a synthetic reference stream with incremental `apply()` and a full-recompute oracle `recompute()` | — |
| `coordinator.py` | Watermark coordinator. Commits atomically (records → checkpoint → manifest); version namespaces; job log; health; `full_recompute`; mixed-version refusal | `mr1/ledger.py` `ChainLog` (unchanged) |
| `memory/seed.py` | Builds 240 FindingRecords (118 registry, 113 findings-map, 9 knowledge-base) from git at a pinned commit. learned_at is conservative. Negatives first | Repository records only |
| `memory/index.py` | As-of visibility, search, repackaging check (advisory) | — |
| `analogue.py` | Descriptive analogue retrieval. Rules: outcomes only if available ≤ T; embargo; as-of standardisation; effective N; OOD → NO_COMPARABLE_HISTORY. `predictive_status` is always NOT_ESTABLISHED | — |
| `memory_seed/` | `findings.jsonl` + `SEED_MANIFEST.json`, pinned at commit `b78eb27`, content hash `2d5aa816…` | — |

## Test families (`tests/`; run: `python3 -I -m pytest research/aci/tests -q`)

| Family | Tests | What is checked |
|---|---|---|
| INV-1 Deterministic reproducibility | `test_inv1_determinism.py` (3) | Two runs identical. A separate process is identical. Incremental equals full recompute over 12 randomised seeds with revisions, duplicates and random chunking |
| INV-2 Availability timestamps | `test_inv2_availability.py` (3) | Prefix truncation at 3 cut points; future perturbation; a planted future fact is invisible |
| INV-3 State persistence | `test_inv3_state_persistence.py` (1) | 5 trials × 7 restarts from checkpoints match the uninterrupted run (head and state hash) |
| INV-4 Duplicate events | `test_inv4_duplicates.py` (2) | 20 exact duplicates are no-ops. A conflicting duplicate is quarantined, counted, and invisible downstream |
| INV-5 Recovery after interruption | `test_inv5_recovery.py` (3) | Crashes at after_records / after_checkpoint / before_manifest. No partial output becomes visible; resume equals uninterrupted |
| INV-6 Reprocessing | `test_inv6_reprocessing.py` (1) | A new version writes a new namespace. The old namespace stays byte-identical. The new one equals full recompute |
| INV-7 Versioning | `test_inv7_versioning.py` (1) | Records carry the version; mixed-version input is refused |
| INV-8 Data-quality revisions | `test_inv8_revisions.py` (1) | Records before a revision are unchanged; after it they equal full recompute. `as_of` returns the correct vintage either side |
| INV-9 Causal ordering | `test_inv9_causal_ordering.py` (3) | With the same recorded receipt times, delivery order is irrelevant. A delayed fact is effective at receipt. A receipt behind the frontier becomes effective at frontier + 1. Source times are untouched |
| Timestamp integrity (v1.1) | `test_timestamps.py` (5) | No use before receipt; deterministic reprocessing; arrival-order independence; correction provenance; no back-dating |
| Memory | `test_memory.py` (5) | Seed reproducible at the pinned commit; counts 118 / 113 / 9; negatives first; as-of invisibility; repackaging check flags O1 (GEX) and ONZ (zones); deterministic search |
| Analogue | `test_analogue.py` (3) | An unavailable outcome is excluded even for the nearest analogue; embargo; three ignorance cases; deterministic; no predictive keys |
| Schemas and boundaries | `test_schemas_and_boundaries.py` (7) | Measurement-before-event refused; INTERPRETED facts refused; predictive fields refused; numeric AI enums refused; findings cannot cite interpretations; descriptive-only analogue result; 2022+ refused; GMI-3 types absent; no data-loader, network or AI imports |

**Result on 2026-11-20:** 32 passed at `9095404`. After the timestamp change (v1.1): 38 passed. **After Phase 1 (D-1 … D-4): 57 passed**, including 5 in-suite mutation tests (`tests/test_phase1_corrections.py`; `ACI_PHASE1_COMPLETION_REPORT.md`).

**Mutation check (in-memory, not committed).** Weakening the cross-session cache invalidation from `>=` to `>` is
detected by the incremental-vs-full equivalence check.

## Corrections made during development (before any use; disclosed)

1. LIVE-mode records were first labelled with the coordinator mode `LIVE` rather than the schema's evidence mode.
   They are now mapped to `LIVE_OBSERVATION`. FORWARD_INDEPENDENT is never assigned (it needs GR-32 anchoring).
2. The repackaging check first used Jaccard similarity, which under-detects short drafts against long findings. It
   now uses the share of the draft's tokens found in a finding (threshold 0.5), set before any operational use.
3. **Superseded by v1.1 (`TIMESTAMP_SPEC.md`).** The rule below overwrote the source availability and is no longer in
   force. The original text is kept for the record.

   **Live-mode late-fact rule as first implemented (refined WS-A §5.1).**
   * A fact keeps its source availability if it arrives before the processed frontier, `now − lateness`.
   * Otherwise it is stamped at frontier + 1 ns. It is never back-dated.
   * This replaces the design text's `max(source rule, receipt time)`, which would have made the result depend on
     arrival order inside the lateness window.
