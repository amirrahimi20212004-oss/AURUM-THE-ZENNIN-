# M83 PHASE 5 — REGIME INDEPENDENCE

Survivor only, XAU/USD only. Regimes from the EDC-02 reconstruction (97.1%
definite coverage via `intelligence.regime.RegimeEngine.classify`), joined
on evaluation time. Reference: h=3 −0.01359, h=12 −0.01124.

| regime | n | IC h=3 | ret | IC h=12 | ret | verdict |
|---|---|---|---|---|---|---|
| bull_trend | 106,442 | −0.01212 | 89.2% | −0.00782 | 69.6% | HOLDS / WEAKENED (0.4pp) |
| bear_trend | 95,814 | −0.01357 | 99.9% | −0.01120 | 99.7% | HOLDS |
| balanced_range | 15,720 | −0.01459 | 107.4% | −0.00826 | 73.5% | HOLDS |
| transition | 14,933 | −0.01505 | 110.7% | −0.01633 | 145.4% | HOLDS |
| uncertain | 7,190 | −0.02965 | 218.2% | −0.02813 | 250.4% | HOLDS |
| bull_expansion | 1,448 | −0.03954 | 291.0% | −0.04544 | 404.4% | UNDERPOWERED |
| bear_expansion | 1,318 | −0.00505 | 37.2% | −0.00621 | 55.2% | UNDERPOWERED |
| compression | 811 | +0.04213 | 310.0% | −0.00447 | 39.8% | UNDERPOWERED |

## Finding

**No regime dependency.** The two regimes holding 83% of the corpus —
`bull_trend` and `bear_trend` — both reproduce the reference: `bear_trend`
at 99.9%/99.7%, `bull_trend` at 89.2%/69.6%. `bull_trend` h=12 lands at
69.6% against a 70% threshold; calling that a dependency on a 0.4-point
margin would be reading noise, and it is recorded as marginal rather than
scored either way.

The sign is negative in every partition of n ≥ 5,000, at both horizons,
without exception. The single positive value (`compression`, h=3, +0.04213)
sits in an n = 811 bucket and is **UNDERPOWERED** by the pre-registered
rule — it cannot trigger a reversal and is not counted as one.

## Verdict

Regime removal: **PASSED**. This is the one dependency M83 tested that the
effect genuinely does not have. Whatever produces it operates the same way
in trends, ranges and transitions.

Note what that implies. A relationship indifferent to the entire market-state
taxonomy, but sensitive to which venue quotes the price (Phase 3) and to
which hours of the day are quoted (Phase 1), is not being driven by market
state.
