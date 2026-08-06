# /docs/36-historical-market-data-architecture.md

# Project Aurum — Historical Market Data Import Architecture

| Field | Value |
|---|---|
| Document ID | DOC-36 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 23, direct task instruction |
| Not a `docs/05` §8 checklist item | Like `docs/29`–`docs/35` before it, no slot in `docs/05`'s Documentation Completion Checklist names a "historical market data import architecture". This document exists because a genuinely new capability was introduced, not because a reserved document number was filled. |

Conventions: P-xx (docs/02), B-xx (docs/01 §7), `docs/04` (DOC-04, the L0/L1/L2 live-pipeline data model this document extends, not restates), ADR-0023 (this capability's own architecture decision).

---

## 1. Purpose and Honesty Statement

This document defines the historical dataset **import and certification** capability added to `aurum_core.marketdata` in Milestone 23: `dataset_contract.py`, `instrument_registry.py`, `dataset_import.py`, `dataset_certification.py`, `dataset_resampling.py`, `instrument_templates.py`, and `scripts/import_market_data.py`. It answers one question — *given a local historical-data file, is it internally consistent, and can it be trusted as research evidence* — for Version 1's three asset classes (Forex, Metals, Indices) only.

**This is not a live/vendor-adapter capability.** `marketdata.adapters`/`marketdata.ingestion` (docs/04 §1–§3) already implement the live/replay path — vendor object streams bars, L0 raw storage, L1 normalisation, L2 candles — and remain completely unchanged by this milestone. This document's capability instead reads a **whole file already sitting on disk**, validates it in one pass, and produces a certification verdict. No vendor is contacted; no credential is used; no L0/L1/L2 row is written.

**Zero real market data has been processed by this capability.** No vendor credential exists in this environment (B-01, confirmed again this milestone — see `docs/39`). Every example in this document, and every dataset actually certified as of this milestone, is drawn from `apps/core/tests/support/sample_datasets/` — deterministically generated, clearly labelled `source_origin="sample"`, and structurally forbidden from ever being treated as `real_market` evidence (§7).

## 2. Scope and Non-Goals

In scope: the provider-neutral `ImportedBar` contract; the versioned instrument metadata registry; deterministic CSV parsing and anomaly detection; the five-status certification cascade; content+identity fingerprinting; UTC-epoch-aligned resampling; the operator CLI.

Explicitly out of scope (Milestone 23 brief's own list, and this document's own scope boundary): stocks, options, futures, crypto; live broker execution; any new strategy or trading logic; any change to the live/vendor-adapter pipeline's own daily-boundary convention (docs/04 §5, B-01/B-09 remain exactly as unresolved as before this milestone); Parquet or any other file format beyond CSV (no Parquet library exists in this project's dependency policy — `apps/core/pyproject.toml` — adding one was out of this milestone's authority); persisting raw imported bars (only the dataset manifest and certification report are durable — §6).

## 3. The Provider-Neutral Import Contract

`dataset_contract.ImportedBar` is the one shape every CSV reader produces (deliverable 1). Every field is either a structurally-guaranteed-valid vocabulary value or an exact `aurum_contracts.Price` (mantissa+scale, ADR-0003 — never a float, at any stage):

| Field | Type | Notes |
|---|---|---|
| `canonical_instrument` / `provider_instrument` | `str` | Resolved via `instrument_registry`, never invented from the provider's own spelling |
| `asset_class` | `Literal["forex", "metal", "index"]` | Version-1 scope only |
| `timeframe` | `str` | One of `dataset_contract.DATASET_TIMEFRAME_SECONDS` (`5m`, `15m`, `1h`, `1d`) |
| `event_timestamp` | `datetime` (UTC, tz-aware) | Resolved, unambiguous |
| `source_timestamp_text` / `source_timezone_label` | `str` | The source's own text, preserved verbatim alongside the resolved value |
| `mid` / `bid` / `ask` | `PriceQuad \| None` (bid/ask) | Each an OHLC quartet; bid/ask optional, all-four-or-none |
| `volume_type` | `Literal["tick_volume", "real_volume", "unknown"]` | Never defaulted to `real_volume` — "do not silently treat tick volume as real traded volume" |
| `volume_value` | `int \| None` | Must be `None` when `volume_type == "unknown"` |
| `source_provider` / `source_dataset_id` / `source_revision` | `str` | Provenance, carried through to the certification report and fingerprint |
| `ingestion_timestamp` | `datetime` (UTC) | |
| `quality_status` / `quality_flags` | `Literal["ok", "flagged"]` / `tuple[str, ...]` | Per-bar soft-anomaly annotation, distinct from dataset-level certification status |

`SourceOrigin = Literal["real_market", "sample", "synthetic"]` is declared here, orthogonal to certification status from the start (§7).

## 4. Instrument Metadata Registry

`instrument_registry.InstrumentMetadata` is a versioned, insert-only record (deliverable 2) covering canonical symbol, provider symbol map, asset class, base/quote currency, `series_type` (`cash_session`/`continuous`/`synthetic_test_only`), price precision, tick size, trading timezone, session calendar reference, weekend rule, DST behaviour, expected import timeframes, volume semantics, bid/ask availability. Fields that are genuine vendor-independent facts (asset class, currencies, that Version 1 instruments are cash/session series) are populated directly; fields that actually depend on a specific vendor's behaviour are left `None`, with `requires_provider_verification=True` and a `verification_notes` explanation — never presented as confirmed (deliverable 10, §8).

`instrument_templates.py` seeds exactly three Version-1 templates — `XAU/USD`, `EUR/USD`, `NAS100` — each mapped for both a `"sample"` provider (this milestone's own proof-of-concept CSVs) and an `"oanda"` provider (OANDA's publicly documented `BASE_QUOTE` symbol convention, per `docs/28` — itself unverified against a live connection).

"Do not encode provider-specific assumptions directly into generic market-data logic" is enforced structurally: `dataset_import.py`/`dataset_certification.py`/`dataset_resampling.py` read facts from `InstrumentMetadata`, never hardcode a per-instrument branch.

## 5. Deterministic Import (`dataset_import.py`)

`import_dataset_file` reads a CSV in one pass and returns an `ImportResult` — never mutates, fills, or interpolates (deliverable 3). Every detection this milestone requires:

| Detection | Outcome |
|---|---|
| Malformed row (missing/empty required field) | Hard reject (`MALFORMED_ROW`) |
| Ambiguous timestamp (no/blank declared timezone, or an explicit offset conflicting with the declared zone) | Hard reject (`AMBIGUOUS_TIMESTAMP`) |
| Declared timezone other than `"UTC"` | Hard reject (`AMBIGUOUS_TIMESTAMP`) — see §9 |
| Invalid/non-finite/non-positive price, invalid OHLC | Hard reject (`INVALID_NUMERIC`/`INVALID_OHLC`) — via `aurum_contracts.Price`, reused, not reimplemented |
| Unresolved or mismatched provider symbol | Hard reject (`MALFORMED_ROW`) |
| Volume value without a declared volume type | Hard reject (`MALFORMED_ROW`) |
| Exact duplicate (same natural key, identical content) | Silently deduplicated, counted |
| Conflicting duplicate (same natural key, different content) | First kept, second hard-rejected (`CONFLICTING_DUPLICATE`) — mirrors `marketdata.ingestion`'s own natural-key-conflict precedent |
| Out-of-order file row | Detected and counted, never reordered or dropped |
| Weekend bar (Sat 00:00–Sun 21:00 UTC, a disclosed provisional rule, not a confirmed session calendar) | Soft flag (`WEEKEND_ANOMALY`) |
| Timeframe-grid misalignment | Soft flag (`SESSION_BOUNDARY_MISALIGNED`) |
| Precision inconsistency (scale changes mid-file) | Soft, dataset-level flag |
| Suspicious zero-volume run (≥5 consecutive) | Soft, dataset-level flag |

The natural key is `(canonical_instrument, timeframe, event_timestamp)`.

## 6. Certification and Fingerprinting (`dataset_certification.py`)

`certify_dataset` computes a `DatasetCertificationReport` (deliverable 4's full field list: dataset identifier, instrument, timeframe, source/revision, first/last timestamp, total/expected rows, every count in §5's table, maximum observed gap, completeness percentage, timezone interpretation, volume semantics, bid/ask availability, certification status, reasons, fingerprint, code/configuration version) via one deterministic, ordered cascade (deliverable 4):

```
UNSUPPORTED_SOURCE → INSUFFICIENT_METADATA → REJECTED → CERTIFIED_WITH_WARNINGS → CERTIFIED
```

`UNSUPPORTED_SOURCE` (unsupported timeframe) → `INSUFFICIENT_METADATA` (no registered instrument) → `REJECTED` (any hard-violation count > 0, or zero accepted rows) → `CERTIFIED_WITH_WARNINGS` (any soft-issue count > 0) → `CERTIFIED` (zero issues, 100% completeness). Each tier is evaluated in order; the first that applies wins — deterministic, rule-based, no human judgement in the decision path.

**Fingerprinting** (deliverable 5): `dataset_fingerprint` covers normalized content (a hash of every accepted bar, sorted by timestamp — file row order is not content), source identity/revision, instrument metadata version, timeframe, timezone interpretation, and ingestion/code configuration versions. `dataset_id` is identity-only (the declared `(instrument, timeframe, provider, source_dataset_id, source_revision)` tuple) — the same identity re-imported with *different* content raises `DatasetIdentityConflictError` rather than silently updating anything (`DatasetManifest` rows are never mutated; a genuine correction requires a new `source_revision` and, optionally, a `DatasetSuperseded` record via `supersede_dataset`).

Only the manifest and certification report are persisted (`marketdata.dataset_manifests`, `.dataset_certification_reports`, `.dataset_supersessions` — migration `0024`, same schema/role as every other `marketdata` table). No raw bar row is stored — the source file itself remains the operator's own durable copy.

## 7. The Research-Promotion Guard (deliverable 11)

`assert_dataset_promotable_for_research(*, certification_status, source_origin)` is the one hard structural gate: it raises `DatasetNotPromotableError` unless `source_origin == "real_market"` **and** `certification_status` is `CERTIFIED` or `CERTIFIED_WITH_WARNINGS`. Both conditions are independently necessary — a perfectly clean `CERTIFIED` sample/synthetic dataset is still, and will always be, rejected. This is why every existing synthetic fixture (`apps/core/tests/support/fixtures/marketdata/`, `FixtureFileAdapter`) was explicitly reclassified this milestone (see that directory's own `README.md` and the adapter's module docstring) rather than left ambiguous.

## 8. Resampling (`dataset_resampling.py`, deliverable 6)

`resample_bars` aggregates certified bars from a finer timeframe into a coarser one — UTC-epoch-aligned, closed-window-only (a window missing even one constituent bar produces nothing, never a bar built from partial data), correct OHLC/volume aggregation, and explicit `source_dataset_fingerprint` provenance on every derived bar. Mirrors `marketdata.candles.build_candles`'s discipline exactly, operating on in-memory `ImportedBar` sequences rather than persisted rows (§6). `DATASET_TIMEFRAME_SECONDS["1d"] == 86400` UTC-epoch bucketing lands exactly on UTC midnight — this milestone's own disclosed, provisional daily-boundary convention, independent of and not a resolution of the live pipeline's B-01/B-09 question (§9).

## 9. What Is Deliberately Not Solved Here

- **Only UTC timestamps are accepted.** A file declaring any other zone is rejected outright. Correct DST-aware conversion requires session/timezone knowledge B-08 already flags as unresolved.
- **Weekend/session anomaly detection uses a disclosed, mechanical, provisional rule** (Sat 00:00–Sun 21:00 UTC), not a confirmed session calendar. It exists only to catch grossly anomalous data, never to authoritatively define trading hours.
- **The "1d" daily boundary is a second, independent, provisional convention**, scoped only to this historical-import surface. It does not resolve, and must never be read as resolving, B-01/B-09 for the live/vendor-adapter pipeline.
- **A real vendor connection now exists for London Strategic Edge only** (§11, and, for the live pipeline, §12) — every other candidate researched in `docs/28` remains uncredentialed and unverified. See `docs/39` for the full, current blocker disclosure and `docs/40` for what happens once broader vendor access exists.

## 10. Operator Entry Point

See `docs/38-market-data-import-operator-guide.md` for the full `make import-market-data` walkthrough (CSV files). §11 below covers the vendor-adapter entry point.

## 11. Real Vendor Adapter: London Strategic Edge (ADR-0024)

`aurum_core.marketdata.dataset_vendor_lse` is the first genuinely functional historical-candle vendor integration in this platform, feeding this same certification pipeline directly (no CSV file involved) — see ADR-0024 for the full architecture and the empirical investigation behind it.

- **`fetch_candles`** — paginated HTTP download (stdlib `urllib.request` only, no third-party dependency), `json.loads(..., parse_float=Decimal)` at the exact point a Python `float` could otherwise be born, retry/backoff on 429/5xx, immediate failure on other 4xx.
- **`import_from_london_strategic_edge`** — the single official ingestion path: `fetch_candles` followed directly by `dataset_certification.certify_dataset`, reusing `dataset_import.accumulate_bars` for every duplicate/out-of-order/anomaly detection rule (never reimplemented).
- **One disclosed, versioned data-quality correction**: `XAU/USD` candle values only are `ROUND_HALF_UP`-normalized to 3 decimal places (`LSE_XAU_USD_NORMALIZATION_VERSION`), correcting a confirmed IEEE-754 float-serialization defect in this vendor's own server-side candle aggregation (not present in the underlying raw tick tape). Every other instrument passes through unchanged. The correction is folded into `compute_dataset_fingerprint` and persisted as `vendor_normalization` on the manifest/certification report — a new, generic, nullable field any future vendor-specific correction would also use.
- **Structural consequence**: this vendor's volume semantics are undocumented, so every dataset it produces carries `volume_type="unknown"` and can never certify as plain `CERTIFIED` — only `CERTIFIED_WITH_WARNINGS` (still fully promotable per §7's guard).
- **Streaming is scaffolding only** — `open_stream` raises unconditionally; a real implementation would satisfy the existing `marketdata.providers.streaming.StreamingProviderInterface` (Milestone 7), never a new Protocol.
- Deliberately separate from `adapters/london_strategic_edge.py` — **as of Milestone 65, that is no longer a boundary-only stub either** (§12 below); the two remain independent ingestion paths by design, sharing only low-level wire mechanics (`_lse_http.py`), never each other's pipeline.

