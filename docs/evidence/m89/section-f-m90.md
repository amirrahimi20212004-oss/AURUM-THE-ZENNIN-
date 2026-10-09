# SECTION F — M90 RECOMMENDATION

> ## **M90 — The T2 Quote Corpus and the Measured Cost of Trading**
> EUR/USD tick-level bid/ask, 2009 → present
> **Plus the same-day, non-blocking action: start the Coinbase and CBOE recorders.**

This is the study M88 recommended, and M89's corpus build **strengthened the
case for it rather than superseding it**.

## Why M89 did not change the recommendation

M89 set out to attach participant state to the deep corpus. It succeeded for
positioning, tick activity and cross-market — and in doing so established two
facts that make the quote corpus more urgent, not less:

**1. The deep corpus cannot carry dealer state at all.** XAU tick bid/ask begins
2026-04-27; the corpus ends 2024-07-01. Disjoint, permanently. Dealer-quote
research needs a different substrate, and EUR/USD is the only instrument where
one exists with depth.

**2. The participant features that *did* attach are weaker than their state
counts suggest.** Positioning is 609 independent observations wearing a
243,676-state disguise. Cross-market is confined to 28% of states. Tick activity
is attached to 99.92% but is non-stationary by 14× and semantically unconfirmed.

**None of the three is a strong candidate.** The corpus's most interesting
composite state — crowded positioning meeting an activity surge — occupies
**575 states (0.24%)**, where the permutation ceiling is ≈ 0.120, about nine
times any effect this programme has ever measured.

## What M90 delivers

**Primary — a measured friction model.** Round-trip cost by session, volatility
state and year, from 17 years of tick-level bid/ask. This replaces the 0.25
constant that DOC-11 §5/§11 explicitly defers as unmeasured and that every
economic verdict from M82 to M86 rests on. Measured on 3.4 months of XAU:
median **0.61**, p95 **2.55**. M84's break-even shortfalls move from
7.2×/4.1×/2.1× to **17.9×/10.3×/5.3×**.

**Secondary — the T2 corpus itself.** A participant-aware substrate carrying
dealer state, on the deepest data Aurum has access to, reusable by every future
study.

**Tertiary — the dealer-behaviour test (S-2).** Upside, not the justification.

## Against the four criteria

| criterion | assessment |
|---|---|
| **Maximum information gain** | Corrects the denominator of every economic verdict already published. No other available study changes a conclusion that has already been drawn. |
| **Minimum engineering effort** | 8–12 hours for the friction model. The export path, parquet handling and bid-series verification all exist and are committed. |
| **Maximum scientific validity** | The primary deliverable is an **observation**, not a correlation. It cannot fail to replicate, because there is nothing to replicate. |
| **Reusable across all future strategies** | Friction enters the denominator of every economic verdict Aurum will ever issue; dealer state feeds every future conditional study. Neither is strategy-, instrument- or horizon-specific. |

## Pre-registration requirements, fixed now

- Friction reported as a **distribution** — median, p05, p95, by state — never a
  point estimate. A 3-week sample said p95 = 0.69; 3.4 months said **2.55**. A
  single number would have been wrong by 3.7×.
- **First, cheaply, verify `ask` coverage across the full FX span.** A 2010
  export shows 386,354 ticks with `ask` non-null in 100.00%; one more export at
  2009 and one at 2015 confirms the span before any analysis is built on it.
- **EUR/USD has no tick volume column.** Tick *count* per bar is derivable by
  counting rows; traded volume is not available. Any feature assuming volume
  must be declared inapplicable rather than silently substituted.
- S-2 runs **within volatility terciles and against residuals**; decile profile
  mandatory alongside every IC.
- **Holdout: most recent 12 months of EUR/USD, unopened** until discovery and
  validation are complete.
- **Abandonment condition** — if `spread_pct` shows |IC| below its own
  block-permutation ceiling at both horizons on both instruments, S-2 is
  archived and dealer-behaviour research stops. The friction model stands
  regardless; it does not depend on S-2's result.

## Honest expectation

Given this programme's base rate — **0 of ~1,280 conditions tested has ever
beaten its pre-registered bar** — the expected outcome is that S-2 is archived
and the friction model is what M90 delivers.

That is still the right study, because it is the only one whose primary
deliverable cannot fail, and because Aurum has been grading five milestones of
research against a cost number it invented.
