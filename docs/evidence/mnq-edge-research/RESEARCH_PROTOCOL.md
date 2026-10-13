# MNQ session fair-price reversion: research protocol

- **Protocol version:** 1.0, **frozen 2026-10-13, before any MNQ/NQ data was obtained or viewed.**
- **Status:** written pre-data. No price of the instrument under test has been seen by the author of these rules.
- **Changes:** any change after data is first loaded must be added as a new, dated experiment in the amendment log (section 11). Nothing in sections 1–10 may be edited in place.

## 1. Hypothesis

**H1 (reversion, primary).** During the New York cash session, MNQ moves a measurable distance away from a session fair-price reference. It then shows an objective short-term structure break back toward that reference. A trade entered in the reversion direction at that point, with a fixed stop and a fixed target, has positive expectancy **after** MNQ commissions and conservative slippage.

**H2 (continuation, secondary and separate).** After the same displacement, a pullback toward fair price followed by a structure break *away* from fair price has positive net expectancy. H2 is a separate experiment family. It cannot rescue H1, and H1 cannot rescue H2.

**H3 (frequency).** Allowing more trades per session raises net expectancy per day, rather than only adding correlated drawdown. It is tested by comparing frequency families under identical costs.

**Null for all three.** Net expectancy is at most zero. The source videos are hypothesis inputs only. No claimed result, win rate, payout or "1.5R" figure from them is used as evidence or as a default.

## 2. Instrument and data (see `DATA_NEEDED.md`)

- **Execution instrument:** CME Micro E-mini Nasdaq-100 (**MNQ**). Multiplier $2 per index point, tick 0.25 points = $0.50.
- **Equivalent instrument:** E-mini Nasdaq-100 (**NQ**), $20 per point, tick 0.25 = $5.00. NQ prices may be used only where MNQ is unavailable, which means before its May 2019 launch. Prices are in index points, so signals are identical; P&L is converted at **$2 per point**, and costs always use MNQ assumptions.
- **Data:** CME Globex 1-minute OHLCV bars for the individual contracts, with a documented roll (section 2.1). No CFD, synthetic, reconstructed or quote-only data.
- **Timestamps:** stored in UTC, converted to `America/New_York` with the IANA tz database (DST-aware). Every session time below is New York wall-clock time.

### 2.1 Contract and roll handling

- Quarterly contracts H, M, U and Z.
- **Roll rule (fixed):** trade the front contract until the session that is **8 calendar days before its last trading day**, then switch to the next contract. If the last trading day is not in the data, use the third Friday of the contract month.
- Roll dates are written to `DATA_AUDIT.md`.
- **No back-adjustment for P&L.** All prices and P&L use the unadjusted prices of the contract actually traded that day. Positions never span sessions, so no position crosses a roll.
- **Sensitivity:** the roll rule is re-run with a volume-based roll that uses the previous session's RTH volume (no look-ahead), reported only as a sensitivity.

## 3. Session definitions (America/New_York)

| Item | Definition |
|---|---|
| RTH session | Bars stamped 09:30 through 15:59. A bar is labelled by its start time. |
| Opening range | Bars 09:30–09:44 (15 bars). |
| Entry window | Signals may complete on bars 09:45–15:29. Entry is at the next bar's open, so the last entry is 15:30. |
| Forced flat | Any open position exits at the **open of the 15:55 bar**. |
| Session eligibility | At most 5 of the 390 RTH bars may be missing, the 09:30 bar must exist, and no exchange early close may fall that day. Otherwise the session is excluded, and the exclusion is logged and counted. |
| Days | Exchange trading days only. Holidays come from the data's own absence of RTH bars, cross-checked against CME holiday calendars where available. |

## 4. Signal definitions (frozen)

All distances are in index points. `V` is the session's volatility unit, known before the session opens:

> **V** = mean of (RTH high − RTH low) over the **previous 20 eligible sessions**. Sessions with fewer than 20 prior eligible sessions are not traded.

### 4.1 Fair-price reference `FP` (three alternatives, never mixed)

- **FP-A (baseline): the RTH opening price**, the open of the 09:30 bar.
- **FP-B:** opening-range midpoint, (max high + min low) / 2 over bars 09:30–09:44.
- **FP-C:** RTH-anchored VWAP. It is the cumulative Σ(typical price × volume) / Σ volume from 09:30, with typical price = (H + L + C) / 3, recomputed at each bar close. FP-C requires real exchange volume; if volume is absent, FP-C is not run.

### 4.2 Displacement (state machine, per direction)

