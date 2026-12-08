# SUI-2 Specification Freeze Report (GMI-1.6)

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Authority | Owner message "AURUM GMI-1.6 — SUI-2 SPECIFICATION FREEZE AUTHORIZATION", plus owner decisions S-1 / S-2 (answered during the freeze) |
| Status | **SPECIFICATION FROZEN** (`research/mbil/FREEZE_RECORD_SUI2_SPEC.json`). **Implementation and synthetic execution are NOT authorised** |
| Cost | £0. No SUI-2 engine code; no market data; no SUI-1 rerun; no downloads; no protected data |

## 1. Frozen package

| File | Role |
|---|---|
| `SUI2_PREREGISTRATION.md` v1.0 | **Governing specification**: definitions, lifecycle, metrics, onset estimator, M8 v2, acceptance |
| `SUI2_SYNTHETIC_SPEC.md` v1.0 | Synthetic gates, the frozen threshold rule, derived expected values, the window-selection outcome, assumptions and limitations |
| `derive_sui2.py` + `out_derivations_v2/sui2_derivations.json` | Engine-independent generator-level derivation (seed 20261121) and its results (governing) |
| `out_derivations/sui2_derivations.json` | Derivation run 1 (directional C = 6). Preserved; superseded by v2 after owner decision S-1 |
| `SUI2_ARCHITECTURE.md`, `SUI2_PREREGISTRATION_DRAFT.md`, `SUI2_SYNTHETIC_TEST_DESIGN.md`, `SUI2_LEAKAGE_AND_LIFECYCLE_AUDIT.md`, `SUI2_DATA_REQUIREMENTS.md`, `SUI2_DEVELOPMENT_PLAN.md` | Design package (rationale). Where they differ, the v1.0 preregistration governs (its §10) |

## 2. Owner decisions incorporated

| # | Decision | Where |
|---|---|---|
| 1 | D→B trigger = absence of continuation, s·F_b ≤ 0 (continuation ⇔ s·F_b > 0). An opposite-direction move (s·F_b ≤ −2.0) is the separate class **OPPOSITE_MOVE**. REVERSED is a separate outcome, never merged with NORMALISED | Prereg §4.2, §4.3 |
| 2 | E→N confirmation window 3 bars, frozen confirmation semantics; exact lifecycle documented | Prereg §4.3 |
| 3 | A bar with > 15 imputed minutes is invalid (exactly 15 is not). Observed / leading-missing / imputed minutes and missing / invalid / valid bars are distinguished. Imputation-touched windows can never yield contracting, neutral, balanced or intermediate. Baselines use zero-imputed bars | Prereg §2 |
| 4 | G4: accuracy ≥ 0.50 and lateness ≤ 0.25, with exact numerator (ACCURATE / LATE) and denominator **N_est = ACCURATE + LATE + EARLY + AMBIGUOUS**. EARLY and AMBIGUOUS are never excluded; negative d is never accurate; uncertainty interval; two-sided classes. Shares over N_all are also reported | Prereg §6 |
| 5 | Short sessions contribute valid bars only within their own session. **No overnight bridging** for any intraday state, smoothing, confirmation or source look-back. M8 uses continuous history, keeps its original 600-bar warm-up, and applies its own data-quality control | Prereg §3, §7 |
| S-1 | **Directional confirmation window C = 3** | Prereg §4.3, §10 |
| S-2 | **G4 diagnostic-only for B→D / D→B** | Prereg §6, §9 |

## 3. Why S-1 and S-2 were needed (derivation run 1; disclosed)

* **S-1.** Under session-local state, directionality D exists from bar 5 and is confirmed from bar 6, so B→D and D→B
  can trigger only at b ≥ 7. With C = 6, t₁ + 6 > 12 always: every directional candidate would be LATE.
  * Run 1: the B→D conditional set was empty.
  * Run 1: D→B was 73% / 92% CENSORED_SESSION_END.
* **S-2.** The onset estimator is accurate for volatility: 94–97% ACCURATE at δ = 0–2, and 92–96% EARLY at δ < 0.
  For direction it is not: 41–47% ACCURATE and about 41% AMBIGUOUS even with a correctly timed signal.

## 4. Key derived results (v2)

| Item | Result |
|---|---|
| C→E onset | Compression confirmed by b5: 0.965; C→E at 6: 0.957; confirmed: 0.995 |
| N→E onset | N→E at 6: 0.867; confirmed: 0.999 |
| Compression → spike → normal | C→E at 6: 0.963 |
| | Terminal: NORMALISED 0.909, CONFIRMED 0.045, FAILED_REVERTED 0.046. Normalisation is now a distinct, dominant outcome |
| E→N | t₁ ∈ [7, 10]: 0.988; confirmed: 0.990 |
| D→B, balance scenario | Resolvable: 0.680 |
| | Terminal: NORMALISED 0.583, CONFIRMED 0.178, RESUMED 0.239, REVERSED 0.0004 |
| D→B, reversal scenario | Terminal: REVERSED 0.080; OPPOSITE_MOVE trigger 0.235 |
| B→D onset | Conditional set 0.292; t₁ ∈ [8, 9]: 0.581; confirmed: 0.667; sign: 1.000 |
| Null confirmations per session | C→E 0.0003, N→E 0.025, E→N 0.027, B→D 0.0099, D→B 0.0090 |
| Window variants | **Keep w = 4** (frozen rule: w = 3 fails false-confirm 0.086 vs 0.025; w = 5 fails latency 3 vs 2) |
| M8 v2 computability | 405 / 750 evaluations in the 80-session synthetic scenario. About 46 sessions of warm-up; on 1,571 / 1,143-session segments this implies roughly 97% coverage (arithmetic, not data) |

## 5. Assumptions and limitations

See the synthetic specification §3. In particular:
* shared authorship of the derivation and the future engine;
* some scenarios resemble SUI-1 scenarios with known results (disclosed);
* directional types are evidence-limited by the session-local design;
* any NQ 2010–2021 run is **EXPLORATORY** only.

## 6. Status

| Item | Status |
|---|---|
| SUI-2 specification v1.0 | **FROZEN** |
| Implementation and synthetic gate run (S2-3 / S2-4) | **Not authorised.** Awaiting separate authorisation |
| Exploratory NQ run, confirmatory data, MTI-01, GMI-3, prediction ledger, forecasting, trading | **Not authorised** |
| SUI-1 v1.2, D2 verdict INSUFFICIENT_EVIDENCE | Unchanged |

**Stopped. Awaiting authorisation.**
