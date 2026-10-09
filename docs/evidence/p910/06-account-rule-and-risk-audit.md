# P910 Phase 4 — Account Rule and Risk Audit (FTMO 1-Step 100K)

**Scripts and outputs.**
- Script: `apps/core/scripts/research/p910/risk.py`
- Output: `risk_audit.json`
- Engine: P906, unchanged
- Rules: re-verified 2026-10-09 (`00-p909-audit.md`, section 4)

## Settings (frozen in 01)

**Product and stream.**
- FTMO 1-Step 100K, fee $579 (see 00 for $560 at spot).
- Trading period unlimited, cut off at 12 months (H = 252).
- One trade a day, w = 0.5, winners' MAE ~ U(0, 0.6 R).

**Simulation.**
- N = 5,000 paths per cell, seed 910.
- Payout delay 5 days.
- $1,000 budget = one ticket. With "reinvest", payouts can fund a
  rebuy.

**Review denial.** 1.5% per claim at every level, from P906's
**JUDGEMENT** table: ≤ 14% of drawdown maps to the 10% row, with
survival 0.97.

**Risk levels.**

| risk per trade | k (losses to the 10% limit) | FTMO's guidance |
|---|---|---|
| 0.25% | 40 | |
| 0.50% | 20 | |
| 1.00% | 10 | FTMO's general guidance: "not to risk more than 1% per trade idea" |
| 1.40% | 7.14 | inside FTMO's "maximum recommended … 1% to 1.5%" |

**Compliance of 1.40%.** No published rule forbids it. The forbidden
practices are behavioural: overleveraging, "substantially larger
position sizes compared to your other simulated trades", and account
rolling. A **constant** 1.4% is not one of them, so it was run.

**Daily-limit check.**
- One loss at 1.4% is under the 3% daily limit, and so are two losses in
  a day.
- At ≥ 3.0% per trade a single loss breaches the limit (tested).

**Net-edge scenarios.**
- −0.10, −0.06, −0.03, 0, and +0.02 R per trade. These are conditional
  inputs; **none is measured**.
- **"mix"** draws one edge per path from those five values with weights
  0.2/0.3/0.3/0.15/0.05. That edge is **shared by every ticket and rebuy
  in the path**, so a rebuy repeats the same unknown edge and is not a
  fresh draw.

## Results

