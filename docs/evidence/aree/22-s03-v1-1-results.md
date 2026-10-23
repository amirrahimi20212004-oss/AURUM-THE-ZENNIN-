# AREE S03 v1.1 — Results (ONE exploratory run; EXPLORATORY evidence only)

> **ERRATUM (2026-10-23, `26`).** The §1 interval [−0.10, +0.39] is in
> reversal-magnitude coordinates (−ρ). The **signed** 95% CI for ρ is
> **[−0.386, +0.100]**, which contains ρ̂ = −0.143. The one-sided bound
> 0.347 is a magnitude; signed, it reads ρ ≥ −0.347. Every other number
> and every conclusion is verified unchanged in `26`. The original text
> below is kept as published.

**Run:** 2026-10-23, once, under owner Decision A.
- Runner `s03_month_end_v1_1.py` (sha `a9cefec6…`).
- Amendment `21` (sha `d676e1b8…`), committed **before** the run at
  `ee06b7f`.
- v1 preregistration `95484c13…` unchanged.
- Output `s03_v1_1_results.json`.

**No variant was re-run, nothing was optimised, and no holdout was
unlocked.**

## 0. Integrity

- **Causality audit (re-run inside `run`):** 3,577 days, **0
  violations**. This is identical to the frozen v1 audit.
- **Inputs:** all 48 files matched the pinned manifest, and no fetch
  occurred.
- **guard2:** every read was allowed at an EXPLORATORY ceiling.
- **Events:** ES 79 month-ends and 1,022 control days; NQ 77 and 1,019.
  Both exactly as predicted by the final audit (`17` §6).

## 1. Primary effect (claim A1, ES.F, 2016-06 → 2022)

y = the ES 15:00–15:59 ET return on the month's last session.
x = the SPY − TLT month-to-date total-return drift to d−1. The
hypothesis is a reversal (β < 0).

| statistic | value |
|---|---|
| β̂ (Newey–West HAC, lag 3) | **−0.0104** (SE 0.0090) |
| ρ̂ | **−0.143**: the hypothesised sign, near the 0.15 design target |
| t | −1.15 |
| one-sided p | 0.125 |
| **Holm (k = 2) p** | **0.249** |
| 95% CI, reversal magnitude in ρ units | **[−0.10, +0.39]** |
| **pre-declared one-sided 95% upper bound on \|ρ\|** | **0.347** |
| Frozen status | **Claim A: NOT SUPPORTED**; claim B: NOT EVALUATED (A not supported); claim C: descriptive only |

**The large-effect screen (`21` §4):**
- |ρ| ≥ 0.30 is **not excluded** on ES. The bound is 0.347.
- So the screen is **inconclusive** on the target instrument, as the
  power analysis allowed (power 0.27–0.34 at ρ 0.15).
- The estimate is consistent with **no** effect (CI includes 0) and with
  an effect of about **0.39**.

## 2. Dependence-adjusted inference

- **A1** uses OLS with a Newey–West HAC SE (lag 3) over months.
- **B1** sums influence functions by month, then applies Newey–West to
  the month-end-minus-control difference.
- Control days are aggregated by month, so their within-month
  dependence does not inflate their weight.
- **ES and NQ, and SPY, are the same market on the same days. They are
  not independent replications.**

## 3. Month-end specificity (B1) and placebo

**ES:**
- β month-end −0.0104, β control −0.0029;
- difference −0.0075 (SE 0.0120, t −0.63, Holm p 0.27);
- 95% CI [−0.031, +0.016];
- control-day slope t −0.57.

**Not resolved.** The data cannot separate month-end from ordinary days.

**SPY 2008–2022 (supporting):**
- the month-end slope (t −1.06) is **no larger** than the control-day
  slope (control t **−1.74**);
- difference +0.0007, t 0.10.

The same holds in SPY 2008–2015: control t −1.81, difference t +0.62.

**Reading** (`17` §7). The weak tendency that does exist looks like a
**generic stock–bond last-hour reversal present on ordinary days**, not
a month-end rebalancing signature. That is the seen-neighbour pattern
(X07 A1), and **month-end specificity is not supported**.

## 4. Preregistered falsifiers (F1–F9)

**None fired in any of the four analyses.** They fire only on
*significant* contrary evidence.

