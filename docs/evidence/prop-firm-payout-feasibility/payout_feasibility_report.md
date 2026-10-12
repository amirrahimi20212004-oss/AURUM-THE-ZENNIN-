# Futures prop-firm payout feasibility

Rules and prices were checked on **2026-10-12**. This is research only: nothing was bought, no account was created, no firm was contacted, and no referral link was used.

> **⚠ Single-account results only. Do not multiply them by the number of copied accounts.**
> Every probability, payout and ROI in this study is for **one account traded alone**: buy, pass or breach, re-buy, first payout. Running the same trades across several accounts (copy trading) does **not** produce independent draws. Every copy takes the same day's loss, so copies breach together, and the chance that *at least one* pays is far below "1 minus the product of independent failures". Multi-account trading is also limited by:
> - **firm account caps**, e.g. FundedNext 5 active and 10 per month, Tradeify one account per user, Lucid household rules;
> - **copier restrictions**: only listed copiers allowed, same-owner accounts only, hedging or counter-position bans, cross-account forfeiture at TradeDay and TakeProfitTrader;
> - **per-account and per-user payout limits**, e.g. MFF Pro's cap "per user" and Lucid's $15,000 cap across all accounts on a move to live.
>
> Assessing several accounts needs a separate **joint simulation**: one shared daily P&L path applied to every copy, each firm's caps and copier rules, and fees and payouts aggregated across accounts. That simulation is not built. The model here does not do it.

**Bottom line.** The rules alone cannot say which plan is most likely to pay us. That depends on Aurum's own net daily P&L distribution, which we do not have yet.

What the rules do show:

- Which plans are cheapest to enter.
- Which plans allow the fastest first payout.
- Which plans have the most forgiving funded-stage mechanics.

They also show one thing loudly. **At zero edge, every plan loses money in expectation.** In our runs, between 6% and 33% of zero-edge simulated campaigns still reached a paid first payout through variance alone. Prop-firm payouts by themselves are therefore not evidence of edge.

All probabilities and ROIs below are **conditional on explicitly illustrative inputs**. They are not estimates of our outcomes.

## Deliverables in this directory

| File | What it is |
|---|---|
| `rules_matrix.csv` | 97 rows, one per plan and account size. Each row has costs, evaluation rules, funded rules, payout rules, live-transition rules and risk rules, with the primary-source URL, check date, source confidence, any unknown model inputs, and every rule the model cannot represent. |
| `payout_feasibility_model.py` | Stdlib-only simulator: no network access, no credentials, Python 3.9 or later. See "Using the model". |
| `plan_rules.json` | Machine-readable model inputs, generated from the evidence. `null` means unknown, and the model refuses that plan. `"none"` means the firm's primary source says the rule does not exist. |
| `research_evidence.json` | Full audit trail. For each firm: the researcher's extraction (every claim has a direct URL and a verbatim quote) and an independent verifier's re-check (CONFIRMED / CONTRADICTED / UNCONFIRMABLE). It also holds a cross-firm completeness critique (47 issues). |
| `adjudications.json` | 103 explicit decisions on values the automatic mapping could not settle. Each has a quote, URL, confidence and any conservative assumption. |
| `build_outputs.py` | Regenerates `rules_matrix.csv` and `plan_rules.json` from the two files above. |
| `rules_only_results.txt/.json` | Rule-only comparison: no P&L assumptions. |
| `scenario_results_50k_sd400.*`, `scenario_results_25k_sd250.*` | Illustrative scenario runs. |
| `test_payout_feasibility_model.py` | 35 deterministic tests of the model mechanics. |

## How the evidence was gathered and checked

1. **Research.** One research pass per firm used only the firm's own website, help centre, terms and agreements, and checkout or pricing pages viewable without logging in. That includes pricing data embedded in the firm's own pages. Search engines and the ImanTrading comparison were used only to discover URLs. No value was taken from them.
2. **Verification.** An independent verifier per firm re-opened the cited pages and tried to refute each value. Result: 556 checks CONFIRMED, 9 CONTRADICTED and 25 UNCONFIRMABLE. Most contradictions were conflicts between two of a firm's own pages.
3. **Critique.** A completeness critic reviewed all firms together.
4. **Adjudication.** Every value that feeds the model was settled from quoted evidence, under these rules:
   - "None" requires a primary quote saying the rule does not exist. Silence is not "none".
   - **When a firm's own pages conflict, the value worse for the trader is used**, and the conflict is recorded.
   - A rule that does not fit the model may be approximated **only in the stricter direction**, and the approximation is labelled.

   The adjudications were done in-session rather than by a second automated audit, because usage limits stopped that run. Each one cites the quote it relies on.
