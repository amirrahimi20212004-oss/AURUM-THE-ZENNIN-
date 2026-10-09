# P910 Phase 5 — Capital-Acquisition Gate

**Evaluator:** `apps/core/scripts/research/p910/gate.py` writes
`gate.json`. The conditions and labels were frozen in
`01-preregistration.md`.

## Decision

# NO PURCHASE / INSUFFICIENT EVIDENCE

**Programme direction: RESEARCH EDGE.**
- Three of the five unmet conditions are missing a validated edge.
- Two are missing measurement.
- The edge is binding: no measurement result can pass the gate without
  it.

## Threshold audit (0.03 R and 0.06 R)

| threshold | origin | status |
|---|---|---|
| 0.06 R | P906 `friction.py`, the MES futures base case at a 12-point stop (P833 tape, $1.22 commission) | traceable for MES. **Wrong product** for FTMO CFDs. Not a decision threshold |
| 0.03 R | P909 prose only; no script or derivation | **unsupported, retired** |

**Replacement (preregistered, structural):** friction is never gated on
its own. The only admissible test is on a specified strategy's **net**
edge on chronological holdout data: the lower 95% bound must be > 0, and
the point estimate must be ≥ +0.02 R (P907's minimum useful target).
Without a validated gross edge, no friction level passes.

## The seven conditions

| # | condition | status | evidence |
|---|---|---|---|
| 1 | rules verified, simulator reproduced | **UNKNOWN** | The simulator reproduces bit for bit. The rules match on every checked field (00, section 4). The payout cycle after the first reward is not published, and it sets P(repeat payouts) |
| 2 | costs measured | **NOT MET** | Commission and swap rates are PUBLISHED for 25 instruments. Spread, slippage, the swap actually charged and fills are UNOBSERVED; the free trial cannot be reached from this environment |
| 3 | positive net expectancy validated independently on holdout data | **NOT MET** | No specified strategy exists. P834 ORB: +0.0014 R, t 0.36. P904: 0 of 7 mechanisms. Phase 3 is BLOCKED |
| 4 | drawdown distribution compatible with the 3% / 10% limits | **UNKNOWN** | There is no strategy return distribution to test |
| 5 | positive EV under conservative assumptions, failed attempts included | **NOT MET** | At net edge −0.10 R every risk level loses (best: −$301 at 1.4%). With spread unobserved and no gross edge, the net edge cannot be bounded above −0.10 R. The positive EVs at edge ≤ 0 are the payout option on an i.i.d. stream (06) |
| 6 | affordable without assuming future profits | **UNKNOWN** | Available capital is not stated, and P909 starts from £0. Ticket: €499 ≈ $560 ≈ £423 at today's rates |
| 7 | no prohibited conduct | **MET** | One ticket, constant risk ≤ 1.4% of initial balance, inside FTMO's "maximum recommended 1% to 1.5%"; no rolling or stacking |

Only one of the seven is met. The gate requires all seven.

## Why the direction is RESEARCH EDGE and not CONTINUE MEASURING

**The value of measurement to this decision is now zero.**
- Even if a free trial showed zero spread and zero slippage, conditions
  3, 4 and 5 would still fail, because they need a strategy with a
  validated edge.
- Measurement has already settled one question cheaply. Published swaps
  (2.71% a year, P908-weighted) put every multi-week FTMO family,
  including trend, in P908's "terminate" band.

**What remains for any future FTMO route** is the intraday, flat-overnight
space on index CFDs (zero commission) and metals (0.0013 R per round
trip at a 1-ATR stop). In that space the one unknown cost is spread plus
slippage. It is worth measuring only once a strategy exists whose gross
edge could clear it.

## What this gate does not say

- **It does not say FTMO 1-Step is negative-EV.** Under the engine's
  i.i.d. stream it is positive-EV for aggressive compliant sizing even at
  a moderately negative edge.
- **It says that this EV is not evidence.**
  - It rests on an unvalidated return model.
  - It rests on an unmeasured denial rate.
  - In about 82–88% of paths the fee is simply lost (06).
- **Spending money on it is not recommended by P910.** That follows the
  brief and the gate.
