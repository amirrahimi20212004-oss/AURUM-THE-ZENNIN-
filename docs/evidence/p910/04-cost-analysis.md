# P910 Phase 2 — Cost Analysis

**Inputs.** FTMO's official symbol table, fetched 2026-10-09T01:37Z, and
Yahoo reference prices.

**Outputs.**
- `02-instrument-cost-ledger.csv`
- `cost_analysis.json`, produced by `p910/costs.py`

**Category labels.**
- **PUBLISHED** values are FTMO's own figures.
- **DERIVED** values are published figures combined with a reference
  price.
- **UNOBSERVED** values are anything that needs a live account.

## Answer first

1. **Published swap markups decide the trend question. The decision rule
   was frozen before measurement.**
   - The P908-weighted (1/vol) average symmetric financing markup over
     the 23 non-crypto instruments is **2.71% a year**.
   - That lies in P908's "> 1% → terminate trend and all multi-week FTMO
     families" band.
   - **Every** non-crypto instrument is above 1%. The lowest is EUR/JPY
     at 1.06%.
   - So the decision does not depend on weighting, on the low-confidence
     oil rows (2.19% without them) or on asset class (FX alone: 1.58%).
2. **This is far beyond P908's own kill levels.**
   - P908's identity, with measured markups and volatilities (N 23,
     ρ 0.10), gives a financing drag of **0.74 annual Sharpe**.
   - P908's median pre-financing trend Sharpe was 0.33, and its markup
     for net zero was 2.1% a year.
   - **Measured FTMO financing exceeds the whole of the expected trend
     edge.**
   - Separately, the funded 1-Step must be flat before weekends, and
     Swing "is not offered for the FTMO Challenge: 1-Step".
3. **Commissions are small and fully published.**
   - At a 1-ATR(daily) stop, commission is 0.000 R on index CFDs,
     0.0013 R on gold and silver, 0.005–0.012 R on FX, and 0.04–0.05 R on
     crypto.
   - Crypto commission alone exceeds P909's 0.03 R line.
4. **The cost that matters for intraday trading, the spread plus
   slippage, is UNOBSERVED.**
   - It cannot be read from the published table and needs a live
     terminal.
   - Instead of guessing it, the table gives the **break-even round-trip
     spread**: the spread at which commission plus spread reaches 0.03 R
     or 0.06 R at a 1-ATR stop. Any later free-trial reading can be
     checked against it directly.

## Per-instrument results (25)

Swaps are annual rates as a share of notional (+ means a credit).
Markup m = −(L+S)/2. The R columns use a stop of 1 × ATR20. A strategy
whose stop is k × ATR divides them by k. Break-even spreads are in price
units.

