> **AUDIT 2026-10-14:** this document is superseded in part by `audit/AUDIT_REPORT.md` (adversarial audit). Several figures here are overstated or misreported; see the audit's errata table. The text below is the original, unedited.

# 17 · Capital acquisition decision

## Decision

**NO PURCHASE NOW.** No trading strategy is VALIDATED, so **no executable purchase recommendation is justified.**

**What the evidence does show:**
- **FTMO's 1-Step and 2-Step contracts can pay positive expected cash with zero or weak directional alpha.**
- **That value depends on three unmeasured quantities:**
  1. FTMO's real execution cost in R;
  2. the real size of losses beyond the stop (gaps, slippage);
  3. whether FTMO honours payouts.
- **The first two can be measured for free.** That is the next action (`18_…`).

## Gates that convert CONDITIONAL into executable

| Gate | Test | Pass condition | Cost |
|---|---|---|---|
| **G1 Cost** | P912 cost-ledger protocol on the FTMO Free Trial (US100.cash), ≥ 40 round trips at the strategy's own stop distances | Measured round-trip cost ≤ **0.04 R** for Card Z; S1's net expectancy stays ≥ its discovery-period value | £0 |
| **G2 Tail** | Same ledger: stop-fill slippage | No loss beyond **2.0 R**; < 5% of losses beyond 1.2 R. (At 1.25% risk, a 2.4 R loss breaches the 3% daily limit of 1-Step and Instant.) | £0 |
| **G3 Strategy** | S1 (or a successor) forward-tested on data after 2026-09-30 under the frozen rules | Pre-registered sequential test. Futility stop if the mean < −0.10 R after 40 trades. **Validation needs about 470 trades (≈ 2 years) for 5% one-sided significance at S1's +0.076 R and SD ≈ 1 R.** | £0 (time) |
| **G4 Contract** | Confirm the GBP checkout price, reward processing time and void-on-breach-while-pending rule from official FTMO pages or support, without signing up | Fee within +25% of the EUR × 0.8446 estimate; no rule that worsens the E18 variants | £0 |
| **G5 Conduct** | Read FTMO's prohibited-practices terms against the exact card (one intraday position, fixed 1–1.5% risk, no hedging across accounts) | No conflict | £0 |

- **Routes A and B (Card Z) need G1, G2, G4 and G5.** They do not need G3, because they claim no edge. **But they then remain bets on contract structure, not businesses with an edge.**
- **Route C (Card A) needs all five gates.**

## Route A — lowest-risk first payout: **CONDITIONAL**

| Item | Specification |
|---|---|
| Firm / product / size | **FTMO Instant, £4K account** (VERIFIED rules; one active Instant per trader) |
| Cost | €169 ≈ **£143** (ASSUMED conversion). **Single purchase, no re-buy.** Maximum loss £143. |
| Strategy | **Card Z (ZA-1), structural benchmark:** one rule-based intraday US100.cash position per day, symmetric 1R stop and 1R target as resting orders, flat by 15:55 ET. Skip ±2 min around restricted news. No discretion. **No market edge is claimed.** |
| Risk policy | 1.25% of size per trade (£50). Never above 80% of the remaining 3% daily room. |
| Evaluation | None (instant). |
| Funded procedure | Trade every eligible day. After the first reward, keep risk at 1.25%. |
| Payout policy | Request the maximum at the first eligible date (14 days). Keep 25% of the allowance as room. Flat while pending. Never retire voluntarily. |
| Expected outcome (E1, 10,000 paths) | Z0c: E[net] **+£36 ± 2**, median +£17, p10 −£143. **P(first payout) 57.6%**, median 18 trading days to cash. Z0t (0.061 R): −£7; P(first payout) 49.3%. |
| Stop conditions | The account breaches (the route ends; no re-buy); measured cost > 0.034 R (E14 break-even); a denied reward; any rule change. |
| Alternative | FTMO 1-Step 10K, up to 3 attempts (£200 maximum): P(first payout) 46.9%, E[net] £260 (Z0c) / £357 (S1). Slower (median 100 trading days) but higher EV. |

## Route B — fastest plausible first payout: **CONDITIONAL**

**Fast evaluation is not fast cash.** On FTMO 1-Step and 2-Step, the median *cash* date is 63–98 trading days even though passing can take 10–20. **Instant is the only route where cash, not just a pass, comes in under a month.**

| Item | Specification |
|---|---|
| Firm / product / size | **FTMO Instant, £20K account** |
| Cost | €749 ≈ **£633** (ASSUMED). Single purchase. Maximum loss £633. |
| Strategy | **Card Z** (as in Route A). **Do not use S1:** it is negative on Instant in every variant. |
| Risk policy | 1.25% (£250) per trade; daily-room guard. |
| Payout policy | As in Route A. First reward after 14 days; processing ASSUMED at 2 trading days. |
| Cash-flow plan | Day 0: −£633. Days 14–20: first request if the balance is above the start plus room. Then repeat requests each eligible cycle until breach. Payouts are not reinvested into a second Instant (one per trader). |
| Expected outcome (E1) | Z0c: E[net] **+£261 ± 11**, median **+£166**, p10 −£633, P(net > 0) 57.6%, **median 18 trading days to the first payout**. Z0t: +£48 ± 9, P(first payout) 49.3%, median 16 days. |
| Failure modes | Heavy-tail losses (E7 T3, with re-buys: −£570); 25% payout denial (−£266); 20% smaller drawdown (−£53). |
| Stop conditions | As in Route A, with a cost threshold of 0.057 R (E12). |

