# TPI Stage I: Outcome-Blind Trap Event Catalogue, Report (2026-11-18)

**Authority.** Owner message "AUTHORISATION: TPI STAGE I — OUTCOME-BLIND TRAP EVENT CATALOGUE". Stage II is **not**
authorised.

**Protections kept.**
* No 2022+ data was read. The 18 protected files were refused by name and never opened.
* No forward return, post-event price calculation, order-flow footprint, profitability calculation, threshold
  optimisation or purchase.
* No frozen research specification was changed.

**Order of work.**
1. Definitions, code and 16 synthetic tests were committed **before any market data was processed** (`1165b71`).
2. One metadata-source amendment (A1: the E1 signal session → date map) was made after the first build aborted at
   load, before any catalogue output existed.
3. Nothing else was changed after data.

## Answer to the central question

> Can Aurum consistently identify potential trapped-positioning events without relying on hindsight or pretending
> that inferred positions are directly observed?

| Requirement | Result |
|---|---|
| **Consistently** | **Yes.** An independent rebuild reproduced the catalogue byte-for-byte: content SHA-256 `dc225a13…dddcbd`, twice. There are 0 exact duplicate rows, and 173,910 unique ids for 173,910 rows |
| **Without hindsight** | **Yes, verified on real data.** 12,495 catalogue rows from 200 seeded sessions were recomputed with every bar after the event deleted: **0 mismatches**, and 0 mismatches with the stored rows. A synthetic causal-truncation test also passes |
| **Without pretending inferred positions are observed** | **Yes, by construction.** Every field carries a label (`FIELD_DICTIONARY.csv`). Cohort and trap role are INFERRED; trapped-volume and underwater measures are PROXY. **No field is INTERPRETED**, because no footprint evidence exists yet |
| **But: identifying *trapped positioning*** | **Not yet established.** The catalogue identifies **candidate** situations under frozen rules. It does so densely (about 27 TRAP-role rows per session), with heavy overlap (76%), and with low agreement with Aurum's earlier VA failed-auction definition (8%). Whether any candidate actually traps anyone is untested, and is what Stage II would examine |

---

## 1. Deliverables

| # | Deliverable | Files |
|---|---|---|
| 1 | Reproducible event catalogue | `tpi_catalogue.parquet` (173,910 rows; 10.5 MB), built by `build_catalogue.py` |
| 2 | Definitions and field classification | `STAGE_I_DEFINITIONS.md` (frozen, with resolutions R1–R11 and amendment A1); `FIELD_DICTIONARY.csv` (54 fields, each OBSERVED / PROXY / INFERRED / METADATA) |
| 3 | Coverage and exclusion report | §2–§3; `session_audit.csv` (every trading day: bars, imputation, exclusion reason, PD/VA status) |
| 4 | Duplicate and overlap audit | §4 |
| 5 | Protected-file provenance | `PROTECTED_FILE_PROVENANCE.md` |
| 6 | Tests and reproducibility | `tests/test_tpi_catalogue.py` (16 pass; `tests_pre_data.log`); `verify_rebuild.log`; `repro_checks.py` → `repro_checks.json` |
| 7 | Reliability assessment for Stage II | §6 |
| — | Supporting outputs | `stage1_summary.json`, `pool_tables.json` (counts, metadata only); `e1_exposed_signals.csv` and `e1_linkage_reasons.csv` (the 681 E1 signals) |

## 2. Data coverage and exclusions

| | 2010–2016 (CME NQ.FUT calendar front, 1m) | 2017–2021 (CME NQ.c.0, 1m) |
|---|---|---|
| Trading days in data | 1,684 | 1,228 |
| Excluded: < 380 RTH bars (holidays, half-days) | 93 | 65 |
| Excluded: no volatility unit (first 20 sessions) | 20 | 20 |
| Excluded: intra-session contract change | 0 | 0 |
| **Included sessions** | **1,571** | **1,143** |
| PD/VA levels disabled (prior session on another contract or missing) | 64 | 56 |
| Imputed minutes (flat bar, volume 0), sessions affected | 195 in 53 | 4 in 4 |
| Sessions with leading missing minutes | 0 | 0 |
| TRAP rows containing imputed minutes | 30 in total | — |
| Median u30 / u1 (points) | 8.0 / 1.25 | 23.75 / 4.25 |
| ES divergence flag computed (TRAP rows, PD/ON/VA/OR30) | — (no ES) | 7,829 (2,896 True, 4,933 False); NA elsewhere, including expiry weeks |

The gap 2017-01-01 → 2017-04-02 is not covered by either source.

## 3. Event counts

