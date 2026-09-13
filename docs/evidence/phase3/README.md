# Phase 3 — Execution Microstructure Programme

Designed on the premise that any remaining edge must come from execution
behaviour rather than price behaviour.

| # | Document |
|---|---|
| 01 | `01-execution-alpha-map.md` — 15 edge classes, ranked by information gain per research hour |
| 02 | `02-data-sufficiency.md` — what the feeds actually contain, and the dependency graph |
| 03 | `03-eurusd-programme.md` — the 17-year FX programme, sized and power-checked |
| 04 | `04-mbo-decision.md` — the EV expression and why it cannot be completed |
| 05 | `05-institutional-comparison.md` — tagged FACT / INFERENCE / SPECULATION |
| 06 | `06-next-milestone.md` — **the one milestone**, implementation-ready |

## The finding that reorganises everything

**LSE FX ticks are `[ts, symbol, bid, ask]`.** No trades, no sizes, no volume.
FX candles carry no volume field at all. Verified by reading the schemas.

Of the fifteen execution edge classes, the 891-million-tick, 17-year EUR/USD
dataset supports **exactly one** — spread-state dynamics, which is F-10, which
Aurum has already measured.

**This corrects the Phase 2 roadmap**, which recommended that dataset on the
basis of depth, survivorship-freedom and artifact-freedom. All three hold.
Field coverage was not checked, and it is the binding constraint.

## The finding that provides the route out

**Coinbase `/book?level=3` returns full market-by-order data, free and
unauthenticated** — 61,403 individual bid orders with persistent IDs and a
sequence number. The order-lifecycle stream (`full`, `level3`) requires
authentication, which is a **free account**, not a purchase.

| Data | Classes testable |
|---|---|
| LSE FX, 17 years, institutional | **1 of 15** |
| Coinbase, free, unauthenticated | **8 of 15** |
| Coinbase + free API key | **11 of 15** |

## The decision

**Do not buy MBO yet.** Its EV cannot be computed — cost is undisclosed and
expected value depends on traded notional, which is currently near zero. More
importantly, a free substitute answers the prior question: *can Aurum detect
book structure at all, and can its pipeline handle order-level data?*

**Run the free pilot first.** It is dominant for any positive purchase cost.

## The milestone

**M93 · Order Book Information Content Pilot** — BTC-USD, 14 days, two weeks of
engineering, $0 of data. An engineering correctness gate at ≥99.9% book
reconstruction accuracy *before* any predictive question is asked. Probability
of changing the programme's direction: **~0.70**.

Its failure case is the most valuable outcome available: if nothing clears the
null on perfect free order-level data, the order-book thesis closes, the MBO
purchase is refused, and Phase 3's founding premise is falsified.
