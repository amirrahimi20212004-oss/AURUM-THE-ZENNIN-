# AREE — FTMO Execution-Cost Measurement Requirements (owner Decision D)

**Programme:** READ-ONLY. No order and no trading permission. Only quotes
and specifications are collected.
**Instruments:** FTMO `US500.cash`, `US100.cash`, `XAUUSD`.

**Rule:** no historical CFD cost is ever inferred from futures or ETF
prices. Until measured, every FTMO cost stays **UNMEASURED** (S03's 1 bp
is labelled ASSUMED).

**What AREE cannot do.** This environment is a cloud container: it has
no MT5 terminal and cannot open an account in the owner's name. **The
owner collects; AREE analyses.** The analysis script is ready:
`ftmo_quotes.py`, tested on synthetic exports.

## 1. What is measured, and what is not

| cost component | read-only measurable? | source |
|---|---|---|
| Quoted spread by time of day | **yes** | MT5 tick export (bid/ask), per instrument |
| Commission per lot or per side | **yes** | FTMO account specification / statement terms (published) |
| Overnight swap long/short, triple-swap weekday | **yes** | MT5 symbol specification |
| Contract size, tick size and value, volume step, min/max lot, stop level | **yes** | MT5 symbol specification (screenshot + transcription) |
| Trading sessions and the daily break | **yes** | MT5 symbol specification |
| Server time zone | **yes**, but it must be **recorded**, never assumed | Compare MT5 server time with UTC at the start and end of collection, and across each DST change |
| Slippage, fill quality, rejections | **no**: needs orders | stays UNMEASURED. **Spread is a lower bound on cost** |

## 2. Collection protocol (owner)

1. **Specification ledger (once, and again after any FTMO change).** For
   each symbol, record:
   - contract size, tick size, tick value, currency, volume step, min
     and max lot;
   - commission (per lot per side, and the account type);
   - swap long and short, the triple-swap day;
   - trading sessions and the daily break;
   - the server time offset.

   Keep a screenshot of each MT5 "Specification" window. Write
   `UNKNOWN` for any value not shown, **never 0**.
2. **Tick exports.** MT5 → View → Symbols → Ticks: select the symbol and
   date range, then **Export**. Save the files unmodified under
   `docs/evidence/aree/ftmo_raw/` and record each sha256.
3. **Coverage, fixed in advance:**
   - **20 consecutive full trading weeks**, chosen by calendar alone and
     never by market conditions;
   - covering at least one week in each DST regime and one US
     DST-mismatch week (March or late October / early November);
   - including any scheduled data releases that fall in them, which are
     not skipped;
   - any week the owner cannot export is recorded as `MISSED`, never
     replaced.
4. **The server offset table.** Record the dates the offset changes, for
   example `2026-10-01:3,2026-11-02:2`. The parser refuses any tick
   without a recorded offset.

## 3. Windows analysed (ET; fixed in code, not chosen from data)

| instrument | windows | why |
|---|---|---|
| US500.cash, US100.cash | 09:30–09:35 (open), 10:00–11:00, 15:00–16:00 (S03), 16:00–16:15, overnight 18:00–09:30 | OPEN_DRIFT entry (P912 09:35) and exit (15:55); the S03 window; the overnight conditions |
| XAUUSD | Asia 19:00–02:00, London 03:00–08:00, US data 08:25–08:45, NY 09:30–10:30, NY 11:30–16:00, pre-break 16:00–16:55 | C3's unmeasured sessions (`18` §3.3) and its 16:55 exit |

**XAUUSD ticks inside 15:30–16:30 London are never summarised**, in any
DST regime. That window is PEI-Q1's (registry C11), and it is tested.

## 4. Outputs (per instrument × window)

| output | definition |
|---|---|
| Tick count | quotes in the window, plus the count of crossed or zero quotes, which are reported and not used |
| Spread distribution | bp of mid: median, p75, p90, p99 (tick-weighted) |
| Time-weighted mean spread | each quote weighted by how long it stood, capped at 60 s |
| Specification ledger | commission and swap converted to bp of notional at the session's mid, with the conversion shown |

**Reporting rules:**
- Results are labelled MEASURED (quotes), PUBLISHED (commission and
  swap), or UNMEASURED (slippage).
- Per-week values are shown, not only pooled values, so regime changes
  are visible.

## 5. How the measurements will be used (declared now)

| consumer | rule |
|---|---|
| **C5 OPEN_DRIFT (P912 frozen gate)** | if the lower 90% bound of the US500/US100 09:35 + 15:55 round-trip **spread** exceeds 3.29 bp, C5 is **terminated**. Otherwise it stays **unresolved**: fills would be needed, outside Decision D |
| **C3 (archived)** | the XAUUSD session spreads fix the cost band used by the feasibility screen. They do not reopen C3 alone (`23` §6) |
| **S03 (closed)** | the FTMO US500.cash 15:00–16:00 spread replaces the 1 bp assumption in the cost record only. The verdict does not change (gross +0.18 bp per event) |
| **Feasibility screen** | `cost_status` becomes MEASURED (spread component) for these instruments and windows |
