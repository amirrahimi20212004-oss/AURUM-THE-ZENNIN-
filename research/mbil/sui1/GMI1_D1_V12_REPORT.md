# GMI-1 / SUI-1 v1.2 Synthetic Report

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Authority | Owner message "GMI-1 / SUI-1 — AUTHORISATION FOR CONTROLLED SYNTHETIC REVISION V1.2" |
| Verdict | **ALL_SYNTHETIC_GATES_PASSED (10 / 10).** One run, on code frozen under `FREEZE_RECORD_SUI1_V1_2.json` |
| Revision count | 1 of 2 (A3) |
| Integrity | Data-isolation violations **0**. v1.1 frozen-file record, D1 code record and v1.2 record verified before the run. v1.1 results unchanged (`out_d1/d1_gate_results.json` SHA-256 `c07f49ca…`) |
| Cost | **£0**. No market data, 2010–2021 evaluation, 2022+ access, network, download, paid service or trading |

**Commits:**

| Commit | Content |
|---|---|
| `0c23e2a` | v1.2 published and frozen, before the run |
| this commit | Run outputs + this report |

## 1. What changed and what did not

| Item | Status |
|---|---|
| State and transition definitions, thresholds (0.70 / 1.50 / ±2.0 / 0.5 / F 2.0), 4-bar median, 2-evaluation confirmation, windows, lifecycle | **Unchanged.** D1 code hashes verified identical before the run |
| Generator, gate seed (20261119), replicate counts | **Unchanged** |
| Gates SYN-1, -2, -5, -8, -9, -10; SYN-3(a); SYN-4(b, c) | **Unchanged** (frozen v1.1 functions reused) |
| Gates SYN-3(b), SYN-4(a), SYN-6, SYN-7 | **Revised** per `SUI1_PREREGISTRATION_v1_2_SYNTHETIC_REVISION.md`, with the defect documented (§1) and expectations derived (§2) before the run |
| v1.1 preregistration, freeze records, results and report | Preserved unchanged |

**Pre-run correction (disclosed).** While drafting v1.2, and before freezing or running anything, the SYN-6 (b′) wording
was corrected. The first draft required raw_k = raw_{k−1} at the confirmation evaluation itself. The frozen rule can
legitimately confirm a candidate when the target value was established earlier (e.g. at t₁). The frozen wording tests
the change point at which the value was established.

## 2. Results

| Gate | Statistic | Expected (frozen) | Observed | Result |
|---|---|---|---|---|
| SYN-1 | Compression at b5 / t₁ = 6 / first candidate CONFIRMED | ≥ 0.95 / ≥ 0.95 / ≥ 0.90 | 0.983 / 0.981 / 0.994 | PASS |
| SYN-2 | Confirmed C→E per session / contracting share | ≤ 0.05 / ≤ 0.05 | 0.0016 / 0.0105 | PASS |
| **SYN-3** | (a) candidate at t₁ = 7; **(b′) replicates with any C→E CONFIRMED** | ≥ 0.90; **≤ 7** (derived) | 0.995; **0** | PASS |
| **SYN-4** | **(a′) t₁ ∈ [6, 8] \| conditional**; (b); (c) | **≥ 0.6827** (derived p 0.7342 − 3 SE, n_cond = 662); ≥ 0.80; ≥ 0.99 | **0.7341**; 0.912; 1.000 | PASS |
| SYN-5 | B→D per session; rate₄ vs 5 × rate₀ | ≤ 0.15; ≥ 0.2525 | 0.087; 0.736 | PASS |
| **SYN-6** | **(a′) confirmed change ⇒ two qualifying evaluations; (b′) every CONFIRMED transition; (c′) constructed sequences** | **0 / 0 / 6 of 6** | **0 violations in 16,136 confirmed changes; 0; 6 / 6** | PASS |
| **SYN-7** | **(a′) violations \| trigger; (b′) terminal integrity (confirmed never censored)** | **≤ 8** (derived, n_trig = 994); **0** | **0**; **0** (1,891 SYN-1 confirmations and all SYN-7 candidates checked) | PASS |
| SYN-8 | Data quality via the frozen `build_sessions` | 200 / 200 | 200 / 200 | PASS |
| SYN-9 | Causal truncation | 0 | 0 / 1,300 | PASS |
| SYN-10 | Leakage mutation / allow-list / early side rows | 200 / 0 / 0 | 200 / 0 / 0 | PASS |

**Descriptive** (not gated):
* SYN-3 t₁ = 7 terminal subtypes: FAILED_REVERTED 822, FAILED_OTHER 173. The final state is contracting or neutral, as
  v1.2 allows.
* SYN-7 trigger rate 0.994 (derived upper bound 0.991 + sampling).
* The v1.1 SYN-6 statistic is unchanged at 649 / 1,000, now reported for information only.

## 3. Interpretation and caveats

* **What is now shown on synthetic data.** The frozen definitions:
  * detect compression → expansion and directional onsets at their derived rates;
  * keep null false alarms low;
  * never confirm a single-evaluation flip, nor an expansion caused only by a single-bar spike (within the derived
    allowance; observed 0);
  * censor unresolved candidates at session end and never censor confirmed ones;
  * are causal (0 / 1,300 truncation mismatches);
  * are isolated from retrospective and outcome stores.
* **SYN-4 agreement.** The observed 0.7341 is close to the independently derived 0.7342. The v1.1 observed value
  (0.734) was known when the derivation was written. The derivation is independent code on an independent seed using
  the generator's exact bar-level law, but the reader should weigh that disclosure.
* **Weaker gates.** SYN-3(b′) and SYN-7(a′) allow small derived numbers of chance violations (7 and 8). Both observed
  0.
* **Scope.** Nothing here concerns real markets, prediction or profitability. Synthetic passing is necessary, not
  sufficient, for D2 feasibility.

## 4. Data isolation, reproducibility, hashes

| Check | Result |
|---|---|
| Audit hook (Python-level `open`) during the derivations and the run | 0 opens under `/home/user/aurum_data` |
| Pre-run checks | v1.1 frozen files; D1 code (16 files); v1.2 files (7) all matched their records |
| Output | `out_d1_v12/v12_gate_results.json` (write-once); run log `v12_run.log`; runtime 151 s |
| Environment | Python 3.13.18, numpy 2.5.3, pandas 3.0.5, scipy 1.18.1 |
| Unit tests | 59 / 59 pass before the run (`tests_pre_run_v12.log`) |

## 5. Status and next authorisation

| Stage | Status |
|---|---|
| GMI-1 synthetic foundation (guard, session / roll rules, availability controls, state-engine foundations, 10 gates) | **Complete; all synthetic gates pass under v1.2** |
| D2: one real-data run on held CME 2010–2021 (A4 criteria) | **Not authorised.** Needs your separate approval |
| MTI-01, GMI-3 (prediction ledger), forecasting, new experiments | **Not authorised** |
| Further synthetic revisions | 1 of 2 used. None proposed |

**Stopped. Awaiting further authorisation.**
