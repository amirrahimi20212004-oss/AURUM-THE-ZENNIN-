# M107 — Information Intelligence Engine

**Date:** 2026-09-15
**Published artifact:** https://claude.ai/artifact/UsVEdF3EojTefwaknBFgvx
**Reproduce:** `apps/core/scripts/research/m107/measure.py`
**Raw output:** [`information_value_result.json`](information_value_result.json)

> ## The answer to the question this milestone asks
>
> **What information exists in sovereign yields, macro releases, options
> flow, insider activity and credit markets that cannot already be
> reconstructed from price?**
>
> - **Macro surprises are genuinely NOVEL** — price reconstructs them no
>   better than a rotated copy of themselves. That is what a surprise *is*.
>   **They carry no measurable information about 5-day returns** (p = 0.68,
>   0.61, 0.18 against their own nulls).
> - **Yield and credit changes are PARTIAL** — price explains a real share
>   of them. Five of eighteen cells beat their own permutation null; none
>   survives the family-wide correction.
> - **Insider trades cannot be dated at all** without leaking. Median filing
>   lag 1,499 days against a 2-business-day statutory requirement.
> - **Options flow is 81 days long**, and the vendor caps every request at
>   5,000 rows, so a daily series cannot yet be assembled.
>
> **0 INFORMATIVE, 5 CANDIDATE, 13 DEAD, 6 INSUFFICIENT.**
>
> Unlike M104 and M105, this is a verdict rather than a power ceiling: at
> 800 rotations the smallest expressible p is 0.00125, **below** the
> family-wide bar of 0.00208. The gate was reachable. Nothing reached it.

---

## 1. Gap analysis against the repo

| Capability | Existed? | Disposition |
|---|---|---|
| Forecast lifecycle records, content-addressed, cannot self-score | `forecast` | **Pattern reused** — `feature` mirrors it exactly |
| Paired proper-scoring-rule comparison | `forecast.skill` | **Reused**, not reimplemented |
| Normal CDF, Stouffer, Bonferroni, BH | `causal_discovery` | **Reused** |
| Bayesian belief update | `probability.bayesian` | **Reused** |
| Source register, five governance rules | `information_registry` (M106) | **Reused** |
| Shannon entropy | `feature_mining.entropy` | Decimal-native and sound, but bound to `FeatureComputationContext` and unreachable — **technique reused, code not importable** |
| **Mutual information** | **absent** | built |
| **Conditional entropy** | **absent** | built |
| **Recoverability (price → feature)** | **absent** | built |
| **Shapley attribution** | **absent** | built, exact |
| **Feature Registry with lineage** | **absent** | built |

`feature_mining` has a `FeatureCache` and a result fingerprint but no
registry, no lineage, no scores and no reliability — and M98 measured it as
unreachable from any entry point. Nothing in it could be wired up.

## 2. Reuse analysis

`feature` is a leaf (contract added; **55 kept, 0 broken**) and imports
nothing from `aurum_core`. That is deliberate: a feature's identity and
measured reliability must not depend on a database being up. Everything it
does not own, it does not duplicate.

## 3. Architecture

```
  L0 raw           vendor payload, untouched
      │
  L1 normalised    (date, value, knowable_at)   <- "$5.78B" -> Decimal
      │                                            unparseable -> dropped,
      │                                            never coerced to 0
  L2 feature view  aligned to the target's trading calendar BY DATE,
      │            carried forward only, never backward
      │
  L3 feature       slope, spread, surprise, flow imbalance
      │
      ├─► FeatureRegistry      immutable · content-addressed · versioned
      │                        lineage · cannot self-score
      │
      ├─► recoverability       price -> feature, against a rotation null
      │        │               SYNTHETIC -> refused before any other gate
      │        ▼
      └─► information_value    feature -> forward return, against a
               │               rotation null
               ▼
          governance           5 gates, no exceptions
               ▼
          FeatureReliability   ACTIVE · CANDIDATE · DEAD · UNTESTED
```

## 4–6. Registry, Information Value, Recoverability

Three facts shaped the implementations, and each would have broken a naive
version:

**Estimated mutual information is never zero.** Two independent 500-point
series binned into quintiles show positive MI every time. A report printing
that number declares every feature informative. Every measurement is
therefore paired with a **rotation** null — not a shuffle, because these
series are autocorrelated and an i.i.d. shuffle gives a null far narrower
than the truth.

**Conditional entropy collapses as the conditioning set grows.** Three price
predictors at five bins each is 125 cells; on 500 observations that is four
per cell, and conditional entropy falls toward zero whether or not price
explains anything. A naive recoverability engine would mark every feature
SYNTHETIC and stop the programme. The null carries the same bias, so the
verdict is the **excess** over it, not the raw number.

**The engine validated itself on a case finance already settles.**
`yield_10y_change` measured against **TLT**, a Treasury bond ETF whose price
*is* a function of 10-year yields, gives excess **0.4246**. The identical
feature against **SPY** gives **0.0191**. It finds high recoverability
exactly where it must and low where it must.

| Feature | vs SPY | vs TLT | vs EUR/USD |
|---|---:|---:|---:|
| `yield_10y_change` | 0.0191 | **0.4246** | 0.0124 |
| `yield_slope_10y_3m_change` | 0.0173 | **0.3148** | 0.0124 |
| `credit_ig_change` | 0.0185 | **0.3537** | 0.0186 |
| `macro_surprise_us_mean` | −0.0007 | −0.0042 | 0.0062 |

