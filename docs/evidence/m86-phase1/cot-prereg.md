# PHASE 1 — COT POSITIONING STUDY: PRE-REGISTRATION

Written before any COT result was computed. Fixes the design so the outcome
cannot be selected after the fact.

## Effect definition (exact)

For COT symbol *c* mapped to price series *p*:

```
net_t        = noncomm_long_t - noncomm_short_t
COT_index_t  = percentile rank of net_t within the trailing 156 weekly
               observations [t-156, t-1]          (strictly backward-looking)
```

The observation is attached to the price series at **`release_date`**, the
CFTC publication timestamp the vendor supplies — never at `date`, the Tuesday
snapshot. Joining on the snapshot would use information three days before it
was public. This is a look-ahead control, and it is available only because the
vendor publishes `release_date`.

Label: forward **log return** of the weekly close at h ∈ {1, 2, 4, 13} weeks,
measured from the first weekly close **at or after** the release date.

## The power problem, stated in advance

Gold COT has ~610 weekly observations over 2015–2026. A size-matched
permutation ceiling at n=610 is ≈ 2.888/√610 ≈ **0.117**. For comparison, the
largest contamination-free effect in nine milestones of OHLC work was 0.0136.

**So this test can only detect an effect roughly nine times larger than
anything Aurum has ever measured.** That is not a reason to skip it —
positioning effects operate on a slower, larger scale — but it means a null
result here is weak evidence, and it must be reported as such rather than as
"COT does not predict".

## Volatility control (required by the brief)

M77 dissolved H-M76-1 when an apparent structural gradient turned out to be a
volatility gradient. The same control applies here:

1. Every result is recomputed within **trailing-volatility terciles**.
2. A **volatility-neutral** variant regresses the forward return on trailing
   realised volatility first and correlates the COT index with the residual.

An effect that survives only in one volatility tercile, or vanishes against
residuals, is reported as a volatility effect, not a positioning effect.

## Samples — fixed now

| sample | window | role |
|---|---|---|
| **Discovery** | 2015-01-01 → 2019-12-31 | may be inspected freely |
| **Validation** | 2020-01-01 → 2023-12-31 | inspected once, after discovery is written |
| **Holdout** | 2024-01-01 → 2026-09-01 | **not opened until discovery and validation are both complete** |

## Instruments

| COT symbol | price series | role |
|---|---|---|
| GC | XAU/USD | primary |
| SI | XAG/USD | cross-instrument |
| CL | WTICO/USD | cross-instrument |
| E6 | EUR/USD | cross-instrument |
| B6 | GBP/USD | cross-instrument |
| ES | SPX500/USD | cross-instrument |

## Pass criteria, fixed now

An effect is a **Candidate Edge** only if all hold:

1. |IC| exceeds its own **block-permutation ceiling** in the discovery sample
   (blocks of 13 weeks, preserving positioning autocorrelation).
2. Sign preserved in the validation sample.
3. Sign preserved on **at least 4 of 6** instruments.
4. Survives the volatility control (both tercile and residual forms).
5. Survives Bonferroni correction across all instrument × horizon cells tested
   (6 × 4 = 24 cells ⇒ α = 0.05/24 = 0.00208).
6. Only then is the holdout opened.

Anything failing 1–5 is **Reject** or **Archive**. An effect passing 1–5 but
failing the holdout is **Archive**, not Candidate.

## Prohibited

No threshold search, no window tuning (156 weeks is fixed now), no horizon
selection after seeing results, no instrument dropped after seeing its result.
