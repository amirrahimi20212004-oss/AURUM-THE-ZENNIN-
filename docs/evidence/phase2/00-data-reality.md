# Phase 2 — Data Reality Audit

Run before ranking any research domain, because two facts in the LSE catalogue
invalidate plans that would otherwise look obvious. Every number below is from
`GET /vault/catalog` (22,966 symbols), retrieved 2026-09-13.

---

## 1. Depth by dataset

| Dataset | Symbols | Total ticks | Earliest tick | Max years |
|---|---|---|---|---|
| **stocks** | 3,982 | **71,450,754,414** | 2003-09-10 | 23.0 |
| **fx** | 62 | **36,523,873,182** | 2009-09-25 | 17.0 |
| **crypto** | 58 | 16,952,932,915 | 2017-08-17 | 9.1 |
| **options** | 3,186 | 9,418,829,486 | 2014-06-02 | 12.3 |
| etf | 25 | 283,099,526 | 2026-04-27 | 0.4 |
| index | 19 | 238,487,176 | 2023-02-14 | 3.6 |
| futures | 68 | 230,186,178 | 2016-03-27 | 10.5 |
| **commodity** | 23 | **66,015,850** | **2026-04-27** | **0.4** |
| sovereign_yields | 88 | 11,118,494 | 2010-01-01 | 16.7 |
| credit_indices | 79 | 5,244,909 | 2010-01-04 | 16.7 |
| interest_rates | 4 | 1,403,141 | 2026-06-30 | 0.2 |
| volatility | 1 | 270,703 | 2026-07-01 | 0.2 |
| bond_futures | 2 | 144,569 | 2010-01-04 | 16.7 |

## 2. Finding D-1 — the programme researched the shallowest corner of the platform

| Instrument | Dataset | Ticks | History |
|---|---|---|---|
| **XAU/USD** | commodity | **18,793,995** | **0.4 years** (from 2026-04-27) |
| **EUR/USD** | fx | **890,956,197** | **17.0 years** (from 2009-09-25) |

**47× the ticks, 42× the history.** M76–M92 ran on XAU/USD. Every tick-level
constraint that bounded M90 and M91 — the 16-day usable window, the 52-day
extended window, the inability to link participant data — is a property of the
`commodity` dataset, not of the market and not of the vendor.

EUR/USD additionally has the two properties XAU/USD lacks:

- **Never hour-stamped.** M91 measured 0.00% pinned across every tested EUR/USD
  day, against 100.00% for XAU/USD before 2026-07-22 (`VA-002`).
- **Never contaminated by Artifact A.** M91 used it as the control that proved
  the XAU/USD June block was foreign (`VA-001`): inside/outside median spread
  ratio exactly 1.0000.

**The FX panel is 62 pairs, median history 17.0 years, 58 of 62 at ≥17 years,
none under 5 years, 36.5 billion ticks — and it is survivorship-free by
construction**, because currency pairs do not delist.

## 3. Finding D-2 — the equity panel is survivorship-biased and cannot be used

The 71-billion-tick, 23-year, 3,982-symbol stocks panel is the largest resource
on the platform. It is **unusable for cross-sectional research.**

Probed for names that delisted, were acquired, or failed:

| Ticker | Event | In panel? |
|---|---|---|
| LEH | bankrupt 2008 | **ABSENT** |
| ENRN | bankrupt 2001 | **ABSENT** |
| SIVB | failed 2023 | **ABSENT** |
| FRC | failed 2023 | **ABSENT** |
| CS | acquired 2023 | **ABSENT** |
| TWTR | taken private 2022 | **ABSENT** |
| ATVI | acquired 2023 | **ABSENT** |
| VMW | acquired 2023 | **ABSENT** |
| SPLK | acquired 2024 | **ABSENT** |
| WORK, ZNGA | acquired | **ABSENT** |
| GME, AMC | still listed | present, full history |

**Every delisted name is absent; every surviving name is present with full
history back to 2003.** This is a currently-listed universe with history
back-filled, which is the textbook construction of survivorship bias.

A long-short or ranking study on this panel would manufacture structure from the
universe definition. That is the same class of error as M80's shared-price
contamination — apparent predictive structure produced by data construction
rather than by the market — and it would be harder to catch, because the bias
points in the direction a researcher expects.

**Cross-sectional equity research is closed** until a delisting-inclusive
universe exists. The panel remains usable for questions where survivorship does
not bias the answer (intraday liquidity dynamics conditional on being listed),
and for nothing else.

## 4. Finding D-3 — order book data exists on the platform, gated by plan

```
GET /vault/mbo/contracts  ->  {"detail":"MBO data is not available on your plan"}
GET /vault/mbo/events     ->  {"detail":"MBO data is not available on your plan"}
```

Market-by-order is a **plan upgrade with an existing vendor**, not a new vendor
relationship, an integration project, or a data-sourcing problem. The adapter,
the credential, the export mechanics and the rate-limit behaviour are already
built and tested.

This materially lowers the cost of the one domain Aurum has never touched.
**Pricing the upgrade is a phone call, and it should happen before Phase 2 is
finalised.**

## 5. Finding D-4 — the derivative and macro legs are shallow

| Series | History | Consequence |
|---|---|---|
| VIX (volatility) | **0.2 years** | No implied-vol history. Variance risk premium is not computable from LSE. |
| interest_rates (4 US tenors) | **0.2 years** | Rates → anything is not testable at tick level. |
| currency_index DXY | 0.2 years | — |
| index (NAS100, SPX500) | 3.6 years | Usable, shallow relative to FX. |
| futures | 1.3 years, **European only** (FGBL, FESX, FBTP, FDAX) | No ES, NQ, CL, GC. US futures lead-lag is not testable. |
| sovereign_yields | 16.7 years, low frequency | Usable for macro at daily resolution only. |
| options | 12.3 years of contract ticks | Deep — but LSE `/options/chain` carries **no open interest** (M92 F-20). |

**Every cross-asset link the Phase 2 brief names has a shallow leg**, except
FX↔FX. Rates→equities has 0.2 years of rates. FX→commodities has 0.4 years of
commodities. Futures lead-lag has 1.3 years and the wrong continent.

---

## 6. What this audit changes

| Before the audit | After |
|---|---|
| "Cross-sectional equity is the big unused resource" | **Closed** — survivorship bias (D-2) |
| "Order book data requires a new vendor" | **Plan upgrade with the existing one** (D-3) |
| "M91's 52-day window is the best available" | **17 years available on EUR/USD, artifact-free** (D-1) |
| "Cross-asset intelligence is broadly testable" | **Every named link has a shallow leg** (D-4) |
| "Volatility intelligence includes the variance risk premium" | **Implied-vol history is 0.2 years** (D-4) |

The single largest actionable fact is D-1. Aurum's one surviving finding rests
on 52 days of the platform's shallowest instrument, while a 17-year,
artifact-free, survivorship-free version of the same market sits unused.
