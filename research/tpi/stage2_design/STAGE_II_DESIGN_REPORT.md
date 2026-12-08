# TPI Stage II: Design Report and GO/NO-GO (DESIGN ONLY; 2026-11-18)

**Authority.** Owner message "AUTHORISATION: TPI STAGE II — DESIGN ONLY". **Execution is not authorised and was not
performed.**

**Not read or computed:** any order-flow file, footprint, forward return or P&L. No 2022+ data. No purchase. No
frozen event definition changed.

**Order of work.**
1. The frozen spec, matching code, locked footprint code and tests were committed (`bcd87c7`) **before** any balance
   computation.
2. The frozen matching ran once.
3. Amendment A1 (one standard propensity-score scheme) was committed (`edee1bc`) before it ran.
4. Every computation used pre-event price information and coverage metadata only.

## Answer

> Can we design a fair experiment that isolates evidence of trapped participants' forced exits from ordinary
> volatility, momentum and structural price behaviour?

**On paper, yes. With the controls and data available now, no.** Recommendation: **NO-GO for Stage II execution.**

* **The design.** `STAGE_II_SPEC.md` specifies a fair experiment:
  * a frozen episode population;
  * causal control eligibility;
  * an ordinary-movement model that conditions on the realised price move;
  * the T1 → T2 → T3/T4 gatekeeping;
  * programme-wide α;
  * evidence tiers that forbid the label "confirmed forced exit" on previously examined data.
* **It fails at the step that matters.** The step is isolating trap-specific behaviour from ordinary price behaviour
  (T2):

| Problem | Evidence |
|---|---|
| (1) Placebo controls are too few and differ in approach path | No tested scheme balances them |
| (2) Accepted-break controls are contaminated | 72–84% overlap real failures in time |
| (3) The order-flow data held has almost no controls | 24 eligible placebo and 15 eligible accepted-break controls in coverage |
| (4) A powered confirmatory T2 needs more data than exists | About 900–9,700 full order-flow sessions, against about 2,700 RTH sessions in 2010–2021 |

## 1. Frozen experimental specification (deliverable 1)

`STAGE_II_SPEC.md`, §1–§9 plus Amendment A1, covers:
* population: episodes, with the first primary row as the index event;
* the BV2-VA legacy family kept separate;
* controls C-PLC and C-ACC with causal eligibility;
* covariates X1–X8 (pre-completion only);
* matching and the balance criteria B1–B5;
* the T1–T4 methodology, windows, baselines, exclusions and falsification;
* the endpoints;
* the statistics and programme-wide α;
* binding limitations;
* confirmatory data requirements.

**Locked code.**
* `footprint.py` implements every T1–T4 measurement as a pure function. Its loader refuses to open any order-flow
  file (no approval file exists).
* `matching.py` implements the frozen matching.
* 11 synthetic tests pass (`tests_pre_A1.log`).

## 2–3. Matching specification and pre-event balance criteria (deliverables 2, 3)

**Units** (`matching_balance.json`):

| Unit | Count |
|---|---|
| Real primary episodes | 11,511 |
| Placebo episodes | 3,251, of which **2,395 causally eligible** |
| Accepted breaks at fixed levels | 5,132, of which 2,258 eligible |
| **Covered real index episodes** (spec rule: continuous coverage from 5 min before the breach to 5 min after the event) | **130 in 48 sessions** |
| Covered eligible placebo / accepted controls | **24 / 15** |

No covariate value was missing.

The Stage I.5 figure of 175 used a looser rule: ±5 min around any row of the episode.

### 3.1 Frozen scheme

Exact keys plus exact touch history, year ±1, and a 0.25-s.d. caliper on each of six covariates.

| Block | Matched / real | Support | Balance after (max \|SMD\|) | Criteria failed |
|---|---|---|---|---|
| Full vs placebo | **98 / 11,511** | **0.85%** | 0.05 | B3 support; B4 representativeness (failed acceptances, VA, six years) |
| Full vs accepted | 2,385 / 11,511 | 20.7% | 0.005 | B3, B4 (failed breakouts, VA), **B5 contamination 84%** |
| Covered vs placebo | **0 / 130** | 0% | — | All |
| Covered vs accepted | 5 / 130 | 3.8% | — | B3, B4, B5 (100% contaminated) |