| falsifier | ES statistic | notes |
|---|---|---|
| F1 lagged signal predicts | lag t −1.35 | |
| F2 placebo (control) same effect | placebo t −0.57 | |
| F3 episode exclusion reverses sign | β excl. episodes **−0.0028** (t −0.36, n 62) | did not reverse, **but the point estimate shrinks by 73% without the 17 episode months** |
| F4 alternative definitions disagree | 6 of 6 variants negative | |
| F5a/F5b one-sided / dose | t +side −1.65, −side −0.81; extreme contrast t −1.13 | |
| F6 leg contrary | not applicable (single-index outcome) | |
| F9 quarter-end weaker | γ t +0.64 | |

**F3 detail, the most informative fact in the run.** The ES estimate is
carried mostly by the 17 stress-episode months (February–June 2020 and all of 2022, as frozen in `EPISODES`).
Excluding them leaves ρ ≈ −0.04. **The estimate is fragile, not robust.**

**F4 variants** (descriptive; preregistered as a falsifier input only):
- 15:30–15:59: β −0.025, t −2.38;
- 14:00–15:59: t −1.11;
- day E−1: t −0.44;
- NQ: t −0.25;
- signal plus same-day move: t −0.99;
- trailing-21: t −1.09.

**The 15:30–15:59 variant's nominal t −2.38 is not a finding.**
- It is one of six variants, unadjusted.
- It is the close window P904 already SEEN unconditionally (X07).
- Promoting it would be a forking path. **It is recorded, not pursued.**

## 5. Multiple testing

- Within each instrument: Holm over A1 and B1 (k = 2). ES Holm p is
  0.249 (A1) and 0.265 (B1).
- **Research-wide (disclosed, not absorbed):**
  - P904's 48-cell family on these close windows;
  - the ORB family (X06, X07);
  - four S03 analyses on overlapping days.

  No adjustment rescues or creates significance here: nothing is
  significant even unadjusted at the primary level.

## 6. Stability across periods (supporting views; not independent)

| sample | n | ρ̂ | t | one-sided upper \|ρ\| |
|---|---|---|---|---|
| **ES 2016–2022 (primary)** | 79 | −0.143 | −1.15 | 0.347 |
| NQ 2016–2022 | 77 | −0.043 | −0.25 | 0.328 |
| SPY 2008–2022 | 175 | −0.087 | −1.06 | **0.221** |
| SPY 2008–2015 | 92 | −0.048 | −0.41 | 0.238 |

- The signs are consistently negative and the magnitudes small.
- None is significant.
- **SPY** (supporting, an ETF, not the target) **excludes |ρ| ≥ 0.30**
  for the longer 2008–2022 window.

## 7. Execution costs and limitations (claim C, descriptive)

| | gross per event | net, measured spread | net, + assumed commission | FTMO (1 bp ASSUMED) |
|---|---|---|---|---|
| ES (sign trade, 15:00 → 15:59) | **+0.18 bp** | −0.22 bp | −0.67 bp | −0.82 bp |
| NQ | −2.43 bp | −2.69 bp | −3.14 bp | −3.43 bp |
| SPY 2008–2022 (supporting, not tradable target) | +2.48 bp | — | — | +1.48 bp |

- **Frequency:** about 11.3 events a year.
- **Worst single event:** −90 bp (ES).

**Limitations:**
- The FTMO US500.cash spread is **ASSUMED** (Decision D measurement is
  pending).
- The futures commission is assumed.
- Fills are bar prints (15:00 open, 15:59 close), not tick-accurate.
- One event a month means each year adds only about 11 observations.

## 8. Scientific verdict

| question | answer |
|---|---|
| Is a relationship detected? | **No.** ES ρ̂ −0.14, Holm p 0.25 |
| Is a *large* relationship (\|ρ\| ≥ 0.30) supported? | **No**, and on ES **not excluded** either (bound 0.35). SPY, supporting only, excludes it (bound 0.22) |
| Is month-end specificity supported? | **No.** Month-end and control-day slopes are indistinguishable. In SPY the control-day reversal is as strong as the month-end one |
| Executable intraday edge? | **No.** ES gross +0.18 bp per event is below every cost scenario. The estimate rests on stress-episode months (F3). Frequency is 11 a year. The data were SEEN, so this is exploratory |
| Evidence class | **EXPLORATORY.** Not independent confirmation of anything |

**Recommendation:**
- **Close S03 as a historical line.** C2 is NOT SUPPORTED and the edge
  is non-executable.
- Do not re-test variants. The 15:30 window is a seen neighbour.
- A forward test is **not** recommended either. At about 11 events a
  year, resolving ρ 0.15 would take about 30 years.
