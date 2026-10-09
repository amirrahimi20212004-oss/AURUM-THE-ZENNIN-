# Phase 3 Part 2 — Data Sufficiency Audit

**Headline, and it revises the Phase 2 roadmap I wrote: the 17-year EUR/USD
dataset supports exactly one of the fifteen edge classes.**

---

## 1. What the feeds actually contain — measured, not assumed

Verified by reading the parquet schemas and probing the endpoints on 2026-09-13.

| Feed | Fields | Trades? | Sizes? | Order IDs? |
|---|---|---|---|---|
| **LSE `fx` tick** (EUR/USD, 891M, 17 y) | `ts, symbol, bid, ask` | **No** | **No** | No |
| **LSE `commodity` / `index` tick** | `ts, symbol, price, volume, ask` | No — `price` is the **bid**; `volume` is **1.0 on every row** | **No** | No |
| **LSE `fx` candles** | `ts, symbol, open, high, low, close` | No | **No volume field at all** | No |
| **LSE `/mbo/*`** | — | — | — | **Plan-gated** |
| **Coinbase REST `/trades`** | `trade_id, price, size, side, time` | **Yes** | **Yes** | No |
| **Coinbase REST `/book?level=2`** | 20 levels × `[price, size, num_orders]` | No | **Yes** | No |
| **Coinbase REST `/book?level=3`** | **61,403 bids + 45,968 asks × `[price, size, order_id]`** | No | **Yes** | **Yes** |
| **Coinbase WS `level2_batch`** | `snapshot` + `l2update.changes` | No | **Yes** | No |
| **Coinbase WS `full` / `level2` / `level3`** | order lifecycle events | Yes | Yes | Yes — **requires authentication** |

**Three findings that decide Part 2:**

**S-1 · LSE FX is a pure quote feed.** 891 million ticks are 891 million *quote
updates*. There is no trade tape, no size, no volume, and no aggressor anywhere
in LSE `fx`. Eleven of the fifteen classes need trades or sizes; none of them
can be tested on this data at any sample size.

**S-2 · Coinbase `level=3` is full market-by-order, free and unauthenticated.**
61,403 individual bid orders, each with a persistent order ID and a sequence
number for reconstruction. This is the same *class* of data as the plan-gated
LSE MBO endpoint.

**S-3 · The Coinbase order-lifecycle *stream* needs authentication, not money.**
`full`, `level2` and `level3` return: *"level2, level3, and full channels now
require authentication."* That is a free Coinbase account with API keys — a
signup, not a purchase. `level2_batch` works unauthenticated today and gives
price-level update events.

---

## 2. Sufficiency by class

| # | Class | LSE now | Coinbase now (unauth) | Coinbase + free key | Needs LSE MBO |
|---|---|---|---|---|---|
| 1 | Queue position | **Insufficient** | Partial — snapshots only | **Sufficient** | for FX/metals |
| 2 | Book imbalance | **Insufficient** | **Sufficient** | Sufficient | for FX/metals |
| 3 | Liquidity withdrawal | **Partial** — quote-rate + spread proxy | **Sufficient** | Sufficient | for depth-true version |
| 4 | Replenishment | **Insufficient** | **Sufficient** (`level2_batch`) | Sufficient | for FX/metals |
| 5 | Absorption | **Insufficient** | **Sufficient** | Sufficient | for FX/metals |
| 6 | Spoof detection | **Insufficient** | Partial — snapshot diffs | **Sufficient** | for FX/metals |
| 7 | Sweep detection | **Insufficient** | **Sufficient** | Sufficient | for FX/metals |
| 8 | Toxic flow | **Insufficient** | **Insufficient** — needs own fills | Insufficient | **No — needs fills** |
| 9 | VPIN | **Insufficient** | **Sufficient** | Sufficient | for FX/metals |
| 10 | Inventory pressure | **Insufficient** | Partial | **Sufficient** | for FX/metals |
| 11 | Trade clustering | **Insufficient** | **Sufficient** | Sufficient | for FX/metals |
| 12 | Hidden liquidity | **Insufficient** | **Sufficient** | Sufficient | for FX/metals |
| 13 | Cross-venue migration | **Insufficient** — LSE aggregates | Partial — one venue | Partial | **No — needs per-venue feeds** |
| 14 | **Spread states (F-10)** | **SUFFICIENT — 17 years** | Sufficient | Sufficient | no |
| 15 | Auction effects | **N/A** — no auction in FX | **N/A** — crypto is continuous | N/A | **No accessible instrument** |

