# Model A — Challenge-Passing Model: Preregistered Specification

Status: **PREREGISTERED / FROZEN** before any strategy result was computed (2026-11-08).
Any later change is a new hypothesis with a new registry ID, never an edit of these.

## 0. Source and honesty notes

* The trader interview transcript referenced by the brief is **not in the repository**. The rules below are
  reconstructed from the brief's bullet summary only (directional swing range; consolidation or sweepable
  high/low; options-related QQQ level; fixed 25-point stop; break-even at +1R; extended winner ≈1.6R;
  prop-firm sizing). Every ambiguity is resolved by an explicit, causal definition; competing readings are
  separate hypotheses (A1–A4), not tuning knobs.
* Instrument: NQ (E-mini Nasdaq-100), via LSE Data 3.0 `futures/NASDAQ100` continuous 1-minute bars, UTC.
  Point value $20 (NQ) / $2 (MNQ). Tick 0.25.
* Bars are labelled by their **open** time; a bar's data is usable only after its close (t+1 min).

## 1. Sessions and clocks

* RTH = 09:30–16:00 America/New_York (DST-aware). Session date = ET calendar date of RTH.
* Overnight (ON) = 18:00 ET previous trading day → 09:29:59 ET.
* Entry window 09:35–15:00 ET. All positions flat at the close of the 15:54 bar (exit 15:55 open).
* Roll exclusion: sessions within ±1 trading day of each CME equity-index roll date (second Thursday of
  Mar/Jun/Sep/Dec) are not traded, and a session whose prior session lies on a different contract (detected
  by the vendor's continuous-series switch) uses no prior-day level. The vendor's actual switch date is
  verified empirically (data-hygiene step, recorded in EXECUTION_VALIDATION.md).

## 2. Directional swing range (bias)

* 15-minute bars over all Globex hours. Swing high at bar i: `high[i] > high[i±1..3]`; swing low mirror.
  A pivot is **confirmed** only once the 3 following bars have closed (no look-ahead).
* Using the two most recent confirmed swing highs (SH1 older, SH2 newer) and lows (SL1, SL2):
  `UP` if SH2 > SH1 and SL2 > SL1; `DOWN` if SH2 < SH1 and SL2 < SL1; else `NONE` (no trade for biased variants).
* Swing range = [SL2, SH2].

## 3. Sweepable levels

* `PD`: prior RTH session high / low.
* `ON`: overnight high / low (fixed at 09:30).
* `CONS` (consolidation): at each 5-minute close, the high/low of the preceding 12 completed 5m bars (60 min),
  valid only if that 60-minute range ≤ 0.35 × median RTH daily range of the prior 20 sessions.

## 4. Triggers (1-minute bars)

* **Sweep-and-reclaim (long):** a bar trades ≥1 tick below level L (`low ≤ L − 0.25`), and within that bar or
  the next 10 bars a bar **closes** above L. Entry: market at the open of the following bar. Short mirror.
* **Breakout (long):** a 1m bar closes ≥1 tick above a valid CONS high. Entry: next bar open. Short mirror.
* Each level may trigger once per session per side. Max 2 trades per session. One position at a time.

## 5. Hypotheses (family FA)

| ID | Trigger | Levels | Bias filter |
|---|---|---|---|
| A1 | sweep-and-reclaim | PD + ON | long only if UP, short only if DOWN |
| A2 | sweep-and-reclaim | CONS | aligned with bias |
| A3 | breakout continuation | CONS | aligned with bias |
| A4 | sweep-and-reclaim | PD + ON | none (tests whether the bias adds value vs A1) |
| A5 | A1 + "QQQ options level" confluence | — | **BLOCKED** (no historical open interest; volume-proxy deferred, §8) |

## 6. Exits and execution (identical for every variant and control)

* Stop: entry ∓ 25.00 points (stop-market). 1R = 25 points.
* Break-even: when a bar's favourable extreme reaches entry ± 25 (+1R), the stop is amended to the entry price,
  **effective from the next bar** (one-bar amendment latency).
* Target: entry ± 40 points (1.6R) limit order; filled only if price trades **through** it by ≥1 tick.
* Time exit: 15:55 ET open, market.
* Intrabar ordering: primary = **pessimistic** (if stop and target are both reachable in one bar, stop first).
  The optimistic bound is reported alongside. Ambiguity resolution with 1-second bars is a Phase 8 follow-up.
* Event probability `P(+1R before −1R)` is measured on the same entries with a symmetric 25/25 bracket,
  pessimistic ordering, no break-even.

### Costs (base case; sensitivity in EXECUTION_VALIDATION.md)

* Commission $4.50 per NQ contract round turn ($1.50 MNQ).
* Market entry: +1 tick adverse. Stop-market exit: 1 tick adverse; +1 further tick if the bar's range ≥3× the
  median of the prior 20 one-minute ranges (volatility spike); gap through stop fills at bar open −1 tick.
* Spread: no bid/ask history on the free plan → the 1-tick entry/exit allowance stands in for half-spread +
  impact. **All cost results are PROVISIONAL.**

## 7. Controls (identical exits/costs)

* `C-rand`: same session, entry time uniform over the entry window, random direction; 200 replications.
* `C-time`: same entry clock time and direction on a random other session of the same split; 200 replications.

## 8. Options-level component (A5) — BLOCKED/DEFERRED

The free plan's `us_options` market is OPRA trades + Greeks since 2025-10 only, with **no open interest**.
Gamma/positioning levels cannot be reconstructed point-in-time. A volume-at-strike proxy (prior-day QQQ option
volume by strike, mapped to NQ via the NQ/QQQ ratio at 09:30) is possible only for 2025-10 → 2026-11 and is
deferred; it would be labelled PROVISIONAL even if run.

## 9. Gates (frozen)

* G1 positive backtest expectancy: DEV mean net R > 0.
* G2 statistically supported: DEV day-block bootstrap 95% CI lower bound > 0 **and** one-sided p < 0.05 vs both
  controls after Holm correction across the whole preregistered family (FA ∪ FB available hypotheses).
* G3 robust out-of-sample: VAL mean net R > 0 with Holm-corrected p < 0.05 vs both controls, and positive mean
  in ≥ 60% of calendar years across DEV+VAL.
* G4 holdout: evaluated **once**, only for G3 survivors: holdout mean > 0, one-sided p < 0.05 vs C-rand.
  If no hypothesis survives G3, the holdout stays unopened.
* Prop-firm lifecycle EV is a separate, later question (PROP_FIRM_LIFECYCLE_RESULTS.md).

Splits: DEV 2017-04-03 → 2021-12-31; VAL 2022-01-01 → 2023-12-31; HOLDOUT 2024-01-01 → 2026-11-06.
Sensitivity (report-only, never selection, DEV only): stop 20 / 30 points.
