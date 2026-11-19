# SUI-1 (State & Transition Observatory) incl. MTI-01: Preregistration (PROPOSED; 2026-11-19)

**Status.** For owner review. **Nothing is implemented. MTI-01 is not executed.** This document freezes the
operational definitions, metrics and acceptance thresholds **before any code is written or any data is evaluated**.

**Depends on.** `ADR-MBIL-001-CANONICAL-STATE.md` (PROPOSED).

**Scope.**
* Dimensions `vol_change` and `directionality` at the 30-minute RTH timescale, with `stability`.
* Two transition types, **compression → expansion (C→E)** and **balanced → directional (B→D)**, plus failed
  transitions.
* **No returns, outcomes, forecasts or P&L.**

## 1. Data and exclusions (exact)

| Item | Specification |
|---|---|
| Segment A | CME NQ.FUT 1m, all outrights, calendar front (`jdata.calendar_front` / `front_minutes`), trading days 2010-06-07 → 2016-12-30. File `NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst`, SHA-256 `1aa81ebb…3390d8` |
| Segment B | CME NQ.c.0 1m, 2017-04-03 → 2021-12-31. File `NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst`, SHA-256 `ee2435ea…cfcf8c3` |
| Loader | The **frozen** TPI Stage I loader `research/tpi/framework/build_catalogue.py` (`load_nq`, `build_sessions`, `vol_units`, `guard`), imported unchanged (file SHA-256 `308cbddf…91ed0`, equal to its freeze record) |
| Sessions | RTH 09:30–16:00 ET. Excluded: sessions with < 380 RTH 1m bars; sessions with an intra-session contract change. Internal missing minutes are flat-filled by the loader (flagged `imputed`); leading gaps stay empty. Expected session counts = TPI Stage I `session_audit` (A: 1,684 total, 1,571 included; B: 1,228 total, 1,143 included). A mismatch → STOP |
| Evaluation set | Included sessions that have 20 prior included sessions in the same segment (slot baselines). Normalisers restart per segment (no bridging across the 2017 data gap or the source change) |
| Protected | Loader asserts all timestamps < 2022-01-01. The 18 protected / contaminated files are refused by name. No ES, mbp-1, LSE or BigQuery data is used |
| Cost | £0. Held files only. No network access needed |

## 2. Frozen operational definitions

**Notation:**
* *k* = a 30-min evaluation (13 per session, bar closes 10:00 … 16:00);
* bars are built from the session's 1m bars;
* `slot(k)` ∈ 0..12;
* "prior baseline" = the previous 20 included sessions in the segment.

### 2.1 Volatility change (compression / expansion)