| symbol | class | comm RT $/lot | swap long %/yr | swap short %/yr | markup %/yr | vol | ATR20 | comm R @1ATR | swap R/night long | short | BE spread 0.03R | BE 0.06R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EUR/USD | Forex | 5.00 | -2.78 | +0.10 | **1.34** | 0.055 | 0.006567 | 0.0076 | -0.0130 | +0.0005 | 0.000147 | 0.000344 |
| GBP/USD | Forex | 5.00 | -1.78 | -1.18 | **1.48** | 0.064 | 0.007327 | 0.0068 | -0.0088 | -0.0058 | 0.0001698 | 0.0003896 |
| USD/JPY | Forex | 5.00 | +0.59 | -4.04 | **1.72** | 0.077 | 1.181 | 0.0067 | +0.0022 | -0.0148 | 0.02753 | 0.06296 |
| AUD/USD | Forex | 5.00 | -1.46 | -3.36 | **2.41** | 0.083 | 0.004775 | 0.0105 | -0.0058 | -0.0134 | 9.324e-05 | 0.0002365 |
| USD/CAD | Forex | 5.00 | +0.27 | -3.09 | **1.41** | 0.043 | 0.00605 | 0.0117 | +0.0017 | -0.0199 | 0.0001104 | 0.0002919 |
| USD/CHF | Forex | 5.00 | +0.87 | -5.97 | **2.55** | 0.071 | 0.005089 | 0.0082 | +0.0039 | -0.0267 | 0.0001112 | 0.0002638 |
| NZD/USD | Forex | 5.00 | -2.83 | -0.01 | **1.42** | 0.085 | 0.004091 | 0.0122 | -0.0107 | -0.0000 | 7.273e-05 | 0.0001955 |
| EUR/JPY | Forex | 5.00 | +0.34 | -2.47 | **1.06** | 0.063 | 1.427 | 0.0055 | +0.0012 | -0.0084 | 0.03492 | 0.07772 |
| EUR/GBP | Forex | 5.00 | -2.70 | -0.06 | **1.38** | 0.034 | 0.003113 | 0.0121 | -0.0201 | -0.0004 | 5.562e-05 | 0.000149 |
| GBP/JPY | Forex | 5.00 | +0.53 | -3.72 | **1.60** | 0.069 | 1.508 | 0.0052 | +0.0020 | -0.0141 | 0.03735 | 0.08259 |
| XAU/USD | Metals CFD | 11.60 | -5.49 | -0.37 | **2.93** | 0.292 | 87.89 | 0.0013 | -0.0072 | -0.0005 | 2.521 | 5.158 |
| XAG/USD | Metals CFD | 8.33 | -8.81 | +0.19 | **4.31** | 0.694 | 1.234 | 0.0013 | -0.0118 | +0.0003 | 0.03536 | 0.07239 |
| US500.cash | Cash CFD | 0.00 | -4.18 | -3.75 | **3.97** | 0.131 | 70.83 | 0.0000 | -0.0126 | -0.0113 | 2.125 | 4.25 |
| US100.cash | Cash CFD | 0.00 | -8.36 | +0.35 | **4.00** | 0.200 | 398.9 | 0.0000 | -0.0176 | +0.0007 | 11.97 | 23.94 |
| US30.cash | Cash CFD | 0.00 | -4.28 | -3.60 | **3.94** | 0.128 | 506.1 | 0.0000 | -0.0119 | -0.0100 | 15.18 | 30.36 |
| US2000.cash | Cash CFD | 0.00 | -5.89 | -2.01 | **3.95** | 0.187 | 35.08 | 0.0000 | -0.0129 | -0.0044 | 1.052 | 2.105 |
| GER40.cash | Cash CFD | 0.00 | -6.61 | -0.07 | **3.34** | 0.160 | 304.3 | 0.0000 | -0.0148 | -0.0001 | 9.129 | 18.26 |
| EU50.cash | Cash CFD | 0.00 | -6.59 | -0.07 | **3.33** | 0.155 | 76.98 | 0.0000 | -0.0144 | -0.0001 | 2.309 | 4.619 |
| UK100.cash | Cash CFD | 0.00 | -8.26 | +0.38 | **3.94** | 0.116 | 107.9 | 0.0000 | -0.0219 | +0.0010 | 3.237 | 6.475 |
| JP225.cash | Cash CFD | 0.00 | -5.04 | -1.68 | **3.36** | 0.289 | 1174 | 0.0000 | -0.0080 | -0.0027 | 35.22 | 70.43 |
| AUS200.cash | Cash CFD | 0.00 | -9.33 | +0.64 | **4.35** | 0.124 | 69.36 | 0.0000 | -0.0321 | +0.0022 | 2.081 | 4.162 |
| USOIL.cash | Cash CFD | 0.00 | +19.95 | -90.32 | **35.18** | 0.559 | 4.647 | 0.0000 | +0.0107 | -0.0484 | 0.1394 | 0.2788 |
| UKOIL.cash | Cash CFD | 0.00 | +21.49 | -97.08 | **37.79** | 0.551 | 4.696 | 0.0000 | +0.0130 | -0.0587 | 0.1409 | 0.2818 |
| BTCUSD | Crypto CFD | 106.35 | -30.00 | -30.00 | **30.00** | 0.451 | 2145 | 0.0496 | -0.0313 | -0.0313 | -42 | 22.35 |
| ETHUSD | Crypto CFD | 32.20 | -30.00 | -30.00 | **30.00** | 0.634 | 80.62 | 0.0399 | -0.0253 | -0.0253 | -0.802 | 1.616 |

**Class averages.**

| class | equal-weight markup (% a year) |
|---|---|
| FX | 1.64 |
| Metals | 3.62 |
| Index CFDs (ex oil) | 3.80 (range 3.33–4.35) |
| Oil | 35.2 / 37.8 (LOW CONFIDENCE) |
| Crypto | 30.0 |

## Decision under the preregistered rule

| measure | value | P908 band |
|---|---|---|
| **Primary:** 1/vol-weighted, 23 non-crypto | **2.71%** | **> 1%: terminate trend and all multi-week FTMO families** |
| Excluding oil (low confidence) | 2.19% | > 1% |
| FX only | 1.58% | > 1% |
| Equal weight, non-crypto | 5.69% | > 1% |
| 1/vol, with crypto | 3.15% | > 1% |
| Lowest single instrument (EUR/JPY) | 1.06% | > 1% |

## Robustness and confidence

**Unit convention.**
- The convention is checked on FX, where the implied rate differentials
  are plausible (methodology section).
- If the convention were wrong by a factor of 10, the FX differentials
  would read ±14% or ±0.14%, which is implausible.
- For indices the long and short sides are asymmetric. Every index pays
  on the long side at 4.2–9.3% a year.

**Oil.**
- (L − S)/2 ≈ +55% a year. This is roll, a unit difference or a
  data-entry artefact.
- The decision is the same without oil.

**Published versus charged.**
- These are published rates, and FTMO says swaps are "subject to regular
  changes".
- Whether they are charged as published is UNOBSERVED. A free-trial
  statement over a triple-swap night would settle it.
- Even if the charged rates were **half** the published ones, the
  primary figure would be 1.36%, still over 1%.

**Snapshot.**
- This is one day (2026-10-09), so swap drift is not measured.
- P908 rated "swap rule changes" medium risk.

## What this does and does not establish

**It establishes:**
- FTMO's own published financing on 25 instruments.
- That under P908's frozen rule, multi-week FTMO strategies (trend
  included) are terminated.
- That commissions are not the binding cost for index, metal or FX
  intraday trading.

**It does not establish:**
- Spreads, slippage or fill quality.
- Any execution cost of an actual trade.
- Any edge.
- Whether a specific intraday strategy clears its costs: that needs the
  strategy (Phase 3) and observed spreads.
