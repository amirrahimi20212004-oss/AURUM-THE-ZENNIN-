# /docs/16-gold-market-behaviour.md

# Project Aurum — Gold Market Behaviour (XAU/USD Knowledge Base)

| Field | Value |
|---|---|
| Document ID | DOC-16 |
| Status | RESEARCH KNOWLEDGE BASE — not a specification, not a strategy |
| Version | 0.1.0 |
| Knowledge as-of | 2026-07-10 (staleness review required every 6 months; §12) |
| Purpose | A factual substrate from which deterministic strategies and engine designs (regime, session, blackout) may later be *derived and validated* — never assumed |

**This document contains no trading rules, no thresholds, and no implementation guidance.** Anything resembling an exploitable pattern is a hypothesis that must enter the DOC-15 pipeline (registration → validation) before any strategy spec may reference it.

## 0. Epistemic Classification (normative for this document)

Every claim carries a tier:

| Tier | Meaning | May strategies rely on it? |
|---|---|---|
| **[F]** | Mechanical/structural fact — how the market is organised; verifiable from market structure, not statistics | Yes, for *mechanics* (calendars, sessions, venue behaviour) — after confirmation against the chosen vendor/venue (B-01) |
| **[E]** | Well-documented empirical regularity — widely replicated across studies/desks/periods | No. Must be re-confirmed on Aurum's own `verified` data before informing any engine or spec |
| **[C]** | Conditional/contested tendency — documented but unstable, regime-dependent, or disputed | No. Treat as context; any use requires DOC-15 validation with regime conditioning |
| **[H]** | Hypothesis — folklore, desk lore, or plausible mechanism without robust public evidence | No. DOC-15 registration required before *testing*, let alone use |

Corollary of P-11/P-14: quantitative values in this document (spreads, volumes, price levels) are **approximate and vendor/venue-dependent**; none may be hard-coded anywhere. The claim register (§11) is the machine-referenced index.

---

## 1. What XAU/USD Is — Instrument Mechanics [F]

- XAU/USD is the price of spot gold in US dollars per troy ounce (31.1034768 g). The reference market is **London OTC unallocated gold** ("loco London"), settled T+2 through LBMA clearing; there is no central exchange and **no consolidated tape** — every price feed is an aggregation of dealer/LP quotes.
- Consequence for Aurum (important): the "true price" at any instant is vendor-specific. Two feeds legitimately disagree by more than the spread during fast markets. All Aurum analytics are defined *relative to the chosen feed* (B-01); cross-feed comparisons are a data-integrity tool, not a price truth source.
- Retail "spot XAU/USD" (broker CFD/spot) is derived from LP aggregation and typically embeds broker-specific spread/markup. Contract specifications, quote basis (bid/ask vs mid vs last) and session calendar must be confirmed per B-03/B-04.
- Related venues:
  - **COMEX gold futures (GC)**: 100 oz contract, CME Globex, ~23h/day with a daily maintenance pause 17:00–18:00 New York time; most liquid gold *exchange* venue; price discovery leadership shifts between London OTC and COMEX intraday. Futures trade at a basis to spot (carry: rates, lease, storage); occasional dislocations (e.g., the 2020 EFP blowout) [F as events].
  - **LBMA auctions**: twice daily, 10:30 and 15:00 London — reference prices used institutionally; flow concentrates around them.
  - **Shanghai Gold Exchange (SGE)**: physical venue; the SGE premium/discount to loco London is a demand indicator for Chinese physical flow.
  - **ETFs** (GLD, IAU, …): holdings changes proxy Western investment demand.
- Trading week: effectively Sunday ~23:00 London → Friday ~22:00 London (following CME/LP conventions; exact hours vendor-specific and DST-dependent). **Weekend gaps are structural**: news accrues while quoting is closed.
- The daily maintenance pause and the daily-candle boundary question (DOC-04 §5 note) are the same issue: the conventional "gold day" ends at 17:00 New York, which is 22:00 *or* 21:00 London depending on the two regions' DST divergence windows.

## 2. Participants and Flow Structure

- **Bullion banks / LPs** [F]: market-make OTC spot; their aggregated quotes are the retail feed's raw material.
- **Central banks** [F structure, figures approximate]: structural net buyers since ~2010; buying accelerated sharply after the 2022 freezing of Russian FX reserves — averaging roughly ~225 t/quarter over 2021–2025, about double the 2016–2020 pace; ~863 t reported in 2025. Reported figures understate true flow (unreported purchases inferred via Swiss refinery/OTC trade flows). Reported momentum cooled in Q1 2026 (net ~16 t reported; Türkiye sold 60 t in March) even as WGC OTC-based estimates suggested continued accumulation (~244 t) — an illustration of how noisy this data is. **[C — verify against WGC quarterly data before any research use.]**
- **Managed money / CTAs** [F]: futures positioning visible weekly in CFTC COT reports (Tuesday data, Friday publication); trend-following flow can amplify directional moves [E].
- **ETF investors** [F]: holdings data near-daily; historically correlated with price in Western-investor-driven eras [E], notably decoupled during central-bank-driven phases [C].
- **Physical demand** (jewellery, bars/coins; India and China dominant) [F]: price-sensitive and seasonal (festivals, weddings, Chinese New Year); acts more as a floor/cushion than a driver at the timescales Aurum trades [C].
- **Producers/hedgers, refiners, recyclers** [F]: slower flows; largely irrelevant at intraday horizons [C].

