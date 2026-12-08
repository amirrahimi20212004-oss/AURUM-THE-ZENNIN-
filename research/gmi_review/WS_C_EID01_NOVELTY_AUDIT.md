# Workstream C: EID-01 — External Information Discovery (Ten-Hypothesis Novelty Audit)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Status | **RESEARCH PLANNING ONLY.** No data accessed, downloaded or purchased; no experiment run |
| Search log | `research/gmi_review/LITERATURE_SEARCH_LOG.md` (queries EC-1 … EC-20) |
| Registry check | `research/two_model/EXPERIMENT_REGISTRY.csv` (118 rows) and `research/mbil/FINDINGS_MAP.csv`, regex over all fields for funding / basis / SOFR / repo / swap line / Fedwire / settlement / grid / GNSS / GPS / satellite / shipping / Baltic / AIS / PortWatch / freight. **No overlapping row.** The only regex hits were substring false positives (for example "principle" matching "cip") |

## 0. Method and limits (read first)

**Search scope:**
* 22 general web searches (`WebSearch`, standard mode, 2026-11-20), targeting:
  * academic journals and working papers (NBER, SSRN-indexed, central-bank series, arXiv);
  * commercial data products;
  * patents.
* Patents were searched only through general web search. **No dedicated patent-database query (Google Patents /
  USPTO full text) was possible with the available tools.**

**Evidence quality:**
* Most academic findings below come from **abstracts, repository pages and secondary summaries**. Full texts were not
  read.
* Each claim must be checked against the paper before it supports a preregistration.

**Classification rule:**

| Class | Meaning |
|---|---|
| **Established** | Peer-reviewed or central-bank evidence directly on the mechanism or its predictive use |
| **Adjacent** | The mechanism is documented, but its predictive use for futures or FX was not found |
| **Underexplored** | Only fragmentary or working-paper evidence was found |
| **No relevant public research identified after documented searching** | Nothing found in this search scope |

**None of these classes means "never tested".**

**Two structural constraints dominate feasibility:**
1. **Protected period.** All 2022+ data is protected for every instrument. Several sources start in 2018–2022 or are
   event-rich only after 2021, so their historical tests are confined to small pre-2022 samples, or are
   **forward-only**:

   | Source | Starts | Notable events |
   |---|---|---|
   | SOFR | 2018-04 | — |
   | GPSJam | 2022-02 | — |
   | IMF PortWatch | ≈ 2019 | Red Sea 2023–24; Hormuz 2026 |

2. **Explored outcomes.** NQ outcomes 2010–2021 have been explored (DEV exhausted; 2010–16 partly used). **Any
   historical EID test on NQ / ES is EXPLORATORY.** FX futures outcomes (6E, 6B, 6J) have not been studied by Aurum
   [verified: no registry row], but are **not held**.

---

## 1. Per-hypothesis audit

### H1 — Cross-currency funding stress

| Item | Finding |
|---|---|
| Literature | **Established.**<br>• Du, Tepper & Verdelhan, "Deviations from Covered Interest Rate Parity", *J. Finance* 73(3) 2018: persistent CIP deviations, quarter-end spikes since 2008, bank balance-sheet costs.<br>• NY Fed Staff Report 361: USD funding liquidity forecasts exchange rates via risk premia.<br>• Basis-sorted currency excess returns (working paper, Wang; via search).<br>• "Dollar Funding Stress" (Essex repository, 2026): basis as funding-stress measure and FX factor structure |
| Novelty for Aurum targets | Basis → **equity-index futures** returns: not found (Adjacent). Basis → FX returns: established at daily / monthly frequency |
| Variables | 3-month (and 1-week) EUR/USD, USD/JPY, GBP/USD CIP basis = forward-implied USD rate − USD OIS / SOFR |
| Mechanism | Intermediary balance-sheet constraints raise the cost of synthetic USD, so foreign investors' hedging costs and risk appetite change, moving FX risk premia and possibly global equity risk appetite |
| Data | FX forwards and OIS: **paid** (Bloomberg / Refinitiv). Free proxy: CME FX futures (implied forward) vs Fed H.10 daily noon spot plus SOFR / €STR (€STR 2019+), giving a crude PROXY basis. FX futures bars **not held** |
| Timestamps | Vendor timestamps for paid data. H.10 published with a lag (weekly release of daily rates) [UNVERIFIED]; a proxy built from it is not real-time unless spot comes from futures |
| Targets / horizons | 6E, 6J, 6B futures (EUR/USD, USD/JPY, GBP/USD); NQ / ES overnight; 1–5 days |
| Falsifiable experiment | **EID1-E1:** an as-of z-scored daily change in the basis predicts next-day FX futures returns (sign and size). Out-of-sample expanding-window regression vs a carry + momentum + VIX baseline. Diebold–Mariano on squared-error or log-score gain. Primary per currency pair (3, Holm) |
| Incremental value | Must beat rate differentials (carry) and VIX. **Low a priori** for intraday NQ |

