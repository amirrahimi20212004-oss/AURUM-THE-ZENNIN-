# P904 — Forced-Flow Validation

**Question.** Does any forced-flow mechanism survive P834-grade
validation?

**Answer. No. All seven registered mechanisms FAIL the pre-registered
chain.**

- **Leveraged-ETF rebalancing (A1), the #1 hypothesis, is contradicted
  by its own predictions.** The close-window continuation it was meant
  to explain does exist in the ETF tape. But it is equally present
  where no leveraged-ETF flow exists (GLD, TLT), it is *weaker* in
  Nasdaq, it *decayed* as leveraged-ETF assets grew, and it is absent
  in the tradable futures.
- **Balanced-fund month-end rebalancing (H1) is the one consistent
  signal in the study.** It is also the one the registration could not
  judge, for reasons that are flaws in my own P903 design. It is
  recommended for a fresh, dedicated pre-registration, not for strategy
  design.

---

## How the test was run

| Step | What happened | Commit |
|---|---|---|
| Registration | P903 design: 7 mechanisms, 50 cells, splits, nulls, 7 pass criteria | `c6e6cc3` |
| AMENDMENT_1 | 11 defects in P903's own registration found by reading it against the data, **before any statistic**; family 50 → 48 | `3b59215` |
| Friction input | close-window (15:30–16:00) one-second spreads re-fetched for all 15 instruments, P831 Roll estimator | `8d36c6d` |
| Engine self-test | planted effect found at t 23.5; destroyed by permutation (−0.22) | `8d36c6d` |
| Null | 1,000 correlation-preserving date permutations of discovery targets | `8d36c6d` |
| Pipeline placebo | **2 of 200** fully permuted datasets validate any mechanism = **1.0%** (rule ≤ 5%; upper bound) | `8d36c6d` |
| Real read | the registered chain, unchanged, on the real data | this commit |

**AMENDMENT_1, the defects that changed the design.**

- **B1:** its post-2022 0DTE cells had no discovery data, so they were
  removed from the family.
- **D1:** it registered two targets for six cells; the close window is
  primary.
- **Calendar cells:** they were absolute means, which the equity
  premium pushes toward "passing"; they now test excess over the
  unconditional mean, which is what the null already tests.
- **A1's reversal test:** it shared a price with the close window, so
  bid-ask bounce alone could pass it; the windows no longer share one.

**Defects that are facts, not changes.**

- P903 said the ES/NQ tape starts in 2008. It starts in 2016. The
  futures therefore have about 150 discovery sessions, and SPY and QQQ
  carry the S&P and Nasdaq exposures on discovery.
- Half-days are absent from the tape.
- Leveraged-ETF AUM was not acquired.
- H1 cannot meet criterion 3 by construction.

**Thresholds** (95th percentile of the null family maximum, discovery):

| Family | A1 | B1 | D1 | H2 | I1 | F1 | H1 | Global (48) |
|---|---|---|---|---|---|---|---|---|
| Ceiling | +1.99 | +2.20 | +1.99 | +2.10 | +2.33 | +2.26 | +1.77 | +2.87 |

**Close-window round-trip cost** (spread + commission, bp):

| Instrument | Cost (bp) |
|---|---|
| ES | 0.409 |
| NQ | 0.266 |
| SPY | 0.148 |
| QQQ | 0.173 |
| IWM | 0.226 |
| DIA | 0.219 |
| US500 CFD | 0.262 |
| NAS100 CFD | 0.129 |

---

## Phase 1–2 — Does the close-window effect exist?

The A1 form: E[sign(r_day) × r_close], where r_day runs 09:30–15:30 and
r_close runs 15:30–16:00 (bp per day). The "strong" subset is the top
two trailing quintiles of |r_day|.

| Instrument | n | Expectancy (bp) | t | Strong subset (bp) | Slope t | Discovery | Validation | Holdout |
|---|---|---|---|---|---|---|---|---|
| ES (2016+) | 2,545 | +0.04 | +0.07 | +0.71 | +0.71 | −0.04 | +0.57 | +0.43 |
| NQ (2016+) | 2,541 | +0.11 | +0.16 | +0.16 | +0.97 | +0.51 | +0.55 | +0.82 |
| SPY | 4,658 | +1.20 | +2.29 | +2.87 | +2.04 | +1.79 | +0.56 | +0.97 |
| QQQ | 4,657 | +0.86 | +1.58 | +2.01 | +1.90 | +1.21 | +1.18 | +1.14 |
| IWM | 4,659 | +1.57 | +2.56 | +3.39 | +2.31 | **+2.99** | −0.81 | −0.30 |
| DIA | 4,653 | +0.79 | +1.55 | +2.28 | +1.84 | +1.53 | +1.01 | +0.25 |

