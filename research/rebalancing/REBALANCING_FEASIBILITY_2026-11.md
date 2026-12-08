# Institutional Rebalancing: Design-Only Feasibility Assessment (2026-11-15)

**Authority.** Owner message "AURUM — INSTITUTIONAL REBALANCING FEASIBILITY STUDY". $0.

**What was not done.** No data was purchased or downloaded. No NQ outcome was analysed. No backtest was run. No
protected data was touched, and no frozen record was modified.

**Inputs used.**
* Literature: verified through web search, using abstracts, NBER/AFA listings, slides, discussant notes and
  replication write-ups. **The full PDFs could not be read**: edhec.edu was blocked by the proxy (403) and afajof.org
  is not in the session allowlist. Exact horizons and table values are therefore marked unverified.
* Free-data reachability: HTTP header checks only. `fred.stlouisfed.org` series pages return 200; the FRED API needs
  a key.
* Power: analytic, using s.d. inputs already established (106 bp for 2010–2016 close-to-close non-event returns, from
  the FOMC audit) or explicitly assumed (about 130 bp for 2017–2021).

## 1. Mechanism assessment

**The institutional mechanism (literature, verified at abstract level).**

| Channel | What is documented | Source |
|---|---|---|
| Target-allocation rebalancing (pensions, balanced and target-date funds, 60/40-type mandates) | When equities outperform bonds, the equity weight drifts above target and rebalancers sell equities / buy bonds (and the reverse). Two signals: **Threshold** (drift beyond a band, intra-month, faster) and **Calendar** (rebalance to target on the last business day of the month, slower). A one-s.d. signal shock is followed by about **16 bp (Threshold) / 17 bp (Calendar) lower equity returns** (horizon reported as next day in coverage; **unverified in the paper text**), with about 4 / 2 bp in bonds; the pressure **reverts within about two weeks**. Sample: **daily S&P 500 and 10-year Treasury futures, 1997–2023**. The authors state robustness to momentum, reversal and macro controls; they estimate the cost to rebalancers at about $16 bn per year (author estimate) | Harvey, Mazzoleni & Melone, *The Unintended Consequences of Rebalancing*, NBER WP 33554 (2025); AFA 2026 program; Harvey seminar slides; Parker (AFA 2026) discussion |
| Month-end liquidity needs | Institutions selling to fund month-end cash distributions (T+3 settlement in the sample) create selling pressure about **4 business days before month-end**, then a reversal, in stocks and bonds. The exact day differs across versions (T−3 vs T−4) | Etula, Rinne, Suominen & Vaittinen, "Dash for Cash", *Review of Financial Studies* 33(1), 2020, 75–111 |
| End-of-month reversal tied to pension liquidity | End-of-month S&P 500 returns correlate negatively with the next month's returns. ANcerno data show pension sponsors as net month-end sellers | Graziani, "Time Series Reversal: An End-of-the-Month Perspective" (job-market paper, 2024; unpublished) |
| Critiques | Parker: are targets stable at about 60/40? State-dependent rebalancing. Legal & General: the negative signal–return relation may partly reflect the reversal effect itself; disputes the policy conclusions | Parker discussion (AFA 2026); L&G rebuttal (October 2025) |

**Assessment.**
* **The flow channel is economically real.** Mandated rebalancing exists, is large in aggregate and is
  calendar-concentrated.
* **The price effect is published but not established** as an exploitable, persistent edge:
  * one recent working-paper line of evidence;
  * an identification critique (reversal);
  * the evidence is on the **S&P 500**, not the Nasdaq-100;
  * **published in 2025**, so post-publication crowding is unknown.
* **Literature is treated here as a hypothesis, not proof.**

**Other systematic flows.** These are relevant mainly as **confounders**, not as additional signals:
* volatility-targeting and risk-parity funds and CTAs (also driven by past returns and volatility);
* LETF end-of-day rebalancing (blocked: no AUM data);
* quarterly index-rebalance and opex flows (third Friday);
* buyback blackout windows.