**The frozen scheme achieves balance only by discarding over 99% of the population, so it fails.** Per spec §3.3,
this is a NO-GO condition.

### 3.2 Amendment A1: propensity score with Austin 0.2-s.d. caliper (`pscore_match.json`)

| Block | Support | Control effective n (Kish); max reuse | Residual \|SMD\| ≥ 0.1 after matching | Contamination | Criteria |
|---|---|---|---|---|---|
| Full vs placebo | **96%** (11,090) | **483**; 116 | **pre-breach range −0.27**, touch history −0.14, penetration −0.11 | 0.6% | **B1 FAIL**; B2–B5 pass |
| Full vs accepted | 99% (11,375) | 1,284; 43 | none | **72%** | **B5 FAIL**; B1–B4 pass |
| Covered vs placebo | 59% (77) | **12**; 14 | touches −0.59, pre-range −0.30, penetration −0.26, time −0.20, … | 0% | B1–B4 FAIL |
| Covered vs accepted | 58% (76) | **9**; 11 | approach −0.27, touches −0.23, u30 0.22, … | 36% | B1, B3, B5 FAIL |

**Before matching, full vs placebo:**
* time of day: SMD −0.62 (band 09:30–10:59: +0.69);
* level-family mix: PD −0.52, VA +0.45;
* pre-breach range: −0.12.

**After A1:**
* time of day and level-family mix are balanced (|SMD| ≤ 0.09);
* **the approach path is not.** To reach a placebo level, price must travel further, so placebo breaches follow
  larger pre-breach ranges;
* the effective placebo pool shrinks to about 480 through heavy reuse.

No subgroup loses representation in the full A1 placebo match. Unmatched cases: 256 failed breakouts, 165 failed
acceptances.

**Accepted-break controls balance perfectly but are not clean.** 72% sit inside real failure intervals. Acceptances at
one level coincide with failures at nearby levels, so the T2b contrast would compare overlapping episodes.

**Matched-placebo contamination by year (A1):** 0–2.7%, worst in 2020. By segment: 0.06% (2010–2016) and 1.3%
(2017–2021). Full tables are in `pscore_match.json`.

## 4–5. Endpoints and statistical framework (deliverables 4, 5)

**Primary endpoint (one).** T1 = mean Δ₁: the log excess of exit-direction aggressive volume in [t_cross, t_cross + 60
s] over the cross-fitted ordinary-movement model, which conditions on the realised mid move, its size, the time band
and the session baseline.

**Secondary endpoints.**
* Gated (fixed sequence): T2a/T2b (Holm) → T3/T4 (Holm).
* Descriptive: impact per contract, the t_f anchor, best-size depletion, spread, duration, W5, secondary populations.

**Thresholds** (a priori):

| Level | Requirement |
|---|---|
| Detectable | Lower bound > 0 at α_prog |
| **Minimum meaningful** | ≥ 25% excess (point estimate), lower bound ≥ 10%, and median excess contracts in W5 ≥ 10% of tv_beyond |
| "Consistent with forced exits" | T1 meaningful + T2 + (T3 or T4) |
| "Confirmed" | The same, **only** in an independent, never-examined sample |

**Statistics.**
* Units are episodes and clusters are sessions. Session-block bootstrap (10,000 resamples) plus cluster-robust t; the
  larger p is used.
* No imputation. More than 20% excluded → UNRELIABLE. A worst-case sensitivity is pre-declared.

**Programme-wide multiplicity.**
* Bonferroni α_prog = 0.05 / (K + 1) = **0.000685**, with K = 72 registry rows that are completed tests, counted at
  freeze. This sits on top of within-TPI gatekeeping.
* Also reported: Benjamini–Hochberg q across all Aurum primary p-values.
* Exploratory data can never claim confirmatory α.

## 6. Power and minimum detectable effect (deliverable 6)

**Held covered subset** (130 real episodes in 48 sessions):

| | α_prog | α = 0.05 |
|---|---|---|
| T1 MDE, s.d. units (ICC 0.05 / 0.20) | 0.37 / 0.41 | 0.23 / 0.25 |
| T1 MDE as % excess, at an assumed per-episode s.d. of Δ₁ of 0.5 / 0.8 / 1.2 | 20–23% / 34–39% / 56–64% | 12–13% / 20–22% / 31–35% |
| T2a / T2b | **Not estimable** under the frozen scheme (0 / 5 matches). Under A1: Kish control n 12 / 9, so the MDE is above 1 s.d. | |