5. **Confidence.** Every model input carries an evidence level in `plan_rules.json` (`field_confidence`), and the CSV column `model_inputs_by_evidence` counts them per row:
   - **VERIFIED:** the researcher quoted it from an official page **and** the independent verifier confirmed it there.
   - **SOURCED:** one agent quoted it from an official page; no contradiction.
   - **ADJUDICATED:** a quote-backed decision in `adjudications.json`.
   - **ADJUDICATED+ASSUMPTION / ASSUMED:** a stated conservative approximation or default.
   - **CONTRADICTED / UNVERIFIED:** value withheld; the plan is refused.

   `source_confidence` is derived from those counts and from the model's own refusal check. It states the dual-verified share, which is a lower bound because loosely phrased verifier checks may not match a field. Current result: **51 rows MEDIUM** (21–73% of model inputs dual-verified; each uses 2–4 stated conservative approximations), **46 rows LOW** (plan refused: a required rule is unknown), **no row HIGH**.

   `strict_mode` shows whether `--strict` accepts the row. Strict mode accepts only VERIFIED, SOURCED or assumption-free ADJUDICATED inputs, so it **currently refuses all 97 rows**: the 46 with unknown rules, and the 51 that rely on at least one approximation, such as rounding "6–12 business hours" to 1 day or taking the stricter value in a conflict. Claim columns with no primary-source support read `UNVERIFIED`.

## 1. Executive comparison of verified plan mechanics

These are like-for-like **50K** tiers. Prices are full list prices; displayed promo prices follow the slash. Funded drawdowns are enforced on intraday equity unless stated otherwise.