## 2. Estimating required equity buying or selling from public information

**Modelled demand (the only feasible route):**
* the month-to-date drift of a fixed-weight portfolio, e.g. w_E(t) = 0.6·(1 + r_E,mtd) / [0.6·(1 + r_E,mtd) +
  0.4·(1 + r_B,mtd)];
* required trade ∝ (w_E(t) − 0.6) × the assumed assets under rebalancing;
* Threshold variant: a trigger when |w_E − 0.6| exceeds a band (a band choice is a free parameter → **must be fixed
  a priori**, e.g. the published band, which is unverified).

**Observed flows (not available point-in-time at daily frequency):**
* ANcerno institutional trades are proprietary.
* Fed Financial Accounts (Z.1) give pension allocations **quarterly, with a lag, revised**: usable only to justify the
  60/40 assumption, never as a signal.
* ICI fund-flow reports are weekly or monthly aggregates with publication lags.
* Pension annual reports (target weights) are annual and heterogeneous.

**Consequence.** Any Aurum test measures *return predictability from modelled rebalancing demand*. It cannot verify
that the flows actually occurred, so it cannot separate rebalancing from any other mechanism producing the same
return pattern (§5).

## 3. Data availability matrix (2010–2021)

| Input | Held? | Free source | Paid source | Point in time? | Notes |
|---|---|---|---|---|---|
| NQ daily closes / intraday | **Held**: NQ.FUT 1m 2010-06 → 2016-12; NQ.c.0 1m 2017-04 → 2021-12 | — | — | Yes | **Gap 2017-01 → 2017-03** (3 month-ends missing); $0.38 to fill (not requested) |
| S&P 500 (the rebalanced equity benchmark) | No | FRED `SP500`: page reachable; **history length limited (believed about 10 years; to verify)**, so 2010–2015 may be missing | ES.c.0 daily ≈ $0.02 per period (Databento quote held) | Yes (end-of-day) | NQ as the equity proxy is possible but adds measurement error (NQ ≠ the 60/40 equity sleeve) |
| 10-year Treasury returns | No | FRED `DGS10` constant-maturity yields (daily; reachable). Return ≈ −D·Δy + carry (duration approximation) | ZN.c.0 daily ≈ $0.02 | Yes (CMT yields are end-of-day; revisions rare, to verify) | The proxy error vs futures is to be measured if ever used |
| Rebalancing targets / AUM | No | Z.1 (quarterly, revised); public pension reports | — | **No** (not at daily point-in-time) | Use a fixed 60/40 assumption, declared a priori |
| Actual institutional flows | No | — | ANcerno (proprietary) | — | Not obtainable |
| Calendars (month-end, quarter-end, holidays, opex) | Yes (derivable) | — | — | Yes | — |

## 4. Point-in-time feasibility

**What can be built without hindsight.**
* The modelled signal at the close of day t uses only closing prices of days ≤ t, which are never revised.
* Month-end and quarter-end dates are known in advance.

**Must be avoided:**
* (a) using Z.1 or annual allocations with their *revised* values or before publication;
* (b) choosing the 60/40 weights, the band or the horizon after seeing NQ outcomes;
* (c) using a full-sample s.d. to standardise the signal. It must use a trailing window.

**Verdict on point-in-time construction: feasible.**

## 5. Confounders