### H2 — Unexpected changes in FX swap pricing

| Item | Finding |
|---|---|
| Literature | **Adjacent.**<br>• Quarter- and year-end FX swap dislocations from regulatory window-dressing: Kloks, Mattille & Ranaldo (conference draft 2024; ECB money-markets conference).<br>• Ranaldo (ECB paper): inelastic FX swap demand.<br>• Norges Bank WP 2020/16: high-frequency forward-rate adjustment at quarter-ends and announcements.<br>• CME education pieces on the year-end turn (exchange material; a commercial interest is noted).<br>• Futures-return predictability from *unexpected* swap repricing was not found |
| Variables | FX swap points or implied USD rate by tenor; CME FX futures calendar-spread implied rates; "unexpected" = residual vs the predictable calendar turn (as-of seasonal model) |
| Mechanism | Balance-sheet constraint shocks → synthetic USD cost → hedged-flow rebalancing → spot FX pressure |
| Data | FX swap points: paid. CME FX futures (calendar spreads, FX Link): via a paid vendor [availability UNVERIFIED] |
| Timestamps | Exchange timestamps if CME data is used |
| Targets / horizons | 6E, 6J; 1 day to 1 week around quarter-ends |
| Experiment | **EID2-E1:** an event study over quarter-ends 2010–2021 (≈ 48 events). Abnormal implied-rate change = residual vs a frozen seasonal model. Test whether it predicts the FX futures return over the next 5 days. A permutation test across non-quarter-end placebo dates |
| Incremental value | Small n; predictable turns are already priced. Low–moderate |

### H3 — Secured vs unsecured overnight funding spread

