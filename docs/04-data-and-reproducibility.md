# /docs/04-data-and-reproducibility.md

# Project Aurum — Data and Reproducibility

| Field | Value |
|---|---|
| Document ID | DOC-04 |
| Status | APPROVED-DRAFT |
| Version | 0.1.0 |
| Normative for | Data layering, versioning, lineage, time handling, reproducibility fingerprint |

Storage engine: PostgreSQL + TimescaleDB (PD-10). Schema ownership per DOC-03 §3. Principles P-xx per DOC-02; blockers B-xx per DOC-01 §7.

---

## 1. Data Layer Model

```mermaid
flowchart LR
    V[(Vendor\nfeed / files)] -->|adapter| L0[L0 RAW\nimmutable vendor records\nvendor ts + received ts]
    L0 -->|normalise v_n| L1[L1 NORMALISED\ncanonical schema, UTC,\ndeduplicated, ordered]
    L1 -->|candle-builder v_c| L2[L2 CANDLES\n1m,5m,15m,1h,4h,D\nderived, versioned]
    L2 -->|feature-engine v_f| L3[L3 FEATURES\nindicators, sessions,\nstructure, regime inputs]
    L2 --> MV[MarketView]
    L3 --> MV
    MV --> D[Decisions]
```

| Layer | Contents | Mutability | Version key |
|---|---|---|---|
| **L0 Raw** | Vendor records exactly as received: payload, vendor timestamp, received timestamp, vendor ID, adapter version, batch/stream ID | Immutable, append-only. Never normalised in place, never deleted (retention: indefinite for v1) | implicit: (vendor, batch/stream ID) |
| **L1 Normalised** | Canonical tick/quote schema: UTC timestamps, canonical fields, dedup applied, ordering resolved; each row references its L0 source rows | Append-only; re-normalisation creates a new normalisation version, old rows remain | `normalisation_version` |
| **L2 Candles** | Deterministically built candles per timeframe; each candle references its L1 input range and builder version; stable `candle_id` | Append-only; rebuilds create new `candle_build_version` | `candle_build_version` |
| **L3 Features/Derived** | Indicators, session levels, structure primitives, regime classifications with their inputs | Append-only; recomputation = new `feature_engine_version` | `feature_engine_version` |

Rules:

- Decisions consume **only L2/L3 via MarketView** (DOC-03 §6); L0/L1 exist for lineage, audit, and rebuilds.
- Synthetic/test data carries a `synthetic` source tag at L0 and is structurally excluded from `verified` datasets (P-11).
- Contextual series (DXY, yields — B-01) use the same four-layer model when enabled.
- Economic-calendar data follows the same pattern with its own `news_calendar_version` (raw vendor events → normalised events → derived blackout windows).

## 2. Vendor Adapter Contract and Replaceability

The vendor adapter (PD-09) is the only component aware of vendor specifics. Contract obligations: emit L0 records verbatim with dual timestamps; declare its `adapter_version`; declare capabilities (tick vs 1s vs 1m; bid/ask vs last — B-03); support historical backfill and live streaming through the same record shape; be swappable without touching L1+ code. A second adapter (fixture/file adapter) exists from Phase 2 onward — it is the test seam proving replaceability (T-INT) and the source of CI fixtures.

## 3. Idempotent Ingestion

- Every L0 record has a deterministic natural key: `(vendor, instrument, vendor_timestamp, vendor_sequence_or_payload_hash)`. Re-delivery, overlapping backfills, and restarts insert nothing new (upsert-ignore semantics on the natural key).
- Backfill jobs are resumable: progress is tracked per (instrument, time range, batch), and re-running a completed batch is a no-op.
- Out-of-order and duplicate arrivals are recorded at L0 as received; ordering and dedup are L1 concerns, so raw history reflects reality including vendor misbehaviour.
- Verified by T-INT (double-ingestion produces identical L1/L2 counts) and T-LINEAGE.

## 4. Integrity States

