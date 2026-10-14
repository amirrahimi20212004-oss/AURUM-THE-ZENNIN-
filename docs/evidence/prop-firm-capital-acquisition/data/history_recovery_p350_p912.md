# Project Aurum: history recovery for P350–P912 (capital acquisition and prop firms)

**Source.** Remote branch `origin/claude/eager-tesla-90orqs`. It was read only, with `git show` and `git ls-tree`. Paths below are on that branch. Evidence documents are under `docs/evidence/pNNN/`, scripts under `apps/core/scripts/research/pNNN/` and tests under `apps/core/tests/`.

**Dates.** The series ran from 2026-09-20 (P350, commit e863af0) to 2026-10-09 (P912, commit db00d8c). Each commit date matches the "Date/Run" line in its document.

**Off-topic milestones in the range.** P600–P607 are about LLM token spend and model routing, not trading, and are covered only briefly. `git log origin/claude/eager-tesla-90orqs --oneline | grep -E "P[0-9]{3}"` returns 143 commits and is the step index.

**LSE audit (one paragraph).** `docs/evidence/lse-audit/capability-audit.md` (commit caf191f, 2026-09-11) is an evidence-based audit of the "LSE Vault Edge" v0.3.0 data API (`api.londonstrategicedge.com/vault`), checked against the live API. The plan was the "registered" tier: 50 GB a month, unlimited history. It found 22,966 symbols and 135.1 bn ticks. Tick history varies sharply by asset class: stocks 23 y, FX 17 y, futures 10.5 y from 2016-03, and commodities only 0.4 y. Candle history is much longer; XAU/USD candles go back to 2006. This vault is the data source for P804–P834. P911 could not reach it ("no key").

---

## 1. Firm and product inventory

**Lucid (LucidPro, LucidFlex, LucidDaily, LucidDirect), Quant Tekel, QT or "QT Instant": NOT FOUND.** They do not appear anywhere on `origin/claude/eager-tesla-90orqs`. A case-insensitive `git grep` and `git log -G 'lucid|tekel'` found them only on the current branch `claude/determined-volta-rjn9xh`, in commits 13fcdf8 (2026-10-12, "futures prop-firm payout-feasibility research (7 firms)") and 7f1315e (2026-10-13). Those commits are outside this scope.

The nearest analogues in scope are:
- FundedNext **Direct** (an instant product);
- an **"Instant futures 50K" archetype** that P905 marks as ASSUMED and states is "not a verified product".

**Grades used by the series:**
- **P400:** VENDOR_PUBLISHED / ASSUMED / UNKNOWN.
- **P401:** VERIFIED with a primary-domain URL and a quote.
- **P800:** PRIMARY_FULL / SNIPPET_ONLY / UNVERIFIED.
- **P905:** OFFICIAL / P800 / AGGREGATOR / ASSUMED.
- **P906:** PRIMARY / PRIMARY-SNIP / AGGREGATOR / ASSUMED.

"Official" below means the firm's own page.

### 1a. FTMO (forex and CFD)

| Product | Terms as recorded | Obtained | Evidence | Official? |
|---|---|---|---|---|
| **FTMO 100K 2-Step** (P400 version) | Fee $540 one-time, refunded on pass. Targets 10% then 5%. 10% static max loss, 5% daily loss. No consistency rule. 0 minimum days. 80% split. | 2026-09-20 | `p400/00-capital-geometry-intelligence.md`; `scripts/research/p400/registry.py` (`ftmo_100k`, source brokeranalysis.com) | **No.** All ASSUMED (aggregator); "no primary retrieval succeeded". |
| FTMO 100K 2-Step (P401 verification) | **Verified on ftmo.com:** targets 10%/5%; "Maximum Loss: 10% static limit"; 5% daily loss recalculated at 00:00 CE(S)T; **4 minimum trading days** (P400 had 0); fee refunded with the first reward (2-Step only); 80% split, rising to 90% with the Scaling Plan; first reward claimable on day 14. **Unverified:** the fee ($540 is an aggregator figure); whether the funded account has a best-day rule. | 2026-09-21 | `p401/00-counterparty-reality-verification.md`; `p401/verified.py` (`ftmo_report`) | Yes, 8 of 10 parameters. The fee was ASSUMED. |
| FTMO 100K 2-Step (P800) | As P401. Funded payout gate "14 days, no profit threshold". | 2026-09-24 | `p800/firms.json`; `p800/firms.py` | PRIMARY_FULL. Fee amount UNVERIFIED ("price page 404s"). |
| FTMO 100K 2-Step (P906) | **€540 ≈ $626**, refunded. 10% + 5%. 5% daily, 10% static. Rewards "on request, after a minimum of 14 days". 80% split. | 2026-10-08 | `p906/00-capital-architecture-falsification.md`; `p906/registry_v2.json` | PRIMARY. The fee rests on P800. P905 had read the euro price as dollars, understating it by about 14%. |
| **FTMO 100K 1-Step** (P905 version) | ~$580 one-time, refunded. 10% target. 10% EOD trailing (lock ASSUMED). 3% hard daily. 50% best-day rule in evaluation. First claim at 10 days. 90% split. | 2026-10-08 | `p905/00-capital-acquisition-architecture.md` | AGGREGATOR for fee and split. |
| FTMO 100K 1-Step (P906) | **€499 ≈ $579** (€439 promo). **No refund found.** Daily 3% "from the midnight balance". Max 10% trailing "only from end-of-day balances". Best day ≤ 50% of *positive days'* profit. Rewards on request after 14 days. 90%. | 2026-10-08 | `p906/...` | PRIMARY. Price is PRIMARY-SNIP. |
| FTMO 100K 1-Step (P910 re-verification) | **Target:** 10% of initial capital; no minimum days; trading period "Unlimited". **Daily loss:** equity may not fall below the 00:00 CE(S)T balance minus 3% of initial. **Max loss:** EOD trailing (highest 00:00 balance or initial, minus 10%; "can only increase") and fully resets after a reward. **Best Day:** ≤ 50%, and "not treated as a rule breach"; whether it applies on the funded account is UNKNOWN. **Rewards:** first reward on day 14 or later; later cycles "not stated on any page found". **Split:** 90%. **Fee:** "not refunded" (PRIMARY-SNIP); €499 list, with €399 and €439 promos seen = **$560 = £423** at 2026-10-09 rates (P909 had $579 / "~£460"). **Swing:** "not offered for the FTMO Challenge: 1-Step". **Standard leverage:** FX 1:100, metals and indices 1:50, US2000 1:30, crypto 1:3.33. **Risk guidance:** "maximum recommended risk … 1% to 1.5%". **Conduct:** forbids overleveraging and account rolling. **Free trial:** 14 days. | 2026-10-09 | `p910/00-p909-audit.md` §4; `p910/06-account-rule-and-risk-audit.md` | **Yes (ftmo.com).** Unknowns are listed. |
| FTMO Swing type, Standard funded account, FTMO Futures | **Swing:** weekend holding allowed; leverage FX 1:30, indices 1:15, metals 1:9, commodities and crypto 1:1. **Standard funded:** must close before the weekend. **FTMO Futures:** flat by close. **Scaling:** +25% every 4 months with 10% profit and 2 rewards (OFFICIAL, not modelled). | 2026-10-08 | `p908/00-retail-trend-feasibility.md`; `p907/...`; `p905/...` §1 | Official pages and FAQ. The instrument list came from Propvator (third party). |
| FTMO symbol, swap and commission table (25 instruments) | See section 4. | 2026-10-09T01:37Z | `p910/02-instrument-cost-ledger.csv`; `p910/raw/ftmo_symbols_20261009T013702Z.json` | Official JSON (`ftmo.com/wp-json/ftmo/symbols`). |

