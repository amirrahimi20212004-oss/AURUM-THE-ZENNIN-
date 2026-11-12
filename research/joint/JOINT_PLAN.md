# Joint Validation Plan: MMF + M-R2 on CME NQ 2010–2016 (preflight; frozen before any download) (2026-11-12)

**Status:** preflight complete. **Nothing purchased, downloaded or computed on market data.** $0 spent; free
Databento metadata quotes only.

**Frozen specifications:**

| Study | Specification | Commit |
|---|---|---|
| **MMF** (size of future movement) | `forecasting/MMF_PROPOSAL.md` v1.0 + `forecasting/MMF_AMENDMENT_1.md` | v1.0 at `fe5a48c`; amendment at the commit adding this file |
| **M-R2** (next-session direction) | `market_intelligence/mr2/MR2_PREREG.md` v1.0 + `MR2_AMENDMENT_1.md` v1.1 + `MR2_AMENDMENT_2.md` (data source only) | `9a98246`, `110ddc1`, and the commit adding this file |

**Shared machinery:**
* data layer: `joint/jdata.py`;
* isolation: `joint/isolation.py`;
* ledger: `joint/ledger_joint.py` → `JOINT_LEDGER.csv`, SHA-256
  `3f458834f48d9ed72ea407018b7194f7311cd3443cabfc8c304432461187886d`;
* windows: `joint/windows.json`;
* conservative power: `joint/power_conservative.json`;
* quotes: `forecasting/data_audit.json`, `forecasting/joint_quotes.json`.

---

## 1. Is 2010–2016 truly untouched? (owner item 9)

| Source checked | Finding |
|---|---|
| Local data store (`/home/user/aurum_data`) | **No 2010–2016 market data.** Held: CME NQ 2017–2021 (DEV); LSE 2017–2026 (2022+ protected); order-book pieces 2017–2023; academic cache |
| Repository outputs | No price, return, volume or derived series dated 2010–2016 |
| M-R2 preparation | **Free record counts only** (`schedule_audit_counts.json`): the number of trade-bearing bars in fixed time windows on about 20 sampled sessions (one per September 2010–2016, 6 holiday sessions, 4 DST sessions, 2 bar-stamp checks), used to verify bar stamping and the session schedule. **No prices, volumes, returns or outcomes.** Plus a 2010–2016 macro release calendar (ALFRED vintage dates, not market data) |
| MMF preparation | Free cost and record-count quotes for the whole window, and the dataset-condition list (8 degraded days) |
| Earlier exploratory queries | None found in any study, log or script |
| Academic pilot | An AQR data file (time-series-momentum factor returns, multi-asset) was downloaded to the local cache during the pilot. It was **not used in any analysis**, and it is not NQ data |

**Conclusion.** 2010–2016 NQ is untouched as evidence. The record counts carry no outcome information.

---

## 2. Timestamps (owner item 6)

### MMF
Times are America/New_York, on trading day d (18:00 on d−1 → 17:00 on d).

| Item | Time |
|---|---|
| Origin A | 16:00:00 on d−1 |
| Origin B | 10:00:00 on d |
| T1 interval | (16:00 on d−1, 16:00 on d] |
| T2, T3 interval | [10:00, 16:00) on d |
| T4 interval | 10:00 → 15:55 on d |
| rv20, vol_exp | 16:00 on d−1 |
| gap | 09:31 on d |
| or_width, relvol30 | 10:00 on d |
| H23 and EWMA inputs | 16:00 on d−1 (Amendment 1 §B fixed a 17:00 leak) |
| Executable decision | At the origin. For the later utility study, an order at 10:00 fills on the 10:00 bar's open plus 1 tick |

### M-R2 (unchanged from v1.1)
* **Decision** at 15:00:01 ET on d, from bars that ended by 15:00 (the [14:00, 15:00) bar is the last used).
* **Fill** at the close of the [15:00, 16:00) bar.
* **Exit** at the close of the same contract's [15:00, 16:00) bar on the next decision day.
* **Label** known 16:00:01 on the exit day.

### Proof in tests
`tests/test_joint.py`:
* `test_mmf_every_feature_known_before_its_origin`: every trading day 2010–2016;
* `test_mmf_targets_never_overlap_and_refits_never_see_them`;
* `test_ex1_opening_features_unchanged_by_bars_after_1000`: perturbation on synthetic minutes;
* `test_mr2_features_unchanged_by_bars_after_decision`: perturbation of ET 15:00–18:00 and later.

---

