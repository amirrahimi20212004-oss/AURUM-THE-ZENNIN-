# M91 Section 4 — Participant Relationships

Section 4 has two halves. They have different answers.

---

## 4a. Participant-state linkage — NOT ANSWERABLE

**Status: BLOCKED. No result is reported because none can be computed.**

### The two datasets do not overlap

| Dataset | Span |
|---|---|
| M89 participant corpus (243,676 states, COT + tick activity + cross-market) | **2021-01-04 → 2024-06-28** |
| M91 usable execution states (live spread field) | **2026-07-22 → 2026-08-07** |
| Overlap | **zero days** |

This is not a new discovery. M89's own module docstring recorded it when the
corpus was built:

> The spread gap is the central structural fact of this corpus: XAU/USD tick
> bid/ask begins 2026-04-27, four and a half months of history, and the state
> corpus ends 2024-07-01. They do not overlap at all. Dealer-quote features
> therefore cannot be attached to the deep corpus, and a separate short corpus
> is required for them.

M91 narrows the usable window further. M89 assumed dealer-quote data begins
**2026-04-27**; `05-sample-scope.md` shows the spread field is hour-stamped
until **2026-07-22**, so the genuinely usable dealer-quote history is 16 days,
not four and a half months.

### A fresh COT pull would not rescue it

Fetching current COT data was considered and rejected on power, before running
it:

- COT is released **weekly**. A 16-day window contains **2 or 3 releases**.
- M86 Phase 1 already rejected COT on power grounds against a corpus of
  243,676 states spanning three and a half years. Against 2–3 observations the
  question is not close.

Running it would produce a number. The number would carry no information, and
reporting it would be worse than reporting nothing.

### What would unblock this

Either of the following, and neither is a research task:

1. **Accumulate forward.** Live-spread history grows one day per day from
   2026-07-22. Roughly **12 months** of accumulation gives ~50 COT releases —
   the minimum for a participant-linkage study with any power. Nothing needs to
   be decided now; the data needs to exist.
2. **Source historical tick bid/ask from elsewhere.** LSE's XAU/USD spread
   field does not carry usable tick-level information before 2026-07-22, so
   this cannot be backfilled from LSE at any price.

**Recommendation: do not attempt participant-linkage of execution state until
the live-spread history is at least 12 months long.** Record the blocker, start
the clock, and spend M92 on what the 16 days can answer.

---

## 4b. Cross-market execution-state propagation

**Status: IN PROGRESS.** Requires EUR/USD and NAS100/USD ticks over
2026-07-22 → 2026-08-07 — the same window as the XAU/USD live-spread data.

The pulls attempted before this window was identified used June and early-July
dates, which sit in XAU/USD's hour-stamped era and cannot answer the question.
Those exports are retained but are not usable for 4b.

One finding from them is already recorded in `05-sample-scope.md` and matters
for 4b's design: **NAS100/USD is 100% hour-stamped through at least
2026-06-23, while EUR/USD is not stamped at all.** If NAS100 did not switch to
live encoding on 2026-07-22 as XAU/USD did, cross-market propagation is
testable only against EUR/USD, and the three-instrument comparison the brief
asks for reduces to two. That is determined by the data, not by choice, and
will be reported either way.
