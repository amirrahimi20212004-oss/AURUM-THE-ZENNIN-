# TPI Stage II: Frozen Experimental Specification (DESIGN ONLY; frozen before any balance computation; 2026-11-18)

**Authority.** Owner message "AUTHORISATION: TPI STAGE II — DESIGN ONLY". **Execution is not authorised.**

**What this document fixes.** The population, the matching scheme, the balance criteria, the footprint tests T1–T4,
the endpoints, the statistical framework and the data requirements.

**What was computed under it (all outcome-blind).**
* The matching balance, from price bars up to each event's completion and catalogue metadata
  (`matching_balance.py`).
* Synthetic tests of the locked footprint code.

**Not read or computed:** any order-flow file, footprint, forward return or P&L. No frozen event definition is changed.

## 1. Frozen research population

**Unit = episode.** Episodes are the Stage I.5 episodes (`../stage1_5/s15_episodes.parquet`, causal clustering
G = 30 bars, D = 0.5·u30).
* An episode's **index event** is its first PRIMARY row (lowest episode_rank among PRIMARY rows).
* All footprint windows anchor on the index event.

| Population | Definition |
|---|---|
| **Primary** | Episodes whose index event is a FAILED_BREAKOUT at PD / ON / VA / OR30 or a FAILED_ACCEPTANCE at those levels (11,511 episodes) |
| **Secondary** | RECLAIM and FATIGUE_BREAK rows at the same levels, analysed separately (descriptive only) |
| **Excluded** | Displacement / rapid rejection, SESSION and SWING levels. They are never in the primary or secondary populations |
| **Value area** | The canonical TPI VA event is the catalogue `VA_FAILED_BREAKOUT_EPISODE`. The legacy `BV2_VA_PROBE` family (`e1/cme_dev_bv2va_signals.csv`) is a separate family and is never pooled |

## 2. Controls

