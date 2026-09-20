# P350 — Edge Acquisition & Capital Extraction Intelligence

**Date:** 2026-09-20
**Reproduce:** `apps/core/scripts/research/p350/bottleneck.py`
**Raw output:** [`bottleneck.json`](bottleneck.json)
**Package:** `aurum_core.capital` (leaf, contract 58, 0 broken, 15 tests)

> ## Phase 0 — The Primary Bottleneck
>
> **The brief's premise is half right, and the half it gets wrong matters
> more.**
>
> It is right that the bottleneck is not intelligence. Six milestones of
> edge measurement have produced **zero** validated edges — 333 DEAD
> statuses across the evidence directory and not one ACTIVE, VALIDATED or
> INFORMATIVE.
>
> It is wrong that the bottleneck is capital. A funded-account programme is
> **positive expected value at zero edge**, because a payout is many times
> the fee. Priced end to end — two evaluation phases, trailing funded
> drawdown, 24 payout cycles:
>
> | net expectancy / trade | combined pass | ELCE |
> |---|---|---|
> | −0.10 R | 0.0335 | **−$14,124** |
> | −0.05 R | 0.1083 | −$2,411 |
> | −0.03 R | 0.1621 | −$105 |
> | **0.00 R** | **0.2710** | **+$3,012** |
> | +0.05 R | 0.5137 | +$9,690 |
> | +0.10 R | 0.7372 | +$22,561 |
>
> **Minimum Viable Edge = −0.0271 R per trade.** ELCE crosses zero at
> *negative* expectancy.
>
> So the binding constraint is not prediction and not capital. At zero
> gross edge, net expectancy is exactly minus cost, and cost in units of
> risk is **spread divided by stop distance**:
>
> | round-trip cost | net expectancy | combined pass | ELCE |
> |---|---|---|---|
> | 0.00 R | 0.000 | 0.2710 | +$3,012 |
> | 0.02 R | −0.020 | 0.2126 | +$1,457 |
> | 0.03 R | −0.030 | 0.1810 | +$479 |
> | **0.05 R** | −0.050 | 0.1234 | **−$1,547** |
> | 0.10 R | −0.100 | 0.0414 | −$10,719 |
>
> **THE PRIMARY BOTTLENECK IS COST-PER-TRADE-IN-UNITS-OF-RISK, AND
> BEHAVIOURAL ADHERENCE TO A FIXED RISK FRACTION.** Both are execution
> disciplines, not research problems. Neither requires an edge. Neither
> requires more capital.

---

## The one caveat that could overturn all of this

**This model prices the stated rules. It does not price the firm's
willingness to honour them.** Counterparty risk — solvency, payout refusal,
retroactive rule changes, account termination on technicalities — is
entirely unmodelled and is plausibly the dominant real risk in the
structure. A programme with ELCE of +$3,012 on paper is worth nothing if
the payout does not arrive.

Nothing in this repository can measure that, and no amount of simulation
will. It requires verified payout records from named firms, which is
acquisition work, not research work. **Until it is done, every positive
number here should be read as an upper bound.**

## What the model assumes, stated plainly

| Assumption | Direction of error |
|---|---|
| Trades are independent draws at **fixed fractional risk** | Optimistic. Real traders oversize after losses. |
| No slippage beyond the stated cost | Optimistic. |
| Rule structures are **representative, not verified** | Unknown. Graded `ASSUMED` on every record. |
| The firm honours payouts | Optimistic, possibly decisively. |
| 24 payout cycles maximum | Conservative, deliberately. |

The i.i.d. assumption is the weakest link. It says a disciplined zero-edge
trader passes 27% of two-phase challenges. Whatever the real figure is, the
distance between it and 27% is **the behavioural deficit**, and that
distance is the actual research target this programme should have.

## Two defects found while building this

**The first model was wrong and the stress test caught it.** A single-phase
model returned ELCE of +$4,722 at zero edge, which would mean firms give
money away. Two omissions explained it: the **second evaluation phase**
(phase 1 passes 0.4627, phase 2 passes 0.5857, the pair passes 0.2710 — a
factor of 1.7 overstatement) and **trailing drawdown** on the funded
account, worth 5 to 7 points of cycle survival.

**A docstring claim was overstated and the data refuted it.** I wrote that
the zero-edge pass probability is independent of position size. It is not.
Lumpy bets overshoot barriers and waste the distance beyond them, and the
loss barrier is nearer in the cases that decide the outcome. On a 6%/12%
structure where the closed form gives 0.6667:

