# OIMSI-E1 Design Specification v0.4 (DESIGN ONLY: not preregistered, not frozen, not executed)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner Phase 8 directions A11 (common vocabulary) and A13 (Option E with the preregistered paired-estimator direction, subject to statistical specification review); Phase 8 §D (design only) |
| Supersedes | v0.3 (`OIMSI_E1_DESIGN_SPEC_v0_3.md`, `b60c0d5` / `763d2af`; sha256 `4e40a4ac…35d9a7`), kept unchanged as a record. v0.1 and v0.2 also kept |
| Changes from v0.3 | §5 inference and paired estimator (exploratory screening wording); §7 planning quantities and terminology; §9 stage split; **new §11** (confirmatory stage: estimator, alpha, sizing, horizon) and **new §12** (statistical specification review). §1–§4, §6, §8, §10 are unchanged from v0.3 |
| Stage status | **Exploratory stage** (historical 2013–2021): no alpha; screening only. **Confirmatory stage**: a separate future study with its own ID, not authorised. No options data purchased, no data accessed, nothing executed |
| Question | Does **first contact** with an options-implied expected-move boundary carry **incremental information about reversal versus continuation**? |
| Not the question | Containment. E0 (`research/oimsi/e0/`; QQQ options applied to NQ futures; 107 dates; descriptive) measured containment. **E0 is not evidence for E1.** The E0 dates are excluded from E1 |
| Data | None accessed. Required data are listed in §9 and need separate authorisation and purchase approval |

## 1. Walls

**Instruments and sessions:**
* NQ and ES front futures, frozen calendar-front roll (`research/joint/jdata.py`).
* CME options on the same future.
* RTH 09:30–16:00 ET.
* Excluded sessions:
  * roll windows (`research/forecasting/mmf_data.py` `roll_window`);
  * early closes;
  * the 107 E0 dates.

**Issue time:** 09:45 ET (one fixed time; walls are not recalculated in the primary analysis).

**Quotes:**
* For each strike, the last two-sided BBO with `ts_recv` in [09:40, 09:45].
* Usable only if spread ≤ 25% of mid and the last update is ≤ 5 minutes old.
* Fewer than 5 usable out-of-the-money (OTM) strikes per side → the session is NOT_ASSESSABLE.

**Calculation:**

| Step | Rule |
|---|---|
| Forward F | Median of put–call-parity forwards on the 3 most liquid near-money strikes |
| Expiry | The nearest expiry whose last trading time is ≥ 16:00 ET today |
| v_E | Model-free (VIX-style) total variance to that expiry, from strikes within ±10% of F |
| v_W (09:45 → 16:00) | Same-day expiry: v_E. Otherwise v_E · s, where s = the as-of share of an expiry horizon's variance falling in 09:45–16:00, estimated from the trailing 60 eligible sessions (data before today only) |
| Walls | U = F·exp(+k√v_W), L = F·exp(−k√v_W). Primary k = 1 (the "expected move" convention); secondary k = 1.645. **Predeclared; never tuned** |
| Expected-move unit | EM = U − F (upper side) or F − L (lower side) |
| Labels | F, v_W, walls: PROXY. Touches: OBSERVED events of PROXY levels |

## 2. Events

| Term | Definition |
|---|---|
| Eligible session | Not excluded (§1); options assessable; 1-min bars complete in 09:45–16:00 (≤ 5 flat-filled minutes) |
| Contact search window | Bars starting 09:46 … **14:59**, so every primary event has a full 60-minute horizon inside RTH |
| First contact | The first bar in the window with high ≥ U or low ≤ L. **At most one event per instrument per session per wall type** |
| AMBIGUOUS_CONTACT | The first contact bar reaches both U and L. Excluded and counted |
| Entry | P_ref = the open of the bar after the contact bar (causal) |
| Horizon | H = 60 minutes from entry (primary) |
| Barriers | Fade side: P_ref ∓ R toward F. Continuation side: P_ref ± R beyond the wall. R = 0.25 EM |

## 3. Outcomes (all eligible contacts are classified)

