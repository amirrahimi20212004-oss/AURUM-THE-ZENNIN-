# Research Opportunity Assessment (Post-Conditional-Opportunity Audit, 2026-11-15)

**Authority.** Owner message "AURUM — POST-CONDITIONAL-OPPORTUNITY AUDIT". Audit only, $0.

**What was done.**
* No purchase, no experiment, no new outcome analysis, no protected data. No existing record was changed.
* Data availability is from Aurum's own inventory (`aurum_data/`, `crossasset_quotes.json`,
  `news_history_quotes.json`, `databento_feasibility.json`).
* Literature claims are cited from memory and marked "(to verify)" where a figure matters.

**Scope.** The NO-GO of `CONDITIONAL_OPPORTUNITY_AUDIT_2026-11.md` applies to the **tested intraday price-action and
conditioning families**. It is **not** evidence that all edges are exhausted. Five of the six directions below were
never studied by Aurum.

## 1. The research universe, by category

| Category | Mechanisms |
|---|---|
| **A. Tested and sufficiently rejected** | Intraday stop-run sweep/reclaim and breakout (Model A, N1, AV2); fades of extremes and failed auctions (Model B, BV2); 60-s aggressive order-flow imbalance (E-ECON-0); intraday momentum (S2) and VWAP reversion (S3); zone sequences (ONZ); regime selection and abstention over S1–S4 (P-CELL / P-RIDGE); conditional ORB at ≥ 9–10 pts/trade (C1, H2, S1-TAIL); next-day direction models (M-R2); pre-FOMC drift (H-FOMC-IND: published size and ≥ 15 bp net excluded); first-hour decline (AP-H15b); monthly volatility management on NQ alone (AP-H20); MMF-conditioned 10:01 QQQ 0DTE options (Stage 0) |
| **B. Tested but underpowered** | Absorption at failed auctions (E1, CI ±0.5 R); small (≤ 5 pts) conditional ORB effects; S1 winner recognisability (power 0.43); SDZ zones (n 7–10); MMF-based sizing (power ≤ 0.12) and S1 gating (0.12); single-market trend with a 36-month volatility estimate (AP-H05, 17 months); European-open hour (AP-H16a, at cost break-even) |
| **C. Blocked by missing data** | Options positioning and OI levels (A5, B-C, O1–O3; OPRA OI exists from 2013, but the owner has barred option purchases); LETF rebalancing dose-response (no AUM history); full-depth absorption at scale (only event windows of mbp-1 held); macro surprises relative to consensus (no consensus history) |
| **D. Never genuinely investigated** | Cross-market relative value; calendar spreads and term structure; VIX futures carry; institutional rebalancing flows (pension/balanced-fund month- and quarter-end); turn-of-month liquidity demand as a stand-alone hypothesis (month-end was only ever a *filter* on intraday strategies); multi-asset trend; weekly index reversal |
| **E. Positive forecasting evidence, no demonstrated trading edge** | MMF (T2/T3 independent GO); long-memory volatility forecasting (AP-H23 on DEV; replicated in the MMF secondary family) |

## 2. The six directions

### 1. Cross-market relative value and intermarket relationships

| Question | Assessment |
|---|---|
| Mechanism | **Intraday lead-lag (ES → NQ, futures → ETF):** real but arbitraged at microsecond latency; Aurum's 1-minute bars and retail execution cannot compete. **Daily NQ − β·ES relative value:** no convergence anchor (no parity between the two indices). It is a tech-factor bet whose "mean reversion" would be a factor-timing claim. **Equity–bond intermarket signals** for direction: weak. Next-day direction models (M-R2) already failed with richer inputs |
| Distinct? | Yes in instrument; partly no in substance (direction prediction from other prices is the M-R2 / AP family) |
| Data held | NQ only |
| Free data | Daily index levels (e.g. FRED series for NASDAQ-100 / S&P 500; access and history length to verify); Treasury yields (FRED, daily, revised rarely) |
| Paid data | ES/ZN/ZB daily bars about $0.02 each per period, hourly about $0.3–0.4, 1-minute about $6–8.5 (Databento quotes already in `crossasset_quotes.json`) |
| Point in time? | Yes for prices; daily FRED data is end-of-day |
| Power | Daily relative value over about 3,000 days (2010–2021): adequate for Sharpe-level claims of ≥ 0.6 annualised; poor below |
| Costs | Two legs. Fine for daily holds, prohibitive for intraday lead-lag |
| Holdouts | Can be done on 2010–2021 only |
| **Verdict** | **Abandon intraday lead-lag permanently** (structural latency disadvantage). Daily relative value: **low priority, cannot yet be evaluated**. There is no specific mechanism; it would need one before any data spend |

### 2. Futures calendar spreads, carry and term structure (equity index)

