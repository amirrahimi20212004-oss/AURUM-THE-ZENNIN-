# M85 RESET — PART 0: WHAT THE RESET DOES NOT CHANGE

The reset changes the **discovery surface**. It does not change the physics the
surface has to satisfy. Three results from M76–M84 are properties of arithmetic,
not of OHLC data, and they apply unchanged to participant, flow and positioning
signals.

## 1. The break-even equation is surface-independent

A signal with rank-IC *r*, traded on its extreme decile, returns per
observation:

```
E[edge] = r × sd(forward return) × E[z | decile] × ATR
```

Break-even sets that equal to round-trip friction. **Nothing about where the
signal came from enters this equation.** Order flow, dealer gamma and COT
positioning all face it identically.

Measured on XAU/USD, this is the bar any new signal must clear:

| horizon | required IC | best OHLC signal achieved | gap |
|---|---|---|---|
| 15 min | **0.100** | 0.0136 | 7.4× |
| 60 min | **0.047** | 0.0112 | 4.2× |
| 6 h | **0.017** | 0.0080 | 2.2× |

**The reset's quantitative success criterion is therefore fixed in advance:
a participant-derived signal must reach IC ≈ 0.05 at one hour, or the
equivalent at its own horizon.** That is roughly **four times** the best
contamination-free effect nine milestones of feature search produced. If
participant data cannot produce a 4× improvement, it fails for the same reason
price data did, and the programme should say so quickly rather than slowly.

This is the single most useful thing M76–M84 hands the reset: a falsifiable
target that exists before any new data is acquired.

## 2. The contamination mechanism generalises — and gets easier to commit

M80's finding was not "OHLC features are contaminated." It was: **a feature and
its label must not share a price.** Every pillar in the reset can rebuild this
error in a new dataset, and several make it *easier*:

| pillar | how the M80 error reappears |
|---|---|
| Microstructure | `spread_t = ask_t − bid_t` against a forward return anchored on `mid_t`. Both contain `bid_t`/`ask_t`. This is the original error with two prices instead of one. |
| Order flow | `delta_t` is built from trades at prices inside bar *t*. A label anchored at the close of bar *t* shares those prints. |
| Options | Dealer gamma is computed from a spot price. Label it with a forward return from the same spot and the level cancels. |
| Positioning | COT is reported with a 3-day publication lag against a Tuesday snapshot. Using the snapshot date rather than the *publication* date is look-ahead, not shared-price — a different error with the same effect. |
| Cross-market | Lead-lag between two series sampled on the same clock shares the timestamp boundary; non-synchronous trading manufactures apparent lead-lag (Epps effect). |

**Mandatory discipline, carried forward unchanged:** before any new feature is
computed on any new dataset, write down its formula and its label's formula,
and predict the sign of their correlation from the algebra alone. M80 did this
and was right 10 times out of 10 with no data. It is the cheapest test in the
programme's history and it runs before acquisition, not after.

## 3. Friction is unmeasured, and the reset makes it worse before better

Aurum has never measured execution friction. The 0.25 price-unit figure used
throughout M82–M84 is *configured* — `CostModel` has no defaults and DOC-11
§5/§11 defers both spread and slippage to B-03.

For the reset this cuts two ways:

- **Pillar 1 fixes it.** Acquiring bid/ask is the only way Aurum ever learns
  what its costs are. This alone justifies Pillar 1 independently of any edge it
  might reveal.
- **Pillars 2 and 3 raise it.** Futures order-flow strategies and options
  hedging-flow strategies trade instruments with their own spreads, margin, roll
  costs and assignment risk. A signal discovered on COMEX order flow must be
  costed against COMEX friction, which Aurum has never modelled at all.

**Rule:** no pillar may report an economic verdict using another instrument's
friction. M83 already made this error's cousin — applying gold's 0.25 to NAS100
produced an apparently viable "0.2× friction/edge" that was pure artifact.

## 4. What the reset inherits that is worth keeping

| asset | state |
|---|---|
| `state_sampler.py` with `label_start_offset` | committed, 36 tests, contamination-free labelling proven |
| Certification cascade, integrity states, promotability gate | working; every corpus used was CERTIFIED |
| Regime engine, reconstructable to 97.1% coverage, byte-identical on re-run | committed and tested |
| Pre-registration discipline | M82/M83 pre-registered before data was opened; M83's horizon was fixed in advance specifically to prevent post-hoc selection |
| Size-matched and block-permutation nulls | both implemented and calibrated |
| The formula-audit method | the programme's most valuable single technique |

**The research process is the asset.** The reset should treat it as
non-negotiable infrastructure and not rebuild it.
