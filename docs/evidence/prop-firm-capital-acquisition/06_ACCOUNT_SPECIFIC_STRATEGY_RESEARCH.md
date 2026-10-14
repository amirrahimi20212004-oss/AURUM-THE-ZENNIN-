# 06 · Account-specific strategy research

**Validated strategies: none.** Every strategy below is labelled with its evidence grade:
- **VALIDATED:** none.
- **EMPIRICAL-UNVALIDATED:** real historical trades exist, but the strategy failed pre-registered validation.
- **STRUCTURAL BENCHMARK:** a zero-alpha policy whose only claim is that the contract's payoff shape is favourable. It is not a trading strategy with an edge.

The historical record behind this is in `data/history_recovery_p350_p912.md` §3:
- 333 earlier hypotheses dead;
- ORB at +0.0014 R (P834);
- forced flows: all fail;
- trend: terminated on FTMO swaps;
- opening drift: inconclusive.

## Compatibility logic (why a family suits a product)

| Contract feature | Behaviour it rewards | Behaviour it punishes |
|---|---|---|
| **Static max loss** (FTMO 2-Step) | Losses only consume a fixed allowance. Variance is "free" up to the floor (`04` §4c). Wide-stop, low-frequency trades are cheapest. | Nothing extra, but the daily loss limit (5%) caps intraday variance. |
| **EOD trailing that resets on a reward** (FTMO 1-Step) | Like static after each reward; early run-ups raise the floor. | Giving back open profit after a high close; slow grinding. |
| **Closed-balance trailing that does not reset** (FTMO Instant) | Small, steady gains; frequent early withdrawals. | Large winners followed by losses (the floor ratchets up). 30% consistency punishes one big day. |
| **EOD/intraday trailing that locks at start + $100** (futures firms) | Reaching the lock quickly, then trading as if static. | Variance before the lock. Intraday trailing also punishes open-profit give-back (floating highs move the floor). |
| **Daily loss limit** (3–5%) | Several small risks per day, with a self-imposed stop below the limit. | All-in days. |
| **Consistency rules** (20–50%) | Many similar winning days. | Positive-skew strategies that make the month in one day (ORB-EOD on trend days). |
| **Payout buffer / minimum profit goal** (futures) | Building a cushion before the first request. | Early withdrawal (often not allowed anyway). |
| **Contract quantisation** (futures, MNQ $2/pt) | Risk budgets of at least 1 MNQ × stop. | Small accounts with wide-stop strategies: S1's median stop is 78 pts = $156 per contract, so a 25K account at 0.5% risk cannot size it. |
| **News / weekend rules** (FTMO funded Standard: no execution ±2 min of restricted events; flat before weekends) | Intraday strategies that close by 15:55 ET. | Entries at 10:00 ET data releases need an event filter. |

## Strategy cards

Every card is deterministic. "R" is the stop distance, and risk per trade is a fraction of the account's nominal size.

### Card A — S1 ORB30-EOD (EMPIRICAL-UNVALIDATED)

- **Instrument:** US100.cash at FTMO (CFD, 0.01-lot sizing) or MNQ at futures firms.
- **Session:** New York cash session.
- **Rationale:** price discovery in the opening auction. Breaks of the first 30 minutes' range persist on trend days, giving a positive-skew payoff.

| Element | Rule |
|---|---|
| Range | High and low of the 09:30:00–09:59:59 ET 1-minute bars. Skip if the width is < 0.10% of price. |
| Entry | The first 1-minute bar closing **above** the range high (long) or **below** the range low (short) between 10:00 and 11:59 ET. Market order on the next bar's open. At most one trade per day. |
| Stop | The opposite side of the range (R = entry − stop). |
| Target | None. |
| Exit | Stop, or time exit at 15:55 ET. Maximum hold about 6 h. |
| Frequency | About 0.95 trades per eligible day (2,390 trades in 2,517 sessions). |
| Measured result | +0.028 R net full sample; −0.013 discovery; +0.076 validation; +0.076 holdout (`07_…`). **Not validated.** |
| Risk per trade | Evaluation 1.0–1.25% of size (k = 8–10 of the max-loss allowance). Funded the same, or 0.5× after the first received payout. Never above the firm's guidance (FTMO 1.5%) or 20% of the allowance. |
| Daily stop | One trade, so self-limiting. The daily-loss guard caps risk at 80% of the remaining daily room. |
| Max exposure | One position on one instrument. No stacking across accounts at the same firm. |
| Evaluation | Trade every eligible day. Optional `cap_to_target`: risk no more than the profit still needed, divided by the expected winner. |
| Funded | Same rules. Skip a signal within ±2 min of an FTMO restricted event (Standard account). Flat before the weekend; automatic, as the trade is intraday. |
| Payout preservation | Request at the first eligible date (day 14 at FTMO). Halve risk after a received payout if the remaining allowance is under 50%. |
| Suspension | Suspend when **any** of these holds: the live per-trade net mean is below −0.10 R after 40 trades (futility); the measured round-trip cost is above 0.06 R; or a rule changes. |
| Fit | **FTMO 2-Step** is the best structural fit (static floor, no consistency rule, positive skew allowed). **FTMO 1-Step** is acceptable (50% consistency can delay payouts on trend-day months). **FTMO Instant:** poor (30% consistency and a ratcheting closed-balance floor). **Futures 50K+:** feasible only when risk ≥ $250; 25K accounts are infeasible at the median stop. |

### Card B — S2 ORB15-2R (EMPIRICAL-UNVALIDATED, rejected)

- **Rules:** 15-minute range; entry on a close beyond it from 09:45 to 10:59; stop at the range midpoint; target 2R; time exit 15:55.
- **Result:** net −0.028 R in the full sample; fails every criterion. **No product.**

### Card C — S3 IMOM (EMPIRICAL-UNVALIDATED, rejected)

- **Rules:** the sign of 09:30→09:59; enter at 15:30 if |move| ≥ 0.1 × V20; stop 0.15 × V20; exit 15:55.
- **Result:** net −0.084 R, negative gross in every split. **No product.**

### Card Z — Zero-alpha structural benchmark ("ZA-1", STRUCTURAL BENCHMARK, not a strategy)

- **Purpose:** to measure what the **contract** pays a trader with no directional skill and realistic costs.
- **Operationally:** any rule-based intraday entry with a symmetric 1R stop and a 1R target; one trade per day; a fixed risk fraction (k = 8); no discretion. The research engine uses a fair coin.
- **What it cannot claim:**
  - any market edge;
  - immunity from firms' conduct reviews. Firms prohibit "gambling", "all-in" and "account rolling" behaviour (P906/P910 quotes). Fixed 1–1.5% risk on one intraday position is inside FTMO's published guidance, but a firm judges conduct, not the model.
- **Why it matters:** if the contract alone has positive EV, Card A only needs to be *not worse than random after costs* to inherit it.

## Families not testable here (blocked, reported)

- **Gold macro repricing:** no GC.F or XAU data in this session. The LSE key was deleted for security.
- **Order-flow and liquidity:** needs aggressor-side data. LSE has none, and MBO is plan-gated.
- **Event-driven:** needs an event calendar and event-time quotes.
- **Trend following and multi-day holding:** P910 terminated these at FTMO on published swaps (2.71%/yr), and futures firms require flat by the session close.
- **High-win-rate small-target scalping:** the costs per trade (`04` §4e) make it the worst fit for every product: c rises as the stop narrows.