**Independent confirmatory study** (A1 rates: 4.16 matched real and 0.18 effective placebo per session):

| Target | Sessions needed |
|---|---|
| T1 only, δ = 0.15 s.d. | 200–290 (α_prog), 77–110 (α = 0.05) |
| T1 only, δ = 0.10 s.d. | 460–650 (α_prog), 170–250 (α = 0.05) |
| **T2a, δ = 0.20 s.d.** | **2,370–2,420** (α_prog), 900–920 (α = 0.05) |
| T2a, δ = 0.15 s.d. | 4,200–4,300 (α_prog), 1,600–1,630 (α = 0.05) |
| T2a, δ = 0.10 s.d. | 9,500–9,700 (α_prog) |

**The placebo arm is the binding constraint.** The current construction produces only about 0.18 effective matched
controls per session, so a programme-α T2a needs nearly every RTH session from 2010–2021.

**Statistically detectable is not the same as a meaningful mechanism.** A T1 effect of about 20% could be detected
with a few hundred sessions. Without T2 it cannot be distinguished from ordinary aggressive flow at structurally
salient prices, and without T3/T4 it cannot be attributed to trapped participants.

## 7. Limitations of the previously examined episodes (deliverable 7; binding)

1. They **cannot establish independent confirmation**. They come from Stage-A sessions with OFI un-blinded and from
   E1 windows with outcomes exposed.
2. They **can only reveal large effects** (T1 MDE ≥ 0.37 s.d. at α_prog). T2 is not estimable on them.
3. Previously examined windows **may never be presented as a fresh holdout**.
4. They are not a random sample: the E1 windows were selected around BV2-VA probes.
5. **The 11,511 catalogue episodes are not 11,511 order-flow observations.** Order flow exists for 130 index episodes
   under the spec rule (about 1.1%), or 175 under the Stage I.5 rule.

## 8. Data requirements for an independent confirmatory study (deliverable 8; nothing requested)

| Item | Requirement |
|---|---|
| Data | Full-RTH CME NQ mbp-1 (trades with aggressor side + top of book), plus mbp-10 if book depletion is to be confirmatory |
| Sessions | Never-examined only: 2010–2016 (independent of all DEV order-flow exposure), or the about 950 2017–2021 sessions outside E1 and Stage A |
| Size | T1-and-T3 design: about 250–650 full sessions. T2a at δ = 0.2 s.d. and α_prog: about 2,400 sessions, which exceeds what a fair, never-examined sample can supply unless the placebo construction is redesigned |
| Cost | Must be re-quoted. Earlier indicative quote: full DEV mbp-1 about $53.5 for about 1,160 sessions. Owner decision; **no purchase made or requested** |

## 9. GO / NO-GO (deliverable 9)

**NO-GO for Stage II execution**, both on the held data and on a new confirmatory dataset under the current control
design:
* The frozen matching fails support and representativeness (0.85%).
* The best standard alternative fails approach-path balance against placebos and contamination for accepted breaks.
* The order-flow-covered subset has 24 / 15 eligible controls.
* A powered programme-α specificity test needs more never-examined sessions than exist.

**What could change the verdict.** Each item would need separate authorisation and a new freeze before any order-flow
read:
1. **A redesigned control construction.**
   * Placebo levels whose distance from the approach start matches the real level's, i.e. placebos anchored to the
     real approach path rather than to the real level. This would address the approach-path imbalance and raise
     control density.
   * Redefined accepted-break controls that exclude windows overlapping real failures **causally**.
   * Re-run the outcome-blind balance check before anything else.
2. **A T1 + T3 confirmatory design.** Existence beyond ordinary movement plus a within-real-event dose-response on the
   trapped-volume proxy. It needs no placebo arm and, at α_prog, about 250–650 never-examined full sessions. This
   would test "footprints scale with inferred trapped inventory". It is a weaker claim than T2 specificity, and would
   have to be labelled as such.
3. Treat the held 130 episodes **only** as an instrument shakedown: pipeline validity, exclusion rates, and the
   empirical s.d. of Δ₁ for power. Report no hypothesis test on them. Doing this would still expose those windows'
   footprint values.

**Status: Stage II design complete. STOPPED. Execution not authorised.**