| Outcome | Definition | Code |
|---|---|---|
| REVERSAL | The fade barrier is reached first within H | Y = +1 |
| CONTINUATION | The continuation barrier is reached first within H | Y = −1 |
| UNRESOLVED (administrative censoring at H) | Neither barrier within H | Y = 0 |
| AMBIGUOUS_OUTCOME | Both barriers inside one 1-minute bar (the order is unobservable) | Y = 0 in the primary point estimate (symmetric under the null); **bounds** with Y = +1 and Y = −1 |
| INVALID_PATH | More than 5 flat-filled minutes in [entry, entry + H] | Excluded; counted; compared on pre-contact covariates |

**Excursions:**
* MFE: the maximum fade-direction excursion from P_ref over H, in EM units.
* MAE: the maximum continuation-direction excursion from P_ref over H, in EM units.
* Time to resolution (minutes; censored at H).
* Terminal fade return over H, in EM units.

## 4. Estimands

| Role | Estimand | Why |
|---|---|---|
| **Primary** | **D(H) = CIF_rev(H) − CIF_cont(H) = E[Y]** over **all eligible contacts**. CIF is a cumulative incidence (competing risks) of the first barrier reached within H | Defined on the full contact set, so it does not condition on resolution. With symmetric barriers and no drift, D(H) = 0 **whatever the resolution rate**. Differences in resolution rate between wall types (they differ in distance and timing) therefore cannot by themselves create a difference |
| Contrast tested | Δ_X = D_IV(H) − D_X(H), for placebo X ∈ {P1, P3} (§6) | Incremental information over a realised-volatility wall (P1) and over nearby levels (P3) |
| Reported with it | Resolution rate ρ_W = P(Y ≠ 0) per wall type; P(rev \| resolved) = CIF_rev / (CIF_rev + CIF_cont); **bounds** for P(rev \| resolved), with unresolved counted as all-continuation and as all-reversal: [CIF_rev, CIF_rev + U]; ambiguous-outcome bounds | Transparency about censoring; the conditional figure is never the headline |
| Secondary | The terminal fade return over H (unconditional, continuous); MFE / MAE distributions; time-to-resolution survival curves (Aalen–Johansen); D(H) at H ∈ {30, 120} minutes (each with its own full-horizon eligibility: contacts ≤ 15:29 and ≤ 13:59 respectively); R ∈ {0.15, 0.35} EM | Sensitivity to horizon and barrier choice. **Never used to select** |

## 5. Dependence and inference

| Item | Rule |
|---|---|
| Event unit | (instrument, session, wall type) |
| Clusters | **Session date**: NQ, ES and all wall types on a date form one cluster |
| Bootstrap | **Week-block bootstrap**: resample Monday-aligned calendar weeks with replacement; whole weeks carry every instrument and wall type together; B = 10,000; seed fixed at preregistration |
| Point estimator (paired) | For wall type W and date d: n_W,d = eligible contacts, S_W,d = Σ Y. D̂_W = Σ_d S_W,d / N_W with N_W = Σ_d n_W,d (ratio estimator over all eligible dates). **Δ̂_X = D̂_IV − D̂_X on the same set of eligible dates.** This is the v0.3 estimator, now stated explicitly |
| Paired variance (planning and cross-check) | Per-date influence values a_d = (S_IV,d − D̂_IV·n_IV,d) / N_IV and b_d = (S_X,d − D̂_X·n_X,d) / N_X, summed to Monday-aligned weeks (A_w, B_w). Var̂(Δ̂_X) = (B/(B − 1))·Σ_w (A_w − B_w)², over B weeks. The pairing correlation **ĉ_X = corr_w(A_w, B_w)** is estimated and reported, never assumed |
| Statistic | Δ̂_X computed on each resample; 95% percentile CI; a two-sided p-value from the centred bootstrap distribution, labelled **"exploratory, unadjusted"**. Because whole weeks carry both wall types, the bootstrap is paired by construction; the linearised paired SE is reported beside it |
| Overlapping events | IV and placebo events on the same date can overlap in time. Overlap is expected and handled by the date clustering. **No event is dropped for overlapping** |
| Effective sample size | n_eff = n / DE, with DE = 1 + (m − 1)·ICC, where m = events per date cluster, and the realised intra-cluster correlation is estimated from Y **after the run** and reported. The design uses assumed ICC values (§7) |
| Multiplicity (exploratory stage) | Two co-primary contrasts (Δ_P1, Δ_P3), each reported with a 95% week-block CI and an unadjusted two-sided p-value labelled "exploratory, unadjusted". **Predeclared screening rule:** Holm at family-wise 0.05 across the two contrasts. Passing the screen generates a hypothesis for forward confirmation (§11); **it is not a significance claim.** Programme family MECH-OPT; ledger K recorded. Per-instrument results are secondary |
| Verdicts (exploratory stage) | **EXPLORATORY_SIGNAL** (the screen passes for that contrast); **NO_EXPLORATORY_SIGNAL** (the screen fails; not evidence of no effect); **INCONCLUSIVE** (§7 run conditions, including NOT_RUN / INCONCLUSIVE-BY-DESIGN) |