## 3. Macroeconomic Drivers

- **Real yields** [E→C]: the classic anchor — gold (a zero-yield asset) historically moves inversely to US real yields (10y TIPS), strongly documented ~2006–2021 [E]. **This relationship visibly weakened in the 2022–2026 era**: gold made record highs into January 2026 (~$5,595 intraday) despite elevated real yields and a firm dollar, as the marginal buyer shifted from Western macro funds to central banks [C — era-dependent; must be treated as regime-conditional, never as a constant].
- **US dollar (DXY)** [E→C]: mechanical denominator effect plus flow correlation; inverse correlation on average but unstable — safe-haven episodes can send gold and USD up together [E for instability itself].
- **Monetary policy cycle** [E]: Fed easing cycles historically supportive; the 2024–2025 global cutting cycle coincided with a ~65% 2025 rally — but attribution overlaps with central-bank demand and geopolitics [C].
- **Inflation** [C]: long-horizon store-of-value narrative; short-horizon CPI *surprises* matter mainly via the yield/Fed-expectation channel, not via inflation per se [E for the announcement effect, §7].
- **Geopolitical stress** [E]: episodic safe-haven bid; typically front-loaded, partially retraced; magnitude unpredictable [E for existence, [H] for any tradeable structure].
- **Cross-asset context planned for Aurum** (DXY, US 2y/10y — DOC-01 §3.1): correlations are regime-dependent and must be *measured continuously* (Correlation Engine) rather than assumed [normative consequence].

## 4. Session Behaviour (times in Europe/London; all DST-sensitive — see DOC-07 when written)

| Window | Character | Tier |
|---|---|---|
| Asia (~00:00–08:00) | Thinner books, SGE open ~01:30 sets physical tone; range-prone; vulnerable to outsized moves on thin liquidity (see 2021 flash crash, §5) | [E] |
| London open (~08:00) | Liquidity step-change; OTC dealing day begins; frequent directional impulses near the open | [E existence; any tradeable "open drive" is [H] — the Opening Drive strategy hypothesis, B-08] |
| LBMA AM auction (10:30) | Flow concentration around the auction window | [E] |
| US data window (13:30) | Major releases (NFP, CPI, PCE) hit; highest event volatility of the day | [F timing, E vol effect] |
| London–NY overlap (~13:00–17:00) | Deepest liquidity and volume of the 24h cycle; COMEX most active | [E] |
| LBMA PM auction (15:00) | Institutional reference; flow concentration | [E] |
| NY afternoon (17:00–22:00) | Progressive thinning; CME settlement ~18:30 London | [F/E] |
| Maintenance pause (22:00 or 21:00, per DST alignment) | Quoting gap/spread blowout on many feeds; day-boundary artifacts | [F] |

Day-of-week and intraweek effects (e.g., "Friday position squaring", "Sunday gap fills") are **[H]** — folklore until tested.

## 5. Liquidity Patterns and Failure Modes

- Liquidity is session-shaped (§4) and **event-shaped**: books thin *before* scheduled releases and refill after [E]. This is the empirical basis for blackout windows (B-10) — the doc-10/12 designs should be informed by measured spread/depth curves from Aurum's own feed, not by this document's prose [normative].
- Spreads on retail feeds: typically tight (tens of cents) in the overlap, materially wider in Asia and near the maintenance pause; can widen by an order of magnitude around major events [E; exact values are vendor-specific — measure, never assume].
- **Flash events happen in gold** [F as events]: 9 August 2021, ~04:00–05:00 Asia morning: ~4% collapse in minutes on thin liquidity, largely retraced; April 2013 two-session ~13% crash; March–April 2020 spot/futures dislocation (EFP blowout) when logistics broke the arbitrage. Design consequence: integrity spike-detection and fail-closed halts (DOC-04 §11) are not theoretical.
- Holiday thinning: US/UK holidays mute the overlap; Chinese New Year mutes Asia physical flow [F calendar, E effect].

## 6. Volatility Behaviour