### 1b. Topstep (CME futures)

| Product | Terms as recorded | Obtained | Evidence | Official? |
|---|---|---|---|---|
| **Topstep 100K Combine → Express Funded** (P400) | **Fee:** $99/month + $149 activation. **Combine:** 6% target ($6,000); $3,000 trailing MLL; no daily limit (optional add-on DLL); consistency 55%, which "raises the target rather than failing"; minimum days 2 (ASSUMED). **XFA:** 40% consistency gates the payout. **Payout:** 90/10 split; 5 winning days of ≥ $150; cap $4,000 per payout and 50% of balance. Must be flat by 3:10pm CT; no swing trading. | 2026-09-20 | `p400/registry.py` (`topstep_100k`) | Rules VENDOR_PUBLISHED (help.topstep.com). Dollar parameters and fees ASSUMED (propdatalab aggregator). |
| Topstep 100K (P401) | **Verified:** "The MLL … rises as your **end-of-day** balance grows … Once it reaches your **starting balance, it locks permanently**." Also verified: DLL optional and not a violation; both consistency caps; 90% split; minimum winning days; flat by 3:10pm. **Unverified:** monthly fee, activation fee, minimum days. Two aggregators gave a $3,000 and a $4,000 MLL; the primary source settled it at $3,000. | 2026-09-21 | `p401/verified.py` | Yes, 10 of 13 parameters. |
| Topstep outcome disclosure, Jan–Dec 2025 | 16.8% of Combines completed; 51.8% of participants reached Funded at least once; 33.3% of Funded participants took a payout. A separate claim (March 2026, Topstep on X via PropScorer) put payout-request approval at 99.26%. | 2026-09-21 / 2026-10-08 | `p401/...`; `p906/...` §3 | The disclosure is on topstep.com. The 99.26% figure is second-hand. |
| Topstep 100K (P905) | $99/month + $149; 6%; 3% EOD lock; 50% consistency; cap 50% of balance / $5,000. | 2026-10-08 | `p905/...` | P800-grade. |
| **Topstep 50K Standard** (P905, then P906) | **P905:** $49/month + $149 activation; 6%; 4% EOD lock; no DLL (TopstepX); 50% consistency. **P906:** $3,000 target (AGGREGATOR); $2,000 EOD MLL locking at $0; best day < 55% of target; 5 winning days of $150+; ≤ 50% of balance, **cap $2,000** (P905 had $5,000); at most 5 active XFAs. Back2Funded reactivation $599 / $699 / $829, at most twice (OFFICIAL). Commission $1.22 per MES round turn (official fee table). | 2026-10-08 | `p906/registry_v2.json` | PRIMARY. |
| Topstep 50K No-Activation | $95/month; otherwise as Standard. | 2026-10-08 | `p906/...` | PRIMARY. |

### 1c. Other futures firms

