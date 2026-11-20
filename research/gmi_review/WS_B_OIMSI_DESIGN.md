# Workstream B: OIMSI — Options-Implied Market Structure Intelligence

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner message "AURUM — GENERAL MARKET INTELLIGENCE: ACI ARCHITECTURAL REVIEW + OIMSI PARALLEL RESEARCH WORKSTREAM" |
| Status | **DESIGN AND RESEARCH PLANNING ONLY.** Nothing implemented, purchased, downloaded or run. No historical experiment started |
| Part of | `research/gmi_review/GMI_CONSOLIDATED_REVIEW_2026-11.md` (consolidated review) |
| Search log | `research/gmi_review/LITERATURE_SEARCH_LOG.md` (queries OB-1 … OB-13) |

**Status labels:**

| Label | Meaning |
|---|---|
| **[EXISTING]** | Implemented in the repository and verified by path |
| **[INCOMPLETE]** | Exists but not complete |
| **[PROPOSED]** | Proposed by this document |
| **[UNVERIFIED]** | An assumption not checked |
| **[HYPOTHESIS]** | A research hypothesis |
| **[VALIDATED]** | A validated finding |

## 0. Summary

1. **The transcript was not found.** It is not attached to the owner message and not in the repository (`grep -ril transcript`
   returns only unrelated documents). The tool's exact formula, blend weights, expiry choice and level definitions are
   therefore **[UNVERIFIED]**. This design formalises the methodology from the owner's description and lists every
   free parameter that the transcript must pin down before a preregistration (§1.4). **The owner is asked to supply
   the transcript** (authorisation request AR-10 in the consolidated review).
2. **The "≈ 90% within the IV walls" claim cannot be true for ±1σ walls under a correctly scaled Gaussian model.**
   * ±1σ gives 68.3% at expiry and only 37.1% for never touching either wall during the window (§1.3).
   * To support 90% you need one of the following:
     * walls at ±1.645σ (terminal) or ±1.96σ (never touched);
     * implied σ about 1.65–2× realised σ, far above the typical variance risk premium;
     * a measurement convention that inflates coverage, such as a daily implied vol applied to the RTH-only window
       (the overnight variance is then counted twice), or in-sample calibration.

   The claim is a **[HYPOTHESIS]** to be tested under one exact definition. It is not a property of the tool.
3. **Aurum already holds relevant evidence:**
   * Same-day-expiry QQQ implied variance at 10:00 is correlated **0.83** with the frozen MMF realised-variance
     forecast. Implied variance is on average about 8% above MMF in straddle terms (`research/volatility_edge/stage0/STAGE0_RESULTS.md`, 107 usable dates,
     2013–2016) **[EXISTING]**.
   * So IV walls are largely **the same information as a good realised-volatility band**. The burden of proof is on
     *incremental* information, not on IV walls per se.
4. **Dealer exposure is an estimate, never an observation.**
   * Open interest is observed daily, but who holds it is not.
   * GEX requires a dealer-sign assumption and a pricing model.
   * Intraday and 0DTE positioning is invisible in open interest.

   The published evidence points to **volatility-regime effects**:
   * negative net gamma → stronger intraday momentum (Baltussen et al., JFE 2021);
   * net-gamma–volatility relations (Ni, Pearson, Poteshman & White, RFS 2021);
   * gamma × illiquidity (Barbon & Buraschi);
   * 0DTE gamma associated with *lower* intraday realised volatility (Dim, Eraker & Vilkov, via secondary sources).

   The evidence does **not** show that strike-level "walls" are defended reversal levels. Pinning evidence for S&P
   futures (Golez & Jackwerth, JFE 2012, 1992–2009) is contested for 2016–2025 by a 2026 working paper (secondary
   source only).
5. **No rigorous public test of IV-wall × dealer-wall *confluence* as reversal levels was found** after documented
   searching. Practitioner material describes the practice but reports no hit rates or controls. H3 is classified
   **Underexplored**. This means "not found", **not** "never tested".
