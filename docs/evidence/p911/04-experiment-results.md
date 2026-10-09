# P911 — Experiment Results

**Order of work (git).**

| step | commit / time (UTC) |
|---|---|
| preregistration, code and tests | `5cbcaff`, 2026-10-09 12:33:38 |
| discovery + validation run, pre-holdout states committed | `5448495`, 12:35:59 |
| holdout run, once | 12:36:07 (`holdout_lock.json`, one entry, prereg sha `1823f7ce…`) |
| final states | `evidence_states.json`, from `decide.py final` |

All three preregistered experiments ran exactly as frozen. Nothing was
added, dropped or re-parameterised.

**Machine-readable:** `results_prehold.json` and `results_holdout.json`,
which contain every trade, plus `evidence_states.json`.

## Primary results

The metric is the pooled US500 + US100 mean **net R per trade**, under
**base** costs (1.0 bp round trip, 0.5 bp stop slippage). t is
date-clustered; the CI is a month-block bootstrap at 95%.

| candidate | period | trades (dates) | gross R | **net R (base)** | t | 95% CI | conservative R |
|---|---|---|---|---|---|---|---|
| H1_OPEN_DRIFT | discovery 2015–19 | 2,168 (1,213) | +0.058 | **+0.030** | 1.00 | −0.020 … +0.079 | −0.000 |
| | validation 2020–22 | 1,497 (749) | +0.039 | **+0.018** | 0.50 | −0.045 … +0.080 | −0.000 |
| | disc + val | 3,665 (1,962) | +0.050 | **+0.025** | 1.09 | −0.015 … +0.064 | −0.000 |
| | **holdout 2023–26** | 1,633 | +0.076 | **+0.052** | 1.52 | −0.001 … +0.109 | +0.023 |
| H2_EXT_REVERT | discovery | 500 (353) | −0.009 | **−0.036** | −0.64 | −0.150 … +0.081 | −0.062 |
| | validation | 373 (248) | −0.178 | **−0.193** | −3.55 | −0.281 … −0.097 | −0.213 |
| | disc + val | 873 (601) | −0.081 | **−0.103** | −2.59 | −0.179 … −0.025 | −0.126 |
| | holdout | 383 | −0.046 | **−0.071** | −1.20 | −0.172 … +0.049 | −0.093 |
| H3_PD_REJECT | discovery | 594 (475) | +0.032 | **−0.035** | −0.45 | −0.194 … +0.142 | −0.113 |
| | validation | 428 (315) | +0.015 | **−0.035** | −0.35 | −0.191 … +0.131 | −0.090 |
| | disc + val | 1,022 (790) | +0.025 | **−0.035** | −0.57 | −0.152 … +0.091 | −0.103 |
| | holdout | 517 | −0.017 | **−0.076** | −0.84 | −0.207 … +0.072 | −0.139 |

**Holm-adjusted one-sided p** (three primary tests per period):

| | H1 | H2 | H3 |
|---|---|---|---|
| discovery | 0.474 | 1.000 | 1.000 |
| validation | 0.929 | 1.000 | 1.000 |

## Trade-level description (discovery + validation, base)

| | H1 | H2 | H3 |
|---|---|---|---|
| win rate | 44.8% | 40.8% | 32.7% |
| payoff ratio | 1.30 | 1.13 | 1.95 |
| median trade | −0.18 R | −0.29 R | −1.02 R |
| 1st percentile / worst | −1.04 / **−3.49 R** | −1.03 / −1.06 | −1.12 / −1.17 |
| best | +7.96 R | +3.37 | +21.9 R |
| **mean excluding the top 1%** | **−0.022 R** | −0.128 | −0.129 |
| mean holding | 289 min | 204 min | 169 min |
| max drawdown (sum of R) / duration | 53.5 R / 736 dates | 97.4 R / 439 | 68.2 R / 552 |

**H1's worst trade is −3.49 R.** A one-minute bar opened through the
stop (gap-through fill). A 0.5 × D20 stop does not cap losses at 1 R
intraday.

## Per instrument and transfer (base)

| | H1 disc + val | H1 holdout | H2 disc + val | H3 disc + val |
|---|---|---|---|---|
| US500 | +0.015 (t 0.53) | +0.027 (t 0.68) | −0.078 | −0.056 |
| US100 | +0.034 (t 1.33) | +0.078 (t 1.96) | −0.124 | −0.020 |
| **GER40 transfer** | +0.012 (t 0.45) | +0.009 (t 0.21) | −0.019 | +0.036 |

## Per year (H1, base, discovery + validation)

| year | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 |
|---|---|---|---|---|---|---|---|---|
| mean R | −0.028 | +0.021 | −0.038 | **+0.158** | +0.012 | +0.059 | −0.018 | +0.014 |

Positive in 5 of 8 years. 2018 alone accounts for most of the pre-holdout
mean.

## What the experiments answer

1. **H1, the opening-direction drift:**
   - **Positive in all three periods, gross and base.**
   - **Never statistically established:** discovery t 1.00, validation
     t 0.50, holdout t 1.52.
   - **Erased by conservative costs** before the holdout.
   - **Tail-driven:** removing the top 1% of trades turns it negative.
   - **Does not transfer to GER40.**
   - Its size is about the programme's minimum detectable effect, so a
     larger sample could resolve it. This one cannot.
2. **H2, extreme-move reversion: reversion does not happen.**
   - Large 90-minute moves **continue**: −0.103 R at t −2.59 over
     discovery + validation, and negative in every era and on both
     instruments.
   - This is consistent with P808 and H1. It is evidence against the
     liquidity-provision mechanism.
3. **H3, prior-extreme rejection:**
   - Gross is about zero.
   - Net is negative at every cost level and in every period.
   - It does not transfer.

## Exploratory (post-hoc; not a test; `exploratory.json`)

**H1 pooled over all three periods.**
- Base +0.034 R (t 1.74); gross +0.058 R; conservative +0.007 R.
- Base by era: 2015–18 +0.035, 2019–22 +0.017, 2023–26 +0.052.
- Exits: 37% stops, 63% at time.
- **Break-even cost is about 2.4 × the base scenario**: roughly 2.4 bp
  round trip plus 1.2 bp of stop slippage.

**H2, read as continuation.**
- Pooled −0.093 R (t −2.83) as reversion.
- "Extreme morning moves continue to the close" is a **new hypothesis
  suggested by a failed test**. It needs its own preregistration and
  data not used here. It is **not** a result.