| Product | Terms as recorded | Obtained | Evidence | Official? |
|---|---|---|---|---|
| **Apex 100K** (P400) | $85/month (a "discounted estimate"), no activation. 6% target, 3% trailing, no daily limit. Minimum 7 days in evaluation. PA: 50% consistency, 90% split, $2,500 per payout, max 6 payouts, 5 days ≥ $200. | 2026-09-20 | `p400/registry.py` | **ASSUMED.** P401 verified 0 of 6; every primary URL returned HTTP 403. |
| **Apex 50K Intraday** (P800) | $85/month. 6% target, 4% **intraday trail, unlocked**. Safety Net = drawdown + $100 = $2,100 (4.2%) plus 5 days. 100% split. | 2026-09-24 | `p800/firms.py` | SNIPPET_ONLY. |
| Apex 50K Intraday (P905) | $147 one-time + $79. 5% intraday. Buffer $2,600. Cap $2,000 (ASSUMED). 50% funded consistency. 100% split. | 2026-10-08 | `p905/...` | AGGREGATOR. |
| **Apex 50K EOD ("4.0", from 1 March 2026)** | **P905:** $197 one-time + $99; 5% EOD (reported as $2,500). **P906:** $197 + $99 (AGGREGATOR); $3,000 target; $2,000 EOD; safety net = drawdown + $100 "for the lifetime of the PA"; 5 days ≥ $250; best day < 50% since the last payout; $500 minimum; **max 6 payouts per PA**; 100% split. The homepage says "NO Payout Denials", but the user agreement reserves denial. | 2026-10-08 | `p905/...`; `p906/...` | PRIMARY-SNIP (403). |
| **MyFundedFutures Rapid 50K** (P800) | $63 one-time ("as low as $63 depending on current promotions", a floor). 6% target, 4% EOD lock, no DLL. 50% evaluation consistency. Minimum 2 days. $2,100 buffer, then payouts every 24 h. 90% split. | 2026-09-24 | `p800/firms.py` | PRIMARY_FULL (help.myfundedfutures.com). |
| MFFU Rapid 50K (P905, then P906) | **P905:** $104.50/month (AGGREGATOR); 4% EOD lock, then intraday when funded. **P906:** $3,000 target; $2,000 intraday trail; 50% consistency in evaluation; $2,100 realised before the first payout, then $500 per cycle; daily payouts; $500 minimum; 90%; "no reset". No positions within 2 minutes of tier-1 releases. Forbids "identical or opposite strategies across unconnected accounts". | 2026-10-08 | `p906/...` | PRIMARY-SNIP; price AGGREGATOR. |
| **FundedNext Futures Rapid Pro 50K** (P800) | **$79.99** one-time. 6% target, 4% EOD trail locking at start, no DLL. **$250 (0.5%) first payout.** Minimum 1 day (ASSUMED in P900). 90% split. | 2026-09-24 | `p800/firms.py`; `p900/00-capital-acquisition.md` | PRIMARY_FULL. Funded consistency "not located" (P900). |
| FundedNext Rapid 50K (P905, then P906) | **P905:** funded consistency 40% (ASSUMED); first claim at 3 days; cap $1,500. **P906:** **"Effective 10 July 2026, Rapid and Bolt accounts will no longer be available for new purchases or account resets."** Funded 40% consistency is PRIMARY. | 2026-10-08 | `p906/...` | PRIMARY. |
| **FundedNext Flex 50K** | **P800:** 5% target, 3% EOD lock, $250 gate. **P905:** $69.99 (reset $77.99); 40% evaluation consistency; 5 days; cap $1,500; 95% split; OFFICIAL. **P906:** $2,500 target; $1,500 EOD locking at $50,100; 40% of target; "five Benchmark Days ≥ $200 + $500 per cycle"; "Up to 50% (max $1,500)"; 95%. Position limit 3 minis / 30 micros. | 2026-09-24; 2026-10-08 | `p800/...`; `p906/...` | PRIMARY (page modified 2026-09-30). |
| **FundedNext Direct 50K (instant)** | **P905:** no price found. **P906:** $169.99; $2,000 EOD locking at $50,100; $1,000 soft DLL; **20% perpetual consistency** (all-time best day vs cycle profit); $2,100 buffer + $800; $1,200 per cycle; ends after the 5th reward; 90%; a trade required every week. | 2026-10-08 | `p906/...` | PRIMARY (page modified 2026-10-07). |
| FundedNext Bolt, Legacy, Stellar Instant 20K (CFD) | **Bolt:** $99.99, daily payouts of $1,200 per cycle, target and drawdown not found; discontinued with Rapid. **Legacy:** $79.99 (25K), barrier not found. **Stellar 20K:** $480 (ASSUMED), no target, 6% EOD trail with no lock, gate at +5% ($1,000), 70% split. | 2026-10-08 | `p905/...` | Incomplete; Stellar AGGREGATOR/ASSUMED. |
| **Tradeify Growth 50K** | **P800:** 6% target (**ASSUMED; "could not be located from any source"**); 4% EOD lock; payout buffer "inferred 4.2%". **P905:** $80 one-time; 5 days; buffer $2,100; 90%. | 2026-09-24 | `p800/...`; `p905/...` | UNVERIFIED (403; the site "served template placeholders"). |
| **Tradeify Lightning 50K (instant)** | **P906 primary rules:** $2,000 EOD locking at $50,100; $1,250 DLL; consistency 20 / 25 / 30% by payout; $1,000 minimum; no price. **P909:** price $349–469 (TradersPost blog); payout cap and profit goal ASSUMED. | 2026-10-08 | `p906/...`; `p909/...` | Rules PRIMARY; price third-party. |
| Tradeify Select; MFFU Builder / Pro / Rapid EOD; FN Legacy | Named only. | 2026-10-08 | `p905/...` | n/a |
| **Elite Trader Funding 50K** | $165/month + $177. 6% target, 4% intraday. 8 days (ASSUMED). Buffer $2,100 (ASSUMED). 100% split. 8-mini position limit. | 2026-10-08 | `p905/...` | AGGREGATOR; every page 403. |
| **Take Profit Trader PRO** | Funded rules primary: no consistency; buffer = drawdown; 80% above the buffer; daily payouts. PRO+ requires weekly activity. No price or barrier found. | 2026-10-08 | `p906/...` | Partly PRIMARY. |
| **"Instant futures 50K" archetype** | $400. No target. 4% EOD lock. 40% funded consistency. 5 days. Gate $500. Cap $1,500. 90%. | 2026-10-08 | `p905/...` | **ASSUMED composite; "not a product".** |

### 1d. Generic geometries and non-firm entities

- **P350/P351 generic programme.** 8% / 10% two-phase, 5% daily, trailing funded drawdown, 80% split, $500 fee, $6,400 payout, 24 cycles. ASSUMED ("representative, not verified"). Commit 2026-09-20. Files: `p350/...`, `p351/...`.
- **P819 payout simulator geometries.** "FTMO-style" 10% / 10% / 5% daily and "Topstep-style" 6% target / 3% trailing. Source: `scripts/research/p819/payout.py`.
- **Counterparty history (P351, trade press).**
  - ~80–100 firms ceased between February 2024 and late 2025.
  - True Forex Funds: ~$1.2M unpaid.
  - The Funded Trader: admitted >$2M of denied payouts.
  - SurgeTrader and FundingTicks: closed.
  - MyForexFunds: ~$310M frozen; the case was dismissed with prejudice.
- **P909 payout datasets.**
  - **FPFX** (300,000+ accounts): 14% pass; 45% of funded traders paid; 7% of traders paid; average payout about 4% of account size; average spend about $800.
  - **MFF (CFTC):** about $310M of fees against $137M paid to traders.
- **Payout complaints.** WeFund, ERT and FunderPro denial complaints (Trustpilot, unverified).
- **Brokers, not prop firms (P403/P404).** OANDA, IBKR and Tradovate APIs were read. The OANDA adapter received only an unauthenticated HTTP 401.

---

## 2. Engines and code

