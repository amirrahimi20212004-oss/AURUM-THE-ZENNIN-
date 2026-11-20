# OIMSI-E1 Design Review: Resolutions to the Six Questions (design only)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Reviews | `research/oimsi/e1/OIMSI_E1_DESIGN_PROPOSAL.md` (`f68c72c`; unchanged) |
| Status | **Design resolutions for owner review.** On approval they become E1 proposal v0.2. Nothing is preregistered, frozen or run. No data accessed |
| Scope reminder | E1 tests **reversal vs continuation after first contact** with an IV wall, **conditional on contact**. It is **not** a containment study. E0's containment figures (QQQ proxy, 107 dates) are not E1 evidence, and E1 never reports containment as a result |

## Q1. Independence of events; multiple events per day

| Level | Resolution |
|---|---|
| Within an instrument-session | **One event at most:** the first wall contact (either side) after 09:45. Later contacts that session (the other wall, re-touches) are not events. They are counted descriptively only |
| Across instruments, same session | NQ and ES contacts on the same day are strongly dependent (common index moves). **The session date is the cluster.** Inference: a session-clustered conditional logit, plus a week-block bootstrap (B = 10,000) resampling whole weeks so that both instruments move together |
| Across days | Volatility clustering creates serial dependence, which the week blocks absorb. A secondary run uses month blocks as sensitivity |
| IV wall vs placebo in the same session | Paired by session (same date, instrument, issue time). **Both** wall types can produce an event on the same day. The paired analysis uses sessions in which both are contacted. The unpaired analysis uses every contact, with session clustering |
| Primary unit | **Pooled NQ + ES with instrument fixed effects, clustered by date.** Per-instrument estimates are secondary |

## Q2. Classification of edge cases

| Case | Definition | Class | Treatment |
|---|---|---|---|
| Both walls in the contact bar | One 1-minute bar's high ≥ U **and** low ≤ L | AMBIGUOUS_CONTACT | Excluded; counted per year |
| Both barriers in one outcome bar | A bar after entry contains both P_ref − R and P_ref + R | AMBIGUOUS_OUTCOME | Excluded from the primary. **Bounds reported**: all-reversal vs all-continuation |
| Entry bar already beyond a barrier | Impossible by construction (barriers are relative to the entry price, the open of the next bar) | — | — |
| No barrier reached within H | Neither ±R within H (60 min or to 15:59) | NO_RESOLUTION (censored) | Excluded from the primary, which is **conditional on resolution**. Reported as a share. **Secondary:** a three-way multinomial (reversal / continuation / no resolution), and the sign of the H-terminal return |
| Contact after 15:29 | — | Not an event | Counted |
| No contact all session | — | Not an event | Counted. It is the containment share, reported only as context, never as a result |

**Primary estimand:** P(reversal | first contact, resolved within H).
**Always reported alongside it:** the resolution rate, the ambiguity rates and the bounds.

## Q3. Matching placebo walls to options-derived walls

| Placebo | Construction | Matches | Role |
|---|---|---|---|
| **P1 (primary)** | The same session, instrument, issue time (09:45), k and window. Volatility is a **non-option** forecast of 09:45–16:00 variance, frozen at preregistration: HAR on as-of 5-minute realised variance (the MMF T2 HAR form, re-anchored to 09:45). Same contact, outcome and horizon rules | Everything except the volatility source | Is the **option-implied** level special, beyond a good volatility estimate? |
| P2 | Time-shift: the IV wall's *distance in σ_HAR units* applied to a randomly drawn eligible session in the same vol tercile and year (seed fixed) | Distance, regime, year | Is it about that day's options, or the distance alone? |
| P3 | Level jitter: the IV wall distance × u, u ~ Uniform{0.80, 0.85, …, 1.20} \ {1.00}, same session (seed fixed) | Same session and side | Level specificity: is the exact IV level special versus nearby levels? |

Placebos are computed point-in-time with the same availability rules (ACI TIMESTAMP_SPEC). No placebo parameter is
chosen after seeing outcomes.

