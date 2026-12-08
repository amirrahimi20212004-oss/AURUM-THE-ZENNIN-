# SUI-2 Architecture: Market-State Transition Observatory, second specification (DESIGN ONLY)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Status | **DESIGN for review.** Nothing implemented, run or frozen |
| Authority | Owner message "AURUM GMI-1.6 — SUI-2 DESIGN-ONLY AUTHORIZATION" |
| Relation to SUI-1 | **New, separate study** (A3 G-6). SUI-1 v1.2 stays permanently frozen; D2 stays INSUFFICIENT_EVIDENCE; no SUI-1 result is reclassified |
| Inputs used | SUI-1 v1.1 / v1.2 / D2 specifications and reports; GMI-1.5 diagnostic report and `gmi1_5/diagnostics.json`; frozen code (read-only). No market data, no rerun |
| Package | This document, `SUI2_PREREGISTRATION_DRAFT.md`, `SUI2_SYNTHETIC_TEST_DESIGN.md`, `SUI2_LEAKAGE_AND_LIFECYCLE_AUDIT.md`, `SUI2_DATA_REQUIREMENTS.md`, `SUI2_DEVELOPMENT_PLAN.md` |
| Cost | £0 |

**Evidence labels:**

| Label | Meaning |
|---|---|
| OBSERVED-EXPLORED | A figure from SUI-1 D2 / GMI-1.5 on CME NQ 2010–2021, which is explored data. It motivates the design and validates nothing |
| DESIGN | A choice made here, with its rationale |
| INTERPRETED | A plausible explanation, not tested |

---

## 1. Purpose and scope

SUI-2 recognises five transition types on the same canonical StateVector (ADR-MBIL-001 v1.1). It distinguishes, as
separate immutable records, the following lifecycle events:
* initial signals;
* confirmed transitions;
* failed confirmations;
* normalisation;
* reversion after confirmation;
* session-end censoring.

| # | Type | Dimension | Source state | Target state |
|---|---|---|---|---|
| T1 | **Compression → Expansion (C→E)** | `vol_change` | confirmed `contracting` (recent) | `expanding` |
| T2 | **Neutral → Expansion (N→E)** | `vol_change` | confirmed `neutral`, no recent compression | `expanding` |
| T3 | **Expansion → Normalisation (E→N)** | `vol_change` | confirmed `expanding` | `neutral` or `contracting` |
| T4 | **Balanced → Directional (B→D)** | `directionality` | confirmed `balanced` (recent) | `directional_up` / `directional_down` (sign of the signal) |
| T5 | **Directional → Balanced (D→B)** | `directionality` | confirmed `directional_up` / `directional_down` | `balanced` |

**Out of scope:**
* returns, outcomes, forecasts, P&L, prediction ledgers, MTI-01, GMI-3, trading;
* the `vol_level` and `liquidity` dimensions (unchanged: diagnostic / unavailable).

## 2. What is reused unchanged, and what is new

| Layer | SUI-2 | Rationale |
|---|---|---|
| Data, loader, sessions | Frozen TPI `build_sessions` / `load_nq`; frozen `jdata` | Proven; hash-pinned |
| Common guard, availability store, record times | SUI-1 `guards`, `availability` (frozen; imported) | Proven in D1 / D2 (0 leakage, 0 truncation mismatches) |
| 30-min bars, ρ, r, D, F, raw thresholds (0.70 / 1.50 / ±2.0 / 0.5) | **Unchanged constants and formulas** | Set a priori in SUI-1 v1.0 before any data. Changing them after D2 would be tuning against explored data |
| 2-evaluation confirmation rule | Unchanged | Its invariant was validated in v1.2 (SYN-6) |
| S smoothing window | **Primary 4 (unchanged)**; 3 and 5 as synthetic-only design variants (§7) | §7 |
| Bar validity | **New rule:** a bar with **> 15 imputed minutes** is invalid | Needed for R5 (chain continuity): flat-filled post-close minutes must not create spurious states (§5, audit A-3) |
| Chains | **New rule:** holiday / early-close short sessions do **not** break a chain | GMI-1.5 R5: chain breaks every ~13–15 sessions were the M8 failure cause and reset windows |
| Transition types | **T2, T3, T5 new**; T1 / T4 kept with SUI-1 triggers and windows | GMI-1.5 R2 |
| Outcome taxonomy | **New** (§4) | GMI-1.5 R1 |
| Late-session handling | **New** (§5) | GMI-1.5 R3 |
| Retrospective onset estimator | **New** (§6) | GMI-1.5 R6 |
| M8 agreement | **New** methodology (§8) | GMI-1.5 R7 |

