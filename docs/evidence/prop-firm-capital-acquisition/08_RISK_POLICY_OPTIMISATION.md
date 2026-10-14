# 08 · Risk policy optimisation (E4, E5, E19)

**Sources:**
- `results/tables/risk_grid.md` (E4: 66 products × 7 risk levels × 2 trade models; 5,000 paths per cell);
- `stage_risk.md` (E5: static and dynamic stage policies, 10,000 paths);
- `overfitting.md` (E19);
- budget £1,000, re-buy on failure, horizon 252 trading days.

## Hard filters, applied before any optimisation

- **Compliance.** Risk per trade ≤ 20% of the stage's max-loss allowance, and ≤ 1.5% of size at FTMO. A higher risk is labelled **NC** and is never selected. The 2.0% column is shown only to make the option effect visible.
- **Feasibility.** At futures firms, one MNQ contract × the strategy's median stop must fit inside the risk budget. Otherwise the cell is labelled **NF**. Example: S1's 78-point median stop costs $156 per contract, so a 25K account at 0.5% ($125) cannot size it.
- **Daily-loss guard.** One ordinary stop-out may never take the account past 80% of the daily loss limit (engine invariant).

## E4: risk grid, FTMO (net mean, £)

| Product | 0.5% | 0.8% | 1.0% | **1.25% (standard)** | 1.5% | 2.0% (NC) |
|---|---|---|---|---|---|---|
| 1-Step 70K, Z0c | −464 | 68 | 770 | 1,538 (E2) | **1,729** | 2,563 |
| 1-Step 70K, S1 full | 100 | 1,162 | **2,139** | 2,160 (E15) | 1,668 | 826 |
| 2-Step 70K, Z0c | −571 | −460 | −29 | 437 | **799** | 1,716 |
| 2-Step 70K, S1 full | −265 | 570 | 1,621 | 2,710 (E15) | **3,696** | 4,451 |
| 1-Step 10K, Z0c | — | — | — | 249 | **388** (median +£173, P(1st payout) 70%) | — |

### Findings

1. **For zero-alpha trades, EV rises monotonically with risk up to the compliance cap.** This is the option effect of `04` §4c: more variance converts the allowance into payouts faster, before costs accumulate.
   - Below about 0.8%, the 70K and 140K products are negative even at zero alpha, because costs bleed the account before the target is reached.
   - **"Trade small to be safe" is the wrong policy for these contracts.**
2. **For S1 on FTMO 1-Step, the optimum is 1.0%, not the cap.**
   - The 50% consistency rule binds when a few large trend days dominate the profit.
   - At 1.5% or 2.0%, single wins exceed half the cycle profit and payouts are deferred.
   - **On FTMO 2-Step, which has no payout consistency rule, S1's optimum is the 1.5% cap.**
3. **Futures products:** the "best" Z0c risk is 0.1% for nearly every plan. That is a no-trade corner: the participant pays the fee and receives nothing, so it is equivalent to **NO PURCHASE**.
   - The exceptions:
     - FN-DIRECT-50K at 0.8% (+$190 ± 25);
     - Tradeify Lightning 100K at 0.8% (−$103 ± 38).
   - With S1 full: Tradeify Select Daily 50K, FN-Rapid-Daily 50K, Tradeify Select Flex 50K and FN-Flex 50K are positive at 0.5–0.8%, but only by $70–$280. All fail on S1's discovery-period trades (scorecard).
4. **The median is the budget lost for every FTMO size of 20K and above, at every risk level.** Raising risk raises the mean by fattening the right tail, not by improving the typical outcome.

## E5: stage-specific and dynamic policies (standard risk 1.25% unless named)

| Product, trades | Best | 2nd | 3rd | Fixed-risk reference |
|---|---|---|---|---|
| 1-Step 10K, Z0c | `cap_to_target` £272 (median +£34) | `loss_streak` £212 | `payout_preserve` £188 | eval/funded 1.0% / 1.0%: £92 |
| 1-Step 10K, S1 | **`post_payout_half` £329 (median +£267)** | `loss_streak` £320 | 1.0% / 1.0%: £294 | — |
| 1-Step 70K, S1 | 1.0% / 1.0%: £2,127 | `loss_streak` £2,070 | `post_payout_half` £2,004 | — |
| 2-Step 70K, Z0c | `cap_to_target` £580 | `payout_preserve` £371 | `loss_streak` £322 | 1.0% / 1.0%: −£83 |
| 2-Step 70K, S1 | **`cap_to_target` £2,854** | `payout_preserve` £2,411 | `loss_streak` £2,400 | — |
| Instant 20K, Z0c | `cap_to_target` £538 (same as fixed: there is no target) | 1.0%: £444 | `loss_streak` £441 | — |
| Instant 20K, S1 | all funded-risk variants **−£43 or worse** | | | S1 does not fit Instant |

**Policy definitions** (`pcae/models.py`):
- **`cap_to_target`:** never risk more than the profit still needed divided by the expected winner. This avoids overshooting the target.
- **`loss_streak`:** halve risk after 3 consecutive losses.
- **`payout_preserve`:** halve risk while an eligible payout is pending.
- **`post_payout_half`:** halve risk after the first received payout.
- **`buffer_scaled`:** risk is a fraction of the distance to the floor. This **never fails and never passes**: it is a fee sink (1-Step 10K: £78, one purchase, 0% exhausted, 17% first payout).

**Splitting evaluation and funded risk** (for example 1.5% in evaluation, 0.5% funded) is worse than uniform risk for zero-alpha trades, because the funded stage is where the option is cashed. The 2.0%/0.5% split looks better only because it is NC.

## E19: does the selection overfit?

- **Configurations searched in E4:** 924.
- **Re-running each product's chosen risk level on a fresh seed:**
  - mean inflation +£5.6;
  - largest +£315 (2-Step 140K, S1);
  - most within ±2 s.e.
  - **Monte Carlo selection bias is negligible.**
- **Strategy uncertainty is not.** The same chosen risk re-run on S1's **discovery-only** trades loses £340–£3,500 of the selected value:
  - 1-Step 10K: £340 → −£8;
  - 1-Step 35K: £976 → £10;
  - 2-Step 140K: £4,898 → £1,406.
- **On holdout-only trades it gains** (1-Step 70K: £2,139 → £5,121).
- **Conclusion:** the risk *policy* is robust; the strategy *distribution* is the dominant uncertainty (`14_…`).

## Recommended risk policy (applies only if a route's gates pass; see `17_…`)

| Stage | Zero-alpha benchmark (Card Z) | S1 (Card A) |
|---|---|---|
| FTMO 1-Step, evaluation | 1.25–1.5% with `cap_to_target` | 1.0% |
| FTMO 1-Step, funded | 1.25–1.5%; halve after a loss streak of 3 | 1.0%, halved after the first received payout |
| FTMO 2-Step, phases 1–2 | 1.25–1.5% with `cap_to_target` | 1.25–1.5% with `cap_to_target` |
| FTMO 2-Step, funded | 1.25–1.5%; `payout_preserve` | 1.25–1.5%; `payout_preserve` |
| FTMO Instant | 1.25%; keep 25% of the allowance as room when withdrawing (`09`) | **do not use S1** |
| Futures plans | **no purchase** | **no purchase** |

**Never exceed:**
- 1.5% per trade;
- 20% of the remaining allowance;
- 80% of the remaining daily loss room.
