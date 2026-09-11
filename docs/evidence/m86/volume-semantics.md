# M86 Tier 0 — VOLUME SEMANTICS

The vendor declares `volume_semantics = 'unknown'` against
`metadata_version = 'v1-unverified'`, with `requires_provider_verification =
true`. No vendor confirmation is available from inside this environment, so the
hypothesis space is narrowed from the data's own statistical signature.

## Three candidates, three fingerprints

| semantics | predicted fingerprint |
|---|---|
| **Tick count** | no drift with price level; tight coupling to realised range; recognisable intraday liquidity profile |
| **Contracts** | no drift with price level; weaker coupling to range |
| **Notional** (quantity × price) | **must** inherit the price level's drift — gold ran ~1,794 → ~2,255 over the corpus |

## Measured

### XAU/USD — n = 247,737, 100% populated

| year | median volume | median price | ratio |
|---|---|---|---|
| 2021 | 124 | 1,793.78 | 0.069 |
| 2022 | 327 | 1,804.70 | 0.181 |
| 2023 | 251 | 1,945.15 | 0.129 |
| 2024 | 479 | 2,255.46 | 0.212 |

- **volume drift 3.86× against price drift 1.26×**
- distinct values 5,782; min 1; max 44,158; only 0.23% below 10
- **Spearman(volume, high−low) = +0.684**
- intraday median peaks **14:00 UTC** (824), troughs **22:00 UTC** (78) — a 10.6×
  ratio that matches the London/New York overlap against the Asian pre-open

**Notional is ruled out.** Volume grew 3.86× while price grew 1.26×; a notional
series cannot outrun its own price by a factor of three.

**Tick count is the best fit** on the range coupling (+0.684) and the intraday
profile, but it is **not confirmed** — contracts would produce a similar shape.

### NAS100 — unusable

| year | median volume |
|---|---|
| 2021 | 1,202 |
| 2022 | 1,568 |
| **2023** | **0** |
| **2024** | **0** |

38.94% of all values are below 10; the trough-hour median is 0. **NAS100 volume
is absent for the later half of the corpus** and cannot support analysis.

### EUR/USD — no volume at all

Zero of 264,355 candles populated, consistent with spot FX having no central
tape.

## The finding that constrains everything downstream

**XAU/USD volume is severely non-stationary, and not smoothly so.** Monthly
medians:

```
2021-01  176     2022-01   87     2023-01  172     2024-01  422
2021-04  125     2022-04 1251     2023-04  161     2024-04  686
2021-07  102     2022-07  278     2023-07  325
2021-10  106     2022-10  289     2023-10  389
```

The jump from 87 (2022-01) to **1,251** (2022-04) is a factor of 14 between
adjacent quarters, against a price move of a few percent. That is not an
activity change; it is a feed, coverage or aggregation change.

**Consequence, and it is the reason this probe was run first:** ranking volume
globally across the corpus would make "high volume" largely mean "2022-Q2 or
2024", and any partition on it would encode *calendar* rather than
participation. That is exactly the non-stationarity that produced EDC-01's
`close_price` Simpson's paradox — a feature sign-consistent within years whose
pooled IC was −0.0011.

**Every volume partition in M86 therefore uses a trailing 20-session percentile
(5,760 bars, strictly backward-looking), never a global rank.**

## Status for governance

| audit | result |
|---|---|
| Formula audit | Volume is not a price; it cannot share one with the label. **PASS** |
| Dependency audit | Volume correlates +0.684 with realised range, and `distance_from_prev_low` scales with range. **CONFOUNDED with volatility** — an ATR percentile control is mandatory in every volume partition. |
| Measurement audit | Series is non-stationary by a factor of 14 across adjacent quarters. **Trailing normalisation mandatory.** |
| Interpretation | `volume_semantics` remains **unresolved**. Notional excluded; tick count favoured; contracts not excluded. |
