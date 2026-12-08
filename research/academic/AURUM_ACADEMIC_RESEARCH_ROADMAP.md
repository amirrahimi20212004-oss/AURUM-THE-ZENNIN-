# Aurum Academic Research Engine — Roadmap and Pilot (2026-11-11)

**Status: PROPOSAL, awaiting authorisation.** Nothing in the pilot has run. What this session touched:
* 18 source reachability probes;
* 5 terms and robots pages;
* about 40 Crossref metadata lookups to verify the pilot citations (`pilot_evidence/`);
* 7 hosts added to the environment allowlist with owner approval.

No paper text was downloaded. No data was bought. No paid model call was made.

## 1. Stages

| Stage | Scope | Data cost | Owner decisions |
|---|---|---|---|
| **P0 Discovery and registry** | Adapters for Crossref, arXiv, RePEc, NBER and the Fed (SSRN via Crossref DOIs only); paper registry with versions and deduplication; the 27 pilot works | $0 | Optional: OpenAlex free key; a role email for the Crossref polite pool |
| **P1 Extraction and classification** | Open-access check for each pilot paper; extraction per the spec; classification of every claim; duplicate links to Aurum's ledger | $0 data. Model cost **$0** if extraction is manual in session, or a capped `ai_gateway` batch if approved (estimate: about 27 papers × 2 drafts × ~30k input tokens ≈ 1.6M input tokens plus small outputs; priced at approval time) | Manual or model-assisted extraction, and the cap |
| **P2 Implementation** | Deterministic rules, specification tests, leakage tests, and no-edge and planted-edge synthetic tests for the claims that can be reproduced on **held** data | $0 | — |
| **P3 Development tests (R1)** | Preregistered single runs on held NQ 2017–2021. **Development evidence only:** this data is explored, and several mechanisms overlap earlier Aurum tests | $0 | Approval of the frozen preregistrations |
| **P4 Independent-validation design** | For each claim: which period and market would be genuinely unused by the paper, its mechanism family and Aurum; the data plan and quote. No protected data is used in the pilot | Quotes only | — |
| **Later (separate approval)** | R0 replications where the original data can be bought; R3 validation batches (e.g. NQ 2010–2016 1-min ≈ $9.05; cross-asset daily ≈ $0.26; VAL 2022–2023 once per frozen batch ≈ $2.56); scaling discovery to more mechanism families | Per quote | Each purchase, VAL use, holdout unlock |

## 2. Pilot papers (27 works, 11 mechanism families; DOIs verified with Crossref)

**Expected class.** This is a prior from metadata and general knowledge of each paper, **not** an extraction. P1 confirms
or overturns it from the text. The abbreviations used below are:

| Abbreviation | Expected class |
|---|---|
| **D** | Directly reproducible |
| **A** | Reproducible with documented assumptions |
| **U** | Requires unavailable data |
| **T** | Theoretical or not a trading strategy |
| **P** | Duplicate or previously tested |

"Held" means it can be tested on data Aurum already holds (NQ 2017–2021).

