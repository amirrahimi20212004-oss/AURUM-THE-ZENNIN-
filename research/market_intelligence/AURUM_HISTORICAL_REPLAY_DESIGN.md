# Aurum Historical Time-Travel Replay — Design (2026-11-09)

**Status: DESIGN ONLY.**

**Goal:** a deterministic engine that steps through history and gives every component **only** the information
that was genuinely available at each simulated instant. It records forecasts and decisions *before* outcomes are
revealed, and evaluates them afterwards.

## 1. Bitemporal point-in-time store

Every fact is an immutable row:

| Field | Meaning |
|---|---|
| `fact_id` | Content hash |
| `source`, `series`, `entity` | e.g. `alfred`, `CPIAUCSL`, `US` |
| `event_time` | The period or instant the fact describes (e.g. CPI for 2019-06) |
| **`available_time`** | When a participant could first have known it (e.g. 2019-07-11 08:30:00 ET) |
| `vintage` | Revision identifier (ALFRED realtime_start); later revisions are new rows |
| `value` / `payload` | The datum |
| `ingest_time` | When Aurum stored it (audit only, never used for availability) |
| `provenance` | URL or dataset, request parameters, file SHA-256 |
| `quality` | `OK` / `DEGRADED` / `UNAVAILABLE` / `INFERRED`, plus a reason |

* **The only read path:** `as_of(T, query)`. It returns, for each (series, event_time), the latest vintage with
  `available_time ≤ T`.
* No other accessor exists for replay components, and this is enforced by tests and module boundaries.
* Stored as partitioned Parquet with an append-only manifest. It can migrate later to a Postgres schema in the
  `aurum_core` style.

## 2. Availability rules per source (documented, tested, versioned)

| Source | `available_time` rule |
|---|---|
| Futures 1-min / 1-h / daily bars | Bar end + 1 s capture latency (stress: + 1 bar). Daily bars are available only at the session close, never at the bar's date midnight |
| Order book (`mbp-1`) | `ts_recv` (E1 v1.3.1). Known Databento anomalies are flagged (2018 ts_recv offset; pre-2017-05-21 records) |
| Macro releases | Scheduled release time from the official calendar (e.g. CPI 08:30 ET on the BLS schedule date) **and** ALFRED vintage date. If they disagree, the later one wins, and the conflict is logged |
| Revisions | A new vintage row; never overwrites the first release |
| FOMC | Statement 14:00 ET (2:15 before 2013); press conference times; minutes at their release time (≈ 3 weeks later); projections only on SEP meetings |
| CFTC COT | Tuesday positions available Friday 15:30 ET; shifted on holidays per the CFTC schedule |
| Fed funds futures | Bar close as for futures |
| VIX, credit spreads (FRED) | Daily close date + publication lag (next morning unless intraday timestamps are known; the conservative rule applies) |
| News headlines | First-seen publication timestamp + crawl lag (GDELT 15-min cadence). Text later edited is not used |
| Contract specifications, roll calendar, holidays, early closes, DST | Precomputed calendars as of each date; rolls per the frozen two_model rule |
| Prop-firm rules | Rule version effective at a date (for lifecycle simulation); unknown → `UNAVAILABLE` |

Where availability cannot be reconstructed (e.g. a source with no release timestamps), the fact is stored as
`UNAVAILABLE` for replay purposes. It is never back-dated.

## 3. Replay clock and procedure

**Event-driven scheduler.** Decision times are:
* market events: the RTH close (15:59:59 ET), the Globex reopen, the RTH open;
* scheduled releases (pre- and post-event steps);
* fixed intraday checkpoints, only for intraday studies.

**At each step T:**
1. `snapshot = as_of(T)`. Its hash is recorded.
2. The observation builder computes features from the snapshot only.
3. The relevance engine and forecast models load model versions **trained only on data with
   `available_time < T`**. Training-window bounds are recorded and asserted.
4. The interpretation layer (optional) receives the rendered snapshot. Its record is tagged
   `CONTAMINATED_HISTORICAL` if T precedes the model's training cutoff.
5. The decision engine produces BUY/SELL/WAIT/REDUCE/EXIT plus a full decision record (§5).
6. The record is appended to the immutable log: a hash chain where each record carries the previous hash; it is
   fsync'd.
