# SUI-2 Preregistration DRAFT v0.1 (not frozen; for owner review)

| Field | Value |
|---|---|
| Status | **DRAFT.** Becomes binding only when frozen (development plan S2-1) |
| Study ID | SUI-2 (new; independent of SUI-1) |
| Architecture | `SUI2_ARCHITECTURE.md` |
| Governance | A3-style synthetic revision governance applies from freeze: logical defect + derived expectations + new version + owner approval; maximum 2 revisions; definitions permanently frozen after the first real-data load |

## 1. Data (planned; nothing loaded)

| Stage | Data | Label |
|---|---|---|
| Synthetic gates | Generator (SUI-1 §4.1, unchanged) plus the new scenarios in `SUI2_SYNTHETIC_TEST_DESIGN.md` | — |
| Exploratory (optional; separate approval) | Held CME NQ 1m 2010–2016 / 2017–2021, same files and hashes as SUI-1 | **EXPLORATORY. Hindsight-informed; no confirmation claim** |
| Confirmatory (separate approval; data decision) | Data not used in design (`SUI2_DATA_REQUIREMENTS.md` §3) | CONFIRMATORY only if never inspected |

## 2. Sessions, chains, validity

**Unchanged from SUI-1 v1.1 §2.0:**
* evaluation positions;
* baselines (the 20 most recent included sessions; ≥ 15 usable values per slot);
* fixed windows;
* leading-gap invalidity;
* contract consistency.

**Changed:**

| Rule | SUI-2 | Rationale |
|---|---|---|
| Imputed bars | A bar with **> 15 imputed minutes** (more than half of the bar flat-filled) is invalid. LOW_QUALITY (≥ 5) kept as a flag | Post-early-close minutes are flat-filled by the frozen loader. Without this they would create spurious contracting states once chains no longer break |
| Chain continuity | Session sᵢ continues the chain of sᵢ₋₁ iff the contracts match. A short session (< 380 RTH bars) **no longer breaks the chain**. A contract change, or a gap of more than 4 calendar days between sessions, still does | Removes routine chain resets (median chain 13–15 sessions in D2) |
| Inclusion | Unchanged and post-hoc: short sessions are excluded from baselines and from the metric evaluation set. Their valid bars feed windows | — |

## 3. State definitions

Unchanged from SUI-1 v1.1 §2.1–§2.3:
* ρ, S (w = 4), r, D, F;
* thresholds 0.70 / 1.50 / ±2.0 / 0.5;
* 2-evaluation confirmation.

Variants w = 3 and w = 5 exist only in the synthetic suite (SYN-S2-10).

## 4. Transition lifecycle

**Families, precedence, triggers and outcomes:** exactly as `SUI2_ARCHITECTURE.md` §4.1–§4.3.

**Exact processing order at each evaluation k:**
1. state;
2. for each family, open-candidate decisions (confirm / outcome at t₁ + C);
3. triggers with signal events (dispositions: OPENED_<type>, SUPPRESSED_CANDIDATE_OPEN, NO_SOURCE, IN_TARGET_STATE);
4. post-terminal diagnostic events;
5. session-end censoring (b = 12).

**LATE flag** at t₁ if t₁ + C > 12.

**Versioning:** CANDIDATE (with type, sign, the LATE flag and the confirmed state at k−1), then exactly one terminal.
All records are immutable.

## 5. Metrics (pre-declared)

**Per cell** (type × segment):

| ID | Metric |
|---|---|
| S2-M1 | Counts by terminal outcome, all candidates and resolvable-only (t₁ + C ≤ 12) |
| S2-M2 | Confirmation rate (resolvable) = CONFIRMED ÷ (resolvable non-censored) |
| S2-M3 | **Normalisation rate** = NORMALISED ÷ resolvable non-censored |
| S2-M4 | Reversion-type failure rates (FAILED_REVERTED, FAILED_REEXPANDED, FAILED_RESUMED, OPPOSITE, REVERSED) |
| S2-M5 | Confirmation latency |
| S2-M6 | Post-confirmation reversion and normalisation shares |
| S2-M7 | Flap rate per dimension |
| S2-M8 | Signal dispositions, including IN_TARGET_STATE |
| S2-M9 | **State-transition matrices** (confirmed value at k−1 → k), per dimension. Descriptive; answers how neutral and expanding states interact |
| S2-M10 | Onset-accuracy classes (ACCURATE / LATE / EARLY / AMBIGUOUS / NA_INCOMPLETE), RETROSPECTIVE |
| S2-M11 | M8 v2 agreement (diagnostic) |

**Uncertainty:** session-block bootstrap, B = 10,000, seed fixed at freeze.

## 6. Acceptance (draft; a-priori judgements, not data-derived)

| ID | Criterion |
|---|---|
| G1 | All SUI-2 synthetic gates pass (SYN-S2-1…12, plus the carried-over SUI-1 regression gates) |
| G2 | Causal truncation 0 mismatches; rebuild hash identical; leakage tests pass |
| G3 | Sufficiency: ≥ 100 CONFIRMED (resolvable) per cell; otherwise INSUFFICIENT_EVIDENCE for the cell |
| G4 | Onset quality per sufficient cell: share ACCURATE ≥ 0.50 **and** share LATE ≤ 0.25 (EARLY never counted as accurate) |
| G5 | Diagnostics (M7 flap, M8 agreement, matrices): reported, never verdict-deciding |

**Verdict.** FEASIBLE / PARTIAL / INSUFFICIENT_EVIDENCE / NOT_FEASIBLE, same precedence as SUI-1 A4. On explored data
every verdict carries the prefix **EXPLORATORY**.

## 7. Prohibitions

* No threshold or window chosen on historical performance.
* No post-hoc merging or splitting of outcome classes.
* No reuse of SUI-1 results as SUI-2 evidence.
* No confirmation claim on CME NQ 2010–2021.
* No outcomes, returns or forecasts.

## 8. Open items for the owner before freeze

| Item | Decision needed |
|---|---|
| O-1 | D→B trigger s·F ≤ 0 (minimal) vs a stricter \|F\| ≥ 2 opposite-sign trigger. The draft uses the minimal one; the stricter one is a reversal detector, not a balance detector |
| O-2 | The E→N window C = 3 (same as the volatility types) |
| O-3 | The imputed-bar invalidity cut of 15 minutes |
| O-4 | G4 constants 0.50 / 0.25 |
| O-5 | Whether short sessions' valid bars may feed windows (draft: yes) or only bridge chains |