6. **Aurum's registry already contains the relevant ancestors**, so OIMSI extends them and does not duplicate them
   (GR-21):

   | Registry row | Hypothesis | Status |
   |---|---|---|
   | O1 | Negative naive-sign QQQ GEX → last-30-min momentum | DESIGNED/BLOCKED |
   | O2 | Expiry-day pinning to max-OI strike | DESIGNED/BLOCKED |
   | A5 | Options-level confluence | BLOCKED (data) |
   | VE-R1-S0-RUN | Same-day options volatility route | **NO-GO** |
   | AP-H02a | Intraday momentum | INCONCLUSIVE |

   All are in family **MECH-OPT** / VOL-EDGE.
7. **The binding constraint is data plus independence:**
   * Multi-year point-in-time option chains for NQ and ES need a purchase (cost estimates in §8, from repository
     quotes, to be re-quoted).
   * Every NQ / ES outcome in 2010–2021 is explored, so **any historical OIMSI test is EXPLORATORY**.
   * Confirmation is possible only forward (ACI forward-independent mode), because 2022+ is protected.

---

## 1. H1 — Implied-volatility walls

### 1.1 Definition (formal)

At issue time T, for an underlying F (NQ or ES futures; or QQQ / SPY mapped) and a chosen expiry E:

| Symbol | Meaning | Choices that must be frozen |
|---|---|---|
| σ_IV(T, E) | Annualised implied volatility for expiry E | **Source:**<br>• ATM Black-76 IV;<br>• model-free variance from the strip (VIX-style);<br>• the straddle-implied value (ATM straddle ≈ 0.798 · σ√τ · F) |
| σ_HV(T) | Historical volatility | Estimator (close-to-close, Parkinson, intraday realised), window, as-of only |
| σ*(T) | Combined volatility (the transcript reportedly "combines historical volatility and options pricing") | Blend rule (for example w·σ_IV + (1−w)·σ_HV). **w unknown [UNVERIFIED]** |
| τ | Time from T to the end of the window | **Clock:** calendar, trading-day or **variance-time** (intraday U-shape) |
| Window | Interval the walls refer to | RTH remainder [T, 16:00 ET]; full session; or to expiry |
| k | Wall multiplier | One fixed value (for example 1.0) |
| Walls | U = F·exp(+k σ* √τ), L = F·exp(−k σ* √τ) | Log or arithmetic; drift ignored or included |

**Intraday recalculation.**
* At each recalculation time T_j, both σ and τ are recomputed from information with `available_time ≤ T_j`.
* Walls computed with a daily expiry's IV and applied only to the RTH remainder **must remove the overnight and
  closed-session variance share**. Otherwise the walls are mechanically too wide. Removal uses
  σ²_window = σ²_E · s(T_j), where s is the as-of estimated share of the expiry's remaining variance that falls in the
  window (from past intraday variance profiles).

### 1.2 What "probability of remaining within the walls" can mean

| Version | Statement | Required k under Gaussian, correctly scaled σ |
|---|---|---|
| P-terminal | Price at the window end lies inside [L, U] | 90% ⇒ k = 1.645 |
| P-no-touch | Price never touches L or U during the window | 90% ⇒ k ≈ 1.96 |
| P-touch-return | Price touches a wall and closes back inside | Not a coverage statement; a reaction statement (§1.5) |

### 1.3 Gaussian benchmark (computed in this review; zero drift, Brownian path)

| k | P(terminal inside) | P(never touch either wall) |
|---|---|---|
| 0.8 | 0.576 | 0.185 |
| 1.0 | 0.683 | 0.371 |
| 1.1 | 0.729 | 0.459 |
| 1.2 | 0.770 | 0.540 |
| 1.282 | 0.800 | 0.601 |
| 1.5 | 0.866 | 0.733 |
| 1.645 | 0.900 | 0.800 |
| 1.96 | 0.950 | 0.900 |
| 2.0 | 0.954 | 0.909 |

**Method.**
* Terminal probability: 2Φ(k) − 1.
* No-touch probability: the standard series (4/π) Σ (−1)ⁿ/(2n+1) · exp(−(2n+1)²π²/(8k²)).

