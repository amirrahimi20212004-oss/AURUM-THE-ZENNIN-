# AREE S03 v1.1 — Numerical Audit and Erratum

**Scope:** owner request A. Every number in `22` and in the chat report
is recomputed from the frozen `s03_v1_1_results.json`.
- No historical data was re-read.
- No variant was run.
- The audit does not reopen S03.

## 1. Erratum

| where | as published | correct |
|---|---|---|
| `22` §1, "95% CI, reversal magnitude in ρ units" | [−0.10, +0.39] | Correct **only in reversal-magnitude coordinates** (−ρ). Placed beside the signed ρ̂ = −0.143, it reads as a signed interval that excludes the estimate. **Signed ρ: [−0.386, +0.100]**, which contains ρ̂ |
| the 2026-10-23 chat report, "95% CI in correlation units [−0.10, +0.39]" | [−0.10, +0.39] | **Wrong label.** The signed interval is [−0.386, +0.100] |
| `22` §1, "consistent with … an effect of about 0.39" | — | read "consistent with a reversal as strong as ρ ≈ −0.39" |
| `22` §1 and §6, "one-sided 95% upper bound on \|ρ\|" 0.347 (ES) | 0.347 | **Correct in magnitude.** The signed equivalent is a **lower bound ρ ≥ −0.347** at one-sided 95%. The conclusion stands: a reversal of ρ ≤ −0.30 is **not excluded** on ES |

**Nothing else changes.** No conclusion in `22` depends on the
mis-signed interval:
- the claims come from the frozen `v1.status`, which uses only p-values;
- the screen verdict uses the bound, which was correct.

## 2. Recomputation

| quantity | ES | NQ | SPY 2008–22 | SPY 2008–15 |
|---|---|---|---|---|
| β̂ (Newey–West lag 3) | −0.010400 | −0.003250 | −0.005966 | −0.003104 |
| SE | 0.009027 | 0.013206 | 0.005641 | 0.007549 |
| t = β̂/SE (reported = recomputed) | −1.1520 | −0.2461 | −1.0576 | −0.4112 |
| one-sided p = Φ(t), H1: β < 0 (reported = recomputed) | 0.1247 | 0.4028 | 0.1451 | 0.3405 |
| ρ̂ | −0.143 | −0.043 | −0.087 | −0.048 |
| **signed** 95% CI for ρ (scaled HAC slope) | **[−0.386, +0.100]** | [−0.382, +0.297] | [−0.247, +0.074] | [−0.275, +0.180] |
| one-sided 95% lower bound on ρ (reversal side) | −0.347 | −0.328 | −0.221 | −0.238 |
| cross-check: Fisher-z CI (iid, not HAC) | [−0.353, +0.081] | [−0.264, +0.183] | [−0.232, +0.062] | [−0.250, +0.159] |
| B1 diff t (reported = recomputed) | −0.6267 | −0.2282 | +0.0964 | +0.6217 |
| Holm, A1 / B1 (k = 2; reported = recomputed) | 0.2493 / 0.2654 | 0.8056 / 0.8056 | 0.2902 / 0.5384 | 0.6809 / 0.7329 |

**Convention, stated explicitly.**
- **Signed scale.** The ρ-unit interval rescales the HAC slope interval
  [β̂ ± 1.96·SE] by the sample ratio ρ̂/β̂, which is SD(x)/SD(y). It
  treats that ratio as fixed, so it is an approximation.
- **Cross-check.** The iid Fisher-z interval agrees within about 0.03.
- **Hypothesis direction.** The hypothesis is a reversal, β < 0. The
  one-sided test and bound are on that side.

## 3. Basis-point calculations (claim C)

- **Gross:** the mean over events of −sign(x)·y·10⁴.
- **Net:** gross − m × round-trip cost.

| | gross bp | measured spread ×1 / ×2 / ×5 | + assumed commission ×1 / ×2 / ×5 | FTMO 1 bp (ASSUMED) |
|---|---|---|---|---|
| ES (cost 0.409; 0.859 with commission) | +0.1843 | −0.2247 / −0.6337 / −1.8607 | −0.6747 / −1.5337 / −4.1107 | −0.8157 |
| NQ (cost 0.266; 0.716 with commission) | −2.4287 | −2.6947 / −2.9607 / −3.7587 | −3.1447 / −3.8607 / −6.0087 | −3.4287 |
| SPY 2008–22 (assumed 1 bp) | +2.4780 | +1.4780 / +0.4780 / −2.5220 | — | +1.4780 |
| SPY 2008–15 | +4.8555 | +3.8555 / +2.8555 / −0.1445 | — | +3.8555 |

**All values reproduce exactly.** The figures in `22` §7 are correct
when rounded.

**One clarification for `22` §7.** SPY "net" uses a 1 bp **ASSUMED**
round trip. SPY is a supporting ETF view, not a tradable target, and its
positive gross is not an Aurum result.

## 4. Lesson (RE-38)

An interval reported in a transformed coordinate (here "reversal
magnitude", −ρ) must be either labelled at every use or converted back
to the estimate's own coordinate. The fix: intervals are published in
the estimate's signed coordinate; transformed bounds are labelled and
accompanied by their signed form.
