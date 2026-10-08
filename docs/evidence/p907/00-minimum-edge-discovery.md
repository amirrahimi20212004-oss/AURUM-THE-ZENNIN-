# P907 — Minimum Edge Discovery

**Run:** 2026-10-08.
**Code:** `apps/core/scripts/research/p907/families.py`.
**Output:** `families.json`.

This is a research-prioritisation milestone. Nothing here is backtested, optimised or newly designed. Every input is **judgement**, recorded per family in `families.py` with its anchor:
- Aurum's own verdicts, P800–P906;
- named literature;
- the P906 venue registry.

The arithmetic that turns those judgements into rankings is exact and reproducible. A 4,000-draw perturbation test (±30% on every input) checks whether the ranking depends on any one judgement.

## 0. Answer first

**Fund diversified trend following** (time-series momentum) on the FTMO CFD universe, targeting FTMO 2-Step (Swing type if weekend holding is needed).

| | value |
|---|---|
| P(reaches +0.02 R net, capital-equivalent) | **0.40** |
| P(reaches +0.05 R net) | **0.01** |
| time to a historical verdict | **~5 months** |
| time to a forward-confirmed verdict (adds 6 months of paper or live cost measurement) | **~11 months** |
| capital value if it reaches +0.02 R (P906 engine, FTMO 2-Step, $1,000 fees / 12 months) | **ECAV ≈ $3,300**, of which **+$1,540** is the edge's own contribution over zero net edge; P(any payout in 12 months) 0.29 |
| capital value if it reaches +0.05 R | ECAV ≈ $7,460 (+$5,690 over zero); P(any payout) 0.40 |
| ranks first under ±30% perturbation of every input | **99.2%** of 4,000 draws; top-three in 100% |

**Three findings drive the ranking.**

1. **Units.** In the prop engine, +x R per trade at one trade a day is a *daily* Sharpe of x. So the targets are annual net Sharpe ratios:

| target (R per trade) | annual net Sharpe |
|---|---|
| +0.01 | 0.16 |
| +0.02 | 0.32 |
| +0.03 | 0.48 |
| +0.05 | 0.79 |

   A net Sharpe of 0.8 after prop-firm costs is rare in the literature for any single family. **+0.05 R is essentially out of reach** (P ≤ 0.03 for every family). **+0.02 R is reachable.**

2. **Risk capacity.** FTMO caps risk at ~1–1.5% per trade *idea*, and correlated symbols count as one idea. A family that trades a few independent ideas a year cannot be sized up to the engine's admissible volatility (1.43% daily ≈ 22.7% a year), however real it is.
   - Turn-of-month (12 ideas a year) reaches about 5% annual volatility; at net Sharpe 0.28 that is **~1.5% a year against a 10% target**.
   - The same holds for P904's surviving H1 signal and the FOMC drift.
   - Multi-market books (trend) and high-turnover families do not hit this ceiling.
   - Capital-equivalent edge = edge × capacity.

3. **Friction kills everything intraday.** P906 measured 0.06 R per trade at the stops an intraday profile implies. That is an annual Sharpe drag of about 0.95 at one trade a day. Every intraday family — ORB, intraday mean reversion, pairs, support/resistance, the P904 flows — needs a gross Sharpe above 1 just to break even. All are killed.
   - Multi-day families pay in **overnight financing** instead. FTMO says swaps follow rates and dividends; index CFD longs cost a few basis points a night.
   - That is cheap for a trend position held for weeks against a large move, and fatal for a one-night overnight-drift trade.

## 1. Surviving research leads (Phase 1)

Holding classes:
- **I** = intraday, possible at any venue;
- **O** = overnight, FTMO CFD only;
- **W** = needs weekend holding, FTMO Swing only (a funded Standard account must close before the weekend).

FTMO Futures is also flat-by-close.

