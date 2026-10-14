# 11 · Multi-account business model (E9, E10, E11)

**Sources:**
- `results/tables/parallel.md` (E9: 1–3 simultaneous slots × correlation 1.0 / 0.5 / 0.0, £2,500 budget);
- `recycling.md` (E10: purchase limits 1, 2, 3, 5 or unlimited, £1,000 budget);
- `portfolio.md` (E11: multi-product portfolios with ring-fenced sub-budgets).

10,000 paths per cell; 252 trading days.

## What correlation means here

- **ρ = 1:** every slot receives the **same trade outcome on the same day**. That is the realistic case for one strategy on one instrument (US100) traded in several accounts.
- **ρ < 1** requires genuinely different signals or instruments. **None is validated.**
- **Hedging is not a way to get ρ < 1.** Taking opposite sides in two accounts (ρ = −1) is a prohibited practice at FTMO and every futures firm reviewed, and grounds for denial. **It is excluded, not modelled.**

## E9: sequential vs parallel (£2,500 budget)

| FTMO 1-Step 70K | E[net] | Median | P(net > 0) | P(first payout) | P(exhausted) |
|---|---|---|---|---|---|
| 1 slot, Z0c | £2,013 ± 51 | +£145 | 51.9% | 58.1% | 19.3% |
| 2 slots, ρ = 1, Z0c | £3,174 ± 91 | −£2,107 | 38.3% | 45.0% | 52.0% |
| 2 slots, ρ = 0, Z0c | £3,607 ± 70 | +£975 | 54.6% | 65.8% | 34.3% |
| 3 slots, ρ = 1, Z0c | £4,163 ± 125 | −£2,107 | 31.7% | 36.2% | 64.0% |
| 1 slot, S1 | £2,730 ± 58 | +£1,481 | 53.3% | 53.5% | 11.4% |
| 2 slots, ρ = 1, S1 | £4,701 ± 101 | −£1,686 | 47.0% | 49.8% | 44.1% |

| FTMO 1-Step 10K | E[net] | Median | P(net > 0) | P(first payout) |
|---|---|---|---|---|
| 1 slot, Z0c | £249 ± 7 | +£14 | 50.7% | 59.9% |
| 2 slots, ρ = 1 | £458 ± 15 | −£38 | 49.4% | 59.4% |
| 3 slots, ρ = 1 | £798 ± 22 | +£68 | 51.8% | 61.9% |
| 3 slots, ρ = 0 | £736 ± 13 | +£557 | 67.6% | 93.5% |

**Findings:**
1. **Parallel accounts scale the mean almost linearly but buy no diversification when ρ = 1.**
   - With one strategy, three 70K slots fail together.
   - The median collapses to the full budget lost (−£2,107), and P(exhausted) rises from 19% to 64%.
2. **The diversification benefit (ρ = 0) is real but unavailable.** It needs two or three *independent* validated strategies, and there are zero.
3. **Small accounts in parallel (10K × 3) keep the downside bounded,** because the fees are small relative to the budget.

## E10: recycling (re-buying after failure, £1,000 budget)

| Product, trades | 1 purchase | 2 | 3 | 5 | Unlimited |
|---|---|---|---|---|---|
| 1-Step 10K, Z0c | £116 | £210 | £260 | **£265** | £249 |
| 1-Step 70K, Z0c | £861 | £1,559 | **£1,587** | £1,551 | £1,538 |
| 2-Step 70K, Z0c | £405 | **£501** | £458 | £437 | £437 |
| Instant 20K, Z0c | £261 (median +£166) | £423 | £527 | **£595** | £538 |
| Instant 20K, S1 | **−£189** | −£246 | −£314 | −£377 | −£387 |

**Finding:** re-buying helps up to 2–5 attempts, then flattens. Stop rules:
- **If live trading shows a positive edge cannot be confirmed** (the futility rule in `17_…`), stop after **2 attempts** on a 70K-class product and after **5** on a 10K-class product.
- **Instant with S1:** never re-buy.