| Control | Definition | Causal eligibility (known at the control's event bar) |
|---|---|---|
| **C-PLC** (primary control) | Placebo-primary episodes: FAILED_BREAKOUT / FAILED_ACCEPTANCE on Stage I.5 volatility-scaled placebo levels, clustered with the same rule; index = first event | No real PRIMARY/SECONDARY row has its breach bar in [control breach − 30, control event bar] |
| **C-ACC** (accepted-break control, for T2b) | ACCEPTANCE rows at PD / ON / VA / OR30 (is_primary), index = the acceptance bar. The cohort potentially trapped is faders; the exit direction is the acceptance direction | No real primary failure has its event bar in [control breach − 30, control event bar] |

A non-causal sensitivity is pre-declared: also drop controls with any real event in the post window. It is reported
only.

## 3. Matching specification (frozen)

### 3.1 Covariates

All covariates use bars at or before the index event bar. b = breach bar.

| # | Covariate | Definition |
|---|---|---|
| X1 | Pre-breach range | (max h − min l over bars b − 30 … b − 1) / u30 (fewer bars if b < 30; b = 0 → missing → unmatched) |
| X2 | Approach path | side · (c[b − 1] − c[max(b − 31, 0)]) / u30 |
| X3 | Touch history | Touch episodes of the level that start at or after the level's availability and before the breach episode (frozen Stage I touch rule), capped at 3. This removes the OR30 formation-bar artefact found in Stage I.5 |
| X4 | Volatility level | log u30 |
| X5 | Penetration | log(1 + penetration_u30) |
| X6 | Time to completion | log(1 + bars_breach_to_event) |
| X7 | Time of day | Breach minute (0–389) |
| X8 | Year | Calendar year |

**Exact-match keys:**
* segment;
* side;
* event type (FAILED_BREAKOUT / FAILED_ACCEPTANCE; not used for C-ACC);
* level family (real level_type; for placebos, the source family);
* time band (09:30–10:59, 11:00–13:59, 14:00–15:59).

### 3.2 Algorithm

| Step | Rule |
|---|---|
| Standardise | X1, X2, X4–X7 by the pooled (real + control) s.d. within segment |
| Eligible controls | Same exact cell; \|ΔX3\| = 0 (exact touch history); \|Δyear\| ≤ 1; every standardised \|Δ\| ≤ **0.25** |
| Choose | The nearest eligible control by Euclidean distance on the standardised covariates (= Mahalanobis with a diagonal metric). Ties are broken by control id |
| Replacement | With replacement. Control weight = times used. No reuse cap; the Kish effective n of the weights is reported |
| No forced matches | A real episode with no eligible control is **unmatched**. It is reported, never forced |
| C-ACC | Same, but without X5, X6 (definitionally different for accepted breaks) and without the event-type key |

### 3.3 Balance and representativeness criteria (pre-event)

| Criterion | Requirement |
|---|---|
| B1 Mean balance | Weighted \|SMD\| < 0.10 for every covariate X1–X8 |
| B2 Variance balance | Weighted variance ratio in [0.5, 2.0] for every continuous covariate |
| B3 Common support | ≥ 80% of real episodes matched |
| B4 Representativeness | In every subgroup (event type, level family, segment, year, volatility tercile of u30 within segment), the matched share ≥ 0.7 × the overall matched share |
| B5 Contamination | Matched-control contamination (Stage I.5 interval rule) < 10%, overall and by segment; by year reported |

**If B1–B4 cannot be met without violating B4 (representativeness), the recommendation is NO-GO.**

The same criteria are evaluated separately for:
* (a) the full price-level population (feasibility of the scheme);
* (b) the order-flow-covered subset (the only data on which Stage II could currently be executed). A covered episode
  needs ≥ 5 min of continuous order-flow coverage before the breach and ≥ 5 min after the index event.

## 4. Footprint tests (methodology only; NOTHING computed)

**Data, if ever authorised.** CME mbp-1: trades with aggressor side and top of book, `ts_recv` causal ordering. The
Aurum F1/F2 book-validity rules apply: invalid, locked or crossed books are excluded. Code: `footprint.py` (locked;
refuses to read any market file).

**Directions.** The exit direction is −side for failures (trapped breakout buyers sell). For C-ACC it is +side.

**Anchors.**
* **t_cross:** the first trade at or beyond L − 1 tick (exit side) within the index event bar. This is mechanism
  timing.
* **t_f:** the index bar close. This is tradable timing, used for a secondary endpoint.

**Windows.**
* W1 = [anchor, anchor + 60 s];
* W5 = [anchor, anchor + 300 s];
* Baseline B = [breach − 30 min, breach), same session; causal.

**Ordinary-movement model (OMM).**
* **Purpose.** It defines "what ordinary price movement explains".
* **Fit data.** Non-event 60-s windows inside the same coverage. Excluded: ±10 min around any population, control or
  excluded-class TRAP event.
* **Model.** A log-linear (Poisson quasi-likelihood) model of exit-direction aggressive volume on:
  * the window's signed mid change in the exit direction (ticks; bins ≤ −4, −3 … +3, ≥ +4);
  * |mid change|;
  * time band;
  * the log of the session's baseline aggressive rate.
* **Cross-fitting.** By session (5 folds, seed 20261118): an event is never scored by a model fitted on its own
  session.

| Test | Measurement | Contrast | Falsified if |
|---|---|---|---|
| **T1 Existence** | Δ₁ = log((A_exit(W1) + 1) / (Ê_OMM[A_exit \| move, band, baseline] + 1)) | Mean Δ₁ over matched real episodes > 0 | The one-sided upper bound of mean Δ₁ < log 1.10 (excess < 10%) |
| **T2a Specificity vs placebo** | Δ₁(real) − Δ₁(matched C-PLC) | > 0 | Upper bound < log 1.10 |
| **T2b Specificity vs accepted breaks** | Δ₁(real) − Δ₁(matched C-ACC) | > 0 | Upper bound < log 1.10 |
| **T3 Dose-response** | Slope of Δ₁ on log(1 + tv_beyond), controlling log u30, log baseline rate and penetration (real episodes only). Secondary dose: aggressive volume beyond L in [breach, t_f] from trades | Slope > 0 | One-sided upper bound of the slope ≤ 0 |
| **T4 Localisation** | Zones fixed a priori relative to L (upside shown): Z1 [L − 2 ticks, L]; Z2 the breach bar's low ± 2 ticks; Z3 L − 0.5·u30 ± 2 ticks. R = (exit-direction aggressive volume per tick-second spent at zone prices) / (same at non-zone prices traversed), over W5 | Mean log R(real) > mean log R(matched placebo, zones built identically around the placebo level) | Upper bound of the difference ≤ 0 |

**Exclusions** (no imputation):
* coverage gap > 1 s in B or W5;
* invalid-book share > 5% of W5;
* trades with no aggressor side;
* another index anchor within the W5 of an earlier episode in the same session (the earlier one is kept);
* sessions with intra-session contract change (already excluded).

## 5. Endpoints and thresholds

| | Endpoint | Role |
|---|---|---|
| **Primary (one)** | **T1: mean Δ₁ at t_cross, W1, matched covered primary episodes** | Gate |
| Secondary, gated | T2a, T2b (Holm within the pair) → then T3, T4 (Holm within the pair) | Fixed-sequence gatekeeping |
| Secondary, descriptive | S1 impact: log(mid ticks moved per exit contract) vs OMM (two-sided). S2: primary at t_f. S3: minimum best-level size on the hit side in W1 / baseline. S4: share of W1 with spread > 1 tick vs OMM. S5 duration: seconds until the exit rate is < 1.5× OMM. S6: W5 versions. S7: secondary populations | CIs only |

**Thresholds** (a priori; not derived from any data):

| Level | Requirement |
|---|---|
| **Statistically detectable** | Lower confidence bound of mean Δ₁ > 0 at the programme α (§6) |
| **Minimum meaningful footprint** | Point estimate ≥ log 1.25 (≥ 25% excess exit-direction aggressive volume beyond ordinary movement) **and** lower bound ≥ log 1.10, **and** median excess contracts in W5 ≥ 10% of the episode's tv_beyond (the excess must be a non-trivial fraction of the inferred trapped inventory) |
| **"Footprint consistent with forced exits"** | T1 meaningful + T2a or T2b + (T3 or T4) |
| **"Confirmed forced-exit footprint"** | As above **in an independent, never-examined confirmatory sample**. Never on the 175 previously examined episodes |

## 6. Statistical framework

| Item | Rule |
|---|---|
| Dependence | Episodes are units; sessions are clusters. Session-block bootstrap (B = 10,000, seed 20261118; controls re-matched by weight inside each resample). Cross-check: cluster-robust t by session. p = the larger of the two |
| Confidence intervals | Percentile bootstrap: two-sided 95%, and one-sided at the programme α |
| Missing data | No imputation. The exclusion share is reported per reason. If > 20% of matched episodes are excluded, the result is flagged UNRELIABLE. Sensitivity: worst case (excluded real episodes set to Δ₁ = 0, excluded controls to their sample maximum) |
| **Programme-wide multiplicity** | Within-TPI Holm is **not** sufficient. **Programme FWER (Bonferroni) α_prog = 0.05 / (K + 1)**, where K = 72 = registry rows with status beginning "COMPLETED" or "CLOSED (COMPLETED" at freeze (a conservative count of tested hypothesis families). α_prog = 0.000685 one-sided for the primary and for each gated stage. Also reported: Benjamini–Hochberg q across all registered Aurum primary p-values, and the nominal p |
| Exploratory data | Results on the 175 previously examined episodes are reported as **EXPLORATORY**, whatever their p. They cannot consume or claim confirmatory α |

## 7. Power and minimum detectable effect

Computed in `matching_balance.json` → `power`: standardised MDE = (z_{1−α} + z_{0.8}) · SE, using effective n from
the matched and covered counts. It is translated into % excess under assumed per-episode s.d. of Δ₁ ∈ {0.5, 0.8, 1.2}
(the true s.d. is unknown without data).

## 8. Limitations of the 175 previously examined episodes (binding)

1. They lie inside the 20 Stage-A sessions (OFI un-blinded) and the E1 windows (outcome-exposed), so they **cannot
   establish independent confirmation**.
2. With n_eff of about 140–165 (and fewer after matching), they **can only reveal large effects**.
3. Previously examined windows **may never be presented as a fresh holdout**.
4. The E1 windows were selected around BV2-VA probes, so the covered subset is not a random sample of episodes.
5. The 11,511 catalogue episodes are **not** 11,511 order-flow observations. Order flow exists for 175 primary
   episodes (about 1.5%).

## 9. Data requirements for an independent confirmatory study (not requested)

| Item | Requirement |
|---|---|
| Data | Full-RTH CME NQ mbp-1 (trades with aggressor side + top of book), plus mbp-10 if book depletion (S3) is to be confirmatory |
| Sessions | Never-examined sessions: 2010–2016 (independent of all DEV exploration), or the about 950 2017–2021 DEV sessions outside E1 and Stage A |
| Size | Set by the T2a placebo arm (§7 → `power.confirmatory`) |
| Cost | Requires a fresh official quote and owner approval. No purchase here |

## Amendment A1 (2026-11-18; after the frozen matching result, before any order-flow access; outcome-blind)

**Why.**
* The frozen scheme (§3.2) matched 98 / 11,511 real episodes to placebos (support 0.85%), failing B3 and B4.
* Covariate-wise calipers of 0.25 s.d. on six dimensions jointly are too strict for a 2,395-episode control pool.
* The frozen result stands and is reported **as the primary design result**.

**Design-feasibility alternative** (one standard scheme, evaluated once, never tuned):

| Item | Rule |
|---|---|
| Propensity score | Logistic regression per segment of real vs eligible control. Features: standardised X1, X2, X4, X5, X6 (not for C-ACC), X7, X7², X8; dummies for X3 (0–3), level family, time band, side and event type (not for C-ACC). L2 penalty 1.0 on the coefficients, unpenalised intercept |
| Exact keys | segment, side, event type (C-ACC: segment, side) |
| Match | 1:1 nearest neighbour on logit(PS), with replacement, caliper **0.2 × s.d.(logit PS)** within segment (Austin 2011). No forced matches |
| Criteria | B1–B5 as frozen. B1 extends to the level-family and time-band dummies |
| Covered subsets | Score with the full-population model; match covered reals only to covered eligible controls |

A1 can only inform whether a future confirmatory dataset could be matched fairly. It does not relax any execution
criterion.