| Plan | Price list / promo | Billing | Eval target / DD (type) | Eval consistency, min days | Funded DD (type) | Funded first-payout gate | First-payout cap, split |
|---|---|---|---|---|---|---|---|
| MFF Rapid (intraday funded) | $209 / $125.40 | one-time | $3,000 / $2,000 (EOD trail) | 50%, 2 d | $2,000 **intraday trail**, from $0 | buffer $2,100, min $500, 24h after first trade | no cap (inferred), 90% |
| MFF Rapid EOD | $225 / $135 | one-time | $3,000 / $2,000 (EOD) | 30%, 4 d | $2,000 EOD trail | buffer $2,100, min $500 | no cap, 90% |
| MFF Pro | $265 / $159 | one-time | $3,000 / $2,000 (EOD) | 50%, 2 d | $2,000 EOD trail | 14 calendar days + buffer $2,100, min $1,000 | $100K, **80%** |
| MFF Builder | $153 / $91.80 | one-time | $3,000 / $2,000 (EOD), soft DLL $1,000 | none, 1 d | $2,000 EOD, soft DLL | 2 traded days, buffer $2,100, min $500, 50% funded consistency | $2,000, **80%** |
| FundedNext Flex | $133.99 / $69.99 | one-time | $2,500 / $1,500 (EOD) | 40% (raises target, no breach) | $1,500 EOD, no DLL | 5 benchmark days ≥ $200, min $250, ≤ 50% of profit | $1,500, **95%** |
| FundedNext Rapid Pro | $299.98 / $159.99 | one-time | $3,000 / $2,000 (EOD) | none, 1 d | $2,000 EOD | 3 days, ≥ $500 cycle profit, 40% funded consistency | $1,200, 90% |
| FundedNext Rapid Daily | $299.98 / $169.99 | one-time | $3,000 / $2,000 (EOD), soft DLL $1,000 | none, 1 d | $2,000 EOD, soft DLL | buffer $2,100, min $250, daily | $1,200, 90% |
| FundedNext Direct (no eval) | $283.99 / $169.99 | one-time | n/a | n/a | $2,000 EOD, soft DLL $1,000 | buffer $2,100 + ≥ $800; **20% perpetual consistency** | $1,200, 90% |
| Tradeify Growth | $145 / $102 | one-time | $3,000 / $2,000 (EOD), soft DLL | **35% (conflict, stricter used)**, 1 d | $2,000 EOD, soft DLL | 5 days ≥ $150; min balance +$3,000 to request (modelled as retained buffer) | caps by payout number, 90% |
| Tradeify Select Flex | $165 / $116 | one-time | $3,000 / $2,000 (EOD) | 40%, 3 d | $2,000 EOD, no DLL | 5 winning days ≥ $150, ≤ 50% of profit | $2,500, 90% |
| Tradeify Select Daily | $165 / $116 | one-time | $3,000 / $2,000 (EOD) | 40%, 3 d | $2,000 EOD, soft DLL $1,000 | buffer $2,100, min $250, daily | $1,250, 90% |
| Tradeify Lightning (no eval) | $492 / $344 | one-time | n/a | n/a | $2,000 EOD, soft DLL $1,250 | P1 profit goal $3,000; **20% consistency**; 5 days (conflict) | $2,000, 90% |
| TradeDay Quick Pay Intraday | $131 / $53 | **monthly** | $3,000 / $2,000 (**intraday trail**) | 30%, 5 d | $2,000 **intraday**, on gross profit | min $250, any day | no published cap (modelled at $250), **50%** below $4K profit |
| TradeDay Quick Pay EOD | $175 / $70 | **monthly** | $3,000 / $2,000 (EOD) | 30%, 5 d | $2,000 **intraday** | as Quick Pay | as Quick Pay |
| TradeDay Fast Pass EOD | $189 / $95 | **monthly** | $3,000 / $2,000 (EOD) | 45%, 3 d (conflict) | $2,000 EOD, 45% funded consistency | 5 days ≥ $150, ≤ 50% of balance | $1,500, 80% |
| Lucid LucidFlex / LucidDaily (4 configs) | **UNVERIFIED** (site blocks automated access) | one-time | $3,000 / $2,000 (EOD, or intraday on some Daily configs) | 50% with cushion | Flex EOD; Daily **intraday** | Flex: 5 days ≥ $150, ≤ 50% of profit; Daily: buffer $2,100 | Flex $2,000; Daily uncapped; 90% |
| TakeProfitTrader Test → PRO | **UNVERIFIED list price** ($102 first month with NOFEE40) | **monthly** + $130 activation | $3,000 / $2,000 (EOD) | 50% (raises target), 3 d | $2,000 **intraday** incl. unrealized | buffer $2,000; minimum payout **unpublished** | no cap, 80% |
| Purdia Instant Funding (25K/50K EOD; Static 100K/150K; Pilot 100K) | $349–$2,299 (50% promo) | one-time | Not instant: an SFA stage must hit a target over ≥ 10 days with no payouts | — | payout-stage static DD **unpublished** | Protected Buffer for new customers **unpublished** | ≤ $10K total including payouts |

What the full matrix (all sizes) shows:

- **Model coverage.** 51 of 97 rows have every rule the model needs from primary sources. The other 46 are refused, with the missing fields named in the `model_inputs_unknown` column:
  - all Lucid rows: price;
  - TakeProfitTrader: list price and minimum payout;
  - TakeProfitTrader PRO+ and PRO+ Development: invitation-only, terms unpublished;
  - all Purdia rows: payout-stage drawdown and buffer;
  - Tradeify Select 300K: minimum payout unpublished, and V1/V2 figures conflict.
- **Missing variants.** Paid add-ons are documented in `notes` and claims but are **not** separate rows. These include the MFF Pro 1-Day, the MFF Builder $1,500-MLL version, the FundedNext Rapid Pro DLL add-on and the Tradeify Select 50% consistency add-on. Treat this as a known gap.

## 2. Conditional shortlists

### 2a. Lowest cash outlay (rules only)

The measure is the minimum cash to reach a funded account: evaluation price plus activation, at list price. A monthly plan only stays at this figure if you pass within the first billing month.

| Rank | Plan | Cash to funded (list) | Notes |
|---|---|---|---|
| 1 | Tradeify Growth 25K | $99 | One-time. Promo $69. Funded profit of +$1,750 needed before the first request. |
| 2 | TradeDay Quick Pay Intraday 25K | $100 **per month** | Promo $40 for the first month. Recurring until you pass. 50% split on early payouts. |
| 3 | MFF Builder 25K | $105 | One-time. Promo $63. 80% split. |
| 4 | Tradeify Select Flex / Select Daily 25K | $109 | One-time. Promo $76. Resets $75. |
| 5 | FundedNext Flex 50K | $133.99 | One-time. Promo $69.99 with the firm's own code. Cheapest **50K** entry. |