## E11: multi-product portfolios (now run)

**Construction.** Each leg has its own ring-fenced sub-budget.
- **Means add exactly,** whatever the dependence.
- **The distribution is bracketed by two couplings of the legs' simulated outcomes:**
  - *independent:* random pairing;
  - *comonotone:* rank pairing. This is the worst case in convex order, and the realistic one for one strategy on one instrument.

| Portfolio (£ budget) | Trades | E[net] 365d | Median, indep. / comon. | P(net > 0), indep. / comon. | P(any first payout), indep. / comon. |
|---|---|---|---|---|---|
| 1-Step 10K alone (£1,000) | Z0c | £249 ± 7 | +£14 | 50.7% | 59.9% |
| 1-Step 10K + 2-Step 10K (£500 + £500) | Z0c | £249 | +£33 / −£214 | 52% / 43% | 74% / 60% |
| 1-Step 10K + Instant 4K (£500 + £500) | Z0c | **£322** | +£173 / +£39 | 59% / 51% | **97% / 92%** |
| 1-Step 10K + 2-Step 10K + Instant 4K (£334/£333/£333) | Z0c | £340 | +£149 / −£297 | 57% / 43% | 95% / 82% |
| 1-Step 20K + FN-DIRECT-50K (£500 + £500) | Z0c | £333 | −£515 / −£765 | 41% / 27% | 57% / 36% |
| 1-Step 70K + 1-Step 10K + 2-Step 10K (£1,500/£500/£500) | Z0c | **£2,125** | +£2 / −£1,478 | 50% / 43% | 86% / 60% |
| 1-Step 10K + 2-Step 10K (£1,000) | **S1** | **£752** | +£484 / +£218 | 69% / 53% | 81% / 58% |
| 1-Step 70K + 1-Step 10K + 2-Step 10K (£2,500) | **S1** | **£3,340** | +£1,161 / −£1,046 | 61% / 46% | 90% / 58% |

**Findings:**
1. **Mixing FTMO geometries helps the first-payout probability more than the mean.**
   - Adding an Instant 4K leg lifts P(any payout) to 92–97% for a £1,000 budget.
   - That leg contributes little EV, and **only one Instant account is allowed per trader**.
2. **Adding a futures leg (FN-DIRECT) makes the portfolio worse** than FTMO alone.
3. **With S1, 1-Step 10K + 2-Step 10K is the best £1,000 portfolio:** £752, positive median under both couplings. **But S1 is unvalidated.**

## Operational limits that cap any multi-account plan

| Limit | Source | Effect |
|---|---|---|
| FTMO: $400,000 maximum total allocation per trader or strategy (about £280K) | VERIFIED 2026-10-14 | Caps the number of 70K/140K accounts. Not binding below about 4 × 70K. |
| FTMO: one active Instant account per trader | VERIFIED | One Instant leg at most. |
| FTMO: no hedging or opposite positions across accounts; conduct review | VERIFIED (terms) | ρ < 1 only via genuinely different strategies. |
| Lucid: household cap of 10 accounts / 5 funded | VERIFIED | Not used: prices UNKNOWN. |
| Futures firms: per-firm account caps | vary by firm; not re-checked here | Not used: products negative. |
| Operator attention: one discretion-free intraday signal per day | design | Several accounts can copy the same signal; no extra workload, and no diversification either. |

## Business model, as the evidence supports it

**A small FTMO-only book.**
- **Accounts:** at most a few accounts across the 1-Step and 2-Step geometries, plus at most one Instant.
- **Trading:** every account trades the same deterministic intraday signal at 1.0–1.5% risk.
- **Cash:** extract at the earliest date; reinvest realised payouts only.
- **The arithmetic:** fees are small relative to the drawdown allowance. That favours more small accounts over one large one *for downside*, and larger accounts *for mean*.
- **Not a diversified portfolio:** with ρ = 1 it is one bet sized several times.

**It is executable only after the gates in `17_…` pass.**
