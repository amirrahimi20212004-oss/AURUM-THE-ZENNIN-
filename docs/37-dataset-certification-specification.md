# /docs/37-dataset-certification-specification.md

# Project Aurum — Dataset Certification Specification

| Field | Value |
|---|---|
| Document ID | DOC-37 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 23, direct task instruction |
| Not a `docs/05` §8 checklist item | See `docs/36` §1's identical note — this document exists because a genuinely new capability was introduced. |

Conventions: see `docs/36` §"Conventions". This document is the formal reference for the certification report schema and decision rules `docs/36` §6 introduces narratively; read `docs/36` first for the architecture, this document for the exact contract.

---

## 1. Purpose

This is the authoritative field-by-field specification of `dataset_certification.DatasetCertificationReport` and the decision rules that produce it (Milestone 23 brief, deliverable 4). "Certification must be rule-based and deterministic" — this document is what makes that claim checkable: every field below has an exact, reproducible definition, and every status transition is an ordered, exhaustive rule.

## 2. Report Schema

| Field | Type | Definition |
|---|---|---|
| `dataset_id` | `DatasetId` (str) | `{canonical_instrument}\|{timeframe}\|{source_provider}\|{source_dataset_id}\|{source_revision}` — identity, not content |
| `dataset_fingerprint` | `FingerprintRef` (str) | SHA-256 over content hash + source identity/revision + instrument metadata version + timeframe + timezone interpretation + ingestion/code configuration versions (§5) |
| `canonical_instrument` / `timeframe` / `source_provider` / `source_revision` | `str` | Echoed from the caller's declaration |
| `first_timestamp` / `last_timestamp` | `datetime \| None` | Earliest/latest accepted bar's `event_timestamp`; `None` iff zero accepted rows |
| `total_rows` | `int` | Count of accepted, deduplicated bars |
| `expected_rows` | `int \| None` | `(last_timestamp - first_timestamp) / cadence + 1`; `None` iff zero accepted rows or unsupported timeframe |
| `missing_bar_count` | `int` | `max(expected_rows - total_rows, 0)` |
| `duplicate_count` | `int` | Exact-duplicate rows silently deduplicated |
| `conflicting_duplicate_count` | `int` | Same natural key, different content — hard-rejected |
| `out_of_order_count` | `int` | File rows whose arrival order contradicts `event_timestamp` order |
| `invalid_ohlc_count` | `int` | Hard-rejected rows failing the OHLC relationship |
| `invalid_numeric_count` | `int` | Every other hard structural rejection (unparseable/non-finite/non-positive price, ambiguous timestamp, unresolved/mismatched provider symbol) — deliberately coarse; per-row detail lives in `ImportResult.rejected_rows`, this is a dataset-level tally only |
| `weekend_anomaly_count` / `session_anomaly_count` | `int` | Soft-flagged bars (§6 of `docs/36`) |
| `max_observed_gap_seconds` | `int \| None` | Largest consecutive-bar time gap; `None`/`0` iff ≤1 accepted bar |
| `timezone_interpretation` | `str` | Always `"UTC"` this milestone (§9 of `docs/36`) |
| `volume_semantics` | `VolumeType` | The single observed `volume_type` if uniform across all accepted bars, else `"unknown"` |
| `bid_ask_available` | `bool` | `True` iff every accepted bar carries both bid and ask |
| `certification_status` | one of 5 (§3) | |
| `certification_reasons` | `tuple[str, ...]` | Human-readable, machine-greppable reason codes — never empty |
| `code_version` / `configuration_version` | `str` | `dataset_certification.CURRENT_CERTIFICATION_CODE_VERSION` / `CURRENT_INGESTION_CONFIGURATION_VERSION`, registered via `registry.ensure_transformation_version` (docs/04 §7) |
| `certified_at` | `datetime` (UTC) | Wall-clock instant of this certification pass |

