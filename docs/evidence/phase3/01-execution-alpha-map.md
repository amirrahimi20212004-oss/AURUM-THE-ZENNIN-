# Phase 3 Part 1 — Execution Alpha Map

Fifteen execution-derived edge classes, each with mechanism, data requirement,
expected half-life, capacity, known institutional users and an estimated
probability of producing a **measurable** effect.

**Two definitions, stated first, because the ranking depends on them.**

*P(measurable)* is the probability that the effect **exists and can be detected
with adequate power given the right data** — not the probability that Aurum can
trade it. Those are different numbers and conflating them is how research
programmes justify buying data.

*Expected half-life* is how long the effect survives competition once
discovered. A **structural** half-life means the effect is a property of how
matching engines and market makers work, and does not decay when more people
know about it. A **competitive** half-life means it decays as others trade it.

---

## The classes

### 1 · Queue position

| | |
|---|---|
| **Mechanism** | Under FIFO matching, an order early in the queue at a price level is filled before the level is exhausted, and therefore before adverse selection reaches it. Queue priority is an option on trading at a stale price; its value is the difference between being filled on the good half of the flow and the bad half. |
| **Required data** | MBO with persistent order IDs, plus the venue's matching rules (FIFO vs pro-rata). Aggregated L2 is insufficient — it shows the size at a level, not your position within it. |
| **Half-life** | **Structural.** It is a property of the matching algorithm. |
| **Capacity** | **Low–medium.** Bounded by what can rest at the touch without moving it. |
| **Known users** | Citadel Securities, Jump, HRT, XTX, Jane Street — [INFERENCE] from published market-making literature and the economics of FIFO venues. |
| **P(measurable)** | **0.75** |

Highest-value class in absolute terms, and the least accessible: monetising it
requires colocation and queue-time latency Aurum does not have. Measuring it
requires only the data.

### 2 · Order book imbalance

| | |
|---|---|
| **Mechanism** | Size asymmetry between bid and ask depth reflects net directional pressure; the heavier side predicts the next price move over seconds. |
| **Required data** | L2 depth with sizes. |
| **Half-life** | **Competitive and short.** Published continuously since Cont, Kukanov & Stoikov (2014); it is the first thing anyone tests. |
| **Capacity** | **Very low.** The signal decays within the horizon it takes a slow participant to act. |
| **Known users** | Universal. |
| **P(measurable)** | **0.85** — the effect is robust and easy to find. |

**P(measurable) being high is exactly why this is a poor place to spend effort.**
It will be found, it will be real, and it will be inaccessible at Aurum's
latency. Measuring it confirms the literature and changes nothing.

### 3 · Liquidity withdrawal

| | |
|---|---|
| **Mechanism** | Market makers pull quotes ahead of information they cannot price. Withdrawal precedes volatility and precedes the spread widening that F-10 already measures. |
| **Required data** | L2 depth time series, **or** quote-update rate and spread as a proxy. |
| **Half-life** | **Medium.** Partly structural (risk management is not optional), partly competitive. |
| **Capacity** | **Low–medium.** |
| **Known users** | Market makers defensively; volatility desks as a signal. |
| **P(measurable)** | **0.55** |

**Partly testable without depth.** Withdrawal has a quote-only signature —
spread widening plus a change in quote-update frequency — and F-10 already
establishes the spread half of it on 52 days.

### 4 · Replenishment behaviour

| | |
|---|---|
| **Mechanism** | How fast depth is restored after a trade measures *resilience*, which is the component of liquidity that a static snapshot cannot show. Slow replenishment means the next order pays more. |
| **Required data** | L2 event stream (updates, not snapshots) or MBO. |
| **Half-life** | **Structural.** |
| **Capacity** | **Medium**, because it is an execution-cost signal rather than a directional one and therefore scales with the size being executed. |
| **Known users** | Execution algo desks everywhere; every agency broker's TCA. |
| **P(measurable)** | **0.65** |

### 5 · Absorption

| | |
|---|---|
| **Mechanism** | Large volume trading with little price movement implies a large passive participant on the other side. Whether that predicts continuation or reversal depends on whether the passive side is informed. |
| **Required data** | Trade tape + depth, synchronised. |
| **Half-life** | **Medium.** |
| **Capacity** | **Medium.** |
| **Known users** | Discretionary and prop flow traders; execution algos. |
| **P(measurable)** | **0.40** — the construct is notoriously hard to separate from ordinary volume-volatility scaling, which Aurum has already measured at IC +0.318 (F-06). **Any absorption study must control for F-06 or it will rediscover it.** |

