# 14 · Robustness and adversarial falsification

**Aim.** Every apparently positive result was attacked, using E7 (alternative trade distributions), E12 (costs), E13 (payout denial and delay), E17 (strategy degradation), E18 (rule changes), E19 (overfitting), E9/E11 (correlation) and the engine tests (calculation errors).

**Settings:**
- £1,000 budget;
- standard risk 1.25%;
- 252 trading days;
- E[net] in £.

## 1. Attack matrix on the surviving FTMO products

| Attack | 1-Step 10K | 1-Step 70K | 2-Step 70K | 2-Step 140K | Instant 20K |
|---|---|---|---|---|---|
| **Baseline Z0c** (zero alpha, 0.025 R) | 249 | 1,538 | 437 | 700 | 538 |
| Higher spreads: cost 0.04 R (E12) | 122 | 929 | 58 | 212 | 239 |
| Slippage shock: cost 0.061 R (E12) | **−44** | 209 | **−332** | **−282** | **−64** |
| Heavy tails, Student-t(3), losses up to −3R (E7, T3) | **−176** | **−265** | 288 | 565 | **−570** |
| Loss clustering, GARCH vol (E7, G) | **−411** | **−509** | 2,053 | 2,428 | **−594** |
| Payouts 10% denied (E13) | — | 994 | 84 | — | 135 |
| Payouts 25% denied + 21-day delay (E13) | −50 | 223 | **−362** | — | **−300** |
| Fee +25% (E18) | 172 | 778 | 230 | over budget | 77 |
| Split −10 points (E18) | 187 | 1,248 | 278 | 495 | 260 |
| New payout cap of 1% of size (E18) | **−160** | **−346** | **−242** | **−155** | **−575** |
| Drawdown −20% (E18) | 81 | 660 | 153 | 267 | **−53** |
| 30% payout consistency added (E18) | 216 | 1,343 | 439 | 705 | 538 |
| **S1 full** (Card A) | 359 | 2,160 | 2,710 | 3,877 | **−387** |
| S1 −0.02 R (E17) | 195 | 1,295 | 1,715 | 2,397 | −474 |
| S1 −0.05 R: smaller winners / larger losses (E17) | **−4** | 411 | 634 | 844 | −558 |
| S1 without its best 5% of trades (E17) | **−376** | **−750** | **−884** | **−896** | −610 |
| S1 discovery-period trades only (E17) | 12 | 487 | 849 | 1,261 | −545 |
| S1, half the opportunities (E17) | 77 | 782 | 655 | 1,343 | −385 |
| S2 (rejected strategy; E7) | 509 | 1,945 | 1,244 | 1,574 | −193 |
| S3 (rejected strategy; E7) | **−236** | **−635** | **−714** | **−689** | −615 |

Bold marks results that turn negative.

## 2. What was destroyed

1. **The zero-alpha result on FTMO 1-Step and Instant does not survive realistic tail shapes.**
   - The same zero mean and cost, with Student-t losses (capped at −3R) or volatility clustering, turns 1-Step 10K, 1-Step 70K and Instant 20K negative.
   - **Mechanism:** their **3% daily loss limit**. At 1.25% risk, any loss beyond 2.4R (a gap or slippage through the stop) breaches the account in one trade.
   - **2-Step**, with its 5% daily limit and static floor, *gains* from variance.
   - **Consequence:** Card Z on 1-Step or Instant is safe only if per-trade losses are hard-capped near 1R: a resting stop order, no trading through scheduled news, flat before weekends. **That must be verified by measurement, not assumed.**
2. **Any 0.06 R execution cost removes zero-alpha value everywhere except 1-Step 70K/140K.**
3. **A new payout cap of 1% of size per payout destroys every product.** FTMO has no such cap today (VERIFIED). This is a rule-change risk only.
4. **S1's value lives in its top 5% of trades.** Remove them and every product is negative. That is typical of a breakout strategy, and it is exactly what a non-validated edge looks like.
5. **S2, a strategy rejected for a negative net edge (−0.028 R), still shows positive FTMO EV.**
   - That proves **positive account EV is not evidence of a trading edge**. The contract pays for variance plus a mildly negative drift.
   - S3 (−0.084 R) is negative everywhere: below about −0.05 R even the contract cannot rescue a strategy.
