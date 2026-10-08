# P905 — Capital Acquisition Architecture

**Retrieved / run:** 2026-10-08. **Code:** `apps/core/scripts/research/p905/`
(`registry.py`, `engine.py`, `study.py`, `tables.py`). **Outputs:** `sweep.json`,
`surfaces.json`, `portfolio.json`, `levers.json`, `stacking.json`, `tables.json`.
**Companion:** `01-target-specification.md` (the RD3/RD4/deliverable-10 specification).

No market data enters this milestone. Every trade stream is synthetic: a Bernoulli
R-multiple (win rate w, winner b R, loser −1 R plus an optional overnight gap), with a
winner's adverse excursion drawn U(0, 0.6) R. The edge is a scenario set by the caller.
No strategy is assumed to exist. Nothing is backtested. No market parameter is optimised;
the only things searched are the acquisition levers (risk per trade, trade frequency,
payoff shape and fee budget), and only over a fixed grid.

## 0. Answer first

1. **Sizing decides acquisition outcomes. The edge does not, and neither does the firm.**
   - On FundedNext Rapid 50K at zero edge, moving from a "sensible" policy (risk = drawdown/8, one trade a day) to the ECAV-optimal one changes:
     - ECAV from **$641 to $2,319**;
     - P(first payout ≤ 90 days) from **0.08 to 0.53**.
   - That is worth **+0.025 R per trade of edge** on ECAV.
   - On P(payout ≤ 90d) it is worth more than **+0.05 R**, the largest edge tested.
   - At the reference policy, 6 of 13 accounts have *negative* ECAV and one (Topstep 50K, $12) is at zero. At their own optimal policy, all 13 are positive.
2. **The optimal policy is a two-stage shape: sprint the evaluation, then size the funded account to its payout gate.**
   - **Evaluation risk** is at k = 3–4 (a third to a quarter of the drawdown per trade) at 9 of the 11 evaluation accounts. k = 3 is the grid floor, and the extra lever run at k = 2 was better again, so the true optimum is below the grid.
     - FTMO 1-Step stops at k = 4 because its 3% hard daily limit would be breached by a single 3.3% loss.
     - FTMO 2-Step and Tradeify are flat across k.
   - **Funded risk** is k = 8–12 where the first claim needs only days or a small gate: FN Rapid, FN Flex, Topstep, FTMO 1-Step, Apex.
   - Funded risk is **k = 4** where a retained buffer of drawdown + $100 must first be earned: MFFU, ETF, Tradeify. There the funded stage is a second evaluation, and it is sprinted too.
   - **Why.** At zero edge, P(pass) is set by the barrier ratio and barely depends on variance. Higher variance therefore resolves each attempt sooner, which buys more attempts per year and fewer monthly fees.
3. **At zero edge, ECAV is positive at every ranked account under its own optimal policy.** That is a property of the payout geometry, not evidence of an edge:
   - fees are bounded;
   - payouts are a call option on the funded account;
   - breach losses stop at the floor.

   The friction-only scenarios set the boundary. On FundedNext Rapid, ECAV is **+$865 at −0.02 R** and **−$367 at −0.05 R** per trade, so **breakeven is about −0.035 R**. P834–P833 measured ORB friction burdens of 0.03–0.05 R per trade. So a strategy with no gross edge and ORB-like friction sits at ECAV breakeven: the programme is fee-and-friction arithmetic, and the firm's margin is exactly this gap.
4. **Edge value, against the levers.** Measured near zero on FN Rapid, +0.01 R adds **$918 of ECAV** and **+0.06** to P(pay ≤ 90d). In edge units:
   - **sizing:** worth ≥ 0.025 R (ECAV) and > 0.05 R (P90);
   - **stacking 3 accounts:** 0.042–0.046 R of ECAV;
   - **halving the fee budget:** −0.014 R;
   - **removing a 40% consistency cap:** +0.006 R of ECAV and +0.031 R of P90;
   - **4-stream diversification at ρ = 0.3:** +0.008 R.
5. **Multiple weak edges do not beat one strong edge of the same daily Sharpe.**
   - Vol-targeted portfolios are worse than or equal to the equivalent single stream on P(pay ≤ 90d) in 159 of 162 cells (by up to −0.07). On ECAV they are more than 2 se worse in 110 cells.
   - The exception: more than 2 se better in 8 cells, all on FTMO 1-Step, whose 3% hard daily limit punishes a fat daily tail.
   - Diversification is worth exactly its Sharpe arithmetic, √K/√(1+(K−1)ρ), and nothing beyond it.
   - Un-targeted stacking of streams (RAW) is leverage, not diversification. It helps cheap-retry accounts (Topstep) and destroys expensive single-attempt accounts (FTMO, ECAV < 0).
