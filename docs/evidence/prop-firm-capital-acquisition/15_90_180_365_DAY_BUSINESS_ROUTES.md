# 15 · 90 / 180 / 365-day business horizons (E20, E11)

**Sources:**
- `results/tables/horizons.md`: E20; **40,000 paths per cell**; the 8 top FTMO products × {Z0c, S1 full, S1 discovery}. It holds every field section 18 of the directive requires.
- `results/tables/scorecard.md`: 90/180/365-day means for all 51 priced products × both strategy cards (E7, 5,000 paths).
- `results/tables/portfolio.md`: E11 portfolios.

**Settings:**
- £1,000 budget unless stated;
- re-buy on failure, with received payouts reinvested into re-buys;
- standard risk 1.25%.
- Horizons are 63 / 126 / 252 trading days.

> **These are probability-based projections from simulated contracts and historical or synthetic trade distributions. They are not forecasts of income.**

## Key rows (E20, 40,000 paths)

| Product × trades | E[fees] | E[payouts received] | 90d mean / median / P(paid) | 180d mean / median / P(paid) | **365d mean ± s.e.** | 365d median / p10 | P(net > 0) at 365d | Withdrawals | Mean days to 1st payout | Active accounts at 365d | P(exhausted) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1-Step 10K × Z0c | £307 | £548 | −£65 / −£133 / 10.8% | +£25 / −£133 / 30.9% | **+£241 ± 4** | −£5 / −£400 | 50.0% | 1.59 | 128 | 0.99 | 0.0% |
| 1-Step 10K × S1 | £267 | £611 | −£52 / −£133 / 8.5% | +£62 / −£133 / 26.4% | **+£344 ± 4** | +£168 / −£400 | 53.1% | 1.00 | 133 | 0.99 | 0.0% |
| 1-Step 10K × S1 discovery | £311 | £326 | −£89 / −£133 / 4.6% | −£65 / −£200 / 15.4% | +£15 ± 3 | −£267 / −£400 | 33.9% | 0.55 | 140 | 0.98 | 0.0% |
| 1-Step 20K × S1 | £645 | £1,213 | −£159 / … / 8.5% | +£41 / … / 26.4% | +£567 ± 8 | +£154 / −£840 | 51.6% | 0.99 | 132 | 0.87 | 11.7% |
| 1-Step 70K × Z0c | £1,078 | £2,566 | −£314 / −£843 / 10.7% | +£498 / −£843 / 27.5% | **+£1,488 ± 22** | −£843 / −£843 | 32.1% | 1.06 | 91 | 0.34 | 65.0% |
| 1-Step 70K × S1 | £1,007 | £3,117 | −£250 / −£843 / 8.5% | +£691 / −£843 / 24.5% | **+£2,110 ± 26** | −£843 / −£843 | 35.5% | 0.73 | 105 | 0.37 | 62.4% |
| 1-Step 70K × S1 discovery | £967 | £1,427 | −£481 / … / 4.6% | −£58 / … / 13.9% | +£459 ± 16 | −£843 / −£843 | 19.8% | 0.34 | 105 | 0.21 | 78.5% |
| 2-Step 70K × S1 | £977 | £3,815 | −£367 / −£456 / 8.1% | +£576 / −£798 / 28.3% | **+£2,838 ± 29** | −£666 / −£912 | 44.9% | 2.23 | 121 | 0.59 | 40.4% |
| 2-Step 70K × S1 discovery | £987 | £1,876 | −£516 / … / 4.8% | −£93 / … / 17.4% | +£889 ± 20 | −£912 / −£912 | 26.4% | 1.14 | 123 | 0.40 | 59.5% |
| 2-Step 140K × S1 | £1,229 | £5,266 | −£458 / −£912 / 7.8% | +£1,251 / −£912 / 22.9% | +£4,037 ± 52 | −£912 / −£912 | 29.1% | 1.55 | 102 | 0.32 | 67.6% |
| Instant 20K × Z0c | £1,988 | £2,500 | −£50 / −£478 / 54.6% | +£189 / −£466 / 57.4% | +£511 ± 9 | −£534 / −£633 | 35.5% | 2.87 | 26 | 0.38 | 60.7% |
| Instant 20K × S1 | £1,092 | £703 | −£453 / −£633 / 18.1% | −£392 / … / 26.7% | **−£390 ± 3** | −£633 / −£633 | 12.9% | 0.53 | 59 | 0.17 | 82.7% |

"…" = see `horizons.md`. Initial capital required is the £1,000 budget in every row; one first attempt needs only the fee (£67–£912).

## Route horizons

| Route (`17_…`) | Capital at risk | 90 days | 180 days | 365 days | Source |
|---|---|---|---|---|---|
| A: FTMO Instant 4K, single purchase, Card Z | £143 | median 18 trading days to first cash; P(paid) ≈ 57.6% by day 252 | — | +£36 ± 2 (Z0c); −£7 (Z0t) | E1 |
| B: FTMO Instant 20K, single purchase, Card Z | £633 | — | — | +£261 ± 11 (Z0c), median +£166; +£48 (Z0t) | E1 |
| C: 1-Step 70K + 1-Step 10K + 2-Step 10K, Card A | £2,500 | −£366 | +£777 | **+£3,340** (median +£1,161 indep. / −£1,046 comon.) | E11 |
| C, zero-alpha version (Card Z) | £2,500 | −£498 | +£372 | +£2,125 | E11 |
| £1,000 variant: 1-Step 10K + 2-Step 10K, Card A | £1,000 | −£114 | +£122 | +£752 | E11 |

E1 records only the 252-day horizon for single purchases. Intermediate horizons for Routes A and B are therefore given as the median time to first payout.

## What the horizons say

1. **No route is cash-positive in expectation at 90 days.**
   - Fees are paid on day 0.
   - First payouts arrive after a median of 18 days (Instant) to 83–123 days (1-Step / 2-Step).
   - Repeat payouts accumulate only in the second half of the year.
2. **180 days is break-even** for the small accounts. The 70K-class accounts are positive in mean but negative in median.
3. **365 days is where the option value appears.** Even then, for 70K-class accounts it is concentrated in the 20–45% of paths that reach funding.
4. **Discovery-only S1 trades cut every 365-day mean by 69% to more than 100% (1-Step 20K turns negative).** If S1's 2016–2021 behaviour returns, the 10K routes are break-even and the 70K routes keep only a small positive mean with a 78% exhaustion probability.
