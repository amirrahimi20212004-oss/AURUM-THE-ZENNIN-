# M-R2 Amendment 2: Data Source for the Joint Purchase (before any download) (2026-11-12)

**Base.**
* `MR2_PREREG.md` v1.0 (`9a98246`) and `MR2_AMENDMENT_1.md` v1.1 (`110ddc1`), both preserved unchanged.
* `mr2.py` v1.1 is **not modified**.

**This amendment changes only how M-R2's hourly input is obtained**, and it applies only if the owner approves the
joint NQ.FUT 1-minute purchase.

## 1. Change
* **v1.1 data:** NQ.FUT ohlcv-1h (every outright), 2010-06-06 → 2017-01-01.
* **Amendment 2 data:** NQ.FUT **ohlcv-1m**, the same contracts and window, aggregated to hourly by
  `research/joint/jdata.aggregate_hourly`.
* **How the hourly bars are built:**
  * one row per contract and UTC hour containing at least one minute bar;
  * O = the first minute's open, H = max, L = min, C = the last minute's close, V = the sum;
  * ts = the hour **start** (the v1.1 convention verified in Amendment 1 §1).
* **Downstream:** the result is passed unchanged to `mr2.prepare_bars → daily_table → features → targets`.

## 2. Equivalence audit (owner item 4)

| Aspect | Exact? | Evidence |
|---|---|---|
| Bar stamping (start time; [14:00, 15:00) complete at 15:00:00) | Yes | Same convention; the aggregation floors each minute's start to its hour |
| ET hours across DST | Yes | ET offsets are whole hours, so UTC hour boundaries are ET hour boundaries. Test `test_et_hour_boundaries_survive_dst`: 14:00 ET = 19:00 UTC in winter, 18:00 UTC in summer |
| Trading day (18:00 ET → 17:00 ET) | Yes | `jdata.trading_day` equals `mr2.prepare_bars` and `engine.add_sessions` (tested) |
| Contract selection (previous-day volume, 10-day expiry buffer, ≥ 100 contracts in the 14:00 bar) | Yes | Every outright is present, so `daily_table` runs unchanged. Tested on a synthetic roll: the buffer forces the switch by 2013-03-06 |
| Same-contract returns at rolls | Yes | All contracts are held, so the incoming contract's prior 14:00 close exists. Contrast test: a volume-roll continuous series makes it undefined |
| Settlement | Not used | M-R2 uses last-trade closes only, never settlement prices. Unchanged |
| OHLCV values against Databento's own ohlcv-1h | **Equal by construction**, not yet observed | Both are aggregates of the same CME trade prints. On synthetic trades, minute → hour aggregation equals hour bars built directly from the trades, exactly, and the whole M-R2 pipeline gives identical tables (tests `test_hourly_aggregation_equals_trade_built_hourly`, `test_mr2_pipeline_identical_on_aggregated_and_reference_hourly`) |
| Hours with no trades | Yes | No minute bars means no hourly row, as with exchange-trade hourly bars |

### Residual risk and how it is closed
Databento's own hourly records could differ from the aggregated minutes, for example through a different handling of
trades at hour boundaries. The owner can close this before running:
* **Option A (recommended):** buy two tiny official hourly samples (NQ.FUT ohlcv-1h, every contract):
  * 2013-02-24 → 2013-04-08 ($0.0135; a roll and a DST change);
  * 2016-11-27 → 2016-12-20 ($0.0100; a roll and expiry).

  Compare them with the aggregated minutes for the same contracts. **Any mismatch stops M-R2** before features are
  computed.
* **Option B (no extra spend):** run M-R2 on the aggregated bars as specified, and disclose that official-hourly
  equality was not observed.

## 3. Unchanged
Everything else in v1.1:
* features;
* models M0–M3;
* walk-forward (MIN_TRAIN 378, refit every 21 days);
* decision and fill times (15:00:01 decision; the close of the 15:00 bar);
* costs;
* the GO / INCONCLUSIVE / STOP rules;
* Holm m = 3;
* the power study.

## 4. Independence statement (updated)
**2010–2016 has never been used for any price, return, volume or outcome in any Aurum study.** The only contact was
M-R2's **free record counts** (numbers of trade-bearing bars) on about 20 sampled sessions, used to check timestamps,
the session schedule and holiday closures (`schedule_audit_counts.json`).

## 5. Cross-study rules
See `research/joint/JOINT_PLAN.md`:
* M-R2 code never imports MMF code or reads MMF outputs;
* outputs go to `mr2/out_2010_2016/`, write-once;
* the specification is frozen before download and is not changed after either study's results exist.