- **Pooled primary:** slope +0.022, **date-clustered t +2.16** (23,776
  observations on 4,671 dates).
- **Pooled transfer (4 CFDs, 2016+):** t +0.97.
- **Pooled negative controls:** t **+2.10**.

**The effect is concentrated in an era, not in an instrument.**

| Bucket | Expectancy (bp) |
|---|---|
| 2008–09 | +2.96 |
| 2010–16 | +1.71 |
| 2017–20 | +0.69 |
| 2021–26 | −0.17 |
| Largest-move quintile | +3.25 |
| Highest-volatility quintile | +3.62 |

On the common 2016+ dates:

| Instrument | Expectancy (bp) | t |
|---|---|---|
| ES | +0.06 | +0.10 |
| SPY | +0.10 | +0.17 |
| NQ | +0.06 | +0.09 |
| QQQ | +0.59 | +0.89 |

The futures show nothing because the effect is gone in the era they
cover, not because they differ from the ETFs.

**Answers.**

1. Is there a statistically significant close-window effect? In the
   ETF tape over 2008–2026, yes (clustered t +2.16). In futures and
   CFDs, no.
2. Is it positive? Yes, where it exists.
3. Does it survive friction? In ETFs, yes on paper: the strong subset
   is +2–3 bp against 0.15–0.23 bp of cost. In ES and NQ the strong
   subset is +0.71 / +0.16 bp against 0.41 / 0.27 bp of cost: ES
   survives 1× cost but not 2×; NQ does not survive 1×.
4. Does it transfer? No: the CFD pooled t is +0.97.

---

## Phase 3 — Mechanism discrimination

**Group A — leveraged-ETF rebalancing: contradicted.**

| Registered prediction | Result | t |
|---|---|---|
| P1: stronger with larger moves | holds | dose t +2.34, but non-monotone (decile 9 −0.26 bp, decile 10 +6.33 bp) |
| P2: stronger in Nasdaq | **opposite**: Nasdaq weaker | −1.20 |
| P3: concentrated at the close, close volume rising with the move | fails: pre-close slope +1.41, midday +0.81, close-volume share vs move **−0.80** | — |
| P5: grows with leveraged-ETF AUM (2017+ vs 2008–09) | **opposite**: decaying | −1.13 |
| P6: next-morning reversal (price pressure) | holds | −2.27 |
| Negative controls absent | **fail**: GLD +2.86, TLT +3.01 | — |

**Group B — dealer gamma: no evidence.**

- No cell cleared discovery.
- The expiry-cycle contrast is *negative* on discovery (S&P −1.59,
  Nasdaq −1.76).
- The down-day asymmetry is t +0.77 / +0.80 on discovery and
  insignificant on the full sample.
- Expiry-cycle position has no dose response (+0.11 bp per session,
  t +0.45).

**Group C — vol-control: no evidence.**

- No cell cleared.
- The incremental Δσ effect is absent (Phase 3 coefficient t −0.88).
- Dose slope t +1.53, with a CI that includes zero.
- Persistence over the next sessions: not significant.

**Variance attribution.** Pooled over the primary instruments and the
full sample, a model containing all three mechanisms explains
**R² = 0.0046** of close-window variance. Drop-one ΔR²: A1 0.00040,
B1 0.00020, D1 0.00083. No coefficient reaches |t| = 1. **No mechanism
explains a meaningful fraction of the variance.** The small pooled
continuation is not attributable to any of the three forced
participants.

---

## Phase 4 — Dose response

| Forcing variable | Sample | Slope (bp per decile) | t | 95% CI | Monotone? | Transfer (CFD) |
|---|---|---|---|---|---|---|
| A1: \|r_day\| | primary | +0.444 | +2.34 | +0.07 .. +0.82 | **no**: driven by decile 10 | +0.113, t +0.52 |
| D1: \|Δσ\| | primary | +0.261 | +1.53 | −0.07 .. +0.60 | no | +0.058, t +0.28 |
| B1: expiry-cycle position (options activity not held) | primary | +0.112 per session | +0.45 | — | no | — |
| H1: \|MTD SPY−TLT\| quintiles (descriptive, post-verdict) | 224 months | −21 → +35 → +59 → +95 → +148 bp | — | — | **yes** | — |

A1 decile means (bp): +0.02, −0.91, +0.09, +0.08, +0.10, +0.40, +0.80,
+1.26, −0.26, +6.33. A threshold effect in the largest decile is not a
dose response, and it does not transfer.

---

## Phase 5 — Negative controls

