# F1/F2 Stage B Pre-Purchase Audit (2026-11-09)

## Decision: **GO, conditional.** Purchase the remaining 60 sessions under a $22.00 hard cap

The scientific and measurement preconditions hold. Three limitations remain and must be accepted (§7). The
conditions for download are the owner's approval, a fresh re-quote ≤ cap, and the owner's credit/limit confirmation
(§6).

* Nothing has been downloaded since Stage A.
* The primary analysis is still locked.
* F1/F2 hypotheses, E1, EX1 and all 2022–2023 and 2024–2026 data are untouched.

---

## 1. Timestamp semantics and anomalies (requirement 1)

The databento.com docs host is blocked in this session's network, so official content came from search-engine
extracts of Databento pages and their issue tracker. Allowing databento.com in the session's network settings would
permit direct verification.

### What the fields mean

| Field | Meaning (Databento) | Use in F1/F2 |
|---|---|---|
| `ts_recv` | Capture-server receive time (ns, UNIX epoch), non-decreasing by guarantee. Out-of-order records are adjusted and flagged F_BAD_TS_RECV. Historical requests filter on it | **The only causal clock:** predictors (< t), targets and fills (≤ τ), session window |
| `ts_event` | CME TransactTime (tag 60): the matching-engine time. Publisher timestamps are not adjusted and not synchronised to Databento's clock | Diagnostics only |
| `ts_in_delta` | Matching-engine sending time, expressed as ns before `ts_recv` | Not used |

### Known limitations relevant to the sample

* **Before 2017-05-21:** `ts_recv` and `ts_event` are derived from tag 52 SendingTime (CME supplied no capture
  PCAPs). `ts_in_delta` = 0 and **every** record is flagged F_BAD_TS_RECV.
  * The frozen pipeline drops flagged records, so such a session would be empty.
  * **No sampled session is earlier than 2017-06-06**, because rv20 needs 20 prior sessions. The Stage B fetcher
    refuses dates before 2017-05-21.
* **2018-05-06 → 2018-08-03:** `ts_recv` is **1 s ahead** (a leap-second problem in Databento's captures,
  regeneration pending). One tracker entry gives a start of 2018-04-01, but Stage A's 2018-04-09 is normal
  (0.16 ms) while 2018-05-16 is +1.000 s, consistent with 05-06.
  * Affected sessions: **6 of 80** (A: 2018-05-16; B: 2018-07-30, 07-05, 06-12, 05-31, 07-24).
* **2020-03-29 → 2020-04-03:** a documented `ts_recv` < `ts_event` episode. No sampled session falls in it.
* **2017 (Stage A):** 15–21% of records have `ts_recv` < `ts_event`. That is impossible if both clocks agree, so
  Databento's capture clock and CME's clock were inconsistent in 2017. `ts_event` is unreliable then; `ts_recv`
  ordering is intact (sorted, 0 flagged records).

### Implications

* **Causal features and fills:** everything uses one clock, `ts_recv`. A uniform offset preserves exactly the
  interval between the information cutoff and the fill, which is what matters for look-ahead. A new test confirms
  that raw features and fills are identical under a +1 s clock shift.
  * The only effects are that the grid and the 09:30/15:59 edges sit 1 s off true wall-clock time, and that the
    volatility normaliser (sampled on fixed wall-clock 10-s marks) is up to 1 s staler. Both are still causal.
* **Exchange-time quantities:** inter-exchange latency and exchange timing would be wrong in 2017 and the 2018
  window. F1/F2 uses none of them.

## 2. Execution-model audit (requirement 2)

| Check | Evidence |
|---|---|
| **Decision information** | Only records with `ts_recv` < t. Tests: prefix invariance (deleting records ≥ t), and a new perturbation test (randomising every record ≥ t leaves all features unchanged) |
| **Entry fill** | The quote prevailing at t + L (L = 250 ms; 1 s under stress). It is never a superseded pre-decision quote. New test: randomising every record after t + L leaves the entry fill unchanged. In Stage A the entry state updated during the latency window in 72–98% of decisions, so fills reflect post-decision moves |
| **Exit fill** | The quote prevailing at t + 2L + 60 s. New test: invariant to all records after it |
| **Quote staleness at entry** (Stage A, timestamps only) | Median age 29–137 ms; p99 ≤ 1.6 s; maximum 4.7 s. Gaps > 5 s are excluded |
| **Cost forecast** | Current half-spread (< t) + time-weighted half-spread over [t − 1800, t) + fee. Causal |
| **One position at a time; session edges** | The next decision comes after the exit fill. Decisions run 10:00:00–15:57:50; exits ≤ 15:59:00; no record before 09:30 |
| **F2** | Detection uses data < end of the sweep second; features use data < t_c; entry at t_c + L; never a pre-sweep price (tests) |

**Two residual look-ahead-type issues were found and handled by Amendment 1 (sensitivity, reported only):**
1. Cross-session cross-fitting lets a forecast use coefficients from **later** sessions (S-A3: forward-only).
2. The validity filter uses **future** data availability (S-A4: keep those decisions, exiting at the first valid
   quote).

Tests: 25 / 25 pass (`test_f1f2.py`; 3 new audit tests).

## 3. Anomalous sessions (requirement 3)

`F1F2_AMENDMENT_1.md` is measurement-only and leaves the original spec unchanged.

The 6 sessions in the one-second-offset window stay in the primary analysis. That is justified by the
single-clock argument above, and the frozen rule had no exclusion for them. A prespecified sensitivity analysis
excludes them, plus any session with median `ts_recv − ts_event` outside [−1, +100] ms. It also adds the
forward-only (S-A3) and evaluability (S-A4) sensitivities, plus a Stage B integrity rule (A5: exclude and report,
with no automatic substitute purchase).

