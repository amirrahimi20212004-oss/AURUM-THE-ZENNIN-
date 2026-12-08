# TPI Stage I.5: Event Taxonomy and Control Validation, Report (2026-11-18)

**Authority.** Owner message "AUTHORISATION: TPI STAGE I.5 — EVENT TAXONOMY AND CONTROL VALIDATION". Stage II is
**not** authorised.

**Protections kept.**
* No forward return, post-event price analysis, footprint, P&L, purchase or 2022+ data.
* No threshold was tuned.
* No frozen experiment was modified. The Stage I catalogue's content hash was re-verified before use (`dc225a13…`);
  every new classification is in separate derived files.
* R1 was not touched.

**Order of work.** The spec (`STAGE_I5_SPEC.md`), code and 8 synthetic tests were committed **before** any run
(`e1be541`). The only addition after the runs is `stratification_check.py`, an outcome-blind diagnostic (§4.3). It is
labelled as such and is not a frozen Stage II design.

## Answer

> Do we now have a sufficiently distinct, measurable and statistically defensible population of candidate
> trapped-positioning events to justify investigating their forced-exit footprints?

**Partly, which is enough for a CONDITIONAL GO to *design* Stage II. It is not enough to run it.**

| Condition | Status |
|---|---|
| **Distinct** | **Yes.** 17,756 primary rows collapse deterministically and causally into **11,511 primary episodes** in 2,669 sessions |
| **Measurable** | **Yes.** The value-area disagreement is fully explained: two genuinely different constructs, plus a level-measurement difference |
| **Defensible size** | **Yes** at price level: 6,672 and 4,839 primary episodes per segment; n_eff about 2,900–5,700 per segment under assumed clustering |
| **Controlled** | **Not yet.** Volatility-scaled placebos pass the contamination gate (7.9% < 10%). After stratification, two pre-breach covariates remain imbalanced |
| **Footprint-measurable** | Only **175 primary episodes in 74 sessions** have order-flow coverage, and all were previously examined. Any footprint study on held data is exploratory, with power for large effects only |

## 1. Revised taxonomy (`s15_classes.parquet`, joined to the original catalogue by `event_id`)

| research_class | Definition (fixed levels = PD, ON, VA, OR30) | Rows (is_primary) |
|---|---|---|
| **PRIMARY** | FAILED_BREAKOUT and FAILED_ACCEPTANCE at fixed levels | **17,756** |
| **SECONDARY** | RECLAIM (2,178) and FATIGUE_BREAK acceptances (945) at fixed levels | 3,123 |
| CONTROL | ACCEPTANCE_HELD at fixed levels (accepted-breach control) | 1,577 |
| CONTEXT | Other acceptances, REPEATED_TEST at fixed levels | 20,320 |
| CENSORED | Session-end censored at fixed levels | 314 |
| EXCLUDED_CLASS | All SESSION and SWING rows; all displacement / rapid-rejection rows (kept in the catalogue, not deleted) | 120,789 |

* **Coincident duplicates.** 431 primary/secondary rows coincide with a higher-precedence level and are attached to it
  via `cluster_id`.
* **Primary rows by level.** FAILED_BREAKOUT: PD 2,564 · ON 4,262 · VA 2,750 · OR30 4,847. FAILED_ACCEPTANCE: PD 588 ·
  ON 957 · VA 593 · OR30 1,195. By segment: 10,310 (2010–2016) and 7,446 (2017–2021).
* **Exploratory label.** `PREVIOUSLY_EXAMINED_EXPLORATORY_ONLY` is applied to the **238** primary rows with ≥ 5 min
  order-flow coverage before and after (the same 238 as Stage I), and to 37 secondaries.

## 2. Episode clustering (spec §2; `s15_episodes.parquet`, `s15_overlap_edges.parquet`)

**Rule (frozen; parameters re-use existing constants).** Same session and side. The breach falls within **G = 30 bars**
(the failure window) of the episode's last event, and the level lies within **D = 0.5·u30** (the arming distance) of
one of the episode's levels. Assignment is online, so it is causal.

**Verified** (`determinism_check.log`):
* recomputation is identical;
* the result does not depend on input order;
* truncating every session at bar 200 leaves every earlier assignment unchanged.

