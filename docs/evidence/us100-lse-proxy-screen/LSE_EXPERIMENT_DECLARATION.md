# LSE experiment declaration (pre-registration)

- **Written:** 2026-10-13. Written **before** any bulk LSE data was downloaded and **before any strategy result was computed** on LSE data.
- **What had been seen when this was written:**
  - catalogue metadata;
  - one-day 1-minute candle samples;
  - hourly coverage counts;
  - daily closes;
  - two 1-hour tick samples, used for the schema.
  
  None of these involved any signal, trade or P&L.
- **The frozen strategy is not changed.** `docs/evidence/us100-cfd-proxy-screen/PROXY_RESEARCH_PROTOCOL.md` v1.0, sha256 `aeb216a9…6f09`, defines P0–P5, the arming/H1/disarm logic, `k`, `s`, `r`, `n`, `M`, the cooldown, the daily loss stop, the session times, the week-local `V`, the four cost levels and the §7 verdict rules. All of them are used exactly as written.
- **What this file declares:** only what the change of data source forces, namely data identity, clock check, execution model where ticks are absent, and periods. These two experiments are **separate from the FTMO screen** and from each other. Their results are never pooled.

## What the metadata showed (the reason for the cut dates below)

`NAS100/USD` is **not one series**:

| Period | Hours with data | Volume | Spread in tick sample | Reading |
|---|---|---|---|---|
| 2016 → about 2025-09 | NYSE cash hours only (09:30–16:00 ET) | 0 | **constant 0.10** (2023-03-01 sample) | the **cash index**, with a **synthetic ask**. **Not a tradeable quote.** |
| about 2025-10 → 2025-11 | 12–18 h | low | not sampled | transition |
| about 2025-12 → today | 23 h | tick counts (about 240 per minute at most) | **varies, 0.8–3.3** (2026-10-08 sample) | a CFD-style quote with observed bid/ask |

`NQ.F` has 1-minute OHLCV with contract-scale volume (a tenfold jump at 09:30 ET), and daily bars from 2016-05-29. It is a continuous ticker with an undocumented roll. Its basis to the cash index stays within about 0–1%, which suggests it is unadjusted.

## E-LSE-1: `NAS100/USD` ticks, observed bid/ask (the closest analogue of the FTMO test)

1. **Data:** `/export` tick Parquet (`ts` UTC, `price` = bid, `ask`), 2025-12-29 → 2026-10-01, in three export jobs. Each job's row count and sha256 replace the FTMO 10,229,203-row and manifest check.
2. **Sessions tested:** 2026-01-02 → 2026-09-30. The late-December days exist only to give the first January week its week-local `V`.
3. **Integrity:**
   - **Unchanged, hard stops:** protocol §2.2 to §2.5 (ordering, invalid quotes, ask < bid, exact duplicates).
   - **Reported:** §2.6 gaps, with no expected count.
   - **Session-quality rule:** a session whose RTH quoted spread takes **2 or fewer distinct values** is treated as synthetic and excluded.
4. **Clock check:** §2.7 cannot be used, because the feed's tick rate is capped. It is replaced by two checks:
   - **(a)** the §2.7 rule applied to `NQ.F` 1-minute **volume**;
   - **(b)** the cross-correlation of 1-minute RTH close-to-close returns, `NAS100/USD` bid vs `NQ.F`, at lags −3 to +3 minutes. It must peak at lag 0 in every calendar month.
   
   Either failing **stops E-LSE-1**.
5. **Execution and costs:** exactly protocol §3 and §5. The tick-sequenced bid/ask code is `backtest_us100_proxy.py`, reused unchanged. Spreads are **observed**, but they are this vendor's, not FTMO's.
6. **Periods:**
   - early = 2026-01 → 2026-05;
   - late / holdout = 2026-06 → 2026-09.
   
   No configuration is selected, so the holdout is a stability check. There is no validation period: 9 months is too short for three.
7. **Verdict:** §7 on all E-LSE-1 sessions, using P0. Then the downgrade-only tests in `ROBUSTNESS_REPORT.md`.

## E-LSE-2: `NQ.F` 1-minute bars, assumed costs (a provisional, bar-based screen)

1. **Data:** `/candles` `NQ.F` `1m`, from the first available bar → 2026-09-30.
   - Prices are rounded to the 0.25 grid, to remove the vendor's float noise.
   - The bars are trade-based. They stand in for the protocol's bid bars, and that is a declared difference.
2. **Integrity:**
   - Ordering and duplicates are hard stops.
   - OHLC consistency (`low ≤ open, close ≤ high`) is a hard stop.
   - Clock: the §2.7 rule on volume, as a hard stop.
   - **Roll-artifact rule:** a session is excluded if any consecutive RTH bar pair has \|open − previous close\| > 0.3% of price. The count is reported.
