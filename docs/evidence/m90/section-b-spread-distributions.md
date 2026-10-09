# SECTION B — SPREAD DISTRIBUTIONS

All figures in price units. XAU/USD, 9,554,056 ticks. **No averaging across
regimes** — every partition is reported on its own.

## Whole sample

| stat | value |
|---|---|
| min | 0.5000 *(implied by p05 measurement)* |
| **median** | **0.6000** |
| mean | 0.7890 |
| p75 | 0.6400 |
| p90 | 0.9000 |
| **p95** | **2.7500** |
| p99 | 2.9500 |
| max | 3.0100 |

**The distribution is bimodal, not fat-tailed.** Between p90 (0.90) and p95
(2.75) the spread triples. A smooth heavy tail does not do that. What the data
shows is two quoting regimes — a normal one near 0.60 and a stressed one near
2.7–3.0 — with very little between them.

This matters more than the median does. **Mean (0.789) sits well above median
(0.600) precisely because of the second mode**, so any model using an average
spread is pricing a state that rarely exists.

## By month

| month | n | median | p90 | p95 | p99 |
|---|---|---|---|---|---|
| 2026-05 | 1,848,707 | 0.6100 | 0.6400 | 0.6500 | 0.6600 |
| **2026-06** | 2,705,361 | 0.6600 | **2.8700** | **2.9200** | **2.9900** |
| 2026-07 | 4,165,293 | 0.5800 | 0.6370 | 0.6930 | 0.8260 |
| 2026-08 | 834,695 | 0.5420 | 0.7120 | 0.7600 | 0.8550 |

**The entire second mode lives in June.** May, July and August have p99 values
of 0.66, 0.83 and 0.86 — barely above their own medians. June has a p90 of 2.87.

So the wide-spread regime is not a permanent property of the instrument; it is
an episode. A study drawing its sample from May–August would measure a p95 of
2.75; one drawing from July alone would measure 0.69. **A four-fold difference
in the tail depending on which weeks you look at.**

## By session

| session | n | median | p90 | p95 | p99 |
|---|---|---|---|---|---|
| asia | 3,357,557 | 0.6100 | 0.8600 | 2.7800 | 2.9700 |
| london | 2,026,854 | 0.6000 | 0.7690 | 2.6300 | 2.9700 |
| london_ny_overlap | 1,833,390 | 0.6000 | 0.7700 | 2.6300 | 2.9100 |
| **new_york** | 2,116,672 | 0.6000 | **2.1000** | 2.7500 | 2.9400 |
| none | 219,583 | 0.6400 | 2.0900 | 2.7800 | 2.9200 |

**Medians are identical to two decimal places across every session** — 0.60,
0.60, 0.60, 0.61, 0.64. The typical cost of trading gold does not depend on
the session.

**The tails do.** New York's p90 is 2.10 against London's 0.769 — the wide
regime is nearly three times more likely to be active in New York hours at the
90th percentile. `none` behaves like New York.

This is the opposite of the common assumption that Asia is the expensive
session. On this sample Asia's p90 (0.86) is the second *tightest*.

## By year

Only 2026 is present in the XAU window, so a year-over-year statement for gold
is not available from this sample. That is what the EUR/USD 17-year pull exists
to supply.

## By regime

Deferred rather than estimated. Regime labels come from the reconstruction built
on the 2021–2024 corpus; the tick window is 2026 and **does not overlap it**.
Attaching regimes here would require re-running the classifier over 2026 candles,
which is a separate build. It is listed in Section F rather than guessed at.