`completeness_percentage_string()` — a derived, not stored, helper: `(total_rows * 10000) // expected_rows`, truncated (never rounded) to 2 decimal places via plain integer arithmetic only (never a float — the project-wide exact-arithmetic discipline, ADR-0003's spirit extended to statistics). Can legitimately exceed 100% when accepted bars are not aligned to the timeframe grid (`session_anomaly_count > 0` already flags that independently).

## 3. Certification Statuses

| Status | Meaning |
|---|---|
| `CERTIFIED` | Zero issues of any kind; 100% completeness by construction |
| `CERTIFIED_WITH_WARNINGS` | At least one soft issue (missing bars, exact duplicates, weekend/session anomalies, unknown/mixed volume semantics, precision inconsistency, suspicious zero-volume run), zero hard violations |
| `REJECTED` | At least one hard structural violation (invalid OHLC, invalid numeric, conflicting duplicate, out-of-order), or zero accepted rows |
| `INSUFFICIENT_METADATA` | No registered `instrument_registry` metadata for the declared canonical instrument |
| `UNSUPPORTED_SOURCE` | Declared timeframe outside `dataset_contract.DATASET_TIMEFRAME_SECONDS` (`5m`/`15m`/`1h`/`1d`) — an invalid `asset_class` is refused earlier still, at `ImportedBar` construction, and never reaches this function at all (see `certify_dataset`'s own docstring) |

## 4. Decision Cascade

Evaluated in this exact order; the first tier that applies wins (`dataset_certification._decide_status`):

1. `timeframe not in DATASET_TIMEFRAME_SECONDS` → `UNSUPPORTED_SOURCE`
2. `instrument_metadata_version is None` → `INSUFFICIENT_METADATA`
3. `total_rows == 0`, or any of `invalid_ohlc_count`/`invalid_numeric_count`/`conflicting_duplicate_count`/`out_of_order_count` `> 0` → `REJECTED`
4. Any of `missing_bar_count`/`duplicate_count`/`weekend_anomaly_count`/`session_anomaly_count` `> 0`, `volume_semantics == "unknown"`, precision inconsistency detected, or a suspicious zero-volume run detected → `CERTIFIED_WITH_WARNINGS`
5. Otherwise → `CERTIFIED`

## 5. Fingerprint Construction

```
content_hash = SHA256(json({event_timestamp, mid/bid/ask mantissa+scale, volume_type, volume_value} for each accepted bar, sorted by event_timestamp, sort_keys=True))

dataset_fingerprint = SHA256(
    content_hash | source_provider | source_dataset_id | source_revision
    | instrument_metadata_version | timeframe | timezone_interpretation
    | ingestion_config_version | code_version
)
```

Proven properties (tested, `test_marketdata_dataset_certification.py`): identical input (including bar order — bars are sorted before hashing) yields an identical fingerprint on every run; different content under an *unchanged* `(instrument, timeframe, provider, source_dataset_id, source_revision)` identity raises `DatasetIdentityConflictError` rather than silently changing the fingerprint of an existing manifest; a genuinely new `source_revision` yields a new `dataset_id` and is free to certify independently.

## 6. Persistence

| Table | Role |
|---|---|
| `marketdata.dataset_manifests` | One immutable row per `dataset_id` — identity, fingerprint, provenance, `source_origin`. Insert-only; a fingerprint mismatch on re-insert raises rather than silently updating. |
| `marketdata.dataset_certification_reports` | One row per certification *run* (re-certifying an unchanged dataset appends a new row — full audit trail of every pass, never overwritten). |
| `marketdata.dataset_supersessions` | Append-only record that one manifest is superseded by another (`supersede_dataset`) — the old manifest row is never mutated or deleted. |
| `marketdata.instrument_metadata_versions` | Versioned instrument facts (`docs/36` §4). |

All four tables live in the existing `marketdata` schema under the existing `aurum_marketdata` role (migration `0024`) — insert-only (`GRANT SELECT, INSERT` only), proven by `test_marketdata_dataset_schema_grants.py`.

## 7. Testing Requirement Traceability

Every category the Milestone 23 brief enumerates, and where it is proven:

| Category | Proof |
|---|---|
| Valid import | `test_marketdata_dataset_import.py::test_valid_file_imports_all_bars` |
| Malformed rows | `::test_malformed_row_missing_price_is_rejected` |
| Ambiguous timestamps | `::test_ambiguous_timestamp_missing_timezone_column_rejected` |
| Timezone conversion / DST transitions | `::test_non_utc_timezone_declaration_rejected`, `::test_conflicting_explicit_offset_rejected` (only UTC is supported — §9 of `docs/36`) |
| Duplicate bars | `::test_exact_duplicate_row_is_deduped` |
| Conflicting duplicates | `::test_conflicting_duplicate_rejected_and_first_kept` |
| Missing bars | `test_marketdata_dataset_certification.py::test_missing_bars_yield_certified_with_warnings` |
| Out-of-order bars | `test_marketdata_dataset_import.py::test_out_of_order_row_detected` |
| Invalid OHLC | `::test_invalid_ohlc_row_rejected` |
| NaN/Infinity | `::test_nan_and_infinity_prices_rejected` |
| Zero/negative prices | `::test_zero_and_negative_prices_rejected` |
| Weekend anomalies | `::test_weekend_bar_is_flagged` |
| Incorrect provider-symbol mapping | `::test_unmapped_provider_symbol_rejected`, `::test_provider_symbol_resolving_to_different_instrument_rejected` |
| Unknown volume semantics | `::test_volume_without_declared_type_rejected` |
| Deterministic fingerprinting | `test_marketdata_dataset_certification.py::test_deterministic_fingerprint_same_content_same_config` |
| Fingerprint change after mutation | `::test_identity_conflict_on_content_change_under_same_revision`, `::test_fingerprint_changes_when_content_changes` |
| Certification status boundaries | `::test_clean_dataset_certifies`, `::test_zero_rows_rejected`, `::test_unsupported_timeframe_yields_unsupported_source`, `::test_missing_instrument_metadata_yields_insufficient_metadata` |
| Dry-run behaviour | `::test_dry_run_performs_no_database_write` |
| Rejected-dataset exit status | `test_import_market_data_script.py::test_main_returns_nonzero_for_rejected_dataset` |
| Synthetic-fixture promotion prevention | `test_marketdata_dataset_certification.py::test_promotable_guard_rejects_non_real_market_origin` |
| Deterministic resampling | `test_marketdata_dataset_resampling.py::test_complete_window_resamples_5m_to_15m` |
| Incomplete resampling windows | `::test_incomplete_window_is_skipped_not_fabricated` |
| Provenance to source fingerprint | `::test_provenance_links_to_source_fingerprint` |
| DB role/grant isolation | `test_marketdata_dataset_schema_grants.py` (4 tests) |
| Import-boundary protection | `lint-imports` (existing `marketdata may not reach strategies/risk/ai_gateway/intelligence` contract already covers every new file — no new contract was needed, see ADR-0023 Consequences) |