Every dataset region (instrument × time range × layer) carries an integrity state: `verified` (passed gap/spike/ordering/staleness checks; consumable by decisions), `suspect` (anomaly detected, pending resolution; never consumable), `bad` (confirmed defective; never consumable; retained for audit). State transitions are recorded events (`DataQualityChanged`, DOC-03 §5.2) with reasons. MarketView refuses non-`verified` data by construction. Failure semantics: any `suspect|bad` region overlapping the pipeline's required lookback halts signal production (P-08, T-FAIL).

**Session-calendar interaction (Milestone 73 amendment).** Gap detection compares expected slots against present ones. Where an instrument declares a session calendar (DOC-07 §3a), slots falling entirely within that calendar's declared daily closure are **not expected** and therefore cannot produce a gap, and that instrument's weekly reopen is resolved from the calendar rather than DOC-07 §2's fixed-UTC boundary. **Where no calendar is declared, continuous trading outside the fixed-UTC weekly closure is assumed and every gap is flagged** — the conservative default, unchanged. A session calendar narrows what is *expected*; it never suppresses a detected anomaly, never widens what counts as `verified`, and may only be declared from a `[F]`-tier venue fact plus vendor confirmation (DOC-16 §0, DOC-06 §16).

## 5. Time Handling

- All stored timestamps are UTC (PD-02), timezone-aware, never naive, at every layer.
- Europe/London (PD-03) is applied only at the UI/reporting boundary via the IANA tz database — never hand-rolled offsets.
- Session boundaries (Asia/London/New York) are computed in the session service against exchange/city local time, then stored as UTC instants. DST transition dates (both US and UK, which diverge for ~2–3 weeks yearly) are explicit T-PROP test cases: session levels, candle bucketing, and blackout windows must be correct through every transition since the start of the research period.
- Candle bucketing is defined on UTC boundaries. **[Note: whether daily candles cut at 00:00 UTC, 22:00 UTC (NY 5pm), or London midnight is a consequential open sub-decision — folded into B-01/B-09 since it depends on vendor convention and fill model. It must be decided in the vendor decision record.]**
- Which timestamp term applies to which event (`close_time`, `evaluation_time`, `effective_at`, `occurred_at`) is fixed by DOC-03 §5.4 (ADR-0007) — this section governs their common UTC/aware *format* only, not per-event placement.

## 6. Dataset Versioning and Snapshot Manifests

Research never runs against "the live tables now." A **snapshot manifest** is a registry-recorded, immutable object: instrument(s), time range, layer versions used (`normalisation_version`, `candle_build_version`, `feature_engine_version`, `news_calendar_version`), integrity summary, row-count and content hashes, creation time, creator. Backtests and validation runs reference a manifest ID; two runs referencing the same manifest see byte-identical data forever. Manifests never change; superseding data (corrections, deeper history) produces a new manifest. Verified by T-LINEAGE and backtest determinism under T-REPLAY.

### 6.1 Scope of the byte-identity guarantee — corrected

**Amendment (2026-08-07).** The sentence above states the guarantee more broadly than the implementation delivers. Corrected, precisely:

- **What is true.** A manifest is genuinely immutable and content-hashed: `intelligence.snapshots.create_feature_regime_snapshot` derives `content_hash` from the exact set of served `candle_id`s plus the versions defining the snapshot, and `candle_id` is itself stable per `(instrument, timeframe, close_time, candle_build_version)`. A rebuild produces new `candle_id`s, so **creating** a manifest over rebuilt data yields a different hash and therefore a different `manifest_id` — corrections can never masquerade as the original snapshot.
- **What is not enforced.** A `manifest_id` is carried through the read path as a **provenance label, not a read constraint**. `marketdata.market_view.MarketView.candles()` selects `max(candle_build_version)` for each `close_time`, bounded only by `evaluation_time`; it does not consult the manifest and has no parameter that would let it. `pipeline.UltronCoordinator` passes its `dataset_manifest_id` only as the `dataset_versions=` provenance stamp on feature vectors and snapshots, never as a candle filter. So two runs referencing the same manifest see byte-identical data **for as long as the underlying candles are not rebuilt** — not "forever" unconditionally. After a rebuild, the same `manifest_id` would label newly-revised candles. Notably, `build_market_view`'s own docstring already anticipates the missing seam, naming "dataset-manifest scoping" as an example of how construction may "grow later" — the gap was foreseen at design time, not introduced by accident.
- **Detection versus reconstruction.** The mismatch is *detectable* — recomputing the manifest's content hash over what `MarketView` now returns yields a different value — but not *reconstructable* through any current API. The data itself is retained (`candles` is append-only; a rebuild adds rows and mutates none, §8), so point-in-time reconstruction is possible in principle and merely unexposed.
- **Practical exposure today.** Low, and stated so it is not mistaken for alarm: XAU/USD OHLC candles are not restated the way fundamentals are, rebuilds are deliberate offline operations, and no rebuild has occurred over any research window to date. This is a narrowing of a documented claim, not a discovered defect.