| id | family | origin / status | mechanism | holding (class) | turnover / yr | friction class | P(effect real today) |
|---|---|---|---|---|---|---|---|
| TREND | diversified trend following (TSMOM) | P902 #1; untested by Aurum | under-reaction then herding; hedgers and slow institutions pay; crisis convexity | weeks–months (W) | ~150 | LOW (financing HIGH) | 0.85 |
| MR_D | daily index mean reversion, 1–5-day holds | P902 equity MR, index form | liquidity provision after sharp falls | 1–5 days (O) | ~80 | MEDIUM | 0.45 |
| XSMOM | cross-asset / dual momentum, index rotation | P902 #8/#16 | cross-sectional momentum | 1 month (W) | ~24 | LOW | 0.60 |
| TOM | turn-of-month seasonality | P902 seasonality; untested | month-end cash inflows | 4 days (W) | 12 | LOW | 0.60 |
| H1 | month-end balanced-fund rebalancing | P904 H1, FAIL (registered), consistent sign | equity–bond rebalancing at month end | 3–5 days (W) | 12 | LOW | 0.50 |
| FXCARRY | FX carry (+ momentum) | P902 #6/#10 | UIP failure; crash premium | months (W) | ~24 | HIGH (swap markup) | 0.70 |
| CMDMOM | commodity momentum / COT hedging pressure | P902 #9/#18 | inventory shocks; insurance | weeks–months (W) | ~40 | MEDIUM | 0.50 |
| CRYPTO | crypto trend / momentum (CFD) | P902 #21/#24 | retail herding | days–weeks (W) | ~60 | HIGH | 0.50 |
| OVN | overnight equity drift | P902 seasonality | equity premium earned overnight | 1 night (O) | 252 | HIGH (nightly financing) | 0.60 |
| FOMC | pre-FOMC drift | P826 exclusion | policy-risk premium | 24 h (O) | 8 | LOW | 0.30 |
| VALUE | index/commodity value, macro momentum, multifactor | P902 #11/#15/#20/#40 | long-horizon reversal | months–years (W) | ~6 | LOW | 0.60 |
| TERM | futures term structure / roll / calendar | P902 (removed) | storage, convenience, hedging premia | weeks (W) | ~24 | MEDIUM | 0.70 (but **no venue**) |
| MR_ID | intraday mean reversion / gap fade | P902 #17; P834 mirror null | gaps overshoot in thin liquidity | minutes–hours (I) | ~250 | EXTREME | 0.35 |
| PAIRS | pairs / RV (ES-NQ, GC-SI) | P902 #19/#43 | relative mispricing | hours–days (I) | ~100 | HIGH | 0.30 |
| FLOWS | LETF / gamma / vol-control / CTA / OPEX / month-end liquidity | **P904: all FAIL; A1 contradicted** | mechanical hedging flows | intraday (I) | ~150 | MEDIUM | 0.12 |
| ORB | opening-range breakout | **P834 verdict A** | auction imbalance continuation | hours (I) | ~250 | HIGH | 0.10 |
| SR_LEVELS | support / resistance | P902 #22 | resting-order clustering | minutes (I) | ~250 | EXTREME | 0.20 |
| VOLTGT | volatility targeting (overlay, not a return source) | P902 #4; P904 D1 flow FAIL | volatility forecastable, returns not | host's | — | LOW | 0.55 |

**Required data, by family:**
- **TREND:** daily continuous futures/CFD history for ~25 markets, 1990–2026 (~$400).
- **MR_D, TOM, XSMOM, OVN:** free daily index history.
- **H1:** SPY/TLT 2002–07 (never examined) plus international pairs.
- **TERM:** full futures curves (~$1,500), which Aurum does not hold.

## 2. Edge target analysis (Phase 2)

Net Sharpe given that the effect is real ~ N(μ, sd), after venue costs. Two probability sets:
- **edge:** P(edge real) × P(net Sharpe ≥ target);
- **capital-equivalent:** the same, with μ and sd scaled by risk capacity (section 0, point 2).