## 3. How neutral and expanding states interact, and why most C→E triggers lack prior compression

### 3.1 Evidence (OBSERVED-EXPLORED, GMI-1.5)

| Fact | A 2010–16 | B 2017–21 |
|---|---|---|
| Evaluation share confirmed contracting / neutral / expanding | 17.6% / 66.2% / 13.0% | 20.2% / 57.8% / 18.7% |
| Bars with ρ ≥ 1.5 (the trigger) | 19.0% | 22.3% |
| Confirmed state at triggers lacking a compression source: neutral / expanding | 54% / 44% | 35% / 62% |
| No confirmed contracting in the prior 13 positions (share of no-source triggers) | 97% | 96% |

### 3.2 Mechanism (INTERPRETED; to be examined as exploratory transition matrices, never as tuning)

1. **Volatility clustering.**
   * A high-range bar is far more likely during an already-active period.
   * A neutral confirmed state (0.70 < S < 1.50) is the most common state (58–66%).
   * Expansions mostly *grow out of* neutral activity or *continue* inside an expanding state. They rarely follow a
     confirmed compression.
2. **Scale and lag.**
   * S is a 4-bar median, and confirmation needs two consecutive evaluations.
   * A compression is therefore confirmed only after about 3–5 quiet bars.
   * The 13-position source look-back is one session. Quiet spells that end without a sharp break simply drift to
     neutral before any trigger.
3. **Definition scope (SUI-1).**
   * Only the compression route into expansion was defined.
   * 38% (A) and 55% (B) of all trigger bars occur while confirmed `expanding` already holds (1,532 of 4,027 and
     1,897 of 3,443). They are **in-target bursts**, not transitions.
   * Most of the rest occur in `neutral`, and SUI-1 had no type for them.
4. **Design consequence.**
   * Classify every trigger by the confirmed state at k−1. Contracting-recent goes to C→E; neutral to N→E;
     expanding to `IN_TARGET_STATE` (recorded, no candidate).
   * The "missing" 87% becomes observable, and none is double-counted (§4.1 precedence).

## 4. Lifecycle design

### 4.1 Families, precedence and concurrency

| Family | Types | Rule |
|---|---|---|
| **VOL-UP** | C→E, N→E | At most **one open candidate per family**. At trigger time, **C→E takes precedence** when its source holds. Otherwise N→E if confirmed at k−1 = `neutral`. Otherwise the signal is `IN_TARGET_STATE` (confirmed expanding) or `NO_SOURCE` |
| **VOL-DOWN** | E→N | One open candidate. Its source (`expanding`) is disjoint from VOL-UP sources at trigger time |
| **DIR-ON** | B→D | One open candidate |
| **DIR-OFF** | D→B | One open candidate. Its source (`directional`) is disjoint from B→D's source at trigger time |

Families are independent. A family's candidate is open on the closed interval [t₁, terminal]. Rationale: one
interpretation per signal (no double counting), deterministic precedence, and the SUI-1 open-interval semantics
carried over.

### 4.2 Triggers (first detectable signal t₁; all causal)

| Type | Trigger at evaluation k | Rationale |
|---|---|---|
| C→E | Bar k valid and ρₖ ≥ 1.50; C→E source holds (SUI-1 definition: confirmed contracting in [k−13, k−1], no confirmed expanding since) | Unchanged from SUI-1 |
| N→E | Bar k valid and ρₖ ≥ 1.50; C→E source does **not** hold; confirmed_{k−1} = `neutral` | Same trigger as C→E (no new threshold); route defined by the prior state |
| E→N | Confirmed_{k−1} = `expanding` and raw_k ∈ {neutral, contracting} (the first evaluation where S < 1.50) | The first observable departure from the target region, using the existing threshold |
| B→D | \|Fₖ\| ≥ 2.0; source as SUI-1 (confirmed balanced in [k−13, k−1], no confirmed directional since); sign s = sign(Fₖ) | Unchanged |
| D→B | Confirmed_{k−1} = directional with sign s, and s·Fₖ ≤ 0 (no continuation over the last 2 bars) | The minimal signal that directional pressure stopped. Threshold 0 is the natural null of the fast signal, not a tuned value |

### 4.3 Outcome taxonomy (exactly one terminal per candidate; decided at t₁ + C, or earlier on confirmation)

**Windows:** C = 3 for the volatility types (T1–T3); C = 6 for the directionality types (T4–T5). These are the SUI-1
values, kept unchanged.

