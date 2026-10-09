# SECTION C — EXECUTION REALITY SURFACE

Round-trip cost in price units. Entry and exit each pay half the quoted spread
(crossing once in each direction), which is the most favourable honest reading —
it assumes no slippage beyond the quote, and slippage remains unmeasured.

| assumption | entry | exit | **round trip** | vs configured |
|---|---|---|---|---|
| configured 0.25 *(DOC-11 `CostModel`)* | 0.1250 | 0.1250 | **0.2500** | 1.00× |
| hypothetical 0.50 | 0.2500 | 0.2500 | 0.5000 | 2.00× |
| hypothetical 1.00 | 0.5000 | 0.5000 | 1.0000 | 4.00× |
| **MEASURED median** | **0.3000** | **0.3000** | **0.6000** | **2.40×** |
| **MEASURED p95** | 1.3750 | 1.3750 | **2.7500** | **11.00×** |

## What the surface says

**The configured constant is 2.4× too low at the median and 11× too low in the
wide regime.** Neither of the round-number hypotheticals the brief asked for
(0.50, 1.00) brackets the realised range: 0.50 is close to the median state,
1.00 is far above it but far below the stressed state.

**A single number cannot represent this cost.** The bimodality in Section B
means the honest object is a two-state cost model, not a scalar:

| state | round-trip cost | occupancy (Section B) |
|---|---|---|
| normal quoting | ≈ 0.60 | ~90% of ticks |
| wide quoting | ≈ 2.75–3.00 | ~5–10% of ticks, **concentrated in episodes** |

And the episodes are not evenly distributed — the whole second mode fell in
June 2026.

## Slippage is still unmeasured, so these are floors

Every figure here is the **quoted** spread. DOC-11 §5 defines friction as
spread + slippage, and slippage — the difference between the quote and the
achieved fill — cannot be measured without execution records Aurum does not
have.

**So 0.60 is a floor on the true median round-trip cost, not an estimate of
it.** The measured value replaces an assumption with a lower bound, which is a
strict improvement but not the final answer.

## What M77 actually measured, restated

M77's "~46% of stops overshoot by ≥0.15R" is a statement about **intra-bar
path**, not about broker friction. It remains valid and is untouched by this
milestone. The two costs are additive and independent: overshoot is how far past
the stop the price travelled; spread is what the quote charged on the way in and
out.
