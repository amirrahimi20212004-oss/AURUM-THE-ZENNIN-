# P911 Phase 2 — Data and Capability Audit

**Machine-readable:** `01-data-capability-audit.json`, `data_audit.json`,
`clock_audit.json`, `clock_signatures.json`, `hd_manifest.json`.

**Scripts:** `apps/core/scripts/research/p911/`:
- `hd_fetch.py` and `fetch.py` fetch the data;
- `tape.py` builds the sessions;
- `run.py audit` and `run.py clock` run the audits;
- `clock_signatures.py` measures the clock signatures.

**No strategy return was computed in this phase.**

## 1. What Aurum has, and what this session can reach

| dataset | used by | P911 access | why |
|---|---|---|---|
| **LSE Vault** (tick, 1 s, 1 min and 5 min) | P804–P834, P903–P904 | **no** | no API key in this container; earlier tapes were cached in a lost scratchpad; the API returns 401 |
| **HistData.com M1** | **P911 primary** | **yes** | 60 zips, 2015-01 to 2026-09, none missing |
| **Dukascopy M1 bid and ask** | P911: spread sample and clock check | **partial** | the feed throttled this environment (HTTP 503 and closed tunnels) after about 1,250 files (2015-01 to 07 and 2016-02) |
| FTMO symbol table | P910 | yes | index CFD commission is 0; swaps don't apply to flat-by-close trades |

Because the LSE tapes are unavailable, **no inherited result can be
re-run.** P911 tests only new, preregistered rules on a newly documented
feed.

## 2. The primary feed: HistData M1

**What it contains.**
- One-minute OHLC of **bid** quotes; the volume column is always 0.
- SPXUSD (US500), NSXUSD (US100) and GRXEUR (GER40).
- HistData does not name its upstream source and states no licence. The
  raw files are kept out of the repository; their sha256 hashes are in
  `hd_manifest.json`.

**What it cannot support.**
- **Spreads, fills and slippage are not observed.** Every cost is a
  labelled scenario (see `06`).
- It is a CFD-style quote stream. It is **not** CME futures and **not**
  FTMO's own quotes.
- It has no order book, trade signs or participant identity. No claim
  about institutions, stop hunting or dealer positioning can be tested.

## 3. A clock defect found and corrected before any return

**HistData documents its timestamps as "Eastern Standard Time (EST)
WITHOUT Day Light Savings".** For these files that is wrong.

**Test 1: cross-correlation against Dukascopy, which is UTC-stamped.**
These are one-minute changes in 2015, over 25 days per window:

| clock assumed | winter | US–EU gap weeks | summer |
|---|---|---|---|
| EST, fixed (documented) | 0.987 at lag 0 | **0.966 at lag −60** | **0.940 at lag −60** |
| America/New_York | 0.987 at lag 0 | 0.963 at lag 0 | 0.951 at lag 0 |

With the documented clock, every summer session would have been read one
hour early. That would put the 09:30 open at 08:30 and score pre-market
bars as the open: exactly the timestamp failure mode the brief warns
about.

**Test 2: clock signatures by year** (`clock_signatures.json`). These
use the CME daily halt for the US indices and the Xetra-open volatility
peak for GER40.

| years | US500/US100 halt (Feb / spring gap / Apr / autumn gap) | GER40 Xetra peak (spring / autumn gap) | clock |
|---|---|---|---|
| 2015–2018 | ~17:00 in all four | 04:00–04:17 | New York wall time |
| 2019–2026 | 16:14 / **15:14** / 16:14 / **15:14** | 03:00–03:20 | UTC−5 switching on **European** DST dates (London − 5 h) |

**The convention changed in December 2018**, a month in which both
readings agree.
- `tape.py` uses the measured convention: New York time before 2019,
  London − 5 h from 2019.
- Under it, the 2015 cross-correlation is 0.95–0.99 at lag 0 in every
  window.
- The 95% session-validity rule had already been rejecting the misread
  March weeks.

This check used holdout-period data only for clock signatures, which are
not returns. No rule, threshold or instrument choice depends on it.

## 4. Coverage (valid sessions / weekdays)

**Validity rule:** the session's first minute is present and at least
95% of its minutes are present. Missing minutes are forward-filled as
flat bars.

| instrument | discovery 2015–19 | validation 2020–22 | holdout 2023-01 to 2026-09 |
|---|---|---|---|
| US500 | 1,000 / 1,304 (77%) | 748 / 783 (96%) | 819 / 978 (84%) |
| US100 | 1,233 / 1,304 (95%) | 749 / 783 (96%) | 815 / 978 (83%) |
| GER40 | 1,253 / 1,304 (96%) | 515 / 783 (66%) | 760 / 978 (78%) |

**Where sessions are lost.**
- **Holidays and half-days:** about 4% a year.
- **Sparse-feed periods**, where only about 55% of minutes carry a bar:
  - US500 in 2017;
  - all three instruments from March to July 2023;
  - GER40 from October 2020 to September 2023.
- These are excluded, not interpolated.
- Because the exclusion depends on the feed and not on prices, it cannot
  select good or bad trading days. It does reduce power.

## 5. Capability matrix

| hypothesis | data needed | available? |
|---|---|---|
| H1 opening-direction drift | 1-min bars from the open, 20-session history | **yes**; spread unobserved |
| H2 extreme-displacement reversion | 1-min bars to 11:00, 20-session history | **yes**; spread unobserved |
| H3 prior-extreme rejection | prior session's high and low, 1-min bars 10:00–13:00 | **yes**; spread unobserved |
| H4 gap fade | exchange close-to-open gap | **weak**: CFD quotes trade about 23 hours, so the "gap" is not an exchange gap |
| H5 Europe → US spillover | aligned GER40 and US500 clocks | yes after the clock fix |
| H6 round numbers | quote and tick data at levels | weak (bid M1 only) |
| any participant or mechanism claim | depth, trade signs, IDs | **no** |

## 6. Infrastructure

- **No event-driven backtester exists.** `make backtest` exits with "not
  implemented yet".
- The research programme has always used per-milestone bar walkers.
- P911 reuses P818's conventions: stop-first on an ambiguous bar,
  gap-through stop fills, and causal ATR-style scales. A test compares
  P911's resolver with `p818/engine.resolve`.
- There was no shared statistics library. P911 adds `stats.py`, with
  clustered SE, block bootstrap, Holm correction and the status rule.
- There were no tests for research scripts before P910. P911 adds
  `apps/core/tests/test_p911_intraday.py`.