6. **FTMO Instant fails almost every attack.** It survives only the baseline, the higher spread (0.04 R), a fee increase and a split cut.

## 3. What survived every attack except the 1%-of-size payout cap and S1's tail removal

- **FTMO 2-Step 70K and 140K with S1 (Card A).** Positive under:
  - costs up to 0.04 R (S1 already carries its measured costs);
  - −0.05 R degradation;
  - discovery-only trades;
  - halved opportunities;
  - 25% denial with a 21-day delay (2-Step 70K: £400; E13);
  - heavy-tail and clustering *zero-alpha* variants.
- **FTMO 1-Step 70K and 140K with S1.** The same, except they turn negative under the tail-shape attack on zero alpha.

**These survive only because S1 is assumed to keep at least its discovery-period distribution.** S1 is **NOT VALIDATED** (`07_…`): its discovery period is net-negative, Holm p = 0.114, and one year holds 54% of the profit. Surviving a contract-level attack does not repair a strategy-level failure.

## 4. Other attacks

| Attack | Result |
|---|---|
| **Correlated account failures** (E9, ρ = 1) | Parallel 70K accounts: median −£2,107 and exhaustion 52–64%. **No diversification exists with one strategy.** |
| **Account termination** | Modelled as denial with closure (E13). Breach termination is native to the engine. |
| **Overfitted risk policy** (E19) | Selection bias +£5.6 on average across 924 searched configurations, so not material. **Strategy-subset uncertainty (±£6,000) dominates.** |
| **Incorrect drawdown calculation** | 30 unit tests across every rule type, plus a brute-force reference. Three engine bugs (two-step double pass, pass-day counted as funded, zero-amount payouts) and one loader bug (`cycle_min_profits` dropped) were **found by these checks and fixed before the final run**. |
| **Incorrect cash accounting** | The ledger invariant NET = RECEIVED − FEES is reconciled per path (test). |
| **Contract misread** | All FTMO rules quoted verbatim from official pages on 2026-10-14. Two items are ASSUMED (GBP price, processing time); the reset fee is UNKNOWN (re-buy modelled at full price, which is conservative). |
| **Simulation convergence** | Standard errors are 1–5% of the means for every headline cell. E20 used 40,000 paths. |

## 5. Verdict

| Product × strategy | Verdict |
|---|---|
| FTMO 2-Step 70K/140K × S1 | **Survives contract and cost attacks; fails the strategy-validation attack.** CONDITIONAL. |
| FTMO 1-Step 70K/140K × S1 | Same, and is also tail-sensitive through the 3% daily loss limit. CONDITIONAL. |
| FTMO 1-Step 10K × S1 | Thin: ≈ 0 at −0.05 R; £12 on discovery-only trades. CONDITIONAL-WEAK. |
| FTMO 1-Step (any) × Card Z | **Fails the tail-shape and 0.061 R attacks** (10K–35K). CONDITIONAL on measured hard-capped losses and cost ≤ 0.04 R. |
| FTMO 2-Step × Card Z | Fails at 0.061 R and at 25% denial. CONDITIONAL-WEAK. |
| FTMO Instant × any | Fails the tail-shape, 0.061 R and 25% denial attacks; S1 is negative. **Speed-only niche**, single purchase only. |
| All futures plans × any | **REJECTED:** negative at zero alpha; need +0.024 to +0.30 R that no tested strategy has. |
| Lucid (all) | **NOT RANKABLE:** price UNKNOWN. Break-even fees in `05` §4. |
| QT Instant | **NOT MODELLED:** rules and UK eligibility CONFLICTING. |
| FundedNext Rapid | **NOT RECOMMENDABLE:** availability CONFLICTING. |