## 4. Power (requirement 4), verified independently with new seeds and analytically

**Predictive endpoint F1-P** (α = 0.05/39 one-sided; ρ_det = 0.03; τ = 0.75 heterogeneity; deff 4.05–4.30):

| Total sessions | 40 | 60 | 80 |
|---|---|---|---|
| Frozen simulation | 0.63 | 0.91 | 0.97 |
| **Replication (new seeds, 200 runs)** | 0.63 | 0.935 | **0.985** |
| Analytic, deff 4.30 (Stage A) | 0.71 | 0.93 | 0.99 |
| Null rejection (replication) | 0.005 | 0 | 0 |
| Frozen rule (Stage A deff̂ 4.30, 81 F2 events/session) | — | — | **N = 80**, F2b not adequate (0.75); F2a 0.84 |

**Economic endpoint F1-E is a different question.** Statistical detection of a coefficient does not imply positive
net expectancy. From the synthetic executable translation, scaled to 80 sessions:

| True ρ | P(base net per trade significant) | P(base ≥ +0.25 pt) | P(stress > 0) |
|---|---|---|---|
| 0.06 | 0.12 | 0.11 | **0.00** |
| 0.09 | 0.99 | 0.69 | **0.00** |

**Stress break-even needs ρ ≈ 0.155** (linear extrapolation). **F1-E can pass only if the 60-s predictive
correlation is about five times the detection target.** The literature, which puts OFI decay within a few price
changes, makes that unlikely. More sessions do not change this: the bound is the effect size, not the sample.

## 5. Independence from outcomes (requirement 5)

* **Pilot:**
  * `stage_a.py` is unchanged since the freeze. It never imports `f1f2_final`, never calls the slope, mean,
    cross-fit or execute functions, and its output keys contain no efficacy or P&L field.
  * What it did compute is permitted by the frozen spec §9: the target-alone residual ACF (the overlap structure),
    contemporaneous PC1, event-time PC2, validity flags and decision-time F2 features.
  * The predictor × future-target cross-product was **never formed**, and no trading P&L was computed.
* **Manifest:**
  * all 80 sessions were drawn ex ante (year × rv20 systematic sample, seed 20261109);
  * committed at 04:22 UTC in `ed3d25d`, **before** the freeze (04:32) and the first download (04:35);
  * byte-identical since (SHA `92eec9f4…556d`).

## 6. Remaining manifest, quote, cap, credit (requirements 6, 7)

* **Manifest:** `STAGE_B_MANIFEST.csv`, 60 sessions (blocks B1, B2, B3), SHA-256
  `adabb1256614ce5abc70a3ac9674a86d1b955adcbe6e779fdb9fcf205ae1644a`.
  * All dates are 2017-06-27 → 2021-11-18, DEV-only, with no overlap with Stage A.
  * Each window is 09:30–16:00 ET, `mbp-1`, `NQ.c.0`.
* **Fresh official quote (2026-11-09 15:43 UTC): $20.9312.**

  | Block | B1 | B2 | B3 |
  |---|---|---|---|
  | Quote | $6.77 | $7.51 | $6.65 |

  That is 12.49 GB and 156,074,231 records; the largest session is $0.87.
* **Recommended hard cap: $22.00** (+$1.07, 5.1%). This covers at most **one** full re-billing of the largest
  session. Any further interruption aborts the run rather than risking the cap.
* **Worst-case accounting rule** (`fetch_stage_b.py`, not run):
  * W = Σ completed sessions at quote + Σ **every** interrupted or failed attempt at full quote (including
    earlier runs, from a persistent log) + Σ fresh re-quote of the remaining sessions;
  * W ≤ cap is checked before the start and before every attempt;
  * at most 3 attempts per session;
  * a file is accepted only if its record count equals the official count; otherwise it counts as a failed
    attempt.
* **Credit requirement** (a quote is not a guarantee of coverage, and billing is on bytes actually sent):
  * the owner must confirm in the portal **≥ $22.00 of unexpired promotional credit available at download time**;
  * a **monthly spending limit ≥ this month's actual usage + $22.00**. Aurum's worst-case November usage is about
    $25.00, so a limit of about **$47**, or the portal's actual month-to-date figure + $22;
  * to make out-of-pocket charges impossible, set the limit no higher than month-to-date usage + remaining
    credit.

## 7. Remaining scientific limitations

1. **The economic endpoint is very unlikely to pass** (needs ρ ≈ 0.155 under stress). The purchase buys a decisive
   *predictive* answer: either detection of a 60-s OFI signal or exclusion of ρ ≥ 0.05. It also buys a precise
   exclusion of an aggressively tradeable 60-s top-of-book OFI edge. It is unlikely to yield a strategy.
2. **F2 stays under-powered** (F2b 0.75 at 80 sessions) because sweeps are rare (81 per session; 33 in 2017). F2
   results containing ± cost will be reported as inconclusive.
3. **Six sessions carry the documented 1-s `ts_recv` offset.** This is handled by the single-clock argument plus
   sensitivity S-A1. The 2017 `ts_event` is unreliable but unused.
4. **Scope, unchanged:**
   * DEV 2017–2021 only;
   * top-of-book only;
   * 1-lot aggressive execution;
   * no macro-event calendar;
   * cross-session cross-fitting in the frozen F1-E (forward-only reported via S-A3).

**Cheaper alternative (not recommended):** B1 + B2 only, 40 sessions, $14.28 (cap $15.00). That gives F1-P 0.93,
but F2b 0.65 and F2a 0.68. It saves $6.65 at a material cost to F2.