### 6 · Spoofing / fake liquidity detection

| | |
|---|---|
| **Mechanism** | Orders placed without intent to trade inflate displayed depth. Detecting and discounting them corrects every depth-derived signal, including class 2. |
| **Required data** | MBO order lifecycle — placement, modification, cancellation, keyed by order ID. **Cannot be done on aggregated data at all.** |
| **Half-life** | **Medium–long.** |
| **Capacity** | **Low** as a direct signal; high as a correction to other signals. |
| **Known users** | Market makers, exchange surveillance. |
| **P(measurable)** | **0.50** on a regulated venue — spoofing is prosecutable post-Dodd-Frank, so the base rate is suppressed. **Materially higher on crypto venues**, where enforcement is weaker. [INFERENCE] |

### 7 · Sweep detection

| | |
|---|---|
| **Mechanism** | An aggressor clearing several price levels in one action is signalling urgency. Urgency implies information or a forced flow, and implies more to do. |
| **Required data** | Trade tape with level-resolved prints and sub-millisecond timestamps. |
| **Half-life** | **Short–medium.** |
| **Capacity** | **Low.** |
| **Known users** | HFT; also every execution desk, defensively. |
| **P(measurable)** | **0.60** |

### 8 · Toxic flow detection

| | |
|---|---|
| **Mechanism** | Classify counterparties by whether their fills predict subsequent adverse movement. Widen, skew, or refuse against the toxic subset. This is the single largest determinant of whether liquidity provision is profitable. |
| **Required data** | **Own fills with counterparty or venue labels**, or a labelled trade tape. |
| **Half-life** | **Structural.** |
| **Capacity** | Not a directional edge — it is a **cost reduction for a provider**, and scales with provided volume. |
| **Known users** | Every market maker. This is the core of the business. |
| **P(measurable)** | **0.75 given fills; ~0 without them.** |

**This is the highest-value class Aurum cannot currently approach**, because it
requires being a counterparty. M95 in the Phase 2 roadmap was a bounded proxy
for it.

### 9 · VPIN-style flow toxicity

| | |
|---|---|
| **Mechanism** | Volume-synchronised probability of informed trading: bucket by volume rather than time, classify buy/sell, and read the imbalance as a toxicity proxy. |
| **Required data** | Volume + trade classification. |
| **Half-life** | n/a |
| **Capacity** | n/a — a risk metric, not a position. |
| **Known users** | More cited in academia than deployed. [INFERENCE] |
| **P(measurable)** | **0.25.** |

**Stated plainly: VPIN has a poor replication record.** The original flash-crash
claim was contested directly (Andersen & Bondarenko, 2014), with the critique
that VPIN's apparent predictive power derives from volume-volatility mechanics
rather than from informed trading. Given Aurum has *already measured* that
volume–volatility relationship at IC +0.318, **a VPIN study here is at high risk
of rediscovering F-06 under a different name.** Ranked low deliberately.

### 10 · Market maker inventory pressure

| | |
|---|---|
| **Mechanism** | A maker holding unwanted inventory skews quotes to offload it. The skew is observable and mean-reverts as inventory clears. |
| **Required data** | MBO to infer individual maker behaviour, or own fills. |
| **Half-life** | **Structural.** |
| **Capacity** | **Low–medium.** |
| **Known users** | All market makers, on themselves and on each other. |
| **P(measurable)** | **0.50** |

### 11 · Trade clustering

| | |
|---|---|
| **Mechanism** | Trade arrivals are self-exciting — a trade raises the probability of the next one. Hawkes-process structure in order arrival is among the best-replicated facts in market microstructure. Clustering predicts short-horizon volatility and liquidity demand. |
| **Required data** | **Trade tape timestamps only.** No sizes, no depth, no book. |
| **Half-life** | **Structural.** |
| **Capacity** | Not directional; it is an **execution-timing and cost** input. |
| **Known users** | Execution desks; the academic foundation is extensive. |
| **P(measurable)** | **0.80** |

**The cheapest well-founded class on this list.** It needs only timestamps, and
the Coinbase tape supplies them free.

### 12 · Hidden liquidity inference

| | |
|---|---|
| **Mechanism** | Iceberg and hidden orders mean displayed depth understates true depth. A trade larger than the displayed size at a level reveals hidden interest, and hidden interest tends to persist. |
| **Required data** | Trades + displayed depth, synchronised well enough to compare print size against shown size. |
| **Half-life** | **Long.** |
| **Capacity** | **Medium.** |
| **Known users** | Execution algos, market makers. |
| **P(measurable)** | **0.60** |