| Mechanism | Controls (oriented t; rule: all < 2) | Result |
|---|---|---|
| A1 | GC +0.08, SI +0.34, **GLD +2.86**, SLV +1.58, **TLT +3.01** | **FAIL** |
| B1 | GC −0.10 / −2.33, SI −0.86 / −2.06 (P1 / P2) | pass |
| D1 | GC +1.82, SI +1.10, TLT +0.90 | pass |
| H2 | GC, SI: +0.34, +1.38, −0.42, +0.07 | pass |
| I1 | GC +1.43 / −0.43, **SI +2.17** (pinning test) / +0.17 | **FAIL** |
| F1 | date-shifted flips: max +1.53 | pass |
| H1 | **GLD−TLT +2.22** — shares the TLT leg with the treatment | **FAIL** |

**The A1 control failure is the decisive one.** The same close-window
continuation appears in gold and Treasury ETFs, where the
leveraged-ETF participant is absent or negligible. Whatever produced
the 2008–2016 ETF effect, it was not leveraged-ETF rebalancing.

---

## Phase 6 — Placebos

| Null | Family false-positive rate at the registered A1 ceiling (1.99) | Per-cell rate at one-sided 5% |
|---|---|---|
| Date permutation (registered) | 5.0% by construction (1,000 replicates) | — |
| Randomised trigger (500) | **4.8%** | 4.9% |
| Date-level sign flip (500) | **8.6%** | 4.4% |
| **Pipeline placebo, full chain (200)** | **1.0%** any mechanism PASS; 3.0% PASS or WEAK PASS | — |

The sign-flip null is stricter than the registered null: the A1
ceiling would be slightly higher under it. Every verdict was FAIL
already, so nothing changes. The pipeline false-validation rate,
**1.0% ≤ 5%**, confirms that the chain does not manufacture
validations.

---

## Phase 7 — Friction audit (A1 form, bp per trade, full sample)

| Instrument | Gross, all days | Gross, strong | Cost | Net, strong | Net at 2× cost |
|---|---|---|---|---|---|
| ES | +0.04 | +0.71 | 0.41 | +0.30 | −0.11 |
| NQ | +0.11 | +0.16 | 0.27 | −0.11 | −0.37 |
| SPY | +1.20 | +2.87 | 0.15 | +2.72 | +2.57 |
| QQQ | +0.86 | +2.01 | 0.17 | +1.84 | +1.66 |
| IWM | +1.57 | +3.39 | 0.23 | +3.16 | +2.94 |
| DIA | +0.79 | +2.28 | 0.22 | +2.06 | +1.84 |
| US500 CFD | +0.21 | +1.08 | 0.26 | +0.81 | +0.55 |
| NAS100 CFD | +0.63 | +1.03 | 0.13 | +0.90 | +0.77 |

Friction does not kill the ETF numbers; the out-of-sample failure and
the negative controls kill them. On the instruments a futures prop firm
lets you trade, there is nothing to cost.

---

## Phase 8 — Validation scorecard

✔ = met, ✘ = not met, ~ = partial or not testable.

| Mechanism | Effect exists | Transfer | Holdout | Family-wise | Friction | Neg. controls | Placebo | Dose response | Identifiable payer | **Verdict** |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 leveraged-ETF rebalancing | ~ ETF-only, decayed | ✘ | ✘ | ✔ IWM 2.99 | ~ ETF ✔, futures ✘ | ✘ | ✔ | ✘ non-monotone | ✘ contradicted | **FAIL** |
| B1 dealer gamma | ✘ | ✘ | ✘ | ✘ | — | ✔ | ✔ | ✘ | ~ unobserved | **FAIL** |
| D1 vol-control | ✘ | ✘ | ✘ | ✘ | — | ✔ | ✔ | ✘ | ~ | **FAIL** |
| H2 month-end liquidity | ✘ | — | — | ✘ | — | ✔ | ✔ | — | ✔ | **FAIL** |
| I1 option expiration | ✘ | — | — | ✘ | — | ✘ | ✔ | — | ✔ | **FAIL** |
| F1 CTA flows | ✘ | ✘ | ✘ | ✘ | — | ✔ | ✔ | ✘ | ~ | **FAIL** |
| H1 balanced-fund rebalancing | ✔ t 3.95 | ✔ QQQ−TLT | ~ sign held (t 3.56), unreadable under guard | ✔ 3.08 > global 2.87 | ✔ +63 bp vs 0.8 bp | ✘ shares TLT leg | ✔ | ✔ monotone (post hoc) | ✔ | **FAIL (registered)** |

**Global family.** Two cells exceed the global 48-cell ceiling of 2.87
on discovery: H1 SPY−TLT (3.08) and A1 IWM (2.99). IWM reverses out of
sample. H1 holds its sign but cannot be judged by the registered
chain.