**All rows (173,910):**

| Event type | Rows | Role |
|---|---|---|
| DISPLACEMENT | 45,550 | INTERMEDIATE |
| RAPID_REJECTION | 30,678 | TRAP |
| FAILED_BREAKOUT | 28,829 | TRAP (7,574 are LIQUIDITY_SWEEP) |
| REPEATED_TEST | 26,524 | STATE |
| DISPLACEMENT_HELD | 13,989 | CONTROL |
| ACCEPTANCE | 11,271 | INTERMEDIATE (1,424 FATIGUE_BREAK = TRAP) |
| FAILED_ACCEPTANCE | 7,154 | TRAP |
| RECLAIM | 4,563 | TRAP |
| ACCEPTANCE_HELD | 3,297 | CONTROL |
| ACCEPTANCE_CENSORED / DISP_CENSORED / BREACH_CENSORED | 820 / 883 / 352 | CENSORED |
| BREACH_UNRESOLVED | **0** | Every breach resolved within 31 bars, as acceptance or failure, under the 1-tick rules |

**TRAP rows by level (72,648 in total):**

| | PD | ON | VA | OR30 | SWING | SESSION | DISP |
|---|---|---|---|---|---|---|---|
| FAILED_BREAKOUT | 2,564 | 4,296 | 2,847 | 5,020 | 6,271 | 7,831 | — |
| FAILED_ACCEPTANCE | 588 | 961 | 617 | 1,236 | 1,581 | 2,171 | — |
| RECLAIM | 383 | 611 | 407 | 815 | 936 | 1,411 | — |
| FATIGUE_BREAK | 148 | 208 | 157 | 452 | 459 | — | — |
| RAPID_REJECTION | — | — | — | — | — | — | 30,678 |

**Per included session**, both segments are nearly identical:
* FAILED_BREAKOUT 10.5 / 10.8;
* FAILED_ACCEPTANCE 2.6 / 2.7;
* RECLAIM 1.7 / 1.7;
* RAPID_REJECTION 10.7 / 12.1.

Every included session has at least one TRAP row. Rows per session per year range from 22.5 (2010) to 30.6 (2014).
By completion hour (ET): 9h 11,307 · 10h 18,481 · 11h 9,507 · 12h 6,699 · 13h 6,673 · 14h 9,215 · 15h 10,766.

By data source: CME calendar front 98,766 rows; CME NQ.c.0 75,144 rows.

## 4. Duplicate and overlap audit

| Check | Result |
|---|---|
| Exact duplicate rows | **0** |
| Coincident-level clusters (same session, side, type, event bar; levels within 1 tick) | 9,592 clusters covering 19,623 rows; 10,031 marked non-primary (precedence PD > ON > VA > OR30 > SWING > SESSION) |
| Most common cluster pairs | OR30 + SESSION 3,826; SESSION + SWING 3,557; SWING + SWING 259; ON + OR30 242; PD + VA 143 |
| TRAP rows whose [breach, event] interval overlaps another TRAP row | **76%**. Overlap count 0: 17,384; 1: 18,872; 2: 13,384; ≥ 3: about 23,000 |
| TRAP rows that are primary and non-overlapping | 17,383 |
| Repeated visits (breach episode number per level/side/session, TRAP rows) | 1: 22,124 · 2: 10,999 · 3: 4,990 · 4: 2,156 · ≥ 5: 1,701 (maximum 15) |
| Same level, side, type repeated in a session (TRAP) | 12,924 rows |
| Prior-touch count (FAILED_BREAKOUT) | 0: 4,219 · 1: 17,036 · 2: 4,601 · 3: 1,803 · ≥ 4: 1,170 |

The trapped-volume proxy (PROXY, contracts) has median tv_beyond 431 for FAILED_BREAKOUT (p10–p90: 72–2,669) and 10,045
for FAILED_ACCEPTANCE (p10–p90: 2,886–35,195).

## 5. Order-flow coverage and outcome exposure (metadata only; no order-flow file read)

| | TRAP rows |
|---|---|
| No order-flow coverage | 71,380 (98.3%) |
| Inside E1 Stage-1 pieces / Stage-A sessions / E1 pilot DEV pieces | 639 / 467 / 162 |
| With ≥ 5 min coverage after the event (E1 Stage 1 / Stage A / pilot) | 427 / 456 / 113 |

**Exposure labels (TRAP rows):**

| Label | Rows |
|---|---|
| E1_OUTCOME_EXPOSED_WINDOW | 607 |
| STAGE_A_OFI_UNBLINDED | 467 |
| E1_PILOT_FEATURES_EXPOSED | 161 |
| E1_SIGNAL_OUTCOME_EXPOSED | 49 |

