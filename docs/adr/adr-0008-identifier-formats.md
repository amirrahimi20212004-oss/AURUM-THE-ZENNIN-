# ADR-0008 — Identifier Formats (candidate)

| Field | Value |
|---|---|
| ADR ID | ADR-0008 |
| Status | **Candidate — not approved.** Requirement recorded; no format chosen. Does not block Sprint 1 Ticket 3. |
| Date opened | 2026-07-10 |
| Concerns | `correlation_id`, `halt_id`, `candle_id`, `record_id`, `fingerprint_ref` (ADR-0006); introduced by `packages/contracts` (Sprint 1 Ticket 3) |

## Context

Sprint 1 Ticket 3 required implementing five identifier fields with no documented concrete format. No document (DOC-01–18, ADR-0001–0007) specifies whether `correlation_id` should be a UUID, a content hash, or a composite natural key — with one partial exception: DOC-04 §1 requires `candle_id` to be "stable" (deterministically reproducible from its inputs), which rules out random generation (e.g. `uuid4()`) for that one field specifically, without specifying the exact string shape.

Per Ticket 3's explicit instruction ("do not silently choose a UUID variant or string constraint... propose the smallest ADR or decision record needed"), this ADR records the requirement without resolving it.

## Decision (not made)

**No format is chosen by this ADR.** Ticket 3 proceeded without blocking on this question by implementing every identifier as an *opaque* `typing.NewType`-wrapped `str` (`CorrelationId`, `HaltId`, `CandleId`, `RecordId`, `FingerprintRef` in `aurum_contracts.identifiers`) — type-safe at the mypy level, validated only for non-emptiness at runtime, with zero structural/format constraint. This is judged sufficient for a schema layer whose job is to carry identifiers, not mint or parse them; it does not require resolving format to be useful or correct.

## What a future resolution must decide

1. Whether `correlation_id`/`halt_id`/`record_id`/`fingerprint_ref` should be a specific format (UUIDv4, UUIDv7, ULID, content hash, composite natural key) or remain deliberately opaque indefinitely.
2. `candle_id`'s exact deterministic construction (e.g. `{instrument}-{timeframe}-{close_time_iso}` vs. a hash of the candle's L1 input range) — this is the one identifier with an existing partial constraint (DOC-04 §1) that a resolution must respect.
3. Whether JSON Schema `pattern`/`format` constraints should be added to `packages/contracts/schemas/*.json` once a format is chosen (currently only `minLength: 1`).
4. Whether the resolution belongs in `packages/contracts` (schema-level constraint) or in the *producing* module (e.g. `pipeline` decides correlation_id shape; `packages/contracts` just carries whatever string it's given) — the identifier's format and the identifier's *producer* are different concerns and may have different owners.

## Consequences

- No code in `packages/contracts` or `aurum_core` currently validates or assumes any particular identifier format beyond non-emptiness.
- This ADR should be revisited before `pipeline`, `registry`, or `signals` are implemented (later Sprint 1 tickets / Phase 4+), since those modules will be the actual *producers* of these identifiers and will need to pick something.