| Engine (path on branch) | What it models | Tests | Closed-form validation |
|---|---|---|---|
| `apps/core/src/aurum_core/capital/` (`challenge.py`, `elce.py`, `models.py`; P350/P351/P400/P401) | **Challenge:** barrier Monte Carlo of a challenge (`simulate_challenge`). **AccountRules:** target, max and daily drawdown, trailing flag, `trailing_end_of_day`, `trailing_locks_at_start`, `consistency_cap`, minimum and maximum days, split, `firm_annual_survival`, `payout_denial_rate`. **TradeProfile:** win rate, reward:risk, `risk_pct`, trades a day, `cost_r`. **`compute_elce`:** two phases, a trailing funded stage and up to 24 payout cycles. Also `minimum_viable_edge` and `expected_payouts`. Does not model fee schedules, ledgers or multi-account correlation. | `tests/test_capital_challenge.py` (15), `tests/test_capital_reality.py` (15) | Yes. 0.5000 vs 0.5000 (symmetric); 0.5539 vs 0.5556 (8% / 10%); convergence to 0.6667 as risk shrinks (P350). |
| `apps/core/src/aurum_core/geometry/` (`firms.py`, `verification.py`, `survival.py`, `allocation.py`, `velocity.py`; P400/P401) | `FirmRecord`, `FeeSchedule` (monthly or one-time, activation, refund), `PayoutPolicy` (split, per-payout cap, balance-fraction cap, max payouts, winning days), `CounterpartyScore`, `PrimarySource` and `Claim` (domain-constrained provenance), `require_verified` (the gate that refuses to price unverified firms), `compare_to_disclosure`, budget `allocate`, and edge-survival ranking. | `tests/test_geometry_firms.py` (21), `tests/test_geometry_verification.py` (16) | Checked against Topstep's disclosed 16.8% (model range 0.154–0.226). |
| `scripts/research/p800/survival.py`, `firms.py` | Firm registry plus a payout-gate model: fee charged per attempt, `cost_r`, session coherence, contract quantisation, sizing rules (RATCHET, CUSHION, etc.). | none | "Validated to reproduce `aurum_core.capital` to the path". |
| `scripts/research/p819/payout.py` | P(pass evaluation) × P(reach withdrawal) on a trade path. | none | — |
| `scripts/research/p900/sim.py` (`Venue`, `Cell`, `Plan`, `attempt`, `campaign`, `single`) | **Trades:** replays 2,556 measured ES 30-minute ORB sessions with measured R, stop width and **intraday adverse excursion**, sized in whole MES contracts. **Costs:** fees, restarts inside a 64-day window. **Stress inputs (P901):** missed trades and stop-exit cost. | none | — |
| `scripts/research/p905/engine.py` + `registry.py` (`Geo`) | **Trades:** synthetic Bernoulli R stream (`Stream(w, b, n, mae, gap, weight)`). **Accounts:** state machine covering evaluation phases, minimum days, consistency (delay, not breach), hard or soft daily limits, time limit, monthly renewal, activation, refund; drawdown kinds static, EOD-trail, EOD-lock, intraday, intraday-lock; breach checked on adverse excursion. **Funded stage:** first-claim and cycle days, winning-day thresholds, profit gate, retained buffer, per-claim cap and fraction, minimum withdrawal, split. **Portfolio:** Gaussian-copula correlation within an account (`rho_s`) and across stacked accounts (`rho_a`); rebuy on breach within the fee budget; reinvestment; 12-month ECAV ledger (`program`, `run`, `summarise`). | none at the time (P910: "none existed for P905–P909") | 0.399 vs closed form 0.400 (N = 4,000); drifted walk 0.822 vs 0.814. Found an off-by-one float defect. |
| **`scripts/research/p906/engine.py` + `registry.py` (`Geo2`)** | P905 plus: `cycle_min`, `max_payouts`, `cons_perpetual` (FN Direct), `cons_positive` (FTMO 1-Step best day), and `Policy.deny_p` (claim denial), `ban_after` (firm ban after N breaches), `delay` (claim-to-cash days). Also `conduct.py` (judgement denial table) and `friction.py` (MES friction in R). Reused unchanged by P908, P909 and P910. | `tests/test_p910_capital_gate.py`: 15 functions, 19 cases with parametrisation, added in P910 | Gambler's ruin (`test_static_zero_edge_matches_gamblers_ruin`); FTMO trailing, 3% daily, best-day, reset-after-reward rules; byte-identical re-run of the P909 rows. |
| `scripts/research/p910/` (`audit.py`, `costs.py`, `risk.py`, `gate.py`, `snapshot.py`) | FTMO cost ledger (swap markup, commission in R, break-even spreads); risk-level audit with a shared-edge "mix" across rebuys; the seven-condition gate. | in `test_p910_capital_gate.py` | — |
| `scripts/research/p911/` (`rules.py`, `sim.py`, `tape.py`, `stats.py`, `decide.py`, …) and `p912/` (`ledger.py`, `repair.py`, `tail.py`, `breakeven.py`, `costs.py`) | Minute-bar strategy simulator (stop-first, gap-through fills, one spread per round trip); cost conversions; demo execution ledger with a frozen decision rule. | `tests/test_p911_intraday.py` (17), `tests/test_p912_opening_drift.py` (13) | Planted effect and placebo (P904 `selftest.py`: t 23.5, destroyed to −0.22). |
| `aurum_core.execution` (P402–P404) | Order state machine (9 states), idempotency, reconciliation, OANDA adapter. | `test_execution_engine.py` (42), `test_execution_oanda.py` (17) | n/a |

**Most complete engine: `apps/core/scripts/research/p906/engine.py`.** It is the only one that models the evaluation and funded stages together with:
- all drawdown kinds, including locks;
- every payout gate (cycle minimum, buffer, caps, maximum payouts, perpetual and positive-day consistency);
- fees, activation, refunds and rebuys;
- the fee-budget ledger;
- correlation across accounts;
- denial, bans and payout delay.

Key signatures:
- `Stream(w, b, n=1, mae=0.6, gap=0.0, weight=1.0)`
- `stream_for(w, e, **kw)`
- `Gen(streams, rho_s=0.0, rho_a=1.0)`
- `Policy(k_eval=8.0, k_funded=8.0, budget=1000.0, reinvest=False, cushion=0.0, restart=True, stop_after_first=False, deny_p=0.0, ban_after=None, delay=0)`
- `program(slots, gen, pol, H, rng, H90=63)`
- `run(slots, gen, pol, H=252, N=2000, seed=1)`
- `summarise(paths, H90=63)`

Accounts are `Geo` / `Geo2` dataclasses from `p905/registry.py` and `p906/registry.py`.

**Its stated simplifications** (from the engine docstring):
- i.i.d. synthetic trades;
- intraday trailing updates on closed equity;
- continuous contracts;
- after a claim on an unlocked trailing account, the trail restarts (ASSUMED);
- no scaling plans.

The only engine that uses real trade paths is `p900/sim.py`. The only packaged and versioned engine is `aurum_core.capital`.

---

## 3. Strategy evidence

