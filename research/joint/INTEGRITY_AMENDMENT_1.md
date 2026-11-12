# Integrity Amendment 1 (owner Option A, 2026-11-12)

**Authority.** Owner message "AURUM — APPROVE OPTION A". Maximum additional expenditure is $0.

**Written before any outcome.** No MMF or M-R2 target, forecast, return or outcome statistic had been computed when
this amendment was written.

**Scope.** Only two check definitions in `research/joint/integrity.py` change: check 6 (timestamps) and check 2
(coverage). The volume-roll FAIL is kept as a FAIL, then accepted by the owner and disclosed.

**What does not change.** Every MMF and M-R2 file keeps its `c9786c6` hash. Their hypotheses, models, targets,
features, thresholds, sample exclusions, contract-selection rules (including M-R2's 10-day expiry buffer) and GO/STOP
rules are untouched.

## 1. What is preserved

| Item | Location |
|---|---|
| Original frozen integrity code (byte-identical to `c9786c6`) | `frozen/integrity_c9786c6.py` |
| Original freeze record (byte-identical to `c9786c6`) | `frozen/FREEZE_RECORD_c9786c6.json` (sha256 `a83a46aa…`) |
| Original failing integrity report | `integrity_report_v1_FAIL.json` (git rename of `integrity_report.json`) |
| Failure diagnosis | `INTEGRITY_FAILURE_2026-11-12.md`, `integrity_diagnosis.json` |
| Purchase log | `fetch_log.json` (unchanged) |

## 2. Code differences (`integrity.py`, sha256 `043d88b9…` → `324a0eb3…`)

| Check | Frozen definition | Amended definition | Why |
|---|---|---|---|
| 6 timestamps | FAIL if any bar starts at 17:00–17:59 ET | FAIL if any bar starts at **17:31–17:59 ET**. Bars from 17:00 to 17:30 are counted and reported by year (`halt_check`) | The 2010–2016 CME Globex equity schedule traded until about 17:15–17:30 ET. 21,011 such bars, all in 2010–2016. The premise was wrong. Neither study uses these bars |
| 2 coverage | FAIL if more than 1% of calendar sessions lack calendar-front RTH bars | A missing session that is a **quarterly expiry Friday** counts as an *expected gap* only if (a) the expiring contract has **0** RTH bars, (b) the next contract has **≥ 380** RTH bars and (c) the day is inside the roll window (`expiry_friday_status`). Any other pattern, and every other missing day, still counts. Threshold unchanged at ≤ 1% unexplained | The calendar-front rule (DEV-identical; Databento `NQ.c.0` behaves the same way) keeps the expiring contract through expiry Friday. That contract settles at 09:30 |
| `PASS` | All checks `ok` | All checks `ok` **except** `roll_volume`, which stays `ok = false` and is listed under `owner_accepted_failures` | Owner Option A: accept and disclose the finding; M-R2's rule is unchanged |

The report also records `"amendment": "INTEGRITY_AMENDMENT_1.md"`. Every other check (file, contracts, bar sanity,
completeness, calendar roll, official hourly agreement) and every threshold is identical.

## 3. Independent verification of the expiry-Friday exclusions (owner item 3)

`expiry_friday_verification.json` was computed with a separate script, not with `integrity.py`. For each of the 27
quarterly expiry Fridays (2010-06-18 → 2016-12-16) it counts RTH minute bars for **every** contract present:

* **Expiring contract.** Last bar at 09:28 or 09:29 ET on every expiry Friday, then 0 RTH bars (final settlement is
  at the 09:30 open).
* **Next contract.** 390 of 390 RTH bars on all 27 days.
* **Other contracts.** The deferred months had 0–41 RTH bars. No other contract has a fuller session.
* **Conclusion.** The full session exists in the next contract, and it is the contract both studies hold from the
  next session. The gap is a property of the calendar-front rule, not overlooked data.
* **Effect on MMF.** None. All 27 days are inside MMF's frozen roll-window exclusion and were never eligible.
* **Effect on M-R2.** None. M-R2 selects by the previous day's volume with a 10-day buffer, so on every expiry Friday
  it already holds the next contract.

| Expiry Friday | Expiring → next | Next RTH bars | Expiring last bar (ET) |
|---|---|---|---|
| 2010-06-18 … 2016-12-16 (27 days) | NQM0→NQU0 … NQZ6→NQH7 | 390 on all 27 | 09:28–09:29 on all 27 |

## 4. Genuine gap: 2014-12-31 (owner item 4)

**What is missing.** 2014-12-31 has **0 bars for any contract** in the purchased file. The exchange was open that
day. This is a vendor gap; it is kept, documented and not repaired.

**Coverage.** It is the only unexplained missing session: 1 of about 1,650, or 0.06%. The threshold is 1%.

**MMF.** The ≥ 380-bar rule makes 2014-12-31 ineligible automatically. Under the frozen rules the 2015-01-02 T1
close-to-close target and the lagged inputs span **2014-12-30 16:00 → 2015-01-02 16:00**: two trading days instead
of one. The rule is kept as frozen and the anomaly is reported. Its effect is at most one T1 observation.

**M-R2.** For the decision on 2015-01-02, "previous day" is 2014-12-30.

## 5. M-R2 buffer-forced sessions (owner items 5–6)

**The rule.** M-R2 v1.1's contract-selection rule is preserved exactly: it takes the previous day's volume leader
among contracts expiring **more than 10 days after d**. These sessions are not removed, re-weighted or optimised.

**The manifest.** `buffer_forced_manifest.csv` comes from `buffer_manifest.py` (structural only: no prices, returns
or outcomes). It lists every session where the previous day's overall volume leader expires within 10 days, so the
buffer forces the next contract.

| Quantity | Value |
|---|---|
| Sessions | **107** (12 in 2010, the partial first year; 15–16 per year in 2011–2016) |
| Days to the leader's expiry | 10: 27, 9: 27, 8: 26, 7: 26, 4: 1 |
| Days to the selected front's expiry | 91–108 (median 100) |
| Selected front's share of the two contracts' previous-day volume | p10 0.66%, **median 1.9%**, p90 18.7% |
| M-R2 14:00-bar liquidity rule (≥ 100 contracts) | passes on **104 of 107**. Fails on 2013-12-10 (61), 2016-06-07 (99) and 2016-09-06 (83); M-R2's own frozen rule then makes no decision |
| 14:00 and 15:00 bars of the selected front present | 107 of 107 |

**Limitation, disclosed.** On these days M-R2 decides and fills on a contract carrying about 2% of the previous day's
volume. The frozen 1-tick-per-fill cost assumption may be optimistic there. Results are reported as frozen. Any
split by buffer-forced status is descriptive only and outside the GO/STOP decision.

## 6. Tests and hashes

**New tests.** `tests/test_integrity_amendment.py`:
* the halt check accepts bars from 17:00 to 17:30 and rejects 17:31–17:59;
* an expiry-Friday gap is expected only with the exact pattern, and not if the next contract is also missing or on
  an ordinary day.

The shared synthetic fixture `test_joint.synth_trades` stops the expiring contract only in the second half of each
hour. That is a quirk of the old fixture, so the new test imposes the 09:30 stop explicitly. The frozen test file is
unchanged.

**Results** (`amendment1_tests.log`): joint 23 passed (21 frozen + 2 new), MMF 8 passed, M-R2 17 passed, so **48 of
48**.

**Test isolation.** Run in a *single* pytest process, one M-R2 test fails, because the adapter test in
`test_integration.py` calls `run_mr2_2010_2016.main()`. That call rebinds `run_mr2.load_bars` in the process
(`amendment1_tests_combined_process.log`). This is a test-isolation artefact only:
* every suite passes in its own process, which is how the frozen prefreeze log was produced;
* the real run is one process calling `main()` once.

No frozen code is changed for it.

**Freeze record.** `FREEZE_RECORD.json` now has 36 files:
* the `integrity.py` hash updated;
* added: the new test, `buffer_manifest.py` and the two `frozen/` copies;
* an `amendment_1` block holding the old and new `integrity.py` hashes and the previous record's hash.

All 32 originally frozen files other than `integrity.py` are byte-identical to `c9786c6`.

**Order.** This amendment is committed before the amended gate is run. Both studies run once only if the gate passes.
