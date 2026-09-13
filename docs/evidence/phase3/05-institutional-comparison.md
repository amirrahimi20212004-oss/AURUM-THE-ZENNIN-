# Phase 3 Part 5 — Institutional Comparison

Compared against Citadel Securities, Jane Street, XTX Markets, Jump Trading and
DRW. Every statement is tagged.

- **[FACT]** — verified in Aurum's own work, or a matter of public record
- **[INFERENCE]** — reasoned from published business models and market structure
- **[SPECULATION]** — plausible, unverifiable, and flagged so it is not relied on

I have no knowledge of any firm's internal research. Nothing here is a claim
about their actual systems.

---

## 1. What these firms are

**[FACT]** All five are principally **liquidity providers**, not directional
forecasters. Citadel Securities, XTX and Jane Street are among the largest
market makers in their respective asset classes by public disclosure; Jump and
DRW operate substantial market-making businesses alongside proprietary trading.

**[INFERENCE]** Their core economic question is not *"where does price go"* but
*"what should I quote, how much, and to whom"*. Every class in Part 1 that
concerns adverse selection, inventory and queue position is central to that
question. Every archived Phase 1 finding is irrelevant to it.

**[FACT]** M90 measured XAU/USD's median quoted spread at **0.60 price units**,
and M92 used that number to archive every surviving finding. **[INFERENCE]**
These five firms earn that number rather than paying it.

## 2. What they measure that Aurum currently cannot

| # | Measurement | Why Aurum cannot | Tag |
|---|---|---|---|
| 1 | **Adverse selection per counterparty** — which flow predicts moves against them | Requires being the counterparty. Aurum has ~290 fills in total. | **[FACT]** on the blocker; **[INFERENCE]** on their doing it |
| 2 | **Queue position in real time** | Requires order-level feed *and* colocation to act on it | **[FACT]** on the data gap |
| 3 | **Own inventory and its cost of carry** | Requires holding inventory | **[FACT]** |
| 4 | **Per-venue liquidity state across fragmented markets** | LSE delivers one aggregated feed. Aggregation destroys the signal. | **[FACT]** — verified in Part 2 |
| 5 | **Latency distribution of their own order path** | Requires an order path | **[FACT]** |
| 6 | **Fill probability conditional on placement** | Requires resting real orders | **[FACT]** |
| 7 | **Internalisation / segmentation of retail vs institutional flow** | Requires client flow | **[INFERENCE]** |
| 8 | **Cross-asset hedge ratios on live risk** | Requires live risk | **[INFERENCE]** |

**The pattern:** six of eight require *participating*, not *observing*. They are
not data-access problems. **No purchase closes them.**

## 3. What Aurum can realistically replicate

| Capability | Replicable? | Route | Tag |
|---|---|---|---|
| Order-book state reconstruction from events | **Yes** | Coinbase `level3`/`full`, free key | **[FACT]** — data verified available |
| Queue position **measurement** (not exploitation) | **Yes** | Same | **[FACT]** |
| Cancellation and replenishment dynamics | **Yes** | Coinbase `level2_batch`, unauthenticated | **[FACT]** — verified working |
| Trade clustering / self-excitation | **Yes** | Coinbase tape | **[FACT]** |
| Spoof detection | **Yes, and more easily than they can on regulated venues** | Coinbase order lifecycle | **[SPECULATION]** on the higher base rate in crypto |
| Execution-cost surface by regime | **Yes, and already partly done** | 17 y FX quotes | **[FACT]** — M90/M91 |
| Spread-state dynamics | **Yes — already done** | F-10 | **[FACT]** |
| Adverse-selection *proxy* from public tape | **Partially** | Label trades by maker side, measure subsequent drift | **[INFERENCE]** on how well the proxy tracks the real quantity |

**The honest summary:** Aurum can replicate essentially all of their
**measurement**, in crypto, for free. It can replicate almost none of their
**participation**.

## 4. What remains structurally inaccessible

| Barrier | Nature | Tag |
|---|---|---|
| Colocation and sub-millisecond latency | **Capital + physical** | **[FACT]** — Aurum runs in a cloud container |
| Exchange membership and direct feeds | **Regulatory + capital** | **[FACT]** |
| Client flow to internalise | **Business model** — must be a broker or an ELP | **[INFERENCE]** |
| Balance sheet to warehouse inventory | **Capital** | **[INFERENCE]** |
| Maker rebates and fee tiers | **Volume-gated** | **[INFERENCE]** |
| Specialist teams per microstructure sub-problem | **Headcount** | **[SPECULATION]** on their org structure |

**[INFERENCE]** The binding constraint on Aurum competing with any of these five
is **not research quality**. Phase 1's measurement discipline — pre-registration,
kill rules, negative controls, artifact detection — is sound and in several
places caught errors that survive peer review elsewhere. The constraint is that
their edge is **structural and capital-intensive**, and structural edges are not
transferable by knowing about them.

## 5. Where this leaves Phase 3

**[INFERENCE]** Two coherent strategic positions exist, and they are different
businesses:

**(a) Compete on measurement, not on speed.** Target horizons where latency is
not decisive — seconds to minutes rather than microseconds. Accept that the
fastest classes (queue position, sweep detection, book imbalance) are
observable but not exploitable, and mine them for **cost-model inputs** rather
than signals. This is a continuation of what F-10 already is.

**(b) Become a participant at small scale.** Crypto venues have no membership
requirement, no colocation gate, and published fee schedules. Providing
liquidity at small size on Coinbase is available to anyone with an API key.
That is the only route by which Aurum could measure **its own** adverse
selection, fill probability and inventory cost — the six measurements in §2
that no purchase unlocks.

**[SPECULATION]** (b) is probably the higher-information path, because it
converts six permanently-blocked measurements into obtainable ones. It is also
the path with real financial risk, and it is a business decision rather than a
research one — so Phase 3 should not assume it.

**What Phase 3 *can* do without that decision is establish whether the
order-book classes contain anything at all.** That is Part 6.