This is arithmetic, not a market test.

**Implications [HYPOTHESIS, to test]:**
* The effective multiplier is k_eff = k · σ*/σ_realised.
* With ±1σ IV walls and a typical implied / realised ratio of about 1.2, P-terminal is about 77% and P-no-touch about
  54%. The ratio comes from VIX exceeding S&P realised volatility by about 4 vol points on average since 1990 (CFA
  Institute analysis; search OB-1) **[UNVERIFIED for NQ intraday]**.
* Fat tails with the same variance raise central coverage at k = 1 (a Laplace distribution gives 75.7%) and lower it
  at large k.
* **A 90% figure is plausible only for:**
  * k ≈ 1.65–2;
  * double-counted overnight variance;
  * a strongly widened blend;
  * in-sample calibration (circular).

### 1.4 Parameters the transcript must pin down (otherwise frozen a priori by the owner)

1. IV source and expiry.
2. HV estimator and blend weight.
3. k.
4. Time convention.
5. Window.
6. Recalculation cadence.
7. Treatment of overnight variance.
8. Whether "90%" is terminal or path.

**None may be chosen by looking at outcomes.**

### 1.5 Distribution boundary versus reversal zone

| Hypothesis | Meaning | Testable implication |
|---|---|---|
| **H1-D (description)** | Walls are quantiles of a forecast distribution | Coverage equals nominal; nothing special happens *at* the wall |
| **H1-R (reaction)** | Walls are reversal zones | The reversal hazard after a touch exceeds the hazard after touching **placebo levels at the same σ-distance**, built from non-option σ (MMF / HAR) |

Under a martingale null, touching a volatility-scaled level carries no reversal information beyond volatility.
**H1-R is the economically relevant claim; H1-D is a calibration property.**

---

## 2. H2 — Estimated dealer exposure ceiling and floor

### 2.1 Quantities (observed vs estimated)

| Quantity | Definition | Label |
|---|---|---|
| Open interest OI_i | Official outstanding contracts per option series, published once per day | **OBSERVED** (holder identity unknown) |
| Option volume | Contracts traded per series | **OBSERVED** |
| Trade aggressor side | Buyer- or seller-initiated | OBSERVED on CME (MDP 3.0 trades carry the aggressor side). **INFERRED** on OPRA (no side; quote rule) |
| Implied vol IV_i | Black-76 (futures options) or Black–Scholes inversion of the mid-quote at T | **PROXY** (model-dependent) |
| Γ_i, Δ_i | Model Greeks at IV_i, F_T, τ_i | PROXY |
| Dealer sign s_i | +1 if dealers are assumed long the option, −1 if short | **INFERRED (assumption)** |
| GEX(K) | Σ_{i∈K} s_i Γ_i OI_i · m · F² · 0.01 (dollar gamma per 1% move; m = multiplier) | **INFERRED** |
| DEX(K) | Σ s_i Δ_i OI_i · m · F | INFERRED |
| Zero-gamma level S* | Spot at which ΣGEX(S) changes sign on a revaluation grid (sticky-strike or sticky-delta IV: declare which) | INFERRED, doubly model-dependent |
| "Ceiling" / "floor" | For example the call wall (argmax positive GEX strike above spot) and put wall (argmax \|GEX\| strike below spot), within frozen expiry and moneyness filters | INFERRED |

### 2.2 Dealer-sign conventions (each a separate, predeclared estimator)

| ID | Convention | Basis |
|---|---|---|
| S-C1 | Dealers long calls, short puts (the public SqueezeMetrics convention) | Vendor convention (search OB-7, OB-10) |
| S-C2 | Customers net long all options, so dealers short all | Alternative convention |
| S-F | Flow-inferred: cumulative signed volume by aggressor side since the last OI print allocates OI changes to dealers | Requires CME aggressor side; for OPRA a quote rule, so INFERRED with error |

The conventions can flip strike-level signs (Glassnode taker-flow analysis, search OB-7). Results must be reported per
convention. **No convention is presented as observed positioning** (GR-07).

