# SECTION D — STABILITY ANALYSIS

## Has spread behaviour changed through time?

**XAU/USD cannot answer this.** Its tick history begins 2026-04-27; the sample
is 2.6 months in a single year. A year-over-year statement for gold is not
available at any sample size, because the history does not exist.

**Within the window it has, the answer is emphatically yes — and the instability
is episodic rather than gradual:**

| month | median | p90 | p99 |
|---|---|---|---|
| 2026-05 | 0.6100 | 0.6400 | 0.6600 |
| **2026-06** | 0.6600 | **2.8700** | **2.9900** |
| 2026-07 | 0.5800 | 0.6370 | 0.8260 |
| 2026-08 | 0.5420 | 0.7120 | 0.8550 |

The median is stable to within 0.12 across all four months. **The tail is not:
June's p90 is 4.5× May's and 4.5× July's.** A structural break in the *tail*
with no corresponding break in the *centre*.

This is the single most important stability finding, because it means a spread
model fitted on the median would have shown no instability at all while the
actual cost of trading quadrupled for a month.

## EUR/USD — the multi-year picture

Fixed June 1–8 window per year, so season cannot confound the comparison.

| year | n | median | p90 | p95 | p99 |
|---|---|---|---|---|---|
| 2010 | 787,413 | 0.00023 | 0.00026 | 0.00027 | 0.00030 |
| 2011 | 1,232,076 | 0.00026 | 0.00028 | 0.00029 | 0.00031 |
| 2012 | 1,097,820 | 0.00025 | 0.00028 | 0.00029 | 0.00031 |

**Remarkably stable.** Median moves 0.00023 → 0.00026 → 0.00025 across three
years; p99 moves 0.00030 → 0.00031 → 0.00031. There is no structural break in
this window at any percentile.

> **The 17-year pull was still running when this was written.** Three years are
> reported. The remaining fourteen are the substantive deliverable of Section D
> and are still accruing against the vendor's 5-exports/hour cap.

## Stability score

Defining it as **p99 / median** — how far the tail departs from the centre, a
scale-free measure comparable across instruments:

| instrument / period | p99 / median | reading |
|---|---|---|
| EUR/USD 2010 | 1.30 | stable |
| EUR/USD 2011 | 1.19 | stable |
| EUR/USD 2012 | 1.24 | stable |
| XAU/USD 2026-05 | 1.08 | stable |
| **XAU/USD 2026-06** | **4.53** | **broken** |
| XAU/USD 2026-07 | 1.42 | stable |
| XAU/USD 2026-08 | 1.58 | mildly elevated |

## The cross-instrument result

In basis points of price — the only unit in which the two instruments are
comparable:

| instrument | median bp | p90 bp | p95 bp | p99 bp | p99/median |
|---|---|---|---|---|---|
| **XAU/USD** | **1.426** | 2.209 | **6.820** | **7.177** | **5.03** |
| **EUR/USD** | 1.885 | 2.173 | 2.249 | 2.405 | **1.28** |

**Gold is cheaper than EUR/USD at the median and three times worse in the tail.**
1.43 bp against 1.89 bp typically; 6.82 bp against 2.25 bp at p95.

So the bimodality found in Section B is **not a general property of quote data**.
EUR/USD, measured the same way over comparable windows, has essentially no
second mode: its p99 sits 28% above its median, where gold's sits 403% above.

This is a property of the instrument Aurum has spent nine milestones studying,
and it was invisible for all nine because no spread data existed.

## Break periods identified

| period | instrument | nature |
|---|---|---|
| **2026-06** | XAU/USD | tail-only break; p90 rises 4.5×, median unchanged |

No break identified in EUR/USD 2010–2012. The remaining years are pending.
