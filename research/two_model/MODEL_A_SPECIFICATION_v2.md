# Model A — v2 Specification (interview addendum)

Status: **PREREGISTERED / FROZEN 2026-11-08** before any v2 result was computed. Supersedes nothing: v1
(MODEL_A_SPECIFICATION.md) and its results remain valid for the hypotheses they tested.

## 1. What the interview states (S) vs what v2 must infer (I)

| # | Element | Source | v2 rule |
|---|---|---|---|
| 1 | Swing high + swing low define a directional range | S (no timeframe, no pivot rule) | I: last confirmed 15m pivots (k=3) SH2/SL2, as v1 |
| 2 | Consolidation or sweepable high/low **within that range** | S | I: level must satisfy SL2 ≤ level ≤ SH2 at the decision bar (**new vs v1**) |
| 3 | Short: sweepable high **with a QQQ options-related level above it** | S (central) | **NOT IMPLEMENTED — BLOCKED** (§3) |
| 3b | Long setup | not described | **Not traded** (v1 traded both sides symmetrically) |
| 4 | 25-pt fixed stop ≈ $500 | S | 25.00 pts; 1 NQ = $20/pt → $500 gross (+$14.50 modelled costs/slippage per stop) |
| 5 | Stop to break-even after +25 pts | S | as v1 (touch of +25, effective next bar) |
| 6–7 | ~15 more points → +40 pts ≈ $800, +1.6R | S | +40.00 limit target, through-fill (as v1) |
| — | Sweep mechanics, levels, entry order type, session window, trades/day | not stated | I: as v1 (PD/ON/60-min-consolidation highs, close back below within 10 bars, next-bar market entry, 09:35–15:00, flat 15:55, ≤2/session) |

## 2. Hypotheses (family V2, Model A part)

| ID | Rule | Purpose |
|---|---|---|
| AV2-S | Short-only sweep-and-reclaim of a PD/ON/consolidation high inside the 15m swing range | Interview-conforming **price-structure skeleton** (necessary-condition test) |
| AV2-SD | AV2-S and 15m bias DOWN | "directional" read as a down-range for shorts |

Controls: C-rand-samedir (same session, random time, **short**), C-time (same time, short, random session). Using
same-direction controls removes NQ's long-only drift from the comparison. Gates G1–G3 as v1, Holm over the 6 V2
tests (Holm over all 24 also reported). Holdout: not evaluated.

## 3. Why the interview's Model A cannot be tested here

* The options condition is **central**, and its selection rule is **unspecified** ("options-related level": gamma?
  max-OI strike? call wall?). QQQ lists strikes at $1 spacing (~40 NQ pts), so "a strike above the high" is almost
  always true. The condition only carries information through a selection rule, which needs open interest, and no
  accessible dataset has historical OI.
* The only options history on the plan (OPRA trades/Greeks) starts **2025-10**, which is **entirely inside the
  untouched holdout** (2024-01 → 2026-11). Any options-based Model A test would have to open the holdout.
* Therefore AV2-S/SD test only the price-structure skeleton. If the skeleton has no edge, any edge in the interview's
  Model A has to come from the options-level selection alone.

## 4. Sizing (claims 4, 10, 11): tested separately as P2 (PROP_FIRM_LIFECYCLE_RESULTS.md §6)
