# E-ECON-0 Preregistration — FROZEN (2026-11-09, before any E-ECON-0 outcome)

**Type:** zero-cost **exploratory** economic-necessity screen. Authorised by the owner ("CLOSE THE MICROSTRUCTURE
DECISION LOOP"). It is run **once**.

**Data:** only the 20 Stage A sessions:
* `STAGE_A_MANIFEST.csv`, SHA-256 `2ab461fb…a2a2`;
* CME `mbp-1` `NQ.c.0`, DEV 2017–2021, already held, no download.

These 20 sessions become **exploratory** and are un-blinded for any future F1/F2 analysis. The F1/F2 frozen study
is **suspended, not altered**.

## Fixed inputs (no redefinition)

* **Predictor, features and baseline:** the frozen F1 OFĨ₆₀ and B1 (`F1F2_FROZEN_READY_SPEC.md` §4).
* **Target:** the 60-s vol-scaled winsorised mid change from t + L.
* **Grid:** 2,148 points per session.
* **Estimation sample:** frozen F1 validity (`features.valid` & `targets.ok`).

## Endpoints

* **Primary — predictive strength.** The pooled partial correlation ρ of OFĨ₆₀ with ỹ given B1.
  * One-sided 95% bounds from two methods:
    * CR1 session-clustered: ρ ± t₀.₉₅,₁₉·|ρ/t|;
    * session-cluster bootstrap: B = 10,000, seed 11, 5th/95th percentiles.
  * **The more conservative of the two bounds governs the decision.**
* **Reported — trading** (Amendment 2 primary, causal):
  * forward-only expanding-window forecasts (≥ 16 earlier sessions, so only the 4 latest sessions trade);
  * the frozen threshold rule |μ̂| > ĉ;
  * abstention variants κ = 0 and κ = 2, where κ = 2 shrinks the OFI coefficient toward 0 by 2 training-clustered SEs;
  * base execution (L = 0.25 s, $4.50) and stress execution (L = 1 s, +1 tick per fill, $5.50);
  * net per trade with a session-bootstrap 95% CI, trades/session, net/session, hit rate, by year.
* **Reported sensitivity:** the frozen 5-fold cross-fitted trading rule (base).
* **Descriptive:** ρ by year (4 sessions per year, no inference).

## Economic thresholds (from `F1F2_ECONOMIC_VIABILITY_DECISION.md`, 60 s, 2021-like regime)

| Threshold | ρ |
|---|---|
| Stress break-even | **0.104** |
| Base break-even | 0.057 |
| Meaningful profit | 0.153 |

## Decision criteria

| Decision | Rule |
|---|---|
| **STOP** | The one-sided 95% upper bound of ρ < 0.104. The aggressive 60-s top-of-book OFI line is closed as economically non-viable |
| **CONTINUE** | ρ̂ ≥ 0.104 **and** the one-sided 95% lower bound ≥ 0.057 **and** forward-only base net per trade (κ = 0) > 0. Further investigation is justified; any purchase needs separate approval |
| **INCONCLUSIVE** | Otherwise |

## Integrity

* No optimisation or change after results.
* No other predictor, horizon or variant is analysed.
* The run is guarded (`econ0.py`):
  * manifest SHA check;
  * dates ≤ 2021-12-31;
  * file paths restricted to the Stage A directory;
  * the `AURUM_ANALYSIS=e_econ_0` flag plus `ECON0_UNLOCK.json` (scope `e_econ_0_exploratory`).
* **The full-study lock is unchanged:** `FINAL_UNLOCK.json` is absent. The `f1f2_final._check` change only adds this
  scoped path; the analysis code is unchanged.
* **Tests:** `test_econ0.py` (5) + `test_f1f2.py` (29) pass. The synthetic martingale run yields STOP.
* **Ledger:** + 1 exploratory entry (E-ECON-0).
