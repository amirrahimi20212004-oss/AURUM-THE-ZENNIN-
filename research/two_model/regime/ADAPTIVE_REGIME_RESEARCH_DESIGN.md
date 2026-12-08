# Adaptive Regime & Edge Discovery — Programme Design (2026-11-09)

**Status: design only.** No new strategy outcome was computed for this document. Ex-ante features were built on
the purchased CME DEV bars and audited for leakage. Free Databento metadata quotes were taken. $0 spent. The holdout
(2024-01 → 2026-11) is untouched. E1 Stage 1 results and E1's sequential design are preserved unchanged.
Evidence: `regime/features.py`, `regime/feature_feasibility.json`, `regime/features_dev.csv`,
`regime/databento_feasibility.json`; draft preregistration `regime/PREREG_DRAFT_EX1.md`.

## Phase 1 — Research inventory

### 1.1 Strategy families already tested (exact outcomes)

All NQ; costs: base ($4.50 RT, 1 tick in/out, spike tick); results in `EXPERIMENT_REGISTRY.csv`.

| Family | Mechanism | Data | DEV / VAL mean net R | Verdict |
|---|---|---|---|---|
| A1–A4 | Sweep-and-reclaim / consolidation breakout, 25-pt stop, BE@1R, 1.6R target | LSE 1m | −0.096…−0.003 / −0.094…−0.010 | Rejected (G1) |
| B-A…B-F | 60-min-extreme rejection + profile/TPO/failed-auction filters, 12.5-pt stop | LSE 1m | −0.319…−0.102 / −0.133…+0.068 (B-F n=30) | Rejected (G1) |
| N1-* | The same 9, with price-scaled stops | LSE 1m | −0.544…−0.067 / −0.209…+0.414 (n=15) | Rejected (G1) |
| AV2-S/SD | Interview Model A skeleton (short-only, range-contained) | LSE 1m | −0.103 / −0.168 (DEV) | Rejected (G1) |
| BV2-VA/PD × 4R/VW | Interview Model B skeleton (failed auctions, 80% at 4R) | LSE 1m | −0.106…−0.050 (DEV) | Rejected (G1) |
| E1 Stage 1 | Absorption (episode replenishment) filter on BV2-VA | CME 1m + mbp-1 | base −0.138; Δ A1 −0.039 [−0.49, +0.53]; Δ A2 +0.017 [−0.38, +0.43] | Interim: CONTINUE (no effect shown) |
| L1, P2 | Bracket ladder; zero-edge prop benchmark | LSE 1m | Random entries ≈ fair coin before costs | Descriptive |
| XAU families (DOC-14/24/25) | Trend pullback, failed breakout, opening drive (gold) | — | Never run on real data | Not evidence either way |

**Rejected (do not revive by retuning):** every sweep, breakout-of-consolidation, local-extreme-rejection and
failed-auction variant above, with fixed-point or price-scaled stops.

### 1.2 Mechanisms still untested

* **Opening-range breakout (ORB).**
* **Intraday momentum** (first half-hour → last half-hour; Gao, Han, Li & Zhou 2018; regime-dependent per Baltussen
  et al. 2021).
* **VWAP-deviation mean reversion.**
* **Opening-gap fade.**
* **Regime conditioning of any strategy.** Only a descriptive by-year/volatility-tercile table exists for the v1
  families, so those families are contaminated for regime work.
* **Options positioning:** BLOCKED (no historical OI).
* **Full-book / MBO absorption:** not purchased.
* **Representative order-flow regime features:** no representative order-book sample exists.

### 1.3 Datasets suitable for regime research

| Dataset | Coverage | Suitable? |
|---|---|---|
| CME `ohlcv-1m` NQ.c.0 DEV (held) | 2017-04 → 2021-12, 992 tradeable sessions | **Yes**: primary exploratory dataset |
| CME `ohlcv-1m` VAL | 2022–2023, not held ($2.56) | **Yes**: untouched confirmatory data for *new* families |
| LSE 1m bars | 2017–2026 | No for confirmation: a vendor tape that differs from CME (69% of prints, foreign prints) |
| Held `mbp-1` windows | 2.1% of DEV RTH minutes, 152 sessions, event-selected | **No** for regime features: not representative of market time |

**Registry hygiene fixed:** IDs F1/F2 were duplicated across PHASE8 and MECH-OF, and one PHASE8 row had been
overwritten by an E1 status update. It was restored from commit `d3bdc39`, and IDs were made unique (`P8-*`, `OF-*`).

## Phase 2 — Causal market-state features (built; **0 leakage violations**)

### Output 1: Regime-feature feasibility matrix (CME DEV, 992 sessions)