The real cash outlay is **expected attempts × price**. With the illustrative inputs below, a campaign averages 1.3 to 2.9 purchases. Section 2d covers this.

### 2b. Quickest possible first payout (rules only)

The minimum is set by the evaluation's minimum days plus the funded stage's minimum days, plus processing time. It also depends on how much funded profit a first request requires.

| Plan | Minimum trading days to first request | + processing | Minimum funded profit before the first request (50K) |
|---|---|---|---|
| FundedNext Rapid Daily | 2 | 1 business day | $2,350 (buffer $2,100 + $250) |
| MFF Rapid (intraday or EOD funded) | 3 (EOD variant 5) | ≤ 1 day | $2,600 |
| MFF Builder | 3 | ≤ 1 day | $2,600 |
| FundedNext Rapid Pro | 4 | 1 day | **$500** |
| Tradeify Select Daily | 4 | ≤ 3 days | $2,350 |
| TradeDay Fast Pass | 8 | 1 day | $750 |
| TradeDay Quick Pay | 6 | 1 day | **$250**, but with a 50% split |
| FundedNext Flex / Tradeify Select Flex | 6–8 | 1–3 days | $750–$1,000 |

Fewest days and lowest dollar hurdle point in opposite directions:

- **Rapid-style plans** allow the fewest days, but they require clearing a buffer of about drawdown + $100 first.
- **FundedNext Rapid Pro and TradeDay** need the smallest funded profit before a request.

In simulation, the median time to a paid first payout was 41 to 92 trading days for every 50K plan (38 to 79 at 25K). That count includes failed attempts.

### 2c. Most forgiving funded-account mechanics (rules only)

We ranked plans on four things: the drawdown type in the funded stage (end-of-day trailing is gentler than intraday trailing); whether there is a daily loss limit, and whether it is soft or hard; any funded consistency rule; and any non-withdrawable buffer.

1. **FundedNext Flex.** EOD trailing that locks at +$100, no DLL, no funded consistency, no buffer. Payout needs 5 days of at least $200, and each request is capped at 50% of profit and $1,500. 95% split.
2. **Tradeify Select Flex.** EOD trailing, no DLL, no funded consistency, no buffer. Needs 5 winning days, and requests are capped at 50% of profit.
3. **FundedNext Rapid Pro.** EOD trailing, no DLL, no buffer. A 40% funded consistency rule applies.
4. **MFF Rapid EOD / Builder.** EOD trailing, but an approximately $2,100 buffer must be cleared. Builder adds a soft DLL and 50% funded consistency.

**Least forgiving** funded stages:

- MFF Rapid (intraday-funded) and LucidDaily: intraday trailing, plus a buffer.
- TradeDay Quick Pay: intraday trailing on gross profit, so payouts erode the cushion. 50% early split.
- FundedNext Direct and Tradeify Lightning: a 20% consistency rule, which needs at least 5 roughly equal profitable days.
- TakeProfitTrader PRO: intraday trailing including unrealized P&L.

### 2d. Best expected net ROI — only under these explicitly stated simulated inputs

**Inputs.** All are **illustrative**, not estimates of our P&L:

- daily net P&L drawn from a Student-t distribution (df 4) with sd **$400** (50K tier) or **$250** (25K tier);
- mean of −0.05, 0, +0.05, +0.10 or +0.20 × sd per day;
- intraday lows and highs drawn from Brownian-bridge extremes;
- up to 3 purchases or resets per campaign, a 126-trading-day horizon, and list prices;
- trading stops once the first payout is requested;
- **firm honours every compliant request (honour rate 1.0, an assumption)**;
- 2,000 campaigns per plan per scenario.

The standard error on "paid" is at most ±1.1 percentage points.

| Scenario (50K, sd $400) | Highest P(paid first payout) | Best mean net ROI on fees |
|---|---|---|
| negative edge (−$20/day) | TradeDay Quick Pay 16–18%, Select Flex 15% | **all negative**: best FundedNext Flex −74% |
| **zero edge — WARNING** | TradeDay Quick Pay 31–33%, Select Flex 29% | **all negative**: best FundedNext Flex −41%, range −41% to −94% |
| small edge (+$20/day) | TradeDay Quick Pay 50–54%, Select Flex 47% | only FundedNext Flex is positive (+5%); next best Select Flex −18% |
| moderate edge (+$40/day) | TradeDay Quick Pay 67–69%, Select Flex 66% | FundedNext Flex +66%, Select Flex +36%, Direct +28%, Rapid Pro +26% |
| strong edge (+$80/day) | TradeDay Quick Pay 94%, Select Flex 91% | FundedNext Flex +228%, Tradeify Growth +169%, Direct +156% |