## 6. Placebo walls

| Placebo | Construction (point-in-time; same issue time, k, R, H and rules) | What it can establish | What it cannot |
|---|---|---|---|
| **P1 (co-primary)** | Same session and instrument. √v from a frozen HAR forecast of 09:45–16:00 variance (daily / weekly / monthly components on 5-minute RV, expanding window of prior sessions only) | Whether option-implied information adds to a realised-volatility wall of the same nominal width | Distance differs systematically (implied volatility is usually above realised), so contact time and momentum differ. Hence P3 |
| **P3 (co-primary)** | Same session and instrument. Walls at u × the IV distance, u drawn from {0.80, 0.85, 0.90, 0.95, 1.05, 1.10, 1.15, 1.20}. One draw per session, seeded by hash(instrument, date, preregistration seed) | **Level specificity**: whether the exact options-implied level is special versus nearby levels. This tests the creator's "reversal zone" claim most directly | Whether option information adds to realised volatility (that is P1) |
| P2 (secondary) | The IV distance, in σ_HAR units, applied to a different eligible session (same instrument, year and as-of volatility tercile; seeded draw) | Whether outcomes depend on that day's option information rather than on the distance alone | It uses different days and paths, so it is weak. Descriptive only |

## 7. Power and sample-size assumptions (all **assumptions, not observations**)

| Assumption | Value used | Basis |
|---|---|---|
| Eligible sessions per instrument (2013–2021, after exclusions) | ≈ 2,000 | Calendar arithmetic |
| Contact rate per session (k = 1, 09:46–14:59) | 0.40 (0.30–0.50) | E0 gave about 0.47 over 10:01–16:00 for QQQ, a different instrument and window. Lowered for the shorter window. **Unverified** |
| Resolution rate within 60 minutes | 0.85 (0.75–0.90) | Assumption |
| Baseline P(rev \| resolved) | 0.50 (martingale) | Theory. Microstructure may move it, which is why the comparison is against placebos |
| NQ–ES intra-date correlation of Y | 0.7 (0.5–0.9) | Assumption (the indices co-move strongly intraday) |
| Events per instrument and wall type | ≈ 2,000 × 0.40 ≈ 800 | — |
| n_eff pooled per wall type | 2 × 800 / 1.7 ≈ **940** | — |

**Minimum detectable effect (exploratory screening precision; not a confirmatory test):**
* The n_eff target is set so that a true δ of 7.7 pp would pass the screening rule (Holm first step 0.025,
  two-sided) with probability 0.80. This is a precision and screening target, not a confirmatory test.
* Per-event Var(Y) ≈ resolution rate ≈ 0.85. Two-sided; screening threshold at the Holm first step 0.025; power 0.80.
* Unpaired: SE(Δ) = √(2 · 0.85 / n_eff). With n_eff = 940, SE = 0.0425 and MDE(Δ) = (2.24 + 0.84) · 0.0425 ≈ **0.131**.
* A shift δ in P(rev | resolved) gives D ≈ 2 · 0.85 · δ, so **δ_MDE ≈ 7.7 percentage points**.
* With positive pairing correlation c between IV and P3 outcomes on the same date (likely, since the levels are
  near), SE falls by a factor √(1 − c). For c = 0.5, δ_MDE ≈ 5.5 pp. **c is unknown; it is reported, not assumed in
  the decision rule.**

