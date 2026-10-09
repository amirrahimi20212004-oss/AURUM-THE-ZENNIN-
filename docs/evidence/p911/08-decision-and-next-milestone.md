# P911 — Decision and Next Milestone

## Decision

| candidate | primary net expectancy (disc + val, base) | uncertainty | cost robustness | validation | negative controls | status |
|---|---|---|---|---|---|---|
| H1_OPEN_DRIFT | **+0.025 R** (holdout +0.052 R) | t 1.09; 95% CI −0.015 … +0.064; holdout t 1.52 (p 0.065); MDE 0.058 R | **fails conservative** (−0.000 R before the holdout); break-even ≈ 2.4 × base | fails Holm (0.47 / 0.93); positive in every period; no GER40 transfer | random direction p 0.011; day shift −0.032; placebo clock −0.014. No confound, but the mean excluding the top 1% is −0.022 R | **INCONCLUSIVE** |
| H2_EXT_REVERT | **−0.103 R** | t −2.59; CI −0.179 … −0.025 | worse at every cost | negative in all periods and every cell | worse than random direction (p 0.998) | **REJECTED** |
| H3_PD_REJECT | **−0.035 R** | t −0.57; CI −0.152 … +0.091 | gross ≈ 0; negative net | negative in all periods; 1 of 9 cells positive | not separable from random direction (p 0.17) | **REJECTED** |

**There is no validated edge.**
- No candidate is a VALIDATED RESEARCH CANDIDATE.
- None is eligible for the next governance stage.
- No paid challenge or deployment is recommended.

## What P911 established

1. **Two intraday mechanism families are rejected on fresh, preregistered
   evidence:**
   - **Reversion after extreme displacement.** Moves continue instead,
     consistently.
   - **Fading failed breaks of the prior session's extreme.**
2. **The one inherited lead, P808's opening drift, survives as a small,
   unresolved effect.**
   - It is positive in every period, on an independent feed, in a
     tradeable CFD form, flat by the close.
   - Its size, +0.025 to +0.05 R net at base costs, is at or below what
     11.75 years of two correlated indices can resolve.
   - It is concentrated in its largest winners.
   - It is erased by Dukascopy-sized spreads.
   - It does not appear at GER40's open.
3. **A data-integrity defect was caught before it could matter.**
   - HistData's documented clock is wrong.
   - Under the documented clock, every summer session would have been
     misaligned by one hour, a P834-class timestamp error.
4. **The binding constraints are now measurable and named:**
   - FTMO's actual spread at 09:35 ET;
   - the sample needed to resolve effects of about +0.03 R.

## Answers to the brief's questions

1. **Plausible mechanisms after P800–P910.**
   - Opening-auction continuation (H1) remains plausible but unproven.
   - Intraday reversion and level rejection are now rejected.
   - The ORB family, forced flows, cross-market information and trend
     on CFDs were already closed.
2. **Testable with the data Aurum has.**
   - In this session that means HistData M1 (bid only) for US500, US100
     and GER40, 2015–2026.
   - The LSE vault was not reachable, because there was no key.
3. **Falsifiable hypotheses.** H1–H3 are fully deterministic; their rules
   are in `rules.py` and frozen in `03`.
4. **Positive net expectancy after realistic costs?**
   - Only H1, and only under base or lower costs.
   - Not under conservative costs before the holdout.
   - Not established statistically.
5. **Survives validation, controls, multiplicity and regimes?**
   - Not multiplicity: H1 fails Holm.
   - Not transfer: GER40.
   - Not tail-independence.
   - Its controls do not show confounding.
6. **Credible route to compliant, repeatable payouts? Not yet.**
   - H1 would first need to be established.
   - It would then need FTMO's opening spread measured below about
     1–2 bp.
   - It would also need sizing for its −3.5 R gap-through tail against a
     3% daily limit, with US500 and US100 treated as one bet.
7. **If everything fails.** See below. The programme now has no untested
   intraday family with a positive prior that this data can resolve.

## The single highest-value next research action

**Measure FTMO's executable round-trip cost for US500.cash and
US100.cash at 09:35 ET.**
- Measure the spread at the 09:35 entry and at the 15:55 exit, plus
  slippage on market orders.
- Use the £0 FTMO free trial. It needs the user's sign-up; this
  environment cannot do it.
- Collect about 20 sessions.

**Why this beats more edge research right now:**
1. **It can kill H1 outright and cheaply.**
   - The break-even cost is about 2.4 × the base scenario (≈ 2.4 bp
     round trip).
   - The conservative scenario, about 2 bp, already erases H1 before the
     holdout.
2. **It is the same unknown that blocked P910's gate.** Closing it
   serves both milestones.
3. **The alternatives are much weaker:**
   - More historical search would re-mine the same 2015–2026 tape the
     programme has exhausted. P834's pipeline placebo "validates" 23% of
     null data.
   - Forward accrual takes years at about 500 trades a year: confirming
     +0.03 R needs roughly 4–7 times this sample.

**Proposed decision rule for that measurement.** It is to be frozen in a
P912 preregistration before any reading. The numbers below come from
P911 results and are therefore proposals, not P911 criteria.
- If the median round-trip cost plus slippage at 09:35 is above 2.4 bp:
  **terminate H1** for FTMO.
- If it is ≤ 1.0 bp: open **P912**, a forward, preregistered paper
  confirmation of H1 on untouched data. The confirmation would use
  frozen rules and an explicit sample-size target from P911's power
  numbers.
- Between the two: H1 stays INCONCLUSIVE and is deprioritised.

**Exploratory ideas parked for future preregistration** (none is a
result):
- "Extreme 90-minute moves continue to the close". This is the mirror
  of rejected H2, and it was suggested by a failed test. It needs data
  not used in P911.
- H1 with US500 and US100 treated as one risk unit. This is a sizing
  question, not an edge.