| Family / milestone | Instrument, data, period | Measured result | Costs | Out-of-sample | Verdict (quoted) |
|---|---|---|---|---|---|
| Pre-P350 census (M102–M109) | Daily OHLC and others | 333 DEAD, 0 VALIDATED / ACTIVE / INFORMATIVE | — | — | "Aurum possesses no evidence-backed edge." (P350) |
| P500 TSMOM | 13 symbols, 2,000 rotations | p = 0.2309; MDE 7.9%/yr against an observed 2.0%/yr | — | — | "NOT SUPPORTED" (underpowered) |
| P700 inventory | 322 hypotheses | 1 survives its family correction: 08:30 ET release volatility, 2.0–4.1× higher, with signed excess −0.05 to +0.82 bps | — | — | "trade nothing that this repository has discovered" |
| P800 census | 12 literature families | 2 WEAK survivors (market intraday momentum, Friday) | Effects cut to 42% of published | — | "There is no validated signal behind it" |
| **5-minute ORB, Zarattini & Aziz (P802–P804)** | QQQ 2016–2023, LSE vault 5-minute, 2,391,926 candles 2008–2026 | +0.1392 R vs the paper's +0.13 R; p = 0.0091 | Paper cost only. One penny of spread: +0.1020; 2.1¢: +0.0649 (p 0.1354). Pooled over 4 instruments: +0.0621 → −0.0941 R realistic. | 2008–15: +0.0756 (paper cost) / −0.1326 (realistic) | "REPLICATED"; "Decision: A — deploy the ORB unchanged" |
| P805–P809 mechanism | Same | Wide-stop choice worth +0.1177 R; wide side beats narrow by +0.1975 R (p = 0.00125); opening drift **+5.3 bps**, 12 of 17 horizons Bonferroni-significant | — | P809 residual t = 0.43 | "the opening move persists" |
| P810 durability | 15 instruments | τ = 0.0078; P(next year positive) 97.9%; 14 of 15 instruments positive | Breakeven 1.74 bp (QQQ), 1.02 bp pooled | Post-publication +0.0173 (t 0.89) vs +0.0993 before | "statistically stable and economically fragile … smaller than the cost of trading it" |
| P811–P813 maps and filters | 468 / 328 cells; 58,459 trades | **Gap filter:** +0.157 R (t 7.96). **Gap + stop filter:** +0.2044 R (t +9.68), 14 of 14 walk-forward years. | 2.1¢ round trip | Selected trades −0.0167 R | "takes the strategy from clearly losing to exactly breakeven" |
| P814 exits | 49 exits | Best exit lifts breakeven from 0.55¢ to 0.75¢ against 2.1¢ realistic | Measured | — | "Recommendation: D — Reject" |
| P815 (30-minute ORB, 2R, 11:00 cut-off) | 58,363 trades | State effects survive the family-wise correction and holdout | — | — | Filters "raise expectancy and lower payout probability" |
| P816 | ETFs not tradeable at any firm; re-measured on CME/CFD | Gross +0.0981, t +9.48 | Assumed ~0.9 bp | Later shown contaminated (P819 leak) | "CONDITIONAL GO" |
| **P817** | 28 instruments (CME, CFD, FX) | 4 of 7 findings replicate | — | Ranking does not persist (Spearman +0.073) | "**The edge is a market-open effect**"; "FX … has **no edge at all**" ("No Open, No Edge") |
| P818 | 28 instruments, 67,814 trades, 2016–2026 | Only the 09:30 anchor of 8 is positive; pooled +0.0061 R, t = 1.37; best of 6,510 cells t = 2.61 | Net-negative on every axis | — | "the mechanism is the auction at the open; the strategy is not tradeable" |
| P819 | Auction variables | Direction IC +0.023 | — | — | "verdict C — the auction knows magnitude, not direction" |
| P820–P824 | 1-second lab, 6 instruments | **P820:** +0.011 R, t 1.43. **P822:** +0.00090 R, t +0.09. **P823:** double holdout +0.01423 (t below 2). **P824:** floor t +1.73. | Measured cost 0.00511 R (P823) | — | P824: "Decision: C — COST GAP PARTIALLY REMOVABLE" |
| P826 | 16 non-FX instruments, no FOMC days | +0.01804 R, t +2.56 (11,885 trades) | Assumed 0.3312 bp (later shown) | Double holdout | "first result in the programme to clear t = 2 out of sample" |
| P827–P829 | 317 cross-market features; 1,936 rules | 0 Bonferroni hits; incumbent at the 100th percentile of coin flips; survival AUC 0.6858, "worth exactly nothing" | — | — | "information source discovery — the opening range wins" |
| **P830** | 15 ETFs 2008–2026, 63,274 trades | +0.00576 R, t +1.06. Pooled +0.00780 ± 0.00492. MDE +0.01763 R. | Dies at **0.406 extra bp**; gone if the average spread is above ~0.74 bp | Pre-2016: −0.00121 R | "**Verdict: B** — a possible edge, insufficient data"; commit "the question is **three quarters of a basis point**" |
| **P831** | 1-second spreads for 31 instruments | Gross +0.02298 R (t +3.19); most likely −0.00885 R (t −1.23); 31-instrument −0.01576 R (t −2.90) | Entry slippage 0.8652 bp | — | "**Verdict D** … The strategy does not survive realistic execution" |
| **P832** | Same | +0.00442 R (t +0.61) with a resting stop; pessimistic −0.01756 | Corrected a double count | — | "**Verdict C** … Signal is too small for realistic execution"; commit "**the edge is still too small**" |
| P833 | Afternoon 1-second stops | +0.00946 R (t +1.31) | Stop exit 0.3107 bp = 0.00476 R | — | "**Verdict B.** Realistic stop execution has negligible impact" |
| **P834** | Pre-registered 52 instruments × ranges, 574,523 trades | Evidence-grade **+0.00140 R, day-clustered t +0.36** (365,987 trades). 1- and 5-minute ranges (+0.036 / +0.021 net) were a bar-resolution look-ahead. | Measured | — | "**Nowhere this study can defend. Verdict A.**" |
| **Forced flow (P903/P904)** | ETFs 2008–2026 5-minute; ES/NQ 2016+; close window 15:30–16:00 | **A1:** ETFs t +2.16 (pooled), but gone after 2016 (2021–26 −0.17 bp); ES +0.04 bp, NQ +0.11 bp; GLD/TLT negative controls fail. **H1** (month-end balanced fund, SPY−TLT): t +3.95. | ES 0.409 bp, NQ 0.266 bp | Holdout fails / unreadable | "**All seven registered mechanisms FAIL**"; A1 "Terminate"; H1 "Continue research. Do not escalate to strategy design." |
| P902 universe | 48 families from Kakushadze & Serur | No backtest | — | — | "Even the best direction becomes a payout engine with probability around 0.08" |
| **Trend following (P907/P908)** | No backtest; literature model | FTMO net Sharpe median 0.05 ⇒ **+0.003 R** (80% interval −0.005 to +0.011); P(+0.02 R) 0.085 | Swap markups assumed 1–3%/yr; the kill line is ~0.07–0.1%/yr | — | P907: "**Fund diversified trend following**". P908: "**Trend does not deserve replication funding yet**". P910: swaps 2.71%/yr ⇒ "terminate trend and all multi-week FTMO families" |
| **Opening drift H1 (P911)** | HistData M1 bid, US500 / US100 (GER40 transfer); 2015–19 / 2020–22 / holdout 2023–26 | Base **+0.025 R** (t 1.09); holdout +0.052 R (t 1.52); gross +0.050 (t 2.17); excluding the top 1%: −0.022 R; 2018 = 80% | Base 1.0 bp + 0.5 bp stop slippage (ASSUMED); conservative 1.9 / 2.6 bp (Dukascopy) ⇒ −0.000 R | Fails Holm (0.47 / 0.93); GER40 t 0.45 | "**INCONCLUSIVE**"; "There is no validated edge." |
| P911 H2 / H3 | Same | H2 extreme reversion: **−0.103 R**, t −2.59 (moves continue). H3 prior-extreme rejection: −0.035 R. | — | Negative in every period | "**REJECTED**" |
| **P912 repair of H1** | Drops 692 forward-filled sessions | +0.046 R (t 1.78); gross +0.070; conservative +0.021; holdout +0.060 (t 1.71); 2018 = 55% | BE = **3.29 bp** round trip | Holm 0.11 / 0.72 | "**Final disposition: INCONCLUSIVE**"; ~3,800 dates (~15 yrs) needed at +0.046 R |

