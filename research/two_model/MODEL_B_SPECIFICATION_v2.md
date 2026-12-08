# Model B — v2 Specification (interview addendum)

Status: **PREREGISTERED / FROZEN 2026-11-08** before any v2 result was computed. v1 (MODEL_B_SPECIFICATION.md)
and its results remain valid for what they tested: profile levels **plus a candle-rejection trigger the interview never
describes**, with 50%-at-1R exits that the interview contradicts.

## 1. Stated (S) vs inferred (I)

| # | Element | Source | v2 rule |
|---|---|---|---|
| 1–2 | Prior-day RTH volume profile + daily TPO; VAH/VAL; "other auction levels" | S (others unspecified) | I: prior-day volume VAH/VAL (TPO tested in v1; "other levels" not invented) |
| 3 | Options gamma / other contextual levels | S | **BLOCKED** (no historical OI; see Model A v2 §3) |
| 4 | Wait for price to reach the level | S | I: a 5m bar trades through the level |
| 5–7 | Order-flow heatmap, trade bubbles, who is winning, absorption | S (**central**, discretionary) | **BLOCKED** — no L2/L3 book or trade-side data; not approximated from candles |
| 8 | 12.5-pt fixed stop | S | 12.50 pts |
| 9 | Quick favourable impulse → stop to break-even | S (impulse size unstated) | I: +1R (12.5 pts) touch, effective next bar |
| 10 | ~80% off at 4R unless another target is more appropriate | S | 80% at +50 pts through-fill (X-4R); or 80% at VWAP when VWAP is ≥1R away at entry, else 4R (X-VW) |
| 11 | VWAP / market-structure targets for the rest | S (discretionary) | I: 20% runner held to the BE stop or 15:55 (no invented structure target) |
| 12 | Buy failed-auction lows, sell failed-auction highs | S | I: two definitions — **VA**: 5m bar beyond prior VAL/VAH and closes back inside value; **PD**: 5m bar beyond prior-day RTH low/high and closes back inside the prior range. **No** 60-min-extreme or candle-shape condition (v1's B-A base trigger is dropped) |
| — | Session window, trades/day | not stated | I: 5m bars closing 09:45–15:00; ≤3/session; one position at a time |

## 2. Hypotheses (family V2, Model B part)

| ID | Failed-auction definition | Exit |
|---|---|---|
| BV2-VA-4R | VA | 80% at 4R, 20% runner |
| BV2-VA-VW | VA | 80% at VWAP (if ≥1R) else 4R, 20% runner |
| BV2-PD-4R | PD | 80% at 4R, 20% runner |
| BV2-PD-VW | PD | 80% at VWAP (if ≥1R) else 4R, 20% runner |

Controls: C-rand (same session, random time and direction) and C-time, both with identical exits and costs. Gates
G1–G3, Holm over the 6 V2 tests. Holdout: not evaluated.

**Scope statement.** These are *level-and-exit skeletons* of Model B without its central order-flow confirmation.
They test whether the interview's exit geometry rescues the level-based entries. They do not test the trader's
Model B.
