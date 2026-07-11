# ADR-0011 — Regime Record Identifier Amendment (resolves the ADR-0006/docs/17 conflict)

| Field | Value |
|---|---|
| ADR ID | ADR-0011 |
| Status | **Approved** |
| Date | 2026-07-11 |
| Amends | `docs/17-market-regime-engine.md` §8 (Regime Record schema) |
| Resolves | The conflict ADR-0006 identified but explicitly declined to fix, since `docs/17` was outside that ADR's amendment authority (`docs/02`/`docs/03`/`docs/04` only) |

## Context

ADR-0006 established the correlation-ID taxonomy (source/context, pipeline-run, signal-lifecycle, system-wide events) and resolved all 12 named v1 events against it, but flagged one unresolved conflict in its "Conflict discovered, not resolved" section: `docs/17` §8's Regime Record schema includes a field literally named `correlation_id`, even though the regime engine classifies on its own 15-minute cadence (`docs/17` §6: *"one pure function: `(feature_vector, previous_regime_state, config_version) → regime_record`"*) — it is not produced by a coordinator-orchestrated pipeline run, so under ADR-0006's own resolution it should not carry a pipeline correlation ID. ADR-0006 recommended, but did not execute, a fix: *"amend `docs/17` §8 to rename that field (e.g. `classification_ref` or `audit_trail_id`) and state explicitly that it is the regime engine's own internal audit identifier, not a pipeline-run correlation ID."*

Milestone 3 implements the regime record schema in code (`intelligence.regime`) for the first time. Implementing a field named `correlation_id` that is not, in fact, a pipeline correlation ID would bake the exact ambiguity ADR-0006 flagged directly into the schema — this ADR resolves it before that happens.

## Decision

Rename `docs/17` §8's `correlation_id` field to **`classification_ref`**.

- `classification_ref` is the regime engine's own internal audit identifier for one classification event — analogous to `candle_id` (a source/context artifact's own stable identifier, ADR-0009) or `fingerprint_ref` (a pointer to a full-detail record), not a pipeline-run correlation ID in ADR-0006's taxonomy sense.
- Construction: deterministic, following the same pattern ADR-0009 established for `candle_id` — `{instrument}|{taxonomy_version}|{evaluation_time.isoformat()}|{engine_version}|{config_version}` — stable, reproducible from the classification's own defining inputs, never a random UUID (mirroring `candle_id`'s "stable" requirement, docs/04 §1, applied here by analogy since a regime record is exactly as append-only/re-derivable as a candle).
- `docs/17` §8's Regime Record table is amended: the row `| \`correlation_id\` | Audit |` becomes `| \`classification_ref\` | Audit — this engine's own internal identifier for this classification (not a pipeline correlation ID; see ADR-0006, ADR-0011) |`.
- Every other field in `docs/17` §8 is unchanged.
- `docs/17`'s per-event/per-record correlation semantics now fully agree with ADR-0006's taxonomy: `RegimeUpdated` (the event) carries no correlation ID (already resolved, ADR-0006, docs/03 §5.4); the Regime Record (the persisted artifact the event points at) carries `classification_ref`, not `correlation_id`. If a future consumer (e.g., a pipeline run that consulted a regime record while making a decision) needs to trace *that run's* correlation ID, it does so from its own pipeline-run-scoped records referencing `classification_ref`, not the reverse — consistent with how `fingerprint_ref` and `candle_id` are consumed by pipeline-run records without being pipeline-run identifiers themselves.

## Consequences

- `docs/17` §8 is amended in place (this ADR is its decision record — the same pattern ADR-0002/0004 used for `docs/17`/`docs/04`).
- ADR-0006's "Conflict discovered, not resolved" note is now resolved; this ADR is cross-referenced from that section.
- `intelligence.regime`'s Regime Record implementation (Milestone 3) uses `classification_ref` from the start — no migration from a wrongly-named field is needed since no code implementing this record existed before this ADR.
- No change to `RegimeUpdated`'s event schema (docs/03 §5.4) — that was already correctly resolved by ADR-0006; this ADR only fixes the underlying record's own field name.