| Feature | Decision time | Coverage | p10 / median / p90 | lag-1 autocorr | Ex-ante association with day range (ρ) | Status |
|---|---|---|---|---|---|---|
| rv20 (prior-20 realised vol) | 09:30 | 100% | 2e-4 / 4e-4 / 7e-4 | 0.997 | −0.18 | Feasible (slow regime) |
| vol_exp (prior RV / rv20) | 09:30 | 100% | 0.62 / 0.89 / 1.53 | 0.64 | **0.48** | Feasible |
| gap (/ med20 range) | 09:31 | 100% | −0.61 / 0.11 / 0.67 | 0.01 | −0.11 | Feasible |
| on_range (overnight / med20) | 09:30 | 100% | 0.40 / 0.71 / 1.28 | 0.46 | **0.45** | Feasible |
| open_vs_va | 09:31 | 100% | −0.87 / 0.85 / 2.37 | −0.03 | −0.20 | Feasible (ρ = 0.79 with gap: use one) |
| va_width (prior VA / range) | 09:30 | 100% | 0.36 / 0.48 / 0.64 | −0.02 | −0.01 | Feasible (weak) |
| prev_eff (prior-day trend efficiency) | 09:30 | 100% | 0.01 / 0.05 / 0.12 | −0.08 | 0.00 | Feasible (weak) |
| fb5 (failed-break frequency, prior 5 days) | 09:30 | 100% | 0.2 / 0.4 / 0.6 | 0.75 | 0.01 | Feasible (weak) |
| or_width (09:30–10:00 / med20) | 10:00 | 100% | 0.27 / 0.45 / 0.82 | 0.38 | **0.61** | Feasible (ρ = 0.68 with relvol30) |
| or_drive | 10:00 | 100% | −0.68 / 0.02 / 0.76 | −0.06 | close-location 0.16* | Feasible |
| relvol30 | 10:00 | 100% | 0.77 / 1.02 / 1.46 | 0.56 | **0.47** | Feasible |
| eff30 | 10:00 | 100% | 0.04 / 0.18 / 0.43 | −0.01 | day-efficiency 0.20* | Feasible |
| Calendar (FOMC/CPI days) | pre-open | — | — | — | — | Needs an event calendar (not in repo) |
| Spread / top-of-book depth | per minute | — | — | — | — | Needs `bbo-1m` ($2.25) |
| Opening order-flow imbalance | 10:00 | — | — | — | — | Needs representative `mbp-1` (≈ $16) |
| Absorption / replenishment | per event | 2.1% of time | — | — | — | Event windows only (E1); not a regime feature |

\* Partly mechanical: the hindsight descriptor includes the first 30 minutes that the feature sees.

**Ex-ante vs hindsight:** `day_range_rel`, `day_eff` ("trend vs range day") and `close_loc` are **outcome-side
descriptors**. They are computed separately and are never features or regime labels at decision time.

**Measured fact:** *how much* the day moves is predictable ex-ante (ρ ≈ 0.45–0.61). *Direction* and trend
persistence show only weak association (≤ 0.2, partly mechanical). Volatility-regime conditioning is supported;
directional regime claims are not, a priori.

**Leakage audit:** `prefix_invariance_test` recomputes every feature after deleting all data at/after its decision
time and all later sessions. 60 random sessions × 13 features: **0 violations** after one correction. Gap and
open-vs-VA use today's open, so they are stamped 09:31, not 09:30; the test caught the mis-stamp.

## Phase 3/4 — Output 2: Strategy-by-regime research map (prespecified; not yet run)

Fixed rules, no tuning (full spec: `PREREG_DRAFT_EX1.md`). Units: net P&L in prior-20 median RTH ranges (RNG) and
$/NQ contract.

