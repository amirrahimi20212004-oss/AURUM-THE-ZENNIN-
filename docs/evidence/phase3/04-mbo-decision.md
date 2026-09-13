# Phase 3 Part 4 — MBO Upgrade Decision

**Conclusion first: the EV calculation cannot be completed, and it does not need
to be, because a free substitute exists for the question the purchase would
answer.**

---

## 1. What MBO actually adds

| Dimension | Without MBO | With MBO |
|---|---|---|
| Observable state per instant | 2 numbers — bid, ask | **~10⁴–10⁵ numbers** — every resting order, its price, size, ID and age |
| Order lifecycle | invisible | placement, modification, cancellation, fill |
| Queue position | unknowable | directly observable |
| Testable edge classes (Part 1) | **1 of 15** on LSE FX | **12 of 15** |

Measured comparator: Coinbase `level=3` returned **61,403 bid orders and 45,968
ask orders** in a single snapshot. Against `[bid, ask]`, that is roughly a
**5×10⁴-fold increase in observable state per instant.**

**Research classes unlocked (in a tradeable asset class):** queue position,
book imbalance, liquidity withdrawal at depth, replenishment, absorption, spoof
detection, sweep detection, VPIN, inventory pressure, trade clustering, hidden
liquidity. Eleven classes. Not unlocked at any price: toxic flow (needs own
fills), cross-venue migration (needs per-venue feeds), auction effects (no
accessible auction market).

## 2. The EV expression, with every assumption stated

```
EV(MBO) = P(edge) × E[value | discovered] − C
```

### The cost term, C

**UNKNOWN.** `/mbo/contracts` and `/mbo/events` return *"MBO data is not
available on your plan"* with no pricing. **I could not obtain a number, and I
will not invent one.** C is carried symbolically throughout.

### P(edge) — decomposed, because the aggregate hides where it dies

Two different edges are on the table and they have very different probabilities.

**(a) A directional trading edge from book structure**

| Factor | Estimate | Basis |
|---|---|---|
| P(book structure carries information in FX/metals) | **0.85** | [INFERENCE] Book imbalance is among the most replicated results in microstructure. |
| P(it survives Aurum's latency) | **0.15** | [INFERENCE] Order-book signals decay over milliseconds to seconds. Aurum is a cloud-hosted research programme with no colocation, no direct feed, no exchange membership. **This is where it dies.** |
| P(it survives measured execution costs) | **0.35** | [FACT-anchored] M92 measured round-trip friction at 0.60 price units on XAU/USD. Short-horizon signals must clear that on very small moves. |
| P(Aurum can act on it at all) | **0.50** | [INFERENCE] Requires execution infrastructure that does not exist. |
| **Product** | **≈ 0.022** | **~2%** |

**(b) An execution-cost improvement from book structure**

| Factor | Estimate | Basis |
|---|---|---|
| P(book state improves order placement) | **0.80** | [INFERENCE] Placement quality does not require winning a latency race — it requires knowing the state when you choose to trade. |
| P(improvement is measurable against the current baseline) | **0.70** | [FACT-anchored] The baseline is now measured (M90/M91), so an improvement is detectable rather than asserted. |
| **Product** | **≈ 0.56** | **~56%** |

**The honest reading: MBO is very unlikely to buy Aurum a directional edge
(~2%) and reasonably likely to buy a cost improvement (~56%).** Those are
different products and should be priced as such.

### E[value | discovered]

**UNKNOWN, and not estimable from anything in this repository.** It scales with
capital deployed and notional traded, neither of which appears anywhere in
M76–M92. The programme has executed ~290 trades in total.

For the cost branch the form is at least clean:

```
E[value | (b)] = annual notional traded × Δcost per unit
```

With measured friction at 0.60 price units and a plausible 10–20% placement
improvement, the saving is ~0.06–0.12 price units per round trip — **against an
annual notional that is currently unknown and near zero.**

## 3. The break-even, since EV cannot be computed

```
C* = P(edge) × E[value | discovered]
```

**Buy if C < C*.** With P ≈ 0.56 on the cost branch, MBO is worth buying when
its annual cost is below **56% of the expected annual execution saving.** With
annual notional currently near zero, **C\* is currently near zero.**

**That is the actual finding of Part 4.** Not "MBO is expensive" — the
purchase's value is dominated by a term (traded notional) that Aurum has not yet
established, and buying data to improve the cost of trades one is not making
inverts the order of the problem.

## 4. Why the decision can be deferred at almost no cost

**Coinbase supplies the same class of data, free.**

| | LSE MBO | Coinbase |
|---|---|---|
| Order-by-order with IDs | yes | **yes — `level=3`, verified, unauthenticated** |
| Order lifecycle events | yes | **yes — `full`/`level3` WS, free API key** |
| Price-level event stream | yes | **yes — `level2_batch`, unauthenticated today** |
| Asset class | FX, metals — **tradeable by Aurum** | crypto — **different market** |
| Cost | **unknown, gated** | **$0** |

The purchase and the free feed answer **different questions**:

> **Coinbase answers:** does order-book structure carry detectable information,
> and can Aurum's pipeline handle order-level data at all?
>
> **LSE MBO answers:** does it carry information *in the asset class Aurum wants
> to trade*?

**The first question is strictly prior to the second, costs nothing, and
resolves most of the uncertainty in P(edge).** Aurum has never processed
order-level data. The dominant risk in an MBO purchase is not that the market
lacks structure — it is that the programme discovers, after paying, that book
reconstruction, message-rate handling and queue inference are engineering
problems it has not solved.

**Value-of-information argument:** a free pilot that resolves the pipeline and
detectability uncertainty before committing C has higher expected value than
committing C blind, for any C > 0. The pilot is dominant.

## 5. Recommendation

**Do not buy MBO yet. Run the free Coinbase pilot first.** Then the purchase
becomes a narrow question with a tight prior:

- If the pilot finds **no detectable structure even with perfect free data** →
  do not buy. The classes are closed and the money would confirm it expensively.
- If the pilot finds **structure but Aurum's latency cannot reach it** → do not
  buy for alpha; reconsider only for the cost branch, and only once traded
  notional is non-zero.
- If the pilot finds **structure that survives realistic latency and measured
  costs** → then price MBO, with P(edge) revised upward by a measurement rather
  than by an assumption.

**Get the price anyway.** It costs a conversation, it is the one unknown that
makes the EV incomputable, and knowing it changes nothing about running the
pilot first.