| risk per trade | steps to target | simulated pass |
|---|---|---|
| 1.00% | 6 | 0.6277 |
| 0.50% | 12 | 0.6081 |
| 0.20% | 30 | 0.6535 |
| 0.10% | 60 | 0.6604 |

It converges as the step shrinks, confirming both that the simulator is
sound and that the shortfall is real. **Betting bigger lowers a zero-edge
trader's odds** rather than merely resolving them faster.

## Phase 1 — Current Capability Inventory

| Asset | State |
|---|---|
| Falsification machinery | **Strong.** Rotation and day-shift nulls, multiplicity correction, reachability accounting, 58 import-linter contracts. |
| Market data | LSE Vault: 1-minute bars to 2020, calendar, yields, credit, insider, options flow. |
| Validated edges | **Zero.** |
| Deployment capability | **None.** No broker integration, no order router, no live risk engine, no execution venue. |
| Capital pricing | **New, this milestone.** |

**The deployment gap is the material one.** Aurum can measure and refuse;
it cannot place an order. Nothing in six milestones built execution.

## Phase 2 — Edge Inventory

| Classification | Count |
|---|---|
| DEAD | 333 |
| DECAYING | 54 |
| INSUFFICIENT | 18 |
| CANDIDATE | 9 |
| REJECTED | 9 |
| **VALIDATED / ACTIVE / INFORMATIVE** | **0** |

**Aurum possesses no evidence-backed edge.** The evidence gap is total, not
marginal.

## Phase 2A/2B — Persistent edges: what I can and cannot say

**What I can say, from this repository's own measurement.** M105 tested the
momentum family — 25 edges across 5 horizons and 13 instruments — and
returned **zero survivors**. Mean reversion (20 edges), volatility (10) and
seasonality (30) likewise. 145 candidates, zero SUPPORTED.

**What I cannot say, and will not pretend to.** That result does *not*
refute the published time-series-momentum, carry or volatility-risk-premium
literature. M105 tested daily OHLC at 1–20 day horizons on one instrument
set with a directional-lift method. Classic TSMOM uses 12-month lookbacks
on futures across decades. **These are different tests of different
claims.** Ranking persistent edges by "age of evidence, markets survived,
regimes survived" requires literature I cannot verify from this
environment, and recalling it from memory would be exactly the unsourced
assertion this programme exists to eliminate.

**The honest recommendation:** if the persistent-edge hypothesis is to be
tested, test it — implement 12-month TSMOM on the longest history available
and run it through the existing null machinery. That is a week of work, not
a literature review. **But note that Phase 0 says it is not necessary for
the first payout.**

## Phase 3 — Minimum Viable Edge Specification

| Requirement | Value |
|---|---|
| Net expectancy per trade | **> −0.027 R** |
| Equivalently, at zero gross edge | round-trip cost **< 0.027 R** |
| Risk per trade | fixed fraction, as small as the target allows |
| Reward:risk | **irrelevant** without an edge |
| Win rate | **irrelevant** without an edge |
| Trade frequency | irrelevant to the outcome; sets the clock |

Cost in R is spread ÷ stop distance. A 0.5-pip round trip against a 20-pip
stop is 0.025 R — just inside. Against a 10-pip stop it is 0.05 R, and the
programme is negative. **Stop distance is the control variable**, and it is
free.

## Phases 4–4D — Capital Acquisition Function and ELCE

Built and tested: `simulate_challenge`, `compute_elce`,
`minimum_viable_edge`, `expected_payouts`. Validated against the closed
form (0.5000 vs 0.5000 symmetric; 0.5539 vs 0.5556 on 8%/10%).

**Phase 4C could not be done.** "Documented payout operators, documented
longevity, documented account survival" requires verified external records.
I have no verified source and will not substitute recollection. It is the
highest-value missing input in this milestone, because it is the only thing
that would price the counterparty risk above.

## The thirty questions

**1. What is currently known?** That Aurum has no edge, that its
falsification machinery works, and that a prop programme is +EV at zero
edge provided cost stays under ~0.027 R.

**2. What is currently unknown?** Counterparty reliability; real behavioural
adherence; whether classic long-horizon edges survive on long history.

**3. Primary bottleneck?** Cost-per-trade-in-R and behavioural adherence.
Not edge, not capital, not intelligence.

**4. Highest-EV path to a first payout?** Pick the widest-stop, lowest-spread
instrument available; fix risk at a small constant fraction; trade a
mechanical rule with no discretion; accept a 27%-ish pass rate and budget
for ~3.4 attempts.

**5. To repeatable payouts?** Identical, repeated, with payout cycles taken
at the first eligible threshold rather than compounded inside the account.