6. **Stacking scales ECAV linearly. Correlation decides only dispersion and speed.**
   - ECAV per fee dollar stays constant as accounts are added (FN Rapid 3.6×; Topstep 2.7–2.8×; FTMO 1-Step 4.4–4.6×).
   - Copy-traded stacks (ρ = 1) leave P(pay ≤ 90d) unchanged, at 0.54–0.55 on FN Rapid.
   - Stacks at ρ = 0.5 lift it to 0.85–0.93. P(net loss over the year) falls from 0.20 to 0.04–0.07.
   - Spreading the same signal across *different firms* is a partial substitute for spreading signals: failure correlation 0.65 versus 0.92–1.0.
7. **Dominated structures, at zero edge:**
   - Apex 50K (both variants), Elite Trader Funding 50K, MyFundedFutures Rapid 50K and Topstep 100K are Pareto-dominated, on ECAV, P(pay ≤ 90d), time to first payout and survival, by Topstep 50K, the FundedNext accounts or the instant archetype.
   - The common cause is a **payout buffer** (Apex safety net, MFFU/ETF buffer of drawdown + $100). It makes the funded account a second evaluation.
   - The undominated set, for different objectives:
     - **FundedNext Rapid 50K** — ECAV;
     - **FTMO 1-Step 100K** — ECAV per fee dollar and survival. FTMO 2-Step is dominated at zero edge by FN Rapid but ranks first at +0.02 R;
     - **Topstep 50K and FN Flex 50K** — payout frequency and P90;
     - **instant futures** — speed. This one is an ASSUMED archetype, not a verified product.

Every ranking and number below is conditional on the geometry registry, many fields of which are aggregator-grade or assumed (section 1). The registry is the binding uncertainty of this milestone, not the simulation noise.

## 1. Deliverable 1 — prop-firm geometry database (RD0)

`registry.py` holds 13 complete account types and 5 incomplete ones. Every account carries its fields in dollars, its drawdown kind, its payout gate and its per-field grades and sources. Grades:
- **OFFICIAL:** read on the firm's own page, 2026-10-08;
- **P800:** the 2026-09-24 registry;
- **AGGREGATOR:** a third-party site; sources disagree;
- **ASSUMED:** nothing was found.

| account | fee | target | DD (kind) | daily | consistency (eval / funded) | first claim | gate / buffer | cap | split | grade (weakest field) |
|---|---|---|---|---|---|---|---|---|---|---|
| FTMO 2-Step 100K | $540 1× (refunded) | 10% + 5% | 10% static | 5% hard | – / – | 10 days | – | – | 80% | P800 fee |
| FTMO 1-Step 100K | ~$580 1× (refunded) | 10% | 10% EOD trail (lock ASSUMED) | 3% hard | 50% best day / – | 10 days | – | – | 90% | AGGREGATOR fee/split |
| Topstep 50K | $49/mo + $149 activation | 6% | 4% EOD lock | none (TopstepX) | 50% / – | 5 win days ≥ $150 | – | 50% of balance, $5K | 90% | AGGREGATOR combine |
| Topstep 100K | $99/mo + $149 | 6% | 3% EOD lock | none | 50% / – | 5 win days ≥ $150 | – | 50%, $5K | 90% | P800 |
| Apex 50K EOD (4.0) | $197 1× + $99 | 6% | 5% EOD trail | none | – / 50% | 5 win days | buffer $2,600 | $2,000 ASSUMED | 100% | AGGREGATOR (403) |
| Apex 50K Intraday | $147 1× + $79 | 6% | 5% intraday | none | – / 50% | 5 win days | buffer $2,600 | $2,000 ASSUMED | 100% | AGGREGATOR |
| MFFU Rapid 50K | $104.50/mo | 6% | 4% EOD lock → funded intraday | none | 50% / – | daily | buffer $2,100 | – | 90% | AGGREGATOR |
| FundedNext Rapid 50K | $79.99 1× | 6% | 4% EOD lock | none | – / 40% ASSUMED | 3 days | gate $250 | $1,500 | 90% | OFFICIAL gates, P800 barrier |
| FundedNext Flex 50K | $69.99 1× (reset $77.99) | 5% | 3% EOD lock | none | 40% / – | 5 days | – | $1,500 | 95% | OFFICIAL |
| Elite Trader Funding 50K | $165/mo + $177 | 6% | 4% intraday | none | – / – | 8 days ASSUMED | buffer $2,100 ASSUMED | – | 100% | AGGREGATOR |
| Tradeify Growth 50K | $80 1× | 6% | 4% EOD lock | none | – / – | 5 days | buffer $2,100 | – | 90% | P800 UNVERIFIED |
| FN Stellar Instant 20K (CFD) | $480 ASSUMED | none | 6% EOD trail, no lock | none | – / – | at +5% | gate $1,000 | – | 70% | AGGREGATOR / ASSUMED price |
| Instant futures 50K (archetype) | $400 ASSUMED | none | 4% EOD lock | none | – / 40% | 5 days | gate $500 | $1,500 | 90% | ASSUMED composite |