| risk (eval / funded) | net edge R | reinvest | P(breach 1st eval) | P(pass 1st eval) | P(still open at 12m) | P(first payout, 12m) | P(>=3 payouts) | E[net $] ± SE | P(net loss) | net p10 / p90 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.25% / 0.25% | -0.10 | no | 0.251 | 0.000 | 0.749 | 0.000 | 0.000 | -579 ± 0 | 1.00 | -579 / -579 |
| 0.25% / 0.25% | -0.06 | no | 0.102 | 0.000 | 0.898 | 0.000 | 0.000 | -579 ± 0 | 1.00 | -579 / -579 |
| 0.25% / 0.25% | -0.03 | no | 0.042 | 0.003 | 0.955 | 0.001 | 0.000 | -579 ± 0 | 1.00 | -579 / -579 |
| 0.25% / 0.25% | +0.00 | no | 0.021 | 0.011 | 0.969 | 0.007 | 0.003 | -574 ± 1 | 1.00 | -579 / -579 |
| 0.25% / 0.25% | +0.02 | no | 0.012 | 0.025 | 0.963 | 0.016 | 0.008 | -562 ± 3 | 0.99 | -579 / -579 |
| 0.25% / 0.25% | mix | no | 0.101 | 0.004 | 0.896 | 0.002 | 0.001 | -577 ± 1 | 1.00 | -579 / -579 |
| 0.25% / 0.25% | mix | yes | 0.101 | 0.004 | 0.896 | 0.002 | 0.001 | -577 ± 1 | 1.00 | -579 / -579 |
| 0.50% / 0.50% | -0.10 | no | 0.846 | 0.003 | 0.151 | 0.002 | 0.001 | -575 ± 2 | 1.00 | -579 / -579 |
| 0.50% / 0.50% | -0.06 | no | 0.661 | 0.028 | 0.311 | 0.019 | 0.009 | -542 ± 5 | 0.99 | -579 / -579 |
| 0.50% / 0.50% | -0.03 | no | 0.516 | 0.093 | 0.392 | 0.060 | 0.029 | -437 ± 11 | 0.95 | -579 / -579 |
| 0.50% / 0.50% | +0.00 | no | 0.371 | 0.214 | 0.415 | 0.162 | 0.108 | -85 ± 23 | 0.87 | -579 / +1,221 |
| 0.50% / 0.50% | +0.02 | no | 0.285 | 0.304 | 0.411 | 0.254 | 0.176 | +244 ± 29 | 0.80 | -579 / +2,697 |
| 0.50% / 0.50% | mix | no | 0.597 | 0.082 | 0.320 | 0.062 | 0.038 | -402 ± 14 | 0.95 | -579 / -579 |
| 0.50% / 0.50% | mix | yes | 0.597 | 0.082 | 0.320 | 0.061 | 0.036 | -414 ± 13 | 0.96 | -579 / -579 |
| 1.00% / 1.00% | -0.10 | no | 0.937 | 0.062 | 0.001 | 0.038 | 0.014 | -456 ± 13 | 0.97 | -579 / -579 |
| 1.00% / 1.00% | -0.06 | no | 0.847 | 0.148 | 0.005 | 0.109 | 0.057 | -82 ± 29 | 0.91 | -579 / -327 |
| 1.00% / 1.00% | -0.03 | no | 0.744 | 0.252 | 0.004 | 0.196 | 0.119 | +600 ± 47 | 0.82 | -579 / +4,083 |
| 1.00% / 1.00% | +0.00 | no | 0.619 | 0.377 | 0.004 | 0.319 | 0.223 | +1,861 ± 74 | 0.70 | -579 / +8,421 |
| 1.00% / 1.00% | +0.02 | no | 0.554 | 0.444 | 0.003 | 0.391 | 0.292 | +2,843 ± 91 | 0.65 | -579 / +11,985 |
| 1.00% / 1.00% | mix | no | 0.784 | 0.214 | 0.002 | 0.168 | 0.105 | +507 ± 49 | 0.85 | -579 / +3,021 |
| 1.00% / 1.00% | mix | yes | 0.784 | 0.214 | 0.002 | 0.176 | 0.120 | +521 ± 51 | 0.86 | -579 / +3,021 |
| 1.40% / 1.40% | -0.10 | no | 0.892 | 0.108 | 0.000 | 0.063 | 0.024 | -301 ± 22 | 0.94 | -579 / -579 |
| 1.40% / 1.40% | -0.06 | no | 0.798 | 0.202 | 0.000 | 0.136 | 0.065 | +257 ± 44 | 0.88 | -579 / +1,034 |
| 1.40% / 1.40% | -0.03 | no | 0.716 | 0.284 | 0.000 | 0.208 | 0.106 | +1,014 ± 65 | 0.80 | -579 / +4,940 |
| 1.40% / 1.40% | +0.00 | no | 0.657 | 0.343 | 0.000 | 0.263 | 0.146 | +1,981 ± 88 | 0.74 | -579 / +9,501 |
| 1.40% / 1.40% | +0.02 | no | 0.577 | 0.423 | 0.000 | 0.347 | 0.229 | +3,171 ± 113 | 0.69 | -579 / +13,432 |
| 1.40% / 1.40% | mix | no | 0.758 | 0.242 | 0.000 | 0.177 | 0.091 | +779 ± 60 | 0.83 | -579 / +3,932 |
| 1.40% / 1.40% | mix | yes | 0.758 | 0.242 | 0.000 | 0.177 | 0.123 | +1,068 ± 76 | 0.86 | -579 / +4,388 |
| 1.43% / 1.00% | -0.10 | no | 0.887 | 0.113 | 0.000 | 0.075 | 0.027 | -351 ± 17 | 0.94 | -579 / -579 |
| 1.43% / 1.00% | -0.06 | no | 0.798 | 0.202 | 0.000 | 0.152 | 0.083 | +133 ± 34 | 0.87 | -579 / +1,293 |
| 1.43% / 1.00% | -0.03 | no | 0.714 | 0.286 | 0.000 | 0.229 | 0.142 | +876 ± 54 | 0.79 | -579 / +4,947 |
| 1.43% / 1.00% | +0.00 | no | 0.612 | 0.388 | 0.000 | 0.330 | 0.232 | +2,109 ± 80 | 0.69 | -579 / +10,221 |
| 1.43% / 1.00% | +0.02 | no | 0.582 | 0.418 | 0.000 | 0.362 | 0.276 | +2,941 ± 96 | 0.67 | -579 / +13,029 |
| 1.43% / 1.00% | mix | no | 0.747 | 0.253 | 0.000 | 0.203 | 0.119 | +684 ± 53 | 0.82 | -579 / +3,849 |
| 1.00% / 1.00% +funded best-day | -0.06 | no | 0.847 | 0.148 | 0.005 | 0.090 | 0.032 | -72 ± 29 | 0.91 | -579 / -579 |
| 1.00% / 1.00% +funded best-day | +0.00 | no | 0.619 | 0.377 | 0.004 | 0.285 | 0.154 | +1,866 ± 74 | 0.72 | -579 / +9,321 |
| 1.00% / 1.00% +funded best-day | mix | no | 0.784 | 0.214 | 0.002 | 0.142 | 0.066 | +479 ± 49 | 0.86 | -579 / +3,021 |

