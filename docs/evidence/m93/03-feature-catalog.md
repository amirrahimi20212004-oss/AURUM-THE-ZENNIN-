# M93 Part 3 — Order Book Feature Catalog

Computed **only after the Part 2 gate passes.** Every feature is defined as a
measurement; none is a signal, and none carries a directional interpretation.

Notation: `P_b, P_a` best bid/ask price; `V_b, V_a` size at best; `V_b^(i)`
size at the i-th bid level; `N` levels; `Δ` a time or event window.

**Half-life** is how long the feature's *information* persists, not how long it
survives competition. [INFERENCE] throughout unless marked otherwise.

---

### F1 · Order Imbalance (top of book)

**Definition** Normalised size asymmetry at the touch.
**Formula** `OI = (V_b − V_a) / (V_b + V_a)`, range [−1, 1].
**Fields** `open`, `match`, `change`, `done` → level aggregates.
**Half-life** **Sub-second to seconds.** [INFERENCE]
**Institutional relevance** Universal; the first thing any maker computes.
**Note** So well-documented that measuring it is a **pipeline validation**, not a discovery. If F1 shows nothing, reconstruction is suspect.

### F2 · Queue Imbalance

**Definition** Position of a reference order within its level's FIFO queue.
**Formula** `QI = (Σ sizes ahead) / (level total size)`, range [0, 1].
**Fields** `open` sequence ordering per level — **requires order-level data; cannot be computed from aggregated depth.**
**Half-life** **Structural** [INFERENCE] — a property of FIFO matching.
**Institutional relevance** Core market-maker economics; the value of priority.
**Dependency** Meaningless unless the venue is price-time FIFO. **T-1 must confirm.**

### F3 · Liquidity Withdrawal

**Definition** Rate of cancellation, as distinct from consumption.
**Formula** `LW(Δ) = Σ size[done, reason=canceled] / Σ size[done, all]` — the cancelled share of departing liquidity. Also `LW_rate = count[canceled] / Δ`.
**Fields** `done.reason` — **the discriminator between cancel and fill; aggregated feeds do not carry it.**
**Half-life** **Seconds to minutes.** [INFERENCE]
**Institutional relevance** Makers withdraw before information they cannot price.
**Note** [FACT] This is class 3 in the Phase 3 alpha map, whose quote-only half is already partly measured by F-10.

### F4 · Liquidity Replenishment

**Definition** Time for depth at a level to recover after consumption — *resilience*, the component of liquidity a snapshot cannot show.
**Formula** `RT = min{ t > t_match : depth_level(t) ≥ α · depth_level(t_match⁻) }` with **α fixed at 1.0 before any measurement** (Part 5 forbids tuning it). Report the distribution, not a mean.
**Fields** `match`, then `open` at the same price.
**Half-life** **Structural.** [INFERENCE]
**Institutional relevance** Every execution algo's cost model.

### F5 · Absorption

**Definition** Volume traded per unit of price movement.
**Formula** `AB(Δ) = Σ match_size / (|ΔP| + ε)`, ε one tick.
**Fields** `match` size and price.
**Half-life** **Seconds to minutes.** [INFERENCE]
**Institutional relevance** Discretionary flow traders; execution desks.
**Mandatory control** [FACT] Aurum measured volume-vs-|return| at **IC +0.318** (F-06). Absorption is a ratio of the same two quantities. **Any absorption result must be reported conditional on F-06 or it is a rediscovery.**

### F6 · Sweep Events

**Definition** One aggressor consuming multiple price levels in one action.
**Formula** A sweep is a set of `match` events sharing `taker_order_id` and spanning ≥2 distinct prices. `depth = distinct prices`, `size = Σ match_size`.
**Fields** `taker_order_id` — **order-level only.** Aggregated tapes cannot group prints by aggressor.
**Half-life** **Sub-second to seconds.** [INFERENCE]
**Institutional relevance** HFT signal; defensive input for everyone else.

### F7 · Cancellation Cascades

**Definition** Self-excitation in cancel arrivals — does a cancel raise the probability of the next one?
**Formula** Hawkes-style branching ratio `η` on the cancel arrival process, or the empirical ratio `P(cancel within τ | cancel at t) / P(cancel within τ)`.
**Fields** `done.reason = canceled` timestamps.
**Half-life** **Structural.** [INFERENCE] — self-excitation in order arrival is among the best-replicated microstructure facts.
**Institutional relevance** Liquidity-risk monitoring.

### F8 · Book Pressure

**Definition** Depth imbalance weighted by distance from mid — near size counts more.
**Formula** `BP = Σᵢ wᵢ(V_b^(i) − V_a^(i)) / Σᵢ wᵢ(V_b^(i) + V_a^(i))`, `wᵢ = exp(−λ·|Pᵢ − mid|/tick)`.
**Fields** N levels of depth.
**Half-life** **Seconds.** [INFERENCE]
**Parameter warning** λ and N are **free parameters and therefore fishing surfaces.** Part 5 requires both frozen before measurement, with the sensitivity across a pre-declared grid reported in full — never the best cell alone.

### F9 · Microprice

