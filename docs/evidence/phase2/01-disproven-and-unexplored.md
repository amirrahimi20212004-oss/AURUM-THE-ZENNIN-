# Phase 2 — What Is Disproven, and What Has Never Been Tested

## 1. Disproven classes

Each is stated with its **scope**, because "disproven" without scope is not a
finding. None of these is a claim about all markets; each is a claim about a
class tested under stated conditions with adequate power.

### DC-1 · OHLC-derived directional features, single instrument, 5m–60h

**Disproven.** M80–M84, re-tested M92.

The strongest contamination-free relationship in 243,676 states explains
**0.0125%** of forward-return variance, against the **0.22%–3.09%** break-even
requires — 18× to 357× short. Sample size makes this worse, not better: another
1,000,000 states moves the h=12 gap from 17.4σ to 39.4σ, because n shrinks the
error bar around an effect that is too small rather than enlarging the effect.

*Scope:* features computable from one instrument's OHLC at 5-minute resolution,
horizons 5 minutes to 60 hours. Says nothing about features requiring data
outside OHLC.

### DC-2 · Price-distance features as distinct findings

**Disproven.** M83 Phase 4. `distance_from_prev_low`, `distance_from_prev_high`
and `candle_return` are one degenerate relationship, not three. It reverses sign
across market type (OTC −0.01501 vs exchange **+0.00621**), reverses in
`london_ny_overlap`, and its decile profile is a hump rather than a gradient —
4 of 9 descending steps against a chance expectation of 4.5.

M82 promoted `_low` over `_high` on a NAS100 sign flip, on the one instrument
whose own sign is scale-dependent.

### DC-3 · Session-conditioned directional drift

**Disproven on cost.** M83, M92 Part 10. `session = new_york` has the cleanest
replication record in the programme — three instruments, four years, **no sign
reversal anywhere** — and is **4.9× short** of measured friction. It survived
every replication branch and died on arithmetic.

*Note:* its data-quality branch is still UNKNOWN. Whether the drift is a clock
property or vendor quote-density was never tested. It is archived on cost, not
on that.

### DC-4 · Longer horizons as an escape from friction

**Disproven.** M92 Part 4. This was the most attractive remaining idea, because
required IC falls sharply with horizon. The measurement shows the other half:
the block-permutation **ceiling rises** with horizon (exponent **+0.18**) while
the effect falls (**−0.23**). Longer blocks preserve more autocorrelation and so
produce larger chance correlations.

The ratio crosses below 1.0 between h=24 and h=72 and reads **0.309, 0.436,
0.247** at h=144, 288, 720. From six hours out, block-permuted data with the
relationship destroyed routinely produces a **larger** correlation than the real
data does.

**There is no horizon at which the effect is both measurable and affordable.**
Below six hours it is measurable and unaffordable; beyond, neither.

### DC-5 · Weekly positioning data at intraday state resolution

**Disproven on power.** M86 Phase 1, sharpened by M91. COT is weekly. Against
243,676 5-minute states it is a step function; against M91's live-spread window
it is 2–3 observations. No join, however careful, creates information that the
release frequency does not contain.

### DC-6 · Cross-instrument propagation of execution state

**Disproven.** M91 H5. Cramér's V **0.063** (EUR/USD) and **0.141** (NAS100),
and the agreement-by-lag curve is **flat across ±30 minutes** — total range
0.006 and 0.008 — with maxima at lag +10 and lag −30, pointing opposite ways.

Genuine propagation peaks at or near lag 0 and falls away. This does not. What
remains is weak contemporaneous co-movement consistent with a **shared session
clock**, not a shared shock.

### DC-7 · LSE crypto order flow

**Disproven as a data channel.** The `side` column is 0 in **100.00%** of
2,500,000 BTC ticks; the WebSocket omits it; `price` never equals `ask`, so
Lee-Ready cannot substitute. Not a modelling problem — the field is empty.

### DC-8 · Cross-sectional equity research on the available panel

**Disproven as feasible.** Phase 2 data audit finding D-2. Every delisted name
is absent, every survivor present with full history. A ranking study on this
universe manufactures structure from the universe definition.

---

## 2. What has never been tested

Listed with the reason it was never tested, because that usually explains
whether it is now reachable.

| # | Class | Why untested | Reachable now? |
|---|---|---|---|
| **U-1** | **Order book microstructure** — queue position, cancellation, replenishment, absorption, sweeps | No book data at any point in M76–M92 | **Yes — plan upgrade** (D-3), or Coinbase forward |
| **U-2** | **Liquidity provision economics** — is the measured spread *earnable* rather than payable | The programme only ever modelled itself as the taker | **Yes — data held** |
| **U-3** | **Deep FX microstructure** — 62 pairs, 17 years, 36.5B ticks | The programme researched gold | **Yes — data held** |
| **U-4** | **Adverse selection / toxicity** — do fills predict subsequent moves against the provider | Requires either fills or aggressor-labelled trades | Partly — Coinbase forward |
| **U-5** | **Volatility structure beyond a single measurement** — F-06 was measured at IC +0.318 and then set aside | Classified as "non-directional, therefore untradeable" — a statement about instrument access, not about the effect | **Yes for realized**; implied is 0.2 years |
| **U-6** | **Options-implied structure** — 9.4B option contract ticks, 12.3 years | Never opened | Partly — no open interest from LSE (F-20) |
| **U-7** | **Intraday liquidity dynamics in equities** — the one equity question survivorship does not bias | Panel never opened | **Yes** |

### The pattern worth naming

Six of the seven untested classes require data **about how trades happen**
rather than data about **what prices did**. Every disproven class is the
opposite: derived from the price path alone.

That is not a coincidence, and it is the strongest single inference available
from M76–M92. The programme exhaustively tested the information contained in the
price path of one instrument and found it to be, at every horizon and every
price definition, at or below its own noise floor. **The classes that remain are
precisely the ones whose information is not in the price path.**