| | |
|---|---|
| Population (primary + secondary, is_primary) | 20,879 rows |
| **Episodes** | 11,646; **11,511 contain a primary row** |
| Signals per episode | 1: 6,620 (57%) · 2: 2,889 · 3: 1,065 · ≥ 4: 1,072 |
| Most common level mixes | OR30 3,387 · ON 2,501 · VA 1,566 · PD 1,352 · ON+OR30 909 · PD+VA 363 |
| Overlap edges | SAME_EPISODE 6,741 · PARENT_CHILD (reclaim → failed acceptance) 2,171 · SAME_SIDE_OTHER_EPISODE 1,227 · OPPOSITE_SIDE 466 · COINCIDENT_LEVEL 431 |
| Population rows overlapping another population row | 43% (down from 76% in Stage I's all-class TRAP set) |
| Primary episodes concurrent with an excluded-class TRAP row (session/swing extreme, displacement) | **66%** |
| Pre-declared sensitivity (episode counts, not selected) | 8,571 (G60, D1.0) to 14,387 (G15, D0.25); frozen choice 11,646 |

The 66% concurrency is structural: a failed break of an overnight high is often also a session-high event. The placebo
population shows the same property (§4).

## 3. Effective sample size (outcome-blind; ICC is an assumed scenario input)

| | Primary episodes | Sessions | Episodes per session | n_eff (ICC 0.05) | n_eff (ICC 0.20) |
|---|---|---|---|---|---|
| 2010–2016 | 6,672 | 1,547 | 4.31 | 5,724 | 4,013 |
| 2017–2021 | 4,839 | 1,122 | 4.31 | 4,151 | 2,911 |
| All | 11,511 | 2,669 | 4.31 | 9,875 | 6,924 |
| **Order-flow-covered (exploratory only)** | **175** | **74** | — | **164** | **137** |

For the exploratory subset, a one-sided 5% test with 80% power detects about 0.19–0.21 s.d. of a footprint metric at
n_eff 137–164. That is enough only for **large** footprints, and the result could not be confirmatory.

## 4. Volatility-scaled placebo (spec §3; `placebo_events.parquet`, `placebo_report.json`)

### 4.1 Construction and contamination

| | |
|---|---|
| Placebo levels | 14,785 (real fixed levels: 21,232). Each is source ± {1.5, 2.5}·u30, ≥ 1.0·u30 from every real fixed level (verified minimum 1.00), de-duplicated |
| Placebo-primary rows (FAILED_BREAKOUT / FAILED_ACCEPTANCE) | 4,097 (2,046 / 2,051 by segment). 3,251 episodes; 2,988 clean |
| **Interval contamination** (intersects a real primary/secondary row) | **7.9%** (6.8% / 8.9% by segment; worst year 2017 at 14.7%). **Gate < 10%: PASS** |
| ±30-min proximity to a real event (R1-comparable) | 40.7% (R1's 2017–2021 placebo: 60%) |
| Concurrent excluded-class TRAP row | 61.5% (real primary episodes: 66%) |
| Breach at a new session extreme | 46.6% placebo vs 48.7% real |

### 4.2 Comparability (real primary vs placebo-primary; |SMD| < 0.1 required)

| Covariate | Real median | Placebo median | SMD | KS |
|---|---|---|---|---|
| u30 | 11.25 | 12.0 | −0.05 ✓ | 0.05 |
| Pre-breach 30-bar range / u30 | 1.27 | 1.74 | **−0.53 ✗** | 0.23 |
| Penetration / u30 | 0.125 | 0.138 | **−0.15 ✗** | 0.04 |
| Bars breach → event | 1 | 1 | 0.05 ✓ | 0.03 |
| log(1 + tv_beyond) | 6.45 | 6.42 | 0.01 ✓ | 0.02 |
| Breach minute (from 09:30) | 95 | 190 | **−0.47 ✗** | 0.24 |
| Prior-touch count | 1 | 1 | 0.09 ✓ | 0.14 |
| FAILED_ACCEPTANCE share | 18.8% | 17.3% | 0.04 ✓ | 0.01 |
| New session extreme at breach | 48.7% | 46.6% | 0.04 ✓ | 0.02 |

**Event frequency.** Real fixed levels produce **0.84** primary events per level; placebo levels produce **0.28**.
This is **not** evidence of level salience. Placebos sit ≥ 1.5·u30 from levels that are themselves near where price
trades (OR30 is built from the day's price), so price reaches them later (breach minute) and only after larger moves
(pre-breach range). The imbalance is a property of where the placebos are placed.

### 4.3 Can stratification absorb the imbalance? (`stratification_check.json`; diagnostic, outcome-blind)

**Strata.** segment × side × breach hour × pre-breach-range tercile (84 strata). Clean placebos are re-weighted to the
real stratum mix.

| | Raw SMD | Re-weighted SMD (support only) |
|---|---|---|
| Breach minute | −0.52 | **−0.05 ✓** |
| Penetration / u30 | −0.04 | −0.01 ✓ |
| u30 · bars · log tv | −0.05 · 0.10 · 0.06 | 0.04 · 0.06 · 0.03 ✓ |
| Pre-breach range / u30 | −0.45 | **−0.20 ✗** (terciles too coarse) |
| Prior-touch count | 0.08 | **+0.33 ✗** (worsens) |

* **Support.** 85% of real primary rows fall in strata with ≥ 10 clean placebos. The effective placebo weight n is
  1,848.
* **Why prior touches worsen.** Real OR30 levels count their own formation bar as a touch, so within morning strata
  real levels have more prior touches than placebos.
* **Conclusion.** Coarse stratification absorbs time of day, but **not** the approach path or the touch history.
* **What Stage II would need.** A frozen, finer matching design (continuous pre-breach range, touch-count strata, or
  matching to placebos at the same source level type), with balance demonstrated before any footprint data are
  touched.
* **G2: not yet met.**

## 5. Value-area reconciliation (`va_reconcile.json`)

**Validation first.**
* Aurum's engine rebuilt on CME DEV bars reproduced **all 3,311** reference BV2-VA signals (0 missing, 0 extra).
* The recomputed catalogue VA failed breakouts are identical to the catalogue's.
* The end of the factor path (C5) is **identical** to BV2.

**Factor path**, on 955 common sessions (catalogue-only sessions 132; BV2-only 37):

| Step (cumulative) | Events per session | Share matched in BV2 | Share of BV2 matched |
|---|---|---|---|
| C0 catalogue (close-volume profile; 1m; 0.5·u30 arming; episode failure rule) | 1.05 | 26% | **9%** |
| C1 + BV2 uniform-in-range profile | 1.06 | **64%** | 22% |
| C2 + no distance-before-breach (A = 0) | 3.45 | 68% | **59%** |
| C3 + BV2 same-bar completion rule, 1m, every bar | 9.30 | 66% | 99.8% |
| C4 + 5m timeframe | 4.28 | 82% | 100% |
| C5 + BV2 window (09:45–15:00) = BV2 | 3.47 | 100% | 100% |

**One factor at a time from C0** (share matched in BV2 / share of BV2 matched):
* profile 64% / 22%;
* arming 30% / 26%;
* 1m same-bar rule 32% / 50%;
* 5m rule 49% / 49%;
* window 32% / 9%.

**The level itself differs.** Median |ΔVAH| is 7.75 pts and median |ΔVAL| is 6.5 pts (0.25–0.32·u30). The levels
differ by more than 1 tick in 97% of sessions and by more than 0.5·u30 in 43%.

**What drives the 8–9% agreement:**

| Factor | Effect |
|---|---|
| (1) **Volume-profile construction** | Decides *which* events occur. It is the largest single factor in precision (26% → 64%) |
| (2) **Distance-before-breach plus one event per armed approach** | Decides *how many*: about 1 vs about 3.5 per session. It is the largest factor in BV2 coverage (22% → 59%) |
| (3) **Completion rule** | Mostly re-times events: same-bar probe vs close back inside within 30 min before acceptance |
| (4) **Timeframe** | Mostly re-times events |
| (5) **Window** | Minor |

**Recommendation: keep separate families; do not merge.**
* **`BV2_VA_PROBE`** is a bar-level *pattern*: every 5m bar that probes beyond value and closes back inside. It has no
  approach or episode. It is a legacy family: outcome-exposed, and rejected as a strategy.
* **`VA_FAILED_BREAKOUT_EPISODE`** (the catalogue) is an *episode* construct: an armed approach, a breach, then a
  failure before acceptance. It is the one that encodes a trapped cohort, so it is the **canonical TPI definition**.
* **Profile.** Keep the frozen close-volume profile as canonical. Stage II should pre-declare the uniform-in-range
  profile as a robustness variant. The choice is a real measurement uncertainty (about 0.3·u30) and cannot be
  resolved without exact trade-price profiles. Only the 20 full Stage-A sessions could provide those; using them would
  need separate authorisation.

## 6. GO / NO-GO (spec §6 criteria)

| Criterion | Result |
|---|---|
| G1 Distinct | **PASS.** 11,511 primary episodes, deterministic and causal; overlap relationships preserved; 66% excluded-class concurrency reported (matched by placebos at 62%) |
| G2 Controlled | **PARTIAL.** Contamination 7.9% passes. Comparability fails on approach path and touch history; coarse stratification absorbs time of day only |
| G3 Measurable | **PASS.** VA disagreement decomposed and validated end to end; separate families, with a canonical TPI definition |
| G4 Defensible size | **PASS.** ≥ 1,000 primary episodes per segment (6,672 / 4,839) |

**Recommendation: CONDITIONAL GO for a Stage II *design* only. NO-GO for any Stage II execution until conditions
1–2 are met.**
1. **Frozen matching scheme with demonstrated balance.** The Stage II design must freeze a matching scheme (approach
   path, touch history, time of day, side, segment, level type) and **demonstrate |SMD| < 0.1 outcome-blind** before
   any order-flow file is read.
2. **Exploratory status.** The footprint sample on held data is the 175 primary episodes in 74 already-examined
   sessions. It can support only a preregistered **exploratory** existence test (T1) of large footprints. A
   confirmatory footprint study would need new order-flow data (a purchase decision for the owner; not requested).
3. **Program-wide error rates.** Holm families within TPI do not control Aurum's program-wide false-discovery rate.

**Status: Stage I.5 complete. STOPPED. Awaiting authorisation.**
