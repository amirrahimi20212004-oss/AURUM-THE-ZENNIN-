> **AUDIT 2026-10-14:** this document is superseded in part by `audit/AUDIT_REPORT.md` (adversarial audit). Several figures here are overstated or misreported; see the audit's errata table. The text below is the original, unedited.

# 12 · Budget allocation (E15, E16, E11)

**Sources:**
- `results/tables/budget.md` (E15/E16: the 8 top FTMO products × 6 budgets × single or two-parallel slots, Z0c and S1 full);
- `portfolio.md` (E11).

**Settings:**
- standard risk 1.25%;
- re-buy on failure until the budget cannot cover the next fee;
- 252 trading days, 10,000 paths.

**E16 ("budget exhaustion risk")** is the column P(budget exhausted) in E15. It was not run separately.

**Product scope.** The products in E15 are those chosen by `pick_top` from E2: FTMO 1-Step 10K/20K/35K/70K/140K, 2-Step 70K/140K and Instant 20K. **FTMO 2-Step 10K and Instant 4K appear only in E2, E7 and E11.**

**No personal finances are assumed.** Each budget is a scenario. **NO PURCHASE is always an option, and it is the default until the gates in `17_…` pass.**

## Best mean per budget (single slot unless stated)

| Budget | Z0c: best by E[net] | Median / P(exhausted) | S1: best by E[net] | Median / P(exhausted) | Downside-first choice |
|---|---|---|---|---|---|
| **£100** | 1-Step 10K: £124 | −£67 / 80% | 1-Step 10K: £190 | −£67 / 79% | 1-Step 10K: **one attempt only** (£67) |
| **£250** | 1-Step 10K: £246 | −£200 / 50% | 1-Step 10K: £350 | −£200 / 44% | 1-Step 10K: up to 3 attempts; or Instant 4K once (£143) |
| **£500** | 1-Step 70K: £934 | −£421 / 80% | 2-Step 70K: £1,936 | −£456 / 68% | 1-Step 10K: up to 7 attempts (Z0c £250, median +£12, 2.7% exhausted) |
| **£1,000** | 1-Step 140K: £1,866 | −£844 / 80% | 2-Step 140K: £3,877 | −£912 / 68% | 1-Step 10K + Instant 4K (E11: £322, median +£173/+£39, P(any payout) 92–97%) |
| **£2,500** | 1-Step 140K: £3,073 | −£1,688 / 64% | 2-Step 140K: £5,420 | −£1,824 / 41% | **1-Step 70K: £2,013, median +£145, 19% exhausted (Z0c); S1 £2,730, median +£1,481** |
| **£5,000** | 1-Step 140K: £4,022 | +£287 / 19% | 2-Step 140K: £5,818 | +£543 / 2% | 1-Step 70K: £1,948, median +£281, **0% exhausted** (Z0c) |

### Two parallel slots (ρ = 1, same budget)

- **Two slots raise the mean but raise exhaustion too.** At £2,500, 1-Step 70K × 2 gives £3,174 with a median of −£2,107 and 52% exhausted.
- **The one exception is the smallest product.** At £1,000, 1-Step 10K × 2 gives £461 with 2.3% exhausted.

## Reading the table

- **E[net] is maximised by the largest affordable account.** Fees scale linearly with size, while the extractable allowance and pass rates are size-invariant under proportional risk. **The fee is not the scarce resource; the attempt count is.**
- **The probability of keeping the budget is maximised by small accounts:**
  - 1-Step 10K, P(exhausted) = 0% at every budget ≥ £500;
  - 1-Step 70K at £5,000.
- **Between budgets of £500 and £2,500 the two objectives conflict.** A large-account choice loses the whole budget 64–80% of the time.

## Purchase sequence per budget

Each sequence below is **CONDITIONAL**: only after the gates in `17_…` pass. Before then the answer for every budget is **NO PURCHASE**. Fees are GBP converted from EUR (ASSUMED) and must be confirmed at checkout.

| Budget | Sequence | Why |
|---|---|---|
| £100 | One FTMO 1-Step 10K (£67). Stop after it fails. | The only affordable product; one attempt has P(first payout) about 20%. |
| £250 | FTMO 1-Step 10K, re-buy up to 3 times. | 47% P(first payout); maximum loss £200. |
| £500 | FTMO 1-Step 10K, re-buy up to 7 times (or 2 in parallel, ρ = 1). | Mean £250–£464 with the budget preserved. The 70K alternative has an 80% loss probability. |
| £1,000 | FTMO 1-Step 10K (£500 sub-budget) + FTMO Instant 4K (£500 sub-budget, single purchase). Under S1: 1-Step 10K + 2-Step 10K. | Best first-payout probability with a bounded downside (E11). |
| £2,500 | FTMO 1-Step 70K (£1,500 sub-budget) + 1-Step 10K (£500) + 2-Step 10K (£500). | £2,125 (Z0c) / £3,340 (S1) mean. P(any payout) 60–86% (Z0c) and 58–90% (S1). |
| £5,000 | FTMO 1-Step 70K (two attempts reserved) + 1-Step 10K + 2-Step 70K once S1 (or a successor) is validated. Keep at least £1,000 unallocated. | 0% exhaustion for 1-Step 70K at this budget; the spare cash funds re-buys without new money. |
| Any | **NO PURCHASE** | Correct today: no validated strategy, FTMO costs unmeasured, payout honour unknown. |

**Reinvestment rule.** Only *received* payouts are reinvested, and only into the next item of the same sequence.
