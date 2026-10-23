# AREE — FTMO Read-Only Cost Data: Phase 1 Pilot (5–10 sessions)

**Owner Decision D, 2026-10-23.**
- Phase 1 is a **data-quality check and preliminary spread assessment**.
  It is not an execution-cost validation.
- Phase 2 is the 20-week collection (`25`).
- **No orders. Spread is not total cost:** slippage, fill quality and
  rejections stay UNMEASURED.

## 1. What the pilot must establish

| item | how | pass criterion |
|---|---|---|
| Exact symbol names | MT5 Market Watch | record the exact strings (e.g. `US500.cash`, `US100.cash`, `XAUUSD`). Any difference means `ftmo_quotes.WINDOWS` keys are updated **before** analysis, never guessed |
| Server time and UTC conversion | on each pilot day, note the MT5 server clock and a UTC reference (e.g. time.gov) at the same moment, twice a day | the offset is identical within a day and recorded in the offset table. A change across a DST date is recorded with its date |
| DST handling | include, if the calendar allows, the US DST change (first Sunday of November) or the UK change (last Sunday of October) | windows in ET land on the same exchange events before and after the change (e.g. the 09:30 open). `ftmo_quotes quality` output, per session, shows it |
| Bid and ask availability | tick export | share of ticks with both sides known, after carry-forward ≥ 99%. Crossed or zero quotes counted and listed |
| Missing ticks and stale quotes | `ftmo_quotes quality` | per window: ticks, longest gap, seconds without a new tick beyond 60 s. Reported, never filled. Quiet market and feed gap are not distinguishable here; flagged |
| Spread distributions | `ftmo_quotes summarise` | median, p75, p90, p99 and time-weighted mean, in bp of mid, per window |
| Entry and exit windows | fixed in code (`25` §3) | each window has ticks on every pilot session it should be open |
| Commission and contract specification | MT5 Specification window + FTMO account terms | every field in `25` §2.1 recorded or marked `UNKNOWN` (never 0), with a screenshot |

## 2. Procedure (owner)

1. **Choose the sessions by calendar only.** Use 5 to 10 **consecutive**
   US trading sessions, starting on the first Monday after the decision
   to begin. Do not pick days by market conditions. A missed day is
   recorded `MISSED`, not replaced.
2. **Day 1: the specification ledger** for all three symbols, with
   screenshots, plus the first server-time vs UTC readings.
3. **Each day:**
   - two server-time vs UTC readings: around 09:00 ET and around 16:30 ET;
   - after 17:00 ET, export that day's ticks for each symbol
     (Symbols → Ticks → date range → Export);
   - save the files unmodified under `docs/evidence/aree/ftmo_raw/pilot/`.
4. **After the last session:** send AREE the file list with sha256
   values, the offset table and the specification ledger.

## 3. What AREE does with it (declared now)

```
python3 ftmo_quotes.py quality   <export> <SYMBOL> <offsets>   # data quality
python3 ftmo_quotes.py summarise <export> <SYMBOL> <offsets>   # spreads
```

- **One report per symbol**, separating MEASURED (quotes), PUBLISHED
  (commission, swap) and UNMEASURED (slippage).
- **The pilot verdict is a data-quality verdict only:**
  - **PASS:** phase 2 proceeds unchanged.
  - **FIX:** something needs correcting first, e.g. symbol names,
    offsets or windows.
  - **INSUFFICIENT:** the quote feed cannot support the measurement.
- **Spread figures are labelled preliminary** (n = 5–10 sessions, one
  season). They are not used to terminate C5 or to set C3's threshold.
  Those wait for phase 2.

## 4. Not done

- No order.
- No inference of fill quality.
- No historical CFD cost from futures or ETFs.
- No XAUUSD statistics inside the 15:30–16:30 London fix window
  (PEI-Q1, C11), in any DST regime.