| Item | Finding |
|---|---|
| Literature | **Underexplored (as a predictor).**<br>• SOFR − EFFR documented as a stress gauge (CME SOFR-volatility article; arXiv 2101.04308 models the spread's components).<br>• No study found testing SOFR − EFFR (or SOFR − OBFR, tri-party − GCF) as a predictor of equity futures or FX returns or volatility |
| Variables | SOFR − EFFR, SOFR − OBFR, SOFR 99th-percentile spread (published by the NY Fed), as-of standardised |
| Mechanism | Collateral or reserve scarcity (tax dates, Treasury settlements, quarter-ends) tightens dealer balance sheets, raising financing costs for leveraged positions, then deleveraging pressure |
| Data | **Free:** NY Fed reference rates (SOFR from 2018-04; EFFR / OBFR), FRED / ALFRED. **Network allowance needed** (the host is not on the current allowlist [UNVERIFIED]) |
| Timestamps | **Reliable.** Secured rates are published about 08:00 ET and unsecured about 09:00 ET for the prior business day (NY Fed reference-rate page). Revisions are rare and flagged (EFFR / OBFR only if > 1 bp). A publication-time event is defined |
| Targets / horizons | NQ / ES / ZN realised volatility and returns over the publication day; 6E / 6J |
| Experiment | **EID3-E1:** spike = spread above the as-of rolling 95th percentile. Compare publication-day 08:00–16:00 NQ realised volatility and return against non-spike days, matched on day-of-week, month-end and tax dates (known confounders). Permutation test |
| Sample | 2018-04 … 2021-12 ≈ 930 days; few genuine stress episodes (2019-09, 2020-03). **Low power; mostly forward** |
| Incremental value | Must beat calendar dummies (tax and settlement dates), which explain much of the variation (CME article). Low–moderate |

### H4 — Settlement delays and payment-system disruptions

| Item | Finding |
|---|---|
| Literature | **Underexplored (price effects).**<br>• Kotidis & Schreft (Cleveland Fed / ECB conference): a cyberattack on a service provider cut payments by 16.4% at affected banks; second-round effects contained.<br>• FEDS 2007-49: computer outages shift fed funds transiently.<br>• NY Fed Economic Policy Review on Treasury fails (post-9/11, post-Lehman).<br>• FICC fails data since 2010.<br>• No event study of asset prices around Fedwire outages was found |
| Variables | Outage events (Fedwire, CHAPS, TARGET2, CLS) with start and end times; Treasury fails volume (NY Fed primary-dealer statistics, weekly) |
| Mechanism | Payment delay → intraday liquidity hoarding → funding pressure → risk reduction |
| Data | Outage times from official service-status announcements [archive availability UNVERIFIED]; fails data weekly (free) |
| Timestamps | Outage start time is often reconstructed after the fact. **Availability timestamps are unreliable** |
| Targets | 6E, ZN, NQ intraday |
| Experiment | **Not statistically testable** (a handful of events). **Case-study catalogue in EME memory only:** a descriptive intraday reaction per event against matched days. No inferential claim |
| Incremental value | Very low; events are rare and idiosyncratic |

### H5 — Sudden changes in the cost of obtaining USD funding

| Item | Finding |
|---|---|
| Literature | **Adjacent / Established for policy events.**<br>• Swap-line announcements raised S&P 500 futures by about 151 bp in tight intraday windows and lowered VIX (NBER w31901).<br>• USD funding-cost shocks transmit to non-US financial stress (IMF WP 2020/113).<br>• LIBOR-OIS as a stress gauge (IMF note).<br>• Predictive use of funding-cost changes for futures returns: not found |
| Variables | 3-month AA financial commercial paper minus 3-month T-bill (FRED DCPF3M − DTB3; free, daily); Fed swap-line usage (H.4.1, weekly, Thursday); central-bank USD operation results |
| Mechanism | As H1, via direct USD funding cost |
| Data | Free (FRED / ALFRED, Federal Reserve). Network allowance plus the free FRED key (ACI OD-6) |
| Timestamps | FRED series dates ≠ publication times. **ALFRED vintages are needed** (the `mr1/sources.py` pattern). H.4.1 has a known release time |
| Targets / horizons | NQ / ES, 6E, 6J; 1–5 days |
| Experiment | **EID5-E1:** "sudden" = an as-of 99th-percentile daily change. Next-day to 5-day returns and realised volatility vs a VIX-matched control set. Out-of-sample, ALFRED-vintaged |
| Incremental value | Funding stress co-moves with VIX and credit spreads. The incremental test must include them. Low–moderate |

### H6 — Intraday settlement-flow pressure

| Item | Finding |
|---|---|
| Literature | **Underexplored (price effects).**<br>• Fedwire Funds vs Securities timing; securities settlement bunched at the open, invariant to reserves (Liberty Street Economics, 2024).<br>• Payment-timing coupling (Afonso, Duffie, Rigon & Shin).<br>• CLS participation lowers FX excess returns and volatility (IMF GFSR Oct 2025 ch. 2; IMF WP using Hungary 2015).<br>• Intraday futures or FX price patterns tied to settlement timing: not found |
| Variables | **Calendar-known** settlement events: Treasury auction and coupon settlement dates (TreasuryDirect, announced in advance), month-end, corporate tax dates, GSE payment dates; CLS settlement window (fixed times) |
| Mechanism | Predictable cash needs → intraday funding demand → dealer inventory and risk reduction at known times |
| Data | Calendars free (TreasuryDirect; NY Fed). Network needed. Intraday Fedwire flows are **not** published in real time (aggregate, lagged), so only **calendar PROXIES** are usable |
| Timestamps | **Excellent**: events known ex ante |
| Targets / horizons | NQ / ES, ZN, 6E intraday (morning settlement window; 1–2 h) |
| Experiment | **EID6-E1:** a large Treasury settlement day (settlement amount above the as-of 75th percentile) vs matched non-settlement days. Test 09:30–11:30 ET NQ / ZN return and realised volatility, block bootstrap. **Overlaps** month-end / rebalancing work (H-REB-1, NO-GO now) and calendar effects, so the repackaging check must separate them |
| Sample | ≈ 100+ large settlement days per year, 2010–2021 |
| Incremental value | Moderate a priori, if calendar confounders are controlled. **The only EID hypothesis with an intraday, ex-ante-timestamped, well-sampled design at £0 data cost** |

### H7 — Electricity-grid imbalance propagation

| Item | Finding |
|---|---|
| Literature | **No relevant public research identified for the target instruments (NQ / ES / FX)** after documented searching.<br>Adjacent power-market literature exists:<br>• grid events → power prices (Journal of Energy Markets, Risk.net);<br>• deterministic frequency deviations from market scheduling (arXiv 2602.09645);<br>• imbalance prices react first (industry note);<br>• blackouts → utility-stock event studies (Penn State; 2003 Northeast blackout; Texas 2021 preprint) |
| Variables | System frequency deviations (Continental Europe, GB, ERCOT), imbalance volumes and prices |
| Mechanism | Large grid events → power prices → industrial output and inflation expectations, and possibly utility stocks. **Transmission to equity-index futures or major FX is weak** except for massive blackouts |
| Data | ENTSO-E Transparency Platform (free token; imbalance prices and volumes; frequency only in annual LFC reports per the search); ERCOT real-time frequency page (no documented history endpoint found); GB NESO frequency data [UNVERIFIED] |
| Timestamps | TSO data has publication lags; imbalance prices can be revised |
| Targets | EU power futures (not held), EUR / GBP FX; NQ / ES irrelevant except tail events |
| Experiment | **EID7-E1:** grid-frequency events above a frozen threshold (for example > 200 mHz) → same-day EUR / GBP FX realised volatility vs matched days. Expected null; low priority |
| Incremental value | Very low for Aurum targets |

### H8 — GNSS, geolocation and timing disruption

| Item | Finding |
|---|---|
| Literature | **Underexplored.**<br>• One 2026 MPRA working paper (Di Criscio, "The Clock Risk", MPRA 129300) argues that financial markets have not priced GNSS spoofing risk and studies reactions to recorded incidents. Abstract only seen; method unverified.<br>• NPL and vendor material on MiFID II 100 µs timestamping and GNSS vulnerability (vendor interest noted) |
| Variables | Daily GNSS-interference area or intensity by region (GPSJam from ADS-B NIC; Flightradar24; Aireon hourly) |
| Mechanism | (a) Geopolitical-conflict proxy: jamming intensity tracks conflict zones, so it may carry geopolitical-risk information for oil / gold / FX. (b) Market-infrastructure timing risk (time-stamping): event-driven and rare |
| Data | GPSJam daily maps **from 2022-02** (Bellingcat toolkit page; the earliest date must be verified). **Entirely inside the protected period** |
| Timestamps | Daily 24-h aggregates; no precise availability time |
| Targets | CL, GC, 6E, USD/JPY; days |
| Experiment | **Forward-only:** register a frozen daily regional interference index in ACI observation; evaluate prospectively against oil / gold / FX volatility vs a geopolitical-news baseline |
| Incremental value | Unknown. Likely overlapping with news-based geopolitical measures |

### H9 — Unexpected industrial activity

| Item | Finding |
|---|---|
| Literature | **Established:**<br>• Sentinel-5P NO2 improves industrial-production nowcasts (Banque de France WP 847).<br>• Satellite NO2 nowcasts oil consumption (ECB WP 3198).<br>• Thermal-infrared factory activity predicts stock returns, mainly for opaque firms (Xue, Zhang & Zhao, JFQA).<br>• Port container counts predict daily index returns in 27 of 33 countries 2019–2021 (Humanities & Social Sciences Communications).<br>• Macro announcement surprises move FX and futures intraday (Andersen, Bollerslev, Diebold & Vega, AER 2003; NBER w11312) |
| Variables | NO2 / thermal activity indices for industrial regions; release surprises (consensus unavailable to Aurum, so PROXY via nowcast residual) |
| Mechanism | Activity information reaches satellites before official releases, so releases are partially anticipated; the residual surprise moves rates, FX and indices |
| Data | Sentinel-5P free (ESA Copernicus; heavy processing). Commercial indices (for example SpaceKnow, not searched) paid. Release values via ALFRED (free) |
| Timestamps | Satellite overpass times known; processing lags; product versions change |
| Targets / horizons | ZN, 6E, AUD, NQ on release days; days to weeks |
| Experiment | **EID9-E1:** a frozen NO2-based IP nowcast residual predicts the sign of the official IP release surprise relative to a naive forecast, then the release-day futures reaction. Two-stage, out-of-sample |
| Incremental value | Established research plus heavy processing plus no consensus data. Low priority for Aurum |

### H10 — Maritime disruption propagation

| Item | Finding |
|---|---|
| Literature | **Established:**<br>• Baltic Dry Index growth predicts stock and commodity returns and global activity (Bakshi, Panayotov & Skoulakis, 2011 working paper, 1985–2010; effect vanishes at 6 months).<br>• Shipping capacity and commodity-currency risk premia (Ready, Roussanov & Ward, JME 85, 2017).<br>• BDI and FX (Finance Research Letters 32, 2020).<br>• Hormuz traffic shocks → energy prices, output and spreads using IMF PortWatch (BIS WP 1378).<br>• Chokepoint disruption → US inflation (Dallas Fed WP 2638).<br>• Commodity-currency predictability from export prices (Management Science, 2024).<br>Commercial: S&P Global AIS Platinum, Wood Mackenzie, Kpler. Patents: CA 2728216 (vessel tracking combined with market data); US 12339375 (fabricated maritime signals) |
| Variables | Chokepoint transit counts (PortWatch), port calls, freight indices (BDI is a licensed index [UNVERIFIED terms]) |
| Mechanism | Transit disruption → freight cost, delivery delay → commodity prices and inflation expectations → commodity currencies and rates |
| Data | IMF PortWatch free, daily, ≈ 2019+ [start date UNVERIFIED]. AIS raw paid |
| Timestamps | Daily aggregates with processing lag; revisions possible |
| Targets / horizons | CL, AUD, CAD, NOK; days to weeks; NQ indirect |
| Experiment | **EID10-E1:** an as-of z-scored chokepoint-transit shortfall predicts next-week CL and commodity-FX returns and volatility. Pre-2022 events are few (2021 Suez blockage; COVID), so the design is **mostly forward-only** |
| Incremental value | Established and widely followed (commercial products), so limited novelty. Moderate information for energy and commodity FX; low for NQ intraday |

---

## 2. Summary classification and feasibility

| H | Classification | Registry overlap | Historical test possible (≤ 2021, £0)? | Intraday relevance | Notes |
|---|---|---|---|---|---|
| H1 | Established (FX); Adjacent (equity futures) | None | No (paid forwards / OIS); crude proxy only | Low | — |
| H2 | Adjacent | None | Partly (≈ 48 quarter-ends; FX futures data paid) | Low | — |
| H3 | Underexplored (as a predictor) | None | Yes, small n (2018-04 … 2021) | Moderate (publication-time event) | Free data; network allowance |
| H4 | Underexplored (prices) | None | No (n too small) | Moderate | Memory only |
| H5 | Adjacent (Established for policy announcements) | None | Yes (FRED / ALFRED, free) | Low | — |
| H6 | Underexplored | Partial (calendar / rebalancing, H-REB-1) | **Yes** (free calendars; held NQ) | **High** | Best £0 candidate |
| H7 | No relevant public research identified (targets); Adjacent (power) | None | Weak | Low | — |
| H8 | Underexplored | None | **No (data only from 2022)** | Low | Forward-only |
| H9 | Established | None | Costly | Low | — |
| H10 | Established | None | Few events | Low | Mostly forward |

**Genuinely untested gaps, as far as this documented search reached:**
* H3: SOFR − EFFR spread as a predictor of futures and FX at the publication-time event.
* H6: intraday price pressure in index and rates futures on large Treasury settlement days.
* H7: grid-event propagation to FX and index futures.
* H8: GNSS interference as a geopolitical-risk proxy for markets. One working paper exists on timing risk.

**These are gaps in the public record found, not evidence of value.**

## 3. Recommendation (within EID-01)

1. **First:** EID6-E1, an exploratory intraday settlement-pressure study on held NQ 1-min data 2010–2021 with free
   calendars. It needs a network allowance for TreasuryDirect and an experiment authorisation.
2. **Second:** EID3-E1 / EID5-E1 as a **descriptive data audit plus forward-observation registration** in ACI. The
   historical samples are too small for confirmatory claims.
3. **Forward-only observation registrations:** H8 and H10 (protected-period constraint).
4. **Not recommended now:**
   * H1 (paid data; established);
   * H2 (paid data; small n);
   * H4 (untestable; memory case studies only);
   * H7 (weak mechanism);
   * H9 (established; processing cost).

All the above are research candidates. **None is a trading edge.**
