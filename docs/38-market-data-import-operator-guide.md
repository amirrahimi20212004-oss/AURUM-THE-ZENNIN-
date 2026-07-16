# /docs/38-market-data-import-operator-guide.md

# Project Aurum — Historical Market Data Import: Operator Guide

| Field | Value |
|---|---|
| Document ID | DOC-38 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 23, direct task instruction |
| Not a `docs/05` §8 checklist item | See `docs/36` §1's identical note. |

Companion to `docs/36` (architecture) and `docs/37` (certification specification) — this document is the practical, step-by-step operator walkthrough (Milestone 23 brief, deliverable 9).

---

## 1. Prerequisites

- `make up` has been run (Postgres/Timescale reachable, migrations applied through `0024`).
- A CSV file matching the schema in §2, on local disk.
- You know, and are prepared to explicitly state, three facts this tool will never guess for you: the file's **asset class**, its **source origin** (`real_market` / `sample` / `synthetic`), and that its timestamps are genuinely **UTC**.

## 2. Required CSV Schema

One row per bar, header row required, exact column names:

```
event_timestamp,timestamp_timezone,provider_symbol,open,high,low,close,
bid_open,bid_high,bid_low,bid_close,ask_open,ask_high,ask_low,ask_close,
volume_type,volume
```

- `event_timestamp` — ISO-8601, e.g. `2024-01-02T12:00:00Z`. May be naive (no offset) *only if* `timestamp_timezone` is exactly `UTC`.
- `timestamp_timezone` — must be exactly `UTC`. Any other value (including blank) is rejected outright — see `docs/36` §9.
- `provider_symbol` — the source's own spelling for this instrument (e.g. `XAUUSD`, `XAU_USD`). Must already be registered against your declared `--instrument`/`--provider` pair (§4) — an unmapped symbol is rejected, never guessed.
- `open`/`high`/`low`/`close` — required, plain decimal strings (e.g. `1900.00`) — never scientific notation, `NaN`, or `Infinity`.
- `bid_*`/`ask_*` — optional, but each quartet must be either fully present or fully blank.
- `volume_type` — one of `tick_volume`, `real_volume`, or blank (treated as `unknown`).
- `volume` — a non-negative integer, or blank. Must be blank if `volume_type` is blank/`unknown`.

A ready-to-use example: `apps/core/tests/support/sample_datasets/xauusd_5m_sample.csv` (288 rows, one full UTC day, `source_origin="sample"`).

## 3. One-Time Setup: Instrument Registration

The three Version-1 templates (`XAU/USD`, `EUR/USD`, `NAS100`) are registered automatically the first time you run a real (non-dry-run) import — `scripts/import_market_data.py` calls `instrument_templates.register_v1_instrument_templates()` before parsing. Registration is idempotent; running it repeatedly is a no-op. **Every field on these templates beyond asset class/currencies/timeframes is marked `requires_provider_verification=True`** — see `docs/36` §4 and `docs/39` for exactly what remains unconfirmed.

If you need a different instrument, register it yourself first via `aurum_core.marketdata.instrument_registry.register_instrument_metadata` (see that module's docstring for the full field list) — this tool does not invent instrument facts on your behalf.

## 4. Running an Import

```
make import-market-data \
  FILE=apps/core/tests/support/sample_datasets/xauusd_5m_sample.csv \
  PROVIDER=sample \
  INSTRUMENT="XAU/USD" \
  ASSET_CLASS=metal \
  TIMEFRAME=5m \
  SOURCE_ORIGIN=sample \
  SOURCE_DATASET_ID=demo-xauusd-5m \
  SOURCE_REVISION=rev-1
```

Every argument is required — none is defaulted, none is guessed. `FILE` may be given relative to the repository root or as an absolute path.

**Output**: a human-readable summary (rows read/accepted/rejected, with up to 20 rejection details), the certification verdict (status, dataset ID, fingerprint, completeness), and a machine-readable JSON certification report (deliverable 4's full schema, `docs/37` §2) on stdout. Pass `--json-out`/no direct Make equivalent yet — invoke the script directly for that (`.venv/bin/python scripts/import_market_data.py ... --json-out report.json`).

**Exit code**: `0` if certification status is `CERTIFIED` or `CERTIFIED_WITH_WARNINGS`; `1` if `REJECTED`, `INSUFFICIENT_METADATA`, `UNSUPPORTED_SOURCE`, or a dataset-identity conflict; `2` if the file does not exist.

## 5. Dry Run

Add `DRY_RUN=1` to preview the exact same computation — parsing, certification, fingerprinting — with **no database write at all**:

```
make import-market-data FILE=... PROVIDER=... INSTRUMENT=... ASSET_CLASS=... \
  TIMEFRAME=... SOURCE_ORIGIN=... SOURCE_DATASET_ID=... SOURCE_REVISION=... DRY_RUN=1
```

**Caveat, disclosed plainly**: dry run does not run the one-time instrument-template registration step (that would itself be a database write). If you have never run a real import for this instrument before, a dry run will report `INSUFFICIENT_METADATA` even though a real run would auto-register the templates first and then certify normally. Dry run also does not check for an identity conflict against a previously persisted manifest — it answers "does this file parse and certify", not "does this collide with prior history".

## 6. Re-importing the Same Data

Re-running the identical command is **idempotent** — the same `dataset_id` and `dataset_fingerprint` are produced, no duplicate row is written, and the same certification verdict is returned. If you present **different content** under the same `(instrument, timeframe, provider, source_dataset_id, source_revision)` tuple, the tool refuses with a `DatasetIdentityConflictError` (exit code `1`) rather than silently updating anything — declare a new `SOURCE_REVISION` for genuinely new/corrected content.

## 7. Interpreting a Rejection

| Status | What it means | What to do |
|---|---|---|
| `REJECTED` | The file itself has a structural problem (invalid OHLC, unparseable price, conflicting duplicate, out-of-order rows) | Fix the source file. Never re-run expecting a different outcome from identical content. |
| `INSUFFICIENT_METADATA` | The declared canonical instrument has no registered `instrument_registry` entry | Register it (§3) or use one of the three seeded templates. |
| `UNSUPPORTED_SOURCE` | The declared timeframe is outside `5m`/`15m`/`1h`/`1d` | Use a supported timeframe, or resample first. |
| `CERTIFIED_WITH_WARNINGS` | Usable, but with disclosed soft issues (missing bars, weekend anomalies, unknown volume semantics, etc.) — read `certification_reasons` | Decide per your own research standards whether the warnings are acceptable. |

## 8. What Happens After Certification

Nothing, automatically. Certification does not feed the live L0/L1/L2 pipeline, does not resample, and does not make the dataset available to any research module. `docs/40` documents the planned next milestone's use of a certified dataset (feature computation, regime classification, strategy backtests) — none of that exists yet, and none of it may claim real-data results unless the dataset genuinely certifies with `source_origin="real_market"` (`docs/36` §7).

## 9. Getting Real Data Connected

See `docs/39` for the complete, current list of what blocks a genuine `source_origin="real_market"` import today (no vendor credential exists in this environment) and what would need to change first.