### 2.3 What the literature supports (from abstracts and secondary summaries; full texts not read)

| Claim | Evidence | Status for OIMSI |
|---|---|---|
| Negative net gamma → intraday momentum into the close | Baltussen, Da, Lammers & Martens, JFE 142 (2021); 60+ futures 1974–2020; momentum concentrated on negative-gamma days | **Established** (regime effect, not levels). Aurum's AP-H02a was INCONCLUSIVE on development data; O1 was BLOCKED |
| Net gamma of hedgers is related to volatility | Ni, Pearson, Poteshman & White, RFS 34 (2021) | Established (single stocks; origin-coded data) |
| Gamma × illiquidity → fragility, flash-crash amplification | Barbon & Buraschi, "Gamma Fragility" (working paper; dates vary) | Adjacent |
| Pinning at expiry | Golez & Jackwerth, JFE 106 (2012), S&P futures 1992–2009; **contradicted for 2016–2025** by a 2026 SSRN working paper (Elms), seen only via a Substack summary | Contested; regime-dependent |
| 0DTE gamma raises volatility | Dim, Eraker & Vilkov (2024 SSRN, via Cboe / Quantpedia summaries): **no**, higher OI gamma is associated with lower intraday realised volatility. Cboe: 0DTE customer flow is balanced; net dealer hedging ≈ 0.2% of SPX liquidity | Evidence against the strong form |
| Strike walls act as support / resistance | Vendor and educational material (SpotGamma, MenthorQ, FlashAlpha). No public hit rates or controls found | **[HYPOTHESIS], untested in the public record found** |

**Do not assume** that dealers defend levels, or that the sign of gamma alone implies reversal versus continuation.
H2 is framed as a **two-sided** test (§4.2).

### 2.4 Session dynamics

OI is fixed within the day (prior-day official value). Intraday changes in estimated exposure come only from:
* spot, IV and time decay (deterministic revaluation); or
* flow-inferred position changes (S-F), which carry inference error.

0DTE opening and closing activity within the day is **not** in OI. This is a known blind spot; for SPX, 0DTE was
59% of volume in 2025 (Cboe figure cited in search OB-7).

---

## 3. H3 — IV walls × dealer exposure confluence

**Hypothesis [HYPOTHESIS].** Price levels where an IV wall and an estimated dealer-exposure wall coincide carry more
information about intraday reversal than either alone, *incremental to* price, volume and market-state information.

**Three configurations, frozen independently before any data access:**

| Config | Level set at time T | Event |
|---|---|---|
| **A — IV walls alone** | {L, U} from §1.1 with frozen parameters | First touch per side per session (RTH) |
| **B — Dealer walls alone** | {put wall, call wall} from §2.1 under S-C1 (primary); S-C2 and S-F secondary | First touch per side per session |
| **C — Confluence** | Walls of A for which a B wall lies within δ = 0.25 × (U − F) of them (one predeclared δ; no search) | First touch of a confluent level |

---

## 4. Experimental designs (PROPOSED; not authorised; parameters to be frozen at preregistration)

### 4.1 Common elements

