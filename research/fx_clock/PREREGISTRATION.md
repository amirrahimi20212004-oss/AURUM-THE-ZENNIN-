# FX-CLOCK-1 — Pre-registration: three clock-and-calendar FX trades

**Written before any strategy return was computed.** Only outcome-blind data checks (duplicates, OHLC sanity,
grid, weekly open/close hours) had been run when this was written. Owner choices (2026-12-08): use the London
Strategic Edge API as the data source (lifting the standing "no LSE data" rule for this study only), and a
pre-registered test rather than an open-ended parameter search.

## 1. Data

* Source: LSE vault REST `/candles`, `timeframe=5m`, symbols `USD/JPY` and `EUR/USD`.
* Span available: 2016-12-08 00:00 → 2026-12-07 23:55 (the endpoint serves the last 10 years only). 745,207 /
  745,155 bars. Timestamps are UTC (weekly open Sun 21:00/22:00, close Fri 20:55/21:55). Bar timestamp = bar open.
* Price side (bid / mid / last) is not documented: **UNVERIFIED**. Costs are therefore added explicitly.
* The original strategy was calibrated on 2012–2020 (per its description). That period is not available here, and
  2017–2020 overlaps the author's training period, so DEV below is **not** independent of the strategy's design.

## 2. Periods

| Period | Span | Use |
|---|---|---|
| DEV | 2016-12-08 → 2021-12-31 | As-written results; variant selection |
| HOLDOUT | 2022-01-01 → 2026-12-07 | One confirmatory test per setup; never used for selection |

## 3. As-written rules (implemented exactly)

| Setup | Instrument | Direction | Entry (local) | Exit (local) | Days | Stop | Weight / daily s.d. (bp) |
|---|---|---|---|---|---|---|---|
| T1 | USDJPY | Long | 09:30 Tokyo | 09:55 Tokyo | Settlement days | 0.5% | 1.0 / 8.28 |
| T2 | USDJPY | Short | 09:55 Tokyo | 10:30 Tokyo | Settlement days | 0.5% | 0.5 / 9.89 |
| T3 | EURUSD | Short | 09:00 London | 13:00 London | Mon–Fri | 1% | 1.0 / 21.98 |

* Tokyo = UTC+9 always; London = Europe/London (BST handled).
* Settlement days: 5, 10, 15, 20, 25, 30 of each month; a Saturday/Sunday date moves to the preceding Friday. Dates
  that do not exist (30 Feb) produce no trade; Japanese holidays are not excluded (as written).
* Entry price = open of the bar stamped exactly at the entry time; that bar must exist, and all 12 bars of the
  preceding hour must exist. Exit price = open of the first bar at or after the exit time, which must occur within
  30 minutes of the exit time, on the same UTC trading run (else the signal is skipped).
* Stop (actual trades only): reference = close of the bar before entry; long stop = ref·(1 − s), short stop =
  ref·(1 + s). Touched if any bar from the entry bar up to the bar before the exit bar has low ≤ stop (long) / high ≥
  stop (short); exit at the stop price. Paper ledger ignores stops (as written).
* Sizing: position % equity = weight·SIZE·10 / sd_bp, SIZE = 629·2.26; aggregate open exposure ≤ 1000·2.26 % of
  equity (orders reduced to fit). Compounding equity, no overnight holding.
* Filter: per setup, sum of the paper (no-stop, net) returns of the last 140 (T1, T2) / 500 (T3) **completed**
  signals before the current one. Trade iff the sum > 0, or fewer than that many signals exist yet (warm-up; the
  ledger starts with the data in Dec 2016).

## 4. Costs (round trip, applied to every trade and paper signal)

| Model | USDJPY | EURUSD | Use |
|---|---|---|---|
| **C0 as coded** | spread 0.001 JPY + $3.50/lot/side | spread 0.00001 + $3.50/lot/side | Replication of the author's assumptions |
| **C1 realistic (primary)** | spread 0.006 JPY + slippage 0.002 JPY + $3.50/lot/side | spread 0.00006 + slippage 0.00002 + $3.50/lot/side | All inference and selection |

Commission in bp of notional: USDJPY 7/100,000 USD = 0.70 bp; EURUSD 7/(100,000·price) USD.

## 5. Primary analysis (per setup, no filter, no stop, C1)

Statistic: net return per signal in bp. Report mean, s.d., n, t = mean/(s.d./√n), one-sided p for mean > 0
(signals are on distinct days and treated as independent). Reported for DEV, HOLDOUT and FULL.

## 6. Variant family (declared now; selected on DEV only)

| Setup | Variants |
|---|---|
| T1 | a: as written; b: entry 09:00; c: entry 08:55 (full hour to the fix); d: as written + month-end rule |
| T2 | a: as written; b: exit 11:00; c: entry 10:00 → 10:30 (after the fix); d: as written + month-end rule |
| T3 | a: as written 09–13; b: 08–12 London; c: 08–13 London |

Month-end rule: the 30th is replaced by the **last weekday of the month** (so February and 31-day months use the
actual last business day), other dates as written.

**Selection:** per setup, the variant with the highest DEV t-statistic (C1) among variants with positive DEV mean.
If none is positive, the setup has no candidate and is not tested.

**Confirmatory test:** the selected variant only, once, on HOLDOUT: one-sided t-test of mean net return > 0 at
α = 0.05/3 = 0.0167 (Bonferroni over the three setups). All other variants' HOLDOUT numbers are reported as
secondary and are never used to choose.

## 7. Secondary reporting (descriptive, no decisions)

* The full as-written strategy (filter, stops, sizing) under C0 and C1: final equity multiple, CAGR, max drawdown,
  number of trades, per year; DEV and HOLDOUT.
* Calendar control: T1/T2 windows on non-settlement weekdays (is the effect calendar-specific?).
* Settlement-day effect: T1 mean on settlement days minus non-settlement days, with Welch t.

## 8. Decision rule

A setup is called **supported** only if its selected variant passes §6 on HOLDOUT. Otherwise: **no evidence of a
tradeable edge** for that setup. No further variants are tried after the HOLDOUT is opened; any new idea needs a new
pre-registration and data not used here. Nothing in this study authorises live trading.
