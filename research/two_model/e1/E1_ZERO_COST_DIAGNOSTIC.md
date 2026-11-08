# E1 Zero-Cost Diagnostic — before any further purchase (2026-11-08)

**Spend in this phase: $0.** No Databento request of any kind was made. The analysis used only the 119 already-purchased
pilot windows (`mbp-1`, 1.13M trades) plus LSE data already on disk. One free LSE entitlement check was made
(preview/estimate, not billable). No holdout data, no returns, no exits, no parameter search.
Cumulative E1 spend remains **≤ $2.69** (the pilot). Scripts: `zero_cost_diag.py`, `zero_cost_diag2.py`,
`zero_cost_diag3.py`; results in the matching `*.json` files.

## 1. CME one-minute bars rebuilt from pilot trades

| Property | Finding |
|---|---|
| Timestamps | `ts_event` (matching engine, ns, UTC) used for bars, minute = [t, t+60 s). All pilot trades fall inside RTH (0 outside 09:30–16:00 ET). |
| Symbol mapping | Every file's metadata maps `NQ.c.0` → exactly one CME instrument ID for the day. |
| Contract identity | 119 windows → **23 instrument IDs for 23 quarterly expiry periods**, exactly one instrument per period, and the ID changes only across an expiry (calendar front month, as specified). Contract codes (e.g. NQM1) were not resolved: that needs Databento symbology/definition data, which was not requested. Identity is supported by roll timing plus LSE prices within ±1 tick (no carry offset). |
| Volume units | Contracts on both sides (size-1 share 66.6% CME vs 65.7% LSE). |
| Bar agreement (1,666 minutes) | LSE vs CME differs by > 1 tick: close 9.5%, open 9.7%, high 6.7%, low 6.6%. **LSE's high exceeds CME's in 33.9% of minutes, and its low is below CME's in 31.5%.** LSE's range lies inside CME's in only 40.2%. |

## 2. The ~70% LSE/CME volume ratio — what it is and isn't

| Hypothesis | Test | Result |
|---|---|---|
| Contract mapping | One instrument per window; prices within ±1 tick; no roll-sized offset | **Rejected** as the cause |
| Volume units | Size distributions match; LSE 1m volume = Σ LSE tick sizes (verified earlier) | **Rejected** |
| Timestamp alignment | Ratio stable across windows (median 0.728, IQR 0.704–0.749), so not an edge effect. LSE lags CME by a median **5.0 ms** (IQR 1.0–13.2 ms; 5–95% −16.7 to +34.8 ms) | Alignment explains why exact-µs matching fails (0.1%), **not** the deficit |
| LSE is a subset of CME (missing trades) | Within 37 windows with held LSE ticks: LSE has **69.2%** of CME's prints and **69.3%** of its volume. Only 57% of CME trades have a same-price LSE print within 50 ms | Partially: LSE misses many CME prints… |
| …but LSE also has prints CME doesn't | **7.2% of LSE prints have no same-price CME trade within ±1 s.** Of these 20,106 prints, 34.3% are above CME's best ask and 28.3% below its best bid at that moment | **LSE is not a subset**: it contains prices absent from the CME NQ outright tape at that time |
| Vendor aggregation/splitting | Same price **and** size within 50 ms for only 43.6% of LSE prints (vs 64.7% same price) | Prints are not one-to-one with CME trade records |

**Conclusion:** the LSE `futures/NASDAQ100` feed is a different, vendor-constructed tape. It has about 30% fewer prints
and volume, jittered (~5 ms) timestamps, re-sized prints, and a minority of prints at prices the CME outright book did
not show. That explains why LSE minute highs and lows can lie outside CME's. **The exact cause cannot be established
from data in hand.** A testable, zero-spend candidate: LSE may merge another instrument such as MNQ, which trades on
the same price scale. That could be checked with LSE's free `MICRONASDAQ100` ticks, but was not downloaded per this
phase's instruction.

## 3. Does the difference change E1 signals?

| Aspect | Measured (pilot, covered minutes only) | Cannot be established from pilot windows |
|---|---|---|
| Failed-auction eligibility (anchor beyond level; close back inside) | Anchor disagrees for **1.9%** of 159 signals (3; 95% CI ≈ 0.6–5.4%); reclaim close disagrees 0% | 34% of signals have their 5m bar only partly inside the window, so uncovered minutes are unknown |
| Decision-time price | \|CME − LSE\| close at decision: median 0.25, 90th percentile 0.25, 99th 0.61 pts | — |
| Entry timing / price | — | The entry bar's open (k) lies after the window, so it is unobserved |
| Direction | Unchanged by construction (level side) | — |
| **Prior-day value-area levels** | Window-level volume-at-price shape is similar (correlation median 0.93, min 0.66; POC equal in the median window, but one window differs by 104 pts) | **The prior-day profile needs the full prior CME session, which is not in the pilot.** VAL/VAH error is unknown |