*(recoverability excess over the null; null median ≈ 0.059 throughout)*

Macro surprise is the one row with no reconstruction anywhere — which is
what a surprise means.

## 7–8. Forecast impact and learning loop

Every measurement is written back as a `FeatureScore` by `m107_measure`,
never by the transform that produced the feature — the registry refuses a
self-score. **18 features registered, 0 unscored.** The registry's
`unscored_features()` is the mechanism that surfaced the gap: the first run
left all 18 unscored and said so.

## 9. Governance

Five gates, `no exceptions` implemented as a tuple rather than prose, with
every failure reported rather than the first:

| Gate | Origin |
|---|---|
| `out_of_sample` | M105's split |
| `beats_baseline` | M102's rule, after a registry reported ACTIVE on half of it |
| `survives_multiplicity` | M104, after a family of 52 promoted six artifacts |
| `survives_permutation` | M104, after the parametric null proved wrong |
| `survives_stability` | M105, after one instrument of thirteen carried a combined z of 19.48 |

A `SYNTHETIC` feature is refused **before** the gates, not judged by them.

## 10. Results

| Status | Count |
|---|---:|
| INFORMATIVE | **0** |
| CANDIDATE | 5 |
| DEAD | 13 |
| INSUFFICIENT | 6 |

### The five candidates — all fail the family bar

| Feature | Target | MI | Null | p | Bar | Recoverability |
|---|---|---:|---:|---:|---:|---|
| `credit_hy_ig_spread_change` | SPY | 0.01177 | 0.00430 | 0.00499 | 0.00208 | PARTIAL |
| `credit_ig_change` | SPY | 0.01270 | 0.00487 | 0.00499 | 0.00208 | PARTIAL |
| `yield_10y_change` | SPY | 0.01002 | 0.00445 | 0.00749 | 0.00208 | PARTIAL |
| `yield_slope_10y_2y_change` | TLT | 0.00860 | 0.00453 | 0.03995 | 0.00208 | PARTIAL |
| `yield_slope_10y_3m_change` | SPY | 0.00761 | 0.00434 | 0.03246 | 0.00208 | PARTIAL |

Every one is PARTIAL: price already explains a share of it, and what remains
does not clear a family of 24 tests.

### Two vendor defects found by ingesting, not by auditing

**KF-013 — `insider_trades` cannot be dated.** M106 ranked it 4th of 29 on
measured properties: 13.1M rows, 22 years. Ingesting it shows the
`filing_date` values are not filing dates. Over 18,698 sampled rows the lag
from transaction to filing has median **1,499 days** (p25 797, p75 2,153,
max 3,053); **93.4%** exceed the two-business-day SEC Form 4 requirement and
**88.3%** exceed a year. `transaction_date` would date the observation
before the market could know it. No workaround exists: one date leaks, the
other is wrong.

**KF-014 — every endpoint caps at 5,000 rows, silently.** No error, no
truncation flag, no cursor. Undated requests return the **most recent**
rows. This cost three separate measurements in this milestone: options flow
aligned to **zero** trading days on the first attempt, insider to 63, and
the macro calendar to an effective sample of **29** before being paged by
year and rising to **258**.

**This is M106's central claim tested and confirmed from the other side.**
M106 said its ranking was "a queue, not a finding". The queue's fourth entry
turned out to be undatable. Measurement replaced the prior, which is the
only thing a prior is for.

---

## Standing of the claims

**VERIFIED FACT.** Macro surprises are not reconstructable from price
(excess −0.0007 to +0.0062, all p > 0.19) and carry no measurable mutual
information with 5-day forward returns on SPY, TLT or EUR/USD.

**VERIFIED FACT.** Yield and credit changes are partially reconstructable
from price, most strongly against TLT (excess up to 0.4246), which is the
correct direction for a Treasury ETF.

**VERIFIED FACT.** No feature reached INFORMATIVE, and the gate was
reachable: 800 rotations put the p-floor at 0.00125, below the 0.00208 bar.

**VERIFIED FACT.** The insider dataset's filing dates are unusable, and
every vendor endpoint truncates at 5,000 rows without saying so.

**NOT ESTABLISHED.** That these sources contain no information. Five of
eighteen cells beat their own null — a real signal that does not survive
multiplicity, which is a statement about the evidence, not proof of absence.
One horizon (5 days), one target set, and one feature per source is a narrow
test of a rich dataset.

**NOT ESTABLISHED.** Anything about options flow. It was not tested; 81 days
of history and a 5,000-row cap meant three aligned observations. M106
predicted this would be the wrong place to start and it was right for the
reason it gave.

## Recommended M108

1. **Page every ingest correctly and re-run.** KF-014 cost three
   measurements here. Options flow needs windows narrow enough to stay
   under 5,000 rows; at 230M rows that is a per-minute fetch and a real
   engineering job, not a script parameter.
2. **Test more horizons before concluding.** Yield and credit changes
   plausibly act over weeks, not five days; the machinery now costs one
   command per horizon.
3. **Do not re-test insider trades** until the vendor explains
   `filing_date`.
