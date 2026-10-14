# US100.cash CFD proxy: data audit

**Status: NOT RUN.** No US100 tick has been read. Every number below is an expectation, not a measurement.

The raw ticks for run `20261010T132047Z-002007` exist only on the local Mac. On 2026-10-13 this cloud session searched for that run ID in:
- the working tree;
- every branch and the git history;
- the container filesystem.

It was not found in any of them. None of the data was uploaded, copied or pasted.

This file is a placeholder. `backtest_us100_proxy.py` (or `build_us100_1m_bars.py audit`) **overwrites it** with the measured audit when run locally, together with `data_audit.json`.

## What the local audit will check (PROXY_RESEARCH_PROTOCOL.md §2)

| check | expected | if it differs |
|---|---|---|
| per-chunk row counts vs the manifest | equal | **stop** |
| total rows | 10,229,203 | **stop** |
| timestamps non-decreasing, within and across chunks | 0 out of order | **stop** |
| non-finite or non-positive bid/ask | 0 | **stop** |
| ask < bid | 0 | **stop** |
| exact duplicate rows (identical in every field, same timestamp) | 0 | **stop** |
| clock check: tick rate at 09:30–09:34 NY vs the previous 30 min | ratio ≥ 1.3, and above the 08:30 and 10:30 ratios | **stop** (timestamps not trusted as UTC) |
| gaps > 60 s between consecutive ticks | 50 previously recorded | listed and reported; not a stop |
| sample weeks (ISO weeks of NY dates with weekday ticks) | 11 | reported; not a stop |
| bid == ask | counted | reported only |

## How gaps will be handled

- Gaps are kept, never filled.
- A cash-session minute without ticks counts toward the 5-missing-minute session limit.
- A trade open across a gap exits on the first executable quote after it. That quote can be worse than the stop. The trade is flagged.
- Results are reported with and without gap-adjacent trades. Excluding them is verdict criterion 5.