### Why H1 fails, and why that is my registration's fault

The registered 100-cluster guard applies *per split*. A monthly
mechanism has 48 validation months and 69 holdout months, so the guard
makes its out-of-sample cells unreadable by construction. Its control
(GLD−TLT) shares the TLT leg with the treatment, so it cannot be
independent. And it had only one discriminating prediction (AMENDMENT_1
D10).

The out-of-sample signs *can* be read diagnostically: validation t
+1.90, holdout t +3.56. They are consistent, but they were read after
the verdict and are not evidence under the registration. The verdict
stands as FAIL.

---

## Phase 9 — Capital-acquisition relevance

**No mechanism validated, so no effect is assessed for deployment.**

For the record, if H1 were later validated:

- It holds **5 sessions** across month-end, about **12 times a year**.
- Every registered futures prop firm forbids overnight holding, so it
  fits only FTMO-style CFD accounts. The equity leg alone carries t
  2.55, so a US500 CFD position would express it.
- At 12 events a year it is far below P800's 6-per-90-days frequency
  cut-off for a first payout. P902's engine model makes it, at best, a
  slow overlay on a funded account, not a payout engine.

**The intraday close-window family (A1/B1/D1), which did fit the
futures-firm playbook, shows nothing in ES or NQ.**

---

## Phase 10 — Final verdict

| | A1 leveraged-ETF (tested #1) | H1 balanced-fund rebalancing |
|---|---|---|
| **A. Most likely true mechanism?** | no | **yes — the only consistent signal** |
| **B. P(mechanism real)** | 0.05 | 0.50 |
| **C. P(survives live trading)** | 0.02 | 0.30 |
| **D. P(becomes a payout engine)** | < 0.01 | 0.03 |
| **E. Recommendation** | **Terminate** | **Continue research** — dedicated pre-registration |

**Evidence behind B for H1.**

- **For:**
  - consistent sign in all three splits;
  - full-sample t +3.95 over 224 months;
  - monotone dose response;
  - a published economic mechanism (fixed-weight funds selling the
    asset that outperformed);
  - clears the global family ceiling on discovery.
- **Against:**
  - unvalidated under the registration;
  - its out-of-sample strength was read after the verdict;
  - its control is contaminated by the shared TLT leg;
  - a widely publicised flow invites front-running (Harvey, Mazzoleni &
    Melone; to verify).

**Recommendations for every mechanism.**

| Mechanism | Recommendation |
|---|---|
| A1 leveraged-ETF rebalancing | **Terminate.** Contradicted on four discriminating predictions and the controls |
| B1 dealer gamma | **Terminate** at Aurum's data level. Reopen only with options open-interest data |
| D1 vol-control | **Terminate** |
| H2 month-end liquidity | **Terminate** |
| I1 option expiration | **Terminate** |
| F1 CTA flows | **Terminate** |
| H1 balanced-fund rebalancing | **Continue research. Do not escalate to strategy design.** |

**What a fair H1 test (P905) needs, pre-registered before any new
read.**

1. **Fresh data never examined.** SPY and TLT daily closes for
   2002–2007 (TLT launched 2002), about 70 months, plus forward months
   from 2026-10.
2. A cluster rule suited to monthly events.
3. A control that shares no leg with the treatment.
4. The SPY (or ES / US500) equity leg as the primary cell.

**Bottom line.** The forced-flow family does not contain a validated
edge on Aurum's data. The direction ranked #1, leveraged-ETF
rebalancing in the close, is not only unvalidated but contradicted.
The single surviving lead is a slow, monthly, multi-day effect that
does not fit the intraday futures-firm route the programme's capital
plan depends on.

---

## Reproduction

```
apps/core/scripts/research/p903/design.py         registration + AMENDMENT_1
apps/core/scripts/research/p904/closespread.py    close-window spreads (one-second tape)
apps/core/scripts/research/p904/panel.py          session panel
apps/core/scripts/research/p904/engine.py         48 cells, null, seven-criterion chain
apps/core/scripts/research/p904/selftest.py       planted-effect check
apps/core/scripts/research/p904/stage_null.py     null thresholds + pipeline placebo
apps/core/scripts/research/p904/stage_real.py     the registered read + Phases 2-4
apps/core/scripts/research/p904/stage_diag.py     controls, prediction t's, friction, extra nulls
apps/core/scripts/research/p904/stage_h1.py       H1 friction and dose (post-verdict)
docs/evidence/p904/stage1_null.json, stage2_real.json, stage3_diagnostics.json, stage3_h1.json
```