- An **up-displacement arms** when a bar **closes** at or above `FP + k·V`. A down-displacement mirrors this, at or below `FP − k·V`.
- While armed up, track the **extreme** `E` = highest high since arming.
- The setup **disarms** without a trade if price closes back at or below `FP` (the reversion happened without a signal) or the entry window ends.

### 4.3 Structure break back toward FP (H1 trigger)

- While armed up, a **short signal** fires on the first bar *t* whose **close is below the lowest low of the previous `n` bars** (bars *t−n* … *t−1*), provided the close is still above `FP`.
- Down-displacement mirrors this: a long signal when the close is above the highest high of the previous `n` bars, and still below `FP`.
- `n` = **5** (fixed; not optimised).

**H2 trigger (continuation).** While armed up, wait for a pullback close at or below `FP + 0.5·k·V`. Then a **long** signal fires on the first close above the highest high of the previous `n` bars, provided the close is at or above `FP + 0.5·k·V`. Down mirrors this.

### 4.4 Orders, stop and target

- **Entry:** market order at the **open of bar t+1**, plus entry slippage (section 6).
- **Stop distance** `S = max(s·V, 8 ticks)`. A short's stop is entry + S; a long's stop is entry − S. Fixed for the life of the trade: no trailing, no break-even moves.
- **Target** = entry ∓ `r·S`.
- **One position at a time.** No adding, averaging down, martingale or scaling.

### 4.5 Exit resolution on 1-minute bars (conservative)

- Starting with the entry bar itself:
  - if a bar's range reaches the stop and the target, **the stop is assumed hit first**;
  - if only the stop is reached, exit at the stop price minus slippage;
  - the target counts as filled only if the bar trades **through** it by at least 1 tick (a limit order at the target is not assumed filled on a touch), and fills at the target price;
  - otherwise the position is held.
- At the 15:55 open, exit at market, minus slippage.
- If higher-resolution data (1-second or trades) later resolves an ambiguous bar, that is a **separate dated experiment**. It never silently replaces the conservative result.

### 4.6 Re-arming and frequency

- After an exit, the same direction can re-arm only after a **cooldown of 5 bars**, and only from a fresh close beyond `FP ± k·V`.
- **Max trades per session** `M`: the session stops trading once `M` trades have been entered.
- **Daily loss stop (risk control, fixed):** no new entries after the session's realised net P&L reaches −`3·S` in dollars for one contract, using that session's `S`.

## 5. Parameters, baseline and the predeclared variant set

**Frozen baseline B0:** `FP-A, k = 0.15, s = 0.08, r = 1.0, n = 5, M = 3, news = NONE`, one MNQ contract, H1.

`r = 1.0` is chosen as the neutral baseline. The video's 1.5R is tested as one variant, not assumed.

**One-at-a-time variants.** Each differs from B0 in exactly one item. There are 14:

| ID | Change from B0 | Purpose |
|---|---|---|
| V01 | FP-B | alternative fair price |
| V02 | FP-C | alternative fair price (needs volume) |
| V03 | k = 0.10 | smaller displacement |
| V04 | k = 0.25 | larger displacement |
| V05 | s = 0.05 | tighter stop |
| V06 | s = 0.12 | wider stop |
| V07 | r = 1.5 | video's claimed ratio, tested not assumed |
| V08 | r = 2.0 | larger reward |
| V09 | M = 1 | low frequency (H3) |
| V10 | M = 10 | high frequency (H3) |
| V11 | news = PROXY (section 7) | news handling |
| V12 | H2 continuation | separate hypothesis |
| V13 | roll = volume-based | data-handling sensitivity |
| V14 | M = 10, cooldown 2 bars | highest frequency (H3) |

**No other parameters are searched.** The total is 15 configurations. Every one is reported in every period, winners and losers alike.

**Selection rule.**
1. On **train**, every configuration is reported; none is selected.
2. On **validation**, at most **one** challenger may be named: the variant with the highest validation net P&L per day, and only if its validation net P&L is positive at base **and** S1 costs.
3. The challenger is written to `selection.json`, with a sha256 of the validation results, **before** the holdout is unlocked.
4. The holdout is computed once, for all 15 configurations, and reported in full. **The pass/fail verdict uses B0 only.** The challenger gets a separate, clearly labelled secondary verdict.

## 6. Costs (MNQ, per contract)

These are explicit assumptions. Before any recommendation they must be replaced with the published rates of the specific account or broker.

