# ADR-0007 — Event Timestamp Semantics

| Field | Value |
|---|---|
| ADR ID | ADR-0007 |
| Status | **Approved** |
| Date | 2026-07-10 |
| Amends | `docs/04-data-and-reproducibility.md` §5, §9 (cross-reference notes only — no field-list content changes); adds `docs/03-system-architecture.md` §5.4 |
| Resolves | The timestamp-placement ambiguity identified during Sprint 1 Ticket 2's correction (is `occurred_at`/`evaluation_time` a contract field or a referenced-record field?) |

## Context

`docs/04` §5 mandates a *format* rule ("All stored timestamps are UTC, timezone-aware, never naive") but never decided a *presence* rule — which events carry which timestamp field, and why. `docs/03` §5.2's "Payload essentials" column is explicitly abbreviated and settles this for exactly one event (`CandleClosed`'s `close_time`). Ticket 2's withdrawn implementation invented a placement convention ("include only if no reference exists to recover it from") without documentary basis. This ADR replaces that withdrawn convention with one grounded in existing text, and extends it to cover `effective_at` — a term this ADR introduces because `docs/04` §1 already uses the equivalent concept without a formal name (`TickReceived`'s "vendor timestamp" vs. "received timestamp", `docs/04` §1 L0 row).

## Decision

### Four timestamp terms, precisely defined

| Term | Meaning | Source |
|---|---|---|
| `close_time` | The UTC instant a specific candle closed — a market-structural fact tied to one candle. | Named explicitly in `docs/03` §5.2 for `CandleClosed`. |
| `evaluation_time` | The `close_time` of the *specific candle that bounds a decision* — reused at the run/classification level. Already defined verbatim in `docs/04` §9 (fingerprint field: "UTC instant of the triggering candle close") and `docs/17` §8 (regime record field, identical wording). This ADR does not redefine it — it extends its use from "fingerprint/regime-record field" to "also a lightweight event field," for events that are themselves the notification of a completed evaluation. |
| `effective_at` | The UTC instant an externally-determined condition genuinely took effect — a scheduled calendar boundary, a market-price-driven signal-state trigger. Distinct from `occurred_at`: the system may observe/emit the event later than the condition's true effective instant. Directly modelled on the existing, unnamed `docs/04` §1 L0 pattern (vendor timestamp = when the quote was market-effective; received timestamp = when Aurum's ingest observed it) — this ADR gives that existing pattern a name usable beyond L0 ticks. |
| `occurred_at` | The UTC instant the system itself detected, emitted, or produced the event, with no more specific externally-determined instant to distinguish it from. |

`close_time` and `evaluation_time` are the same underlying concept (a candle's closing instant) at two altitudes — `close_time` on the candle event itself, `evaluation_time` when that instant is being cited as the boundary of a *decision* made in response to it. They are never both present on the same event.

### Per-event resolution (all 12 named v1 events)

| Event | Timestamp field(s) | Rationale |
|---|---|---|
| `TickReceived` | `vendor_ts`, `received_ts` (existing `docs/04` §1 / `docs/03` §5.2 terms, unrenamed) | Already a documented two-timestamp event; the clearest existing precedent for the `effective_at`/`occurred_at` distinction, kept in its native vocabulary rather than forced into the new terms. |
| `CandleClosed` | `close_time` | Explicit in `docs/03` §5.2; the event's one defining instant. |
| `DataQualityChanged` | `occurred_at` | No documented basis (`docs/04` §11) for a distinct "true onset" instant separate from detection; adding one would be an invented, unverifiable timestamp. |
| `RegimeUpdated` | `evaluation_time` | Directly reuses `docs/17` §8's own regime-record field — not a new invention, a pull-through of an existing mandatory field. |
| `CalendarWindowChanged` | `effective_at` | The window's open/close is a scheduled, precisely known instant; deterministic and identical to detection time for a scheduled boundary, so no separate `occurred_at` is added (would be redundant). |
| `RunCompleted` | `evaluation_time` | Required for "independently interpretable enough for ordering and audit" (this ticket's instruction) without duplicating the full fingerprint — see "Ordering and replay" below for why `evaluation_time`, not `occurred_at`, is correct here. |
| `SignalPublished` | `evaluation_time` | Same reasoning as `RunCompleted` — one of the three terminal outcomes of the same run. |
| `SignalVetoed` | `evaluation_time` | Same. |
| `NoTradeRecorded` | `evaluation_time` | Same. This revises Ticket 2's original design, which included no timestamp at all on these four events — insufficient for independent ordering, per this ticket's explicit requirement. |
| `SignalStateChanged` | `effective_at` | The market-price instant a transition (e.g. stop hit) became true, distinct from monitor-detection latency. No paired `occurred_at` added now — no documented detection-latency model exists yet to justify a second field; add one later only if a specific latency-sensitive requirement (e.g. slippage measurement) creates a documented need. |
| `SystemHalted` | `occurred_at` | The halt condition and the system's halt response are computed together in one fail-closed gate check (`docs/01` §6, `docs/02` P-08) — there is no separate "true onset" instant to distinguish from detection. |
| `SystemResumed` | `occurred_at` | Same. |

### Ordering and deterministic replay

Every timestamp above **must** be sourced from the active `Clock` (`RealClock` in live/shadow, `SimulatedClock` in backtest/replay — `docs/03` §5.1), never from a hardcoded wall-clock call. This is not optional: in backtest mode, literal wall-clock time (how long the backtest process has been running) bears no relationship to the simulated market instant an event represents, and would corrupt ordering entirely — a backtest replaying years of history in minutes would cluster thousands of events at nearly the same real-world instant. `close_time`/`evaluation_time` are inherently clock-mode-correct already (they derive from candle data, identical in both modes by construction, per `docs/02` P-03). `effective_at` and `occurred_at` are not automatically clock-mode-correct — implementers must explicitly source them from the injected `Clock`, and this is the acceptance test any future implementation of these fields must include.

## Consequences

- `docs/03` §5.4 (new, shared with ADR-0006) becomes the canonical per-event timestamp reference.
- `docs/04` §5 and §9 receive short cross-reference notes pointing to `docs/03` §5.4 (no field-list changes — `docs/04` §9's fingerprint fields are unchanged and remain the authoritative full-detail source; events now denormalize exactly one field, `evaluation_time`, from it, never the full fingerprint).
- No event gains more than one timestamp field, except `TickReceived` (which already had two, documented independently of this ADR).
- Any future event beyond the current 12 must be assigned a timestamp field using this same four-term vocabulary and reasoning — not a new ad hoc term.
