# M82 PHASE 1 — SURVIVOR INVENTORY

Every relationship that survived M81, sorted strongest first. `ratio` is
|IC| / size-matched ceiling (2.888/sqrt(n)). `var%` is variance explained.
`f/e` is M77-measured friction (0.25 price units) divided by expected edge.


## Correlation survivors (clean labels)

| # | signal | n | IC | null ceiling | ratio | var% | edge | f/e |
|---|---|---|---|---|---|---|---|---|
| 1 | `distance_from_prev_low (h=12)` | 243,676 | -0.0112 | 0.00585 | **1.92x** | 0.0126% | 0.0550 | **4.5x** |
| 2 | `distance_from_prev_high (h=1)` | 243,676 | -0.0093 | 0.00585 | **1.59x** | 0.0087% | 0.0123 | **20.3x** |
| 3 | `distance_from_prev_high (h=12)` | 243,676 | -0.0091 | 0.00585 | **1.56x** | 0.0083% | 0.0446 | **5.6x** |
| 4 | `distance_from_prev_low (h=1)` | 243,676 | -0.0084 | 0.00585 | **1.43x** | 0.0070% | 0.0111 | **22.6x** |
| 5 | `candle_return (h=12)` | 243,676 | -0.0078 | 0.00585 | **1.33x** | 0.0060% | 0.0380 | **6.6x** |
| 6 | `candle_return (h=1)` | 243,676 | -0.0071 | 0.00585 | **1.21x** | 0.0050% | 0.0093 | **26.8x** |

## Expectancy survivor (different units — a bucket mean, not a correlation)

| signal | n | delta (ATR) | Cohen's d | p | note |
|---|---|---|---|---|---|
| `session=new_york` | 56,411 | +0.0809 | +0.0366 | 2.0e-16 | `session_id` touches no price; never contaminated |

## Audit target list

Five relationships enter M82's attacks: the four correlation survivors above
and the New York session expectancy. Everything else in the programme is
already dead (M80/M81) or is a baseline rather than a signal.