**Consequences of smaller samples:**

| n_eff per wall type | δ_MDE (unpaired) |
|---|---|
| 1,500 | 6.1 pp |
| 940 | 7.7 pp |
| 600 | 9.7 pp |
| 400 | 11.8 pp |

**Run conditions:**
* If n_eff < 600 is projected **before outcomes are read**, from counts of eligible contacts only, the run is
  **NOT_RUN / INCONCLUSIVE-BY-DESIGN**.
* An observed CI that includes 0 is **NO_EXPLORATORY_SIGNAL**, never "no effect". (v0.3 used INCONCLUSIVE here; the
  v0.4 verdict set is EXPLORATORY_SIGNAL / NO_EXPLORATORY_SIGNAL / INCONCLUSIVE, and INCONCLUSIVE is reserved for the
  NOT_RUN case and insufficient samples.)
* No exploratory output may use the words "significant", "confirmed", "supported" or "edge".

## 8. Controls (pre-contact information only; no SUI-2 states)

| Control | Treatment |
|---|---|
| Expiry days | Indicator (same-day expiry vs not; monthly / quarterly) as a covariate. Expiry-only and non-expiry results reported as secondary |
| Overnight gap | As-of gap (prior 16:00 → 09:30) in σ units as a covariate. Days with \|gap\| > 3σ: sensitivity exclusion |
| Missing options observations | NOT_ASSESSABLE sessions excluded and counted by year and instrument. Balance check on pre-issue covariates only |
| Quote quality | Spread ≤ 25% of mid and age ≤ 5 minutes per strike. The median relative spread of used strikes is a covariate |
| Pre-09:45 volatility regime | As-of session vol tercile (`mr1/conditions.py`) and 09:30–09:45 RV relative to its 60-session median. Covariates; strata descriptive (≥ 100 events per cell) |
| Intraday time | Contact-time bucket (09:46–11:00 / 11:00–13:00 / 13:00–14:59). P3 is matched by construction. For P1, a post-stratification sensitivity reweights placebo events to the IV contact-time distribution |
| Transaction costs (secondary) | Fade simulation: entry at P_ref + 1 tick + half the typical spread; exit at the barrier or H with the same costs; NQ / ES $4.50 RT; stress +1 tick per side; AMBIGUOUS_OUTCOME resolved against the trade. Net expectancy reported in EM and USD, with CI. **Not a trading claim (GR-22)** |

## 9. Data, sample periods and confirmation

| Stage | Data | Status |
|---|---|---|
| Exploratory (this study) | CME NQ / ES options definitions plus 09:40–09:45 near-money quotes (2013–2021); CME ES 1-min futures (not held); NQ 1-min (held, explored) | Needs purchase approval. Definitions quoted at $79.33 (`research/oimsi/quotes/`). Snapshot quotes not yet quotable. **EXPLORATORY tier: no alpha, screening only** |
| Confirmation (a separate future study, §11) | Forward-independent only (GR-31 / GR-32 draft). The number of forward sessions is **computed at registration** from the α_s allocated under GR-33, the fixed target δ_C and the realised exploratory design quantities (§11). It is stated with its expected calendar duration. **The v0.3 figure "≥ 250 forward sessions" is withdrawn: at 250 sessions only effects of about 28 pp are detectable** | Needs a live feed, hosting, GR-31 / GR-32 ratification and anchoring authorisation. Not authorised |

## 10. Anti-tuning

All parameters in §1–§6 are frozen at preregistration, before any option or outcome data are read. One run.
Secondary analyses never promote a variant.

## 11. Confirmatory stage (a separate future study; Option E with the paired estimator C(i))

### 11.1 Entry condition and hypotheses

* A confirmatory study is designed only if at least one contrast gives **EXPLORATORY_SIGNAL**.
* Its hypotheses are the contrasts that passed (m = 1 or 2). Their definitions (§1–§6) are exactly those frozen for
  the exploratory study. A definition changed after the exploratory results is a new hypothesis, which needs its own
  generation; it cannot enter this confirmation.
