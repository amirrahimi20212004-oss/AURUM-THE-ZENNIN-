# 10 · One-step vs two-step vs instant (E3)

**How E3 was produced.** E3 was **not run as a separate simulation**. It is the cross-section of E1, E2, E4, E7 and E13 by product category, using the same seeds, budgets and risk policy. No extra numbers were generated for it.

Contract facts are from `03_…`; all products VERIFIED 2026-10-14, with GBP prices converted from EUR (ASSUMED).

## The three FTMO geometries

| | 1-Step | 2-Step | Instant |
|---|---|---|---|
| Evaluation | One phase: 10% target, 3% daily, 10% max loss **trailing EOD** | Two phases: 10% then 5%; 5% daily; 10% **static**; 4 min days per phase | None |
| Funded max loss | 10% EOD trailing, **resets on each reward** | 10% static | 10% trailing the **highest closed balance, never resets**; 3% daily |
| Payout rules | 90% split; **50% consistency**; no refund | 80% split; **fee refunded with the first reward** | 90% split; **30% consistency** per cycle; first reward after 14 days |
| Fee (10K / 70K / 140K-equivalent) | £67 / £421 / £844 | £75 / £456 / £912 | £143 (4K) / £633 (20K) / £2,533 (70K) |

## Head-to-head (£1,000 budget, re-buy on failure, standard risk 1.25%)

| Metric | 1-Step 70K | 2-Step 70K | Instant 20K | 1-Step 10K | 2-Step 10K | Instant 4K |
|---|---|---|---|---|---|---|
| **Z0c E[net]** | **£1,538** | £437 | £538 | £249 | −£2 | £63 |
| Z0t E[net] (0.061 R) | £209 | −£332 | −£64 | −£44 | −£169 | −£168 |
| **S1 full E[net]** (E7) | £2,032 | **£2,708** | −£390 | £339 | £386 | −£334 |
| S1 discovery E[net] (E7) | £526 | £909 | −£547 | £23 | £79 | −£511 |
| P(first payout), Z0c | 35.4% | 27.3% | 57.6% | 59.9% | 34.8% | **99.4%** |
| Median trading days to 1st payout, Z0c | 83 | 123 | **18** | 121 | 141 | 35 |
| P(budget exhausted), Z0c | 64.3% | 59.1% | 60.6% | **0.0%** | 0.0% | 0.4% |
| Median net, Z0c | −£843 | −£912 | −£523 | +£14 | −£226 | +£49 |
| Break-even cost (E12) | 0.074 R | 0.043 R | 0.057 R | 0.055 R | ≈0.025 R (E14) | ≈0.034 R (E14) |
| 25% payout denial (E13) | £394 | −£266 | −£266 | £2 | — | — |

## Verdict by category

### One-step (FTMO 1-Step): strongest zero-alpha economics

- **Why it wins:** a single phase with a high pass rate, plus a funded floor that **resets after each reward**. The reset turns each payout cycle into a fresh option. Together these make it the only category positive at the tight cost (70K and 140K) and under 25% denial.
- **The cost:** a 50% consistency rule, which caps S1's optimal risk at 1.0%.
- **Best economics:**
  - **70K** by mean;
  - **10K** by downside (0% budget exhaustion, positive median, worst decile −£400).

### Two-step (FTMO 2-Step): best fit for a positive-skew strategy, weakest at zero alpha

- **Why it fits S1:** a static floor, no payout consistency rule and a fee refund. That makes it S1's natural home: S1 at 1.5% gives £3,696 on 70K and £4,898 on 140K (E4).
- **Why it is weak at zero alpha:**
  - two phases mean two barriers to cross;
  - the 80% split;
  - P(pass) is only 18–22% per attempt at 0.025 R.
- **Only as good as S1, which is unvalidated.**

### Instant (FTMO Instant): fastest cash, worst robustness

- **Fastest cash:** median 18 trading days to the first reward. Instant 4K gives a 99% chance of *some* payout within the year under a £1,000 budget.
- **Weak economics:**
  - the never-resetting closed-balance trail and 30% consistency punish both variance and positive skew (S1 is negative in every variant);
  - **negative at 0.061 R cost** or at 10–25% denial (20K: £135 at 10%, −£266 at 25%).
- **Limits:** only one active Instant account per trader. 35K and 70K exceed a £1,000 budget.

### Futures one-step and instant plans: no category wins

- **Zero alpha:** every priced US futures plan is negative at zero alpha with re-buying (E2).
- **The only futures instant product** positive in a single purchase is FN-DIRECT-50K (+$78 ± 10). It turns negative with re-buying and needs +0.006 R gross alpha (E14).
- **Lucid** is break-even only (`05` §4).
- **QT Instant** has rules CONFLICTING and is not modelled.

**Ranking by category for this operator's objective (cash, not account size):**

1. **One-step (FTMO 1-Step).**
2. **Two-step (FTMO 2-Step).** Only if a validated positive-skew strategy exists.
3. **Instant (FTMO Instant).** For speed only, at small size, with a single purchase.

Every category is conditional on measured costs and payout honour (`17_…`).
