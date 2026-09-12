# M91 — Sample Scope: When Is the LSE Spread Field Usable?

Reproduce with `scripts/research/m91/pinning_by_month.py` and `pinning_any.py`.

This document exists because the answer bounds every spread-based study Aurum
can run, including M90's and M91's.

## 1. XAU/USD — the encoding changed exactly once

Fraction of ticks inside a constant-spread stretch of ≥1000 ticks:

| Month | Ticks | Pinned | Pinned % |
|---|---|---|---|
| 2026-05 | 1,849,121 | 1,849,121 | **100.00%** |
| 2026-06 | 2,705,416 | 2,705,384 | **100.00%** |
| 2026-07 | 4,165,302 | 2,543,472 | 61.06% |
| 2026-08 | 834,695 | 0 | **0.00%** |

Daily resolution locates the change precisely:

| Day range | Pinned % |
|---|---|
| 2026-05-19 … 2026-07-17 | **100.00% every single day** |
| *(4.65-day data gap)* | — |
| 2026-07-22 | 20.55% |
| 2026-07-23 … 2026-08-07 | **0.00% every single day** |

The transition happens inside the 2026-07-17 08:22 → 2026-07-22 00:00 gap and
completes during 2026-07-22. There is no gradual drift: every day is either
100.00% or 0.00%, with one mixed day.

**Before the change the spread field carries no tick-level information at all.**
It is one value stamped across an hour — 465 of 531 stretches are within six
seconds of an exact integer number of hours (60.0 min ×368, 120.0 ×70,
180.0 ×24, 240.0 ×7, 300.0 ×3).

## 2. The artifact is dataset-specific, not platform-wide

| Instrument | Dataset | Window | Pinned % | Hour-aligned stretches |
|---|---|---|---|---|
| XAU/USD | `commodity` | 2026-05-19 … 2026-07-17 | **100.00%** | 465 within 6 s |
| XAU/USD | `commodity` | 2026-07-23 … 2026-08-07 | **0.00%** | none |
| NAS100/USD | `index` | 2026-06-10 … 2026-06-23 | **100.00%** | 66 within 6 s |
| EUR/USD | `fx` | 2026-06-10 … 2026-06-23 | 1.62% | none (2 stretches, both under 1 h) |
| EUR/USD | `fx` | 2026-07-01 … 2026-07-14 | **0.00%** | none |

EUR/USD is unaffected throughout. This is why the Section 0 cross-instrument
test worked cleanly: EUR/USD is the one instrument checked whose spread field
was live during the contaminated window.

Whether NAS100 also switched on 2026-07-22 is being checked.

## 3. Consequences

**VERIFIED — for any spread, quote or execution-cost study:**

1. XAU/USD tick spread is usable only from **2026-07-22**. Anything earlier is
   an hourly stamp.
2. NAS100/USD tick spread is hour-stamped at least through 2026-06-23.
3. EUR/USD tick spread is live across everything checked.
4. Distributional statistics on pinned data are approximately valid — the
   stamped value is a real spread observation, just held constant — but every
   *dynamic* statistic (autocorrelation, persistence, transition, duration) on
   pinned data measures the stamp.

**Effect on M90:** 74% of M90's pooled sample is hour-stamped. Its median
survives (see `01-section0-integrity.md` §5) because a downsampled spread still
has roughly the right distribution. Its `state_occupancy`, trailing z-scores
and any duration statistic do not.

**Effect on M91:** the usable sample is **2026-07-22 → 2026-08-07, 16 calendar
days, 2,456,557 ticks**. All Section 1–5 and Section 8 results carry this
scope.

**UNKNOWN:** the cause. Nothing in the API, dataset or WebSocket documentation
mentions a spread encoding, a change to one, or a distinction between stamped
and live quote fields, and no response field distinguishes them. Recorded as
UNKNOWN rather than inferred.

## 4. Action for the data layer

Any Aurum ingestion of LSE tick data should compute the pinned fraction per
instrument-day and refuse to serve dynamic spread statistics for days above a
threshold. The check is cheap: one pass counting constant-spread run lengths.
This is a recommendation, not an implemented change — no ingestion code is
modified by M91.