| Element | Specification |
|---|---|
| Instruments | NQ and ES front futures (frozen roll rule, `research/mbil/sui1/sessions.py` re-exports). Options: CME NQ / ES options on futures (primary; same underlying, aggressor side available); QQQ / SPY (OPRA) secondary. SPX / NDX index options [UNVERIFIED availability in OPRA via the current vendor] |
| Period | Exploratory only: within 2010-06 … 2021-12, subject to option-data coverage (OPRA cbbo-1m from 2013-04; CME options from 2010-06 per the repository audit). **2022+ protected; never used** |
| Touch | First 1-min bar whose high ≥ U (or low ≤ L); the event time is the bar end; entry at the next bar open (causal) |
| Horizon | H = min(60 min, time to 15:59 ET) |
| Unit | Expected-move unit EM = U − F (or F − L), so outcomes are scale-free |
| Outcome: reversal | A first-passage move of −R toward the centre before +R beyond the level within H, with R = 0.25 EM (frozen) |
| Outcome: continuation | +R beyond before −R |
| Outcome: neither | Censored at H |
| Other outcomes | • MFE, MAE (in EM units) over H.<br>• Time to reversal (censoring-aware).<br>• False reversal: reversal followed by a +R breakout within H.<br>• Net fade expectancy after costs (1 tick + half spread per side, NQ $4.50 RT fees, stress +1 tick; `research/two_model` cost conventions) |
| Controls | • **P1:** placebo levels at the same σ-distance using non-option σ (frozen MMF / HAR; `research/forecasting`).<br>• **P2:** listed strikes at matched distance chosen at random (seeded).<br>• **P3:** price-based levels (prior-day high / low, overnight high / low, round numbers).<br>• **P4:** time-of-day matched non-event windows |
| Baseline covariates X₀ | Distance-to-level in σ units, time of day, as-of realised vol, prior-day range, session trend, session-scale market state (`mr1/conditions.py`). SUI-2 intraday state only after decisions B1–B4 (consolidated review §8.3) |
| Strata (descriptive unless preregistered) | Expiry day vs not; 0DTE availability era; monthly OPEX; FOMC / CPI days; volatility tercile (as-of); gamma sign (S-C1) |

### 4.2 Primary tests (one family; Holm across the three; recorded in family MECH-OPT with programme K)

| ID | Test | Null | Statistic |
|---|---|---|---|
| **OP-A** | Reversal hazard at IV walls vs placebo P1 | Equal hazard | Conditional logit / discrete-time hazard, block bootstrap by week |
| **OP-B** | Reversal hazard at dealer walls (S-C1) vs P1; **two-sided** (reversal *or* continuation excess) | Equal hazard | As OP-A |
| **OP-C** | Incremental value of confluence: an out-of-sample (expanding-window) log-score gain of a reversal model with A, B and C indicators over the X₀ + A + B model | No gain | Diebold–Mariano on log-score differences, HAC |

**Secondary analyses (never used for selection):**
* H1-D calibration: coverage with Wilson intervals; Kupiec proportion-of-failures and Christoffersen independence
  tests (the VaR-backtest analogues);
* MFE / MAE distributions;
* time-to-reversal survival curves;
* per-stratum tables;
* S-C2 and S-F conventions;
* net economics.

### 4.3 Anti-tuning rules

* k, δ, R, H, the expiry filter (for example all expiries with DTE ≤ 7, plus the nearest monthly), the moneyness
  filter (for example ±5%) and the dealer convention are **frozen before any outcome is read**. There is one run.
* No grid search over strikes, expiries or thresholds.
* Sensitivity analyses are reported as secondary and never promote a variant.
* Confluence δ is frozen. A "best δ" is never reported as a result.

### 4.4 Power (arithmetic)

| Quantity | Value |
|---|---|
| Events needed per arm to detect reversal probability 0.50 → 0.55 (two-sided α = 0.05, power 0.8) | **≈ 1,560** |
| Events per session (first touch per side) | 0–2 |
| Implication | Configs A and B need about 4–6 years of daily option data. Config C (a subset) likely needs more |

A historical OIMSI study is therefore a **multi-year data purchase**, not a pilot.

### 4.5 E0 — a £0 exploratory calibration probe on data already held (recommended first; needs authorisation)

| Item | Content |
|---|---|
| Data | Held QQQ same-day-expiry cbbo-1m quotes 09:58–10:03 ET on 168 / 169 Stage 0 dates (107 usable), 2013–2016 (`/home/user/aurum_data/databento/opra/qqq_cbbo1m_stage0/`; licensing confirmed for internal non-displayed research, `STAGE0_RESULTS.md`). NQ 1-min bars 2013–2016 (held) |
| Test | H1-D only: terminal and no-touch coverage of 10:00 straddle-implied walls (k = 1, the 10:00–16:00 window) vs the Gaussian table (§1.3) and vs MMF-based walls. Touch-reaction descriptive only |
| Label | **EXPLORATORY** (2013–2016 outcomes partly used; Stage 0 was outcome-blind, so this is the first outcome read of these option quotes) |
| Limits | n = 107 → coverage SE ≈ 3–4 points. Same-day expiries are Fridays and quarter-ends only. QQQ → NQ mapping by a ratio (≈ 1 : 40.8) |
| Value | It tests the "90%" claim under one exact definition at £0. It cannot test H2 or H3 |