## 3. Data: what one shared purchase must contain (owner items 1 and 4)

**M-R2 v1.1 needs every outright contract.** It selects the front contract from all of them:
* the previous day's volume;
* a 10-day expiry buffer;
* at least 100 contracts in the 14:00 bar.

It also computes same-contract returns across rolls.

| Shared 1-minute product | Cost | MMF | M-R2 |
|---|---|---|---|
| **NQ.FUT** (every outright) | **$9.0468** | Exact: the calendar front is reconstructed (`jdata.calendar_front`) | **Exact**: hourly bars aggregated per contract. Synthetic tests show identical M-R2 tables |
| NQ.v.0 (volume-roll continuous) | $7.6879 | Usable | **Broken.** On every switch day the incoming contract has no prior close in the series, so the same-contract return is undefined. M-R2's rolling r5, r20 and r252 are then blank for 5, 20 and 252 sessions after each roll, so r252 would be blank almost always (a roll each quarter). Shown in `test_volume_roll_continuous_series_breaks_mr2_features`. Making it usable would need a **substantive** change to M-R2's frozen feature definitions. Rejected |
| NQ.c.0 (calendar continuous) | $7.4509 | Exact (the DEV feed) | **Not usable.** One contract per day, held into its thin expiry week: the reason M-R2 v1.0 chose all contracts. Same switch-day problem |

**Result.** Within the provisional **$8.00** cap there is **no single minute purchase that serves both studies
without a substantive M-R2 change.** NQ.FUT 1-minute serves both exactly, with only the data-source amendment
(`MR2_AMENDMENT_2.md`).

### Exact costs (free quotes, 2026-11-12; window 2010-06-06 → 2017-01-01)

| Item | Records | Cost |
|---|---|---|
| **NQ.FUT ohlcv-1m** | 2,478,045 | **$9.0468** |
| Optional official-hourly verification (NQ.FUT ohlcv-1h), 2013-02-24 → 2013-04-08 | 1,363 | $0.0135 |
| Optional official-hourly verification (NQ.FUT ohlcv-1h), 2016-11-27 → 2016-12-20 | 1,013 | $0.0100 |
| **Joint total with verification** | | **$9.0703** |
| Alternative, two products: NQ.c.0 1-minute + NQ.FUT 1-hour | | $7.4509 + $0.7389 = $8.1898 |
| MMF alone on NQ.c.0 1-minute | | $7.4509 |

---

## 4. Testing ledger and multiplicity (owner item 3)

**Ledger** (`JOINT_LEDGER.csv`, frozen; the ledger code refuses unregistered tests and incomplete families):

| Family | Tests | Control |
|---|---|---|
| MMF-primary | 8: M4 vs M3 and M5 vs M2 on T1–T4 | Holm, α = 0.05, one-sided |
| MMF-secondary (H23 replication) | 6: M3 vs M2 and M3 vs M1 on T1–T3 | Holm, α = 0.05 |
| MR2-primary | 3: M1 vs M0, M2 vs M1, M3 vs M2 | Holm, α = 0.05 (as frozen) |
| Descriptive | Listed in `ledger_joint.DESCRIPTIVE` | Never tested |

**Policy:**
* **Prior explored hypotheses** are linked, not added to Holm: AP-H23 and the S1-tail rows used 2017–2021, and M-R2
  used no data. This is the programme rule: Holm across tests on overlapping data only.
* **Shared outcomes.** Both families read the same contracts' prices. MMF scores **magnitudes**; M-R2 scores
  **signs**. Familywise error is controlled **within** each family whatever the dependence between them. This is
  tested with correlated nulls (`test_familywise_error_controlled_under_correlated_nulls`).
* **Scope of claims.** A claim from one family is evidence only for that family's mechanism.
* **No test may be added, dropped or moved after the download.**

---

## 5. Isolation and run order (`isolation.py`; tests in `test_joint.py`)

* **Separate outputs.** Each study writes only to its own `out_2010_2016/` directory, write-once.
* **No cross-reading.** The static scan finds no import or path reference from one study to the other. It also
  detects planted violations.
* **Run order:**
  1. Purchase.
  2. Integrity gate (shared).
  3. Build the shared data layer once, and hash its outputs.
  4. Run MMF.
  5. Run M-R2.
  6. Write reports.

  Both specifications are frozen before step 1. Neither changes after either study's results exist.

---

## 6. Windows and effective sample (owner item 7; `windows.json`)