| Family | Rule (fixed) | Primary regime hypothesis (one per family) | Economic basis | Prior status |
|---|---|---|---|---|
| S1 ORB continuation | First 1m close beyond the 09:30–10:00 range (10:00–14:00); stop at OR mid; exit 15:55 | Works when OR width is in its **lowest training tercile** (compression → expansion) | Volatility clustering / range expansion | Untested |
| S2 Intraday momentum | At 15:30, trade the sign of the prior-close→10:00 return; exit 15:59 | Positive only in the **highest rv20 training tercile** | Gao et al. 2018; Baltussen et al. 2021 (hedging flows) | Untested; published support |
| S3 VWAP reversion | 11:00–15:00, fade a ≥ 0.25 RNG deviation from session VWAP; target VWAP; stop +0.25 RNG; ≤ 2/day | Works when the **open is inside prior value** (balance) | Auction balance / inventory mean reversion | Untested |
| S4 Gap fade | \|gap\| ≥ 0.25 RNG: fade at 09:31 toward the prior close; stop 0.5·\|gap\|; exit 12:00 | Works in **low/mid rv20** | Overnight-gap reversal | Untested |
| S5 Failed auction (BV2-VA) | — | — | — | **Excluded until E1 concludes** (protects E1's frozen design) |
| S0 No trade | — | — | — | Benchmark |

**Selector ladder:**
1. Unconditional families.
2. Each family with its single primary condition.
3. A cell-mean selector (family × rv20 tercile, training means only).
4. A ridge selector on the standardised 12 ex-ante features.

All selectors abstain unless the training-window lower confidence bound exceeds the minimum effect. Controls:
* random regime labels (permuted within each fold);
* year-shifted features;
* a random selector with matched trade frequency;
* no-trade.

## Output 3: Leakage and overfitting risk assessment

| Risk | Status / control |
|---|---|
| Feature look-ahead | Prefix-invariance test (0 violations); decision timestamps explicit |
| Hindsight regime labels | Separated as outcome-side descriptors; never features |
| Thresholds / scalers / selectors fitted on test data | Expanding annual walk-forward (train → 2018, test 2019; → 2019/2020; → 2020/2021); all terciles, scalers and ridge fits on training folds only; 1-session embargo (positions flat daily; rolling features use only prior sessions) |
| **Data contamination** | DEV has been seen for the v1/N1/V2 families, E1 base outcomes and a published volatility-tercile table for the v1 families. Those families are **excluded** from regime discovery. New families S1–S4 have never been evaluated on any period. VAL (CME) has never been seen for S1–S4 |
| Multiple testing / selection bias | Four primary hypotheses (Holm). Every selector variant tried is logged; selector OOS vs no-trade is tested with Hansen's SPA / White's Reality Check over all logged variants |
| Discover–tune–validate on the same outcomes | DEV walk-forward = exploration only. Confirmation only on VAL CME bars, purchased only after the confirmatory spec is frozen. Holdout untouched (final one-shot, owner decision) |
| Relative vs absolute improvement | Go requires positive **net** expectancy above the minimum effect, not just improvement over a losing baseline |
| E1 integrity | BV2-VA excluded; E1 Stage-2/3 sessions' absorption labels unseen |
| Low power | OOS 2019–2021 ≈ 600 sessions. MDE ≈ 0.12–0.17 SD per trade for a selector, ≈ 0.25 SD for a tercile cell (≈ 200 trades). Small published effects (intraday-momentum R² ≈ 1–2%) may be undetectable; stated in advance |

## Output 4: Reproducible zero-cost pilot (EX1, exploratory)

* Data: held CME DEV `ohlcv-1m` only ($0). S1–S4 under fixed rules, base costs, pessimistic intrabar ordering.
* Expanding annual walk-forward (OOS = 2019, 2020, 2021).
* Reports: unconditional, primary-conditional, cell-mean and ridge selectors, the four placebo/no-trade controls, and
  day-block bootstrap CIs. Holm over H1–H4; SPA over selector variants.
* **Exploratory only:** EX1 decides whether a confirmatory VAL test is worth $2.56. It is never itself evidence of an
  edge.
* Runs only after `PREREG_DRAFT_EX1.md` is approved and frozen.

## Output 5: Additional Databento data (free official quotes; estimates labelled)

| Purpose | Dataset | Cost | Basis |
|---|---|---|---|
| Confirmatory regime test (new families) | `ohlcv-1m` VAL 2022–2023 | **$2.56** | official |
| Liquidity regime (spread, top-of-book size) | `bbo-1m` DEV full | **$2.25** | official |
| Daily volume / OI regime | `statistics` DEV | **$0.09** | official |
| Order-flow regime (opening OFI, depth) — smallest representative test | `mbp-1` 09:30–10:00, 300 stratified DEV sessions | **≈ $16** | estimate from 60 official per-session quotes |
| Same, all DEV sessions | `mbp-1` 09:30–10:00, 992 sessions | ≈ $54 | estimate |

Remaining promotional credit (quoted basis, if the account started at $125): ≈ $105.9. The portal is authoritative.

## Output 6: Ranked highest-information experiments

1. **EX1** — zero-cost exploratory walk-forward, S1–S4 × primary regimes + selectors + placebos. **$0.** Decides
   whether anything is worth confirming.
2. **CF1** — confirmatory test of EX1 survivors on VAL CME bars. **$2.56.** First untouched-data test of a regime claim.
3. **OB1** — liquidity regime features (`bbo-1m` + `statistics`, full DEV): incremental value in the EX1 framework.
   **$2.34.** Cheap and representative.
4. **OB2** — opening order-flow regime (`mbp-1` first 30 min, 300 stratified sessions). **≈ $16.** Only if OB1 or EX1
   shows regime value.
5. **E1 Stage 2** — absorption falsification (separate track; $15.55 official at audit, re-quote required).
6. **Holdout** — one final confirmatory test of a fully frozen adaptive system (owner decision; never for exploration).

## Output 7: Decision

**An adaptive regime system is scientifically justified as a bounded research programme. It is not yet justified
as a trading system.**

* **For:**
  * Volatility state is strongly and causally predictable before entry (ρ ≈ 0.45–0.61).
  * Regime-dependent intraday momentum has published support.
  * Four economically motivated families have never been tested on any period.
  * Clean confirmatory data exists for them at $2.56.
* **Against:**
  * 40+ prior Aurum tests found no unconditional net edge.
  * Directional state is only weakly predictable.
  * Costs are material at intraday horizons.
  * OOS power is limited (~600 DEV sessions; ~500 VAL sessions).
  * Regime selection multiplies researcher degrees of freedom.
* **Stop/go:**
  * Proceed to CF1 only if EX1 shows at least one primary hypothesis or selector with OOS net expectancy ≥ the minimum
    effect, Holm/SPA-significant against no-trade **and** better than its placebo controls.
  * Otherwise **stop the regime programme**. Record that no ex-ante state among those tested made these intraday
    families profitable.