- **Clustering/persistence** [E]: volatility is autocorrelated (calm begets calm, storm begets storm) — the empirical justification for a volatility-expansion regime class (B-06) and for volatility-conditional validation (DOC-15 §6 regime conditioning).
- **Intraday shape** [E]: vol tracks the session curve (§4) — low Asia, step up at London, peak in the US data window/overlap, decay into NY close.
- **Announcement vol** [E]: FOMC, NFP, CPI produce discontinuous repricing; the first minutes are dominated by spread, slippage and whipsaw rather than tradeable structure [E for the effect; any post-news strategy is [H]].
- **Weekend gaps** [F]: structural; size distribution has fat tails [E].
- Typical magnitudes shift by era: the 2025–2026 bull phase ran materially higher absolute dollar volatility than 2016–2019 — one reason all Aurum thresholds are era-relative (ATR-scaled or percentile-based), never fixed dollar amounts [normative consequence, cf. DOC-14 §15 OD-3].

## 7. Historical Eras (context, not signal) — all figures approximate, verify against project data [C]

| Era | Character |
|---|---|
| 1971–1980 | Post-Bretton-Woods float; inflationary bull to ~$850 (Jan 1980) |
| 1980–1999 | Two-decade bear/stagnation to ~$250 |
| 1999–2011 | Secular bull to ~$1,920 (Sep 2011); ETF era begins 2004 |
| 2011–2015 | Bear to ~$1,046 (Dec 2015); April 2013 crash within it |
| 2016–2019 | Base-building; real-yield correlation regime strong |
| 2020 | COVID: crash-then-record (~$2,075 Aug 2020); spot/futures dislocation |
| 2022 | Russia reserve freeze → structural central-bank accumulation begins; price resilient despite surging real yields — the old model's first visible break |
| 2024–2025 | Powerful bull: ~+65% in 2025 (low $3,000s → mid/high $4,000s), driven by central banks, rate-cut cycle, safe-haven demand |
| Jan 2026 | Intraday record ~$5,595; subsequent pullback/consolidation in H1 2026 |

Aurum's preferred research window (2018+, PD-04) therefore spans at least three distinct macro-driver regimes — which is precisely why regime-conditional validation (DOC-15 §6) is mandatory and why an edge found only in 2024–2025 conditions must be claimed as such.

**Seasonality** (September strength, Q4 festival demand, January effect): published evidence is mixed and effect sizes are small relative to macro noise — **[C/H]**; any seasonal claim requires its own DOC-15 family with multiplicity discipline (seasonality mining is a classic overfitting trap).

## 8. Structural Characteristics Relevant to Strategy Design (all [H] unless noted)

These are the *raw hypotheses* behind the four planned strategy families — recorded here as untested mechanisms, not endorsements:

- **Trend persistence at higher timeframes**: gold exhibits long directional phases (§7 eras) [E at secular scale]; whether 1h/4h persistence is exploitable after costs is [H] → Trend Pullback family (DOC-14 tests one expression of it).
- **Failed moves at reference levels**: prior-day/session highs-lows, round numbers ($50/$100 increments) attract orders; sweeps and rejections there are widely narrated [H — stop-clustering is unobservable directly; only its price signature is testable] → Failed Breakout family.
- **Session-open momentum**: the London/NY liquidity step-change (§4, [E]) may impart short-horizon directional drift [H] → Opening Drive family (definition itself unresolved, B-08).
- **Range reversion in balanced conditions**: outside trends and events, Asia-session and low-vol ranges may mean-revert [H] → Range Reversion family.
- **Regime persistence**: today's regime predicts tomorrow's better than chance [E generically for vol, H for the specific six-class scheme of B-06] — the Regime Engine's own validation question.
- Timeframe caveat: effects strong in tick data often vanish at 5m decision cadence with realistic spread (§5) — cost realism (DOC-15 §5.6) decides, not narrative.

## 9. Scheduled Event Catalogue [F — feeds B-10 blackout design]

US: FOMC decisions + minutes + press conferences; NFP (first Friday); CPI; PCE; GDP; retail sales; JOLTS; Treasury refunding. Non-US with gold relevance: PBoC monthly reserve updates (~7th); ECB/BoE decisions (via USD crosses); WGC quarterly demand reports; CFTC COT (weekly); CME margin-change announcements (episodic, unscheduled but published); LBMA/CME holiday calendars. Geopolitical events are by nature unscheduled — blackout rules can only cover the scheduled catalogue; unscheduled shocks are the domain of spread/integrity halts (DOC-03 §10).

## 10. What This Document Deliberately Does Not Contain (non-goals)

No entry/exit rules, no indicator settings, no numeric thresholds intended for use, no regime definitions (B-06), no blackout parameters (B-10), no session boundary times *as constants* (DOC-07 will define them programmatically per IANA tz), no profitability opinions about any pattern (P-14), and no implementation code.

## 11. Claim Register (machine-referenced index)