**Consequence for AC-04-4**: "run twice, byte-identical" holds under the stated condition (no intervening rebuild), which is the condition every existing T-REPLAY run has in fact satisfied. Closing the gap properly would require an as-of bound on build-version selection in the read path — recorded as a tracked candidate, deliberately not implemented on current evidence.

## 7. Transformation Versioning and Lineage

- Every transformation (normaliser, candle builder, each feature/indicator, regime classifier, blackout derivation) has an explicit version registered in `registry` and stamped on every row it produces.
- Every derived row references its inputs: L1 rows → L0 keys; L2 candles → L1 range + builder version; L3 features → candle IDs + engine version; regime records → feature refs; decisions → source candle IDs (via MarketView capture) + everything in §9.
- Lineage queries ("show every raw vendor record behind signal X") must be answerable with recorded keys alone — no reconstruction logic. T-LINEAGE asserts this end-to-end on fixture pipelines: pick a decision, walk to L0, verify hashes.

## 8. Corrections Policy

History is never overwritten (P-06). Vendor revisions, discovered bad data, and bug-driven recomputation all follow the same pattern: new version (new L1 normalisation version / L2 build version / L3 engine version, or new integrity state record), linked to what it supersedes with a reason code; old versions remain readable and remain referenced by any decisions made from them. A recorded decision therefore *always* points at exactly the data it actually saw, even if that data was later found defective — that fact becomes part of the decision-quality record (P-12), not a rewrite.

## 9. Reproducibility Fingerprint

Persisted for **every** completed pipeline run (signal, veto, or No Trade) before the run may close (P-07). Fields (all mandatory):

| Field | Source |
|---|---|
| `strategy_version` | registry |
| `configuration_version` | registry |
| `risk_profile_version` | registry |
| `dataset_versions` | snapshot manifest ID (research) or the live layer-version tuple in effect (live) |
| `feature_definition_version` | registry |
| `feature_engine_version` | registry |
| `feature_schema_version` | registry |
| `feature_vector_schema_version` | registry |
| `feature_configuration_version` | registry |
| `evaluation_time` | pipeline (UTC instant of the triggering candle close) |
| `source_candle_ids` | MarketView access capture (exact candles served) |
| `news_calendar_version` | registry |
| `application_commit_hash` | build metadata baked into the deployable |
| `correlation_id`, `clock_mode` | pipeline |
| `rng_seed` (where any seeded randomness participated) | pipeline |

Replay contract: re-executing with the fingerprint's versions and data must reproduce the identical decision record (T-REPLAY: CI on fixtures; scheduled weekly samples of live runs). Any mismatch is Sev-1 per P-01.

The five `feature_*_version` fields (ADR-0004, approved 2026-07-10) replace what was originally a single `feature_engine_version` field; all five must match for two runs to be considered on identical feature-computation versions. This is distinct from the `feature_engine_version` used as the L3 layer's own version key in §1/§7 — that field identifies which engine-code version produced a given L3 row for lineage/rebuild purposes, a narrower concept than this fingerprint tuple.

`correlation_id` here is pipeline-run-scoped per DOC-02 P-13 as narrowed by ADR-0006 — this fingerprint is itself a pipeline-run record, so it always carries one. `evaluation_time` (this table) is the same field `RunCompleted`/`SignalPublished`/`SignalVetoed`/`NoTradeRecorded` denormalize onto themselves per DOC-03 §5.4 (ADR-0007) for independent ordering — the fingerprint remains the single full-detail source; the event copy is not a second authority.