## Q4. Sample-size assumptions (explicit)

| Assumption | Value | Basis / risk |
|---|---|---|
| Eligible sessions per instrument, 2013–2021 | ≈ 2,000 after roll windows, early closes and missing-options days, and **excluding the 107 E0 dates** | Calendar arithmetic (≈ 2,265 sessions); **[UNVERIFIED]** until definitions are inspected |
| Contact rate (k = 1) | 0.40–0.50 per session | E0 descriptive only (QQQ proxy, 10:01, Fridays). **Weak basis**: NQ / ES options, a 09:45 issue and longer-dated expiries may differ |
| Resolved within H | 0.80–0.90 of contacts | Assumption; **unverified** |
| Unambiguous | ≥ 0.97 of resolved | Assumption |
| Events per instrument | ≈ 2,000 × 0.45 × 0.85 × 0.97 ≈ **740** | Product of the above |
| NQ–ES same-day outcome correlation ρ | 0.7 (assumed) | Design effect 1 + ρ |
| Effective pooled events per wall type | ≈ 2 × 740 / 1.7 ≈ **870** | — |

## Q5. Minimum detectable effect (design target)

* Two-sided, power 0.80; outcome variance ≈ p(1 − p) ≈ 0.25; n_eff ≈ 870 per wall type.
* The comparison is IV vs P1, treated as independent arms. This is conservative, because pairing reduces variance.

| α | MDE |
|---|---|
| 0.05 | (1.96 + 0.84) · √(2 · 0.25 / 870) ≈ **6.7 percentage points** |
| 0.05 / 3 (Holm first step, three primaries in family MECH-OPT) | (2.39 + 0.84) · 0.024 ≈ **7.7 pp** |

**E1 is therefore designed to detect a difference in reversal probability of about 7–8 pp or more** (for example
0.50 vs 0.58). Smaller true effects will usually yield INCONCLUSIVE, not NEGATIVE, and the confidence interval is
reported either way.

**Economic context only (not a target).** With symmetric ±0.25 EM barriers, 7.5 pp corresponds to a gross ≈ 0.04
EM per event before costs.

## Q6. Expiry days, overnight gaps, missing options observations, intraday volatility regimes

| Factor | Resolution |
|---|---|
| **Expiry days** (same-day expiry: Fridays; Mon / Wed weeklies from their listing dates; monthly / quarterly) | v_W = v_E directly (no share scaling). An `expiry_today` indicator is a covariate in the primary and a stratum in the secondary. Quarterly-expiry Fridays inside roll windows are excluded by the roll rule |
| **Non-expiry days** | v_W = v_E · s, where s is the as-of intraday share (proposal §1). The estimation error in s is a known limitation. Robustness: expiry-day-only results |
| **Overnight gaps** | Walls are centred on the 09:45 forward, so a gap never places price beyond a wall at issue. The as-of overnight gap (prior 16:00 → 09:30) in σ units is a covariate. Days with a gap > 3σ (as-of) are flagged and run as a sensitivity |
| **Missing / stale options observations** | A strike is used only if two-sided, its spread ≤ 25% of mid, and its last update ≤ 5 minutes before 09:45. A day with fewer than 5 usable OTM strikes per side is NOT_ASSESSABLE (excluded, counted by year and instrument). Missingness is compared on **pre-issue covariates only** (gap, as-of volatility, weekday); outcomes are never used to judge missingness |
| **Intraday volatility regimes** | Pre-issue measures only: (a) the session-level as-of vol tercile (`mr1/conditions.py`); (b) 09:30–09:45 realised variance relative to its as-of 60-session median. Used as covariates; strata are descriptive (≥ 100 events per cell, else NOT_ASSESSABLE). **No SUI-2 states until B1–B4** |
| **Scheduled events** | FOMC / CPI / NFP days flagged (calendar sources need approval). Primary includes them with an indicator; secondary excludes them |

## Unchanged

* The k, R, H, issue-time and expiry rules of the proposal.
* No tuning.
* Forward-independent confirmation only.
* No trading or predictive-value claim from the exploratory stage.