| Type | CONFIRMED | Failure / alternative outcomes at t₁ + C (confirmed value) |
|---|---|---|
| C→E | `expanding` | **NORMALISED** (`neutral`): compression ended without expansion. **FAILED_REVERTED** (`contracting`). **FAILED_OTHER** (`insufficient_data`) |
| N→E | `expanding` | **FAILED_REVERTED** (`neutral`). **FAILED_CONTRACTED** (`contracting`). FAILED_OTHER |
| E→N | `neutral`, recorded as CONFIRMED_NEUTRAL; or `contracting`, recorded as CONFIRMED_CONTRACTED | **FAILED_REEXPANDED** (`expanding`). FAILED_OTHER |
| B→D | directional with sign s | **NORMALISED** (`intermediate`). **FAILED_REVERTED** (`balanced`). **OPPOSITE** (directional −s). FAILED_OTHER |
| D→B | `balanced` | **NORMALISED** (`intermediate`): direction ended without balance. **FAILED_RESUMED** (directional s). **REVERSED** (directional −s). FAILED_OTHER |

**Additional terminal outcomes** (all types):

| Outcome | Meaning |
|---|---|
| **CENSORED_SESSION_END** | Session ended before t₁ + C. Structural (§5) |
| **CENSORED_DATA** | Window contains invalid bars that make the decision value `insufficient_data` |

**Post-terminal diagnostic events** (separate records; they never alter the terminal):

| Event | Meaning |
|---|---|
| **REVERTED_AFTER_CONFIRMATION** | Confirmed value returns to the source within the same session |
| **NORMALISED_AFTER_CONFIRMATION** | VOL-UP / DIR-ON only: confirmed value leaves the target to neutral / intermediate within the session |

**Rationale.**
* GMI-1.5 showed FAILED_OTHER was in practice normalisation (100% neutral for C→E; 99% intermediate for B→D).
* Making it a named outcome removes the ambiguity without changing any threshold.
* E→N and D→B make normalisation observable as a transition in its own right, as well as an outcome.

## 5. Late-session handling (GMI-1.5 R3)

**Decision.** Candidates are still opened at any bar (every initial signal is preserved). A candidate with
**t₁ + C > 12** is flagged **LATE** at t₁. Its unresolved terminal is CENSORED_SESSION_END.

| Report | Population |
|---|---|
| Primary lifecycle metrics (confirmation, failure, normalisation rates) | **Resolvable** candidates only (t₁ + C ≤ 12) |
| LATE candidates | Counts and early confirmations (before the session end), separately |

**Rejected alternative: continuing into the next session.**
* The 30-min RTH state is not defined over the overnight gap. Bridging would mix overnight information into an
  intraday transition.
* It would also make censoring depend on next-day data that is not available at the decision.
* It is recorded as a possible future extension only.

**Rationale.** In SUI-1, all censoring was structural (B→D t₁ ≥ 7; C→E t₁ ≥ 10). Separating it prevents structural
censoring from diluting lifecycle rates.

## 6. Retrospective onset estimator that does not reward negative delays (GMI-1.5 R6)

| Element | Design | Rationale |
|---|---|---|
| Window | Fixed, symmetric: chain positions [t₁ − 6, t₁ + 6], allowed to cross into the previous session(s) of the same chain (**retrospective use only**). It must be complete (13 valid bars), else `NA_INCOMPLETE` | GMI-1.5: negative delays concentrated where the window was session-truncated (73–80% negative at t₁ ≤ 5 vs 37–41% at t₁ ≥ 6) |
| Series | C→E / N→E: ln ρ. E→N: −ln ρ. B→D: s·r/σ_slot. D→B: −s·r/σ_slot | A single sign convention: the change is an increase in x |
| Estimator | Single mean-shift, least squares, each segment ≥ 3 points. Onset t₀ = first bar of the second segment. **Onset interval** = all splits with SSE ≤ SSE_min + 3.84·σ̂²_pooled (likelihood-ratio 95% set) | An uncertainty interval exposes weak fits instead of reporting a point as truth |
| Detection-accuracy classes | d = t₁ − t₀ | — |
| | **ACCURATE**: 0 ≤ d ≤ 2 **and** interval width ≤ 3 | Signal at or shortly after the onset |
| | **LATE**: d > 2 | — |
| | **EARLY**: d < 0. Signal before the estimated onset, i.e. anticipation **or** estimator error. **Never counted as accurate** | Owner requirement |
| | **AMBIGUOUS**: interval width > 3 | — |
| | **NA_INCOMPLETE** | — |
| Primary criterion (draft; A4-style) | Share ACCURATE among non-NA ≥ 0.50 **and** share LATE ≤ 0.25, per sufficient cell. EARLY and AMBIGUOUS are reported, never pooled with ACCURATE | Two-sided by construction. The 0.50 / 0.25 values are a-priori judgements (prereg draft §6) |
| Validation | Synthetic gates with known onsets, including truncated and noisy cases (synthetic design SYN-S2-9) | The estimator's own bias must be known before real data |

