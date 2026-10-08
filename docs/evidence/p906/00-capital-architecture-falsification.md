# P906 — Capital Architecture Falsification

**Run:** 2026-10-08.
**Code:** `apps/core/scripts/research/p906/`. It is P905's engine, extended for:
- per-cycle profit minimums;
- payout-count limits;
- perpetual and positive-day consistency rules;
- claim denial;
- firm bans;
- payout delay.

Under its defaults it reproduces P905 to the dollar, which I checked on six accounts.

**Outputs:**
- `registry_v2.json`
- `checks.json`
- `conduct.json`
- `friction.json`
- `reprice.json`
- `thresholds.json`
- `levers.json`
- `stress.json`
- `summary.json`

**Target of the attack.** P905 said:
- Account architecture, risk architecture, payout rules and restart mechanics matter more than market edge.
- On FundedNext Rapid 50K, at zero edge, the sprint policy earns $2,356 a year on $1,000 of fees, with P(first payout ≤ 90 days) = 0.53.
- Sizing is worth more than +0.05 R of edge.

## 0. Verdict

**P905 breaks in five places. One part survives.**

1. **Its #1 account no longer exists.** FundedNext: *"Effective 10 July 2026, Rapid and Bolt accounts will no longer be available for new purchases or account resets."* P905's top recommendation could not be bought on the day it was written.
2. **Its optimal policy is a named prohibited practice at three of the five verified firms:**
   - FundedNext: *"Account Flipping: Maximum-risk activity to grow or blow accounts quickly"* and *"Account Rolling: Buying multiple Challenges to pass by chance rather than skill."*
   - Topstep: *"Account Stacking: repeatedly trading aggressively, hitting the Maximum Loss Limit (MLL) in one account"* then switching accounts — *"not permitted"*.
   - FTMO: *"overleveraging, overexposure, one-sided bets, account rolling"*.

   The P905 profile risks a third of the drawdown per trade and rebuys after every breach. That is a sprint-and-restart programme with no edge, which is almost word for word what these clauses describe.
