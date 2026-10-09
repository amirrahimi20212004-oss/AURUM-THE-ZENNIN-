# M80 PHASE 3 — ARTIFACT CATALOG

## The prediction, made from formulas before consulting any result

A forward label carries **-C_t**. Therefore:
- a feature carrying **+C_t as a difference** (the level cancels, leaving the
  noise in C_t to dominate) must correlate **negatively** -- a pure artifact;
- a feature carrying **-C_t as a difference** must correlate **positively**;
- a feature carrying **no C_t** must show **no artifact**;
- a feature carrying C_t as a **level** is swamped by the price trajectory and
  shows no pooled artifact despite the shared price.

## Result: 10 of 10 correct

| feature | predicted | observed IC (h=1, shares C_t) | match |
|---|---|---|---|
| `atr` | none | +0.0020 | YES |
| `candle_body` | none | +0.0015 | YES |
| `candle_lower_wick` | negative | -0.0056 | YES |
| `candle_return` | negative | -0.0337 | YES |
| `candle_upper_wick` | positive | +0.0059 | YES |
| `close_price` | swamped by level | +0.0016 | YES |
| `distance_from_prev_high` | negative | -0.0325 | YES |
| `distance_from_prev_low` | negative | -0.0305 | YES |
| `rolling_range` | none | +0.0026 | YES |
| `true_range` | none | +0.0014 | YES |

**Every feature's h=1 information coefficient -- sign and magnitude class -- is
predicted by its arithmetic relationship to C_t. No market information is
required to reproduce EDC-01's Phase 4 table.**

The four features EDC-01 "retained" (`candle_return`, `close_price`,
`distance_from_prev_high`, `distance_from_prev_low`) are exactly the features
that share C_t with the label. That was not a discovery about gold. It was a
discovery about subtraction.

## Severity by artifact class

| class | exposure | severity |
|---|---|---|
| **A. Shared-price** | 6 of 13 features share C_t with every label | **FATAL** |
| **B. Shared-window** | `atr`/`true_range` vs `forward_return_atr`'s ATR denominator | **HIGH** |
| **C. Overlapping-horizon** | states 1 bar apart share h-1 of h forward bars | **LOW** - tested by block permutation at 1/5/20 days; ceilings flat, finding survived |
| **D. Bid-ask bounce** | no bid/ask exists in the corpus (B-03) | **HIGH, UNTESTABLE** |
| **E. Volatility clustering** | ATR-normalisation couples label scale to a feature | **MODERATE** |
| **F. Regime construction leakage** | regime derives from the same 6 features under test | **MODERATE** |
| **G. Session classification leakage** | `session_id` uses only `close_time`; no price | **NONE** |
| **H. Calendar effects** | holiday gaps handled fail-closed; 1.6% of candles excluded and itemised | **LOW** |