## Reading the table

**1. Low risk does not mean safe here; it means the account never
finishes.**
- At 0.25% the 10% target is 40 R away. Even at +0.02 R, 96% of
  evaluations are still open after 12 months, and EV is the fee lost
  (−$562 to −$579).
- At 0.50% EV is negative unless the net edge is > 0. It is −$85 ± 23
  at exactly zero.
- The time limit is unlimited, so an open evaluation is not a loss. But
  no payout arrives inside the horizon.

**2. Positive EV at a negative edge is the payout option, not skill.**
- At 1.40% and net edge −0.06 R, EV is **+$257 ± 44** while 88% of
  paths lose money.
- P909's mixed policy (1.43%/1.0%) gives **+$133 ± 34**. This is an
  independent seed, and it reproduces P909's +$134.
- The option exists because the loss is capped at the fee and payouts
  are not.
- **Zero-edge (and negative-edge) simulations establish only this:**
  - *If* trade outcomes were i.i.d. with the assumed shape, a
    fixed-fee, uncapped-payout contract would have positive expected
    value for a sufficiently aggressive sizer.
- **They do not establish:**
  - that real outcomes are i.i.d. (fat tails, volatility clustering,
    gaps and correlated losing days all fatten the left tail and make
    breaches more likely);
  - that FTMO pays at the rates the engine assumes (the denial
    probability is judgement);
  - that any trader has the assumed win/loss shape;
  - anything about edge.
- Industry data in P909 (FPFX: 14% pass, 7% of traders paid) is lower
  than the engine's P(first payout) of 0.14–0.15 at −0.06 R. The engine
  is, if anything, generous.

**3. With rebuys correlated through a shared edge, rebuys add little.**
- At 1.00%, "mix" with reinvest gives $521 ± 51 against $507 ± 49
  without. At 1.40%: $1,068 ± 76 against $779 ± 60.
- Rebuys are funded only from paid rewards. A path whose edge is bad
  stays bad on every ticket.
- At −0.10 R every risk level has negative EV (−$301 at 1.40%, −$456
  at 1.00%).

**4. Repeat payouts.**
- P(≥ 3 payouts in 12 months) is at most **0.29**, and only at a
  **positive** +0.02 R edge with 1% risk.
- At exactly zero edge it is 0.15–0.22 at 1–1.4% risk; at −0.06 R it is
  0.06–0.07.
- Under the mixture it is 0.09–0.12.
- With Best Day applied on the funded account (an UNKNOWN rule) it falls
  to 0.066 under the mixture at 1%.
- The payout cycle after the first reward is **UNKNOWN**, and these
  figures depend on it (the engine uses 10 trading days).
- **Repeatable payouts are not supported** by anything measured.

**5. The EV ranking across risk levels is the convexity of the option.**
- The higher-risk rows have higher EV at every edge ≤ 0.
- This is exactly the "sprint" incentive P906 showed FTMO prohibits when
  it is taken to excess (account rolling, overleveraging). Within the
  1–1.5% band it is permitted.
- It is still not evidence that buying a ticket is wise, because the EV
  rests on the i.i.d. assumption and on a payout-denial rate nobody
  measures.

## Probabilities requested by the brief (1.40%, the most aggressive compliant level)

| net edge | P(breach) | P(pass) | P(first payout) | P(repeat ≥ 3) | EV after fees |
|---|---|---|---|---|---|
| −0.10 R | 0.892 | 0.108 | 0.063 | 0.024 | −$301 |
| −0.06 R | 0.798 | 0.202 | 0.136 | 0.065 | +$257 |
| 0 | 0.657 | 0.343 | 0.263 | 0.146 | +$1,981 |
| +0.02 R | 0.577 | 0.423 | 0.347 | 0.229 | +$3,171 |
| mix (shared edge) | 0.758 | 0.242 | 0.177 | 0.091 | +$779 |

**Which row applies is unknown.** It depends on the trader's net edge,
which nothing in P800–P910 has measured above zero.
