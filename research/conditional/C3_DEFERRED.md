# Pilot C3: Academic Session and Event Family (DEFERRED, preserved, not run)

The owner deferred C3 on 2026-11-12. The hypotheses and condition definitions below are preserved unchanged. **No
historical outcome test is run** until an independent dataset and a budget are approved.

## Parent hypotheses
* **AP-H16a:** the 02:00 → 03:00 ET European-open hour. Paper: Boyarchenko, Larsen & Whelan, SR917.
* **AP-H08a:** pre-FOMC 24 hours, 13:45 → 13:45 ET. Paper: Lucca & Moench, SR512.

Rules: `research/academic/pilot/repro.py`, frozen at `474da11`.

## Frozen confirmation tests (4)
The conditions were fixed by the papers, or observed in the academic pilot, before this document.

| Test | Condition |
|---|---|
| 1 | H16a in the high-volatility tercile (causal rv20 percentile) |
| 2 | H16a after a down regular session (09:30 → 16:00 return < 0) |
| 3 | H08a event-minus-other window: high-volatility vs low-volatility FOMC days |
| 4 | H16a in a drawdown ≥ 10% from the 252-session high |

**Comparisons:** H16a unconditional; a random filter of matched frequency (circular shift); no trade.
**Multiplicity:** Holm, m = 4, inside the batch. The family ledger also counts AP-H16a, AP-H16b and AP-H08a.

**Why these are deferred, not exhausted.** All four conditions were viewed on 2017–2021 (`seen_conditions.json`). On
held data they remain usable for **development** analysis. They cannot be **confirmed** there, so their first
inferential test must use data none of them has touched.

## Eligible independent data (needs owner approval)

| Data | Cost (earlier quote) | Notes |
|---|---|---|
| CME NQ 2010–2016, 1-minute | $9.05 | Supports all four tests |
| CME NQ 2010–2016, hourly | $0.739 | Supports tests 1, 2 and 4, and a 13:00 → 13:00 FOMC window. This is the M-R2 discovery set: both families must account for sharing it |
| CME VAL 2022–2023 | about $2.56 | Never used for the academic-pilot families; the programme's VAL budget rule applies |

## Power (from the pilot's published interval)
* The H16a spread is about 17 bp per day.
* With 1-minute 2010–2016 data (about 1,700 sessions, about 570 in a tercile), the smallest detectable effect is about
  2.2 bp at α = 0.0125.
