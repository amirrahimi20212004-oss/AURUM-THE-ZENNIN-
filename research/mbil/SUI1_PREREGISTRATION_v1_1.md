# SUI-1 (State & Transition Observatory) incl. MTI-01: Preregistration v1.1 (FINAL)

| Field | Value |
|---|---|
| Status | **FINAL v1.1.** Published before any SUI-1 code exists. Authorises **D1 (synthetic gates) only**; D2 (real data) needs separate approval |
| Date | 2026-11-19 |
| Supersedes | v1.0 (`SUI1_PREREGISTRATION.md`, preserved byte-identical; SHA-256 `7e9d1752…b7fcd3`) |
| Depends on | `ADR-MBIL-001-CANONICAL-STATE_v1_1.md`; `SUI1_SYNTHETIC_REVISION_GOVERNANCE.md` (A3); `SUI1_REAL_DATA_ACCEPTANCE.md` (A4) |
| Scope | `vol_change`, `directionality` at 30-min RTH with `stability`; transitions C→E and B→D; failures; censoring. **No returns, outcomes, forecasts or P&L** |

## v1.1 changes (all made before any code or data; none uses data evidence)

| # | Change | Source |
|---|---|---|
| P-1 | §2.0 adds exact chain, position, baseline and validity semantics; fixed (non-extending) windows | Owner clarification: "exact deterministic semantics" |
| P-2 | §2.4 adds exact ordering within an evaluation, open-interval semantics, the session-end rule and tie rules | Same |
| P-3 | §2.4 adds **signal events** (every trigger, including suppressed ones) and **post-confirmation reversion** events | Owner: "every initial signal, confirmation, failure, reversion and censoring event must be preserved" |
| P-4 | Inclusion is post-hoc (ADR G10) | Reconciliation (causality) |
| P-5 | §4 gates: exact statistics, denominators and replicate counts for SYN-6, -8, -9, -10 (previously unspecified) | Exactness |
| P-6 | §5 replaced by A4. **F3 becomes a diagnostic. Fewer than 100 confirmed transitions per type per segment = INSUFFICIENT_EVIDENCE** | Owner clarifications |
| P-7 | The calibration rule is replaced by A3 | Owner clarification |
| P-8 | Baseline minimum: ≥ 15 usable values among the 20 baseline sessions per slot (previously unspecified edge case) | Exactness |

---

## 1. Data and exclusions (D2 only; unchanged from v1.0)

| Item | Specification |
|---|---|
| Segment A | CME NQ.FUT 1m, calendar front (`jdata.calendar_front` / `front_minutes`), 2010-06-07 → 2016-12-30; `NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst`, SHA-256 `1aa81ebb…3390d8` |
| Segment B | CME NQ.c.0 1m, 2017-04-03 → 2021-12-31; `NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst`, SHA-256 `ee2435ea…cfcf8c3` |
| Loader | Frozen `research/tpi/framework/build_catalogue.py` (`308cbddf…91ed0`), unchanged |
| Expected session counts | A: 1,684 total / 1,571 included. B: 1,228 / 1,143 (TPI Stage I `session_audit`). A mismatch means STOP |
| Protection | All timestamps < 2022-01-01; protected and contaminated files refused by the common guard |

**D1 uses no market data.** Only synthetic sessions and fixtures are used, and an audit hook fails the run if any
file under `/home/user/aurum_data` is opened (ADR G12).

## 2. Frozen operational definitions

### 2.0 Sessions, chains, positions, baselines, validity (exact)