**Definition** Size-weighted fair value between bid and ask; leans toward the thinner side.
**Formula** `MP = (P_a·V_b + P_b·V_a) / (V_b + V_a)`.
**Fields** Top of book only.
**Half-life** **Sub-second.** [INFERENCE]
**Institutional relevance** Standard quoting reference (Stoikov, 2018).
**Note** MP is a deterministic function of `(P_b, P_a, V_b, V_a)` and so is F1. **They are not independent**, and Part 4's partial-correlation design must account for it.

### F10 · Trade Aggressor Imbalance

**Definition** Signed volume using the **corrected** maker-side mapping.
**Formula** `TAI(Δ) = Σ s·size / Σ size`, where `s = +1` if `match.side == "sell"` (a buyer lifted a resting sell), `−1` if `"buy"`.
**Fields** `match.side`, `match.size`.
**Half-life** **Seconds to minutes.** [INFERENCE]
**[FACT]** The sign convention is inverted from the naive reading, verified at 89.5% vs 27.7%, and guarded by a permanent test. **Any implementation must route through `aggressor_from_maker_side`, never read `side` directly.**

### F11 · Depth Imbalance

**Definition** F1 extended over N levels, unweighted.
**Formula** `DI_N = (Σᵢ₌₁ᴺ V_b^(i) − Σᵢ₌₁ᴺ V_a^(i)) / (Σᵢ₌₁ᴺ V_b^(i) + Σᵢ₌₁ᴺ V_a^(i))`.
**Fields** N levels.
**Half-life** **Seconds.** [INFERENCE]
**Note** Report the **whole N-curve** (N = 1, 5, 10, 20), never a chosen N.

### F12 · Spread State

**Definition** F-10's three-state classification.
**Formula** `NORMAL: s ≤ p75`, `ELEVATED: p75 < s ≤ p90`, `STRESSED: s > p90`, thresholds from a **training slice only**.
**Fields** Top of book.
**Half-life** **[FACT] Long — measured.** Markov-surrogate excess +0.4182 at k=30, reproduced out-of-sample on 5.49M ticks with 9/9 cells retaining sign.
**Role in M93** **The benchmark.** F12 is computable from price alone. Part 4's whole question is whether F1–F11 add anything **beyond** it.

### F13 · Hidden Liquidity Proxy

**Definition** Evidence of undisplayed size — a trade larger than what was shown.
**Formula** `HL = Σ match_size[at level L] − displayed_size[L, pre-trade]`, positive values only. Rate: `count(HL > 0) / count(matches)`.
**Fields** `match` + reconstructed pre-trade level size.
**Half-life** **Minutes.** [INFERENCE] Hidden interest persists.
**Institutional relevance** Execution algos sizing child orders.

### F14 · Inventory Proxy

**Definition** Net position accumulated by an individual resting participant, inferred from their fills.
**Formula** For each `maker_order_id`, `inv = Σ ±size` by side; aggregate across orders sharing behavioural signature.
**Fields** `maker_order_id` across matches.
**Half-life** **Minutes to hours.** [INFERENCE]
**Hard limitation** Coinbase order IDs are **per-order, not per-participant**. [INFERENCE] Linking orders to a single actor requires behavioural clustering, which is an inference stacked on an inference. **F14 is the weakest feature in this catalog and must be reported with that caveat attached, not in a table of equals.**

### F15 · Toxic Flow Metric (markout)

**Definition** Does a fill predict subsequent movement against the maker?
**Formula** `MO(h) = s · (mid(t+h) − mid(t)) / tick`, `s` the aggressor sign from F10. Averaged over fills, by horizon `h ∈ {1s, 5s, 30s, 60s}`.
**Fields** `match` + mid path.
**Half-life** **Structural.** [INFERENCE] — adverse selection is intrinsic to providing.
**Institutional relevance** [INFERENCE] The central economic quantity of market making.
**Note** This is the closest public-data proxy for the measurement Aurum cannot make (it requires being the counterparty). It measures toxicity of **aggregate** flow, not of a counterparty.

### F16 · VPIN Variant

**Definition** Volume-synchronised order imbalance.
**Formula** Bucket trades into equal-volume buckets of size `V`; `VPIN = (1/n)Σ |V_buy − V_sell| / V`.
**Fields** `match` size and side.
**Half-life** n/a — a state metric.
**Institutional relevance** **[FACT] Contested.** The original flash-crash claim was challenged directly (Andersen & Bondarenko, 2014), with the critique that VPIN's apparent power derives from volume-volatility mechanics.
**Ranked last, deliberately.** [FACT] Aurum has already measured that volume-volatility relationship at IC +0.318. **F16 carries the highest rediscovery risk in this catalog** and is included for completeness with that warning, not as a candidate.

---

## Dependency structure — what actually needs order-level data

| Computable from | Features |
|---|---|
| **Top of book only** (2 numbers) | F1, F9, F12 |
| **Aggregated depth** (level sizes) | F8, F11 |
| **Trade tape** | F5, F10, F16 |
| **Order-level, unavoidably** | **F2, F3, F4, F6, F7, F13, F14** |
| **Order-level + mid path** | F15 |

**Seven of sixteen features cannot be computed without order-level data, and
they are the ones M93 exists to test.** F1, F9, F11, F12 and F16 are all
available from data Aurum already holds — which makes them **controls**, not
discoveries. Part 4 is built on exactly that split.