## Route C — maximum expected net cash: **CONDITIONAL** (all five gates; most demanding)

| Item | Specification |
|---|---|
| Portfolio (£2,500) | **FTMO 1-Step 70K** (£1,500 sub-budget, up to 3 attempts at £421) **+ FTMO 1-Step 10K** (£500, re-buy) **+ FTMO 2-Step 10K** (£500, re-buy; fee refunded with the first reward) |
| Strategy | **Card A (S1 ORB30-EOD)** on US100.cash in all three accounts (`06_…`). ρ ≈ 1: one signal copied, no hedging. |
| Risk policy | 1-Step: 1.0% per trade, halved after the first received payout (`post_payout_half`). 2-Step: 1.25–1.5% with `cap_to_target` (cap at 1.5%). |
| Payout schedule | Earliest maximum at every eligible cycle; flat while pending; keep 25% room. |
| Reinvestment | Realised payouts only. First into re-buys of a failed leg within its sub-budget. Then, once cumulative realised net ≥ £1,000 **and** G3 is passed, add one 2-Step 70K. Never exceed FTMO's $400K allocation. |
| Expected outcome (E11, 10,000 paths) | **S1:** E[net] 90d −£366, 180d +£777, **365d +£3,340 ± 57–73**. Median +£1,161 (independent legs) / −£1,046 (comonotone). P(net > 0) 46–61%. P(any first payout) 58–90%. **Z0c:** £2,125; 90d −£498, 180d +£372. |
| Downside | p10 −£1,659 (independent) to −£1,965 (comonotone). **With ρ = 1 the realistic case is close to comonotone**: about half the time most of the £2,500 is lost. |
| Robustness | Survives costs ≤ 0.04 R, −0.05 R degradation, discovery-only trades and 25% denial (1-Step 70K: £793 with S1). **Fails if S1's best 5% of trades do not recur**, and in the tail-shape attack on 1-Step's 3% daily limit. |
| Stop conditions | Live net mean < −0.10 R after 40 trades (futility); measured cost > 0.06 R; any denied reward; a rule change from E18's list; two consecutive 70K failures. |
| Smaller-budget variant (£1,000) | 1-Step 10K + 2-Step 10K, £500 each, Card A: E[net] £752; median +£484 / +£218; P(any payout) 58–81%. |

## The 15 questions

**1. Can prop-firm contractual structures produce positive participant EV without directional trading alpha?**
- **Yes, in expectation, for FTMO only:** 1-Step (all sizes), 2-Step 35K+ and Instant 4K/8K/20K (E1/E2/E14). Mechanism: a static or reward-reset floor makes the funded account an option worth about split × allowance (`04` §4c).
- **The conditions:** costs < 0.043–0.077 R; losses hard-capped near 1R; payouts honoured. Even then the median participant usually loses the fee or budget.
- **No for every priced futures plan.** Lucid is unknown (price).

**2. Which verified one-step account has the strongest economics?**
- **FTMO 1-Step 70K by mean:** £1,538 at zero alpha; £2,032–£2,160 with S1. It is the only product positive at a 0.061 R cost apart from 140K.
- **FTMO 1-Step 10K by downside:** positive median, 0% budget exhaustion.
- 140K has a higher mean but needs a budget above £1,000.

**3. Which verified two-step account has the strongest economics?**
- **FTMO 2-Step 70K:** S1 £2,708 (E7), and positive under every contract attack.
- 140K is higher (£3,877) at a 69% budget-exhaustion rate.
- At zero alpha, 2-Step is weak (£437).

**4. Which verified instant-funding account has the strongest economics?**
- **FTMO Instant 20K:** £538 with a £1,000 budget; £261 from a single purchase.
- It fails the 0.061 R cost, heavy-tail and 25% denial tests.
- Among futures, FN-DIRECT-50K is +$78 for a single purchase and negative with re-buys.
- QT Instant is CONFLICTING and not modelled.

**5. Which specific trading strategy best fits each product?**
- **FTMO 2-Step:** Card A (S1 ORB30-EOD).
- **FTMO 1-Step:** Card A at 1.0% (the consistency rule limits risk), or Card Z.
- **FTMO Instant:** Card Z only (S1 is negative).
- **Futures and Lucid:** none.
- **Every one of these strategies is unvalidated or edge-free.**