**Counts.** Sufficient on LSE today: **1 of 15**. Sufficient on free Coinbase
today: **8 of 15**. Sufficient with a free Coinbase API key: **11 of 15**.
Requiring something money cannot immediately buy: **3** (toxic flow needs fills,
cross-venue needs per-venue feeds, auctions need an accessible auction market).

## 3. The uncomfortable inversion

**A free crypto venue gives Aurum eight to eleven testable edge classes today.
A 17-year, 891-million-tick institutional FX dataset gives one.**

This is not an argument that crypto is the better market to trade. It is an
argument about where **evidence** can be generated per unit of time and money,
and the gap is roughly an order of magnitude in Coinbase's favour.

It also corrects the Phase 2 roadmap. I recommended the FX dataset on the basis
of depth, survivorship-freedom and artifact-freedom — all of which hold. What I
did not check at the time was **field coverage**. Depth of history is worthless
for a class whose required field is absent at every timestamp.

## 4. Dependency graph

```mermaid
graph LR
  Q["LSE fx quotes<br/>891M · 17y<br/>bid, ask only"] --> C14["14 · Spread states<br/>F-10"]
  Q -.partial.-> C3["3 · Liquidity withdrawal"]

  CT["Coinbase trades<br/>free, unauth<br/>price, size, side"] --> C11["11 · Trade clustering"]
  CT --> C7["7 · Sweep detection"]
  CT --> C9["9 · VPIN"]

  L2["Coinbase level2_batch<br/>free, unauth<br/>price-level events"] --> C4["4 · Replenishment"]
  L2 --> C2["2 · Book imbalance"]
  L2 --> C3

  CT --> C5["5 · Absorption"]
  L2 --> C5
  CT --> C12["12 · Hidden liquidity"]
  L2 --> C12

  L3["Coinbase level3 / full<br/>FREE KEY REQUIRED<br/>order IDs + lifecycle"] --> C1["1 · Queue position"]
  L3 --> C6["6 · Spoof detection"]
  L3 --> C10["10 · Inventory pressure"]

  MBO["LSE MBO<br/>PLAN-GATED<br/>order-level, FX + metals"] --> XA["Everything above,<br/>in a tradeable asset class"]

  FILLS["Own fills<br/>NOT HELD<br/>~290 trades total"] --> C8["8 · Toxic flow"]
  VEN["Per-venue feeds<br/>NOT HELD<br/>LSE aggregates"] --> C13["13 · Cross-venue migration"]
  AUC["Auction messages<br/>NO ACCESSIBLE MARKET"] --> C15["15 · Auction effects"]

  classDef have fill:#DCEAE2,stroke:#2F6B4F,color:#13301F
  classDef key fill:#F0E4CF,stroke:#9A6B24,color:#3A2A10
  classDef gone fill:#F3E1DE,stroke:#8C3A31,color:#3A1714
  class Q,CT,L2 have
  class L3,MBO key
  class FILLS,VEN,AUC gone
```

**Reading the graph:** green sources are held and free today; amber needs a
credential or a purchase; red is not obtainable by spending money alone.

The critical structural point is the **MBO node**. It does not unlock any edge
class that Coinbase does not already unlock. What it unlocks is **the same
classes in a tradeable asset class** — which is a different proposition, and is
the whole of Part 4.

## 5. What can be tested immediately, in order of readiness

| Readiness | Work |
|---|---|
| **Today, no new anything** | Class 14 on 17 years of EUR/USD. Class 3's quote-only half. Classes 7, 9, 11 on the Coinbase tape already captured (3,000-trade fixture exists; recorder built). |
| **Today, after a recorder runs** | Classes 2, 4, 5, 12 — needs `level2_batch` accumulation, which is the M92 depth recorder pointed at the WS instead of REST. |
| **After a free Coinbase API key** | Classes 1, 6, 10 — the order-level classes. |
| **After an LSE MBO purchase** | All of the above **in FX and metals** rather than crypto. |
| **Not purchasable** | Class 8 (needs fills), 13 (needs per-venue), 15 (needs an auction market). |