| Term | Definition |
|---|---|
| Session list Σ | The segment's sessions (CME trading days with ≥ 1 RTH minute), in date order |
| Included | n_rth_bars ≥ 380 **and** no intra-session contract change (the frozen TPI rule). **Known at session end** (post-hoc; ADR G10) |
| Chain | Session sᵢ continues the chain of sᵢ₋₁ iff sᵢ₋₁ is **included** and the contract of sᵢ's first RTH minute equals sᵢ₋₁'s contract. Otherwise sᵢ starts a new chain. (Uses only information known at sᵢ's open) |
| Evaluation / position | Evaluation (s, b), b ∈ 0..12, at the close of 30-min bar b. Positions are numbered consecutively along a chain: 13 per session |
| Baseline B(s) | The 20 most recent **included** sessions strictly before s in Σ. Fewer than 20 → flag `NO_BASELINE` (all bars of s are invalid) |
| Slot baseline (slot b) | `med_b` = median of ln(Hᵦ/Lᵦ) and `σ_b` = sample s.d. (ddof = 1) of rᵦ, over the baseline sessions' **usable** slot-b bars (no leading gap, finite, H ≥ L > 0). Needs ≥ 15 usable values, `med_b` > 0 and `σ_b` > 0; otherwise the bar is invalid |
| Valid bar | No leading-gap minute; O, H, L, C finite and > 0; H ≥ L; every minute's contract equals the contract of the session's first RTH minute; slot baseline available |
| `LOW_QUALITY` | ≥ 5 imputed minutes in the bar. A flag only: the bar can still be valid |

**Fixed windows** (never extended to search for valid bars):
* Sₖ uses positions k−3 … k;
* Dₖ uses k−5 … k;
* Fₖ uses k−1, k.

If any required position is outside the chain or invalid, the quantity is undefined.

### 2.1 Volatility change

| Quantity | Definition |
|---|---|
| ρ | ln(H/L) ÷ `med_slot`, valid bars only |
| Sₖ | Median of ρ at positions k−3 … k |
| Raw `vol_change` | `contracting` if Sₖ ≤ **0.70**; `expanding` if Sₖ ≥ **1.50**; `neutral` otherwise; `insufficient_data` if Sₖ is undefined |

### 2.2 Directionality

| Quantity | Definition |
|---|---|
| r | ln(C/O) within the bar (valid bars only) |
| Dₖ | Σ_{j=k−5..k} rⱼ ÷ √(Σ_{j=k−5..k} σ²_slot(j)) |
| Raw `directionality` | `directional_up` if Dₖ ≥ **2.0**; `directional_down` if Dₖ ≤ **−2.0**; `balanced` if \|Dₖ\| ≤ **0.5**; `intermediate` otherwise; `insufficient_data` if Dₖ is undefined |
| Fₖ | (r_{k−1} + r_k) ÷ √(σ²_slot(k−1) + σ²_slot(k)) |

### 2.3 Confirmation (identical rule for both dimensions)

* At chain position 0: confirmed = `insufficient_data`.
* At k ≥ 1: confirmed_k = raw_k if raw_k = raw_{k−1}; otherwise confirmed_k = confirmed_{k−1}.

(A raw value persisting at two consecutive positions, `insufficient_data` included, becomes the confirmed value.
Causal: uses positions ≤ k only.)

### 2.4 Transition lifecycle

**Types:**

| Type | Source value | Target set | Trigger at k | Window C |
|---|---|---|---|---|
| **C→E** | confirmed `vol_change` = contracting | {expanding} | bar k valid and ρₖ ≥ **1.50** | **3** |
| **B→D** | confirmed `directionality` = balanced | {directional_up, directional_down} | Fₖ defined and \|Fₖ\| ≥ **2.0**; sign s = sign(Fₖ) | **6** |

**Source condition at k.**
* Let W = positions [k−13, k−1] ∩ chain.
* Let j* be the largest j ∈ W with confirmed_j = source value.
* The source holds iff j* exists **and** no position in (j*, k−1] has confirmed ∈ target set.

**Candidate.** Opened at t₁ = k when the trigger holds, the source holds, and no candidate of the same type is open at
k. A candidate is **open** on the closed interval [t₁, terminal evaluation].

**Processing order at each evaluation k** (within one evaluation, records are emitted in this order):
1. **State:** raw and confirmed values at k.
2. **Open candidates** of each type (t₁ < k, same session), in order:
   * **CONFIRMED** at k if k ≤ t₁ + C and confirmed_k ∈ target set (B→D: with sign s);
   * otherwise **FAILED** at k if k = t₁ + C: `FAILED_REVERTED` if confirmed_k = source value, else `FAILED_OTHER`
     (B→D includes the opposite direction).
3. **Trigger:** if the trigger holds at k, emit a **signal event** with disposition:
   * `SUPPRESSED_CANDIDATE_OPEN` if a same-type candidate is open at k (including one that reached its terminal at
     k in step 2);
   * else `NO_SOURCE_CONDITION` if the source does not hold;
   * else `OPENED`, and a **CANDIDATE** version is emitted (t₁ = k).
4. **Post-confirmation reversion** (diagnostic): for each candidate CONFIRMED at t₂ < k in the same session, the
   first k at which confirmed = the source value emits one `REVERTED_AFTER_CONFIRMATION` event.
5. **Session end:** if b = 12, every candidate still open (including one opened in step 3 at k) emits **CENSORED**
   at k.

**Versions** (immutable; ADR G4 / G11):
* CANDIDATE at t₁ (`available_time` = close of t₁);
* exactly one terminal version: CONFIRMED / FAILED_REVERTED / FAILED_OTHER / CENSORED, at its own evaluation.

**Rules:**
* Candidates never cross sessions.
* Types are independent.
* Duration = t₂ − t₁ in positions.

**Stability** at k (per dimension):

| Value | When |
|---|---|
| `transitioning` | A candidate of the corresponding type has t₁ ≤ k and its terminal evaluation is > k |
| `insufficient_data` | Otherwise, if confirmed is `insufficient_data` |
| `stable` | Otherwise |

**Retrospective onset t₀** (RETROSPECTIVE; separate store; never an input):
* Fit a single least-squares mean-shift on x = ln ρ (C→E) or x = s·r/σ_slot (B→D), over positions
  [t₁−6, t₁+6] ∩ same session ∩ valid bars.
* Each segment needs ≥ 2 points. NA if fewer than 8 bars (`RETRO_WINDOW_SHORT`).
* Ties go to the earliest split. t₀ = the first bar of the second segment.
* `available_time` = actual computation time.

### 2.5 Diagnostic stratum (D2 only)

`vol_stratum`: unchanged from v1.0 §2.5 (u30 ratio; fixed cuts 0.80 / 1.25; 250-session history). Not implemented in
D1.

## 3. Metrics (D2; pre-declared)

M1–M8 are as in v1.0 §3. Added:
* **M9:** signal events by disposition per type;
* **M10:** post-confirmation reversions (count, share of CONFIRMED, delay).

Uncertainty: 95% session-block bootstrap (10,000 resamples, seed 20261119).

## 4. Synthetic gates (D1)

### 4.1 Generator (exact)

* **Sessions:** 390 one-minute bars; minute m belongs to bar ⌊m/30⌋.
* **Returns:** the log return of minute m is the sum of 6 sub-steps, each N(μₘ/6, σₘ²/6), with
  σₘ = σ · m_slot · v_bar and σ = 0.0004.
* **Slot multipliers:** m = [1.6, 1.2, 1.0, 0.9, 0.85, 0.8, 0.8, 0.8, 0.85, 0.9, 1.0, 1.2, 1.5].
* **Prices:** log price starts at ln(10,000) and is continuous across minutes and sessions (no overnight gap).
* **Minute bars:**
  * O = the price at minute start (the previous close);
  * H / L = max / min over the start point and the 6 sub-step points;
  * C = the last point;
  * each converted with exp and rounded to the nearest 0.25;
  * volume = 1 per minute.
* **Calendar:** consecutive weekdays from 2001-01-02 (synthetic labels); contract `SYN`; every session full and
  included unless the scenario modifies it.
* **Warm-up:** 25 sessions with v = 1, μ = 0 precede the scenario session(s). The scenario session is index 25.
* **Seeds:** `SeedSequence(20261119)`. Scenario *i* (SYN-1…SYN-8 → 1…8, SYN-9 → 9, SYN-10 → 10) uses child *i*;
  replicate *r* uses grandchild *r*.
* **Drift (SYN-4):** σ_bar(b) = σ · m_b · √30; μₘ = 1.5 · σ_bar(b) / 30 per minute on bars 6–12.

### 4.2 Gates

Every statistic below is computed on the scenario session unless stated. "First candidate" means the first candidate
of that type opened in the scenario session.

| ID | Scenario (replicates) | Gate statistics (all must hold) |
|---|---|---|
| SYN-1 | v = 0.5 on bars 0–5, v = 3 on bars 6–12 (1,000) | (a) share with confirmed `vol_change` = contracting at b = 5 ≥ 0.95; (b) share whose first C→E candidate has t₁ = b 6 ≥ 0.95; (c) share whose first C→E candidate is CONFIRMED (hence t₂ ≤ t₁+3) ≥ 0.90 |
| SYN-2 | Null v = 1, sessions 25–64 (200) | (a) CONFIRMED C→E ÷ (200 × 40 sessions) ≤ 0.05; (b) share of the 200 × 40 × 13 evaluations with confirmed `vol_change` = contracting ≤ 0.05 |
| SYN-3 | v = 0.5 except bar 7 with v = 5 (1,000) | (a) share with a C→E candidate at t₁ = b 7 ≥ 0.90; (b) among those, share whose candidate is FAILED_REVERTED ≥ 0.90; (c) share of all replicates with any C→E CONFIRMED ≤ 0.05 |
| SYN-4 | v = 1; μ = 0 on bars 0–5; drift on bars 6–12 (1,000) | **Conditional set:** the B→D source holds at b = 6, and no B→D candidate with t₁ < 6 has terminal ≥ 6. Among the conditional set, the first B→D candidate with t₁ ≥ 6: (a) t₁ ∈ [6, 8] in ≥ 0.80; (b) CONFIRMED in ≥ 0.80; (c) sign +1 in ≥ 0.99 of the confirmed. The conditional-set rate is reported |
| SYN-5 | Null v = 1, sessions 25–64 (200) | (a) CONFIRMED B→D ÷ 8,000 sessions ≤ 0.15; (b) rate₄ ≥ 5 × rate₀. rate₄ = share of all SYN-4 replicates with ≥ 1 B→D CONFIRMED at b ∈ [6, 12]; rate₀ = share of the 8,000 null sessions with ≥ 1 B→D CONFIRMED at b ∈ [6, 12] (if rate₀ = 0, (b) holds) |
| SYN-6 | v = 0.4 on even bars, 2.5 on odd bars (1,000) | In **every** replicate, confirmed changes ≤ max(1, 0.5 × raw changes). Changes are counted between consecutive evaluations b−1 → b, b = 1..12, for `vol_change` |
| SYN-7 | v = 0.5 on bars 0–10, v = 3 on bars 11–12 (1,000) | In **every** replicate: a C→E candidate with t₁ = 11 exists, its terminal is CENSORED, and no C→E is CONFIRMED in the session |
| SYN-8 | Null v = 1; the scenario session has minutes 0–2 missing (leading gap) and minutes 125–130 missing (internal); sessions built through the **frozen** `build_sessions` (200) | In every replicate: bar 4 has `LOW_QUALITY`; bar 0 is invalid; no signal event or candidate at any invalid bar; the session has 381 RTH bars and is included |
| SYN-9 | The SYN-1 scenario plus one appended null session (50) | Truncation at every evaluation of the last 2 sessions (26 per replicate): records with `available_time` ≤ T from the truncated run are byte-identical (canonical JSON) to the full run's records with `available_time` ≤ T. **0 mismatches** |
| SYN-10 | The SYN-3 scenario (200) | Main-store content hash identical in 100% after: (i) writing t₀ records to the retrospective store; (ii) injecting arbitrary t₀ values; (iii) writing random "future outcomes" to a separate outcome store. Plus: an AST allow-list test on the state and transition modules, and `as_of(T)` returns 0 retrospective rows for any T earlier than their computation time |

**Rules for the gate run:**
* **DESIGN_INVALID** if any gate fails. The run stops, and A3 governs any revision.
* The gate run happens **once**, on the frozen code, after its hash is recorded.

## 5. Real-data acceptance

See `SUI1_REAL_DATA_ACCEPTANCE.md` (A4). It is not applicable in D1.

## 6. Leakage audit

Unchanged from v1.0 §6 (no full-sample threshold imported; retrospective isolation; three independent times), with
the AST allow-list in §7.

## 7. D1 implementation plan (GMI-1)

**Location:** `research/mbil/sui1/`.

| File | Role |
|---|---|
| `guards.py` | **Common protected-data guard:** wraps the frozen TPI `guard`; additionally refuses the derived files `market.pkl` and `bias.npy` (they contain holdout-period values), the `NQ_1m_2022_2026` sidecar and any path with a 2022+ date; asserts timestamps < 2022-01-01; frozen-hash checks; the AST allow-list checker; the D1 data-isolation audit hook |
| `sessions.py` | **Futures session and roll rules:** RTH constants; frozen `jdata.trading_day` / `contract_expiry` / `calendar_front` re-exported unchanged; inclusion rule; chain rule; evaluation timestamps (ET → UTC) |
| `availability.py` | **Availability timestamp controls:** record schema with independent event / available / recorded times; a versioned record store over the unchanged `mr1.pit_store.PITStore`; `as_of`; a separate retrospective store; an outcome-store stub for SYN-10 |
| `bars30.py` | 30-min bars from session arrays |
| `state.py` | Baselines, ρ, S, r, D, F, raw and confirmed values |
| `transitions.py` | Lifecycle (§2.4) → versioned records, signal events, reversion events |
| `engine.py` | Assembles state records + transitions + stability (one causal pass) |
| `retro.py` | t₀ (writes only to the retrospective store) |
| `synth.py` | Generator (§4.1) |
| `gates.py` | SYN-1…SYN-10 statistics |
| `run_d1.py` | Hash checks, then the audit hook, then the gates; write-once outputs in `research/mbil/sui1/out_d1/` |
| `tests/` | Unit tests (hand-constructed cases) and guard / isolation / parity tests |

**Allow-list** (`state.py`, `transitions.py`, `engine.py`, `bars30.py`): standard library, `numpy`, and the SUI-1
modules `bars30`, `state`, `transitions`, `sessions`. `retro`, `gates`, `synth` and any outcome module are
forbidden.

**Reused unchanged** (pinned):

| File | SHA-256 prefix |
|---|---|
| `build_catalogue.py` | `308cbddf…` |
| `tpi_catalogue.py` | `b3a6c507…` |
| `jdata.py` | `2aa65f2d…` |
| `mr1/pit_store.py` | `8ab31e57…` |

**Not in D1:**
* `evaluate.py`;
* `diagnostics.py` (M8);
* `vol_stratum`;
* the real-data runner.

## 8. Cost

£0. D1: synthetic only. No network, purchases, paid services, 2022+ data or live trading.