---

## 5. Data feasibility

| Need | Source (candidate) | History | Point-in-time? | Status / cost |
|---|---|---|---|---|
| CME NQ / ES options: definitions, quotes, trades with aggressor, **statistics (OI, settlement)** | Databento GLBX.MDP3 | 2010-06+ (repository audit `research/volatility_edge/options_data_audit.json`) | Statistics carry `ts_event` / `ts_recv`. The docs say cleared volume and OI publish on the following UTC date (Friday → Sunday). A newer doc version says statistics update intraday as values change. **Must be verified per stat type** | Quotes in the repository (2026-11-12 metadata) [EXISTING]:<br>• NQ.OPT statistics ≈ $0.078 / day (full root);<br>• definitions ≈ $0.013 / day;<br>• full-chain bbo-1m ≈ $3.46 / day (2012), $9.62 / day (2019);<br>• near-money narrow bbo-1m ≈ $0.03–0.09 / day.<br>**Not purchased; must be re-quoted** |
| QQQ / SPY options | Databento OPRA.PILLAR | cbbo-1m, trades and statistics from 2013-04 | OCC OI pre-open (prior day) | Example: QQQ full-month cbbo-1m 2023-06 ≈ $2.15 (repository). Not purchased |
| SPX / NDX index options | OPRA or Cboe | [UNVERIFIED] coverage | — | Cboe DataShop paid |
| Origin-coded positioning (customer / MM, open / close) | Cboe Open-Close | Multi-year | 10-min or EOD | Paid; **Cboe exchanges only** |
| Vendor GEX histories | SqueezeMetrics (reportedly from 2004), SpotGamma, MenthorQ | Varies | Vendor methodology proprietary; history provenance unclear | Paid; **not reproducible**, so usable at most as a comparison, never as primary data |
| Historical Greeks / IV surfaces | OptionMetrics IvyDB Futures (US futures options from 2005; fields for E-mini Nasdaq [UNVERIFIED]); or computed in-house from quotes | 2005+ | EOD | Paid (academic licensing). In-house computation from quotes is preferred for point-in-time control |
| Contract specifications | CME definitions (Databento `definition`); official CME rulebook pages | — | — | Definitions cheap; rulebook free |
| Underlying futures | Held CME NQ 1-min 2010–2021; ES on LSE 2017–21 only (LSE barred by standing constraint) | — | Bar end + 1 s | ES CME bars not held (purchase) |

### 5.1 Can historical dealer exposure be reconstructed point-in-time?

| Component | Point-in-time feasible? | Condition |
|---|---|---|
| OI known at T | **Yes, with care** | Use the OI value whose receipt (`ts_recv`) ≤ T. CME preliminary bulletins appear about 00:00 CT and final ones about 10:00 CT the next business day (CME Daily Bulletin page). **Final OI for day d is not known at the open of d+1 in all cases.** The OI used at T must be the latest *received*, never the "official for d" back-filled |
| IV and Greeks at T | Yes | Computed from quotes with `ts_recv ≤ T` |
| Dealer sign | **No (an assumption in any period)** | S-C1 / S-C2 are fixed conventions. S-F needs signed flow since the last OI print |
| Intraday position changes | Only inferred (S-F) | 0DTE intraday positions invisible |
| Cross-venue completeness | Partial | NQ-relevant gamma spans NQ options + QQQ + NDX; ES spans ES options + SPY + SPX. Missing venues bias GEX |

### 5.2 Limitations of open interest as a dealer-position proxy

1. OI counts contracts, not holders. Long and short are equal by construction.
2. The same strike's OI can mix customer buying and selling, so net dealer exposure can be near zero while naive GEX
   is large.