* The confirmatory study has its **own study ID**, its own preregistration and freeze record, and uses
  **forward-independent sessions only**. Exploratory (2013–2021) data are never pooled with it (GR-12).

### 11.2 Estimand and estimator

* Estimand: Δ_X = D_IV(H) − D_X(H) (§4), unchanged.
* Estimator: the paired ratio estimator Δ̂_X of §5 on the confirmatory sessions.
* **Primary test:** two-sided Wald test of Δ_X = 0, using the linearised paired week-cluster SE of §5. At the small
  tail probabilities used for confirmation (≈ 0.001–0.008), a percentile bootstrap with B = 10,000 resolves the tail
  poorly. The week-block bootstrap CI is reported beside the Wald result as a cross-check, never as a substitute.
* ĉ_X is reported. It is not an input to the test: the test's SE is estimated directly from the paired data.

### 11.3 Alpha allocation (GR-33 Option T)

| Item | Rule |
|---|---|
| Allocation | α_s = pool_k / 3, fixed at registration, before any forward outcome is accessed. Base pool 0.0125 → α_s = 0.004167. Maximum, if registered in Q4 with no confirmatory spending earlier that year: pool 0.05 → α_s = 0.0167 |
| Within the study | Holm across the m confirmatory contrasts at α_s. First step α_s / m |
| Spending | α_s counts as spent at the first access to forward outcome data |
| Looks | **One final analysis.** No interim efficacy look. Data-quality monitoring from counts of eligible contacts only (no outcomes) is permitted |
| Error bound | Per calendar year (GR-33.L). No lifetime bound is claimed |
| Not used | A designated full-year allocation (Phase 7 option A3) is **not** available: the clause it needs was not adopted |

### 11.4 Sizing rule

With δ_C the target effect, α_h = α_s / m the Holm first step, and power 0.80:

  **S_C = DE · (1 − c) · (z_{1 − α_h/2} + z_{0.80})² / (4 · κ · π · δ_C²)** sessions per instrument,

where κ is the contact rate per session per wall type, π the resolution rate (π = Var(Y) under the null), DE the NQ–ES
design effect and c the pairing correlation. (Derivation: D_C = 2πδ_C; SE² = 2π(1 − c) / n_eff; n_eff = 2κS / DE.
Check: κ = 0.40, π = 0.85, DE = 1.7, c = 0, α_h = 0.025 gives S = 2,004, i.e. n_eff = 943, matching §7.)

| Quantity | Value used for sizing | Source |
|---|---|---|
| δ_C | **7.7 pp, fixed now** | The design target of §7. **Not** taken from the exploratory estimate, which would inherit the winner's curse |
| κ, π | One-sided 80% **lower** bounds from the exploratory data (the smaller of NQ and ES for κ) | Exploratory study, outcome-neutral counts for κ; π from resolution counts |
| DE | 1 + one-sided 80% **upper** bound of the realised NQ–ES ICC | Exploratory study |
| c | One-sided 80% **lower** bound of ĉ_X (the smallest over the confirmatory contrasts); not floored at 0 | Exploratory study |
| Sessions per year | 222 (v0.3 implies ≈ 2,000 eligible sessions over 9 years), with 235 as the optimistic case | §7 calendar arithmetic |

### 11.5 Realistic confirmation horizon (v0.3 central values κ = 0.40, π = 0.85, DE = 1.7; δ_C = 7.7 pp)

Sessions per instrument (years at 235 / 222 sessions per year):

| Allocation | m | c = 0 | c = 0.3 | c = 0.5 | c = 0.7 |
|---|---|---|---|---|---|
| Base α_s = 0.004167 | 2 | 3,239 (13.8 / 14.6) | 2,267 (9.6 / 10.2) | 1,620 (6.9 / 7.3) | 972 (4.1 / 4.4) |
| Base α_s = 0.004167 | 1 | 2,897 (12.3 / 13.0) | 2,028 (8.6 / 9.1) | 1,448 (6.2 / 6.5) | 869 (3.7 / 3.9) |
| Maximum α_s = 0.0167 | 2 | 2,553 (10.9 / 11.5) | 1,787 (7.6 / 8.1) | 1,277 (5.4 / 5.8) | 766 (3.3 / 3.5) |
| Maximum α_s = 0.0167 | 1 | 2,207 (9.4 / 9.9) | 1,545 (6.6 / 7.0) | 1,104 (4.7 / 5.0) | 662 (2.8 / 3.0) |