## 7. Smoothing window: is an odd length justified?

### 7.1 Analytic properties (a single high bar of size h among lows ℓ)

| Window | How S is formed | Single spike h in the window | Effect |
|---|---|---|---|
| 4 (SUI-1) | Mean of the 2nd and 3rd order statistics | S = mean of the two largest lows | The spike cannot by itself raise S ≥ 1.5, but it **does** raise S above the low level, so the confirmed state drifts to `neutral` (the D2 normalisation mode) |
| 3 | An actual sample value (2nd largest) | S = the larger low | Same protection. Responds after 2 high bars (faster) |
| 5 | An actual sample value (3rd largest) | S = the largest of the lowest three | Stronger protection; needs 3 high bars (slower) |

### 7.2 Assessment

* **An odd window is not needed to fix the GMI-1.5 issues.** The "neutral after spike" effect comes from the
  variability of the low bars and appears with any window length. It is now handled by the NORMALISED outcome
  (§4.3), not by smoothing.
* **An odd window has one genuine advantage: interpretability.** S is then an observed bar value, with "at least
  ⌈w/2⌉ of w bars" semantics.
* **The decision is DESIGN.** Keep **w = 4 as primary** (continuity; no change to an a-priori constant). Evaluate
  w = 3 and w = 5 **only on synthetic data** against pre-declared criteria (synthetic design SYN-S2-10).
  Adoption of a variant would require:
  * a derived latency and false-alarm advantage on synthetic data;
  * owner approval before any real data.
* **No historical comparison of windows is permitted.** That would be tuning on explored data.

## 8. M8 agreement methodology (GMI-1.5 R7)

| Element | Design | Rationale |
|---|---|---|
| History source | **Calendar-contiguous** valid 30-min bars of included and short sessions in the segment, regardless of chain breaks. Bars with > 15 imputed minutes are excluded | Removes the chain-local 600-bar barrier (only 1.6–4.2% computable in D2) |
| Governed computation | Governed `true_range`, `average_true_range(14)`, `rolling_range(20)`, `ema_close(50, burn_in 12)` and `regime._classify_raw`. Read-only; burn-in **unchanged** (600 bars ≈ 46 sessions of history) | No adaptation of governed constants |
| Expected coverage | About 46 sessions of warm-up per segment, so roughly 97% of evaluations computable (derived from counts, not from outcomes) | — |
| Secondary comparison | Session scale: SUI-2 session-close projection vs `mr1.conditions` (existing governed-on-session adaptation) | Timescale-matched alternative |
| Agreement statistics | Cross-tab; Cohen's κ on a **pre-declared coarse mapping** (trend / expansion / compression / balanced / other); share of agreement where both are labelled | — |
| Status | DIAGNOSTIC, UNVALIDATED adaptation; never used to change definitions | Governed table built for 1-h XAU/USD |

## 9. End-to-end flow (unchanged planes; new layers shaded in text)

```
frozen loader -> sessions (short sessions kept in chain; bars with >15 imputed minutes invalid)
   -> SUI-1 state functions (rho, S[w=4], D, F, raw, 2-eval confirmation)        [reused, unchanged]
   -> SUI-2 transition families (VOL-UP, VOL-DOWN, DIR-ON, DIR-OFF)              [new]
   -> versioned records: SIGNAL(disposition) / CANDIDATE / terminal / post-terminal events + LATE flag
   -> RecordStore (mr1 PITStore)                                                 [reused]
retrospective: onset estimator v2 -> SideStore (separate; never an input)         [new]
diagnostic: M8 v2 (contiguous history) -> report only                             [new]
```

## 10. Governance summary

* SUI-1 is frozen; D2 is INSUFFICIENT_EVIDENCE; nothing is reclassified.
* Every new constant has a stated rationale and is set before data. None is tuned on historical performance.
* Any SUI-2 run on CME NQ 2010–2021 is **EXPLORATORY**: it is hindsight-informed by GMI-1.5. No confirmation claim is
  made on explored data.
* Confirmation needs data not used in design (`SUI2_DATA_REQUIREMENTS.md`).
