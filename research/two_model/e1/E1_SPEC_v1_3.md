# E1 specification v1.3 — FROZEN 2026-11-08 after the zero-cost diagnostic

Frozen **after** E1_ZERO_COST_DIAGNOSTIC.md and **before** any outcome. No trade return, exit or post-decision price
has been computed for any E1 signal at any stage. Choices below use only feature distributions and measurement
audits from the 119 already-purchased pilot windows. v1.0–v1.2 remain on record. v1.2 was stopped at Stage 0.

## 1. Data source (single exchange tape)

* All E1 inputs come from **CME Globex `GLBX.MDP3`, `NQ.c.0`**: 1m/5m bars and prior-day RTH volume profiles from
  `ohlcv-1m`; order flow from `mbp-1` (trade records = TBBO, with the pre-event BBO). LSE data is not used for E1
  signals, because the diagnostic showed the LSE feed is not the CME tape.
* Prior-day value area: the same profile construction as v1 (1m uniform-in-range allocation, 70% CBOT expansion),
  applied to CME bars. BV2-VA base signals and their exits (BV2-VA-4R) are re-derived on CME bars and re-baselined
  (signal-level and sequenced) **before** absorption is joined.
* Sessions, roll exclusion (roll − 1 … roll + 8), entry window, splits and the locked holdout are unchanged.

## 2. Absorption feature (long; short mirrored)

* **Touch window:** as v1.1 (anchor = last 1m bar in the signal's 5m bar beyond the level; extend back while the bar
  is at/beyond the level; cap 30 min), on CME bars. Only records with `ts_event` < decision are used.
* **Defended price P:** the price ≤ VAL with the most sell-aggressor volume executed while P was the pre-trade best
  bid (`price == bid_px_00` on the trade record).
* **Episode:** a maximal run of book records (non-trade `mbp-1` records) in which the best bid equals P.
  `start_display` = displayed best-bid size on the first book record of the episode, i.e. the quantity resting
  **before** any execution in that episode. `executed` = sell-aggressor volume at P while P was the pre-trade best bid,
  inside that episode. The episode used is the one at P with the largest `executed`.
* **Replenishment ratio RR = executed / start_display.** RR ≥ 5 means at least 80% of the volume executed in one
  uninterrupted episode came from liquidity **not displayed when the episode began**. That is replenishment (new
  orders or iceberg refreshes), not cumulative volume across separate revisits of the level.
* **Buyers winning (interview item 6):** `LASTMIN` = buy-aggressor − sell-aggressor volume (int64) in the final 60 s
  before the decision ≥ 0.
* **Primary condition A1: RR ≥ 5 and LASTMIN ≥ 0.** **Single secondary A2: RR ≥ 2 and LASTMIN ≥ 0** ("most executed
  volume was replenished"). Holm correction over the two.
* **Dropped from v1.2: PEN ≤ 2 pts.** This was Aurum's own addition, not an interview rule. The diagnostic showed
  replenishment episodes occur at deeper penetration (median 8 pts vs 4 pts overall), so the filter selected against
  the mechanism and drove prevalence below the 5% rule (1.9–3.1%). This was decided from feature distributions only.
* **Report-only decomposition:** `refills` (positive displayed-size increments at P inside the episode) and
  `hidden_residual` = executed − (start_display + refills). MBP-1 cannot distinguish iceberg refreshes from new orders.
  That needs MBO and is out of scope.

## 3. Tests (unchanged logic)

* Filter-vs-base: A1 (and A2) BV2-VA signals vs BV2-VA signals without the condition; C-rand; an executed-volume-only
  control (top-tercile executed volume at P, without the displayed-size denominator: "executed vs displayed").
* Exits BV2-VA-4R; base costs; pessimistic ordering; day-block bootstrap; gates G1–G3; holdout locked.
* Staged per v1.2: DEV first (G1/G2); VAL purchased only if DEV passes G1. Prevalence rule: if A1 prevalence in DEV is
  < 5% or > 95%, A1 is reported as uninformative and A2 becomes the test (pre-declared here, not chosen afterwards).
* Each purchase requires a fresh free quote and explicit owner approval with a hard cap.

## v1.3.1 audit corrections (2026-11-08, pre-outcome; from the final cost & validity gate)

* **Causal clock:** Databento slices requests and orders records by `ts_recv` (receipt time). Event-to-receipt latency
  is a median 0.17 ms but its 99.9th percentile reaches ~1.0 s. All window membership and the decision cut-off
  (`< decision`) therefore use **`ts_recv`**, so only records actually available before the decision are used.
  `ts_event` is retained for bar construction only.
* Missing-window stitching uses the same `ts_recv` half-open intervals as the requests. No other definition changed.
* **Two-sided bars:** a 5m bar can qualify as both a long (below VAL, closes inside value) and a short (above VAH,
  closes inside value) failed auction. The V2 base code keeps the short (sort + drop-duplicates). For E1 these bars are
  **excluded** as ambiguous (8 of 3,422 DEV CME bars). V2's published results are unchanged.
* **Analysis unit:** power is reported per signal, per excursion cluster (signals with chain-overlapping windows) and
  per session. Inference stays day-block (session) bootstrap, as preregistered.