**Effects judged statistically real before costs:**
- P804: ORB replication +0.1392 R at p 0.0091.
- P807: wide side +0.1975 R at p 0.00125.
- P808: opening drift +5.3 bps.
- P812 / P813: gap filters at t 7.96 and t 9.68.
- P817: "ORB is a market-open effect".
- P818: "The mechanism is the opening auction".
- P819: auction predicts magnitude, not direction.
- P831: gross +0.02298 R at t +3.19.
- P904: ETF close-window effect, t +2.16.
- P911: H1 gross t 2.17; H2 continuation at t −2.59.

**In every case, costs, controls or multiplicity removed the result.** The binding size was about 0.0078 R, "three quarters of a basis point" of spread.

---

## 4. Cost and execution measurements

| Item | Value | Status | Source |
|---|---|---|---|
| **Effective spread, 1-second Roll estimator, 10:00–11:00** | ES.F 0.330 bp; NQ.F 0.334; GC.F 0.494; SI.F 1.318; SPX500/USD 0.232; NAS100/USD 0.297; US30/USD 0.199; US2000/USD 0.299; XAU/USD 0.269; XAG/USD 0.522; WTICO 0.779; BCO 0.714; NATGAS 3.534; SPY 0.182; QQQ 0.382; IWM 0.334; DIA 0.322; SOXL 3.741; TQQQ 1.135; and more in the table | MEASURED | `p831/00-economic.md` |
| Panel's assumed spread before P831 | 0.33121 bp for 28 of 28 instruments (SI.F actually 1.1962) | Assumption exposed | P831 |
| Entry slippage | 0.8652 bp (P831). Decomposed: 0.2938 bp was already the half-spread (double count) and 0.5940 bp is the extra cost of chasing. | MEASURED / corrected | P831, P832 |
| Stop slippage | 0.6388 bp (P831, partial). Afternoon stop exit 0.3107 bp per trade = 0.00476 R; 62.5% of stops traded through at a 0.0000 bp gap; 37.5% gapped, mean 1.1575 bp. | MEASURED | P831, P833 |
| P822 vs P823 costs | Spread 0.01513 → 0.00495 R; stop gap 0.01013 → 0.00015 R; entry slippage +0.00407 R; total 0.00511 R = 20.2% of assumed | MEASURED | `p823/00-execution.md` |
| P820 friction at a wide stop | 0.019–0.033 R, against an assumed 0.046 | MEASURED (trade prints) | P820 |
| ETF per-share cost (P804/P813/P814) | Realistic 2.1¢ round trip (1¢ spread + 1¢ stop slippage); QQQ breakeven 3.85¢ (paper window), 1.78¢ (full history) | ASSUMED / derived | P804, P814 |
| Close-window (15:30–16:00) round trip, spread + commission | ES 0.409 bp; NQ 0.266; SPY 0.148; QQQ 0.173; IWM 0.226; DIA 0.219; US500 CFD 0.262; NAS100 CFD 0.129 | MEASURED (1-second tape) | `p904/00-forced-flow-validation.md` |
| MES micro commission | $1.00 round turn = 0.0054 R at the median stop (P900); 0.00635 R (P901) | **ASSUMED** | P900, P901 |
| MES commission (Topstep) | **$1.22 per round turn** (official fee table); range $1.00–1.60 | Published | P906 |
| P901 ORB friction mean | 0.01418 R (spread + stop exit) + 0.00635 R (commission) = **0.02052 R** | Measured + assumed | P901 |
| **P906 MES friction in R** (win rate 0.5), by stop width | Best / base / worst at a 4-point stop: 0.073 / 0.184 / 0.444. At 8 pts: 0.037 / 0.092 / 0.222. At **12 pts: 0.024 / 0.061 / 0.148**. At 20 pts: 0.015 / 0.037 / 0.089. At 40 pts: 0.007 / 0.018 / 0.045. | Derived from P833 + $1.22 | `p906/...` §4 |
| P800 MES cost | cost_r 0.0250 at a 20-point stop | Derived | P800 |
| **FTMO commissions** (official JSON, 2026-10-09) | FX $5.00 per lot round turn (0.005–0.012 R at 1 ATR); XAU $11.60 / XAG $8.33 (0.0013 R); index CFDs **$0** (0.000 R); BTC $106.35, ETH $32.20 (0.04–0.05 R) | PUBLISHED | `p910/04-cost-analysis.md`, `02-instrument-cost-ledger.csv` |
| **FTMO swap markups** (%/yr) | EUR/USD 1.34; GBP/USD 1.48; USD/JPY 1.72; AUD/USD 2.41; USD/CAD 1.41; USD/CHF 2.55; NZD/USD 1.42; EUR/JPY 1.06 (lowest); EUR/GBP 1.38; GBP/JPY 1.60; XAU 2.93; XAG 4.31; US500 3.97; US100 4.00; US30 3.94; US2000 3.95; GER40 3.34; EU50 3.33; UK100 3.94; JP225 3.36; AUS200 4.35; USOIL 35.18 and UKOIL 37.79 (low confidence); BTC and ETH 30.00. 1/vol-weighted, 23 non-crypto instruments: **2.71%**. | PUBLISHED (whether these are actually charged is UNOBSERVED) | P910 |
| FTMO spread and slippage | **UNOBSERVED.** The free trial was not reachable. | — | P910, P911, P912 |
| Dukascopy quoted spreads, 2015–16 (medians at open +5 / +90 / +150 / close −5) | US500 1.86 / 1.85 / 1.97 / 1.84 bp; US100 2.64 / 2.61 / 2.59 / 2.56; GER40 0.92 / 0.92 / 0.92 / 0.93 | Measured on another dealer's feed | `p911/06-cost-and-execution-audit.md` |
| H1 cost conversion | 1 bp of price ≈ 0.0167–0.0185 R; US500 example: 1.0 bp = 0.78 pts = 0.0173 R at a 45-point stop | Derived | `p912/02-cost-metric-audit.md` |
| H1 break-even | P911 "≈ 2.4×" base (a multiple, not bp). P912: **BE = 3.29 bp** round trip. H1 is gone at about 10 bp of extra stop slippage. | Derived | P911, P912 |
| P912 demo ledger | `03-demo-execution-ledger.csv` holds a header only: **0 sessions recorded** | — | P912 |
| P908 assumed CFD spreads | US500 0.55, EURUSD 0.88 pips; assumed class markups FX 0.4–2.0%, indices 1.5–3.5%, crypto 5–30% | ASSUMED | P908 |

