# ADR-0009 — Marketdata Identifier Construction (`candle_id`, `DataRegionRef`)

| Field | Value |
|---|---|
| ADR ID | ADR-0009 |
| Status | **Approved** (ratified 2026-07-11). Originally recorded per ADR-0008's explicit request for a producer-owned follow-up, held as Proposed pending the vendor decision record. `docs/06-market-data-vendor-decision.md` now exists and confirms nothing about the vendor changes this construction (candle_id/DataRegionRef depend only on instrument/timeframe/timestamps/versions, not vendor internals) — ratified without changes. |
| Date | 2026-07-10 |
| Amends | Nothing directly; resolves the open item ADR-0008 left for "the actual *producers*" of `candle_id` and (per ADR-0006) the `data_region` field name/construction. |
| Concerns | `packages/contracts.identifiers` (`CandleId`, new `DataRegionRef`); `apps/core/src/aurum_core/marketdata` (Milestone 2) |

## Context

ADR-0008 left every identifier format undecided, with one partial constraint: `candle_id` must be "stable" (docs/04 §1 — deterministically reproducible from its inputs, not random). It explicitly assigned resolving the concrete construction to "the actual producers of these identifiers" — `marketdata`, as of Milestone 2, is the first real producer. Separately, ADR-0006 identified `DataQualityChanged`'s identifying field ("affected data region") but deferred its exact name and construction to "the marketdata/integrity implementation ticket" — also Milestone 2.

Neither of these blocks Milestone 2 per ADR-0008's own text ("does not require resolving format to be useful or correct"), but leaving them undecided while writing the actual producer code would mean inventing the format ad hoc, twice, without a record. This ADR is that record.

## Decision

### `candle_id`

```
{instrument}|{timeframe}|{close_time.isoformat()}|{candle_build_version}
```

Example: `XAU/USD|5m|2026-07-10T12:05:00+00:00|v1`.

Rationale:
- **Deterministic and stable** (docs/04 §1's one hard constraint): the same candle slot always produces the same string from its own defining fields — no random component.
- **Includes `candle_build_version`, not just the candle's logical slot** (instrument+timeframe+close_time): a rebuild (docs/04 §8 corrections policy — "old versions remain readable and remain referenced by any decisions made from them") must produce a *new* `candle_id`, not silently repoint an existing one, or a previously-recorded reproducibility fingerprint's `source_candle_ids` (docs/04 §9) would resolve to different underlying data after a rebuild — breaking the replay guarantee (docs/02 P-07) this project treats as load-bearing. This is the one substantive design choice this ADR makes beyond "pick a deterministic string."
- Human-debuggable (a developer can read a `candle_id` and know what it is) — not a hard requirement, but a free property of this construction over e.g. a hash, with no offsetting cost.
- Requires `close_time` to carry zero microseconds (enforced by `marketdata` normalisation) so `isoformat()` output width is stable across all rows — a normalisation-layer responsibility, not this identifier's.

### `DataRegionRef`

```
{instrument}|{layer}|{timeframe_or_resolution}|{region_start.isoformat()}/{region_end.isoformat()}
```

Example: `XAU/USD|L2|5m|2026-07-10T00:00:00+00:00/2026-07-10T12:00:00+00:00`.

Rationale: same determinism requirement as `candle_id` (an integrity finding must be reproducibly identifiable), scoped to a half-open time range rather than one instant, since integrity checks (docs/04 §4, §11) evaluate ranges (a batch, a scan window), not single points. `marketdata.data_quality_states` stores `region_start`/`region_end` as real queryable `DateTime` columns; the string form is carried only on the `DataQualityChanged` event and in the table for human/audit legibility, never parsed back apart to answer a query.

## Consequences

- Both formats are implemented in `aurum_core.marketdata` (Milestone 2), not in `packages/contracts` — consistent with ADR-0008's own reasoning ("the identifier's format and the identifier's producer are different concerns and may have different owners"; `packages/contracts` continues to carry these as opaque, unconstrained `NewType(str)` wrappers with no schema-level `pattern` constraint).
- This ADR does not resolve `correlation_id`, `halt_id`, `record_id`, or `fingerprint_ref` — those have no producer yet (pipeline/registry/signals remain Milestone 1-scope or later).
- If `docs/06` (vendor decision record) or a future multi-vendor/multi-instrument extension changes how instruments are named, both constructions above must be revisited — they assume the instrument string itself is a stable, collision-free key component (true today: XAU/USD is the only instrument, docs/01 §3.1).