| Level | Commission + exchange + NFA, per side | Entry slippage | Stop / time-exit slippage | Target fill |
|---|---|---|---|---|
| **Base** | $1.00 | 1 tick ($0.50) | 1 tick | at the limit, only if traded through by 1 tick |
| **S1 (modestly worse)** | $1.25 | 1 tick | 2 ticks | as base |
| **S2** | $1.50 | 2 ticks | 2 ticks | as base |
| **S3 (stress)** | $1.50 | 2 ticks | 4 ticks | as base |

The FTMO US500/US100 CFD bid/ask research in this repository is **not used** for any MNQ/NQ cost, spread, fill or slippage estimate.

## 7. News handling

No trustworthy historical economic-calendar source is available locally, so no calendar-based filter is claimed.

- **NONE (baseline):** no news filter. Results are labelled *"unfiltered: news impact unknown"*.
- **PROXY (V11):** a fixed **time-of-day** filter, explicitly *not* a calendar. On every day, no entries 09:58–10:05 or 13:58–14:35, and every open trade is exited at the 09:58 or 13:58 open. Labelled *"unknown news filter (time-of-day proxy; no event calendar)"*.

A real calendar filter can be added later only as a new dated experiment, citing its source.

## 8. Chronological periods (no random split)

| Period | Dates (inclusive) | Use |
|---|---|---|
| Warm-up | first 20 eligible sessions | V only, no trades |
| **Train** | 2019-06-01 → 2022-12-31 | describe all configurations; nothing selected |
| **Validation** | 2023-01-01 → 2024-06-30 | at most one challenger selected |
| **Holdout** | 2024-07-01 → latest available, at least 2026-06-30 | evaluated once, after `selection.json` exists |
| Optional early check | 2015-01-01 → 2019-05-31 (NQ, scaled) | extra out-of-sample check; never used for selection |

If the data does not cover these dates, the dates are **not** moved to fit. The shortfall is reported, and the verdict becomes *insufficient data*.

## 9. Evidence threshold and required analyses

**PASS ("credible edge") requires every one of the following, for frozen B0 on the holdout:**

1. Net P&L > 0 at **base** costs.
2. Net P&L > 0 at **S1** costs (modestly worse fills).
3. At least 100 holdout trades and at least 60 holdout sessions with a trade.
4. A stationary block bootstrap (block 5 sessions, 10,000 resamples) of holdout daily net P&L gives P(mean ≤ 0) < 0.10.
5. **Parameter robustness:** B0 re-run with each of `k`, `s` and `r` moved **10% and 25% in the less favourable direction**. That direction is determined on *train*, never on holdout. At least 4 of these 6 runs must keep holdout net P&L > 0 at base costs.

**Other verdicts:**
- **FAIL:** test 1 or 2 fails.
- **INCONCLUSIVE:** 1 and 2 pass but 3, 4 or 5 fails.
- **INSUFFICIENT DATA:** the periods in section 8 cannot be covered.

**Reported for every configuration and period:**
- trades;
- win rate;
- average win and loss;
- net P&L and net P&L per session;
- expectancy per trade in R and in dollars;
- profit factor;
- maximum drawdown, both closed-trade and intraday;
- worst day;
- longest losing streak in trades and in days;
- trade clustering, meaning the share of P&L from the top 5% of days and trades per day;
- the cost-sensitivity curve over base, S1, S2 and S3;
- breakdowns by year, month, weekday, entry hour, volatility regime (V terciles from train) and day type (|close − open| / range terciles from train).

**H3 frequency check.** Compare V09, B0, V10 and V14 at identical costs. Report whether net P&L per session rises with `M`, and whether drawdown and daily-loss clustering rise faster than P&L.

Backtest results are **not** predictions of future returns or prop-firm payouts.

## 10. Prop-firm stage (only after a PASS)

The prop-firm stage starts only if B0, or the challenger as a secondary result, passes section 9.

- The holdout **daily and intraday P&L sequence** is fed to `docs/evidence/prop-firm-payout-feasibility/payout_feasibility_model.py`, **single account** only.
- Evaluation-stage and funded-stage risk profiles may differ only if both were predeclared here **before** the holdout was unlocked. **None are predeclared now.** Both stages therefore use one MNQ contract.
- Copy trading across accounts is out of scope unless a separate correlated joint simulation is built and every relevant firm rule is verified. It is never computed by multiplying single-account results.
- Firm rules must be re-checked on primary sources at that time. Plans with unresolved critical rules stay `UNVERIFIED` and are not ranked.

## 11. Amendment log

| Date | Experiment ID | Change | Reason | Viewed results before the change? |
|---|---|---|---|---|
| — | — | none yet | — | — |