| Study | Window |
|---|---|
| MMF | 1,436 eligible sessions. Out of sample **2012-09-27 → 2016-12-30, 932 sessions** (2012: 56; 2013: 220; 2014: 216; 2015: 220; 2016: 220). About 900 after early closes. Effective n is reported per contrast |
| M-R2 | About 1,649 decision-day candidates. After MIN_TRAIN 378, about **1,270 scored days** (v1.1 power study: about 1,018 after its frozen exclusions) |

**v1.0 error corrected.** MMF v1.0 said "about 1,000" out-of-sample sessions; its own burn-ins gave only 680. See
Amendment 1 §E.

---

## 7. Power and the minimum relevant improvement (owner item 8)

**MMF** (conservative; Amendment 1 §F):

| Item | Value |
|---|---|
| Power for T2 at an ≈8% QLIKE gain | 80% |
| Power at the frozen 5% minimum | 55–60% |
| T4 | Underpowered (≤ 44%); cannot drive a GO |

**M-R2:** unchanged from Amendment 1 §6. Its incremental contrasts are nearly powerless; the marginal edge is
undetectable.

---

## 8. Tests (owner item 10): `tests/test_joint.py`, 19 passed

| Requirement | Tests |
|---|---|
| Point-in-time availability | `test_mmf_every_feature_known_before_its_origin`, `test_ex1_opening_features_unchanged_by_bars_after_1000`, `test_mr2_features_unchanged_by_bars_after_decision` |
| Non-overlapping targets | `test_mmf_targets_never_overlap_and_refits_never_see_them` |
| Roll and session alignment | `test_contract_expiry_identical_to_mr2`, `test_trading_day_rule_matches_engine_and_mr2`, `test_et_hour_boundaries_survive_dst`, `test_calendar_front_rolls_after_expiry_and_flags_change`, `test_mr2_volume_front_switches_before_expiry_buffer`, `test_volume_roll_continuous_series_breaks_mr2_features` |
| Cross-study isolation | `test_studies_do_not_import_or_read_each_other`, `test_isolation_scan_detects_violations`, `test_outputs_are_write_once_and_namespaced` |
| Multiple-testing controls | `test_ledger_families_and_adjustment_rules`, `test_familywise_error_controlled_under_correlated_nulls` |
| Reproducible hourly aggregation | `test_hourly_aggregation_equals_trade_built_hourly`, `test_hourly_aggregation_is_deterministic`, `test_mr2_pipeline_identical_on_aggregated_and_reference_hourly` |
| Windows | `test_window_audit_reproduces` |

**Errors found and fixed during the preflight** (none involved market data):
* the MMF T1 17:00 timing leak;
* the MMF window overstatement;
* the v.0 incompatibility with M-R2;
* two test-mask mistakes, where the test was wrong rather than the code: 18:00–24:00 belongs to the next trading
  day.

---

## 9. Remaining steps after approval, before download
1. **MMF model code.** Implement M0–M5, HAR, the walk-forward fitting and the evaluation exactly as frozen, with
   synthetic tests: a planted incremental predictor is detected, a null is not, and refits use no future data. Commit.
2. **Download script.**
   * the guard hard-codes NQ.FUT ohlcv-1m for 2010-06-06 → 2017-01-01;
   * re-quote immediately before purchase, and refuse if the quote exceeds the approved cap;
   * download in a single request;
   * then the integrity gate: record count within 1% of the quote, OHLC sanity, outright symbols only, expiry mapping
     for every symbol, and the degraded days listed.
3. **Optional verification.** If approved, buy the two official-hourly samples and compare them with the aggregated
   minutes. Any mismatch stops M-R2.

---

## 10. GO / NO-GO

**Recommendation: GO for the joint plan with NQ.FUT 1-minute, which requires raising the cap from $8.00 to $9.25.**
* Purchase: $9.0468.
* With the optional verification: $9.0703.

**Reasons:**
* It is the only single purchase that serves both studies without changing M-R2's science.
* It reconstructs MMF's DEV-identical series.
* It costs $1.59 more than NQ.c.0 for MMF alone, and buys M-R2's entire independent discovery set (otherwise $0.74
  separately).

**If the cap stays at $8.00:**
* **NO-GO for the joint plan.** Every product under $8 breaks M-R2, or needs a substantive change to its frozen
  features, which I do not recommend.
* **GO for MMF alone** on NQ.c.0 1-minute ($7.45), with M-R2 deferred. If M-R2 later buys its own NQ.FUT hourly data
  ($0.74), the slice is shared; the ledger already supports that.

**Rejected in all cases:** the NQ.v.0 shared purchase.