3. **Its "zero edge" was frictionless zero.** For P905's own profile (small winners, 1–3 intraday trades, MES), the measured costs give friction of **0.061 R per trade at a 12-point stop**:
   - commissions $1.22 per round turn (Topstep's official fee table);
   - the P833 one-second stop-exit cost.

   The friction kill threshold is the net edge at which ECAV reaches zero. Among the accounts actually for sale it ranges from **+0.013 R** (Apex, which needs a positive edge) to **−0.079 R**. At the base friction, every futures account is ECAV-negative under the admissible policy. Under P905's own policy only MyFundedFutures Rapid clears it (−0.067 R), and only until conduct is priced: it then falls to **−$150**. **Once conduct is priced, every futures route is ECAV-negative.**
4. **Its sizing lever does not survive once policies are compared fairly.**
   - P905 measured sizing against a weak reference policy (k = 8, one trade a day).
   - Against an *admissible* policy that obeys the conduct rules (≤ 20% of drawdown per trade futures, ≤ 1.5% of balance FTMO, sized to clear the winning-day minimums), the P905 policy wins at some accounts and loses at others (section 5).
   - Once conduct risk is priced in, the P905 sizing *costs* $145 at the base case (FTMO 1-Step).
   - At FTMO 2-Step, P905's cell (2.5% of balance per trade when funded) drops from +$288 to **+$58 ± 47** once funded-stage conduct is priced.
5. **Its registry was wrong in ways that flattered it.** Corrected fields:
   - Flex funded: 5 days of at least $200 each, and 50% withdrawals → Flex ECAV −53%.
   - FTMO prices were euros read as dollars → 14% cheaper than real.
   - FTMO 1-Step: no fee refund.
   - Topstep 50K payout cap: $2,000, not $5,000.
   - Apex 50K drawdown: $2,000, not $2,500; maximum 6 payouts per account.

**What survives.** Under realistic friction, account choice is worth more than small edges:
- best versus worst available account: $990;
- best versus median: $538;
- +0.02 R of edge: $458;
- +0.01 R of edge: $242.

So "architecture matters as much as a small edge" holds. "Architecture matters more than edge" holds only against edges ≤ 0.02 R. "Architecture alone generates capital" holds in 83% of base-case worlds, but only at FTMO-class economics. It is +$144 to +$257 a year, with an 87–88% chance of losing the fee.

| probability | estimate |
|---|---|
| P905 materially correct | **0.10** |
| P905 partially correct | **0.60** |
| P905 fundamentally wrong | **0.30** |

## 1. Verified Rule Registry v2 (Phase 1)

`registry.py` / `registry_v2.json` carry, for every product, a per-field grade, source URL and direct quotation. Grades:
- **PRIMARY:** the firm's page, read 2026-10-08;
- **PRIMARY-SNIP:** the firm's page seen only as a search extract, because of HTTP 403;
- **AGGREGATOR**;
- **ASSUMED**.

| product | status | price | barrier | funded payout gate (quoted) | grade of decisive fields |
|---|---|---|---|---|---|
| FTMO 2-Step 100K (CFD) | sold | €540 ≈ $626, refunded | 10% + 5%; daily 5%, max 10% static | rewards "on request, after a minimum of 14 days"; 80% | PRIMARY / fee P800 |
| FTMO 1-Step 100K (CFD) | sold | €499 ≈ $579 (€439 promo), **no refund found** | 10%; daily 3% (from the midnight balance); max 10% trailing "only from end-of-day balances"; best day ≤ 50% of *positive days'* profit | on request after 14 days; 90% | PRIMARY / price PRIMARY-SNIP |
| Topstep 50K, Standard path | sold | $49/mo + $149 activation | $3,000 target (AGGREGATOR); $2,000 EOD MLL locking at $0; best day < 55% of target | 5 winning days of $150+; ≤ 50% of balance, **cap $2,000** | PRIMARY |
| Topstep 50K, No-Activation path | sold | $95/mo | as Standard | as Standard | PRIMARY |
| Apex 50K EOD (2026) | sold | $197 + $99 (AGGREGATOR) | $3,000; $2,000 EOD | safety net = drawdown + $100 "for the lifetime of the PA"; 5 days ≥ $250; best day < 50% since the last payout; $500 minimum; **max 6 payouts per PA**; 100% | PRIMARY-SNIP (403) |
| MFFU Rapid 50K | sold | $104.50/mo (AGGREGATOR) | $3,000; $2,000 intraday trail; 50% consistency in eval | $2,100 realised before the first payout, then $500 per cycle; daily; $500 minimum; 90%; "no reset" | PRIMARY-SNIP |
| FundedNext Flex 50K | sold | $69.99 (reset $77.99) | $2,500; $1,500 EOD locking at $50,100; 40% of target | **five Benchmark Days ≥ $200 + $500 per cycle; "Up to 50% (max $1,500)"**; 95% | PRIMARY (modified 2026-09-30) |
| FundedNext Direct 50K (instant) | sold | $169.99 | $2,000 EOD locking at $50,100; $1,000 soft DLL; **20% perpetual consistency** (all-time best day vs cycle profit) | $2,100 buffer + $800; **$1,200 per cycle**; ends after the 5th reward; 90%; one trade a week | PRIMARY (modified 2026-10-07) |
| FundedNext Rapid 50K | **discontinued 10 Jul 2026** | — | — | funded 40% consistency (PRIMARY) | PRIMARY |

**Incomplete, not ranked:**
- **Elite Trader Funding:** all pages returned 403.
- **Take Profit Trader PRO:** the funded rules are primary (no consistency; buffer = drawdown; 80% above the buffer; daily payouts), but there is no primary price or barrier.
- **Tradeify Lightning:** the rules are primary (50K: $2,000 EOD locking at $50,100; $1,250 DLL; consistency 20/25/30% by payout; $1,000 minimum), but there is no price.
- **Tradeify Growth / Select.**
- **FundedNext Legacy:** no barrier found.

**Restrictions recorded per firm:**
- **Overnight:** forbidden at every futures firm; FTMO CFD allows it.
- **News:**
  - Topstep: no "full Maximum Position Size directly into a scheduled major news event";
  - MFFU: no positions within 2 minutes of tier-1 releases;
  - FTMO standard accounts restrict news.
- **Inactivity:** FN Direct requires a trade every week; MFFU every 7 days; TPT PRO+ weekly.
- **Copy and stacking:**
  - FN allows copying "between accounts all registered to you".
  - MFFU forbids "identical or opposite strategies across unconnected accounts".
  - FTMO forbids manipulation "between connected accounts".
  - Topstep caps active XFAs at 5; Apex allows 20 PAs.
- **Scaling:** FTMO adds +25% every 4 months with 10% profit and 2 rewards.
- **Review clauses:**
  - Topstep: "We retain the right to reject profit claims if abuse is suspected."
  - MFFU: "Profits generated from prohibited trading practices will be confiscated."
  - FTMO: "forfeiture of any potential Rewards".
  - Apex: its homepage says "NO Payout Denials", while its User Agreement (per a third-party review) reserves the right to deny.

## 2. Conduct Rule Risk Assessment (Phase 2)

These are judgement probabilities that an account at this per-trade risk survives review through its payouts, anchored to the quoted clauses (`conduct.py`). No firm publishes enforcement rates. The values are stress inputs, not measurements.

| firm | 10% of DD | 20% | 25% | **33% (P905)** | 50% | dominant trigger for the P905 profile |
|---|---|---|---|---|---|---|
| FTMO | 0.97 | 0.85 | 0.75 | **0.45** | 0.15 | gambling / all-in / account rolling. At 1-Step, 33% of drawdown is 3.3% of balance, which mechanically breaches the 3% daily limit |
| FundedNext | 0.96 | 0.88 | 0.80 | **0.55** | 0.30 | "Account Flipping" and "Account Rolling" are named. 50% of drawdown equals the Direct DLL, which is FN's own definition of all-in |
| Topstep | 0.97 | 0.92 | 0.88 | **0.70** | 0.50 | "Account Stacking" is named. Several MLL hits in one day trigger the Responsible Trading Program: Consistency path only, $1,000 DLL, standard XFAs unavailable |
| Apex | 0.98 | 0.95 | 0.93 | **0.85** | 0.75 | the 2026 product has "NO MAE Rule"; the 50% consistency rule is the binding gate |
| MFFU | 0.97 | 0.93 | 0.90 | **0.80** | 0.70 | no risk clause; the buffer binds |

**Probability that the P905 profile survives operational review:**
- **0.67**, averaged across the five firms.
- **0.55** at the firm P905 ranked first.
- It compounds across the rebuy cycle. Topstep's stacking clause and FundedNext's rolling clause target exactly the *repeat* pattern, not one account.

## 3. Payout Approval / Denial Evidence (Phase 3)

| evidence | source type | says |
|---|---|---|
| ~7% of challenge buyers ever paid: 14% pass, ~45% of funded paid | FPFX dataset via Finance Magnates (Sep 2024), secondary | funded → paid conversion ≈ 0.45 |
| Topstep: 33.3% of funded-level participants received a payout (2025) | Topstep disclosure, reported by a third party | XFA survival to payout ≈ 1/3 |
| Topstep: 99.26% of payout *requests* approved (claimed March 2026) | Topstep on X, via PropScorer | denials are rare *once a request meets the rules*; elimination happens before the request |
| FTMO denied a payout for a ~$70 overage on planned 0.95% risk (Jan 2026) | complaint, PropScorer blog | risk-per-trade discipline is enforced at review, near 1% |
| FTMO denial for "slightly exceeding the 1 percent rule" (June 2025) | Sikayetvar complaint | same |
| Apex: "NO Payout Denials" on the homepage, but the User Agreement reserves denial, reduction, caps and delay | Apex site + third-party review | the advertisement and the contract diverge |
| WeFund, ERT, FunderPro denials: devices/IP, "stacking", "tick scalping", "arbitrage" | Trustpilot, unverified | denial reasons cluster on conduct, not on P&L |

**What earns approval:**
- consistent, repeatable sizing;
- trades that meet the rules;
- the consistency and winning-day thresholds reached naturally.

**What earns rejection or closure:**
- **Oversized risk:** FTMO cases near 1%.
- **Stacking or rolling:** named at Topstep and FN.
- **Device and IP sharing.**
- **Micro- or tick-scalping:** FN deducts profit when ≥ 40% comes from trades held under 10 seconds.
- **One-day passes:** these are not rejected but delayed. FTMO calls a 2-day pass "only possible in a very exceptional case", and the best-day rules convert a one-day spike into a wait.
- **Copy trading:** legal within one owner at FN; illegal across traders everywhere.

| P905 assumption | observed reality |
|---|---|
| every claim that meets the arithmetic gate is paid | requests are reviewed; conduct clauses are the stated grounds for denial |
| risk = drawdown/3 is a free choice | it is a named prohibited pattern at FN/Topstep/FTMO, and FTMO enforces near 1% of balance |
| rebuy after every breach is free | Topstep and FN name the rebuy pattern itself; MFFU Rapid has "no reset" |
| FN Rapid is the top account | discontinued 10 Jul 2026 |
| zero edge = zero cost | friction is 0.02–0.15 R per trade for this profile |

## 4. Friction Kill Threshold (Phase 4)

Friction in R = dollar cost per contract ÷ stop width per contract (`friction.py`).

**Inputs:**
- **Commissions and fees:** $1.22 per MES round turn (Topstep, PRIMARY). Range $1.00–1.60.
- **Entry half-spread:** 0.32 bp (P833, measured).
- **Stop exit:** 0.75 bp mean / 0.29 median / 2.75 p90 (P833, measured).
- **Winner exit:** limit order, plus a 0.3-tick missed-fill drift.

| case | 4-pt stop | 8 | 12 | 20 | 40 |
|---|---|---|---|---|---|
| best (limit entry, median exits) | 0.073 | 0.037 | 0.024 | 0.015 | 0.007 |
| **base** (market entry, mean exits) | 0.184 | 0.092 | **0.061** | 0.037 | 0.018 |
| worst (+1 tick entry slip, p90 exits) | 0.444 | 0.222 | 0.148 | 0.089 | 0.045 |

(R per trade at a 0.5 win rate; at 0.7 it is 10–15% lower.)

The P905 profile (small winners, 1–3 trades a day, intraday) implies stops of 8–12 points, so **base friction ≈ 0.06 R**.

**Kill threshold** = the net edge at which 12-month programme ECAV crosses zero (`thresholds.json`, N = 2,000 per cell):

| account | admissible policy | P905 policy | fails at base friction 0.06? |
|---|---|---|---|
| FTMO 1-Step 100K | −0.068 | −0.079 | no (margin 0.008–0.019 R) |
| FTMO 2-Step 100K | −0.046 | −0.089 | admissible yes; P905 cell no |
| Topstep 50K Standard | −0.045 | −0.032 | **yes** |
| Topstep 50K No-Activation | −0.038 | −0.031 | **yes** |
| FundedNext Flex 50K | −0.032 | −0.019 | **yes** |
| FundedNext Direct 50K | −0.029 | −0.046 | **yes** |
| MFFU Rapid 50K | −0.007 | −0.067 | **yes** (admissible) |
| Apex 50K EOD | **+0.013** | +0.018 | **yes: needs a positive edge** |
| FN Rapid 50K (discontinued) | −0.057 | −0.040 | — |

P905's own breakeven claim (−0.035 R on FN Rapid) reproduces at −0.040. The claim was right; the friction it had to beat was larger than P905 checked.

**Kill threshold for the programme:**
- Friction above **0.03–0.045 R per trade** kills every futures route under admissible sizing. That corresponds to MES stops tighter than about 20 points at base costs.
- MFFU survives to 0.067 R, but only with P905 sizing. MFFU does not prohibit it, yet the result turns negative (−$150) once its review risk is priced.
- Friction above **0.07–0.08 R** kills FTMO too.

FTMO is CFD; MES friction is used as a proxy there.

## 5. Edge Requirement Map (Phase 5)

Required **net** edge (R per trade, after friction) by account and target:
- 12-month programme, $1,000 of fees;
- "single account" = one purchase, no rebuy;
- "median path" = P(income > fees) ≥ 0.5;
- ADM = the better of 1 or 3 trades a day.

| account / policy | ECAV > 0 | P(pay ≤ 90d) ≥ 25% | ≥ 50% | single-account EV > 0 | payouts > fees (median path) |
|---|---|---|---|---|---|
| FTMO 1-Step / ADM | −0.068 | −0.003 | > +0.10 | −0.073 | +0.069 |
| FTMO 1-Step / P905 | −0.079 | −0.040 | > +0.10 | −0.086 | > +0.10 |
| FTMO 2-Step / ADM | −0.046 | +0.019 | +0.091 | −0.052 | +0.081 |
| FTMO 2-Step / P905 | −0.089 | > +0.10 | > +0.10 | −0.083 | > +0.10 |
| Topstep 50K Std / ADM | −0.045 | −0.063 | −0.025 | −0.048 | −0.026 |
| Topstep 50K Std / P905 | −0.032 | −0.042 | −0.027 | −0.034 | −0.025 |
| Topstep 50K NoAct / ADM | −0.038 | −0.062 | −0.026 | −0.039 | −0.018 |
| FN Flex 50K / ADM | −0.032 | −0.038 | +0.016 | −0.050 | −0.010 |
| FN Flex 50K / P905 | −0.019 | −0.034 | +0.005 | −0.022 | −0.011 |
| FN Direct 50K / ADM | −0.029 | −0.021 | +0.045 | −0.043 | −0.019 |
| MFFU Rapid 50K / ADM | −0.007 | +0.032 | +0.082 | −0.011 | +0.024 |
| MFFU Rapid 50K / P905 | −0.067 | −0.096 | +0.032 | −0.065 | +0.069 |
| Apex 50K EOD / ADM | +0.013 | +0.014 | +0.074 | +0.006 | +0.088 |
| Apex 50K EOD / P905 | +0.018 | +0.038 | > +0.10 | +0.012 | > +0.10 |

**Reading the map at a base friction of 0.06 R.** Add 0.06 to each entry to get the **gross** edge required:
- **ECAV > 0:**
  - FTMO 1-Step needs none.
  - FN Direct needs +0.014 (P905 policy) to +0.031.
  - Topstep needs +0.015 to +0.03.
  - FN Flex needs +0.028 to +0.041.
  - MFFU needs +0.053 admissible, or none with P905 sizing before conduct is priced.
  - Apex needs +0.07.
- **P(pay ≤ 90d) ≥ 50%:**
  - Topstep needs only +0.035.
  - Everything else needs +0.07 or more.

## 6. Stress-Test Results (Phase 6)

**Method.** 40 parameter worlds per scenario. In each world:
- 5 deployable accounts: Topstep Std, FN Flex, FTMO 2-Step, Apex EOD, FN Direct;
- 2 policies (P905 and admissible), plus admissible at +0.02 R;
- N = 500 paths each.

FTMO 1-Step, the base-case best account, was not in the stress set, so the "machine" rates below are lower bounds.

**Inputs per scenario:**

| | best | base | worst | catastrophic |
|---|---|---|---|---|
| friction (R per trade) | 0.01–0.03 | 0.04–0.08 | 0.08–0.14 | 0.12–0.22 |
| gross edge (R per trade) | 0 | 0 | −0.02–0 | −0.04 to −0.01 |
| win rate | 0.5 | 0.45–0.55 | 0.40–0.60 | 0.35–0.65 |
| denial | conduct table × 0.5 | × 1 | × 1.5 | × 2 |
| payout delay (days) | 2 | 5 | 10 | 20 |
| ban after this many breaches (P905 policy only) | none | 6 | 4 | 2 |
| fees | +0% | +0% | +25% | +50% |
| funded consistency imposed where none exists | — | — | 40% | 30% |

**Results:**

| | best | base | worst | catastrophic |
|---|---|---|---|---|
| **machine works**: some account/policy has ECAV > 0 at zero gross edge | 1.00 | **0.83** | **0.03** | 0.00 |
| the P905 policy itself has ECAV > 0 somewhere | 1.00 | 0.83 | 0.03 | 0.00 |
| best ECAV, median (p10 / p90) | $1,337 ($901 / $1,786) | $257 (−$20 / $787) | −$292 | −$158 |
| best P(pay ≤ 90d), median | 0.64 | 0.19 | 0.05 | 0.01 |
| policy choice (P905 vs admissible) adds more than +0.02 R | 0.30 | 0.70 | 0.88 | 0.00 |
| best-vs-median account adds more than +0.02 R | 0.63 | 0.43 | 0.78 | 1.00 |

**How often P905 survives:**
- Its zero-edge capital machine survives in **83% of base-case worlds**, but at **$257 median** instead of $2,356, with P90 0.19 instead of 0.53.
- It survives in **3% of worst-case worlds** and **none** of the catastrophic ones.
- In worst and catastrophic worlds the levers "beat" edge only because nothing makes money: every lever is moving a loss around.

## 7. Lever Ranking (Phase 7)

**Base case:**
- best available account: FTMO 1-Step 100K;
- admissible policy (1.4% of balance per trade in the challenge, 1.0% funded, one trade a day);
- net edge −0.06 R;
- base denial rate, a 5-day delay, a $1,000 budget;
- N = 6,000 per lever.

| rank | lever | Δ ECAV | Δ P90 | P(net loss) | note |
|---|---|---|---|---|---|
| 1 | +0.05 R edge | **+$1,450** | +0.08 | 0.72 | |
| 2 | execution: friction 0.06 → 0.02 R | **+$1,114** | +0.07 | 0.75 | equivalent to +0.04 R of edge, bought with wider stops and limit orders |
| 3 | account choice: best vs worst available | +$990 | — | — | best vs median: +$538 |
| 4 | 3 accounts, distinct streams (ρ 0.5), $3,000 | +$571 | +0.18 | 0.67 | +$2,315 of fees for +$571 |
| 5 | 3 accounts, copied (ρ 1), $3,000 | +$516 | +0.02 | 0.78 | no probability gain |
| 6 | +0.02 R edge | +$458 | +0.03 | 0.82 | |
| 7 | +0.01 R edge | +$242 | +0.02 | 0.84 | |
| 8 | fee budget ×2 | +$60 | +0.03 | 0.73 | the horizon binds, not the budget |
| 9 | consistency rule removed | $0 | 0 | — | FTMO 1-Step funded has none |
| 10 | **P905 sizing (with conduct risk)** | **−$145** | +0.08 | 0.85 | 8% of paths have a claim denied |

Per account at the base case (programme ECAV):

| account | programme ECAV |
|---|---|
| FTMO 1-Step | +$144 |
| FTMO 2-Step | −$204 |
| Topstep Std | −$305 |
| FN Flex | −$364 |
| FN Direct | −$424 |
| Topstep NoAct | −$429 |
| MFFU | −$829 |
| Apex | −$846 |

## 8. Strongest Arguments Against P905 (Phase 8)

| # | objection | evidence | verdict |
|---|---|---|---|
| 1 | Zero-edge ECAV is a friction-free fiction | friction 0.06 R base; every futures route is ECAV-negative at that level | **supported** |
| 2 | The optimal policy is prohibited conduct | FN "Account Flipping/Rolling", Topstep "Account Stacking", FTMO "overleveraging … account rolling" are quoted | **supported** |
| 3 | The top account is unavailable | FN Rapid discontinued 10 Jul 2026 | **supported** |
| 4 | The registry flattered the result | Flex −53% on corrected gates; FTMO prices understated 14%; Topstep cap $5,000 → $2,000 | **supported** |
| 5 | The sizing lever was measured against a straw man | against an admissible policy, P905's cell has the lower breakeven at 4 of 7 accounts and the higher at 3 (section 5). Once conduct risk is priced it turns negative (FTMO 1-Step −$145; MFFU −$150; FTMO 2-Step +$288 → +$58) | **supported** |
| 6 | Payouts are not guaranteed after rules are met | Topstep reports 99.26% approval of requests; complaints concentrate on conduct | **partly supported**: denial is rare for compliant requests and material for aggressive ones |
| 7 | Stacking is leverage, not architecture | copied stacks add ECAV linearly but no probability, and are named prohibited when combined with rebuys | **supported** for copied stacks; distinct-stream stacks still add P90 +0.18 |
| 8 | Account choice is just a fee arithmetic artefact | best vs median account = +$538, more than +0.02 R of edge, under realistic friction | **rejected**: account choice is a real lever |
| 9 | Without edge, nothing in the architecture produces capital | base: 83% of worlds have a positive-ECAV route, but with P(net loss) ≥ 0.8 and a median of $257 | **partly supported**: the machine exists only as a small, high-variance lottery |
| 10 | Rules change faster than the research cycle | FN Rapid discontinued, Apex rules rewritten 1 Mar 2026, Topstep caps changed, FTMO launched 1-Step, all within the year | **supported**: any architecture result has a half-life of months |
| 11 | The engine is optimistic | intraday trails on closed equity; no volatility clustering; continuous contracts | **supported, small**: it biases toward P905, so correcting it strengthens the falsification |

## 9–11. Probabilities

| claim | probability | basis |
|---|---|---|
| **P905 materially correct**: architecture produces capital without edge at the scale P905 reported, and sizing dominates | **0.10** | survives only in best-case friction (0.01–0.03 R) with conduct ignored; its #1 account is gone |
| **P905 partially correct**: account choice and rule geometry are levers comparable to or larger than a +0.01–0.02 R edge, but the zero-edge machine is marginal and aggressive sizing is not admissible | **0.60** | lever ranking 3 > 6 > 7 at the base case; best-vs-median beats +0.02 R in 43% of base worlds; machine in 83% of base worlds at a small scale |
| **P905 fundamentally wrong**: with realistic friction and conduct, architecture adds nothing material without edge | **0.30** | the worst-case scenario is plausible: ORB-like friction (0.08–0.14 R) is what P833 measured for real stops |

## The $1,000 question

> If Aurum had only $1,000 and the sole objective was generating capital for research, what exact prop-firm architecture would you deploy today, and why?

**Deploy:**
- **One FTMO 1-Step 100K** (~$579 at €499), keeping **$421 in reserve** for one rebuy.
- **Sizing:** 1.4% of the initial balance per trade (drawdown/7) in both the challenge and the funded stage. That is inside FTMO's stated 1–1.5% recommendation, and under the 3% daily limit with two losers.
- **Frequency:** one trade a day.
- **Stops:** wide enough that friction stays ≤ 0.03 R. At 0.06 R this account still clears; above 0.07 R its ECAV turns negative.
- **No stacking, no copy trading, no rebuy beyond the one.**

**Expected:**
- **ECAV +$255 ± 38** at the base case (friction 0.06 R, base review risk, 5-day delay, N = 6,000).
- P(any payout in 12 months) **0.145**.
- P(losing the fee) **0.88**.

**Why this and nothing else (base case, conduct priced):**

| alternative | ECAV | why it loses |
|---|---|---|
| FTMO 2-Step, P905 cell | +$58 ± 47 | collapses once funded risk is priced |
| FTMO 2-Step, admissible | +$233 ± 48 | about equal, but slower (P90 0.02) and costs more |
| Topstep 50K | −$305 | ECAV-negative |
| FN Flex 50K | −$364 | ECAV-negative |
| FN Direct 50K | −$424 | ECAV-negative |
| MFFU Rapid 50K | −$829 admissible, −$150 P905 | ECAV-negative |
| Apex 50K EOD | −$846 | ECAV-negative |

- **The futures products fail on their payout geometry.** Caps of $1,200–2,000, buffers of $2,100 and winning-day gates turn into a required gross edge of +0.015 to +0.07 R.
- **The P905 sprint is excluded** on conduct grounds and was worth less than nothing once priced.

**What this actually is.** It is a lottery ticket with a small positive expectation (6.7 se above zero), not a capital machine. Two selection caveats apply: the 1.4% cell was chosen among eight FTMO cells (`checks.json`), and the stress set did not include FTMO 1-Step.

**The better use of the first $150** is P908's friction measurement. Execution is the strongest non-edge lever: cutting friction from 0.06 to 0.02 R is worth +$1,114, four times this account's whole ECAV. Buy the FTMO account only if measured friction at the stops Aurum will actually use is ≤ 0.03 R.

## Limits

- Conduct probabilities are judgement anchored to quoted clauses. No firm publishes enforcement rates.
- FTMO (CFD) friction uses the MES model as a proxy.
- Apex and MFFU rules are PRIMARY-SNIP and their prices AGGREGATOR. Apex's payout cap is assumed absent, which is generous to Apex.
- The stress set excludes FTMO 1-Step, so the machine-survival rates are lower bounds.
- For FTMO 1-Step, the engine restarts the trail from the post-claim balance (ASSUMED). This raised its ECAV relative to P905's locked trail.
- Single-path Bernoulli streams: no volatility clustering, which would hurt every account.