## 10. Backups and Restore

Automated encrypted backups: continuous WAL archiving + daily base backups to object storage; snapshot manifests' referenced data included by construction (same database). Restore drills are scheduled (quarterly minimum) and scripted; a restore that cannot reproduce a sampled fingerprint replay fails the drill. RPO targets per DOC-01-era assumption (≤15 min market data, ≤5 min audit) — confirm during Phase 1 hosting decision (B-13-adjacent).

## 11. Failure Conditions (data-scoped)

| Condition | Handling | Verified |
|---|---|---|
| Feed gap > threshold | region → `suspect`; halt if in required lookback | T-FAIL |
| Price spike beyond sanity bounds | tick quarantined at L1 (recorded, excluded), region `suspect` pending review | T-FAIL, T-PROP |
| Duplicate/out-of-order delivery | absorbed by idempotent ingest + L1 ordering; no state change | T-INT |
| Vendor revision of history | corrections policy §8; affected downstream versions rebuilt as new versions | T-LINEAGE |
| Backfill interrupted | resumable batches; partial batches never marked complete | T-INT, T-FAIL |
| Clock skew (vendor vs received ts divergence) | monitored; beyond threshold → `suspect` | T-FAIL |
| Snapshot hash mismatch on read | research run aborts; manifest flagged | T-LINEAGE |

## 12. Explicit Non-Goals

- No real-time tick-level decisioning support (candle-close cadence only, NG-05).
- No cross-vendor data merging in v1 (one primary vendor + fixture adapter; merge logic is a future ADR).
- No data lake / columnar warehouse (ClickHouse deferred; Timescale is the single store, PD-10).
- No automatic deletion/retention pruning in v1 — retention policy is a future operational decision; default is keep-everything.
- No attempt to make LLM calls reproducible; AI advisory records are stored outputs (P-13), and replays reuse the *recorded* advisories rather than regenerating them.

## 13. Unresolved Decisions (data-scoped)

- B-01 vendor; B-02 purchasable depth vs PD-04/PD-05; B-03 bid/ask availability (determines whether candles are mid, bid, or last — and whether the spread monitor has real historical data).
- Daily-candle boundary convention (§5 note).
- Whether live runs also reference frozen mini-manifests per run vs the layer-version tuple (§9 `dataset_versions`) — proposal: tuple in live, manifest in research; confirm at Phase 3 exit.
- Hosting/backup target and final RPO/RTO numbers.
- News/calendar vendor (feeds both L-layers for calendar data and B-10 blackout rules).

## 14. Acceptance Criteria for This Document

- [ ] AC-04-1: All four layers implemented with the mutability and version keys of §1; demonstrated by ingesting a fixture set twice with identical resulting L1/L2 counts (idempotency).
- [ ] AC-04-2: A lineage walk from a fixture decision to L0 records succeeds using stored keys only (T-LINEAGE green).
- [ ] AC-04-3: Fingerprint (§9) persisted for every run type including No Trade; runs cannot close without it (T-INT assertion).
- [ ] AC-04-4: A fixture backtest referencing a snapshot manifest, run twice, is byte-identical (T-REPLAY).
- [ ] AC-04-5: DST property tests cover every US/UK transition in the research period (T-PROP green).
- [ ] AC-04-6: Integrity-state machine implemented; every §11 condition has a T-FAIL case before MVLS.
- [ ] AC-04-7: A restore drill script exists and has passed once before any live operation.

## 15. Traceability

| Section | Tests | Principles |
|---|---|---|
| §1–§3 layers/ingest | T-INT, T-LINEAGE | P-06, P-11 |
| §4 integrity | T-FAIL | P-08, P-11 |
| §5 time | T-PROP | P-01 |
| §6 manifests | T-REPLAY, T-LINEAGE | P-07 |
| §7 lineage | T-LINEAGE | P-06, P-13 |
| §8 corrections | T-LINEAGE | P-06, P-12 |
| §9 fingerprint | T-REPLAY | P-07, P-01 |
| §11 failures | T-FAIL, T-PROP | P-08 |

---
*End of DOC-04.*