| Confounder | Why it matters | Control (to be preregistered) |
|---|---|---|
| **Short-term reversal / mean reversion** | The signal is *mechanically* a function of past (equity − bond) returns, so a negative slope is exactly what generic short-term reversal produces. This is **the central identification problem** (cf. the L&G critique) | (i) A **bond-leg test**: rebalancing predicts that bond returns matter with the opposite sign; pure equity reversal does not. (ii) A **calendar-concentration test**: the Calendar effect should concentrate at month-end, so the same signal built at matched non-month-end dates (placebo) must be weaker. (iii) Control for the equity-only past return |
| **Stambaugh / persistent-predictor bias** | A cumulative-return predictor has innovations correlated with returns, which biases finite-sample slopes and t-stats | Inference by **calendar-placebo permutation** (rebuild the signal on shifted pseudo month-ends) and a bias-corrected slope; never plain OLS t |
| Market direction / beta | Up months generate sell signals while the market drifts up (bull sample), which biases against finding a negative effect | Include the market return; report sign-split results |
| Bond-market moves | Yield shocks drive both the signal and equity returns (rate sensitivity of the Nasdaq) | Bond-leg test above; control for Δyield on the outcome day |
| Volatility | High volatility means larger drifts and larger subsequent moves (volatility clustering), which inflates both | Standardise by trailing realised volatility; report by volatility tercile (descriptive) |
| **Month-end liquidity ("Dash for Cash")** | Selling about T−4, then reversal, in the same window and on the same calendar | Separate day-of-month structure: the dash-for-cash prediction is unconditional selling then reversal; the rebalancing prediction is **signed by drift**. Include an unconditional day-of-month effect |
| Turn-of-month positive drift | A known positive return around the turn of the month | Day-of-month fixed effects |
| Quarter-ends | Larger rebalancing and window dressing | A quarter-end interaction, pre-specified as secondary |
| Holidays / short sessions | Shift the "last business day" and liquidity | Exchange calendar; holiday-adjacent month-ends flagged |
| Other systematic flows (vol-targeting, CTA trend, opex) | Also driven by past returns and volatility | Cannot be fully separated; disclosed as a limitation |

## 6. Effective sample size and power (analytic; no outcomes)

**Effective sample.**
* For the **Calendar** signal, effectively one observation per month-end: **84** (2010–2016) and **141** (2010–2021,
  minus 3 in the 2017-Q1 gap); quarter-ends 47.
* The **Threshold** signal uses daily data, but the regressor is persistent, so the effective information is closer to
  the number of distinct drift episodes. The paper's own t-statistic (about −3.2 over 27 years, from a *replication
  blog*, unverified) scales to about t ≈ 2.1 over 12 years, which is a weak-moderate signal even if the effect fully
  transfers.

**Power: Calendar, one-sided α = 0.05.** The effect is per one-s.d. signal; the NQ s.d. is 106 bp (2010–16), with
about 118 bp pooled for 2010–21.

| Sample | SE | Power at 10 bp | 17 bp (published, SPX) | 20 bp | 25 bp | MDE 80% |
|---|---|---|---|---|---|---|
| 2010–2016 (84) | 11.6 bp | 0.22 | 0.43 | 0.53 | 0.70 | 28.8 bp |
| 2010–2021 (141) | 9.9 bp | 0.26 | 0.53 | 0.64 | 0.81 | 24.7 bp |
| Quarter-ends only (47) | 17.2 bp | 0.14 | 0.26 | 0.31 | 0.42 | 42.8 bp |

**Plausible effect sizes for NQ.**

| Assumption | Effect | Power (141 / 84) |
|---|---|---|
| NQ beta to SPX about 1.15, full transmission | 19.5 bp | 0.63 / 0.52 |
| Transmission 0.8 | 13.6 bp | 0.39 / 0.32 |
| Post-publication or crowding halving | 8.5 bp | 0.21 / 0.18 |

**Costs.** One NQ round trip per month, about 2–4 bp, is small against 10–20 bp, *if* the effect is real.

**Independence: the decisive problem.**
* The published sample (1997–2023) **contains all of Aurum's 2010–2021 data and VAL 2022–2023**. Any Aurum test on
  those years is an **in-sample replication on a different index**, not independent evidence.
* The only post-sample data is the **protected 2024–2026 holdout**: about 36 month-ends, SE about 20 bp, power about
  0.3 at 17 bp. Genuinely post-publication data (2025 onward) has about 20 month-ends, which is negligible power.

## 7. Minimum viable hypothesis and falsifiable outcome

