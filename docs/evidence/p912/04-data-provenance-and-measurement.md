# P912 Phase 3 — Data Provenance and Measurement Protocol

## Status: BLOCKED / AWAITING USER OBSERVATIONS

**No FTMO account was created and no order was submitted. No quote or
fill was observed.** This environment is a cloud container: it has no
trading terminal, and it cannot sign up for an account in the user's
name.

`03-demo-execution-ledger.csv` therefore contains the **header only**. A
test fails if a row appears without being recorded.

## What the user does (frozen in `01-preregistration.md`, section C)

**Setup (once):**
1. Start the FTMO 14-day Free Trial.
   - Platform: MT5. Account currency: USD.
   - Confirm that `US500.cash` and `US100.cash` exist in Market Watch.
     Record the contract size, the tick size and value, the volume step,
     and the server time offset. Screenshot the symbol specification.
2. Export M1 history for both symbols:
   - In MT5: View → Symbols → Bars → M1 → Export.
   - Save the files unmodified to `docs/evidence/p912/raw/`.
   - Record each file's sha256 in `08`.

**Each NYSE full trading day** (no holiday, no 13:00 close),
consecutively, until 20 sessions per instrument are recorded:

| ET time | action | ledger fields |
|---|---|---|
| 09:35:00 | Run `python3 apps/core/scripts/research/p912/ledger.py signal <M1 export> <date>`. It gives the direction (09:34 close vs 09:30 open), D20 and the stop distance. If the export lacks today's bars, read the 09:30 open and the 09:34 close from the chart and compute D20 from the last export | `signal_*`, `direction`, `d20_points`, `stop_points` |
| 09:35:00 | Record the Market Watch bid and ask, then submit a **market** order. Lots = 500 ÷ stop points, rounded down to the volume step | `entry_*`, `requested_lots`, `filled_lots` |
| straight after the fill | Place a stop at 0.5 × D20 from the fill | `stop_level` |
| 15:55:00 (if not stopped) | Record bid and ask, then close at market | `exit_kind=time`, `exit_*` |
| if stopped | Record the stop level, the fill, and the journal line | `exit_kind=stop`, `exit_*` |
| after the session | Export the statement (fills, commission, swap) to `raw/` and record its sha256 | `commission_ccy`, `swap_ccy`, `source_files`, `source_sha256` |

**Status values:**
- `RECORDED`: the full procedure was followed.
- `NO_SIGNAL`: the 09:34 close equals the 09:30 open.
- `MISSED`, with `missed_reason`: the user could not attend. Never
  replaced by a different day.

**Never:**
- a discretionary trade;
- choosing days by market conditions;
- writing 0 for an unobserved field (write `UNKNOWN`);
- editing a raw export.

## What cannot be observed in the free trial, and its effect

| field | observable? | effect if UNKNOWN |
|---|---|---|
| bid and ask at the submission instant | approximate: the Market Watch value just before clicking, with a screenshot time | Slippage is measured against the visible quote. A sub-second quote change appears as slippage |
| the server's actual fill logic and liquidity | no | A demo fill may be better than a live fill. **Demo costs are a lower bound on live costs** |
| commission | yes (statement) | — |
| spread at bar level in the M1 export | the MT5 `SPREAD` column exists, but its definition (bar-open or minimum spread) is not documented here | Secondary only; never used for the decision |
| D20 for the stop | needs 20 prior complete sessions in the export | If missing, record `STOP_UNKNOWN`. Entry and exit costs still count; stop slippage does not |

## How the observations are processed

- `python3 apps/core/scripts/research/p912/ledger.py analyse` writes
  `cost_results.json`. It contains the per-row cost breakdown from
  `costs.breakdown`, the pooled and per-instrument statistics, the 90%
  bootstrap CI and the decision under rule 01-C.
- Raw files (`raw/`) and derived files (`cost_results.json`) are kept
  separate.