| Quantity | Definition |
|---|---|
| ρₖ | ln(Hₖ/Lₖ) ÷ median of ln(H/L) at `slot(k)` over the prior baseline. Invalid if the bar contains leading-gap minutes |
| Sₖ | Median of ρ over the last 4 valid bars (may include the previous session's last bars) |
| Raw state | `contracting` if Sₖ ≤ **0.70**; `expanding` if Sₖ ≥ **1.50**; `neutral` otherwise; `insufficient_data` with < 4 valid bars |
| **Compression** | Confirmed `vol_change` = contracting |
| **Expansion** | Confirmed `vol_change` = expanding |

### 2.2 Directionality (balance / directional)

| Quantity | Definition |
|---|---|
| rⱼ | ln(Cⱼ/Oⱼ) **within** each 30-min bar (no overnight or roll gaps) |
| σ_slot | Standard deviation of r at that slot over the prior baseline |
| Dₖ | Σ_{j=k−5..k} rⱼ ÷ √(Σ σ_slot(j)²) (6 valid bars). Under a driftless random walk, Dₖ ≈ N(0,1) |
| Raw state | `directional_up` if Dₖ ≥ **2.0**; `directional_down` if Dₖ ≤ **−2.0**; `balanced` if \|Dₖ\| ≤ **0.5**; `intermediate` otherwise; `insufficient_data` with < 6 valid bars |
| **Balance** | Confirmed = balanced |
| **Directional** | Confirmed = directional_up / directional_down |
| Fₖ (fast signal) | (r_{k−1} + rₖ) ÷ √(σ²_slot(k−1) + σ²_slot(k)) |

### 2.3 Confirmation (hysteresis, both dimensions)

* The confirmed value changes to X when the raw value is X at **two consecutive evaluations** (k−1, k).
* Until a raw value has persisted twice, the confirmed value is `insufficient_data`.
* The rule is causal: it uses only evaluations ≤ k.

### 2.4 Transition lifecycle (real-time fields use data ≤ the evaluation only)

| Term | C→E | B→D |
|---|---|---|
| **Source condition** at k | Confirmed `vol_change` = contracting at some evaluation in [k−13, k−1], and no confirmed `expanding` since | Confirmed `directionality` = balanced at some evaluation in [k−13, k−1], and no confirmed directional since |
| **First detectable signal t₁** | First k under the source condition with **ρₖ ≥ 1.50** (single bar, unsmoothed), with no C→E candidate open | First k under the source condition with **\|Fₖ\| ≥ 2.0**, with no B→D candidate open. Sign s = sign(Fₖ) |
| **Confirmation t₂** | First evaluation in [t₁+1, t₁+**3**] at which confirmed `vol_change` = expanding | First evaluation in [t₁+1, t₁+**6**] at which confirmed `directionality` = directional with sign s |
| **Failure** | No confirmation by t₁+3 → **FAILED_REVERTED** if confirmed = contracting at t₁+3, otherwise **FAILED_OTHER** | No confirmation by t₁+6 → **FAILED_REVERTED** if confirmed = balanced at t₁+6, otherwise **FAILED_OTHER** (includes the opposite direction) |
| **Censoring** | The session ends before confirmation or failure is decided → **CENSORED** (candidates never cross sessions) | Same |
| **Duration** | t₂ − t₁ (bars) | t₂ − t₁ |

**Versioning.** Each candidate produces immutable versions:
* CANDIDATE at t₁ (`available_time` = close of t₁);
* then exactly one terminal version: CONFIRMED at t₂, FAILED at t₁+C, or CENSORED at session end.

**Retrospective onset t₀ (RETROSPECTIVE; separate store).**
* A single mean-shift change point (least squares, ≥ 2 points per segment).
* Fitted on x = ln ρ (C→E) or x = s·r/σ_slot (B→D), over [t₁−6, t₁+6] ∩ the same session ∩ valid bars.
* t₀ = the first bar of the second segment.
* NA if fewer than 8 bars (flag `RETRO_WINDOW_SHORT`).
* `available_time` of t₀ = actual computation time.
* **Never an input to state or transition code.**

### 2.5 Diagnostic stratum (not a state input)

`vol_stratum` = session u30 (frozen TPI `vol_units`, prior 20 sessions) ÷ the median u30 of the previous 250 included
sessions:
* low < 0.80;
* normal 0.80–1.25;
* high > 1.25;
* `insufficient` without 250 prior sessions.

The cut-points are fixed constants, not sample quantiles.

## 3. Metrics (pre-declared)

| ID | Metric | Label |
|---|---|---|
| M1 | Candidates, CONFIRMED, FAILED_REVERTED, FAILED_OTHER, CENSORED per type: totals, per 100 sessions, per year, per segment, per `vol_stratum` | OBSERVED |
| M2 | Confirmation rate = confirmed / (confirmed + failed) | OBSERVED |
| M3 | False-alarm rate = FAILED_REVERTED per 100 sessions | OBSERVED |
| M4 | Flap rate = confirmed-value changes per session per dimension (and raw changes) | OBSERVED |
| M5 | Confirmation latency t₂ − t₁ | OBSERVED |
| M6 | Detection delay t₁ − t₀; share with delay ≤ 2 bars (confirmed candidates) | **RETROSPECTIVE** |
| M7 | Time of day of t₁; quality-flag shares | OBSERVED |
| M8 | Agreement diagnostic: projection (ADR §2) vs the governed `RegimeEngine` raw condition table (research defaults) evaluated on the same 30-min bars. Cross-tab only | DIAGNOSTIC (governed engine applied out of its design timescale: UNVALIDATED adaptation) |

**Uncertainty.** Rates get 95% session-block bootstrap CIs (10,000 resamples, seed 20261119).

## 4. Synthetic test cases and expected results (gates)

**Generator:**
* 1-minute log returns ~ N(μ, (σ·m_slot·v)²), with σ = 0.0004.
* U-shaped slot multipliers m = [1.6, 1.2, 1.0, 0.9, 0.85, 0.8, 0.8, 0.8, 0.85, 0.9, 1.0, 1.2, 1.5].
* Scenario multiplier v and drift μ as below.
* Minute OHLC from 6 sub-steps; prices rounded to 0.25 at a level of about 10,000.
* 25 warm-up sessions with v = 1 precede each scenario.
* Seed 20261119.

| ID | Scenario | Expected result (gate) |
|---|---|---|
| SYN-1 | v = 0.5 on bars 0–5, then v = 3 on bars 6–12 (1,000 replicates) | Compression confirmed by bar 5 in ≥ 95%; t₁ = bar 6 in ≥ 95%; CONFIRMED by t₁+3 in ≥ 90% |
| SYN-2 | Null: v = 1, 40 sessions (200 replicates) | Confirmed C→E ≤ 0.05 per session; confirmed-contracting share of evaluations ≤ 5% |
| SYN-3 | Single-bar spike: v = 0.5 except bar 7 with v = 5 (1,000) | Candidate at bar 7 in ≥ 90%; of those, FAILED_REVERTED ≥ 90%; CONFIRMED ≤ 5% |
| SYN-4 | Directional onset: v = 1; drift 0 on bars 0–5, then drift = 1.5 σ_bar per bar on bars 6–12 (1,000) | Conditional on the source condition holding at bar 6 and no B→D candidate open at bar 6: t₁ ∈ [6, 8] in ≥ 80%; CONFIRMED by t₁+6 in ≥ 80%; correct sign in ≥ 99% of confirmed. Source-condition rate reported |
| SYN-5 | Random-walk null (200 replicates × 40 sessions) | Confirmed B→D ≤ 0.15 per session; the SYN-4 confirmed rate in bars 6–12 ≥ 5 × the null rate in the same window |
| SYN-6 | Flapping: v alternates 0.4 / 2.5 every bar for one session (1,000) | Confirmed `vol_change` changes ≤ max(1, 0.5 × raw changes) per session |
| SYN-7 | Session-end: compression, then v = 3 at bar 11 (1,000) | t₁ = 11 and status CENSORED in 100%; never CONFIRMED |
| SYN-8 | Data quality: 6 imputed minutes in a bar; 3 leading missing minutes | LOW_QUALITY flag set; the leading-gap bar invalid; no candidate on invalid bars (100%) |
| SYN-9 | Causality on synthetic data | Truncating after every evaluation reproduces all earlier records (0 mismatches) |
| SYN-10 | Leakage mutation | Injecting t₀ values and arbitrary future "outcomes" into the separate stores leaves every state and transition record byte-identical (100%) |

**Synthetic calibration rule.**
* If a gate fails, the run stops with **DESIGN_INVALID**.
* A threshold or window may be revised **only on synthetic evidence, only before any real data is loaded**, as a
  new recorded version approved by the owner.
* Once the real-data run starts, every definition in §2 is frozen.

## 5. Real-data acceptance (feasibility, not efficacy)

| ID | Criterion |
|---|---|
| F1 | Causal truncation on 200 seeded real sessions: **0 mismatches** |
| F2 | ≥ 100 CONFIRMED transitions per type in each segment (enough to characterise) |
| F3 | Mean confirmed-value changes ≤ 3 per session per dimension (usable as a context variable) |
| F4 | Confirmed candidates: median t₁ − t₀ ≤ 2 bars and ≥ 50% with ≤ 2 bars (RETROSPECTIVE) |
| F5 | Rebuild reproduces the identical content hash |
| F6 | All leakage tests (§6) pass on the real run |

| Verdict | Condition |
|---|---|
| **FEASIBLE** | All SYN gates and F1–F6 |
| **PARTIAL** | All SYN gates and F1, F5, F6; one or more of F2–F4 fail (reported with reasons) |
| **NOT_FEASIBLE** | Otherwise |

No verdict concerns profitability.

**Diagnostics** (reported, never used to change definitions):
* by year and segment;
* by `vol_stratum`;
* by time of day;
* failure subtypes;
* durations;
* the M8 agreement cross-tab.

## 6. Leakage audit

### 6.1 Existing full-sample thresholds that could enter SUI-1

| Item (location) | Full-sample? | Enters SUI-1? |
|---|---|---|
| R1 Stage 0 volatility terciles (`tpi/r1_stage0.py`, `u_ratio.quantile`) | Yes | **No** (not imported; allow-list test) |
| TPI Stage I.5 stratification tercile cuts (`stage1_5/stratification_check.py`) | Yes | **No** |
| TPI Stage II matching: pooled-sd standardisation, `vol_tercile` qcut, propensity models (`stage2_design/*`) | Yes | **No** |
| TPI Stage I.5 placebo comparability SMDs | Yes (descriptive) | **No** |
| TPI `vol_units` u30/u1 (`build_catalogue.py`) | No: prior 20 sessions | Yes (diagnostic stratum only) |
| `intelligence.RegimeEngine` thresholds | No: a-priori research defaults | Diagnostic M8 only |
| `analytics.regime` constants (2%, 10%) | No: a-priori | **No** |
| `mr1/conditions.py` percentile | No: trailing | **No** |
| SUI-1 constants (0.70 / 1.50 / ±2.0 / 0.5 / persistence 2 / windows 4, 6, 13 / C = 3, 6) | A priori, set here before data | Yes (frozen) |

### 6.2 Retrospective fields cannot enter real-time records

* t₀ and every M6 quantity exist only in the retrospective store and the report.
* State and transition modules may import only an allow-list: `numpy`, `pandas`, the frozen loader, `mr1.pit_store`
  and SUI-1's own state, transition and bar modules. The retrospective and evaluation modules are excluded.
* The allow-list is enforced by an AST test, and SYN-10 is the mutation test.
* Retrospective rows have `available_time` = computation time, so `as_of` excludes them structurally (ADR G5).

### 6.3 Event time and availability time preserved independently

Every record stores `event_time`, `available_time` and `recorded_time` as distinct fields. Tests check:
* `available_time ≥ event_time`;
* the CANDIDATE and terminal versions carry their own `available_time`;
* `as_of(t₁ + δ)` returns CANDIDATE for δ < t₂ − t₁;
* `recorded_time` is excluded from content hashes, so rebuilds are deterministic.

## 7. Implementation plan (not started)

**Minimum new code:** a new folder `research/mbil/sui1/`.

| File | Role |
|---|---|
| `guards.py` | Imports the frozen TPI `guard`. Allow-list AST checker. Pre-run hash check of the imported frozen files against their freeze records |
| `bars30.py` | 30-min bars from the loader's session arrays |
| `state.py` | ρ, S, r, σ_slot, D, F; raw and confirmed values; StateRecords |
| `transitions.py` | Lifecycle state machine → versioned TransitionEvents |
| `store.py` | Thin wrapper over the unchanged `mr1.pit_store.PITStore`: one store for state and transitions, a **separate** instance for retrospective rows |
| `retro.py` | Single change point (writes only to the retrospective store) |
| `synth.py` | Generator |
| `evaluate.py` | Metrics and bootstrap |
| `diagnostics.py` | M8 cross-tab, using governed `aurum_core.intelligence.regime` functions read-only |
| `run_sui1.py` | Write-once outputs |
| `tests/` | SYN-1…SYN-10 plus unit tests |

**Reused unchanged:**

| Component | Pinned hash or note |
|---|---|
| `research/tpi/framework/build_catalogue.py` | `308cbddf…` |
| `research/tpi/framework/tpi_catalogue.py` | `b3a6c507…`; only `touch_episodes` is not needed |
| `research/joint/jdata.py` | Via the loader |
| `research/market_intelligence/mr1/pit_store.py` | `8ab31e57…` |
| `aurum_core.intelligence.regime` | Diagnostic only |

**Tests and acceptance:** SYN-1…SYN-10 (§4); F1–F6 (§5); the AST allow-list; frozen-file hash checks; content-hash
determinism.

**No existing frozen research is modified.** The run refuses to start if any pinned hash differs. Outputs are written
only under `research/mbil/sui1/out/` (small) and `/home/user/aurum_data/mbil/` (large, outside git), write-once.

## 8. Cost and data confirmation

* **£0** additional spending.
* Only the two held CME files above.
* **No 2022+ data**; the protected and contaminated files are refused.
* No external purchases, paid services, BigQuery, network fetches, live or paper trading.
