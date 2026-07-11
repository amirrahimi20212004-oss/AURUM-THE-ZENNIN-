contracts — versioned event/API/vector schemas (JSON Schema / OpenAPI), generated Python + TS types. Includes AI-writable schemas (must contain no decision-path numerics — T-SCHEMA). Arrives Phase 1.

## Status (Milestone 2 — `DataQualityChanged` added)

Six events are now implemented: the five Phase 1 events (`CandleClosed`, `RunCompleted`, `NoTradeRecorded`, `SystemHalted`, `SystemResumed`) plus `DataQualityChanged` (Milestone 2, marketdata integrity service). This is the **authoritative source** for these schemas — `aurum_core` consumes them as a dependency (`aurum-contracts`, editable local path) and must never hand-duplicate an event definition. `DataQualityChanged.data_region` is a new `DataRegionRef` identifier (ADR-0009 records its construction, owned by `marketdata`, the producer). `TickReceived` remains unimplemented — Milestone 2's ingestion path is OHLC-bar-shaped, not tick-shaped (see the Milestone 2 completion report).

## Status (Sprint 1 Ticket 3 — Authoritative Core Event Contracts Package)

The five Phase 1 events (`CandleClosed`, `RunCompleted`, `NoTradeRecorded`, `SystemHalted`, `SystemResumed`) were implemented first. This is the **authoritative source** for these schemas — `aurum_core` consumes them as a dependency (`aurum-contracts`, editable local path) and must never hand-duplicate an event definition.

- `schemas/*.v1.schema.json` — canonical JSON Schema, one file per event. `additionalProperties: false`; explicit `required` lists; `date-time` format on every timestamp field.
- `src/aurum_contracts/` — the Python binding: **explicitly declared, not code-generated**. A real codegen pipeline (e.g. `datamodel-code-generator`) was judged disproportionate tooling for 5 events at this stage; instead, `tests/test_schema_parity.py` verifies every event class serialises to output that validates against its own schema file (including JSON Schema format-checking), so the hand-written binding cannot silently drift from the canonical schema. Revisit code generation if/when the event count grows enough to justify the tooling.
- Stdlib-only runtime code (no FastAPI, no `aurum_core` import — verified by `tests/test_import_boundary.py`). `jsonschema` is a dev/test-only dependency, used solely by the parity test.
- No TypeScript bindings yet — `apps/web` (the only TS consumer) is a Phase 6 deliverable; nothing needs them now, and `packages/contracts/README.md`'s "generated Python + TS types" doesn't gate Python delivery on TS being ready simultaneously.

- `src/aurum_contracts/price.py` — `Price`, the exact decimal price representation (ADR-0003, Approved): integer mantissa + explicit decimal scale, never a binary float, at any stage. `CandleClosed.open/high/low/close` are `Price`-typed and validated (`high` is the max, `low` is the min, exact integer comparison across mismatched scales). ADR-0003 documents the full evaluation (float / `Decimal` / fixed-point / mantissa+scale) with empirical benchmark evidence — read it before adding any other price-bearing field.

**Known gaps, not implemented here:**
- Identifier formats (`correlation_id`, `halt_id`, `candle_id`, `record_id`, `fingerprint_ref`) are deliberately opaque, unconstrained strings — see ADR-0008 (candidate, non-blocking).
- The other six named v1 events (docs/03 §5.2) — no producer/consumer exists yet for any of them.
- Numeric determinism for *computed* feature values (moving averages, ATR, etc.) — ADR-0003 covers exact vendor-sourced prices only; computed values are a distinct, still-open question targeted for Phase 3 (docs/18 §8.3).

### Local setup

```
cd packages/contracts
uv venv
uv pip install -e ".[dev]"
```
