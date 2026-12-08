# E1 Information-Efficiency Audit (2026-11-08)

**No billable download, no outcome, no threshold change.** Costs are sums of the **official per-piece
`get_cost` quotes** already obtained for the 2,521 missing DEV pieces (no estimate, no discount). Evidence:
`ie_audit.py`, `ie_audit.json`, `ie_session_order.csv`, `e1_stage1_pieces.csv`, `E1_SEQUENTIAL_PLAN.md`.
Frozen definitions (E1 v1.3.1), original results and the holdout are untouched.

**Labels.** [M] = measured from existing data (pilot features, signal structure, official quotes).
[A] = assumption (not measurable without outcomes).

## 1. Can a smaller representative subset give an informative first stage?

Sessions are the sampling unit. That matches the clustering, and every attribute used is known before any outcome.

* **Strata [M]:** 28 = year (2017–2021) × prior-20-session volatility tercile (median RTH range / open, lagged) ×
  majority signal direction.
* **Draw:** seeded (20261108) random order within strata, interleaved proportionally, so every cumulative prefix is
  a stratified sample.

| Budget | Official cost [M] | Sessions | Signals | GB | Long share | Max time-of-day deviation vs full | Expected A1 signals (6.9%) |
|---|---|---|---|---|---|---|---|
| ~$10 | **$9.96** | 116 | 669 | 5.9 | 0.420 | 0.021 | 46 |
| ~$20 | **$19.77** | 235 | 1,297 | 11.8 | 0.392 | 0.009 | 90 |
| ~$30 | **$29.99** | 348 | 1,934 | 17.9 | 0.390 | 0.008 | 133 |
| Full | **$51.72** | 603 | 3,414 | 30.9 | 0.404 | 0 | 236 |

Year and volatility mixes match the full set within about 1 percentage point at every budget (`ie_audit.json`).

## 2. Detectable effect (A1 filter-vs-base, 80% power, one-sided α = 0.025)

[A] σ_R = 1.59 (published V2 base interval) and the intra-session outcome correlation ρ (grid).
[M] Prevalence 6.9% (pilot; low 3.9%); signals per session in each subset.

| Budget | ρ = 0 | ρ = 0.1 | ρ = 0.3 | ρ = 1 (sessions fully correlated) | ρ = 0.3 at 3.9% prevalence |
|---|---|---|---|---|---|
| $10 | 0.68 R | 0.82 R | 1.06 R | 1.63 R | 1.38 R |
| $20 | 0.49 R | 0.59 R | 0.75 R | 1.14 R | 0.98 R |
| $30 | 0.40 R | 0.48 R | 0.61 R | 0.94 R | 0.80 R |
| $52 full | 0.30 R | 0.36 R | 0.47 R | 0.71 R | 0.61 R |

**Measured in the pilot [M], features only:**
* The absorption indicator is itself clustered: within-session ICC = **0.24**.
* Only 22.9% of signal-sessions contain any A1 signal.

Absorbed signals concentrate in a few sessions, so the realistic effective sample sits toward the ρ ≥ 0.1 columns.
**Outcome correlation cannot be measured without outcomes**; the day-block bootstrap will estimate it at analysis
time. **No subset below the full set is informative as a stand-alone efficacy test.**

## 3. Sequential design (session-disjoint stages, simulated operating characteristics) [A: normal z, effect = full-data MDE]

| Design | Efficacy bounds (calibrated) | Stage costs (cumulative) | α (futility applied / ignored) | Power | Expected cost under no effect | Expected cost under effect |
|---|---|---|---|---|---|---|
| Single stage, full | 1.960 | $51.72 | 0.025 / 0.025 | 80.1% | $51.72 | $51.72 |
| 2-stage 50/50, futility z < 0 | 2.803, 1.979 | $25.86 / $51.72 | 0.0245 / 0.0247 | 79.3% | $38.73 | $45.84 |
| 2-stage 50/50, futility z < 0.5 | 2.803, 1.979 | $25.86 / $51.72 | 0.0237 / 0.0250 | 78.0% | $33.75 | $44.64 |
| **3-stage 20/50/100, futility z < 0** | **4.431, 2.805, 1.981** | **$10.31 / $25.86 / $51.72** | **0.0214 / 0.0249** | **73.9%** | **$27.32** | **$41.83** |