**6. What should stop?** Signal discovery on daily OHLC — M105 closed it.
Options-flow research until the archive is old enough (M108, KF-017).
Insider-trade research until the vendor explains `filing_date` (KF-013).

**7. What should accelerate?** Execution capability. Aurum cannot place an
order. That is the gap between every finding here and any payout.

**8. What should Amir do next?** Verify the counterparty assumption before
committing capital: obtain documented payout evidence for two or three
named firms. Everything above is an upper bound until that is done.

**9. What should Aurum learn next?** Its own behavioural adherence, measured
— the gap between the 27% disciplined model and actual execution.

**10. What should it stop learning?** Whether a new indicator predicts
returns on daily bars. Six milestones is a sufficient answer.

**11. Which findings permanently change future research?** That the
Minimum Viable Edge is negative; that control days scale *against* event
count (M109); that an all-hours null manufactures 5×–30× effects (M108).

**12. Learning velocity?** Prefer questions whose sample size is the number
of *cells* rather than the number of control days (M109's confirmatory
design had fifty times the power of its per-cell phases).

**13. How does each payout improve the next?** Only through recorded
behavioural data. There is no statistical compounding — pass probability is
set by rules and expectancy, not by history.

**14. Which firms have the highest ELV?** **Cannot answer.** No verified
terms. The model ranks *structures*: prefer high drawdown-to-target ratio,
flat rather than trailing drawdown, no daily limit, low fee relative to
payout.

**15. Optimal account portfolio structure?** Structurally, many small
uncorrelated accounts beat one large one, because each is an independent
draw on the same barrier problem. **Unquantified here**, and it multiplies
counterparty exposure.

**16. How should payouts be reinvested?** Into execution infrastructure
first, since that is the binding gap, then into additional accounts.

**17. What maximises ELCE?** Minimising cost-in-R and never violating the
risk fraction. Both are free.

**18. Shortest path to self-funding Aurum?** Execution capability →
verified counterparty → disciplined mechanical deployment.

**19–21. Persistent edges — best evidence, fastest validation, highest
ELCE?** **Cannot rank without verifiable literature.** Phase 0 says none is
required for a first payout.

**22. Which edge to deploy first?** **None.** The Minimum Viable Edge is
negative; deploy cost discipline instead.

**23. Economically useless research areas?** Anything that cannot change a
deployment decision. By that test, most of M104–M109 was epistemically
valuable and economically inert — it told Aurum what *not* to trade, which
has value only once something is being traded.

**24. Highest decision value?** The Minimum Viable Edge being negative. It
changes the plan from "find an edge" to "control costs".

**25. Probability Aurum is pursuing the wrong bottleneck?** Before this
milestone, high — the roadmap targeted prediction. After it, the risk moves
to the counterparty assumption, which is unmeasured.

**26. What would a capital-extraction operator do differently?** Stop
researching. Verify the firms. Standardise one mechanical rule. Track
adherence, not alpha.

**27. Smallest evidence package before deployment?** Measured cost-in-R on
the chosen instrument; a written mechanical rule; verified payout evidence
for the chosen firm; a paper-traded adherence record.

**28. If only 90 days to self-fund?** Days 1–15 verify counterparty and
measure cost-in-R. Days 16–30 build order placement and a hard risk limiter.
Days 31–90 run challenges mechanically, logging every deviation.

**29. Single highest-ELCE project today?** Counterparty verification. It is
cheap, and every other number is conditional on it.

**30. What should Amir do tomorrow morning?** Write down the exact
instrument, stop distance and spread, and compute cost-in-R. If it exceeds
0.027, the programme is negative before a single trade — and no edge Aurum
could plausibly find would fix it.

## Standing of the claims

**VERIFIED FACT.** Aurum has zero validated edges: 333 DEAD, 0 ACTIVE.

**VERIFIED FACT (model).** The simulator reproduces the closed-form barrier
probability, and ELCE crosses zero at −0.0271 R per trade under the stated
structure.

**VERIFIED FACT (model).** Omitting the second phase overstates a programme
by a factor of 1.7; trailing drawdown costs 5–7 points; lumpy bets lower
zero-edge pass probability below the barrier ratio.

**NOT ESTABLISHED.** Any claim about a named firm. All rules are `ASSUMED`.

**NOT ESTABLISHED.** That a real trader achieves the model's discipline.

**NOT ESTABLISHED.** That payouts are actually paid. Unmodelled, and
possibly dominant.

**NOT ESTABLISHED.** Anything about persistent-edge literature.
