# Original Turtle Trading Rules — Pre-registration

Status: FROZEN before any strategy return was computed.
Written: 2026-12-08. Study is research only. Nothing here authorizes live trading.

## 1. Question

Do the original Turtle Trading rules (Richard Dennis / William Eckhardt, 1983, as
documented by Curtis Faith, *The Original Turtle Trading Rules*) produce a positive
risk-adjusted return, net of costs, on a diversified futures portfolio in 2017–2026?

The video the user shared describes a simplified variant (20-bar breakout + 200-SMA
filter + 2×ATR stop). The user chose to test **the original rules only**. No other
variant is tested and no parameter is tuned.

## 2. Data (outcome-blind QA already done)

- Source: London Strategic Edge vault, daily candles (`timeframe=1d`), 2016-12-08 → 2026-12-07.
  The free plan has no earlier history.
- Files and SHA-256: `DATA_SHA256SUMS` (raw files kept outside the repository).
- Weekend-dated bars are merged into the next weekday (first open, max high,
  min low, last close).
- The series are **unadjusted front-month chains** (no contract IDs; `adjusted=1`
  returns the same bytes as `adjusted=0`). Roll handling is in §4.

### 2.1 Universe

PRIMARY universe (25 near-24-hour futures):

| Group (closely correlated) | Markets |
|---|---|
| EQ | SP500.F, NASDAQ100.F, DOW.F, RUSSELL2000.F |
| RATES | US2Y.F, US5Y.F, US10Y.F, US30Y.F |
| PRECIOUS | GOLD.F, SILVER.F, PLATINUM.F, PALLADIUM.F |
| COPPER | COPPER.F |
| ENERGY | CRUDEOIL.F, HEATINGOIL.F, GASOLINE.F, NATGAS.F |
| FX_EUROPE | EURUSD.F, GBPUSD.F, CHFUSD.F |
| FX_COMMOD | AUDUSD.F, NZDUSD.F, CADUSD.F, MXNUSD.F |
| FX_JPY | JPYUSD.F |

Loosely correlated groups: EQ; RATES; METALS = PRECIOUS ∪ COPPER; ENERGY;
FX = all currency futures.

SECONDARY universe (sensitivity only, never decisive): PRIMARY + SOYBEANS.F, CORN.F,
WHEAT.F, LIVECATTLE.F, LEANHOGS.F (group AGS, closely and loosely correlated).
These are limited-session markets whose open-to-close gaps are genuine overnight moves,
so the roll detector in §4 is less reliable on them.

Spot CFDs are excluded (they duplicate futures and several have large gap noise).

## 3. Rules (original Turtle)

All indicators use only data up to the previous close unless stated.

- **True range** TR_t = max(H_t − L_t, |H_t − C_{t−1}|, |L_t − C_{t−1}|) on the adjusted series.
- **N** = 20-day Wilder average of TR: seeded with the simple mean of the first 20 TRs,
  then N_t = (19·N_{t−1} + TR_t)/20. The N used on day t is N_{t−1}.
- **Unit** (in price-units of the series) = 0.01 × Equity_{t−1} / N_{t−1}. Fractional
  units are allowed (no contract multipliers are available).
  Deviation from the original: equity is marked to market daily instead of the
  original yearly notional with 20% cuts per 10% drawdown.
- **System 1 (S1)**: enter long when H_t > highest high of the prior 20 days; short
  when L_t < lowest low of the prior 20 days. Exit long at the prior 10-day low; exit
  short at the prior 10-day high.
  *Skip rule*: an S1 entry is skipped if the last S1 breakout in that market (long or
  short, taken or not) would have been a winning trade. A hypothetical trade is a
  winner unless it is closed by its 2N stop before the 10-day exit. A skipped S1
  breakout is still taken when price reaches the 55-day breakout (failsafe).
- **System 2 (S2)**: entry on the 55-day breakout, exit on the 20-day opposite breakout.
  No skip rule.
- **Fill price**: entry at max(Open_t, level) for longs, min(Open_t, level) for shorts
  (a gap through the level fills at the open). Exits and stops are filled the same
  way, against the position.
- **Pyramiding**: one more unit at every +½N (N at the first entry) beyond the
  previous unit's fill, up to 4 units per market. Adds can trigger on the entry day.
- **Stop**: 2N from the most recent unit's fill. When a unit is added, all units' stops
  move to 2N from the newest fill.
- **Order of events within a day** (conservative): (1) existing position — stop and
  exit checked against the day's range; stop and exit both hit → filled at whichever
  is worse; (2) entries and adds; (3) a position opened or added today is stopped out
  the same day if the day's range also reaches the new stop.
- **Portfolio unit limits** per direction: 4 per market; 6 per closely correlated
  group; 10 per loosely correlated group; 12 in total. Entries that would break a limit
  are reduced or skipped. Markets are processed in the fixed order of §2.1.
