# Options Volatility Stage 0: Results (2026-11-12)

**Verdict: NO-GO.** Direct volatility trading of 10:01 QQQ same-day-expiry options with MMF fails the frozen feasibility
rule. It fails **even in the favourable scenario**, which assumes MMF's predictive distribution is exactly right.

**Status:** MMF unchanged: **forecasting skill demonstrated, economic value unproven.** No economic route found via
options.

**Scope.**
* Run once, under `STAGE0_SPEC.md` v1.0 plus `STAGE0_AMENDMENT_1.md`, after hash verification.
* Outcome-blind: only 09:58–10:03 ET quotes were bought, and nothing after 10:03 was read.
* No realised option P&L, no closing quotes, no Stage 1, no protected data.

## Spend

| Item | Value |
|---|---|
| Owner confirmations (2026-11-12) | Credit ≥ $0.10; monthly allowance ≥ $0.10; licensing for internal, non-displayed historical research use confirmed |
| Re-quote immediately before download | **$0.0229** (limit $0.10) |
| Downloads | 168 of 169 requests; one attempt each. 2013-08-09 returned HTTP 502 and, per the no-retry condition, stays missing. 742,724 bytes. Hashes in `fetch_log_stage0.json` |
| Billed amount | Not visible to Aurum; expected about $0.02 |

## Structural feasibility

**Usable dates: 107 of 169** (G1 passes: ≥ 101). Breakdown (`usability_diagnostic.json`):

| | 2013 | 2014 | 2015 | 2016 | Total |
|---|---|---|---|---|---|
| Usable | 5 | 28 | 32 | 42 | **107** |
| < 5 two-sided strikes at 10:01 (no update in 09:58–10:01, so no record printed) | 27 | 14 | 9 | 3 | 53 |
| Wing strike missing or off target | 1 | 2 | 5 | 0 | 8 |
| Download failed | 1 | — | — | — | 1 |

The early weekly series were thinly quoted. Usability improves steadily through 2016.

**Costs, observed at entry; the exit is assumed:**
* iron-fly round trip (entry spread, assumed equal exit spread, fees) median **$11.60 per unit**;
* that is **25% of the credit** and **19% of the maximum loss**;
* long-straddle premium median $58.

**Implied versus forecast, ex ante:**

| Measure | Value |
|---|---|
| log(straddle-implied / MMF): mean, sd, p10–p90 | +0.08, 0.37, −0.34 to +0.47 |
| log(model-free / MMF): mean, sd | −0.04, 0.45 |
| corr(log implied, log MMF) | **0.83** (EWMA: 0.66) |

**MMF largely agrees with the option market.** Implied variance sits on average only about 8% above MMF in straddle
terms (and 4% below for the model-free strip), and the two move together.

## Feasibility estimate (scenario-based; not an upper bound)

Statistics are summed over traded dates, $ per one-unit structure.

| Scenario / cost | Trades (short / long vol) | Estimate | SE | z | z beyond always-trade |
|---|---|---|---|---|---|
| **SA favourable, base (gated)** | 24 (11 / 13) | +$149 | $284 | **0.53** | 0.53 |
| SA, stress (gated: > 0) | 16 | +$92 | $241 | 0.38 | 0.38 |
| SA, exit 2× spread | 14 | +$75 | $232 | 0.32 | — |
| SA, exit 3× spread | 9 | +$35 | $181 | 0.19 | — |
| SB realised-variance noise removed, base | 24 | +$150 | $286 | 0.53 | — |
| SC fat conditional tails, base | 28 | +$173 | $275 | 0.63 | — |
| SD half information, base | 6 | +$15 | $152 | 0.10 | — |
| EWMA driver, SA base (for G5) | 37 | +$332 | $326 | 1.02 | — |

**Unconditional rules, every usable date, favourable scenario, base costs:**
* always iron fly: −$913 (z −2.5);
* always long straddle: −$1,176 (z −2.3);
* naked short straddle (descriptive only): −$1.85 per date.

Under MMF's own view, prices are close to fair, and **costs make every-day trading negative**.

| Gate | Requirement | Result |
|---|---|---|
| G1 data | ≥ 101 usable dates | **PASS** (107) |
| G2 detectable (favourable scenario) | z ≥ 2.487 | **FAIL** (0.53) |
| G3 stress costs | estimate > 0 | PASS (+$92) |
| G4 beyond the normal VRP | z_incremental ≥ 2.487 | **FAIL** (0.53) |
| G5 MMF above EWMA | estimate(MMF) > estimate(EWMA) | **FAIL** ($149 vs $332) |

## Interpretation

**Size of the shortfall.** Even if MMF were exactly right and every option price wrong by the difference, the
best-case edge on these dates is about **0.5 standard errors**. A later Stage 1 could not detect it. With all 169
dates usable, z would be only about 0.67. Every alternative scenario and every wider exit cost lowers the estimate,
and the half-information scenario all but eliminates it.

**Why.**
* MMF's forecast is highly correlated with implied variance (0.83): the market already prices most of what MMF knows.
* The remaining disagreement is small relative to spreads of about a quarter of the credit.

**Why G5 fails.** EWMA's larger *apparent* edge comes from disagreeing more with the market. It is not evidence of
EWMA skill: EWMA is the worse forecaster (MMF audit). This is a reminder that "disagreement with implied" is not edge.

**The normal variance risk premium.** It does not appear in these entry-state quotes at a size that survives costs.
Both always-trade rules are negative under MMF's distribution. Stage 0 cannot measure the premium itself, which would
need outcomes, and that is not pursued.

## Limitations (unchanged and disclosed)

* **Basis.** QQQ vs NQ variance is assumed equal.
* **Measure.** Risk-neutral vs real-world measures are not separated.
* **Exit spreads.** The 15:55 spreads are unobserved assumptions.
* **In-window ratios.** MMF's error ratios come from the same window.
* **Stale strikes.** Strikes with no quote update drop out (2013 especially).
* **Deployment.** Options are not deployable in futures prop-firm accounts.
* **Console crash (no effect on results).** The run's final console print failed on a numpy boolean. This happened
  *after* the write-once results file was saved with `default=str`, so G2 and G4 appear there as the string "False".
  The results are unaffected and the run was not repeated.

## Recommendation

**NO-GO for direct volatility trading** (Route 1) at this instrument and horizon.
* Close VE-R1 without Stage 1.
* Do not purchase closing quotes or any further option data for this question.

With Route 1 (options) closed and Route 3 (S1 gating) a NO-GO, MMF remains a forecasting component with no
demonstrated economic route. **Route 2** (the cross-strategy information-intensity test, $0 on 2012–2016) is the only
open idea, with low prior and low power for economic magnitudes. It should run only on explicit owner request.
