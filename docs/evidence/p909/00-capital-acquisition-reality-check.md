# P909 — Capital Acquisition Reality Check

**Run:** 2026-10-08.
**Code:** `apps/core/scripts/research/p909/`
- `study.py`: P906 engine and Registry v2, unchanged, plus Tradeify Lightning;
- `derive.py`.

**Outputs:** `study.json` (288 cells, N = 3,000), `derived.json`.

**Question:** what has actually produced prop-firm payouts, and what is the fastest, safest, cheapest path from £0 to research capital?

## 0. Answer first

1. **Historically, payouts came mostly from variance, not edge.** The firm-side data:
   - **FPFX** (300,000+ accounts, 100,000 traders, 10 firms, 2024): **14%** pass, **45%** of the funded are paid (**7%** of traders). Average payout ≈ **4% of account size**; average spend ≈ **$800** over ~3 challenges ([Finance Magnates](https://www.financemagnates.com/forex/analysis/exclusive-only-7-of-300000-prop-trading-accounts-achieved-payouts/)).
   - **MyForexFunds** (CFTC complaint, 2023): ~**$310M** of fees against **$137M** paid to traders, ≈ 44% of revenue ([CFTC](https://www.cftc.gov/PressRoom/PressReleases/8771-23)). The court later dismissed the case, but the fee and payout figures stand as the firm-level picture.
   - **What it implies:** the payout pool is funded by the fee pool, and buyers as a group lose. The P905 engine passes a *zero-edge* trader 25–40% of the time; the real 14% means the average buyer trades with negative net edge. Individual payouts are mostly the right tail of variance under a capped-loss payout option.
2. **Rule arbitrage was real and is mostly closed.** Latency arbitrage, cross-account hedging, news straddles and tick scalping are now named prohibitions at every major firm. The 2024 MetaQuotes licence withdrawals closed 80–100 firms.
3. **Under realistic costs, geometry beats small edge; execution beats both.** Base cost world (0.06 R per trade, no edge):

   | lever | value |
   |---|---|
   | best vs median account | **+$531** |
   | +0.01 R edge | +$199 |
   | +0.02 R edge | +$390 |
   | +0.05 R edge | +$1,362 |
   | removing the 0.06 R friction (same account) | **+$1,885** |

4. **No account type dominates.** "Most likely to pay" and "most value" are different accounts:
   - **Topstep 50K** pays someone 71% of the time at zero edge, but loses $318 a year on average.
   - **FTMO 1-Step** has the highest EV, but pays only 15% of the time.
   - **Instant-funded products** (FN Direct, Tradeify Lightning) are dominated on EV in both cost worlds.
5. **If Aurum never finds an edge, no prop architecture is a capital engine.** The best is a small-positive lottery: FTMO 1-Step, +$134 a year, P(any payout in 12 months) 0.15, about 85% fee loss. From **£0** every prop route also needs £60–£500 of seed money first.

   **The highest-probability path from £0 to research capital is not a trading route.** It is earned or granted seed capital, used to fund a zero-cost cost measurement and, at most, one positive-EV prop lottery.

## 1. Historical payout-path taxonomy (Output 1)

| # | path | why it worked | why it failed | period | loophole closed? | exists now? |
|---|---|---|---|---|---|---|
| 1 | trend following | true edge in futures; long holds | CFD swap markups on ~15× notional (P908); no bonds at CFD firms; futures prop is intraday | always niche | n/a (economics, not rules) | yes, but financing-bound |
| 2 | swing trading (multi-day) | fewer trades, less friction | weekend rules; swaps; FTMO Standard funded must close for weekends | 2018– | partially (Swing type exists) | yes at FTMO Swing |
| 3 | intraday momentum / ORB | futures-firm compatible | friction 0.06 R per trade (P906); Aurum's ORB null (P834) | — | n/a | yes, unprofitable net |
| 4 | mean reversion | high win rate fits consistency rules | crash days; intraday friction | — | n/a | yes |
| 5 | **news trading / straddles** | pre-release bracket orders on demo feeds filled without real slippage | firms ban bracket orders around releases and 2–10 minutes either side | ~2019–2023 | **closed** | restricted |
| 6 | event trading (FOMC, NFP) | volatility bursts reach targets quickly | news windows; capacity (P907) | — | partially | restricted |
| 7 | **copy-trading farms / group trading** | one signal across many accounts and buyers | "group trading" and identical-pattern detection; MFFU and FN ban cross-trader copying | 2020–2023 | **closed** (own-account copying still allowed at FN) | own accounts only |
| 8 | multi-account scaling | more lottery tickets; caps per account | copy = no new probability (P905); Topstep "Account Stacking" | ongoing | partially | yes, within limits |
| 9 | **evaluation arbitrage** (hedge opposite sides across two accounts or two firms; one passes, one fails) | fee < expected payout of the passing leg | "Reverse Hedge", "opposite positions across accounts", "account rolling" now named | 2020–2023 | **closed** | prohibited |
| 10 | consistency-rule exploitation | one large day, then small days to dilute it | rules now count perpetual best days (FN Direct 20%), positive days (FTMO), or cycle-reset best days | 2021– | being closed | partially |
| 11 | volatility harvesting / gambling | maximum variance resolves challenges fast at zero edge | "gambling", "all-in", "account flipping" named; reward denial | 2019–2024 | **closed** (conduct review) | prohibited (P906) |
| 12 | risk asymmetry (payout option) | losses capped at the fee, payouts uncapped | the fee pool funds it, and firms price it in | structural | **cannot be closed**; it is the business model | yes |
| 13 | **challenge geometry exploitation** (static vs trailing drawdown, locks, refunds) | choosing barriers that favour the trader | firms adjust geometry continuously | ongoing | moving target | **yes, the main surviving lever** |
| 14 | high-expectancy systems | genuine edge | rare; few validated | always | n/a | yes, rare |
| 15 | low-expectancy, favourable geometry | small edge × payout option | friction erases small edges | ongoing | n/a | yes (FTMO 1-Step) |
| 16 | **latency arbitrage / tick scalping** | slow demo feeds vs fast real feeds | named prohibition everywhere; FN deducts micro-scalping profit | ~2018–2022 | **closed** | prohibited |
| 17 | firm failure / non-payment (negative path) | — | 80–100 firms closed in 2024; payouts halted | 2023–2024 | — | counterparty risk persists |

## 2. Payout source decomposition (Output 2)

Shares of historical payout *dollars*. Ranges are judgement, not measurement; categories overlap (C and D amplify A, E and F rather than add to them).

| source | range | basis |
|---|---|---|
| A. genuine trading edge | **10–25%** | consistent with ~3% of all participants staying funded long term and FTMO's 8–11% receiving 3+ payouts (2023, unverified) |
| B. prop-firm rule arbitrage | **5–20% pre-2024; < 5% now** | the named prohibitions all target formerly profitable patterns; heaviest in 2020–2023 |
| C. multiple-account diversification | 5–15% (amplifier) | FPFX: ~3 challenges per account; more tickets, same odds |
| D. capital scaling | 0–5% | few traders reach scaling thresholds |
| E. risk asymmetry (capped loss, open upside) | 15–30% (structural) | the payout option exists at zero edge (P905/P908 engine) |
| F. luck (variance under geometry) | **35–60%** | 14% pass vs a 25–40% zero-edge benchmark; 45% of funded paid; the payout pool funded by the fee pool (MFF) |
| G. unknown | 5–15% | — |

**Reading.** Most payout dollars are the right tail of a negative-drift population passing through a capped-loss option. Edge explains a minority, and rule arbitrage a shrinking one.

## 3. Edge versus geometry (Output 3)

Programme ECAV ($1,000 of fees, 12 months; admissible P906 policy; review and delay priced).

| lever | base cost world (0.06 R per trade) | frictionless world |
|---|---|---|
| +0.01 R edge (best account) | +$199 | +$406 |
| +0.02 R edge | +$390 | +$958 |
| +0.05 R edge | +$1,362 | +$2,969 |
| **better account selection** (best vs median of 9) | **+$531** | **+$1,382** |
| best vs worst account | +$967 | +$2,305 |
| **friction 0.06 → 0 (execution)** | **+$1,885** (FTMO 1-Step) | — |
| rule structure: static (FTMO 2-Step) vs trailing (Apex EOD), same edge | −$210 vs −$833 (+$623) | +$1,654 vs −$286 |
| consistency limits: Topstep (none funded) vs FN Direct (20% perpetual) | −$318 vs −$425 | +$1,079 vs +$606 |
| funding model: evaluation (best, FTMO 1-Step) vs instant (best, Tradeify Lightning) | +$134 vs −$297 | +$2,019 vs +$604 |
| multi-stage vs single-stage: FTMO 2-Step vs 1-Step | −$210 vs +$134 | +$1,654 vs +$2,019 |
| futures firms (best: Topstep) vs CFD (best: FTMO 1-Step) | −$318 vs +$134 | +$1,079 vs +$2,019 |

**Verdict.**
- **Geometry is worth more than a +0.02 R edge** in both worlds.
- **Execution cost is worth more than a +0.05 R edge** in the base world.
- **Edge only dominates at ≥ +0.05 R.** P907/P908 put that out of reach.

## 4. Expanded account registry (Output 4)

All 9 purchasable accounts. Programme metrics are at **zero gross edge**: first the base cost world, then the frictionless world.

| account | model | cost | drawdown | consistency | payout restrictions | ECAV base / frictionless | P(pay, 12 months) base / frictionless | P(≥ 3 payouts) base / frictionless | single-account EV base |
|---|---|---|---|---|---|---|---|---|---|
| FTMO 1-Step 100K | evaluation, CFD | ~$579 | 10% EOD trail, 3% daily | 50% positive-day best day (eval) | 14 days, then on demand; 90% | **+$134** / +$2,019 | 0.15 / 0.32 | 0.08 / 0.22 | +$134 |
| FTMO 2-Step 100K | 2-stage, CFD | ~$626, refunded | 10% static, 5% daily | none | 14 days; 80% | −$210 / +$1,654 | 0.09 / 0.21 | 0.05 / 0.12 | −$210 |
| Topstep 50K Standard | evaluation, futures | $49/month + $149 | $2,000 EOD lock | 55% (eval) | 5 days ≥ $150; 50% up to $2,000 | −$318 / +$1,079 | **0.71** / **0.92** | **0.35** / **0.69** | −$16 |
| Topstep 50K No-Activation | evaluation, futures | $95/month | as above | as above | as above | −$438 / +$991 | 0.56 / 0.84 | 0.27 / 0.62 | −$39 |
| FN Flex 50K | evaluation, futures | $69.99 | $1,500 EOD lock | 40% (eval) | 5 days ≥ $200; 50% up to $1,500 | −$397 / +$636 | 0.38 / 0.79 | 0.11 / 0.38 | −$18 |
| MFFU Rapid 50K | evaluation, futures | ~$104.50/month | $2,000 intraday | 50% (eval) | $2,100 buffer; daily | −$827 / +$84 | 0.08 / 0.41 | 0.03 / 0.24 | −$91 |
| Apex 50K EOD | evaluation, futures | ~$197 + $99 | $2,000 EOD | 50% (funded) | safety net; ≤ 6 payouts | −$833 / −$286 | 0.06 / 0.22 | 0.01 / 0.06 | −$180 |
| **FN Direct 50K** | **instant**, futures | $169.99 | $2,000 EOD lock, $1,000 DLL | **20% perpetual** | $2,100 buffer + $800; $1,200 cap; ≤ 5 payouts | −$425 / +$606 | 0.16 / 0.75 | 0.02 / 0.18 | −$84 |
| **Tradeify Lightning 50K** | **instant**, futures | $349–469 | $2,000 EOD lock, $1,250 DLL | 20 → 25 → 30% | $1,000 minimum; cap ASSUMED | −$297 / +$604 | 0.24 / 0.52 | 0.00 / 0.04 | −$140 |

**Most programme losses come from rebuying, not from the first ticket.** Single purchases of Topstep (−$16) and FN Flex (−$18) lose almost nothing; the programme (−$318, −$397) loses through repeat purchases at negative drift. A single ticket is a cheap lottery; a rebuy habit is the loss engine.

Incomplete (not modelled): Elite Trader Funding (HTTP 403), Take Profit Trader PRO (no price), FN Legacy, FN Stellar Instant (CFD; aggregator only).

## 5. Instant-funded assessment (Output 5)

**Instant-funded accounts dominate nothing.**

| account | ECAV base / frictionless | P(any payout) base | P(≥ 3 payouts) base |
|---|---|---|---|
| FN Direct | −$425 / +$606 | 0.16 | 0.02 |
| Tradeify Lightning | −$297 / +$604 | 0.24 | 0.00 |

- On ECAV, FTMO 1-Step beats both in both cost worlds.
- On payout probability, Topstep beats both, 0.71 vs ≤ 0.24.
- On repeatability they are near zero, because tight perpetual consistency rules, buffers and payout caps throttle the funded stage.

Instant pricing does buy something: no evaluation risk. The 20–25% consistency rules and $1,000–1,200 caps take that back. **Instant-funded models are not a shortcut; they are an evaluation moved inside the funded account.**

## 6. Capital-acquisition architectures by edge level (Output 6)

| gross edge | world | max value (account, ECAV, P(pay)) | max P(payout) (account, P, ECAV) | most repeatable (account, P(≥ 3)) |
|---|---|---|---|---|
| **none** | base | FTMO 1-Step, **+$134**, 0.15 | Topstep 50K, **0.71**, −$318 | Topstep 50K, 0.35 |
| none | frictionless | FTMO 1-Step, +$2,019, 0.32 | Topstep, 0.92, +$1,079 | Topstep, 0.69 |
| **+0.01 R** | base | FTMO 1-Step, +$333, 0.18 | Topstep, 0.76, −$162 | Topstep, 0.40 |
| +0.01 R | frictionless | FTMO 1-Step, +$2,424, 0.34 | Topstep, 0.94, +$1,360 | Topstep, 0.75 |
| **+0.02 R** | base | FTMO 1-Step, +$524, 0.20 | Topstep, 0.80, **+$29** | Topstep, 0.47 |
| +0.02 R | frictionless | FTMO 2-Step, +$3,058, 0.28 | Topstep, 0.95, +$1,805 | Topstep, 0.80 |
| **+0.05 R** | base | FTMO 1-Step, +$1,496, 0.27 | Topstep, 0.90, +$811 | Topstep, 0.67 |
| +0.05 R | frictionless | FTMO 2-Step, +$6,808, 0.38 | Topstep, 0.99, +$3,193 | Topstep, 0.89 |

**Recommended architecture by level:**

| edge | architecture |
|---|---|
| **no edge** | **one FTMO 1-Step lottery**, admissible sizing, only if seed money exists; never a Topstep stack, which pays often but loses money |
| **+0.01 R** | the same; still a lottery (P(pay) 0.18) |
| **+0.02 R** | FTMO 1-Step for value. Topstep becomes break-even and highly repeatable (P(≥ 3) 0.47), a cash-flow leg once its EV is positive |
| **+0.05 R** | a mixed stack: FTMO 2-Step/1-Step for value, plus Topstep for frequent payouts; scale accounts (P905: EV roughly linear in account count) |

## 7–9. Route ranking with probabilities (Outputs 7, 8, 9)

Probabilities are for one person-year from today. Trading-route values come from this study and P906–P908; the non-trading route is judgement.

| rank | route | P(first payout or first £ within 12 months) | P(repeatable) | EV and safety | from £0? |
|---|---|---|---|---|---|
| **1** | **6. Alternative route: earned or granted seed capital** (paid quant, data or software work; consulting; selling research tooling; grants), then the routes below | **0.6–0.85** (judgement; depends on the person's skills and hours) | **high** | positive and non-random; no counterparty or conduct risk | **yes**: the only route that starts at £0 |
| **2** | **3. Account geometry optimisation**: one FTMO 1-Step, admissible sizing, wide stops | **0.15** | 0.08 | **+$134** per ~$580, about 85% fee loss | needs ~£460 |
| 3 | 1. Discover edge (pre-registered, P834-grade) | ~0.03–0.05 | ~0.02 | 0 of ~10 directions validated in P800–P908 | £0 to research; capital to deploy |
| 4 | 2. Replicate institutional edge (trend, FTMO Swing) | ~0.02–0.04 | ~0.015 | P(+0.02 R) 0.085 (P908); gated on FTMO swaps | needs ~£460 |
| 5 | 4. Multi-account architecture (e.g. Topstep 50K × 3) | **0.71 single → ~0.97 with 3 distinct streams** | 0.35 per account | **−$318 per account**: pays often, loses money | needs ~£40/month per account |
| 6 | 5. Instant-funded (FN Direct, Lightning) | 0.16–0.24 | ≤ 0.02 | −$297 to −$425 | needs £130–370 |

**Probability each trading route becomes repeatable** (≥ 3 payouts in 12 months, base world): Topstep 0.35 (at negative EV), FTMO 1-Step 0.08, FTMO 2-Step 0.05, instant ≤ 0.02. **No trading route is both repeatable and positive-EV without edge.**

## The critical question

> If Aurum never discovers a statistically validated edge, what is the highest-probability path to generating capital?

**Not a trading route.** Without edge:
- every futures, instant and multi-stage prop architecture is ECAV-negative under realistic costs;
- the one positive architecture, FTMO 1-Step, is a 15% lottery worth +$134 a year on a ~$580 ticket;
- multi-account stacks raise the *probability* of a payout (Topstep 0.71 → ~0.97) while making expected capital *more negative*;
- historically, most payout dollars to traders were variance funded by other traders' fees.

The highest-probability path from £0 is **seed capital earned or granted outside trading**, used in this order:
1. A **£0 cost measurement** (P910).
2. **At most one** admissible FTMO 1-Step ticket, and only if the measurement shows friction ≤ 0.03 R.
3. Account stacking, only after a measured positive per-account EV.

That is the fastest (weeks, not a 12-month lottery), safest (no counterparty, conduct or variance risk) and cheapest (no fees) path the evidence supports.

## 10. Recommended P910 milestone

**P910 — FTMO Free-Trial Cost and Execution Ledger (£0).**
- **Swaps and costs:** read the actual swap points, spreads and commissions for ~25 symbols over 3 weeks, including a triple-swap Wednesday. This is P908's gate for trend and for every multi-day FTMO family.
- **Live friction:** run the admissible FTMO 1-Step policy (1.4% per trade, one trade a day, wide stops) on the free trial for 4 weeks. Measure **realised friction in R per trade** (spread, slippage and swap), which is P906's single most valuable lever (+$1,885).
- **Decision rules, fixed in advance:**

  | measured result | action |
  |---|---|
  | friction ≤ 0.03 R and average swap markup ≤ 0.5% a year | fund one FTMO 1-Step ticket, and trend replication |
  | friction ≤ 0.03 R, swaps higher | fund one FTMO 1-Step ticket only |
  | friction > 0.06 R | **no prop purchase**; capital comes from route 1 only |

- **Cost and duration:** £0 and ~4 weeks. It decides routes 2–4 at once, so its value of information exceeds any edge search.

## Limits

- **Decomposition shares** (Output 2) are judgement ranges anchored to two firm-level datasets: FPFX, a single vendor, 2024; and MFF, allegations in a dismissed case.
- **Engine values** reuse P906's i.i.d. engine with assumed review-denial rates.
- **Tradeify Lightning's** payout cap and profit goal are assumed.
- **Route 1 probabilities** are judgement about a non-trading activity and depend on the person; they are not modelled.
- **Sources:**
  - [Finance Magnates / FPFX](https://www.financemagnates.com/forex/analysis/exclusive-only-7-of-300000-prop-trading-accounts-achieved-payouts/)
  - [CFTC press release](https://www.cftc.gov/PressRoom/PressReleases/8771-23)
  - [CFTC complaint](https://www.cftc.gov/media/9196/enftradersglobalgroupcomplaint082923/download)
  - [MFF dismissal commentary](https://www.desilvalawoffices.com/articles/blog/2025/may/cftc-case-dismissed-my-forex-funds-controversy-h/)
  - [Finance Magnates on MetaQuotes](https://www.financemagnates.com/forex/metaquotes-did-a-huge-favor-for-prop-trading-70-of-traders-want-regulation/)
  - [prop firm shutdown log](https://propnavi.io/en/blog/prop-firm-shutdowns-history/)
  - [payout-denial categories](https://hftarbitrageplatform.com/en/prop-firm-payout-denials/)
  - [Tradeify pricing](https://blog.traderspost.io/article/tradeify-pricing-evaluation-guide)
  - P906 Registry v2 for all firm rules.