| # | Paper (journal version DOI) | Family | Mechanism (one line) | Expected class | Data | Prior Aurum relation |
|---|---|---|---|---|---|---|
| 1 | Gao, Han, Li & Zhou (2018) JFE, *Market intraday momentum*, 10.1016/j.jfineco.2018.05.009 | Intraday momentum | Early-session return predicts the last half hour | D/A (transfer from SPY to NQ) | Held | EX1 S2 (intraday momentum, no survivor) → same family |
| 2 | Baltussen, Da, Lammers & Martens (2021) JFE, *Hedging demand and market intraday momentum*, 10.1016/j.jfineco.2021.04.029 | Intraday momentum | Option hedging demand amplifies end-of-day moves | A for the base effect; U for the gamma mechanism (needs options positioning) | Held / unavailable | Same family |
| 3 | Elaut, Frömmel & Lampaert (2018) JFM, *Intraday momentum in FX markets*, 10.1016/j.finmar.2016.09.002 | Intraday momentum | Same effect in FX | U (FX data) or transfer to 6E futures (purchase) | Purchase | Same family |
| 4 | Moskowitz, Ooi & Pedersen (2012) JFE, *Time series momentum*, 10.1016/j.jfineco.2011.11.003 | Trend | Own past 12-month return predicts the next month | D (NQ alone); multi-asset needs data | Held (NQ) / ≈ $0.26 | — |
| 5 | Hurst, Ooi & Pedersen (2017) JPM, *A century of evidence on trend-following investing*, 10.3905/jpm.2017.44.1.015 | Trend | Long-horizon trend robustness | A; original sample unobtainable | Held (NQ) | Same family as #4 |
| 6 | Brock, Lakonishok & LeBaron (1992) JF, 10.1111/j.1540-6261.1992.tb04681.x | Technical rules | Moving-average and range-break rules on an index | D (transfer to NQ daily) | Held | — |
| 7 | Lo, Mamaysky & Wang (2000) JF, *Foundations of technical analysis*, 10.1111/0022-1082.00265 | Chart patterns | Patterns shift conditional return distributions | T/P (informativeness test, not a trading rule) | Held | Related to SDZ and ONZ (no incremental edge) |
| 8 | Lucca & Moench (2015) JF, *The pre-FOMC announcement drift*, 10.1111/jofi.12196 | Macro announcements | Equity gains in the hours before FOMC announcements | D (transfer to NQ) | Held + calendar | Related to M-R2's `event_next` feature |
| 9 | Savor & Wilson (2013) JFQA, 10.1017/s002210901300015x | Macro announcements | Higher returns on scheduled announcement days | D (transfer to NQ) | Held + calendar | Same family as #8 |
| 10 | Bernile, Hu & Tang (2016) JFE, *Can information be locked up?*, 10.1016/j.jfineco.2015.09.012 | Macro announcements | Informed order flow in lock-up windows | U/A (needs tick data around releases) | Partly held (order-book samples) | Related to MD-F1 and MD-F2 |
| 11 | Ai & Bansal (2018) Econometrica, 10.3982/ecta14607 | Macro announcements | Theory of the announcement premium | T | — | Theory for #8–9 |
| 12 | Neuhierl & Weber (2019) JME, 10.1016/j.jmoneco.2019.08.005 | Monetary policy | Policy-path expectations predict stock returns | U (fed funds futures; purchasable) | Purchase | — |
| 13 | Lou, Polk & Skouras (2019) JFE, *A tug of war*, 10.1016/j.jfineco.2019.03.011 | Overnight vs intraday | Different clienteles overnight and intraday (stock cross-section) | U (stock cross-section) | Not held | Index analogue in #15–16 |
| 14 | Hendershott, Livdan & Rösch (2020) JFE, *A tale of night and day*, 10.1016/j.jfineco.2020.06.006 | Overnight vs intraday | Beta priced overnight, not intraday (cross-section) | U | Not held | — |
| 15 | Cliff, Cooper & Gulen (2008) SSRN WP, 10.2139/ssrn.1004081 | Overnight vs intraday | Index returns concentrated in non-trading hours | D (NQ, full session); WP only | Held | — |
| 16 | Boyarchenko, Larsen & Whelan (2023) RFS, *The overnight drift*, 10.1093/rfs/hhad020 | Overnight vs intraday | Overnight equity-futures returns concentrated in specific hours | D/A (transfer to NQ) | Held | — |
| 17 | Etula, Rinne, Suominen & Vaittinen (2020) RFS, *Dash for cash*, 10.1093/rfs/hhz054 | Calendar / institutional flow | Monthly liquidity needs move prices around month-end | D (NQ daily) | Held | — |
| 18 | Lakonishok & Smidt (1988) RFS, 10.1093/rfs/1.4.403 | Calendar | Turn-of-month, holiday and weekday effects over 90 years | D (transfer) | Held | Same family as #17 |
| 19 | Ariel (1987) JFE, *A monthly effect in stock returns*, 10.1016/0304-405x(87)90066-3 | Calendar | Returns concentrated in the first half of the month | D; overlaps #17–18 | Held | Same family |
| 20 | Moreira & Muir (2017) JF, *Volatility-managed portfolios*, 10.1111/jofi.12513 | Volatility management | Scaling exposure by inverse variance raises the Sharpe ratio | D (NQ) | Held | — |
| 21 | Harvey et al. (2018) JPM, *The impact of volatility targeting*, 10.3905/jpm.2018.45.1.014 | Volatility management | Volatility targeting reduces tails, especially for equities | D (NQ) | Held | Same family as #20 |
| 22 | Corsi (2009) JFEc, HAR model, 10.1093/jjfinec/nbp001 | Volatility forecasting | Daily, weekly and monthly realised volatility forecast future volatility | T (forecast tool); testable as a forecast | Held | Input to M-R2's secondary target |
| 23 | Andersen, Bollerslev, Diebold & Labys (2003) Econometrica, 10.1111/1468-0262.00418 | Volatility forecasting | Realised volatility modelling and forecasting | T; testable as a forecast | Held | Same family as #22 |
| 24 | Bollerslev, Tauchen & Zhou (2009) RFS, 10.1093/rfs/hhp008 | Variance risk premium | Implied minus realised variance predicts returns | U (VIX not reachable; licence to confirm) | Not held | — |
| 25 | Nagel (2012) RFS, *Evaporating liquidity*, 10.1093/rfs/hhs066 | Liquidity provision | Reversal profits as compensation for liquidity, rising with VIX | U (stock cross-section) | Not held | — |
| 26 | Cont, Kukanov & Stoikov (2014) JFEc, 10.1093/jjfinec/nbt003 | Order flow | Order-flow imbalance drives short-term price changes | **P** | Held (samples) | MD-F1, MD-F2, E-ECON-0: closed, economically non-viable |
| 27 | Kaminski & Lo (2014) JFM, *When do stop-loss rules stop losses?*, 10.1016/j.finmar.2013.07.001 | Risk management | Stop-loss rules help only under momentum-like returns | D (NQ, as an overlay) | Held | Relevant to prop-firm drawdown rules |