**Planning statement.**
* c is unknown until the exploratory run.
* The planning horizon is therefore stated at c = 0: **about 11–15 years per instrument**.
* It falls to about 3–7 years only if a large pairing correlation is observed.
* These figures rest on the unverified §7 assumptions. They are recomputed from the realised exploratory quantities
  at registration.

### 11.6 Run conditions and verdicts (confirmatory)

* The registration states S_C, the expected calendar duration and a **maximum calendar time** (proposed:
  1.25 × S_C / 222 years).
* If accrual cannot reach S_C within that time, the study ends **NOT_RUN / INCONCLUSIVE-BY-DESIGN** without
  reading outcomes.
* Verdicts:
  * **CONFIRMED**: "H0 rejected at α_s = x (GR-33 allocation y; Holm within study)". This is the only wording that
    is a formal significance claim.
  * **NOT_CONFIRMED**: reported with its CI; not evidence of no effect.
  * **INCONCLUSIVE**: accrual or quality failure.
* A CONFIRMED verdict is not a trading claim and authorises nothing (GR-22).

### 11.7 Prerequisites (none authorised)

1. GR-31 and GR-32 ratified, and an anchoring authorisation. Self-attested time is insufficient for
   FORWARD_INDEPENDENT records.
2. A forward options-and-futures feed and hosting.
3. A confirmatory preregistration and freeze, with the α_s allocation entered in the ledger.

## 12. Statistical specification review (Phase 8, direction A13)

**Resolved in this version:**

| Item | Resolution | Section |
|---|---|---|
| Exact estimator | The paired ratio estimator Δ̂_X, with linearised paired week-cluster variance and ĉ reported | §5, §11.2 |
| Power assumptions | Conservative one-sided 80% bounds from the exploratory study; δ_C fixed at 7.7 pp | §11.4 |
| Alpha allocation | GR-33 Option T: α_s = pool / 3 at registration; Holm within the study; one look | §11.3 |
| Realistic horizon | Tabled, with the planning figure stated at c = 0 | §11.5 |

**Findings of the review:**
* **R-a. Pairing is already in the v0.3 inference.** v0.3's week-block bootstrap resamples whole weeks carrying all
  wall types, so its inference was already paired. Only v0.3's MDE used the unpaired formula. C(i) therefore does not
  change the point estimator. It makes the pairing explicit in the variance, the reporting and the sizing.
* **R-b. Sizing target (a refinement of the Phase 7 K-9 text).** Phase 7 described confirmation as "sized from a
  shrunk exploratory estimate". v0.4 instead sizes on the fixed δ_C and uses the exploratory data only for the design
  quantities (κ, π, DE, c). This avoids the winner's curse without needing a shrinkage model. **Owner confirmation
  required.**

**Open items (to be resolved before any preregistration freeze):**

| ID | Question | Proposal |
|---|---|---|
| R-1 | Bound level for the design quantities | One-sided 80% |
| R-2 | Whether ĉ, κ and the ICC from 2013–2021 transfer to the forward period | Recompute at registration; report the sensitivity at c = 0 |
| R-3 | Whether one passing contrast (m = 1) suffices for the scientific claim "incremental information" | The claim is stated per contrast; the owner decides whether both are required |
| R-4 | Confirmatory primary test | Wald with the linearised paired SE (§11.2) |
| R-5 | AMBIGUOUS_OUTCOME bounds in the confirmatory stage | Report both bounds; the verdict uses the primary Y = 0 coding |
| R-6 | Maximum calendar time | 1.25 × S_C / 222 years |
| R-7 | δ_C = 7.7 pp as the minimum effect of interest | Keep; any other value needs a stated scientific rationale before exploratory results are seen |