How to read this:

- **The highest chance of a paid payout is not the best ROI.** TradeDay Quick Pay pays most often because a request needs only $250. Its first payout is sized at the $250 minimum (no cap is published, so the stricter case is used) and split 50/50. ROI is therefore negative even with a strong edge.
- **Every plan loses money with zero edge.** The "paid" rates of 6–33% are what variance alone produces.
- **FundedNext Flex leads on ROI** across all non-negative scenarios at 50K. The reasons are its lowest list price, no buffer, a 95% split and a $1,000 profit hurdle. At 25K with sd $250 the leader is **FundedNext Rapid Pro** (+32% moderate edge, +154% strong edge), followed by Tradeify Select Flex. FundedNext Flex has no 25K size.
- **The ranking depends on volatility relative to drawdown and on mean edge.** It must be re-run on our own P&L.
- **The unmodelled rules can only lower these numbers.** They are listed per row: micro-scalping deductions, news bans, holding rules, discretionary reviews, inactivity closure, forced live transitions and earnings caps.

## 3. Data we still need before any purchase decision

Recommendation: **do not buy any account yet.** Collect the following, then run the model on it.

1. **Target instrument(s).** ES, MES, NQ, MNQ or other. Contract limits differ by plan and size, and FundedNext and Tradeify count micros 10:1 against minis.
2. **Intended holding time and trade frequency.** Several firms penalise or prohibit very short holds: FundedNext micro-scalping deductions for trades under 10 seconds, Tradeify's 10-second rule, Lucid HFT and microscalping forfeiture. All force flat before the close, and all ban weekend holds.
3. **Contract size per trade and the maximum position.** This sets the dollar volatility of daily P&L relative to each plan's drawdown. That ratio, more than any rule, decides pass and breach rates.
4. **Maximum monthly evaluation budget.** This sets `--max-attempts` and decides whether monthly-billed plans (TradeDay, TakeProfitTrader) are viable.
5. **A large sample of NET daily P&L.**
   - Simulated or live, after **that firm's** commissions, exchange and NFA fees, and slippage.
   - Firm commissions differ: FundedNext and TradeDay quote per side (NQ about $2.88), Tradeify and Purdia quote round trip, Lucid's pages conflict between per side and round turn, and MFF publishes none.
   - Include intraday low and high open P&L per day, because almost every plan enforces drawdowns on intraday equity. Without these columns the model refuses those plans, or tags results `OPTIMISTIC_NO_INTRADAY`.
   - **Aim for at least 250 trading days** (a year) of out-of-sample data. With fewer, the uncertainty in mean daily P&L is larger than the edge differences that separate these plans.
   - **Do not use the FTMO CFD bid/ask data elsewhere in this repository** for ES/MES/NQ/MNQ costs. It is not CME execution data. The P912 recorder measures CFD quotes only.
6. **A view on payout honour risk.** Every firm reserves discretion to review, deny or claw back payouts. Run `--honour-rate` below 1.0 as a sensitivity check. Two firms publish their own outcome statistics:
   - MyFundedFutures: 39.2% of participants who reached the simulated funded stage earned at least one payout; 19.97% of evaluation participants passed. Source: https://myfundedfutures.com/plans/rapid.
   - Tradeify: 28.5% of funded participants received a payout; 17.2% of evaluation accounts passed. These figures exclude Lightning. Source: https://tradeify.co/.

## 4. Change risk: recheck on the exact checkout day

Treat every item below as volatile. Re-read it on the firm's own page immediately before paying, and re-run `build_outputs.py` and the model if anything differs.

- **Promotions and codes:**
  - MFF `CLUB` (40% off);
  - FundedNext `FNFLEX` (47% off the first 2 purchases, 40% after), `RAPID` (first-purchase prices for new users only; existing users pay more), `FNDIRECT` (40%, "until further notice");
  - Tradeify `GEMS` (30%, stated to end 15 Oct 11:59 PM EST);
  - TradeDay `FLASH` (its code dependence was not confirmed);
  - TakeProfitTrader `NOFEE40` (first month only, no reset);
  - Purdia `SEPT50`/`SEPT60` (still shown in October), plus a "limited-time" 7-day minimum instead of 10 on the /5days campaign.
