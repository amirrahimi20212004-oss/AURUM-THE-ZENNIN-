# Verified prop-firm products: 2026-10-14

Full field-level data, with the URL and a verbatim quote for every value, is in `verified_products_2026-10-14.json`. That file has 79 product/size/currency rows with 2,616 VERIFIED, 156 UNKNOWN and 25 CONFLICTING fields, plus the spot-checks.

Sources were limited to official pages fetched today. I did not log in, submit any form or use a referral link.

## 1. FTMO (CFD)

The public pricing table shows every fee in EUR, whatever the account currency. The GBP and USD fee amounts are UNKNOWN because the checkout needs a login.

| Product | USD sizes | GBP sizes | EUR sizes | Fee (EUR, index-aligned) |
|---|---|---|---|---|
| 2-Step | 10k/25k/50k/100k/200k | £10k/20k/35k/70k/140k | €10k/20k/40k/80k/160k | 89 / 250 / 345 / 540 (deal 439) / 1080 |
| 1-Step | same as 2-Step | same | same | 79 / 199 / 319 / 499 (deal 399) / 999 |
| **Instant (direct funding exists)** | 5k/10k/25k/50k/100k | £4k/8k/20k/35k/70k | €4k/8k/20k/40k/80k | 169 / 339 / 749 / 1499 / 2999 |

**2-Step**
- Profit target: 10% then 5%.
- Daily loss: 5%, measured on equity against the balance at 00:00 CE(S)T.
- Max loss: 10% static.
- Minimum trading days: 4 per phase. No time limit and no consistency rule.
- Fee is refunded with the first reward.
- Profit split: 80%, rising to 90% via the Scaling Plan (+25% balance every 4 months, up to $2M).

**1-Step**
- Profit target: 10%.
- Daily loss: 3%.
- Max loss: 10%, trailing on end-of-day balance. It resets after each reward.
- Consistency: Best Day ≤ 50%.
- Fee is non-refundable. Profit split: 90%.

**Instant**
- Max loss: 10% intraday trailing on closed balance. It does not reset when you withdraw a reward.
- Daily loss: 3%.
- Consistency: 30%.
- Profit split: 90%. Fee is non-refundable.
- Only one active Instant account is allowed. The Scaling Plan does not apply.

**Rules that apply to all three**
- First reward can be requested 14 days after the first trade.
- Total allocation is capped at $400k (£280k).
- EAs are allowed.
- News (2 minutes either side of an event) and holding through market breaks over 2 hours are restricted only on Standard funded/Instant accounts.
- The UK is eligible.
- Instrument names: US100.cash, US500.cash, XAUUSD.

**Rule change:** for 1-Step orders created on or after 12 Oct 2026, "Consistency" replaces the "Best Day Rule". The denominator is now total profit instead of Positive Days' Profit. The 1-Step product page still uses the old label.

**Not requested but found:** FTMO Futures Growth and Pro (50K/100K/150K, monthly subscription of $119–$269). They are included in the JSON for completeness.

## 2. Lucid Trading

All prices, reset fees and the LucidFlex DLL amounts are **UNKNOWN**. Every path on lucidtrading.com returned a Cloudflare challenge (HTTP 403). The rules below come from the help centre and match the 2026-10-12 text.

| Line | Eval target 25/50/100/150K | MLL | Eval consistency | Funded consistency | Payout max | Before live |
|---|---|---|---|---|---|---|
| LucidPro | 1,250/3,000/6,000/9,000 | 1k/2k/3k/4.5k EOD, lock at start+$100 | none | 40% | P1 1,000/2,000/2,500/3,000; P2+ 1,500/2,500/3,000/3,500 | up to 5 payouts |
| LucidFlex | same | same; locks at the first payout request | 50% | none; 5 days ≥ $100/150/200/250 | 50% of profit up to 1,000/2,000/2,500/3,000 | 5 |
| LucidDaily | same | eval: EOD or intraday; funded: intraday | 50% | none; daily payouts above buffer | max daily profit 6k/8k/10k/12k forces live | discretionary |
| LucidDirect | no eval | 1k/2k/3.5k/5k | n/a | 20% | P1–3 1,000/2,000/2,500/3,000 | 5 |

**Common to all lines**
- Profit split: 90%.
- Minimum payout: $500.
- Flat by 4:45 PM EST.
- Trade copiers and automation are allowed.
- Limits: 5 funded and 10 total accounts per household.
- Instruments include MNQ, NQ, MES, ES, GC and MGC.
- The UK is not restricted.
- LucidDaily funded accounts have a hard ban on USD red-folder news.

**Other lines:** LucidBlack is now listed as "Legacy". LucidMaxx is invitation-only, and its tiered pricing became legacy on 10/04/2026.

## 3. "QT Instant"

This is the **QT INSTANT** plan from QT Funded. qtfunded.com redirects to qtfunded.quanttekel.com (Quant Tekel SVG).

**Price**
- List price on MT5: $75 / $125 / $230 / $375 / $750 for 5K / 10K / 25K / 50K / 100K. TradeLocker adds $5.
- A 60% promo (code 60PLUS) was advertised until 14 Oct.

**Rules**
- No evaluation.
- Daily drawdown: 3% fixed.
- Max drawdown: 6% trailing on balance or equity. It locks at the starting balance once you withdraw.
- Profit split: 100%.
- Buffer: 3%, so you need 8% profit before the first 5% withdrawal.
- Stop-loss must be set within 60 seconds.
- Instant capital cap: $100k.
- Platforms: MT5 and TradeLocker.

**CONFLICTING across QT's own pages:** payout cycle (4, 7 or 14 days), minimum days (4 × +1% vs 5 days and 5%), consistency (30% vs 25%), exposure limit (1% per instrument vs 2% total) and the restricted-country lists. The UK is absent from both country lists.

## 4. Spot-checks against 2026-10-12

| Firm | Result |
|---|---|
| MyFundedFutures | **Unchanged on spot-check** (https://myfundedfutures.com/) |
| FundedNext Futures | **Changed:** Flex prices are now $141.99/$74.99, $273.99/$144.99 and $490.99/$259.99 (previously $133.99/$69.99, $264.99/$139.99 and $483.99/$249.99). Flex reset fees are now $82.99/$157.99/$284.99. Rapid and Direct are unchanged. |
| Tradeify | **Unchanged on spot-check** (homepage data). The help centre returned 403. Select 300K is $449 on the homepage; the 10-12 model used $349. |
| TakeProfitTrader | **Unchanged on spot-check** (homepage). Prices are still not shown publicly, and the help centre returned 403. |
| TradeDay | **Changed:** the promo is now 55% off with code TDNEW (was 60% off with FLASH). Fast Pass list prices are now 100K $350 and 150K $530 (was $330 and $500). QuickPay display prices are now $45/$59/$108/$162 (intraday) and $54/$79/$129/$180 (EOD). |
| Purdia | **Changed / CONFLICTING:** the 100K Static checkout now shows $2,600 drawdown and 7 minimum days (was $3,000 and 10). The knowledge base still says $3,000 and 10. Prices are unchanged. |