- **Separate books**: S1 and S2 each run on their own equity of 1.0. COMBINED is
  the daily average of the two books' returns (50/50), descriptive only.

## 4. Roll handling

Roll detector: a day is a roll day when |Open_t − Close_{t−1}| > 0.25 × ATR20_{t−1}
(ATR20 = simple 20-day mean of TR on the raw series, lagged). On roll days the gap is
removed by additive back-adjustment (all earlier prices shifted by the gap).
Positions held across a roll day pay one extra round trip of cost.
Sensitivity (not decisive): threshold 0.5 ATR; and no adjustment.

## 5. Costs

Cost per side per unit, in units of N at the time of the fill:

- C1 (primary): 0.03 N
- C2 (stress): 0.10 N

## 6. Split

- Warm-up: the first 60 trading days are used for indicators only.
- DEV: first trading day after warm-up → 2021-12-31.
- HOLDOUT: 2022-01-03 → 2026-12-07. Books start flat at equity 1.0 on 2022-01-03;
  indicators and the S1 skip state use all prior data.

DEV results are computed and written to `results_dev.json` before the holdout is run.
The holdout is run once. No rule, parameter, universe or cost change is permitted
after this file is hashed; any bug fix after the holdout is reported as such, with
both results.

## 7. Hypotheses and decision rule

H_S1, H_S2: the system's mean monthly return in the HOLDOUT, PRIMARY universe, C1 costs,
is greater than zero.

- Test: one-sided t-test on calendar-month returns (about 59 months).
  Bonferroni α = 0.05 / 2 = 0.025.
- Gate: a system is tested on the holdout only if its DEV annualized Sharpe (daily
  returns, C1) is > 0. A system that fails the gate is NOT SUPPORTED. The holdout is
  still reported for it, as descriptive.
- **SUPPORTED** requires all of:
  1. holdout p < 0.025;
  2. holdout CAGR > 0 at C2 costs;
  3. DEV Sharpe > 0.
- Otherwise NOT SUPPORTED.

Reported descriptively: CAGR, annualized volatility, Sharpe, maximum drawdown,
number of trades, win rate, per-sector P&L, per-year return, the full-period curve,
and the sensitivity runs (secondary universe, roll thresholds, C2).

## 8. Known limitations (stated in advance)

- Ten years only; one trend regime set. 59 holdout months give low power: a true
  annual Sharpe of 0.5 is detected only about one time in five.
- Daily OHLC bars: intraday order is unknown; the conservative ordering of §3 is used.
- Roll back-adjustment is inferred from price gaps, not from contract data.
- Fractional units, no margin or financing modelling, no interest on cash.

## Amendment A1 (made before any market-data return was computed)

Original text of this file hashed `0b7a9df7f8df69c86d778c9e3b5e7f1565b5db8b9b636078ea36efec1ef627a8`.
The synthetic engine tests showed that §3 step (3) as written ("stopped the same day if
the day's range also reaches the new stop") stops out almost every multi-unit entry,
because a day's low usually comes *before* the breakout. It is replaced by:

- **Same-day path rule.** If the open is nearer the high than the low, the day is
  taken to run Open → High → Low → Close; otherwise Open → Low → High → Close. A long
  filled or added today is stopped today only if a price after its fill on that path
  reaches the stop (the low on an O,H,L,C day; the close on an O,L,H,C day). Shorts are
  mirrored. The same rule applies to the S1 hypothetical trades.

Clarifications (no change of intent):

- A day that breaks both the entry high and the entry low (outside day) triggers no
  entry in that market.
- The S1 hypothetical trade is one unit without pyramiding, with a stop 2N from its fill.
- S1 entry level is the 20-day breakout, or the 55-day breakout when the last
  hypothetical S1 trade was a winner (failsafe).
- Engine: `turtle_bt.py`; tests: `test_turtle.py` (8 synthetic tests, all passing).

## Amendment A2 (made AFTER the DEV run, BEFORE any holdout run) — disclosed

Pre-A2 hashes: PREREGISTRATION.md `be31719a…963f`, turtle_bt.py `8fc0536e…9ede6`.
The as-registered DEV results are kept unchanged in `results_dev_asregistered_A1.json`.

Defect: §3 step (1) said that when the stop and the channel exit are both hit on the
same day the position is "filled at whichever is worse". For a long whose 20-day-low
exit lies above its 2N stop, a falling price must reach the exit first, so a fill at the
lower stop is impossible (found by tracing DOW.F on 2018-02-05: open 19,934, exit
19,637, stop 18,847, filled at 18,847).

Fix: the level nearer the open (reached first) is used; a gap through it fills at the
open. Shorts mirrored. New synthetic test `test_exit_before_stop_when_both_hit`.

Decision-rule safeguard: because A2 was made after seeing DEV, a system is SUPPORTED
only if it meets §7 under **both** the A2 engine and the as-registered engine
(the holdout is run once with each). No other change.