**6. What risk per trade should be used in evaluation and funded stages?**
- **FTMO 1-Step:** 1.0% (Card A), or 1.25–1.5% with `cap_to_target` (Card Z), in both stages. Halve after the first payout (Card A).
- **FTMO 2-Step:** 1.25–1.5% in both phases with `cap_to_target`, and funded with `payout_preserve`.
- **Instant:** 1.25%.
- **Never above:** 1.5%, 20% of the remaining allowance, or 80% of the remaining daily room.
- Below 0.8%, the 70K+ products are negative even at zero alpha (E4).

**7. What is the probability of receiving the first actual payout?**
- FTMO 1-Step 10K, £1,000 budget: **54–60%** within a year.
- One attempt: about 20%.
- 1-Step 70K: 35%.
- Instant 4K, single purchase: 57.6% within a median of 18 trading days.
- 1-Step 10K + Instant 4K portfolio: 92–97%.
- Futures plans: 0–52% (FN-DIRECT-50K is highest), but payouts are too small or capped to cover fees: every futures E[net] is negative.
- **All assume payouts are honoured.**

**8. What is the minimum trading edge required?**
- **FTMO:** net expectancy of **−0.074 R** (1-Step 140K) to **+0.011 R** (2-Step 20K) per trade. In other words, zero gross alpha suffices at a 0.025 R cost for 11 FTMO products. The maximum sustainable cost is 0.043–0.077 R. Losses must stay ≤ about 2 R.
- **Futures:** most evaluation plans need **+0.024 to +0.174 R net**. The futures instant/direct plans need −0.019 to +0.024 R net, i.e. still **+0.006 to +0.049 R gross**. FN-FLEX-50K is unreachable with an MNQ wide stop (sizing, not edge).
- **Lucid:** the price must fall below the break-even fee (`05` §4).

**9. Which product has the lowest expected cost per successful payout?**
- **FTMO 2-Step 10K:** £91 of fees per received payout with S1 (E7); £119 at zero alpha, single purchase (E1).
- Next, **FTMO 1-Step 10K:** £125 single / £190 with re-buys; average payout about £345.
- Instant 4K is £138–£162, but its payouts average only about £174.

**10. What is the best account purchase sequence under each budget?**
- See `12_…`.
  - £100: one 1-Step 10K.
  - £250: 1-Step 10K × up to 3.
  - £500: 1-Step 10K × up to 7.
  - £1,000: 1-Step 10K + Instant 4K (Card Z), or 1-Step 10K + 2-Step 10K (Card A).
  - £2,500: Route C.
  - £5,000: Route C plus a reserve, adding 2-Step 70K after validation.
- **Today, under every budget: NO PURCHASE.**

**11. What is the probability of losing the entire evaluation budget?**
- **P(budget exhausted) within 252 trading days:**
  - 0% for 1-Step 10K at budgets ≥ £500;
  - 50% for 1-Step 10K at £250;
  - 80% at £100 (one attempt);
  - 64% for 1-Step 70K at £1,000;
  - 80% for 140K at £1,000;
  - 19% for 70K at £2,500;
  - 0% for 70K at £5,000.
- **P(ending net negative)** is higher: 40–70% for most routes.

**12. What is the expected net cash over 90, 180 and 365 days?**
- **E20, 40,000 paths, £1,000 budget:**

  | Product × strategy | 90 days | 180 days | 365 days |
  |---|---|---|---|
  | FTMO 1-Step 10K, Z0c | −£65 | +£25 | +£241 |
  | FTMO 1-Step 10K, S1 | −£52 | +£62 | +£344 |
  | FTMO 1-Step 70K, Z0c | −£314 | +£498 | +£1,488 |
  | FTMO 1-Step 70K, S1 | −£250 | +£691 | +£2,110 |
  | FTMO 2-Step 70K, S1 | −£367 | +£576 | +£2,838 |
  | FTMO Instant 20K, Z0c | −£50 | +£189 | +£511 |

- **Every route is negative in expectation at 90 days.** Full tables are in `15_…`.

**13. Which account-strategy combinations survived robustness testing?**
- **FTMO 2-Step 70K/140K × S1 and FTMO 1-Step 70K/140K × S1 survived every contract and cost attack.** They fail the strategy attacks (S1 unvalidated; value concentrated in its best 5% of trades), and 1-Step also fails the tail-shape attack.
- **No combination survived everything** (`14_…`).

**14. What is the most economically defensible route to repeat payouts?**
- **FTMO 1-Step** (its max loss resets after each reward), with earliest-maximum extraction, never retiring a live account, and 1.0–1.25% risk.
- 10K is for bounded downside; 70K is for mean.
- It is conditional on G1, G2, G4 and G5, and on G3 if S1 is used.

**15. Should the operator purchase an account now or wait for stronger evidence?**
- **Wait.**
- **Run the free measurements in `18_…` first.** They decide whether FTMO's contract value survives real costs and stop fills.
- **If G1, G2, G4 and G5 pass:** Route A (maximum loss £143) becomes a defensible, bounded *paid test of payout honour*. It is still not a business with an edge.
- **No larger commitment (Route C) is justified until a strategy is validated (G3).**
