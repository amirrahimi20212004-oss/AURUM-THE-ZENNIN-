# H-XI-1 Stage 1: Execution Defect Report (2026-11-16)

**Status: STOPPED. No result exists and no outcome was viewed.**

## What happened

**The authorized single execution** (`python3 run_xi_stage1.py`, runner frozen at commit `ea4d8c2`) **crashed** with
exit code 1. The log is `xi_stage1_run.log`.

**Where.** `run_xi_stage1.py`, line 224, in **secondary test S5** (the magnitude-matched control), after the gates
passed and the 239-event Stage 0 reproduction check passed:

```
ev_dec = dec.reindex(pd.DatetimeIndex(PR.t.map(pd.Timestamp))).values
ValueError: Tz-aware datetime.datetime cannot be converted to datetime64 unless utc=True
```

**Cause.** `PR.t` holds event timestamps as ET strings with **mixed UTC offsets** (−04:00 EDT, −05:00 EST).
`pd.DatetimeIndex` refuses mixed-offset aware datetimes.

**Why the pre-run dry run missed it.** It used synthetic data for April–October 2017 only, which never crosses a DST
transition, so every timestamp had one offset. **This is a gap in my pre-run testing.**

## What was and was not produced

* **Not produced:** no results file. `xi_stage1_results.json` is absent, because the runner writes only at the end.
* **Not shown:** nothing was printed except the traceback.
* **Computed in memory only:** the primary statistics and S1–S4, discarded at exit.
* **Viewed:** no primary or secondary outcome value, by anyone.
* **Not touched:** no protected data, no purchase.

## Impact

* **The defect is in reporting code for S5 only.** It does not change any signal definition, exclusion, beta, outcome
  or primary statistic.
* **The primary event set was reproduced** (the 239-event check passed before the crash).

## Proposed minimal fix (NOT applied; requires owner approval)

**Code change.** One line:

```
ev_dec = dec.reindex(pd.to_datetime(PR.t, utc=True).dt.tz_convert(X.ET)).values
```

**Audit of the same bug class.** The other string-timestamp parses are scalar `pd.Timestamp(r.t)` calls (S4), which
handle offsets correctly. No other change is proposed.

**Re-verification before any re-execution:**
1. Re-run the synthetic dry run over a span that crosses DST (e.g. synthetic 2017-04 → 2018-04).
2. Update `FREEZE_RECORD_XI_STAGE1.json`, keeping the current record as `_v1`.

**Request.** Approval to apply the fix and to perform **one** re-execution. The specification, definitions,
exclusions, horizons and tests stay unchanged.