| id | μ net Sharpe (sd) | capacity | P(+0.01) | P(+0.02) | P(+0.03) | P(+0.05) | capital-eq. P(+0.01 / +0.02 / +0.03 / +0.05) |
|---|---|---|---|---|---|---|---|
| TREND | 0.30 (0.20) | 1.00 | 0.65 | **0.40** | 0.16 | 0.01 | 0.65 / **0.40** / 0.16 / 0.01 |
| MR_D | 0.25 (0.30) | 0.69 | 0.28 | 0.18 | 0.10 | 0.02 | 0.24 / 0.11 / 0.03 / 0.00 |
| XSMOM | 0.20 (0.20) | 0.70 | 0.35 | 0.17 | 0.05 | 0.00 | 0.27 / 0.06 / 0.00 / 0.00 |
| TOM | 0.28 (0.20) | 0.22 | 0.44 | 0.26 | 0.10 | 0.00 | 0.01 / **0.00** / 0.00 / 0.00 |
| H1 | 0.37 (0.25) | 0.22 | 0.40 | 0.29 | 0.17 | 0.02 | 0.04 / **0.00** / 0.00 / 0.00 |
| FXCARRY | 0.12 (0.25) | 0.70 | 0.31 | 0.15 | 0.05 | 0.00 | 0.23 / 0.06 / 0.01 / 0.00 |
| CMDMOM | 0.15 (0.25) | 0.60 | 0.24 | 0.13 | 0.05 | 0.00 | 0.16 / 0.03 / 0.00 / 0.00 |
| CRYPTO | 0.15 (0.40) | 0.80 | 0.25 | 0.17 | 0.10 | 0.03 | 0.23 / 0.13 / 0.07 / 0.01 |
| OVN | 0.02 (0.25) | 1.00 | 0.17 | 0.07 | 0.02 | 0.00 | same |
| TERM | 0.25 (0.25) | 0.70 | 0.45 | 0.28 | 0.13 | 0.01 | no venue |
| VALUE | 0.15 (0.20) | 0.30 | 0.29 | 0.12 | 0.03 | 0.00 | 0.02 / 0.00 / 0.00 / 0.00 |
| FOMC | 0.12 (0.20) | 0.18 | 0.13 | 0.05 | 0.01 | 0.00 | 0.00 |
| MR_ID | −0.10 (0.35) | 1.00 | 0.08 | 0.04 | 0.02 | 0.00 | same |
| PAIRS | 0.00 (0.25) | 1.00 | 0.08 | 0.03 | 0.01 | 0.00 | same |
| FLOWS | −0.05 (0.20) | 1.00 | 0.02 | 0.00 | 0.00 | 0.00 | same |
| ORB | −0.30 (0.25) | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | same |
| SR_LEVELS | −0.35 (0.25) | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | same |
| VOLTGT (overlay) | +0.06 uplift (0.08) | — | 0.06 | 0.00 | 0.00 | 0.00 | — |

## 3. Friction survivability (Phase 3)

