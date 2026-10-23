# AREE S03 — Final Pre-Run Audit (owner Decision D)

**Date:** 2026-10-23. **S03 was not run.**

| check | value |
|---|---|
| Frozen preregistration sha256 (`14-s03-preregistration.md`) | `95484c136cd3b97cba361fb49b27d8057799d128ddbeb238ff62c474aeec6a9e`, unchanged; verified against `s03_month_end.PREREG_SHA` |
| Script | `s03_final_audit.py`, writing `s03_final_audit.json` |
| What it reads | data properties only: bar presence and volume in the window, prices at **12:00 ET** (to locate rolls) and timestamps |
| What it never reads | any price inside 15:00–15:59 ET, and any window return |

**Verdict: READY FOR OWNER REVIEW.**
- No defect blocks the run.
- Four findings are recorded below. None changes the frozen design.
- Every one can be stated in the results without re-running anything.

## 1. Futures price and volume semantics

| item | finding |
|---|---|
| Price type | ES.F and NQ.F 1m bars are trade-based OHLC. Volume is in contracts: the median RTH volume per minute is 1.7k–2.9k (ES) and 0.3k–1.0k (NQ), consistent with CME trade prints (`s03_provenance.json`). The vendor does not document bid/ask versus trade. **Recorded as vendor-asserted, not independently verified** |
| Zero-volume bars in the 15:00–15:59 window on month-ends | **0** for ES, NQ, SPY and QQQ (2016–2022 futures, 2008–2022 ETFs) |
| Volume | not used by S03 |

## 2. Contract rolls

- **Method:** the daily basis ln(F/ETF) at the 12:00 ET bar close (outside
  the outcome window). A step is flagged if it exceeds max(20 bp, 8 × the
  median absolute daily change).
- **ES.F:** 39 steps. **NQ.F:** 23 steps.
- **Every step is in March, June, September or December**, in the
  roll week, or on the ETF's quarterly ex-dividend Friday:
  - SPY and QQQ go ex on the third Friday, which shows up as a +30 to
    +60 bp basis step;
  - the roll itself is about −20 to −50 bp before 2022, and positive in
    2022 once carry turned.
- **0 of 39 and 0 of 23 steps fall between the noon before and the noon
  after a month-end window.**
- A vendor roll therefore never touches the S03 outcome window.
- The earlier intraday check (`s03_provenance.json`, median 2.2–2.4 bp)
  showed no mid-session switch on a month-end.

## 3. Close-window execution timestamps

| item | finding |
|---|---|
| Bar label | **start minute.** The 1m clock matches the ETF at lag 0 in 280/280 sampled weeks, for both futures. The ETFs' first regular bar is labelled 09:30 (3,777 / 3,777 sessions) and the last 15:59 (3,746; the rest are early closes) |
| Entry | the open of the 15:00 bar: the first trade at or after 15:00:00 ET |
| Exit | the close of the 15:59 bar: the last trade before 16:00:00 ET |
| Futures trade through 16:00 | yes. Bars 16:00–16:14 exist on 1,647 / 1,701 ES sessions, so the 15:59 close is an ordinary traded price, not a halt print |
| CME settlement | ES/NQ daily settlement is determined around 16:00 ET (CME rules; **not verified here**). S03 uses **no settlement price**, only the last trade before 16:00 |
| DST | bars are keyed in America/New_York local time (zoneinfo), so the 15:00 ET window is correct in both DST regimes |
| Early closes (13:00 ET) | month-ends 2008-11-28, 2013-11-29, 2014-11-28 and 2019-11-29 have **0** bars in the window in every instrument. They drop under the frozen outcome-independent coverage rule (≥ 55/60 bars plus both endpoints) |
| Vendor inconsistency (new) | QQQ carries **extended-hours** bars on 811 sessions (before 09:30 and after 16:00); SPY has none. S03 and S01 index bars by minute from 09:30 and keep 09:30–15:59 only, so neither is affected. Recorded for future work |

## 4. Do signal and outcome use tradable prices?