| ID | Claim (abbrev.) | Tier | Consumes/validates via |
|---|---|---|---|
| GM-01 | No consolidated tape; price is feed-relative | F | Data integrity design (DOC-04) |
| GM-02 | CME maintenance pause & day-boundary convention | F | DOC-07, daily-candle decision (DOC-04 §5) |
| GM-03 | Weekend gap structural, fat-tailed | F/E | Risk rules (DOC-09), gap handling |
| GM-04 | Session liquidity curve (Asia thin → overlap peak) | E | Measure on own feed → session service, spread thresholds |
| GM-05 | Event volatility at 13:30 releases | E | Blackout doc (B-10) parameterisation |
| GM-06 | Volatility clustering | E | Regime engine design input (B-06) |
| GM-07 | Real-yield inverse relation, era-dependent break post-2022 | C | Correlation engine; regime-conditional research only |
| GM-08 | DXY inverse correlation, unstable | C | Correlation engine |
| GM-09 | Central-bank flow as structural bid 2022– | C | Macro context panel; not a timing signal |
| GM-10 | Seasonality effects | C/H | DOC-15 family if ever pursued |
| GM-11 | HTF trend persistence exploitable at 1h/4h | H | DOC-15 family → Trend Pullback (DOC-14) |
| GM-12 | Level sweeps/failed breakouts have tradeable signature | H | DOC-15 family → Failed Breakout spec |
| GM-13 | Session-open drift (London/NY) | H | DOC-15 family → Opening Drive spec (B-08) |
| GM-14 | Balanced-range mean reversion | H | DOC-15 family → Range Reversion spec |
| GM-15 | Day-of-week effects | H | DOC-15 family (low priority) |
| GM-16 | Flash events recur in thin sessions | F (as history) | Integrity spike detection, T-FAIL scenarios |
| GM-17 | 2025 ~+65% year; Jan-2026 high ~$5,595; H1-2026 pullback | C (figures to verify) | Era labelling of research data only |

Rule: a strategy spec or engine doc citing this document must cite GM-IDs, and any [E]/[C]/[H] citation creates a validation obligation in DOC-15 before the dependent rule may be approved.

## 12. Failure Conditions and Staleness

- **Staleness**: this document decays. Scheduled review every 6 months (next: 2027-01); any era-description (§7, GM-17) older than its review date must not be cited without re-verification.
- **Misuse**: citing an [H] claim as if established, or hard-coding any figure from this document, is a process violation (P-11/P-14 spirit) and blocks the citing document's approval.
- **Contradiction by data**: when Aurum's own measured data contradicts an [E] claim here (e.g., session liquidity curve differs on the chosen feed), *the measured data wins* and this document gets amended — never the reverse.

## 13. Acceptance Criteria for This Document

- [ ] AC-16-1: Every claim carries a tier; no untiered assertions survive review.
- [ ] AC-16-2: Every [H] claim relevant to the four planned strategies appears in the claim register with a DOC-15 family pointer.
- [ ] AC-16-3: No numeric value in this document is referenced by any spec as a constant (reviewer grep of citing docs).
- [ ] AC-16-4: Session/calendar facts (§1, §4, §9) are cross-checked against the chosen vendor's actual calendar during B-01 evaluation and corrected if divergent.
- [ ] AC-16-5: Staleness review scheduled and owned.

## 14. Traceability

| Section | Feeds | Blockers |
|---|---|---|
| §1 mechanics | Vendor evaluation, data integrity, candle boundary decision | B-01, B-03 |
| §4–§5 sessions/liquidity | Session service (DOC-07), spread thresholds, blackout design | B-08, B-10 |
| §6 volatility | Regime definitions | B-06 |
| §8 hypotheses | DOC-15 families → strategy specs | B-07 |
| §9 events | Blackout rules | B-10 |

## 15. Sources (era-specific claims, §2/§3/§7 GM-17)

Recent-era figures (2025 performance, Jan-2026 high, central-bank flow estimates) were cross-checked 2026-07-10 against public research: [World Gold Council — Gold Outlook 2026](https://www.gold.org/goldhub/research/gold-outlook-2026), [State Street — Gold 2026 Outlook](https://www.ssga.com/us/en/intermediary/insights/gold-2026-outlook-can-the-structural-bull-cycle-continue-to-5000), [J.P. Morgan Global Research — Gold Price Predictions](https://www.jpmorgan.com/insights/global-research/commodities/gold-prices), [Forex.com — Gold 2026 Outlook](https://www.forex.com/en-us/news-and-analysis/gold-2026-outlook-fundamental-xau-usd-analysis/). Structural/mechanical content ([F] tiers) reflects standard market documentation (LBMA, CME contract specs) and must be re-verified against primary sources during vendor evaluation (AC-16-4). Bank price forecasts appearing in these sources are **deliberately excluded** from this knowledge base (P-14).

---
*End of DOC-16.*