**Methodology anchors** (used by the protocol, not tested):
* Harvey, Liu & Zhu (2016) RFS, 10.1093/rfs/hhv059;
* McLean & Pontiff (2016) JF, 10.1111/jofi.12365;
* Bailey & López de Prado (2014) JPM, 10.3905/jpm.2014.40.5.094;
* Hou, Xue & Zhang (2020) RFS, 10.1093/rfs/hhy131;
* Jensen, Kelly & Pedersen (2023) JF, 10.1111/jofi.13249.

**Expected funnel** (to be replaced by actual counts after P1):

| Stage | Expected count |
|---|---|
| Works registered | 27 |
| Testable claims | about 30–35 |
| Expected D or A | about 15 claims, many on **held** data |
| Expected U | about 7 |
| Expected T | about 4 |
| Expected P | about 2 |

## 3. P2–P3 implementation subset (proposed)

Six families, one claim each, all on held NQ data, chosen for distinct mechanisms:

| Claim | Family | Note |
|---|---|---|
| #1 Gao et al. | Intraday momentum | Development-only; overlaps EX1 |
| #16 Boyarchenko et al. | Overnight drift by hour | Full-session data held |
| #8 Lucca & Moench | Pre-FOMC drift | Calendar held |
| #17 Etula et al. | Month-end liquidity | — |
| #20 Moreira & Muir | Volatility management | — |
| #27 Kaminski & Lo | Stop-loss overlay | Prop-firm risk |

Each gets:
* a frozen preregistration;
* specification, leakage, no-edge and planted-edge tests;
* one R1 run;
* a registry entry (including negatives);
* failure investigation where it fails;
* a P4 independent-validation design.

**Independence caveat, stated in advance.** Many pilot papers' own samples overlap the years Aurum could buy (for
example, intraday-momentum studies of futures that run to about 2020). For those families NQ before 2021 may not be
clean for R3 at all. P4 checks each paper's sample from the extracted text before any validation data is proposed.
M-R2, if run, will also mark NQ 2010–2016 as used for the daily-forecast family. That affects claims #8, #9 and #17.

## 4. Acceptance criteria for the pilot

| Area | Criterion |
|---|---|
| Source compliance | No access to blocked or disallowed paths; rate limits logged; SSRN only via DOIs; no full text redistributed |
| Registry | All 27 works with every known version linked (journal, SSRN, NBER); deduplication tested on the 19 working-paper ↔ journal pairs already found during verification |
| Extraction | 100% of `STATED` fields carry a verified quote; spot audit finds **zero** invented rules; at least 90% draft agreement |
| Classification | Every claim classified with reasons; counts reported for each class |
| Implementation | Every implemented claim passes specification, leakage, no-edge (gross ≈ 0) and planted-edge tests before any run |
| Testing | Every run preregistered and frozen; one run each; negatives reported |
| Registry integration | Entries in the knowledge-base format; invisible before `learned_at`; scope and coverage stated; the Dynamic Relevance Engine can query them and gets no effect on forecasts unless separately tested |
| Honest funnel | Found → accessible → classified → reproducible → implemented → tested (R1) → independently validated (expected **0** in the pilot, since no R3 data is used) |
| Stop rule | If the extraction audit finds an invented rule, or more than 30% of fields fail quote verification, stop and redesign extraction before scaling |

## 5. Expected cost and effort of the pilot

| Item | Cost |
|---|---|
| Data | **$0** (held NQ 2017–2021; free calendars) |
| Metadata APIs | $0 |
| Model-assisted extraction | $0 if manual; otherwise a capped batch approved in advance |
| Compute | Laptop scale. Each R1 backtest takes minutes on the existing engines |
| Later validation data (separate approvals, re-quote first) | NQ 1-min 2010–2016 ≈ $9.05; cross-asset daily ≈ $0.26; VAL batch ≈ $2.56 |

## 6. Technical dependencies
* **Network** (approved today): api.crossref.org, export.arxiv.org, info.arxiv.org, ideas.repec.org, www.nber.org,
  www.ssrn.com (terms only); www.federalreserve.gov already allowed. Optional: an OpenAlex key.
* **Code:**
  * `aurum_core.research_intelligence` (implementing the `ResearchProvider` adapters);
  * `research_registry` and `hypothesis_engine` vocabulary;
  * the M-R1 store, ledger and knowledge base;
  * the `two_model`, `onz` and `mr2` engines;
  * `ai_gateway` only if model-assisted extraction is approved.
* **Governed-core persistence:** these modules expect Postgres, which this environment lacks. The pilot uses the same
  file-based, hash-chained stand-ins as M-R1, designed for later migration.

## 7. Scaling after the pilot (only if it passes)
* Add mechanism families in batches of about 10 papers.
* For each batch: costs estimated first, family-level multiplicity accounting, and validation reserved for frozen
  survivors.
* Coverage is measured as the share of *economically relevant, reproducible* claims in a family that have been tested,
  not the number of papers ingested.