| Question | Assessment |
|---|---|
| Mechanism | **The NQ calendar spread is pinned by cost of carry** (rates − dividend yield) through index arbitrage. Its variation reflects rate and dividend expectations, and residual roll-week pressure from futures holders is small. The commodity "index roll" front-running effect (e.g. Mou 2011, to verify) has no clear equity-index analogue at exploitable size |
| Distinct? | Yes |
| Data held | **All NQ outrights, 1-minute, 2010–2016**, so the calendar spread is computable at $0 (both legs; the exchange spread instrument's bars were dropped but could be re-read from the same file) |
| Free data | Dividend futures and dividend-yield data are not free at point-in-time quality |
| Paid data | Spread-instrument quotes (mbp-1 / bbo) for executable spread prices |
| Point in time? | Yes |
| Power | High in observations, but the economic effect is bounded by arbitrage to about ticks |
| Costs | The spread trades in fractions of an index point. Any residual mispricing is likely below spread costs plus two-leg fees |
| Holdouts | Can be done on 2010–2016 |
| **Verdict** | **Abandon as an edge source** (no-arbitrage bound; no plausible premium). A $0 descriptive look at roll-week spread pressure is possible but **not recommended**: it has no economic upside |

### 3. Macro transmission and economic-surprise reactions

| Question | Assessment |
|---|---|
| Mechanism | **Post-announcement reaction:** prices absorb surprises within seconds to minutes in liquid futures (Andersen, Bollerslev, Diebold & Vega 2003; to verify), so there is no tradeable drift at 1-minute latency. Aurum's NFP/CPI placebo window (+3.7 bp) and pre-FOMC (NEGATIVE) agree. **Forecasting the surprise (nowcasting):** a genuinely different mechanism, an information advantage, but it competes with professional nowcasters |
| Distinct? | The reaction variant: no (event family already tested). Nowcasting: yes |
| Data held | Release dates and ALFRED vintages of **actual** CPI and payroll values; no consensus |
| Free data | ALFRED/FRED vintages (actuals, real-time), regional Fed surveys, weekly claims (DOL), so naive or statistical "surprise" proxies are possible. Historical **consensus** (survey medians) is generally **not free** |
| Paid data | Consensus and surprise history (Bloomberg, Refinitiv, Econoday archives); cost unknown, likely beyond Aurum's scale |
| Point in time? | ALFRED yes for actuals; consensus only via a paid vendor |
| Power | About 24 NFP+CPI events per year → about 290 over 2010–2021. Adequate for large reaction asymmetries; weak for subtle forecasting gains |
| Costs | One round trip per event (2–4 bp) is small relative to event moves, but the edge would have to come *before* the release |
| Holdouts | Fine |
| **Verdict** | **Abandon post-release reaction trading permanently** (latency). Surprise forecasting: **cannot yet be evaluated** (no consensus data); also a high-competition area |

### 4. Volatility forecasting and volatility-risk premia

| Question | Assessment |
|---|---|
| Mechanism | **MMF's forecasting skill is real (category E)**, but every economic route tried is closed: sizing is unpowered, S1 gating NO-GO, and 0DTE options NO-GO because implied volatility already tracks MMF (corr 0.83). **Untested and distinct: the VIX futures term-structure premium.** Shorting VX futures in contango harvests a documented variance/term premium (e.g. Simon & Campasano 2014; Eraker & Wu 2017; to verify) at the cost of extreme crash risk (February 2018, March 2020) |
| Distinct? | Yes: a different instrument and a risk premium, not a forecast |
| Data held | None for VX/VIX |
| Free data | **CBOE publishes historical VX futures settlement data and VIX index history** (free; daily; point in time). Access from this environment and licence terms to verify |
| Paid data | Intraday VX (Databento CFE coverage to verify) only if needed |
| Point in time? | Yes (daily settlements) |
| Power | About 3,000 days (2010–2021). The mean premium is large, but **effective independent episodes for the tail are about 5–8 volatility spikes**, so tail risk, which decides economic value, is estimated from very few events |
| Costs | VX is liquid. About one tick ($50) per side against $15–25k notional, so costs leave room |
| Holdouts | Aurum's 2022+ partition would need to be extended to VX by policy (recommended). The held 2010–2021 is usable |
| **Verdict** | **Deserves investigation only as a risk-premium question, with no competitive advantage.** It is crowded and widely known, with tail risk that can end an account, and it is not NQ (prop-firm availability doubtful). **Low priority.** The free data makes an initial look cheap |

### 5. Structural and systematic flows, including index rebalancing

| Question | Assessment |
|---|---|
| Mechanism | **Institutional rebalancing (strongest candidate).** Pension and balanced funds with fixed stock/bond targets must sell equities after equities outperform bonds (and buy after underperformance), concentrated around **month- and quarter-ends**. The flow is **forced by mandate**, its sign and size are **predictable from public returns** (stock–bond return divergence over the month), and it is large in aggregate. Recent work documents predictable price pressure from it (Harvey, Mazzoleni & Melone 2025, "The Unintended Consequences of Rebalancing"; to verify). **Index reconstitution** (Nasdaq-100 annual December reconstitution, quarterly reweights): stock-level pressure, but too few NQ-level events (1 per year). **LETF rebalancing:** blocked (category C) |
| Distinct? | **Yes.** Aurum only ever used `month_end2` and `month_start2` as *filters* on intraday price rules. A measured exogenous dose variable (the size of required rebalancing) has never been examined |
| Data held | NQ 1-minute 2010–2016 (all outrights) and 2017–2021 (c.0), so equity returns are held for 2010–2021 |
| Free data | Treasury yields (FRED daily constant-maturity series), enough to approximate bond returns; month-end calendars |
| Paid data | ZN/TY futures daily bars (about $0.02 per period) for exact bond returns; not essential |
| Point in time? | Yes: stock and bond returns up to the decision day are known; month-end dates are fixed |
| Power | About 144 month-ends (48 quarter-ends) in 2010–2021. A pure mean effect has MDE about 40 bp over a 3-day window (s.d. about 190 bp), which is weak. A dose-response (pressure ∝ divergence) uses all months and the cross-sectional variation in divergence, so it is materially better (to quantify in a design) |
| Costs | One NQ round trip per month (2–4 bp) against reported effects of tens of bp on large-divergence months (to verify), so there is room |
| Holdouts | Fully testable on 2010–2021: 2010–2016 not used for this hypothesis, and DEV 2017–2021 not used for it either. 2022+ stays protected |
| **Verdict** | **Deserves further investigation: rank 1.** Next step would be a design-only feasibility study ($0) with an independent power analysis. It needs owner approval |

### 6. Multi-day mechanisms distinct from rejected intraday price action

| Mechanism | Status and assessment |
|---|---|
| Single-market time-series momentum | AP-H04 was buy-and-hold in-sample; AP-H05 was underpowered. A single market cannot separate trend from beta. **Abandon as stand-alone NQ** |
| Multi-asset trend (Hurst, Ooi & Pedersen 2017) | A real, documented premium, but it needs a cross-asset futures panel (not held; daily bars cheap but paid). Crowded, with no Aurum advantage. **Cannot yet be evaluated; low priority** |
| Turn-of-month liquidity demand (Etula et al. 2020, to verify) | A plausible institutional cash-needs mechanism. It overlaps the rebalancing direction (same month-end window, different driver) and would be tested as a **competing explanation inside direction 5**, not separately |
| Weekly index reversal | Never tested. At index level, reversal is weak and mostly a liquidity-provision premium already competed. **Low prior; not recommended** |
| Overnight drift (AP-H15a, inconclusive) | Equal to the market drift in a bull sample; the same single-market identification problem. **Abandon as an edge** |

## 3. Ranked opportunity assessment

| Rank | Direction | Mechanism | Distinct | Data | Power | Costs | Recommendation |
|---|---|---|---|---|---|---|---|
| 1 | **Structural rebalancing flows (pension/balanced-fund month- and quarter-end)** | Strong: forced, predictable, measurable | Yes | NQ held; bond yields free | Moderate (dose-response) | Room | **Investigate further**: design-only feasibility first |
| 2 | VIX futures term-structure premium | Moderate (a premium, not an edge) | Yes | Free (CBOE, to verify) | Tail-limited | Room | Investigate only if the owner wants non-NQ risk premia; low priority |
| 3 | Macro-surprise nowcasting | Plausible but highly competitive | Yes | Consensus not available | Moderate | Room | **Cannot yet be evaluated** |
| 4 | Daily cross-market relative value; multi-asset trend | Weak (RV) / documented but crowded (trend) | Yes | Not held (cheap, paid) | Adequate | Room | **Cannot yet be evaluated**; no mechanism-level case for spend |
| 5 | LETF rebalancing dose-response | Strong | Yes | AUM not held | Low on unseen data | Room | **Blocked** |

**Abandon permanently:**
* intraday cross-market lead-lag;
* NQ calendar-spread carry;
* post-release macro reaction trading at 1-minute latency;
* single-market NQ trend and overnight drift as edges;
* every category-A family;
* the closed options structure.

## 4. Answer to the owner's question

**Aurum has not exhausted potential edges, only its intraday price-action and conditioning program.**

**Where unexplored potential lies.** In **flow-based mechanisms with measurable, exogenous drivers**. The most credible
is institutional rebalancing around month- and quarter-ends, testable with data Aurum largely already holds.

**Where Aurum's hard limits are.** Latency (any reaction or arbitrage race) and data access (options positioning,
consensus surveys, fund holdings).

**What is not recommended.** No new strategy variation, and no spending. The only recommended next step is a
**design-only feasibility study for direction 5**, if the owner wants to continue.
