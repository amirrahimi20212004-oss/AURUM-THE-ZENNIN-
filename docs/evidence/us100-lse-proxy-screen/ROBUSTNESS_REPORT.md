# LSE proxy robustness and falsification (2026-10-13)

The test plan was declared before any LSE result (the first version of this file, kept in `LSE_EXPERIMENT_DECLARATION.md`).

**How the verdicts are built:**
- The §7 verdict from the frozen protocol is primary.
- The tests below can only **downgrade** a CANDIDATE, never upgrade anything.
- **No configuration reached CANDIDATE in any experiment**, so no downgrade was needed. The tests are reported as evidence on their own terms.

Source data: `e_lse2_results.json` and `e_lse1b_results.json`, key `robustness`.

## Per-configuration verdicts

| config | E-LSE-2 (`NQ.F` bars, assumed costs; PROVISIONAL) | E-LSE-1 (`NAS100/USD` ticks, as declared) | E-LSE-1b (`NAS100/USD` ticks, PROVISIONAL) |
|---|---|---|---|
| P0 | REJECTED | stopped (integrity) | REJECTED |
| P1 | REJECTED | stopped | REJECTED |
| P2 | REJECTED | stopped | REJECTED |
| P3 | REJECTED | stopped | REJECTED |
| P4 | REJECTED | stopped | REJECTED |
| P5 | REJECTED | stopped | REJECTED |

"REJECTED" here means the exact §7 string, `REJECTED AS A CFD PROXY — DO NOT BUY CME DATA FOR THIS HYPOTHESIS YET`, because base-cost net was ≤ 0.

## 1. Untouched holdout / late period

| P0 base, net points | E-LSE-2 | E-LSE-1b |
|---|---|---|
| discovery (2016–2021) / early (May 2026) | -2,410 | +117 |
| validation (2022–2023) | -1,220 | n/a |
| holdout (2024 → 2026-09) / late (Jun–Sep 2026) | -1,114 | -616 |

Every configuration is negative in the E-LSE-2 holdout, and every configuration is negative in the E-LSE-1b late period.

## 2. Costs: before and after

- **E-LSE-2:**
  - P0 is negative **with zero cost** (−3,772 points). With costs: −4,744 at base, −5,092 at 1.25× base, and −13,439 at MNQ-retail.
  - The result does not depend on the assumed cost.
- **E-LSE-1b:**
  - P0 gross is **+62** points over 193 trades. Observed spread and execution cost **560** points, giving a net of −499.
  - At 1.25× the observed spread (each side worse by 12.5%) net is −809; at 1.5× (W25) it is −880.
  - In other words, the small gross movement is far smaller than the cost of crossing the quoted spread twice.

## 3. Years and regimes (P0 base, net points)

- **E-LSE-2 by year:** 2016 −181, 2017 −213, 2018 −418, 2019 −262, 2020 −288, 2021 −1,048, 2022 −986, 2023 −234, 2024 −903, **2025 +258**, 2026 −469. That is **10 of 11 years negative**.

| Regime | E-LSE-2 | E-LSE-1b |
|---|---|---|
| `V` tercile: low / mid / high | −774 / −1,405 / −2,565 | −126 / −1 / −371 |
| Trend vs range day (\|close − open\| / range ≥ 0.5, **known only after the close**) | trend −6,396 / range +1,652 | trend −513 / range +15 |

The trend-vs-range split is the expected failure mode of a reversion entry: it loses on trend days. The day type cannot be known in advance, so the split cannot be traded.

## 4. Dependence on unusual trades

| P0 base | E-LSE-2 | E-LSE-1b |
|---|---|---|
| net | -4,744 | -499 |
| without the best 5 trades | -5,406 | -799 |
| without the best 5 days | -5,454 | -1,112 |
| best week | 2026-W10, +275 | 2026-W31, +300 |
| best day | 2025-03-07, +149 | 2026-07-30, +154 |

## 5. Parameter sensitivity (frozen P1–P5 only; nothing new was searched)

- **No configuration** is positive at base cost in either experiment (0 of 6 each).
- Raising the reward ratio (P1 at r = 1.5, P2 at r = 2.0) makes results **worse** in both experiments.
- Trading more often (P4, M = 10) roughly doubles the loss.

## 6. Bootstrap uncertainty

The method is a stationary block bootstrap of daily net, with block length 5 and 10,000 resamples. The table shows the probability that the mean daily net is ≤ 0.

| | P0 | P1 | P2 | P3 | P4 | P5 |
|---|---|---|---|---|---|---|
| E-LSE-2 | 0.9997 | 0.9998 | 0.996 | 0.997 | 1.000 | 0.9993 |
| E-LSE-1b | 0.847 | 0.915 | 0.998 | 0.909 | 0.877 | 0.976 |

E-LSE-2 is decisively negative. E-LSE-1b is negative in expectation, but its 65-session sample is short.

## 7. Multiple testing

- The Holm correction across the 6 configurations gives an adjusted p = 1.0 for every configuration in both experiments.
- Nothing is close to significance, so there is no "best of 6" survivor to correct for.

## 8. Null strategies (P0, base cost)

| | E-LSE-2 | E-LSE-1b |
|---|---|---|
| P0 actual net | -4,744 | -499 |
| **N1 random timing** (same entries per session, random minute and direction, same stop, target and costs; 1,000 runs): mean / 95th percentile | -1,893 / +419 | -450 / +311 |
| share of N1 runs at or above P0 | **97.9%** | **54%** |
| **N2 reversed direction** (the same entries traded the other way) | +567 | -480 |
| N3 always flat | 0 | 0 |

- **E-LSE-2:** P0 does **worse than 97.9% of random-timing strategies**. Its signals are worse than coin-flip entries. The reversed-direction net is +567, but that is only 0.1 points per trade at assumed costs and does not survive any realistic cost. It was not a declared hypothesis and is **not** a finding.
- **E-LSE-1b:** P0 is **indistinguishable from random entry**.

## 9. Stability

| P0 base, net points | first half of sessions | second half |
|---|---|---|
| E-LSE-2 | -1,543 | -3,200 |
| E-LSE-1b | +215 | -713 |

## What the evidence establishes, and what it does not

**Established on LSE data:**
- **E-LSE-2:** on 10 years of `NQ.F` 1-minute bars (1,982 sessions), the frozen session fair-price reversion rules **lose money before costs**, in every configuration, every period, and 10 of 11 years. They do worse than random timing. Bar resolution and the assumed costs do not drive the result.
- **E-LSE-1b:** on about 5 months of observed vendor bid/ask quotes (65 sessions), the rules are **net negative in all configurations**. The gross price movement captured, if any, is about 0.3 points per trade, an order of magnitude smaller than the observed round-trip quote cost.

**Not established:**
- **The FTMO US100.cash result:** different broker quotes and spreads. That run is still pending on the Mac.
- **MNQ contract-level behaviour:** `NQ.F` is a continuous ticker with an undocumented vendor roll, and its fills here are modelled, not observed.
- **Anything about prop-firm payouts.**
- **Weaknesses in the evidence itself:**
  - E-LSE-1 as declared is **stopped**, and the tick evidence rests on E-LSE-1b with two relaxed hard stops.
  - E-LSE-1b is short (5 months).
  - E-LSE-2 uses trade bars as a stand-in for the protocol's bid bars.