- **Price conflicts between a firm's own pages:**
  - TradeDay: homepage versus FAQ prices for 7 of 12 sizes, and Quick Pay Intraday 100K/150K resets.
  - Tradeify: Growth 100K/150K resets ($155/$215 vs $169/$229) and Select 300K ($349 vs $449).
  - MFF: Builder 150K payout cap ($3,500 vs $4,500), and Pro "per user" vs "per cycle" for the $100K cap.
- **Rules effective by purchase date:**
  - Tradeify Select caps for purchases after 1 Sep 2026.
  - TradeDay Fast Pass 45% funded consistency for accounts opened from 26 Jul 2026.
  - TakeProfitTrader 3-day evaluation for tests bought from 17 Aug.
  - **Purdia's Protected Buffer for first purchases from 2026-10-12 (the check date)** and a new consistency framework published on the same day.
- **Unpublished numbers you will see only at checkout or in the dashboard:**
  - all Lucid prices and resets, and LucidFlex DLL-On amounts;
  - TakeProfitTrader monthly list prices, minimum payout, and PRO+ costs;
  - Purdia's payout-stage drawdown and buffer, and minimum payout for 25K/50K/Static;
  - TradeDay Quick Pay per-request cap.
- **Discretion and terms:** every firm can change rules and deny or withhold payouts at its discretion.
  - **MyFundedFutures:** a non-public simulated-trader agreement governs. A $10K single-day profit forces a live transition.
  - **FundedNext:** its own pages name different entities: GrowthNext F.Z.E. (UAE), FundedNext Ltd (Comoros) and FundedNext Limited (HK). The ToS overrides the help centre, and Direct has no public challenge terms.
  - **Tradeify:** live transition can be imposed after any payout. Its CFTC IB registration belongs to an affiliate, not to the operator.
  - **Lucid:** the agreement allows clawback of paid rewards. LucidDaily's maximum daily profit forces a move to live.
  - **TakeProfitTrader:** says PRO payouts are funded from test fees.
  - **TradeDay:** cross-account forfeiture.
  - **Purdia:** payouts over $500 are manually reviewed.

  These are listed per row under `unmodelled_rules`. Read the funded-trader agreement shown at checkout before accepting it.

## Using the model

```bash
cd docs/evidence/prop-firm-payout-feasibility
python3 payout_feasibility_model.py --rules-only                                    # rule-only comparison
python3 payout_feasibility_model.py --pnl-csv our_daily_pnl.csv --plans "*-50K"     # our data (net_pnl, intraday_low, intraday_high)
python3 payout_feasibility_model.py --scenarios default --scenario-sd 400 --plans "FN-*,TFY-SELECT-*"
python3 payout_feasibility_model.py --pnl-csv our.csv --price "LUCID-LUCIDFLEX-50K=..."  # price seen at checkout
python3 payout_feasibility_model.py --pnl-csv our.csv --honour-rate 0.8 --max-attempts 2
python3 payout_feasibility_model.py --rules-only --strict   # refuses every plan today (see section on confidence)
python3 -m pytest -q   # model tests
```

**Outputs.** Separate columns for evaluation pass rate per attempt, first-payout **eligibility**, **request**, and **paid**. Paid means the request survived processing, multiplied by the honour-rate assumption. There are also median days, mean fees, mean net cash with its p10, p50 and p90, and ROI.

**Refusals.** The model refuses any plan with an unknown required rule and prints the missing fields. It never fills a gap with a favourable default.

**Conservative choices are tagged.** These include assuming real-time drawdown enforcement where a firm doesn't state it, never-locking evaluation trails where no lock is documented, and stricter values in conflicts. Look for `CONSERVATIVE_ASSUMPTIONS=n`, and see the `assumptions` list in `plan_rules.json`.

**Limitations of the model:**

- **Single account only.** It cannot evaluate copy trading across accounts or firms. See the warning at the top: results must not be multiplied by the number of accounts.
- Daily resampling cannot capture within-day order of fills beyond the low and high. For intraday trailing, the model assumes the day's high came before its low, the conservative order.
- Calendar-day limits are converted at 5/7.
- Monthly fees are charged every 21 trading days.
- Only the first payout is modelled. Later payout economics are out of scope: caps by payout number, continuity rules, live transitions, and buffers paid at 50% on live.