### 13 · Cross-venue liquidity migration

| | |
|---|---|
| **Mechanism** | When liquidity thins on one venue and thickens on another, the venue losing it often leads. Fragmentation creates a measurable lead-lag. |
| **Required data** | **Two or more venues, synchronised**, for the same instrument. |
| **Half-life** | **Medium.** |
| **Capacity** | **Medium.** |
| **Known users** | XTX Markets and anyone operating a smart order router. |
| **P(measurable)** | **0.50** |

**Aurum's structural problem here:** LSE delivers one *aggregated* feed, not
per-venue feeds. Aggregation destroys exactly the signal this class needs.

### 14 · Spread expansion / contraction states

| | |
|---|---|
| **Mechanism** | Execution cost is not stationary; it occupies persistent states. This is **F-10**, already measured. |
| **Required data** | **Quotes only** — bid and ask, nothing else. |
| **Half-life** | **Structural.** |
| **Capacity** | Not a position. It is a **cost model input**, and it improves every other strategy's economics rather than being one. |
| **Known users** | Every market maker and every execution desk. |
| **P(measurable)** | **1.0 — already measured**, with out-of-sample confirmation on 5.49M ticks, 9/9 cells retaining sign. |

### 15 · Auction effects

| | |
|---|---|
| **Mechanism** | Opening and closing auctions concentrate enormous liquidity into a single price-formation event with published indicative imbalances. |
| **Required data** | Auction messages, indicative prices, imbalance feeds. |
| **Half-life** | **Medium.** |
| **Capacity** | **High** — closing auctions are the largest liquidity events of the equity day. |
| **Known users** | Everyone in cash equities. |
| **P(measurable)** | **0.60 in equities.** |

**Not applicable to EUR/USD or to any Aurum-accessible instrument.** FX is
continuous 24-hour OTC with no auction. The equity panel is survivorship-biased
and closed. **This class has no route into Phase 3 and is listed only for
completeness.**

---

## Ranking by expected information gain per research hour

Information gain per hour collapses to near zero when the data does not exist,
regardless of how good the class is. The ranking is therefore dominated by data
availability, and that is the correct behaviour, not a defect.

| Rank | Class | IG / hour | Why |
|---|---|---|---|
| **1** | **11 · Trade clustering** | **Very high** | Needs timestamps alone. Free Coinbase tape. Structural half-life, strong theoretical base, and a clean null. |
| **2** | **3 · Liquidity withdrawal** | **High** | Partly testable from quotes only — already have 17 years of them. Extends F-10 rather than starting fresh. |
| **3** | **4 · Replenishment** | **High** | Free unauthenticated `level2_batch` event stream. Structural, and directly improves the cost model. |
| **4** | **14 · Spread states (F-10)** | **High but partly harvested** | Already measured; 17 years available. IG per hour is high because cost per hour is near zero, but the first-order question is answered. |
| **5** | **1 · Queue position** | **High, gated** | Highest absolute value. Needs order-level data — free on Coinbase behind a no-cost API key. |
| **6** | **6 · Spoof detection** | **Medium–high, gated** | Same gate as queue position, and a higher base rate on crypto. |
| **7** | **12 · Hidden liquidity** | **Medium** | Needs trades + depth synchronised; both free on Coinbase. |
| **8** | **7 · Sweep detection** | **Medium** | Free tape, but short half-life and low capacity. |
| **9** | **5 · Absorption** | **Medium–low** | Must control for F-06 or it rediscovers it. |
| **10** | **10 · Inventory pressure** | **Medium–low** | Needs order-level attribution; inference is fragile. |
| **11** | **2 · Order book imbalance** | **Low** | Will be found, will be real, will be inaccessible. Confirms the literature. |
| **12** | **13 · Cross-venue migration** | **Low** | LSE aggregates away the signal. Needs per-venue feeds Aurum lacks. |
| **13** | **8 · Toxic flow** | **Low (blocked)** | Highest value of any class; requires being a counterparty. |
| **14** | **9 · VPIN** | **Very low** | Poor replication record, and high risk of rediscovering F-06. |
| **15** | **15 · Auction effects** | **Zero** | No accessible instrument has an auction. |

### The shape of this ranking

The top six are not the six best edges. They are **the six best edges that can be
tested this month.** Classes 1, 6, 8 and 13 are all more valuable than classes 3
and 11 on merit, and all four are gated on data Aurum does not hold.

That gap — between *value* and *testability* — is the entire subject of Part 2.