7. The simulated broker processes orders at prices available at or after T + latency (§4).
8. The clock advances to the next scheduled or event time. New facts become visible only through `as_of`.
9. Existing positions are reassessed at each step (REDUCE/EXIT rules use the same information discipline).
10. **The evaluator** runs as a separate process with its own read path. It may read an outcome only once the
    replay clock has passed the end of that outcome's horizon. It writes evaluation records referencing decision
    IDs and **can never modify them**.

**Corrections never rewrite history.** A correction is a new record of type `SUPERSEDES` with a reason. The original
stays.

## 4. Execution simulation

* **Daily / overnight / multi-day:**
  * entries and exits at the executable bid/ask proxy: bar close or open ± half the spread (measured spreads by
    year from Stage A: 1.1–2.0 ticks), plus slippage (base 1 tick; stress 2 ticks);
  * fees: NQ/ES $4.50 RT, micro $1.50 (stress +$1);
  * **gap handling:** stop orders fill at the open when gapped through;
  * session calendar, holidays, early closes and contract rolls from frozen calendars.
* **Intraday:** reuse the Amendment 2 causal execution: arrival-time quotes, unfilled orders into invalid books,
  exits after gaps.
* **Prop rules:** the decision layer enforces daily-loss, maximum-loss/trailing-drawdown, position-size,
  overnight-holding and news-window restrictions **as of the rule version in force**.

## 5. Decision record (persisted for every step, including WAIT)

```json
{
  "decision_id": "...", "prev_hash": "...", "t": "2019-07-30T15:59:59-04:00",
  "snapshot_hash": "...", "code_version": "git sha", "model_versions": {"forecast": "...", "relevance": "..."},
  "instrument": "NQ", "horizon": "overnight", "regime": {"vol_tercile": "mid", "event_state": "FOMC_T-1"},
  "forecast": {"p_up": 0.0, "q05": 0.0, "q50": 0.0, "q95": 0.0, "exp_ret_bps": 0.0, "exp_ret_net_bps": 0.0,
               "model_uncertainty_bps": 0.0, "calibration_bucket": "..."},
  "relevance": [{"block": "B_policy", "R_lcb": 0.0, "R_est": 0.0}],
  "unavailable": ["consensus_surprise", "options_positioning"],
  "decision": "WAIT", "direction": null, "size": 0, "entry": null, "stop": null, "exit_rule": null,
  "costs_expected_bps": 0.0, "tail_risk": {"p99_gap_bps": 0.0},
  "evidence_for": ["obs ids"], "evidence_against": ["obs ids"], "invalidation": ["..."],
  "prop_compatibility": {"overnight_allowed": "UNVERIFIED", "max_loss_ok": true},
  "data_quality": "OK", "ai_note_id": "... or null", "ai_contamination": "CONTAMINATED_HISTORICAL"
}
```

The numbers above are placeholders. The schema is the point.

## 6. Anti-leakage safeguards (each one a test in CI)

1. **Single read path.** Static and import checks: replay components cannot import raw data loaders.
2. **Prefix invariance** (proven pattern from `regime/features.py` and `mech/test_f1f2.py`): recomputing any feature
   at T after deleting every fact with `available_time ≥ T` gives an identical result.
3. **Future perturbation:** randomising every fact after T leaves every decision record up to T byte-identical.
4. **Training-window assertion:** every fitted model stores its training `available_time` bound, which must be
   < T.
5. **Vintage test:** a revised macro series cannot change any decision taken before the revision's
   `available_time`.
6. **Protected periods:** the store refuses to serve facts in 2022–2023 or 2024–2026 unless the owner's unlock
   artefact exists (the ADR-0016 / two_model holdout-lock pattern).
7. **Evaluator isolation:** outcome reads are gated by the clock; a test seeds a fake future outcome and verifies it
   is invisible.
8. **Determinism:** a replay rerun with the same inputs, code and seeds yields an identical log hash.
9. **LLM contamination tagging:** cannot be omitted. Evaluation reports separate contaminated from forward
   records.
10. **Reuse of data across stages:** a period's role (discovery, development, validation, confirmation) is recorded
    per hypothesis. A test fails if a confirmation run touches data already used to generate or revise that
    hypothesis.

## 7. Scale

| Study | Size | Compute |
|---|---|---|
| Daily / overnight, 8 markets, 2010–2021 | ≈ 3,000 sessions × 8 × 3 steps ≈ 72k decision records | Minutes |
| Intraday (1-min) | Scales to millions of steps | Restricted to specific studies |
| LLM in replay | — | Optional, batch-priced, and contaminated (blueprint §5) |