---

## 5. Capital-acquisition conclusions

| Milestone | Headline conclusion (quoted where possible) |
|---|---|
| **P350** (2026-09-20) | "A funded-account programme is **positive expected value at zero edge**." ELCE +$3,012 at 0.00 R, pass rate 0.2710; "**Minimum Viable Edge = −0.0271 R per trade**". "THE PRIMARY BOTTLENECK IS COST-PER-TRADE-IN-UNITS-OF-RISK, AND BEHAVIOURAL ADHERENCE TO A FIXED RISK FRACTION." Edge inventory: zero validated. |
| P351 | Base case +$1,226; bear case −$22,927. "**The consistency rule dominates everything**" (−$7,247 at a 20% cap). Counterparty risk is "the least important of the three haircuts". Daily limit "inert" at small size. "Take the first eligible payout, always." |
| **P400** | "P350's model was a description of FTMO": FTMO MVE −0.0287 R, **Topstep +0.0474 R**, Apex −0.0013 R. "**Position-sizing advice inverts**" under a trailing drawdown. The best-evidenced edges need multi-day holds that futures firms forbid. Ranking: FTMO +$3,775, Apex +$41, Topstep −$275. |
| P401 | Corrected Topstep (EOD trail, lock) → pass 0.2261, ELCE +$150. The disclosed 16.8% "sits inside the zero-edge range". "**Not one firm can be priced from verified inputs alone.**" |
| P402–P404 | No outbound venue client. OANDA adapter built; only a 401 handshake. |
| P500 / P600 | Statistical power is the bottleneck. P600: "Aurum cannot tell absence from blindness". |
| P605 | (LLM routing) "Routing saves 14.4–28.1% of total spend"; not capital-related. |
| **P700** | "**Amir should trade nothing that this repository has discovered.**" "DECISION: OPTION A — DEPLOY NOW": FTMO 100K 2-Step, **1.0%** risk, 3 trades a day, 5% payout target; P(first payout in 90 days) 0.1524 per attempt, 0.2816 over two attempts. Abort if `cost_r ≥ 0.027`. First action: free trial. Withdrew P600's "$0 fee" claim. |
| **P800** | MES, once a day, opening-range direction; **FundedNext Rapid Pro 50K**; P(payout in 90 days) **0.2383** at zero edge (started at 0.9599 before three corrections). "What is being deployed is a **risk process**, not an edge." RATCHET sizing, 20-point stop, 1 trade a day. |
| P801–P804 | P801: regime filter needs 24 years. P802: "VALIDATE FIRST". P804: "Decision: A — deploy the ORB unchanged" (later reversed). |
| **P900** | "**No ORB configuration in P800–P834 has a validated edge.**" "What is optimised here is a risk process on a zero-edge trade." Playbook: MES 30-minute ORB, **2.0% risk**, FundedNext Rapid Pro 50K. P(first payout in 90 days) **0.64** with no consistency cap, 0.37 at a 50% cap, 0.31 at 40%. "The payout is … profit from a coin flip at favourable barrier geometry." Weekly and monthly stops "do nothing". |
| **P901** | "constrained by challenge rules and risk management, not by edge quality". Swings: risk 0.62; restart budget 0.50; consistency 0.34; edge (full range) 0.19, and A→C only 0.025. "**Most of the first-payout probability is bought, not earned.**" |
| P902 | Next: LETF / dealer-gamma end-of-day momentum. "Edge buys repeat payouts, not the first one." |
| P903 / P904 | All seven forced-flow mechanisms FAIL. |
| **P905** | "**Sizing decides acquisition outcomes. The edge does not, and neither does the firm.**" FN Rapid ECAV $641 → $2,319; P90 0.08 → 0.53. Evaluation risk at k = 3–4 (one third to one quarter of the drawdown per trade); funded k = 8–12. "At zero edge, ECAV is positive at every ranked account." Breakeven about −0.035 R. |
| **P906** | "**P905 breaks in five places.**" (1) FN Rapid discontinued 10 Jul 2026. (2) The optimal policy is a named prohibited practice ("Account Flipping/Rolling", "Account Stacking", "overleveraging"). (3) Friction is **0.061 R** at a 12-point stop: "Once conduct is priced, every futures route is ECAV-negative." (4) The sizing lever "costs $145". (5) Registry errors. P905 materially correct 0.10, partially 0.60, fundamentally wrong 0.30. "The $1,000 question": one FTMO 1-Step at **1.4%** per trade, ECAV +$255 ± 38, P(any payout) 0.145, P(losing the fee) 0.88: "a lottery ticket". |
| P907 | "Fund diversified trend following". +0.05 R "essentially out of reach". "Friction kills everything intraday." |
| P908 | "suspend trend; do not terminate it"; "**Swaps decide everything.**" |
| **P909** | "**Historically, payouts came mostly from variance, not edge.**" Source decomposition: luck 35–60%, genuine edge 10–25%. "If Aurum never finds an edge, no prop architecture is a capital engine." FTMO 1-Step +$134 a year, P 0.15. Topstep 50K pays 71% of the time but loses $318. "Instant-funded accounts dominate nothing." "The highest-probability path from £0 … is not a trading route." |
| **P910 gate** (2026-10-09) | "**NO PURCHASE / INSUFFICIENT EVIDENCE** … Programme direction: RESEARCH EDGE." |
| P911 / P912 | No validated edge. H1 INCONCLUSIVE, awaiting user cost data. "No purchase." |

### P910 gate: seven conditions, all required (`p910/07-capital-acquisition-gate.md`, `gate.json`)

| # | Condition | Status |
|---|---|---|
| 1 | Rules verified, simulator reproduced | UNKNOWN (the payout cycle after the first reward is unpublished) |
| 2 | Costs measured | NOT MET (spread, slippage, charged swap and fills unobserved) |
| 3 | Positive net expectancy validated on holdout data | NOT MET (no specified strategy; P834 +0.0014 R) |
| 4 | Drawdown distribution compatible with 3% / 10% | UNKNOWN |
| 5 | Positive EV under conservative assumptions, failed attempts included | NOT MET |
| 6 | Affordable without assuming future profits | UNKNOWN (€499 ≈ $560 ≈ £423) |
| 7 | No prohibited conduct | **MET** (1.4% constant, one ticket) |

