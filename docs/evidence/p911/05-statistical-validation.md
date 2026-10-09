# P911 — Statistical Validation

Every number here is in `results_prehold.json`, `results_holdout.json`
and `evidence_states.json`. A test checks that the headline means and
SEs recompute from the stored trades.

## 1. Leakage and timestamp audit

| check | result |
|---|---|
| **Future-poisoning test** | **pass.** For every trade each rule produces on 115 synthetic sessions, under the primary parameters and all 9 perturbation cells of each rule, every bar at or after the entry is overwritten with ±1e9, and the rule must return the identical trade |
| Truncated view | **pass.** `View` raises on any index at or beyond the decision bar |
| D20 and M20 use only earlier sessions | **pass.** Changing today's range does not change today's D20 |
| Pre-holdout loader rejects holdout dates | **pass** |
| **Clock** | **defect found and corrected before any return.** HistData's documented "EST without DST" is wrong. The measured clock is New York time to 2018, then London − 5 h; it was verified by Dukascopy cross-correlation (0.95–0.99 at lag 0) and by halt and Xetra-open signatures in every year (`01`) |
| Entry-bar reuse (P834's failure mode) | **structurally excluded.** Each signal reads bars < k, entry is at the open of bar k, and exposure starts at bar k |
| Stop/target ordering on an ambiguous bar | stop first (tested) |
| Equivalence to the inherited engine | matches `p818/engine.resolve` at zero cost (tested) |

`decide.py` reruns the six leakage tests before assigning any status:
"6 passed".

## 2. Primary tests and multiplicity

The primary test is a date-clustered one-sided t on the pooled
US500 + US100 base-cost mean, with Holm correction across H1–H3 within
each period.

| | disc. t | Holm p | val. t | Holm p | holdout t | holdout p (one-sided, unadjusted) |
|---|---|---|---|---|---|---|
| H1 | 1.00 | 0.474 | 0.50 | 0.929 | 1.52 | 0.065 |
| H2 | −0.64 | 1.000 | −3.55 | 1.000 | −1.20 | — |
| H3 | −0.45 | 1.000 | −0.35 | 1.000 | −0.84 | — |

**No hypothesis survives multiple-testing correction in any period.**

These p-values do not correct for the rest of Aurum's search: P818's
9,450 cells, P828's 1,936 rules and P834's 236 cells. Any nominal
significance should be read against that history.

## 3. Power (minimum detectable effect, 80% power, one-sided 5%)

| | disc + val | holdout |
|---|---|---|
| H1 | **0.058 R** | 0.086 R |
| H2 | 0.099 R | 0.146 R |
| H3 | 0.153 R | 0.223 R |

**This sample cannot confirm an effect of +0.02 R** (P907's minimum
useful edge), in any hypothesis.
- H1's observed effect, +0.025 R before the holdout and +0.052 R in it,
  sits below or at the minimum detectable effect.
- So "not significant" means **not resolvable**, not "zero".
- That is why the rule labels H1 INCONCLUSIVE rather than REJECTED.

## 4. Negative controls

| control | H1 | H2 | H3 |
|---|---|---|---|
| **random direction** (1,000 draws; p = P(null ≥ observed)) | **p 0.011** (disc + val); 0.016 (holdout). Null mean −0.011 | p 0.998 | p 0.174 |
| **day-shifted direction** (mean R, t) | −0.032 (t −1.41) | +0.021 (t 0.58) | −0.035 (t −0.60) |
| **placebo clock, 12:30–12:35 signal** | −0.014 (t −0.80) | — | — |
| **GER40 transfer**, disc + val / holdout | +0.012 (t 0.45) / +0.009 (t 0.21) | −0.019 | +0.036 / −0.227 |

**Reading the controls.**
- **H1's direction information beats chance.** The random-direction
  null averages −0.011 R (cost), against +0.025 R observed.
- **H1's timing matters.**
  - Yesterday's direction loses −0.032 R.
  - The same rule at midday loses −0.014 R.
  - This agrees with P818: displacing the anchor from the open destroys
    the effect.
- **The controls do not expose a confound for H1.** They support the
  mechanism's shape.
- **What H1 lacks is magnitude and confirmation, not control
  separation.** It does **not** transfer to GER40's own open.
- H2's random-direction p of 0.998 means its chosen direction is
  **worse** than random. That is the continuation finding.

## 5. Robustness (frozen grids, discovery + validation, base)

**H1: positive in 9 of 9 cells** (+0.011 to +0.047 R).
- No cell reaches t 2. The highest is t 1.56, at w 5 and stop 0.35.
- It is a broad, low plateau, not a peak.
- **Mean excluding the top 1% of trades: −0.022 R.** The plateau rests
  on a few large winners.
- 2018 alone gives +0.158 R.

**H2: negative in 9 of 9 cells** (−0.072 to −0.182 R; t −1.9 to −3.4).
It is consistently wrong in direction.

**H3: positive in 1 of 9 cells** (+0.0015 R, t 0.03). Rejected
everywhere.

## 6. Evidence states (`stats.status`, mechanical)

| candidate | status | decisive reason |
|---|---|---|
| H1_OPEN_DRIFT | **INCONCLUSIVE** | Fails Holm in discovery and validation, but the 95% interval (upper +0.070 R) still admits +0.02 R. It would also fail the pre-holdout gates that were never reached: conservative costs ≤ 0, and the mean excluding the top 1% ≤ 0 |
| H2_EXT_REVERT | **REJECTED** | pooled net mean ≤ 0 (−0.103 R, t −2.59) |
| H3_PD_REJECT | **REJECTED** | pooled net mean ≤ 0 (−0.035 R) |

The holdout could only demote a status. It changed none.
