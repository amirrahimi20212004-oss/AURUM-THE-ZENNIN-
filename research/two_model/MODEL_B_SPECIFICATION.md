# Model B — Funded-Account Model: Preregistered Specification

Status: **PREREGISTERED / FROZEN** 2026-11-08, before any result was computed.
Shared conventions (instrument, clocks, roll exclusion, costs, controls, splits, gates) are those of
MODEL_A_SPECIFICATION.md §1, §6 (costs), §7, §9, and are not repeated.

## 1. Measurable definitions of each concept

| Concept | Measurable definition used | Data status |
|---|---|---|
| Previous-day RTH volume profile | Volume-at-price of the prior RTH session at 0.25-pt bins. Each 1m bar's volume is spread uniformly over its [low, high] ticks (approximation). POC = max-volume bin (ties → closest to session mid). Value area = 70% of volume, CBOT expansion from POC (two bins per side per step). | TESTABLE (approximation; error vs tick-built profile measured in Phase 8) |
| TPO profile | 30-minute periods of the prior RTH session; each period marks every 0.25-pt bin it traded. TPO POC = most-marked bin; TPO value area = 70% of TPO count by the same expansion. | TESTABLE |
| Options gamma / positioning levels | Requires point-in-time open interest by strike. | **BLOCKED** — no historical OI in any accessible LSE dataset; OPRA trades/Greeks only since 2025-10 |
| Failed auction | Price auctions outside prior-day value (signal-bar extreme beyond VAL for longs / VAH for shorts) and the signal bar **closes back inside** value. | TESTABLE |
| Order-flow imbalance | Requires aggressor side (bid/ask-hit) per trade, or quotes. | **BLOCKED** — free futures tick slice is `time, price, size` only; CME trades/quotes need CME Group Lite |
| Absorption | Executed volume at a price while the displayed resting liquidity there is not depleted. Needs L2/L3 book **and** trades. | **BLOCKED** — CME L3 orders (from 2026-02) need CME Group Lite. Not approximated from candles. |
| Liquidity replenishment | Re-posting of resting size at a level after it is hit, from L3 order events. | **BLOCKED** (same as above) |
| VWAP target | Session VWAP from 09:30, Σ(typical price × volume)/Σvolume over completed 1m bars. | TESTABLE |
| 12.5-point stop | Fixed stop-market at entry ∓ 12.50. 1R = 12.5 points. | TESTABLE |
| Partials / runner | 50% at +1R (through-fill limit); stop → break-even on remainder (next-bar effective); runner target = VWAP if VWAP is ≥1R beyond entry when the partial fills, else +2R; time exit 15:55. "Discretionary" runner management is replaced by this rule; alternative runner = fixed +2R (sensitivity only). | TESTABLE |

## 2. Base price-structure signal (ablation A)

5-minute bars, RTH, signal bars closing 09:45–15:00 ET. **Long:** the bar's low is the lowest low of the last
12 five-minute bars (60 minutes, including itself) **and** it closes in the top 40% of its own range.
Short mirror. Entry at the next 1-minute open after the 5m close. One position at a time; max 3 trades/session.

## 3. Ablations (family FB)

| ID | Rule | Status |
|---|---|---|
| B-A | Price structure only (§2) | TESTABLE |
| B-B | B-A and the signal extreme within 5.0 pts of a prior-day **volume** POC/VAH/VAL | TESTABLE |
| B-Bt | B-A and extreme within 5.0 pts of a prior-day **TPO** POC/VAH/VAL | TESTABLE |
| B-C | B-A + options positioning | **BLOCKED** (no historical OI) |
| B-D | B-A + order-flow absorption | **BLOCKED** (no L2/L3 + trade side) |
| B-E | B-A and failed-auction confirmation (volume VA) | TESTABLE |
| B-F | Combined available: B-B ∧ B-E | **PROVISIONAL** (C and D components missing) |

Sensitivity (DEV only, report-only): proximity tolerance 3 / 8 pts; stop 10 / 15 pts.

Every ablation is compared with C-rand and C-time under identical exits and costs, and B-B/B-E/B-F are also
compared directly with B-A (does the filter add value beyond its own base signal?).
