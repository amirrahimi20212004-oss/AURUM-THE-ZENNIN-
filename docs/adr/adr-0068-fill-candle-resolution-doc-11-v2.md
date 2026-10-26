# ADR-0068 — Resolve stop/target on the fill candle: execution model `doc-11-v2` (P836)

| Field | Value |
|---|---|
| ADR ID | ADR-0068 |
| Status | **Approved** — amends DOC-11 §4 (new §4.5) and the research + paper execution path |
| Date | 2026-10-26 |
| Amends | DOC-11 (version 0.2.0); `research.execution`, `research.backtest`, `paper.broker`, `challenger.validation_pipeline`, `research.reports`, `challenger.comparison` |
| Concerns | docs/84 §9 F3; docs/85 §2; P-14 honest reporting; ADR-0014 (paper broker reuses DOC-11 primitives) |

## Context

`ExecutionSimulator` and `PaperBroker` filled an entry on a candle and then
skipped the rest of that candle, so stop and target were first checked on
the *next* candle. A stop-entry whose own candle traded through both the
entry and the stop therefore survived, and could later be booked as a win.
DOC-11 §1 makes "every ambiguity resolved against the trader" load-bearing;
this one was resolved for the trader. No existing test exercised the fill
candle, which is why 68 tests passed both before and after the fix.

## Decision

1. **Check the fill candle**, resolving the unknowable intrabar order
   conservatively (DOC-11 §4.5):
   - market entry: the candle is wholly post-fill; normal §4 rules;
   - stop/limit entry: the stop is assumed hit after the fill if the range
     reaches it (exit at the stop level, since the open preceded the fill);
   - target: credited for stop entries (geometry proves it came after the
     fill), never for limit entries (it may have printed before the fill).
2. **Version it.** `EXECUTION_MODEL_VERSION = "doc-11-v2"`. `doc-11-v1`
   remains selectable only to replay evidence on record; unknown versions
   raise. The challenger pipeline records the version the backtest actually
   ran.
3. **Never mix versions.** Pooling trades across a family's experiments
   (family reports, challenger comparisons) raises
   `MixedExecutionModelError` when the family spans versions.
4. **Never rewrite evidence.** Stored rows keep `doc-11-v1`; reruns are new
   rows.
5. **One rule for backtest and paper**, via `resolve_fill_candle`, so the two
   cannot drift.

## Alternatives rejected

- *Fix silently under `doc-11-v1`*: old and new results would be
  indistinguishable — the silent rewrite P836 forbids.
- *Assume the fill came last on the fill candle* (never check it): the
  status quo, and optimistic.
- *Use a lower-timeframe series to order the candle's events*: correct when
  1-minute data exists, but it changes the data contract of every caller.
  Left as future work; the conservative rule is the safe default meanwhile.
- *Migrate stored rows to v2*: impossible without re-simulating, and it
  would destroy the record of what was believed and why.

## Consequences

- v2 results are never better than v1 on the same signals; the size of the
  difference is unknown and is not guessed.
- A family with a v1 trial must be rerun under v2, or reported per version,
  before its trades can be pooled again.
- The strategy lab's own engine already resolved the fill bar and is
  unaffected.
