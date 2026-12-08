# TPI Stage I.5: Frozen Specification (committed before any Stage I.5 computation on market data; 2026-11-18)

**Authority.** Owner message "AUTHORISATION: TPI STAGE I.5 — EVENT TAXONOMY AND CONTROL VALIDATION".

**Invariants.**
* The Stage I catalogue (`../framework/tpi_catalogue.parquet`, content SHA-256 `dc225a13…dddcbd`) is **read-only**.
  New classifications live in separate derived files, joined by `event_id`.
* No forward return, post-event price analysis, order-flow footprint, P&L, purchase or 2022+ data.
* No threshold is tuned. Every parameter below is fixed here and re-uses an existing frozen constant where one exists.
* R1 is not reopened; nothing here touches R1 files.

## 1. Revised taxonomy (`research_class`)

"Fixed levels" = PD, ON, VA, OR30 (both sides; levels known by the time of the breach).

| research_class | Rows |
|---|---|
| **PRIMARY** | FAILED_BREAKOUT at fixed levels; FAILED_ACCEPTANCE at fixed levels |
| **SECONDARY** | RECLAIM at fixed levels; ACCEPTANCE with subtype FATIGUE_BREAK at fixed levels (**T1**: secondaries use the same eligible level set as the primary, because SESSION and SWING levels were excluded as dynamic and duplicative) |
| **CONTROL** | ACCEPTANCE_HELD at fixed levels (accepted-breach control C2) |
| **CONTEXT** | ACCEPTANCE (non-fatigue) at fixed levels; REPEATED_TEST at fixed levels |
| **EXCLUDED_CLASS** | Every row at SESSION or SWING levels; every DISPLACEMENT / RAPID_REJECTION / DISPLACEMENT_HELD / DISP_CENSORED row |
| **CENSORED** | BREACH_CENSORED, ACCEPTANCE_CENSORED at fixed levels |

**Coincident duplicates.** A PRIMARY/SECONDARY row with `is_primary` = False (its level is within 1 tick of a
higher-precedence level in the same session, side, type and bar) keeps its class. It is flagged `coincident_duplicate`
and attached to its primary through `cluster_id`. Counts use only `is_primary` rows.

**Order-flow-exposed rows.** Rows with ≥ 5 min order-flow coverage before and after `t_event` (the Stage I pool of 238
primary fixed-level failures, plus any secondaries) are labelled `PREVIOUSLY_EXAMINED_EXPLORATORY_ONLY`.

## 2. Episode clustering (deterministic, causal)

**Population.** PRIMARY ∪ SECONDARY, `is_primary` rows. Process them per session in order of (t_event, level
precedence, event_id).

**Rule.** Event e (side s, level L, breach bar b_e, event bar t_e) **joins** the most recent open episode E in the same
session and side if both conditions hold:
1. b_e ≤ last_event_bar(E) + **G**, with **G = 30 bars** (= the frozen failure window FAIL_WIN);
2. min over E's levels of |L − L_j| ≤ **D**, with **D = 0.5·u30** (= the frozen arming distance A).

Otherwise e opens a new episode.

**Causality.** Membership is decided at t_e using only earlier events. An episode never absorbs an earlier event
retroactively.

**Recorded per event.** event_id, episode_id, episode_rank (1 = leader), and the original fields (timestamps,
structural levels, event types).

**Recorded per episode.** Leader, members, sides, level set, types, span, and whether it contains a PRIMARY row.

**Overlap relationships** (edge table) between population rows of a session whose [breach bar, event bar] intervals
intersect:
* SAME_EPISODE;
* SAME_SIDE_OTHER_EPISODE;
* OPPOSITE_SIDE;
* plus PARENT_CHILD (RECLAIM → its FAILED_ACCEPTANCE: same level_name, side and breach episode);
* plus COINCIDENT_LEVEL (Stage I cluster_id).

Concurrent excluded-class activity is recorded per episode: the count of EXCLUDED_CLASS TRAP rows whose interval
intersects the episode span.

**Pre-declared descriptive sensitivity** (counts only, never selected): G ∈ {15, 60}, D ∈ {0.25, 1.0}·u30.

## 3. Volatility-scaled placebo levels (architecture C1)