| id | class | spread | commission | slippage | execution | financing | Sharpe drag | **P(survives execution)** |
|---|---|---|---|---|---|---|---|---|
| TREND | LOW | LOW | LOW | LOW | LOW | HIGH (weeks of index longs, FX markups) | 0.15 | **0.93** |
| H1 | LOW | LOW | LOW | LOW | LOW | MEDIUM | 0.08 | 0.93 |
| TOM | LOW | LOW | LOW | LOW | LOW | MEDIUM | 0.06 | 0.92 |
| XSMOM | LOW | LOW | LOW | LOW | LOW | MEDIUM | 0.08 | 0.84 |
| TERM | MEDIUM | MEDIUM | LOW | LOW | MEDIUM | absorbed by the CFD roll | 0.15 | 0.84 |
| MR_D | MEDIUM | MEDIUM | LOW | MEDIUM | MEDIUM | MEDIUM | 0.22 | 0.80 |
| VOLTGT | LOW | — | — | — | — | — | 0.02 | 0.77 |
| VALUE | LOW | LOW | LOW | LOW | LOW | HIGH | 0.05 | 0.77 |
| CMDMOM | MEDIUM | MEDIUM | LOW | LOW | LOW | HIGH | 0.12 | 0.73 |
| FOMC | LOW | LOW | LOW | LOW | LOW | LOW | 0.04 | 0.73 |
| FXCARRY | HIGH | LOW | LOW | LOW | LOW | **EXTREME** (swap markup ≈ the rate differential) | 0.28 | 0.68 |
| CRYPTO | HIGH | HIGH | MEDIUM | MEDIUM | MEDIUM | EXTREME (unverified) | 0.50 | 0.65 |
| OVN | HIGH | MEDIUM | LOW | LOW | LOW | **EXTREME** (every night; triple on Wednesday) | 0.58 | 0.53 |
| PAIRS | HIGH | HIGH | HIGH | MEDIUM | HIGH | — | 0.30 | 0.50 |
| FLOWS | MEDIUM | MEDIUM | MEDIUM | MEDIUM | MEDIUM | — | 0.15 | 0.40 |
| MR_ID | **EXTREME** | EXTREME | HIGH | HIGH | EXTREME | — | 0.60 | 0.39 |
| ORB | HIGH | HIGH | MEDIUM | HIGH | HIGH | — | 0.50 | 0.12 |
| SR_LEVELS | **EXTREME** | EXTREME | HIGH | HIGH | HIGH | — | 0.60 | 0.08 |

The intraday drag comes from P906's measured 0.06 R per trade: at one trade a day, that is a Sharpe drag of 0.95. Families with wide stops and weeks-long holds pay almost no per-trade friction, which is why they survive.

## 4. Validation feasibility (Phase 4)

Power = P(a one-sided 5% test on Aurum's untouched years detects the family's expected net Sharpe).

| id | years of untouched evidence | power at μ | years for 80% power at μ | years for 80% power at +0.02 R | data cost | engineering (1–5) | months | Cost / Duration / Difficulty scores (0–10) |
|---|---|---|---|---|---|---|---|---|
| TREND | 35 | **0.55** | 69 | 62 | $400 | 3 | 5 | 5.0 / 6.0 / 4.5 |
| TOM | 40 | 0.55 | 79 | 62 | $0 | 1 | 1 | 1.0 / 1.2 / 4.5 |
| TERM | 25 | 0.35 | 99 | 62 | $1,500 | 4 | 6 | 10 / 7.2 / 6.5 |
| MR_D | 20 | 0.30 | 99 | 62 | $0 | 2 | 3 | 2.0 / 3.6 / 7.0 |
| XSMOM | 30 | 0.29 | 155 | 62 | $0 | 2 | 3 | 2.0 / 3.6 / 7.1 |
| H1 | 8 (2002–07 + international) | 0.27 | 45 | 62 | $100 | 2 | 2 | 2.5 / 2.4 / 7.3 |
| CMDMOM | 25 | 0.19 | 275 | 62 | $200 | 3 | 4 | 4.0 / 4.8 / 8.1 |
| FXCARRY | 30 | 0.16 | 430 | 62 | $0 | 2 | 3 | 2.0 / 3.6 / 8.4 |
| VALUE | 15 | 0.14 | 275 | 62 | $1,000 | 5 | 9 | 10 / 10 / 8.6 |
| FOMC | 12 | 0.11 | 430 | 62 | $0 | 1 | 1 | 1.0 / 1.2 / 8.9 |
| CRYPTO | 8 | 0.11 | 275 | 62 | $0 | 2 | 2 | 2.0 / 2.4 / 8.9 |
| OVN, MR_ID, PAIRS, FLOWS, ORB, SR_LEVELS | ≤ 25 | ≤ 0.06 | — | 62 | — | — | — | difficulty 9.4–9.5 |

**The decisive fact.** At one test, a +0.02 R edge (annual Sharpe 0.32) needs **62 years** of untouched data for 80% power. No single-family test Aurum can run will *prove* a +0.02 R edge.

