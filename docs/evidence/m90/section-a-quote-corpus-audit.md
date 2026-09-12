# SECTION A — QUOTE CORPUS AUDIT

## XAU/USD — measured

| | |
|---|---|
| usable ticks | **9,554,056** |
| span | 2026-05-19 00:00:00.059874Z → 2026-08-07 02:34:07.839552Z (2.6 months) |
| missing bid | **0 (0.0000%)** |
| missing ask | **0 (0.0000%)** |
| negative spreads | **0 (0.0000%)** |
| ticks inside the declared weekend closure | **0 (0.000%)** |
| timestamp resolution | microsecond, tz-aware UTC |

Two of these are data-integrity checks rather than statistics. **Zero negative
spreads** across 9.55 million ticks says bid and ask are not transposed
anywhere. **Zero ticks inside `is_weekend_closure`** — the production
Friday 22:00 → Sunday 22:00 UTC window — says the vendor's tape agrees with
DOC-07's session model, which had never been verified against quote data.

**Session coverage** (via the production `intelligence.sessions.classify_session`,
so these partitions are directly comparable with M83's):

| session | ticks | share |
|---|---|---|
| asia | 3,357,557 | 35.1% |
| new_york | 2,116,672 | 22.2% |
| london | 2,026,854 | 21.2% |
| london_ny_overlap | 1,833,390 | 19.2% |
| none | 219,583 | 2.3% |

## EUR/USD — sampling design

890,901,860 ticks over 17 years cannot be exported whole: the vendor caps a
job at 2.5 m rows and 5 jobs/hour. Sampling is therefore required, and the
design is fixed in advance to avoid a confound:

**One export per year, the same calendar window every year (June 1–8).** Holding
the seasonal position constant means a year-over-year difference cannot be a
June-versus-November artifact. A schema probe at 2010 returned 386,354 ticks
with `ask` non-null in **100.00%**, confirming the column is populated deep in
the history rather than only recently.

> **Status at the time of writing: the 17-year pull is still running** (paced
> against the 5-exports/hour cap). Sections B and D report XAU/USD in full and
> EUR/USD across the years retrieved so far. The multi-year EUR/USD result is
> the one this milestone most wants, and it is the one still accruing.

## Schema difference worth restating

| dataset | columns | meaning |
|---|---|---|
| commodity (XAU) | `ts, symbol, price, volume, ask` | `price` **is** the bid; `volume` is a **tick count** |
| fx (EUR/USD) | `ts, symbol, bid, ask` | explicit bid and ask; **no volume column at all** |

The loader normalises both to `(ts, bid, ask)`. Any feature requiring traded
volume is inapplicable to FX and is declared so rather than silently substituted.