| Step | Rule |
|---|---|
| Sources | The session's available fixed real levels: PD_H, PD_L, ON_H, ON_L, VAH, VAL, OR30_H, OR30_L |
| Candidates | Source ± m·u30, with m ∈ {−2.5, −1.5, +1.5, +2.5}, rounded to the tick. Same side, availability and arming start as the source |
| Exclusion | Drop a candidate within **1.0·u30** of any of the session's fixed real levels |
| De-duplication | In the fixed order (source order above × m order above), drop a candidate within 0.5·u30 of an already kept candidate of the same side |
| Detection | The identical frozen machine (`tpi_catalogue.scan_level`), with level type PLACEBO. Placebo-primary analogues = FAILED_BREAKOUT and FAILED_ACCEPTANCE on placebo levels. They are clustered into episodes with the §2 rule |
| Static contamination | Placebo level within 1.0·u30 of a real fixed level: 0 by construction (verified) |
| Interval contamination (gate metric) | A placebo-primary row whose [breach bar, event bar] intersects the interval of any real PRIMARY/SECONDARY row in the same session (either side) |
| Excluded-class contamination (reported) | Intersection with EXCLUDED_CLASS TRAP rows; placebo breach at a new session extreme (the placebo level lies beyond the running session extreme at the breach) |
| ±30 min contamination (reported, R1-comparable) | A real PRIMARY/SECONDARY event within ±30 min |
| Comparability (real PRIMARY vs placebo-primary, is_primary / all placebo rows) | Standardised mean difference (SMD) and two-sample KS on: u30; pre-breach 30-bar range / u30 (bars before the breach only); penetration_u30; bars_breach_to_event; log(1 + tv_beyond); breach minute; prior_touch_count; FAILED_ACCEPTANCE share; events per eligible level per session |
| **Gate (architecture)** | Interval contamination **< 10%**; comparability \|SMD\| < 0.1 on each covariate. Covariates failing are reported as needing Stage II stratification or matching |

## 4. Value-area reconciliation (catalogue VA failed breakout vs BV2-VA)

**Reproduce BV2-VA exactly first.**
* Rebuild Aurum's `engine.Market` on CME NQ.c.0 DEV bars with the E1 CME rebuild's session rules (same-instrument
  prior day; degraded days excluded).
* Run `signals.model_b2_candidates(m, "VA")`.
* Check equality with `e1/cme_dev_bv2va_signals.csv` on that file's dates.

**Factor path** from the catalogue definition C0 to BV2 (C5), cumulative. Each step changes one factor; levels and
sessions are otherwise held fixed.

| Step | Change |
|---|---|
| C0 | Catalogue VA FAILED_BREAKOUT (volume-at-close profile; 1m; 0.5·u30 arming + disarm; close ≥ 1 tick inside within 30 bars before acceptance) |
| C1 | + **profile**: BV2's uniform-in-range VAH/VAL |
| C2 | + **distance-before-breach**: arming distance 0 (A = 0) |
| C3 | + **completion rule**: BV2 same-bar rule on 1m bars (the bar trades beyond, closes back at or inside L and inside the VA), every qualifying bar, no episode state |
| C4 | + **timeframe**: the same rule on 5m bars |
| C5 | + **window and session set**: 5m bars closing 09:45–15:00, ENTRY_FIRST/LAST, BV2 tradeable sessions = BV2 exactly |

**Agreement metric.** Match = same date, same fade direction, |minute difference| ≤ 5. Report the share of C_k events
matched in BV2 and of BV2 signals matched in C_k. Also report one-factor-at-a-time changes from C0 (order robustness).

**Outcome.** A canonical-definition recommendation, or separate event families if the constructs differ.

## 5. Effective sample size

Per segment and overall, outcome-blind:
* primary rows → coincidence-deduplicated rows → episodes → sessions with ≥ 1 episode;
* mean episodes per session m;
* n_eff = episodes / (1 + (m − 1)·ICC) for ICC ∈ {0.05, 0.20} (scenario inputs; true ICC requires outcomes);
* the same for placebo-primary episodes;
* the PREVIOUSLY_EXAMINED subset expressed as episodes.

## 6. GO / NO-GO criteria for a future Stage II *design* (pre-declared)

| Criterion | Requirement |
|---|---|
| **G1 Distinct** | The primary population, clustered into episodes, is defined deterministically and causally, and the share of primary episodes concurrently carrying excluded-class signals is reported |
| **G2 Controlled** | The placebo gate (§3) passes, or fails only on covariates that a pre-declared stratification can absorb |
| **G3 Measurable** | The VA reconciliation identifies the sources of disagreement and yields a canonical definition or justified separate families |
| **G4 Defensible size** | ≥ 1,000 primary episodes in each segment (price-level population) |

**GO** for a Stage II design requires G1–G4. Independently of G1–G4, the order-flow-covered subset is stated as
exploratory-only.