The boundaries are calibrated by simulation (10⁶ paths) so that the efficacy-only false-positive rate stays at 2.5%.
Futility is **non-binding**: overriding it cannot inflate α. Hand-set boundaries tried first gave α = 2.61%;
they were replaced. Because stages are session-disjoint cumulative prefixes, independent increments hold under
session clustering.

**Trade-off:** the 3-stage design cuts expected credit use under a null by **47%** ($27 vs $52) and under a true
large effect by 19%, at a cost of ~6 percentage points of power.

## 4. Economic justification of the effect size the experiment can detect

Translated with the published random-entry ladder for the BV2 bracket (P(+1R first) = 0.498, E[R | +1R first] ≈ 1.06):

| Uplift per signal | Points per trade | Required P(+1R before −1R) (from 0.50) |
|---|---|---|
| +0.10 R | 1.25 | 0.55 |
| +0.35 R (≈ full-data MDE, excursion clustering) | 4.4 | **0.67** |
| +0.71 R (full-data MDE, session clustering) | 8.9 | **0.84** |

* The detectable effects require a top-of-book signal to raise the first-passage probability by **17 to 35
  percentage points**, worth 4–9 NQ points per trade over holding periods of minutes to hours. Published microstructure
  evidence on order-flow imbalance is mainly **contemporaneous**, short-lived and worth about a tick (Cont, Kukanov &
  Stoikov 2014). An effect of this size would be extraordinary.
* **Justification, honestly stated:** E1 cannot detect *realistic* microstructure effects (≲ 0.1 R). Its scientific
  value is as a **falsification test of the trader's strong claim**: his Model B exits (BE after the impulse, 80% at
  4R) can only produce funded-account profits if his entry read moves the odds by roughly this much.
* The absorption threshold (RR ≥ 5) was **not** tuned on the pilot. It is the frozen economic definition (≥ 80% of
  executed volume came from liquidity not displayed at the episode start).

## 5. Smaller staged experiment vs complete $52 dataset

| | Complete $52 now | 3-stage sequential |
|---|---|---|
| False-positive control | α = 0.025 | α ≤ 0.025 (non-binding, verified) |
| Power at the full-data MDE | 80% | 74% |
| Expected credits if absorption has no large effect (the economically likely case) | $51.72 | **$27.32** |
| Expected credits if the claimed large effect is real | $51.72 | $41.83 |
| Worst case | $51.72 | $51.72 (same data) |
| First commitment | $51.72 | **$10.31** |
| Representativeness | full DEV | stratified, seeded, outcome-blind |

**The sequential design dominates on information per credit,** given the low economic prior of a large effect.

## 6. Recommendation

1. Adopt **E1_SEQUENTIAL_PLAN.md** (3-stage, O'Brien–Fleming-calibrated, non-binding futility at z < 0). It becomes
   binding on approval of Stage 1.
2. **Next approval amount: Stage 1 only.**
   * Data: `GLBX.MDP3` `mbp-1` `NQ.c.0`, the 478 pieces in `e1_stage1_pieces.csv` (SHA-256
     `e0650965…26edd4de`; 119 sessions, 682 signals, 6.15 GB).
   * **Official quote $10.3104; proposed hard cap $10.50.**
   * Preconditions: portal credit ≥ $10.50 unexpired; monthly limit ≥ usage-to-date + cap (≈ $8.68 + $10.50 ≈ $19.20).
3. Stage 1 authorisation would include, in this order:
   1. the prevalence rule on features;
   2. the CME re-baseline of BV2-VA;
   3. the Stage-1 interim z for A1 vs base.

   Reported before any Stage-2 request. Under the plan, Stage 1 can stop the experiment for futility; it cannot
   declare efficacy except at z ≥ 4.43.

**Statistical limitations:**
* Even the full data detects only effects of about ≥ 0.35–0.7 R.
* A1's prevalence might fall below 5% (fallback to A2, pre-declared).
* Outcome correlation within sessions is unknown until the bootstrap.
* 2017–2021 microstructure may differ from the trader's current market.
* A futility stop would rule out a large effect, not a small one.