**Incomplete:**
- FN Bolt: $99.99, daily payouts of $1,200 per cycle; target and drawdown not found.
- FN Legacy: $79.99 (25K); target and drawdown not found.
- FN Direct (instant): no price or drawdown found.
- Tradeify Lightning and Select: named only.
- MFFU Builder, Pro and Rapid EOD: named only.

**Other fields carried in `registry.py`:**
- **Overnight holding:** FTMO and CFD yes; every futures firm no, with a flat-by time (Topstep: 15:10 CT).
- **News:** FTMO restricts it on standard funded accounts.
- **Position limits:** FN Flex 3 minis / 30 micros; ETF 8 minis; Topstep 5 active XFAs.
- **Scaling:** FTMO adds +25% size every 4 months with 10% net profit and 2 rewards. This is OFFICIAL but not modelled, so it is upside.
- **Reactivation:** Topstep Back2Funded costs $599 / $699 / $829, at most twice. OFFICIAL.

**Changes against P800, found on 2026-10-08:**
- FTMO now sells a **1-Step** product: daily limit 3% of the prior close; max loss 10% EOD-trailing; best-day ≤ 50% of positive-day profit (not a breach).
- Topstep's combine consistency is reported as 50%, against P800's 55%.
- Apex 4.0 (1 March 2026) moved to one-time fees and EOD drawdown by default. Its 50K drawdown is reported as $2,500, against P800's 4%.
- MFFU now sells Rapid at $104.50, against P800's $63.

