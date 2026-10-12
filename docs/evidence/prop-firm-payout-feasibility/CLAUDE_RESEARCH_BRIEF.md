# Futures prop-firm payout-feasibility research

> Copy of the brief as supplied by the user in conversation on 2026-10-12
> (the original file was not present in the repository).

## Objective
Research the current rules and costs of the shortlisted futures prop-firm plans and determine which plans offer the best conditional chance of reaching a first payout for a specified trading process.
Do not claim that rules alone establish an absolute probability of payout. That probability needs an empirical distribution of the trader's net daily P&L, including commissions, exchange fees, and slippage. Produce a parameterised model and clear rule-only comparisons instead.

## Firms and plans to investigate
Use the firms' own current websites, help centres, agreements, and checkout pages as primary sources. The ImanTrading comparison is only a discovery source because it includes affiliate links.

1. MyFundedFutures: Rapid EOD, Rapid intraday, Pro, and Builder.
2. FundedNext Futures: Flex, Rapid Daily, Rapid Pro, and Direct.
3. Tradeify: Select Flex, Select Daily, Growth, and Lightning.
4. Lucid Trading: LucidFlex and LucidDaily.
5. TakeProfitTrader: its current futures funding plan.
6. TradeDay: QuickPay and its current alternatives.
7. Purdia Capital: Instant Funding.

## Safety and scope
* Research only. Do not buy accounts, submit identification, create accounts, contact firms, or use affiliate/referral links.
* Do not assume a firm is legitimate because an affiliate site ranks it.
* Record every material claim with the direct primary-source URL and the date checked. If a rule cannot be confirmed from a primary source, mark it `UNVERIFIED`; do not fill it from blogs, videos, or search-result snippets.
* Treat all advertised pricing as volatile. Record full non-discount price, displayed discount, recurring fees, activation fees, reset fees, and any terms that change after purchase.
* The FTMO CFD bid/ask research elsewhere in this repository is not CME futures execution data. Do not use it to estimate ES, MES, NQ, or MNQ commissions/slippage.

## Required rule matrix
Create `rules_matrix.csv`, one row per plan/account size, with at least:
* firm, plan, account size, source URL, date checked, and source confidence;
* entry price, whether recurring, activation fee, reset fee, and all known mandatory costs;
* profit target, max drawdown amount, drawdown calculation and timing, daily loss limit, consistency rule, minimum pass days, contract limits and scaling;
* allowed holding/news/trading restrictions and every relevant prohibited strategy or payout-risk rule;
* funded-account drawdown and lock behaviour; payout frequency, minimum days, daily-profit threshold, buffer, minimum payout, maximum payout, split, payout cycle reset rules, and post-payout loss-recovery requirements;
* number of payouts permitted, earnings caps, account closure/live-transition rules, and whether that transition can materially alter the economics.

## Required model
Create a small, readable, locally runnable model named `payout_feasibility_model.py`. It must not require broker credentials or make network calls. The model should accept configurable inputs for daily return distribution or a CSV of realised net daily P&L. It must:
1. Simulate each plan's evaluation and funded-stage path according to the documented rules.
2. Count pass, breach, first-payout eligibility, and paid-payout outcomes separately. A withdrawal request is not a paid payout.
3. Include all verified fees and payout splits in net ROI.
4. Report uncertainty with scenario results rather than a single invented probability. Include a zero-edge scenario as a warning, not a strategy.
5. Fail visibly when a required rule is unknown; do not silently assume a favourable condition.

## Required report
Create `payout_feasibility_report.md` with:
1. An executive comparison of the verified plan mechanics.
2. Separate conditional shortlists for:
   * lowest cash outlay;
   * quickest possible first payout;
   * most forgiving funded-account mechanics;
   * best expected net ROI only under explicitly stated simulated inputs.
3. A clear recommendation for what data we still need before making a purchase decision: target instrument, intended holding time, contract size, maximum monthly evaluation budget, and a sufficiently large sample of net simulated or live daily P&L.
4. A change-risk section listing rules/promotions that must be rechecked on the exact checkout day.

Save all deliverables in this directory. Do not change unrelated repository files or commit anything.