**One of seven was met.**
- **Thresholds.** P910 also "retired" the 0.03 R threshold as unsupported, and called 0.06 R the "wrong product" for FTMO.
- **New rule.** The replacement rule: holdout net edge with lower 95% bound > 0 and point estimate ≥ +0.02 R.

### Risk sizing conclusions and recommended risk per trade

| Milestone | Recommendation |
|---|---|
| P350 / P351 | 0.5% risk, 3 trades a day. "Betting bigger lowers a zero-edge trader's odds" against a flat drawdown. There is an interior optimum under day limits. |
| P400 / P401 | Against a trailing floor, smaller is worse; the optimum is about 0.5–1% (Topstep: 0.5% at 3 a day gave 0.2261). |
| P700 | 1.0%, 3 trades a day (FTMO). |
| P800 | 0.0075 sizing with RATCHET, 20-point MES stop, 1 trade a day. |
| P900 / P901 | **2.0% of starting balance**, 1 trade a day (flat top at 2.0–2.5%). |
| P905 | Evaluation at drawdown/3–4; funded at drawdown/8–12. Later found to be prohibited conduct. |
| P906 / P909 / P910 | FTMO **1.4%** of initial balance (k = 7), "inside FTMO's stated 1–1.5% recommendation". The P909 simulation actually used 1.43% in evaluation and 1.0% funded. P910 notes FTMO's general guidance is 1%, and that FTMO denied payouts near 1% overage. |
| P910 risk audit | 0.25% "means the account never finishes" (96% still open at 12 months). Positive EV at negative edge is "the payout option, not skill". |
| P912 (H1 historical path) | 0.5–1% per trade breaches the 10% maximum loss 10–40 times. "**Only about 0.25% per trade, roughly 0.5% per day, survives the path.**" |

---

## 6. Gaps and contradictions

### Results later overturned

| Original claim | Overturned by |
|---|---|
| P350: MVE −0.027 R, zero-edge programmes are +EV | P400: true only for FTMO-shaped geometry; Topstep needs +0.0474 R |
| P350: "betting smaller" always helps | P400: inverts under a trailing drawdown |
| P351: consistency rule dominant (20–30% caps) | P400: real caps 40–55% are near inert (−$15) |
| P900 / P901: consistency is again the swing factor | P906: FN Rapid 40% is PRIMARY |
| P400: Topstep −$275 | P401: +$150, after the EOD and lock corrections |
| P600: "FTMO fee is $0" | P700 withdrew it |
| Deployment decisions | P700 (FTMO) → P800 (FundedNext) → P802 "validate first" → P804 "deploy A" → P814 "D — Reject" → P816 "CONDITIONAL GO" → P834 "Verdict A" (no edge) |
| P816's gross +0.0981 (t +9.48) and P818's survivors | P819: a session-loader leak present "since P816"; 2 of 3 P818 survivors "were the leak". P818 also lists a one-cent FX stop floor ("P817's twelve FX instruments were four") and spliced vendor series. |
| P826's first t > 2 (+0.01804 R) | Rested on an assumed 0.3312 bp spread for 28 of 28 instruments (P831). The P830→P834 chain took it to zero. |
| P831's verdict D | P832: entry slippage was double-counted |
| P822's cost model | P823: only 20.2% of the assumed cost was real |
| 1- and 5-minute ORB ranges (+0.036 / +0.021 R net) | P834: bar-resolution look-ahead |
| P905's sprint policy, top account and registry | P906: prohibited conduct; FN Rapid discontinued; FTMO € read as $ (14%); Topstep cap $5,000 → $2,000; Flex ECAV −53%; FTMO 1-Step has no refund |
| P907: trend P(+0.02 R) 0.40 | P908: 0.085. P910: measured swaps 2.71%/yr ⇒ terminate. |
| P908: swap tables "could not be read" | P910 read them from JSON |
| P908: assumed Swing on 1-Step | Not offered (P910) |
| P908's internal decision rule | P910: inconsistent (≤ 0.5% markup rule vs its own 0.067% kill line; "Flagged, not repaired") |
| P909 figures | P910 audit: +$134 is "mislabelled" (a −0.06 R stream); "$1,885 from friction removal" is "wrong as a cost claim"; the 0.03 R threshold has "no derivation"; n = 1 was chosen over n = 3 after seeing both (n = 3 gives −$524); the fee was overstated |
| P911 H1's −3.49 R tail | P912: a forward-fill artefact. 2018 carried 80% of the R. "≈ 2.4 bp" was a multiple, not bp. |
| P903 data assumption | P904: the ES/NQ tape starts in 2016, not 2008 |
| P500: tests "arithmetically incapable" | P600: only M105 was |
| P350: counterparty "plausibly the dominant real risk" | P351: least important |
| P905 roadmap: P909 = fresh H1 balanced-fund pre-registration (SPY−TLT 2002–07) | **Never done.** The P909 slot was used for the reality check instead. |

### Open questions left at P912

1. **FTMO's executable round-trip cost** for US500.cash and US100.cash at 09:35 ET. The `p912/04` protocol is frozen and the ledger is empty.
   - Terminate H1 if the lower 90% bound is > 3.29 bp.
   - Pass if the upper 90% bound is < 1.0 bp and both medians are < 1.65 bp.
   - Allow one extension to 40 sessions.
2. **FTMO rules not established:**
   - the payout cycle after the first reward;
   - whether Best Day applies on the funded account;
   - the exact checkout price and currency;
   - whether published swaps are actually charged.
3. **Real denial or review rates.** Every model uses a JUDGEMENT table.
4. **H1 needs about 3,800 dates (about 15 years)** at +0.046 R. A forward monitoring run is allowed only with a futility rule (−0.072 R after 250 dates). Exploratory leads E1, E2 and E3 are unregistered.
5. **No live fill and no CME adapter.**
   - Never built: P816 items 8–12.
   - MES micro commission and maximum position size: unverified.
   - The LSE vault key was unavailable in P911.
6. **H1 balanced-fund rebalancing (P904)** is "Continue research" but was never re-registered.
7. **Most futures firm registry fields** are AGGREGATOR, ASSUMED or PRIMARY-SNIP (Apex, MFFU, Tradeify, ETF all returned 403). Rules "have a half-life of months" (P906).
8. **Lucid and QT / Quant Tekel** were never researched on this branch.