- Validation of a small edge must therefore be **confirmation of a mechanism already established in the literature on other data**, plus **measurement of Aurum's own net costs**.
- That favours families with century-long independent evidence (trend; turn-of-month) over Aurum-native discoveries (H1, ORB). For the latter, Aurum is the only evidence.

## 5. Capital-acquisition fit (Phase 5)

Venue fit is the geometric mean of five components:
- payout frequency;
- drawdown compatibility;
- consistency compatibility, scaled by how strict the venue's rule is;
- challenge speed;
- a hard holding gate.

Futures firms and FTMO Futures are flat-by-close, so the holding gate is 0 there for every O and W family. P(fit) = best venue fit × risk capacity.

| id | FTMO 1-Step | FTMO 2-Step | FN Flex | Topstep | FN Direct | capacity | **P(fit)** |
|---|---|---|---|---|---|---|---|
| TREND | 0.48 | **0.51** | 0 | 0 | 0 | 1.00 | **0.51** |
| MR_D | 0.77 | 0.78 | 0 | 0 | 0 | 0.69 | 0.54 |
| XSMOM | 0.42 | 0.45 | 0 | 0 | 0 | 0.70 | 0.31 |
| TOM | 0.57 | 0.60 | 0 | 0 | 0 | 0.22 | 0.13 |
| H1 | 0.57 | 0.60 | 0 | 0 | 0 | 0.22 | 0.13 |
| FXCARRY | 0.43 | 0.45 | 0 | 0 | 0 | 0.70 | 0.31 |
| CRYPTO | 0.50 | 0.54 | 0 | 0 | 0 | 0.80 | 0.43 |
| OVN | 0.71 | 0.74 | 0 | 0 | 0 | 1.00 | 0.74 |
| MR_ID / PAIRS / ORB / FLOWS / SR | 0.75–0.87 | 0.78–0.87 | 0.76–0.86 | 0.77–0.86 | 0.74–0.85 | 1.00 | 0.78–0.87 |
| TERM | 0 | 0 | 0 | 0 | 0 | — | 0 |

Every intraday family fits the venues well and dies on friction. Every multi-day family survives friction and can only be traded at FTMO's CFD accounts. **The capital architecture that P905/P906 ranked best for futures is unusable by every family that survives friction.**