3. OI is end-of-day and lagged. It misses same-day opening and closing (0DTE).
4. Dealers hedge portfolios across venues and instruments, so per-venue sign conventions misattribute.
5. Model Greeks depend on the IV surface and the revaluation rule (sticky-strike vs sticky-delta), especially near
   expiry.
6. Exercise, assignment and settlement mechanics differ:
   * QQQ: American, physical;
   * SPX: European, cash;
   * CME: options into futures.

---

## 6. Integration points within GMI (no new engine, database or memory)

| Item | Owner | Record and label |
|---|---|---|
| Option definitions, quotes, OI, settlement | **OBS** | `ObservationRecord` subtypes with `available_time` = receipt-based (§5.1); OBSERVED |
| IV, Greeks, implied distributions, IV walls | Deterministic plane (a versioned derivatives-analytics library), stored as **MSE** context (the `vol_level` dimension of ADR-MBIL-001 gains an implied counterpart) | PROXY |
| Dealer-exposure estimates (GEX / DEX / zero-gamma / walls) | **BRE INFERRED-annotation store** (the TPI precedent; GR-07 store separation) | INFERRED; convention id in the record |
| Wall-touch events (A, B, C) | **BRE detector registry** (versioned detectors, truncation harness) | OBSERVED event of an INFERRED / PROXY level |
| Market-implied distribution as a **benchmark** for Aurum volatility forecasts | **PIE** (baseline only; any Aurum forecasting stays **GMI-3-gated**) | — |
| Findings, negative results, MECH-OPT family | **EME** (registry + findings memory) | Ledger rows |
| New hypotheses from option context | **HDE** drafts (repackaging check vs O1 / O2 / A5 / VE-R1) | PROPOSED |
| Decisions | **DIE**: none. No option-derived action without a validated tier | — |

---

## 7. Staging (each step needs its own authorisation)

| Step | Content | Cost tier | Depends on |
|---|---|---|---|
| OIMSI-0 | Owner supplies the transcript; parameters in §1.4 frozen | £0 | AR-10 |
| OIMSI-E0 | Exploratory H1-D calibration probe on held QQQ data (§4.5) | £0; held data | Authorisation (AR-6) |
| OIMSI-DF | Data-feasibility audit: **cost quotes and free metadata only** (no purchase); verify OI publication timing per stat type; verify SPX / NDX coverage | £0 (quote calls need network and the existing vendor credential) | AR-7 |
| OIMSI-1 | Preregistration of OP-A / OP-B / OP-C with all parameters frozen; synthetic tests of level detectors | £0 | OIMSI-0, OIMSI-DF |
| OIMSI-2 | Purchase multi-year CME options data (per the approved quote and cap) | Paid | Owner approval (GR-15) |
| OIMSI-3 | Single exploratory run 2013–2021 (EXPLORATORY label) | £0 after purchase | OIMSI-1, OIMSI-2 |
| OIMSI-4 | Forward observation of walls and touches (ACI live mode) → forward-independent confirmation of any surviving primary | Live options feed + host | ACI-7 / ACI-8, live options data (paid) |

---

## 8. Cost and infrastructure (order of magnitude; re-quote before approval)

| Item | Estimate [UNVERIFIED until quoted] |
|---|---|
| CME NQ options statistics + definitions, 2013–2021 (~2,250 sessions) | ≈ $200–250 per root at the repository's per-day rates |
| Near-money narrow bbo-1m quotes (for IV and Greeks), same period | ≈ $70–200 per root |
| Total for NQ + ES historical study | **≈ $500–1,000** before any quote. Full-chain quotes would be several times more |
| Storage | Narrow chain about 1–5 GB per root over 9 years (compressed DBN) |
| Compute | IV inversion and Greeks per strike-minute: minutes to hours on one CPU; deterministic |
| Live operation | A real-time CME options feed (paid, vendor not selected) and an always-on host (ACI) |

**Sources:** see `LITERATURE_SEARCH_LOG.md`, entries OB-1 … OB-13. **Full texts were not read for most academic
sources; claims are taken from abstracts and summaries and must be checked before preregistration.**