## 12. Live Pipeline Adapter: London Strategic Edge (Milestone 65)

`aurum_core.marketdata.adapters.london_strategic_edge.LondonStrategicEdgeAdapter` is now a real `HistoricalMarketDataAdapter` implementation — the boundary-only stub §11's last bullet describes (Milestone 2/6) is superseded by this milestone, applying §11's own ADR-0024 findings (confirmed base URL, response schema, and the XAU/USD precision correction) to the *live* L0-L1-L2 pipeline for the first time.

- **Deliberately a separate module from `dataset_vendor_lse.py`**, feeding `marketdata.ingestion.ingest_historical_bars` directly (raw `HistoricalBar` records, L0) rather than the dataset-certification pipeline. The two share HTTP transport, timestamp parsing, and the XAU/USD normalisation constant via a new common module, `_lse_http.py` — extracted so neither duplicates the other's retry/backoff/decimal-safe-parsing logic (`dataset_vendor_lse.py`'s own pre-existing test suite is unchanged, proving the extraction is behaviour-preserving).
- **The same confirmed, disclosed XAU/USD correction** (`ROUND_HALF_UP` to 3 decimal places) is applied to the adapter's own `open`/`high`/`low`/`close` fields — the ones L1 `normalisation.py` parses into a `Price` — while `HistoricalBar.raw_payload` keeps the vendor's original, uncorrected value for lineage (docs/04 §1's "vendor records exactly as received"), never silently baking the correction into the audit trail itself.
- **Daily candles are derived, not vendor-native**: this milestone also adds `marketdata.candles.build_daily_candles`, applying `docs/07` §9's already-decided 17:00-`America/New_York`(DST-aware) boundary by aggregating already-ingested `"1h"` bars — see `docs/07` §9's own updated follow-up note. The adapter itself never requests `resolution="D"` from the vendor.
- **What remains exactly as open as before**: B-08 (timezone/session — UTC is still this adapter family's own documented assumption), volume semantics (still `"unknown"`), and streaming (still scaffolding-only, `dataset_vendor_lse.open_stream`, untouched).