**The 681 E1 value-area events** are listed separately in `e1_exposed_signals.csv`. Each is tagged
"PREVIOUSLY_SELECTED_AND_OUTCOME_EXPOSED (E1 Stage 1); NOT an independent sample". Their linkage to the catalogue
(`e1_linkage_reasons.csv`):

| Linkage | Signals |
|---|---|
| Matched a catalogue VA FAILED_BREAKOUT (same date, fade direction, ±5 min) | **54 (8%)** |
| A catalogue VA episode on the same day and side, at a different time | 458 |
| No catalogue VA episode on that side that day (arming / level / definition differences) | 129 |
| A nearby catalogue VA row of another type (failed acceptance, acceptance, test, reclaim, held) | 36 |
| Session excluded or PD/VA disabled | 4 |

E1's BV2-VA uses 5-minute bars, a uniform-in-range volume profile and no 0.5·u30 arming. The catalogue's VA failed
breakout is a different frozen construct.

**Candidate Stage II pool** (descriptive):

| | Count |
|---|---|
| Primary FAILED_BREAKOUT / FAILED_ACCEPTANCE at fixed-at-open levels (PD, ON, VA, OR30), whole catalogue | 17,756 (10,310 in 2010–2016; 7,446 in 2017–2021) |
| Of these, not overlapping another TRAP row | 5,367 |
| **Of these, with ≥ 5 min order-flow coverage before and after** | **238, in 73 sessions** |

The 238 covered rows by exposure:
* Stage A (OFI un-blinded): 129;
* E1 outcome windows: 88;
* pilot: 18;
* E1 signals: 3.

**No covered event is unexposed.**

## 6. Reliability assessment for Stage II

**Technically reliable.**
* Deterministic, causal (verified on real data), with zero duplicate rows.
* Exclusions and imputation are documented per session and negligible in effect.
* Protected data is refused.
* Every inferred quantity is labelled.

**Construct-level limitations (must be resolved or accepted before Stage II):**

1. **Low specificity, heavy overlap.**
   * About 27 TRAP-role rows per session; 76% overlap another.
   * SESSION levels largely duplicate OR30 and SWING levels.
   * "Trap" here means *candidate*, not a demonstrated trap.
2. **The displacement family is near noise level.**
   * 3·u1 within ≤ 3 bars fires about 17 times per session.
   * 67% of displacements meet the 50% rapid-rejection rule.
   * RAPID_REJECTION makes up 42% of all TRAP rows.
   * Under the frozen definition it is **not fit** as a Stage II trap class. Changing it requires a new owner-approved
     freeze.
3. **Definition sensitivity.**
   * Two Aurum definitions of a value-area failed auction (BV2-VA and the catalogue) agree on only 8% of E1 signals.
   * Event identity depends materially on construction choices.
   * The catalogue is internally consistent, but "the VA trap" is not a unique object.
4. **The trapped-volume proxy is unvalidated.**
   * It uses uniform-within-bar allocation.
   * Checking it against true trade prices in the covered windows is an order-flow calculation, so it belongs to
     Stage II.
5. **Stage II data is small and entirely exposed.**
   * 238 covered fixed-level failures in 73 sessions, all inside previously un-blinded sessions or windows.
   * Any Stage II result would be **exploratory** by construction.
6. **The architecture's Stage I placebo gate was not evaluated.**
   * The TPI architecture placed "placebo and control construction with contamination checks (< 10% within 1u)" in
     Stage I.
   * The authorisation's scope list did not include placebos, so none were built.
   * Accepted-breach controls exist: 3,297 ACCEPTANCE_HELD and 11,271 ACCEPTANCE rows. Volatility-scaled placebo
     levels (C1) do not.
   * This gate remains **open**.

**Verdict.**
* The catalogue is **sufficiently reliable as infrastructure** (consistent, causal, honestly labelled).
* It is **not yet ready for Stage II as it stands.**
* Recommended preconditions, each needing owner authorisation:
  * **(a)** Pre-declare the Stage II event set: primary, fixed-at-open-level FAILED_BREAKOUT / FAILED_ACCEPTANCE. Use
    RECLAIM / FATIGUE_BREAK as secondary. Exclude RAPID_REJECTION and SESSION/SWING levels.
  * **(b)** Build and contamination-check the volatility-scaled placebo levels (C1), outcome-blind, to close the
    Stage I gate.
  * **(c)** Accept that a held-data Stage II is exploratory: 238 covered events, all exposed.

**Status: Stage I complete. STOPPED. Stage II not authorised.**