**Sources:** [FTMO trading objectives](https://ftmo.com/en/trading-objectives/), [FTMO scaling](https://ftmo.com/en/reward-growth-and-scaling-plan/), [FundedNext futures](https://fundednext.com/futures), [Topstep XFA rules](https://www.topstep.com/express-funded-account-rules). Aggregator sources: TradersPost, PropTradingVibes, PropFirmMap and fundedtrading.com, 2026. They disagree with each other. Apex and Elite Trader Funding returned HTTP 403, MFFU timed out, and Tradeify served template placeholders.

## 2. Deliverable 2 — the ECAV framework

ECAV is defined per programme: one account type, a $1,000 fee budget, 252 trading days, rebuy on every breach while the budget lasts.

> **ECAV = E[ Σ trader payouts (split × claim, plus refunded fees) − Σ (fees + resets + activations + monthly renewals) ]**

This is the brief's definition, (P(first payout) × payout value + expected future payouts − all costs), computed path by path rather than factorised. The factorised form double-counts when the first payout and later payouts are correlated, and they are.

**Engine (`engine.py`).** Each account is a state machine.
- **Evaluation phases.** Target, minimum days, consistency (best day ≤ c × profit, re-checked until satisfied, never a breach), daily limit (hard = breach, soft = flat for the day), time limit, monthly renewal.
- **Funded stage.**
  - Payout gates: first and cycle days, winning days ≥ a threshold, a profit gate, a retained buffer, a per-claim cap and fraction, a minimum withdrawal, and consistency per cycle.
  - Split.
  - FTMO fee refund on the first reward.
  - Activation fee.
- **Drawdown kinds.** static / EOD-trail / EOD-trail-locking-at-start / intraday-trail / intraday-trail-locking. Breach is checked intraday on each trade's adverse excursion.

**Outputs per programme:**
- P(pass);
- P(first payout ≤ 63 trading days, i.e. 90 calendar days);
- P(first payout ≤ 12 months);
- median days to first payout;
- E[income], E[fees], ECAV ± se;
- capital efficiency = E[income] / E[fees];
- payouts per year;
- survival = P(a funded account reaches its first payout);
- P(net loss);
- net 10th and 90th percentiles.

**Verification.**
- Static barrier, zero edge, ±1 R steps (8 R down, 12 R up): P(pass) = **0.399** (N = 4,000) against the closed form 8/20 = 0.400.
- Drifted walk (w = 0.55): **0.822** against 0.814, a 1.4 se gap.
- An off-by-one float defect at the target (12 R read as 11.999 R) was found by this check and fixed before any reported run.

**Known optimism, stated:**
- An intraday trailing high-water mark moves on closed equity, not on open profit peaks. This flatters Apex, ETF and MFFU-funded.
- Contracts are continuous.
- FTMO's scaling plan is not modelled.
- Payouts are assumed honoured.

**Known pessimism:**
- The horizon is 12 months.
- No payout accrues from a scaled account.

**Selection discipline.**
- Every account × 90 policy cells × 2 edges was run on N = 1,500.
- The best cell per objective was **re-run on N = 10,000 with a fresh seed**, and only the re-run is reported. Selection is therefore not inside the headline numbers.
- A fixed reference policy (k = 8 both stages, w = 0.5, one trade a day) is reported alongside, so that firm differences can be read without policy differences.

## 3. Deliverable 3 — account-type ranking

**Zero edge.** Each account at its own ECAV-optimal policy, confirmed at N = 10,000. Column notes:
- **P90†** is at the payout-speed-optimal policy, a different cell.
- **REF** is ECAV at the fixed reference policy.

| rank | account | ECAV ± se | P(pay ≤ 90d) at ECAV cfg | P90† | P(pay ≤ 12m) | median days to 1st | income / fees | survival | payouts / yr | REF ECAV | dominated by |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | FundedNext Rapid 50K | $2,356 ± 24 | 0.53 | 0.57 | 0.90 | 53 | 3.59 | 0.63 | 3.9 | $573 | – |
| 2 | FTMO 2-Step 100K | $2,180 ± 87 | 0.05 | 0.24 | 0.18 | 85 | 5.04 | 0.55 | 0.4 | $1,927 | FN Rapid |
| 3 | FTMO 1-Step 100K | $2,137 ± 50 | 0.33 | 0.33 | 0.36 | 24 | 4.69 | 0.86 | 1.7 | $1,693 | – |
| 4 | Tradeify Growth 50K (UNVERIFIED) | $1,871 ± 43 | 0.38 | 0.54 | 0.55 | 45 | 2.95 | 0.24 | 1.4 | −$27 | – |
| 5 | FundedNext Flex 50K | $1,758 ± 19 | 0.63 | 0.74 | 0.92 | 45 | 2.92 | 0.75 | 6.5 | $254 | – |
| 6 | Topstep 50K | $1,634 ± 20 | 0.73 | 0.77 | 0.95 | 36 | 2.71 | 0.64 | 6.5 | $12 | – |
| 7 | Instant futures 50K (ASSUMED) | $1,607 ± 19 | 0.91 | 0.91 | 0.92 | 10 | 3.01 | 0.71 | 3.7 | $1,640 | – |
| 8 | Topstep 100K | $1,101 ± 24 | 0.70 | 0.70 | 0.74 | 27 | 2.15 | 0.65 | 3.6 | −$535 | instant |
| 9 | MFFU Rapid 50K | $1,030 ± 30 | 0.48 | 0.48 | 0.53 | 32 | 2.10 | 0.29 | 2.2 | −$611 | Topstep 100K, instant |
| 10 | Apex 50K Intraday | $764 ± 32 | 0.33 | 0.37 | 0.43 | 43 | 1.83 | 0.29 | 1.2 | −$759 | Topstep 50K/100K, MFFU, instant |
| 11 | FN Stellar Instant 20K | $488 ± 15 | 0.71 | 0.71 | 0.71 | 3 | 1.51 | 0.46 | 1.8 | $134 | – |
| 12 | Apex 50K EOD | $382 ± 28 | 0.34 | 0.36 | 0.34 | 18 | 1.41 | 0.24 | 0.8 | −$879 | Stellar, instant |
| 13 | Elite Trader Funding 50K | $256 ± 26 | 0.34 | 0.34 | 0.34 | 26 | 1.28 | 0.23 | 0.8 | −$765 | Apex EOD, Stellar, instant |

**At +0.02 R.** The order changes at the top:

| rank | account | ECAV ± se |
|---|---|---|
| 1 | FTMO 2-Step | $5,698 ± 104 |
| 2 | FTMO 1-Step | $4,526 |
| 3 | FN Rapid | $4,272 |
| 4 | Tradeify | $3,507 |
| 5 | FN Flex | $3,325 |
| 6 | instant | $2,935 |
| 7 | Topstep 50K | $2,728 |
| 8 | Topstep 100K | $2,472 |
| 9 | MFFU | $2,073 |
| 10 | Apex Intraday | $2,026 |
| 11 | Apex EOD | $1,706 |
| 12 | ETF | $963 |
| 13 | Stellar | $961 |

At +0.02 R, MFFU, Apex (both variants) and ETF are dominated by five or more accounts. **FTMO's value is edge-elastic**: a 100K static account with uncapped claims pays for drift. **The futures firms' value is fee-and-cap-bound**: a $1,500 or $5,000 per-claim cap truncates the upside.

**Dominated, and why.**
- **Apex (both variants), ETF and MFFU Rapid.** A retained payout buffer of drawdown + $100 means the funded account must earn about +4.2–5.2% before the first dollar is payable. That is a second evaluation, with a trailing floor and no reset cheaper than a full fee. Apex's reported 30-day evaluation limit adds an expiry cost. These four have the lowest funded survival in the registry (0.23–0.29), together with Tradeify (0.24), which carries the same P800 buffer but survives in the ranking on an $80 one-time fee (UNVERIFIED).
- **Topstep 100K.** It is a 3% drawdown against a 6% target at twice the 50K's monthly fee. The 50K geometry, 4% against 6%, is strictly better per dollar.
- **FTMO 2-Step.** Dominated on speed (P90 0.05 at the ECAV policy) but not on ECAV per fee dollar (5.0×, the highest). It is the right account only for a patient, edge-bearing book.

**Optimal by statistical profile:**
- **No edge, speed objective:** instant futures (if a real product matches the archetype), then Topstep 50K / FN Flex.
- **No edge, value objective:** FN Rapid 50K, FTMO 1-Step.
- **Verified edge ≥ +0.02 R:** FTMO 2-Step and 1-Step 100K, which have the largest uncapped claims.
- **High payout frequency:** Topstep 50K, FN Flex (6.5 payouts a year).

## 4. Deliverables 4–5 — barrier surfaces and the optimal statistical profile (RD1)

`surfaces.json` covers the following grid, run as a single attempt per cell (N = 1,500 per cell, 1,890 cells, plus 18 overnight-gap cells at N = 3,000):
- 10 archetype geometries;
- win rate 0.2–0.8;
- k (drawdown / risk) 3–16;
- edge 0 / +0.02 / +0.05;
- 1 or 4 trades a day.

All archetypes are a 50K account with a 6% target and a 4% drawdown; only the field under study changes.

**P(pass), zero edge, one trade a day** (rows w, columns k = 3 / 4 / 6 / 8 / 12 / 16):

| geometry | w = 0.3 | w = 0.5 | w = 0.7 |
|---|---|---|---|
| static | .38 .38 .38 .41 .37 .29 | .37 .39 .39 .39 .26 .13 | .42 .41 .34 .24 .08 .03 |
| EOD trail, locking | .25 .27 .26 .27 .26 .24 | .25 .27 .26 .25 .22 .13 | .27 .27 .26 .23 .09 .02 |
| EOD trail, no lock | .25 .26 .25 .25 .24 .23 | .24 .25 .25 .24 .21 .13 | .25 .25 .24 .23 .09 .02 |
| consistency 30% | .15 .20 .26 .26 .26 .24 | .25 .26 .26 .25 .22 .13 | .27 .28 .26 .23 .09 .02 |

**Barrier-crossing map, what it says:**
1. **At zero edge, P(pass) is set by the barrier, not the profile.**
   - Static: ≈ dd/(dd+target) = 0.40.
   - Any trailing floor: ≈ 0.25. The trail removes about 38% of the pass probability.
   - Win rate and risk do not move this. Only time censoring does: low variance (high k) with a high win rate cannot reach the target in 252 days.
   - Locking at start versus not locking is worth +0.01–0.02.
2. **Edge rotates the surface.**
   - At +0.05 R the best static cell is w 0.8, k 4–6 (P(pass) 0.75); at zero edge it was 0.42.
   - Under edge the optimal k rises to 6–12, because more trades before the barrier let the drift accumulate. Without edge the optimal k falls, because there is nothing to accumulate.
   - **The optimal risk per trade depends on the edge, and the edge is unknown. So sizing must be a function of validated edge, not a constant.**
3. **High win rate with small winners (negative skew) is favoured** on every geometry with a consistency rule or a win-day count.
   - With a 30% consistency rule at zero edge and k ≤ 8, P(first payout) is 0.01–0.05 at w = 0.2 against 0.16–0.20 at w = 0.7.
   - Lumpy (positive-skew) profiles breach consistency.
   - On static geometries without consistency, w is nearly neutral at zero edge.
4. **Frequency.** Four trades a day at the same per-trade risk quadruples daily variance.
   - With a 2% hard daily limit, P(pay) falls from 0.30 to 0.11.
   - On an intraday trail it falls from 0.18 to 0.14.
   - With no daily limit it is neutral. Frequency is a variance lever, not a separate dimension. The relevant quantity is daily risk / drawdown = √n / k.
5. **Holding period.** A mean overnight gap of 0.15–0.40 R on losers, mean-preserving, moved P(pass) by ≤ 0.035 on static and trailing geometries. Holding period matters through the *rules*: no overnight at futures firms, hard daily limits at FTMO. The gap itself barely matters.
6. **Two-step versus one-step.** Phase 1's P(pass) is the same; the second phase halves P(first payout), 0.15 against 0.30.
7. **Instant.** At zero edge P(first payout) is 0.59–0.79 at w ≥ 0.5 (0.25–0.74 at w = 0.2), because there is no evaluation barrier; you pay for it in the fee.

**The optimal statistical profile (deliverable 4).** From the confirmed ECAV-optimal cells:
- **Evaluation:**
  - per-trade risk = drawdown / k with k ≈ 3 and n = 3 trades a day, i.e. daily σ ≈ 0.4–0.6 × drawdown;
  - win rate 0.5–0.7 with winner 0.43–1.0 R (skew 0 to −0.87, excess kurtosis −2.0 to −1.2);
  - holding intraday;
  - frequency high enough to resolve in 5–30 days.
- **Funded:**
  - k ≈ 8–12 at one to three trades a day, i.e. daily σ ≈ 0.1–0.2 × drawdown;
  - win rate ≥ 0.5;
  - negative skew where consistency or win-day rules apply.
- **Efficient frontier.** Each account's ECAV-optimal and P90-optimal cells differ (section 3, P90† against P90). Speed is bought with ECAV:
  - FTMO 2-Step: from $2,180 ECAV / P90 0.05 to P90 0.24 at lower ECAV;
  - Tradeify: from 0.38 to 0.54.

  The frontier is narrow for FN Rapid, Topstep 50K and the instant archetype, where both objectives agree.

## 5. Deliverable 7 — portfolio construction (RD2)

`portfolio.json` tests:
- 6 geometries;
- K = 1/2/4/8 streams at per-stream edge 0/0.01/0.02;
- correlation ρ = 0/0.3/0.6.

Each portfolio is vol-targeted to one stream's daily risk and compared with **ONE**: a single stream with the portfolio's daily Sharpe, e√K/√(1+(K−1)ρ). Un-targeted stacking of the same streams is reported as **RAW**.

| FTMO 2-Step, e = 0.02, K = 8 | ECAV | P90 |
|---|---|---|
| portfolio ρ = 0 | $5,937 | 0.124 |
| equivalent single stream | $5,883 | 0.142 |
| portfolio ρ = 0.3 | $3,606 | 0.064 |
| equivalent single stream | $3,766 | 0.094 |
| RAW ρ = 0 (8 × risk) | −$120 | 0.028 |

| Topstep 50K, e = 0.02, K = 8 | ECAV | P90 |
|---|---|---|
| portfolio ρ = 0 | $788 | 0.135 |
| equivalent single stream | $885 | 0.146 |
| RAW ρ = 0 | $2,902 | 0.467 |

(This stage used the fixed reference policy, k = 8, so Topstep is shown at a poor policy; compare only within the table.)

**Answers:**
- **What matters, in order:**
  1. daily Sharpe, i.e. edge per unit of daily risk;
  2. daily risk relative to the drawdown (the sizing lever, section 6);
  3. rule fit (skew against consistency or win-day rules);
  4. holding time, through rules only.

  Correlation and K matter only through (1).
- **Diversification benefit** is exactly √K/√(1+(K−1)ρ) in Sharpe:
  - K = 8, ρ = 0: × 2.83;
  - K = 8, ρ = 0.3: × 1.61;
  - K = 8, ρ = 0.6: × 1.25.

  At matched Sharpe the portfolio is not better than the single stream on P90 in 159 of 162 cells (the other 3 are within +0.004), by up to −0.07. On ECAV it is more than 2 se worse in 110 cells and more than 2 se better in 8. A sum of Bernoulli streams is a thinner-tailed day. The funded option values tails, while a hard daily limit punishes them; so the 8 exceptions are all FTMO 1-Step (3% hard daily limit). Diversification has value beyond Sharpe only against a tight hard daily limit.
- **Failure correlation and drawdown reduction** follow from the same arithmetic. Vol-targeting holds drawdown risk constant by construction. Without vol-targeting (RAW), more streams mean more risk, not less.
- **Multiple weak edges against one strong one.** They are equal at equal Sharpe; weak edges lose when ρ > 0. Eight uncorrelated +0.01 R streams are worth one +0.028 R stream. At ρ = 0.3 they are worth one +0.016 R stream. Since the edge universe P902–P904 actually found contains no validated stream at all, this is a statement about arithmetic, not an opportunity.

## 6. Deliverable 9 — edge-value sensitivity (RD5)

Base: FundedNext Rapid 50K at its confirmed ECAV-optimal policy (k_eval 3, k_funded 8, w 0.7, n 3, $1,000 budget), N = 10,000 per cell.

| edge (R/trade) | −0.05 | −0.02 | 0 | +0.001 | +0.005 | +0.010 | +0.020 | +0.050 |
|---|---|---|---|---|---|---|---|---|
| ECAV | −$367 | $865 | $2,319 | $2,380 | $2,749 | $3,236 | $4,227 | $8,228 |
| P(pay ≤ 90d) | 0.20 | 0.39 | 0.53 | 0.53 | 0.56 | 0.59 | 0.66 | 0.85 |
| P(net loss) | 0.78 | 0.44 | 0.22 | 0.22 | 0.18 | 0.13 | 0.09 | 0.00 |

| lever (vs the base at zero edge) | Δ ECAV | edge-equivalent | Δ P90 | edge-equivalent |
|---|---|---|---|---|
| sizing: reference k 8/8 instead of optimal | −$1,678 | −0.025 R | −0.45 | beyond −0.05 R |
| sizing: k_eval 2 (below the grid) | +$214 | +0.003 R | +0.14 | +0.021 R |
| sizing: k_eval 7 (3 + 4) | −$1,486 | −0.021 R | −0.42 | beyond −0.05 R |
| budget $500 instead of $1,000 | −$1,014 | −0.014 R | −0.02 | −0.003 R |
| budget $2,000 (and $4,000) | +$408 | +0.005 R | −0.01 | 0 (saturates: the horizon binds, not the budget) |
| funded consistency removed (40% → none) | +$522 | +0.006 R | +0.20 | +0.031 R |
| funded consistency tightened (40% → 30%) | −$331 | −0.005 R | −0.10 | −0.014 R |
| stack 3 accounts, copy-traded (ρ = 1), $3,000 | +$4,805 | +0.042 R | +0.01 | +0.002 R |
| stack 3 accounts, independent (ρ = 0), $3,000 | +$5,333 | +0.046 R | +0.37 | beyond +0.05 R |
| diversify: 4 streams ρ 0.3 at +0.01 R vs 1 stream at +0.01 R | −$155 | – | −0.11 | – |

**Ranking of what moves capital acquisition, in edge units:**
1. **Sizing policy.** 0.025 R of ECAV; on P90, more than the whole +0.05 R edge.
2. **Account stacking.** About 0.04 R of ECAV per two extra accounts, linear in account count.
3. **Fee budget, up to the horizon cap.** 0.014 R.
4. **Consistency rule.** 0.006 R of ECAV, but 0.03 R of P90; choose accounts without one.
5. **Edge.** +0.01 R is worth $918 and +0.06 P90. A +0.001 R edge is worth $61, within the simulation noise.

This agrees with P901: "acquisition is constrained by rules and risk management, not by edge". It now holds across 13 account types, not only FN Rapid Pro.

## 7. Deliverable 8 — stacking architecture (RD6)

`stacking.json` covers:
- sequential (1 slot, budget $1,000 or $3,000);
- simultaneous K = 3 ($3,000) and K = 5 ($5,000) at account correlation ρ = 1 (same signals), 0.5 and 0;
- a cross-firm mix (FTMO 1-Step + Topstep 50K + FN Rapid);
- evaluation + instant (FN Rapid + instant archetype).

Each slot uses its first account's confirmed policy. N = 6,000.

| zero edge | ECAV | P90 | P(net loss) | income / fees | failure corr. |
|---|---|---|---|---|---|
| FN Rapid, sequential, $1,000 | $2,350 | 0.52 | 0.21 | 3.59 | – |
| FN Rapid, sequential, $3,000 | $2,735 | 0.53 | 0.12 | 3.25 | – |
| FN Rapid × 3, ρ = 1 | $7,231 | 0.54 | 0.20 | 3.59 | 0.92 |
| FN Rapid × 3, ρ = 0.5 | $7,447 | 0.85 | 0.07 | 3.57 | 0.17 |
| FN Rapid × 5, ρ = 0.5 | $12,557 | 0.93 | 0.04 | 3.57 | 0.14 |
| Topstep 50K × 5, ρ = 0.5 | $9,163 | 0.99 | 0.07 | 2.84 | 0.04 |
| FTMO 1-Step × 5, ρ = 0.5 | $16,216 | 0.86 | 0.21 | 4.49 | 0.30 |
| FTMO 1-Step + Topstep + FN Rapid, ρ = 1 | $7,890 | 0.65 | 0.27 | 3.82 | 0.65 |
| same mix, ρ = 0.5 | $8,116 | 0.81 | 0.20 | 3.85 | 0.32 |
| FN Rapid + instant, ρ = 1 | $5,945 | 0.86 | 0.10 | 3.05 | 0.18 |

**Findings:**
1. **Sequential versus simultaneous.**
   - Sequential spending is capped by the 12-month horizon. FN Rapid spends only $1,215 of a $3,000 budget, so tripling the budget adds 16% of ECAV.
   - Simultaneous stacks spend the capital and scale ECAV about linearly (×3.1 for 3, ×5.3 for 5).
   - **Capital efficiency (income / fees) is invariant to stacking.** Stacking scales the machine; it does not improve it.
2. **Correlation sets the probability and dispersion, not the mean.** At ρ = 1 (one strategy copied), the 3-stack has the same P90 and the same P(net loss) as a single account. Its ECAV triples, but so does its loss in the bad state. P(net loss) falls to 0.03–0.07 only when account correlation falls to ≤ 0.5. That requires *different trade streams per account* (different instruments, sessions or families), not copies.
3. **Diversified firm.** Copying one signal across three *firms* (ρ = 1) gives failure correlation 0.65 between the FTMO and Topstep slots, against 0.92–1.0 within one firm. Different geometries breach on different paths, so firm diversity buys back part of the signal diversity. It costs ECAV per fee dollar, 3.8 against 4.5 for FTMO alone.
4. **Evaluation + instant.**
   - Pairing a cheap evaluation with an instant account gives the highest P90 per dollar at zero edge: 0.86 at $2,907 of fees, failure correlation 0.18.
   - The instant leg pays early, in a median of 10 days, while the evaluation leg is still running.
   - Conditional on the ASSUMED instant geometry.
5. **Optimal allocation and reinvestment.**
   - Allocate across ≥ 3 accounts at ≥ 2 firms with ≤ 0.5 cross-account trade correlation.
   - Size each by section 4's two-stage policy.
   - Rebuy on breach while the per-account ECAV estimate is positive.
   - Reinvest payouts into new slots only while the measured payout rate supports the account's ECAV-positive edge band (section 6: ECAV turns negative near −0.035 R).
   - **Scale the stack only after live measurement confirms the slot's edge is above that band.**

## 8. Deliverable 10 and RD3/RD4

See `01-target-specification.md`, which covers:
- per-challenge target profiles;
- the optimal challenge and instant-funded profiles;
- the synthetic strategy families that could produce them;
- the synthetic payout-engine specification.

## 9. Deliverable 11 — P906+ roadmap

| milestone | question | why it is next | kill criterion |
|---|---|---|---|
| **P906 Registry verification** | Read every ASSUMED and AGGREGATOR field from a primary source. Priority: FN Rapid funded consistency, Apex buffer / cap / limit, instant futures prices, FTMO 1-Step lock / split / fee, MFFU buffer. | The order of the top seven rests on fields graded below OFFICIAL; the registry is the binding uncertainty. | Any ranked account whose decisive fields stay unverifiable is dropped from deployment. |
| **P907 Rule-compliance audit of the optimal policy** | Do k_eval ≤ 3, three-trades-a-day sprints breach the "gambling", "max risk per trade" or "consistent lot size" clauses in each firm's terms? | The ECAV-optimal policy is extreme. If prohibited, it is worth nothing and the next-best admissible cell must be priced. | A firm whose terms forbid the sprint is re-ranked at its best admissible policy. |
| **P908 Friction ledger per account** | Measure round-trip friction in R for the profile in `01-target-specification.md` (w 0.5–0.7, small winners, 3 trades a day) on MES/MNQ one-second data. | ECAV breakeven is ≈ −0.035 R; small-winner profiles pay friction 3× a day; P833/P834 burdens are 0.03–0.05 R. | Friction ≥ 0.035 R per trade at the profile kills the zero-edge programme. |
| **P909 H1 fresh pre-registration (from P904)** | SPY−TLT month-end on never-examined 2002–2007 data. | The only surviving signal candidate. Its value is now known: +0.01 R ≈ $918 ECAV per FN Rapid slot. | As registered in P904. |
| **P910 Live micro-pilot** | One FN Rapid 50K + one Topstep 50K at the two-stage policy, logging every fill and every rule touch. | Converts the simulator's assumed rules into measured ones. Costs < $250. | Any rule behaviour that diverges from the registry. |
| **P911 Stack design** | Only after P906–P910: three or more slots at two or more firms with distinct streams (ρ ≤ 0.5). | Stacking is the largest positive lever (+0.04 R per two accounts), but only once the per-slot ECAV is measured and positive. | Measured per-slot ECAV < 0 over the first 30 slot-weeks. |

## 10. Limits of this milestone

1. The registry is the result. Most fields that drive the futures rankings are AGGREGATOR or ASSUMED (section 1); only FN Flex, FTMO 2-Step's barrier and Topstep's XFA rules are wholly OFFICIAL. The instant-futures archetype and the FN Stellar price are assumptions, not products.
2. Zero-edge ECAV is positive at every ranked account under its optimal policy. That is the payout option and is real only if:
   - (a) the firm honours payouts on high-variance accounts;
   - (b) the policy is admissible under the firm's conduct terms (P907);
   - (c) friction stays below about 0.035 R per trade (P908).

   None of the three has been measured.
3. Synthetic Bernoulli trades have no volatility clustering, no regime and no serial correlation. Clustered losses would lower funded survival.
4. The intraday-trail simplification (closed equity) flatters Apex, ETF and MFFU-funded. They are dominated anyway.
5. The k grid's lower edge (3) binds for the evaluation stage, so the true optimum is more aggressive than reported. The lever run at k = 2 confirms the direction (+$214, +0.14 P90).