**H-REB-1 (Calendar).** On the last trading day of each month, the NQ return over the pre-specified horizon is
negatively related to the month-to-date Calendar rebalancing signal (60/40 S&P-10y drift, standardised by trailing
volatility, fixed a priori). Slope < 0.

**Falsified if any of:**
* the slope is ≥ 0;
* the one-sided upper bound excludes the transmission-scaled published size;
* the **bond-leg test fails** (the bond return contributes nothing beyond equity-only reversal);
* the **placebo dates show an equal or larger effect** (generic reversal, not calendar rebalancing).

## 8. What would invalidate the mechanism (beyond falsifying H-REB-1)

* The effect is fully explained by equity-only past returns, or appears equally at random dates: reversal, not
  rebalancing.
* There is no reversal within about two weeks: permanent repricing, not temporary pressure.
* The effect is absent on month-ends with large drift and present on small-drift months: sign or size inconsistent
  with required trade size.
* Concentration in one or two crisis months (e.g. March 2020): no robust mechanism.
* Disappearance after publication (2025+), once enough data exists: crowded out.

## 9. Proposed preregistration outline (for a future test; not frozen, not run)

**1. Primary.** H-REB-1 (Calendar).
* Signal: 60/40 S&P 500 / 10-year Treasury month-to-date drift, using the **published definition as closely as can be
  verified from the full paper**, which must be obtained first.
* Outcome: NQ return over the paper's horizon (to verify) from the close of the last-but-one trading day.
* Inference: calendar-placebo permutation and a Stambaugh-corrected slope.
* One test, α = 0.05 one-sided.

**2. Secondary (Holm m = 3):**
* the bond-leg contribution;
* placebo-date contrast;
* the quarter-end interaction.

**3. Descriptive.**
* the Threshold signal on daily data, with a band fixed to the published value;
* volatility terciles;
* the reversal path to day +10.

**4. Controls.** Market return, equity-only past return, Δyield, day-of-month effects (dash-for-cash and
turn-of-month), holidays.

**5. Data.**
* NQ held.
* SPX and 10-year returns: free FRED, verified for history and licence, *or* the about $0.04 ES/ZN daily purchase
  (separate approval).
* The 2017-Q1 gap is disclosed.

**6. Samples.**
* 2010–2021 is labelled an **in-sample replication** (inside 1997–2023).
* No holdout.
* Any claim of independence needs 2024–2026 (protected; separate approval; low power).

**7. Verdicts.**
* REPLICATES_IN_SAMPLE;
* NOT_REPLICATED;
* PUBLISHED_SIZE_EXCLUDED;
* REVERSAL_NOT_REBALANCING (placebo ≥ primary);
* INCONCLUSIVE.

**None of these licenses trading.**

## 10. Recommendation: NO-GO (for an experiment now)

**Reasons:**
1. **Not independent.** Every year Aurum can test without unlocking protected data lies inside the published sample.
   A positive result would replicate a known in-sample finding; a negative result would mostly reflect the NQ
   transmission question. Neither establishes an exploitable edge.
2. **Underpowered.** 0.43–0.64 at full transmission of the published size; 0.2–0.4 under realistic attenuation; MDE
   25–29 bp against a published 17 bp.
3. **Identification.** The signal is mechanically tied to past returns. Separating rebalancing from generic reversal
   relies on placebo and bond-leg tests, which are weaker still.
4. **Post-publication persistence is untestable** for years (about 20 post-publication month-ends to date).
5. **Literature verification is incomplete.** The full paper (signal definition, horizon, band) could not be
   accessed from this session. A future design must start from the primary text.

**What would change the decision:**
* about 5 or more years of post-publication data (≈ 60 or more month-ends, SE about 15 bp), tested once in a
  protected window;
* or observed (not modelled) institutional flow data at daily frequency.

Until then, keep it as a **monitored hypothesis** in the registry (category D → "designed, not testable decisively").

**MMF status unchanged.**
