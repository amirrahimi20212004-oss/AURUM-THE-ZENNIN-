# H-XI-1 (PSP+SMT): Frozen Stage 1 Specification v1.0 (2026-11-16)

**Status.** Frozen at the end of Stage 0. **Not executed**; Stage 1 requires separate owner approval. No forward
return has been computed.

**Governing documents:** `PSP_SMT_DESIGN_AUDIT.md`, `STAGE0_DESIGN_CORRECTIONS.md` (C1–C6), and this file.

## Data

**Files** (hashes in `FREEZE_RECORD_XI.json`):
* LSE free `futures/NASDAQ100` 1m: `/home/user/aurum_data/raw/NQ_1m_2017_2021.parquet`;
* LSE free `futures/SP500` 1m: `/home/user/aurum_data/raw/ES_SP500_1m_2017_2021.parquet`.

**Window:** 2017-04-02 → 2021-12-31. Nothing from 2022 onward (the loader asserts this).

## Exclusions (data validity, fixed from the Stage 0 structural audit; no outcome seen)

1. **Every trading day of each quarterly expiry week**, from the prior Friday evening session through expiry Friday,
   for **both** instruments, plus the 48 NQ LSE-vs-CME step days.
   * Reason: LSE continuous series are **unadjusted** and switch contracts with a calendar-spread jump. NQ's switch was
     verified at the 18:00 ET session open on the Monday–Wednesday of expiry week (one intraday case, 2021Q4). The ES
     switch minute cannot be verified without paid CME ES.
   * 179 trading days excluded.
2. Hours with fewer than 50 of 60 minute bars in either instrument.
3. Hours not immediately consecutive within the same trading day (18:00 ET boundary).
4. Events without a point-in-time beta (fewer than 60 trailing valid hours).

## Primary hypothesis H-XI-1 (unchanged from C1)

**Signal.** Combined aligned PSP at RTH clock-hour t ∈ {09, …, 13} ET and SMT at t + 1, immediately consecutive valid
hours, same strong index (definitions: `xi_events.py`, synthetic-tested). Hour t + 2 must be valid and consecutive.

**Outcome.** R_rel = r_S(t + 2) − β · r_W(t + 2): log close-to-close returns of hour t + 2.
* β = OLS slope of r_S on r_W over valid RTH hours of the trailing 20 sessions whose close ≤ the close of hour t
  (C2).
* S = strong index, W = weak.

**Test.** H₀: E[R_rel] ≤ 0; one-sided α = 0.05.
* Statistic: the mean of R_rel.
* p from a **session-block bootstrap** (resample event-days, B = 20,000), cross-checked with a day-clustered t; the
  **larger** p is used.
* Expected sample: 239 events / 208 days.

**Verdicts** (precedence order):

| Verdict | Condition |
|---|---|
| INVALID | < 150 usable events or an integrity failure |
| **SUPPORTED_STATISTICAL** | p < 0.05 **and** ≥ 3 of 5 years with positive mean **and** still > 0 without the two largest events **and** the misaligned-combined mean is not larger (descriptive check) |
| **ECONOMIC_ABOVE_COST** | SUPPORTED_STATISTICAL **and** mean ≥ 5 bp (stress round-trip cost of both legs); reported, never a trading licence |
| NEGATIVE | Mean ≤ 0 |
| COST_EXCLUDED | One-sided 95% upper bound < 3 bp (base cost) |
| INCONCLUSIVE | Otherwise |

## Secondary family (Holm, m = 5; does not change the primary verdict)

| Test | Definition |
|---|---|
| S1 | PSP alone: R_rel at hour t + 1, PSP-strong index, RTH t ∈ {09..14} |
| S2 | SMT alone: R_rel at hour t + 1, SMT-strong index, RTH t ∈ {09..14} |
| S3 | Combined aligned, 4-hour horizon: R_rel cumulated over hours t + 2 … t + 5, truncated at the session's last RTH hour |
| S4 | Combined aligned, absolute direction: low-side SMT predicts the strong index rises over hour t + 2, high-side SMT predicts it falls. Outcome = signed r_S(t + 2) |
| S5 | Incremental over controls: primary mean minus the mean of the magnitude-matched control (hours with \|relative return\| in the same decile at hour t, no PSP pattern) |

## Descriptive controls (no inference)

* Matched-frequency random RTH hours.
* Time-shifted ES placebo: ES from the same clock hour 1 trading day earlier.
* Role reversal (predict the weak index).
* An **NQ-only previous-hour sweep control**: NQ breaks its previous-hour low or high, regardless of ES.
* Misaligned combined.
* By year, by hour, by strong index, by low/high side.

## Costs and execution assumptions (for interpretation only)

* Both legs, beta-hedged: base **3 bp**, stress **5 bp** per round trip.
* Fills at LSE minute closes are reference prices, not executable quotes.

## Multiple testing and status

* Within H-XI-1: one primary, Holm m = 5 for the secondaries.
* Program-wide: separate corrections do not control the overall false-discovery probability.
* 2017–2021 is a **first test** on data whose cross-index structure was never examined. NQ alone was explored
  extensively.
* Any positive result requires independent confirmation (CME ES + NQ 2010–2016, about $8.52 for ES; or protected
  2022+), each needing separate approval.