| leg | prices | tradable? |
|---|---|---|
| Signal x(d) | SPY and TLT **daily total-return** closes up to d−1, at 16:00 ET on d−1 | **informational, not traded.** Available about 23 hours before entry. Distributions enter on ex-dates, which are announced beforehand. Causality audit: 0 / 3,577 violations |
| Outcome y(d) | ES.F or NQ.F 1m **trade prints**, 15:00 open → 15:59 close | **yes.** CME futures traded continuously through the window |
| Supporting outcome | SPY/QQQ 1m | ETF trade prints (supporting only) |
| FTMO expression | US500.cash exits on the 15:59 bar (cannot use the auction) | as frozen; FTMO spread **ASSUMED** at 1 bp |

## 5. Historical exposure to the same mechanism

- **P904 (X07) tested the neighbours, not the relation.** It covered:
  - (a) unconditional 15:30–16:00 close windows on all days: A1, the
    leveraged-ETF hypothesis, absent in ES/NQ;
  - (b) H2, month-end liquidity: FAIL;
  - (c) H1, the **same SPY−TLT month-to-date signal** on a **5-session**
    outcome: discovery t 3.95, holdout read diagnostically at t 3.56,
    registered verdict FAIL by construction.

  It did **not** test the S03 relation, the signal-conditioned last-hour
  return. P903's H1 target was the 5-session spread (checked in
  `db00d8c:docs/evidence/p903/00-forced-flow.md` §H1).
- **Design contamination (new finding, recorded as RE-22):**
  - S03's signal was chosen *because* H1 looked promising on seen data.
  - A positive S03 result is therefore "consistent with a mechanism
    already seen in a neighbouring form". It is not an independent
    discovery.
  - The frozen EXPLORATORY ceiling already prevents a stronger claim. The
    results write-up must say this in words.
- **guard2 (ADR-0067)** confirms the declared cells:
  - ES/NQ 2016–2022, SPY/QQQ 2008–2022 intraday, and SPY/TLT daily are
    all SEEN;
  - discovery is allowed with an EXPLORATORY ceiling, matching the
    preregistration.

## 6. Recomputed event counts and power

| instrument | month-ends in span | usable events | dropped (reason) | usable control days | analytic MDE ρ (80%, two-sided 5%) |
|---|---|---|---|---|---|
| **ES.F** (primary) | 80 | **79** | 2019-11-29 (early close) | 1,022 | **0.315** |
| NQ.F | 80 | 77 | 2016-05-31 (18/60 bars, data start), 2019-11-29, 2020-02-28 (missing session) | 1,019 | 0.319 |
| SPY | 179 | 175 | 4 early closes | 2,311 | 0.212 |
| QQQ | 179 | 175 | 4 early closes | 2,311 | 0.212 |

**Power:**
- The preregistration's synthetic power used about 80–82 months: A1
  power 0.34 at ρ 0.15, and an MDE of about 0.31.
- The recomputed count of 79 gives an MDE of ρ 0.315. **The difference
  is immaterial and changes no decision rule.**
- **S03 remains underpowered for its own target** (ρ 0.15). As frozen, a
  NOT SUPPORTED result means "not resolvable at ρ < 0.3", not "absent".

## 7. Placebo interpretation (control days)

- Control days are sessions 5 … n−4. Their month-to-date signal is a
  **partial** drift that correlates with the month-end signal (≈ 0.7 in
  the synthetic design). So they are **not a pure placebo**.
- What they test is **specificity**. A slope present on control days as
  well (B1 not significant, control slope significant) is the signature
  of a **generic stock–bond last-hour reversal**, not of month-end
  rebalancing.
- The frozen rules already map that pattern to "UNRESOLVED" or
  "INCONSISTENT", never "CONSISTENT". Synthetic: P(B CONSISTENT | generic
  reversal, ρ 0.27) = 0.000.
- **A significant control-day slope is itself informative.** It must be
  reported as a generic effect, which was **seen** in neighbouring form
  (X07 A1), and not as month-end evidence.

## 8. Readiness and the exact frozen command

**S03 is ready for owner review. It has not been run.** If the owner
approves, run it once:

```
cd apps/core/scripts/research/aree
AREE_S03_APPROVED=95484c136cd3b97cba361fb49b27d8057799d128ddbeb238ff62c474aeec6a9e ../../../.venv/bin/python s03_month_end.py run
```

**Before reading results:** check `causality_audit.violations == 0`
(re-run inside `run`). Read the dropped-event log against §6 above.
