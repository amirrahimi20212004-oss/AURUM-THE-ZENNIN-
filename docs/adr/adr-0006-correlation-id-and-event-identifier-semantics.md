# ADR-0006 — Correlation-ID and Event-Identifier Semantics

| Field | Value |
|---|---|
| ADR ID | ADR-0006 |
| Status | **Approved** |
| Date | 2026-07-10 |
| Amends | `docs/02-engineering-principles.md` P-13 (Enforcement clause only); adds `docs/03-system-architecture.md` §5.4 |
| Resolves | The correlation-ID ambiguity identified during Sprint 1 Ticket 2's correction (does P-13 apply to every system event, or only pipeline-run events?) |
| Concerns | `docs/17-market-regime-engine.md` §8 — see "Conflict discovered — resolved by ADR-0011" below |

## Context

`docs/02` P-13's two clauses read differently once applied to events outside a single pipeline run's own journey:

- **Rule**: "every pipeline run carries a correlation ID from data event to publication/halt" — explicitly run-scoped.
- **Enforcement**: "correlation ID is a required field on every event and record" — reads unqualified, and was never reconciled against the Rule clause's narrower scope.

Ticket 2's implementation work surfaced this directly: `CandleClosed` cannot carry the correlation ID of a run it causally precedes (the ID is opened *in response to* `CandleClosed` per `docs/03` §5.3 — "`UC->>AU: run opened (correlation ID)`" happens after the triggering event, not before), and `SystemHalted`/`SystemResumed` are system-wide conditions, not the recorded outcome of one specific run. Forcing a pipeline correlation ID onto either would be either causally impossible (`CandleClosed`) or semantically false (`SystemHalted`/`SystemResumed`, which can span or precede many runs).

## Decision

### Taxonomy

Four categories, defined once here and referenced by `docs/03` §5.4 and future contract work:

1. **Source/context events** — market or infrastructure facts that exist independently of, and causally precede, any pipeline run that consumes them. A pipeline run reads these as inputs; it does not produce them.
2. **Pipeline-run events** — the recorded journey and outcome of one specific coordinator-orchestrated run, from its triggering data event to its terminal state (published, vetoed, or no-trade).
3. **Signal-lifecycle events** — state transitions of one already-published signal, occurring after the run that published it has already completed. Not named as one of the task's original four categories, but required: `SignalStateChanged` fits none of the other three (see "Fifth category" below).
4. **System-wide operational events** — conditions affecting the platform as a whole, not attributable to one run.

A fifth concept, **persisted records**, is not an event category but the referenced target every event above may point to (the reproducibility fingerprint, a decision row, a signal row, an incident row). Records carry full detail; events carry only what's needed to identify, order, and locate the record.

### Per-event resolution (all 12 named v1 events, `docs/03` §5.2)

| Event | Category | Correlation/identifier requirement |
|---|---|---|
| `TickReceived` | Source/context | None. Pre-run; identified by its own natural key (vendor, instrument, vendor timestamp, sequence/hash — `docs/04` §3). |
| `CandleClosed` | Source/context | None. Causally precedes any run's correlation ID (settled by `docs/03` §5.3 sequencing, not an interpretation). Identified by `candle_id`. |
| `DataQualityChanged` | Source/context | None. Not attributable to one run — gates potentially many. Identified by the affected data region (`docs/04` §4); precise field name deferred to the marketdata/integrity implementation ticket. |
| `RegimeUpdated` | Source/context | None, as an *event*. See "Conflict discovered — resolved by ADR-0011" below — the underlying Regime Record (`docs/17` §8) previously disagreed; now resolved. |
| `CalendarWindowChanged` | Source/context | None. Identified by `window_id` (already named in `docs/03` §5.2). |
| `RunCompleted` | Pipeline-run | **Required.** Already explicit in `docs/03` §5.2. |
| `SignalPublished` | Pipeline-run (terminal) | **Required** — the correlation ID of the run that published it. Also gets a new `signal_id` (below), since its life continues past the run's own scope. |
| `SignalVetoed` | Pipeline-run (terminal) | **Required.** |
| `NoTradeRecorded` | Pipeline-run (terminal) | **Required.** |
| `SignalStateChanged` | Signal-lifecycle | **Not** the originating run's correlation ID — P-13's Rule clause scopes correlation IDs to "data event **to publication/halt**"; this event fires strictly after publication, outside that stated span. Uses `signal_id` instead (new; identifies which published signal is transitioning; the originating run remains reachable via the signal record's own reference, not duplicated onto every state change). |
| `SystemHalted` | System-wide | **Not** a pipeline correlation ID (per this ticket's explicit instruction: define a purpose-built identifier rather than overload run semantics). New `halt_id`. |
| `SystemResumed` | System-wide | Same `halt_id` as the `SystemHalted` it clears, so the pair can be joined without a pipeline correlation ID. |

### DOC-02 P-13 amendment

The Enforcement clause is narrowed to match the Rule clause's own scope, and cross-referenced to the table above (full text applied in `docs/02` directly by this ADR's companion edit):

> Enforcement: correlation ID is a required field on every **pipeline-run-scoped** event and record — the run's own journey from its triggering data event through its terminal outcome (published, vetoed, or no-trade). Source/context events that causally precede a run's opening, and system-wide operational events not tied to one run, are identified per `docs/03` §5.4 instead (e.g. `candle_id`, `window_id`, `halt_id`, `signal_id`) — never a pipeline correlation ID. The audit module refuses pipeline-run-scoped records lacking their correlation ID.

### Conflict discovered — resolved by ADR-0011

`docs/17-market-regime-engine.md` §8's Regime Record schema included a field literally named `correlation_id` ("Audit"). The regime engine classifies on its own 15-minute cadence (`docs/17` §6: "one pure function: `(feature_vector, previous_regime_state, config_version) → regime_record`") — it is not produced by a coordinator-orchestrated pipeline run, so under this ADR's resolution it should not carry a pipeline correlation ID. This was a direct textual conflict between an already-approved document (`docs/17`) and the resolution above. **This ADR did not resolve it** — `docs/17` was outside this task's authorized amendment scope (`docs/02`/`docs/03`/`docs/04` only). **Resolved 2026-07-11 by ADR-0011** (Milestone 3): `docs/17` §8's field is renamed to `classification_ref`, with explicit text stating it is the regime engine's own internal audit identifier, not a pipeline-run correlation ID.

## Consequences

- `docs/02` P-13's Enforcement clause is narrowed as shown above.
- `docs/03` §5.4 (new) becomes the canonical per-event identifier reference; this ADR is its decision record.
- `signal_id` and `halt_id` are new, minimal, purpose-built identifiers — not general-purpose "trace IDs" invented speculatively. Neither has a concrete field type/format decided here (deferred to the contracts-scaffold ticket).
- `docs/17` §8's conflict is resolved by ADR-0011 (2026-07-11): the field is renamed `classification_ref`.