## 4. Are CME 1m bars already available for free?

* **LSE entitlement:** the `cme` market requires CME Group Lite (paid; preview → 403 `plan-required`), and LSE reports
  **no stored 1m bars** for NQZ3 in 2023-11. The free `futures/NASDAQ100` series is the vendor tape of §2, not CME bars.
* **Already downloaded:** CME bars can be rebuilt only inside the 119 pilot windows (~1,666 RTH minutes). The test needs
  ~1,419 full sessions (DEV+VAL) for prior-day profiles. Not sufficient.
* **Other legitimate free sources:** none found. Databento `ohlcv-1m` is priced ($70/GB); CME DataMine is paid. No free
  historical CME 1m source with clear licensing is reachable from this environment.

## 5. Causal audit of the v1.3 absorption ratio

| Question | Evidence | Verdict |
|---|---|---|
| Is the displayed quantity recorded before the executions? | On trade records, the BBO is identical across all fills of one matching event (7,504 multi-fill events; constant in 100%), and the pre-trade bid size ≥ fill size in 99.6%. Sell-aggressor prints at the pre-trade best bid: 93.8% | **Yes**: trade records carry the **pre-event** BBO |
| Does the v1.3 *candidate* (pooled) ratio measure replenishment? | It pools executions across **all** separate best-bid episodes at the level (median **34.5 episodes** per window) over the first display. It is inflated **7.1×** relative to a single episode (median 9.2 vs 0.96) | **No**: it mostly measures how often the level was revisited. **Rejected** |
| Episode ratio (one uninterrupted episode) | Median 0.96 (10–90%: 0.71–4.08); executed > initial display in 24.7% of defended episodes; ≥ 5× in 8.2% | Measures executed-vs-displayed within one episode, as required |
| Genuine replenishment vs cumulative volume | Of episodes where executed > start display, **56%** are fully accounted for by visible displayed-size refills at P. In the rest (10.8% of signals), executions exceed start + visible refills (hidden/iceberg quantity, or refills netted within an event) | MBP-1 shows replenishment but **cannot separate iceberg refreshes from new orders** (needs MBO) |
| Left-censoring (episode began before the window) | 0% of signals: the defended price is never best bid at the window start | No pre-roll needed |
| Prevalence (feature-only) | RR ≥ 5 & LASTMIN ≥ 0: **6.9%** [3.9, 12.0]; RR ≥ 2 & LASTMIN ≥ 0: 12.6% [8.3, 18.6]; any RR with PEN ≤ 2: 1.9–3.1% | v1.2's PEN ≤ 2 (Aurum's addition) selects against replenishment (median PEN 8 pts when RR ≥ 2 vs 4 overall) |

## 6. Frozen definitions

Frozen in **`E1_SPEC_v1_3.md`** after this diagnostic and before any outcome: a single CME tape for signals, levels and
order flow; episode replenishment ratio; primary RR ≥ 5 & LASTMIN ≥ 0; single pre-declared secondary RR ≥ 2 &
LASTMIN ≥ 0; PEN ≤ 2 dropped (rationale above); staged DEV → VAL; an executed-volume-only control. No returns were used.

## 7. Is the $8.55 CME-bar purchase necessary?

**Not to compute absorption.** The order-flow features come from the `mbp-1` data, validated above.

**Yes, for a clean E1 under the frozen rules:**

1. The preregistered alignment stop rule fired, and the diagnostic shows LSE is **not** the CME tape. Proceeding on
   LSE signals would need an owner amendment of a fired stop rule.
2. **The hypothesis's reference levels (prior-day VAL/VAH) cannot be validated** from pilot windows. They would come from
   a tape missing ~30% of trades and containing ~7% foreign prints. Their error is unknown, not small-by-evidence.
3. 34% of signals' 5m bars are only partially observable, and entry prices are unobserved.

**What the purchase resolves:** whether exchange-derived levels and signals differ materially from LSE-derived ones;
a single consistent tape for signals, entries and order flow; and a **free re-check of every earlier Aurum result
(v1, N1, V2), all of which used LSE bars**, on the exchange tape over DEV/VAL.

**Credit-saving staging:** buy **DEV bars only, $5.99** (VAL $2.56 only if DEV passes G1). Then rebuild signals and
re-baseline BV2-VA for free, and bring a fresh free quote for the DEV `mbp-1` windows (minus the pilot windows held)
for separate approval.

**Approval requested (not acted on):** `GLBX.MDP3` `ohlcv-1m` `NQ.c.0`, 2017-04-02 → 2022-01-01, official quote
$5.9886, cap **$6.10**.
