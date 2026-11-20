# OIMSI-E1 Design Specification v0.3 (DESIGN ONLY: not preregistered, not frozen, not executed)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner master authorisation, Phase 2 (design only) |
| Supersedes | `OIMSI_E1_DESIGN_PROPOSAL.md` (v0.1, `f68c72c`) and `OIMSI_E1_DESIGN_REVIEW.md` (v0.2 resolutions, `e76fe3d`). Both kept unchanged as records |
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
| Statistic | Δ_X computed on each resample; 95% percentile CI; a two-sided p-value from the centred bootstrap distribution |
| Overlapping events | IV and placebo events on the same date can overlap in time. Overlap is expected and handled by the date clustering. **No event is dropped for overlapping** |
| Effective sample size | n_eff = n / DE, with DE = 1 + (m − 1)·ICC, where m = events per date cluster, and the realised intra-cluster correlation is estimated from Y **after the run** and reported. The design uses assumed ICC values (§7) |
| Multiplicity | Two co-primary contrasts (Δ_P1, Δ_P3), Holm at family-wise α = 0.05, inside programme family MECH-OPT (ledger K recorded). Per-instrument results are secondary |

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

**Minimum detectable effect:**
* Per-event Var(Y) ≈ resolution rate ≈ 0.85. Two-sided; Holm first step α = 0.025; power 0.80.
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
* An observed CI that includes 0 is **INCONCLUSIVE**, never "no effect".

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
| Exploratory | CME NQ / ES options definitions plus 09:40–09:45 near-money quotes (2013–2021); CME ES 1-min futures (not held); NQ 1-min (held, explored) | Needs purchase approval. Definitions quoted at $79.33 (`research/oimsi/quotes/`). Snapshot quotes not yet quotable. **EXPLORATORY label** |
| Confirmation | Forward-independent only (GR-31 / GR-32 draft): ≥ 250 forward sessions per instrument, frozen rule, anchored records | Needs a live feed, hosting and anchoring authorisation. Not authorised |

## 10. Anti-tuning

All parameters in §1–§6 are frozen at preregistration, before any option or outcome data are read. One run.
Secondary analyses never promote a variant.