Component detail, trend: payout frequency 0.3 (lumpy, long flat spells); drawdown 0.5; consistency 0.4 (positive skew; FTMO 1-Step's best-day rule binds, 2-Step has none); challenge speed 0.4; weekend gate 0.6 (Swing type).

## 6. Expected Research Value (Phase 6)

ERV = P(exists) × P(survives friction) × P(validates) × P(fits capital architecture).

| rank | id | ERV | ERV at +0.02 R (capital-eq. P × power at 0.02 × venue fit) |
|---|---|---|---|
| 1 | **TREND** | **0.225** | **0.120** |
| 2 | MR_D | 0.058 | 0.035 |
| 3 | XSMOM | 0.046 | 0.015 |
| 4 | TOM | 0.040 | 0.000 |
| 5 | FXCARRY | 0.024 | 0.015 |
| 6 | CMDMOM | 0.020 | 0.007 |
| 7 | H1 | 0.017 | 0.000 |
| 8 | CRYPTO | 0.015 | 0.016 |
| 9 | OVN | 0.014 | 0.025 |
| 10 | MR_ID | 0.006 | 0.009 |
| 11 | PAIRS | 0.006 | 0.006 |
| 12 | VALUE | 0.005 | 0.000 |
| 13 | FOMC | 0.002 | 0.000 |
| 14 | FLOWS | 0.002 | 0.001 |
| 15 | SR_LEVELS | 0.001 | 0.000 |
| 16 | ORB | 0.001 | 0.000 |
| 17 | TERM | 0.000 | 0.000 |
| overlay | VOLTGT | 0.033 | — |

**Robustness.** Every input was perturbed by ±30% (4,000 draws):

| family | ranked #1 | in top three |
|---|---|---|
| TREND | **99.2%** | 100% |
| MR_D | 0.7% | 83% |
| XSMOM | — | 64% |
| TOM | — | 43% |

The ranking at the top does not hinge on any one judgement.

## 7. Kill low-value directions (Phase 7)

Rule: terminate a family whose ERV is below 25% of the best (0.056).

| id | why abandon | evidence that killed it | what would resurrect it |
|---|---|---|---|
| ORB | null after the look-ahead fix | P834 verdict A; +0.027–0.034 R bar-resolution look-ahead ≥ the whole panel | a tick-level re-test showing a positive edge net of 0.06 R friction |
| FLOWS (A1, B1, D1, F1, I1, H2) | all FAIL; A1 contradicted | P904: the same close-window continuation in GLD/TLT where no LETF flow exists; absent in the tradable futures | a dealer-positioning dataset that predicts *sign*, tested out of sample |
| MR_ID, PAIRS, SR_LEVELS | friction | P906: 0.06 R per trade ≈ 0.95 Sharpe drag | measured friction ≤ 0.02 R per trade at the needed stops (P908) |
| OVN | financing ≈ the effect | 1-night FTMO financing (~2–3 bp, triple Wednesday) vs a ~3 bp mean overnight return | a venue that pays no financing and allows overnight futures |
| TOM, H1, FOMC | **risk capacity**: probably real, cannot be sized | 12 (or 8) independent ideas a year under a 1–1.5% per-idea cap ≈ 5% annual volatility → ~1.5% a year | a venue allowing larger per-event risk, or use as a *timing component inside the trend book* |
| XSMOM | slow, few markets | 0.06 capital-equivalent P(+0.02) | folded into the trend book as its cross-sectional leg |
| FXCARRY | swap markup | FTMO CFD financing ≈ the rate differential | verified swap rates showing markup < 0.5%/yr |
| CMDMOM | few commodities, weak power | 0.03 capital-equivalent P(+0.02) | folded into the trend book |
| CRYPTO | costs unverified and high; 8 years of data | power 0.11 | verified crypto CFD financing < 5%/yr |
| VALUE | horizon far beyond payout windows | capacity 0.3; 9-month build | none at prop |
| TERM | no venue | futures prop is intraday-only; FTMO CFDs net the roll into financing | an overnight-allowed futures prop product |

MR_D (0.058) survives the rule by a hair, as the only credible second line. VOLTGT is kept as an overlay on the funded family, not as a family.

## 8. Top 10 research targets (Phase 8)

| # | target | mechanism | expected net edge (R/trade, capital-eq.) | validation difficulty (0–10) | capital fit (P) | P(success = ≥ +0.02 R) |
|---|---|---|---|---|---|---|
| 1 | **Diversified trend following, FTMO CFD** | under-reaction, herding, hedging demand | **+0.019** | 4.5 | 0.51 | **0.40** |
| 2 | Daily index mean reversion, 1–5 days, FTMO | liquidity provision after falls | +0.011 | 7.0 | 0.54 | 0.11 |
| 3 | Cross-asset / dual momentum (fold into #1) | XS momentum | +0.009 | 7.1 | 0.31 | 0.06 |
| 4 | Turn-of-month (as a timing component of #1) | month-end inflows | +0.004 | 4.5 | 0.13 | 0.00 standalone |
| 5 | Vol-targeting overlay (on #1) | volatility forecastability | +0.004 uplift | 9.1 | 0.82 | n/a (overlay) |
| 6 | FX carry (if swap markup verified small) | UIP failure | +0.005 | 8.4 | 0.31 | 0.06 |
| 7 | Commodity momentum / COT (fold into #1) | inventory shocks | +0.006 | 8.1 | 0.29 | 0.03 |
| 8 | H1 month-end rebalancing (component, not standalone) | balanced-fund rebalancing | +0.005 | 7.3 | 0.13 | 0.00 standalone |
| 9 | Crypto trend (if costs verified) | retail herding | +0.008 | 8.9 | 0.43 | 0.13 |
| 10 | Overnight drift (if a no-financing overnight venue appears) | overnight premium | +0.001 | 9.4 | 0.74 | 0.07 |

Expected net edge = μ × capacity / √252.

**Targets 3, 4, 7 and 8 have more value inside #1 than alone.** A trend book that adds cross-sectional and turn-of-month legs on the same FTMO account raises its Sharpe by diversification, √K/√(1+(K−1)ρ) per P905, without adding a research programme.

## Final question

> If Aurum's only objective is generating research capital as quickly as possible, and only ONE research direction can be funded, which?

1. **Best direction: diversified trend following (time-series momentum) on FTMO's CFD universe, for FTMO 2-Step.**
   - **Design:** volatility-targeted, at most 1–1.5% risk per independent idea.
   - **Weekend holding:** use the Swing account type, or flatten on Friday and re-enter on Monday, which adds about 0.05 Sharpe of drag.
2. **Why it beats every alternative:**
   - **Most likely to exist (0.85).** It has a century of independent evidence across 67 markets (Hurst-Ooi-Pedersen; Moskowitz-Ooi-Pedersen), so Aurum confirms rather than discovers.
   - **Survives friction (0.93).** Weeks-long holds and wide stops make per-trade friction negligible. Financing is the cost to measure.
   - **The only family with full risk capacity.** Many independent ideas at once let it run the engine's volatility without any single oversized trade, so it complies with every conduct clause P906 quoted.
   - **The only family on top in 99% of perturbed worlds.**
   - **Everything that fits the futures venues dies on friction**, and everything that survives friction except trend is too infrequent to size.
3. **P(reaches +0.02 R net): 0.40.**
4. **P(reaches +0.05 R net): 0.01.** Do not plan on it.
5. **Time to validate:**
   - **~5 months to a historical verdict:**
     - data purchase and an engineering build of the CFD universe, 2 months;
     - measured FTMO financing and spreads per instrument, 1 month;
     - a pre-registered replication 1990–2026 with no parameter search, using literature-standard lookbacks, 2 months.
   - **~11 months to a forward-confirmed verdict**, adding 6 months of paper or live cost measurement.
   - **Power caveat:** at μ 0.30 the historical test has only 0.55 power (69 years needed for 0.80). The verdict therefore rests on the literature prior plus Aurum's own cost measurement, not on Aurum's p-value alone.
6. **Capital-acquisition value if successful** (P906 engine, FTMO 2-Step, admissible sizing, $1,000 of fees, 12 months; i.i.d. daily stream):

| net edge | ECAV | the edge's own contribution over zero net edge | P(any payout in 12 months) | P(net loss) |
|---|---|---|---|---|
| +0.02 R | $3,311 | +$1,542 | 0.29 | 0.72 |
| +0.05 R | $7,458 | +$5,688 | 0.40 | 0.60 |

   Optimism to discount:
   - The engine's stream is i.i.d.; trend's is autocorrelated, positively skewed and has multi-month flat spells. That **lowers** pass speed and P(payout).
   - P906's conduct and delay penalties are not included here.

   A realistic reading is **$1,000–2,500 of ECAV per $1,000 of fees at +0.02 R**, rising with the number of accounts (P905: about linear).

**What would change the answer:**
- **Weekend holding:** if FTMO Swing is unavailable or materially more expensive, trend pays a Friday-flat drag. MR_D (no weekend holding needed) becomes competitive.
- **Financing:** if measured index-CFD financing exceeds about 6%/yr, trend's net Sharpe drops by roughly 0.1 and its P(+0.02 R) falls toward 0.25.

## Limits

- All family inputs are judgement anchored to literature and to Aurum's verdicts. The perturbation test bounds their influence on the ranking, not their accuracy.
- FTMO swap rates were not read (the instrument tables are inside the client area). Financing drags are ASSUMED ranges.
- "Capital-equivalent edge" approximates the barrier effect of lower deployable volatility as a proportional scaling of drift.
- The capital values reuse P906's i.i.d. Bernoulli engine; no trend-shaped stream was simulated, by the brief's no-backtest rule.
