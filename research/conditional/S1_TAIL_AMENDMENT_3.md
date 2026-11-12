# S1 Tail Investigation: Amendment 3 (before any new outcome) (2026-11-12)

**Trigger.** Acceptance test A4.3 failed. This is the case of a pure volatility-level effect: outcomes proportional
to the expected move, scaled outcome pure noise, winners selected on raw P&L.

**Status.** No real neighbour, market-move or baseline outcome has been computed.

## Measured (synthetic outcomes, real features)

**Original unstratified random-anchor null** (design §2d):

| Seed set | Rejections |
|---|---|
| Volatility-level case | **9 / 100** |
| Volatility-level case, independent seeds | 4 / 60 |
| Null case | 4 / 60 |
| **Pooled** | **13 / 160 ≈ 8.1%** against a nominal 5% |

**The mechanism of the excess.** Winners selected on raw P&L cluster in high-volatility periods. Their neighbourhoods
overlap, so the anchor set behaves like fewer, correlated observations. Unstratified random anchors spread across
the sample and give a null that is slightly too narrow. The real winners show exactly this clustering: nine of ten
are in 2020–21.

**Stratified null.** Each random anchor is drawn from S1 trades in the **same year × vol_state stratum** as the
anchor it replaces:

| Case | Rejections |
|---|---|
| Volatility-level | 4 / 60 |
| Null | 3 / 60 |
| **Pooled** | **7 / 120 ≈ 5.8%** |
| Planted link (power) | 10 / 30, against 11 / 30 for the unstratified null |

## Change
1. **Primary null** = stratified random anchors (year × vol_state). This also implements the owner's requirement to
   "account for year concentration" in the control itself.
2. **The original unstratified null is retained and reported** as `sensitivity.unstratified_null_original_design`.
   It is not discarded.
3. **The controls** (ten largest losers, ten median trades) use the same stratified null.
4. **Acceptance test A4.3** asserts a familywise rate of at most 0.10 at 100 runs (nominal 5%; this bound allows for
   Monte Carlo error).

No hypothesis, feature, neighbour definition, outcome measure or threshold changes.