3. **Eligibility:** as in the protocol. The NYSE holiday and early-close list is extended back to 2016 from the published NYSE calendars.
4. **Execution** (bar-based, conservative, from MNQ protocol §4.5; there are no ticks):
   - entry at the next bar's open;
   - if a bar touches the stop and the target, **the stop is taken first**;
   - the stop fills at the stop, or at the bar open if the bar opens beyond it;
   - the target needs a **1-tick (0.25) trade-through** and fills at the target;
   - the time exit is at the open of the 15:55 bar;
   - every ambiguous bar is counted.
5. **Costs (all ASSUMED, never presented as observed):**
   - the assumed spread is 0.25 pt (1 tick);
   - each market fill (entry, stop, time exit) is half a spread worse than the bar price;
   - the target limit pays nothing.
   
   | Level | Points per market fill |
   |---|---|
   | base | 0.125 |
   | W25 | 0.1875 |
   | W50 | 0.25 |
   | W25+slip | 0.4375 |
   | **MNQ-retail** (extra sensitivity) | base + 0.25 slippage per market fill + 0.5 pt commission per side (MNQ $1.00 per side ÷ $2 per point) |
6. **Periods:**
   - discovery = first bar → 2021-12-31;
   - validation = 2022-01-01 → 2023-12-31;
   - holdout = 2024-01-01 → 2026-09-30.
   
   Every period is reported for all six configurations, and none is selected.
7. **Verdict:** §7 on the full sample, using P0, labelled **PROVISIONAL**, because criteria 1 and 4 rest on assumed costs. Then the downgrade-only tests.

## Common rules

- P&L is in index points for 1 unit.
- No result from E-LSE-1, E-LSE-2 or FTMO is evidence about MNQ contract-level futures or prop-firm payouts.
- Raw data stays outside the repository. Only derived trade logs and summaries are saved here.
- After the first result is viewed, any change is logged below as a new, dated experiment.

| Date | Change | Results viewed first? |
|---|---|---|
| 2026-10-13 | `ROBUSTNESS_REPORT.md` test 1 assumed an L1 holdout of 2025-07 → latest. The metadata (not results) showed that period is synthetic-spread cash index data, so the E-LSE-1 periods are as above. | no |
| 2026-10-13 | **E-LSE-1 session-quality rule replaced** (amendment A1), before any signal, trade or P&L was computed. The first two tick exports showed the following. **Through 2026-04-27**, the tick table is the cash index at 1 row per second during RTH, with `volume` = 0 on every row. Its `ask` is either price + 0.10 (constant) or price + 7 to 40 points (not a quote). **From 2026-04-28**, `volume` > 0 on every row, with spreads of about 1.4–2.1 quantised to 0.1. The declared "2 or fewer distinct spreads" rule would keep junk-ask days and drop genuine quantised-spread days. **New rule:** a session is excluded as non-quote data if fewer than 99% of its RTH ticks have `volume` > 0, or if its RTH spread is a single constant value. The tested sessions are therefore effectively **2026-04-28 → 2026-09-30**. The early/late split stays calendar-based as declared (2026-01 → 2026-05 vs 2026-06 → 2026-09). | no |
| 2026-10-13 | **E-LSE-1 stops on protocol §2.5.** A pipeline smoke test on the first two exports found **645 exact duplicate rows** (identical `ts` to the microsecond, `price`, `ask` and `volume` = 1), all inside the quote regime (2026-04-28 → 2026-05-11). Every same-timestamp pair is an exact copy. As declared, E-LSE-1 is **stopped**, and that is its reported outcome. **New experiment E-LSE-1b (amendment A2):** identical to E-LSE-1 in every respect, except that exact duplicate rows are removed (keeping one copy) and counted instead of stopping. Exact copies of a quote cannot change any bar, fill or trigger. E-LSE-1b's verdict is labelled **PROVISIONAL (protocol §2.5 hard stop not applied)**. No signal, trade or P&L had been computed on any LSE tick data when this was written. | no |
| 2026-10-13 | **Full-data E-LSE-1 audit run (as declared):** STOPPED on 1,418 exact duplicate rows **and 9 invalid quotes** (§2.3). All 9 are a null `ask` on the single tick at 20:59:05 UTC (16:59:05 ET, the daily close-out), on 9 separate days, outside RTH. **Amendment A3 to E-LSE-1b, before any E-LSE-1b run:** invalid quotes **outside** 09:30–16:00 ET are dropped and counted instead of stopping the run. Any invalid quote **inside** RTH still stops E-LSE-1b. The PROVISIONAL label now names both relaxed hard stops (§2.3 outside RTH, §2.5). | no |
