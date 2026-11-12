# Joint Purchase: Integrity Gate FAILED; Both Studies Stopped (2026-11-12)

**Status.** The data was purchased and downloaded. The frozen integrity gate (`integrity.py`, frozen at `c9786c6`)
returned **FAIL on 3 of 11 checks**. **Neither MMF nor M-R2 has been run.** No target, forecast, return or outcome
statistic has been computed. The diagnosis below uses only structural information: timestamps, dates, symbols and
contract volumes.

## Purchase

| Item | Value |
|---|---|
| Requests | NQ.FUT ohlcv-1m 2010-06-06 → 2017-01-01; NQ.FUT ohlcv-1h 2013-02-24 → 2013-04-08; NQ.FUT ohlcv-1h 2016-11-27 → 2016-12-20 |
| Re-quote immediately before download | **$9.0704** (limit $9.25 = min(cap, owner-confirmed credit, owner-confirmed monthly allowance)) |
| Downloads | One attempt each, no retries. Sizes 34,265,811 / 24,634 / 20,037 bytes. SHA-256 in `fetch_log.json` |
| Records | 2,478,045, exactly the quote |
| Actual billed amount | Not visible to Aurum (portal only). Expected about $9.07. Remaining credit should be at least $0.18 if the confirmed credit was at least $9.25 |

## Checks

| Check | Result | Diagnosis |
|---|---|---|
| File count, window, contracts, bar sanity | PASS | 2,478,045 records = the quote. Every expected quarterly contract is present; 88,974 spread bars dropped. No duplicates, OHLC violations or off-tick prices |
| Session completeness | PASS | 96.4% of calendar-front sessions have at least 380 regular-hours bars |
| Calendar roll | PASS | 27 changes, all on the first session after expiry |
| **Official hourly agreement** | **PASS** | 1,914 official hourly bars compared: **0 mismatches** in O, H, L, C or volume, including every 14:00 and 15:00 ET bar. One aggregated hour lies at the edge of a sample window |
| **Timestamps** ("no bars 17:00–18:00 ET") | **FAIL** | 21,011 bars between 17:00 and 17:30 ET, 2010–2015 (only 1 in 2016). This is **the historical CME schedule**: Globex equity-index trading ran to 17:15 ET, with some activity to 17:30, before the later schedule change. The M-R2 schedule audit had already counted trades in 17:00–17:15 in 2011–2015. My check's premise was wrong. Both studies map these bars to trading day d (before 18:00), and neither uses them (MMF: RTH plus 18:00 → 16:00; M-R2: hours 18 → 15). **A check-definition error, not material** |
| **Coverage** (≤ 1% of sessions missing) | **FAIL** | 28 missing: **27 are quarterly expiry Fridays**. The calendar front keeps the expiring contract through expiry Friday (Databento NQ.c.0 does the same), and that contract stops at the 09:30 final settlement, so the session has no regular-hours front bars. The DEV grid lacks the same sessions. They are inside MMF roll windows and were never eligible. **One genuine gap: 2014-12-31** (no regular-hours front bars; 0.06% of sessions). Excluding expiry Fridays, coverage passes. **A check-definition error; one immaterial gap** |
| **Volume roll** (switch before the 10-day buffer in ≥ 90% of quarters) | **FAIL** | The previous-day-volume leader switches only **3–4 days before expiry** (median 4) in all 27 quarters. So M-R2 v1.1's 10-day expiry buffer forces the switch first, on **107 sessions (about 4 per quarter)**. On those sessions M-R2's frozen rule selects the next contract, which had a median **1.9%** of the previous day's volume; 97% of these sessions still pass M-R2's own ≥ 100-contracts-in-the-14:00-bar liquidity rule. **This contradicts the premise stated in `MR2_AMENDMENT_1.md` §3**, "the volume-led switch happens before the expiry buffer forces it". The rule itself is unambiguous and applies as frozen. What is wrong is the description that the traded contract is always the most liquid one |

## Assessment
* **Timestamps and coverage** fail because the checks were defined wrongly, not because the data is bad. Neither
  touches any input either study uses. One session (2014-12-31) is genuinely missing; MMF's ≥ 380-bar rule excludes
  it automatically.
* **The volume-roll finding is a real discrepancy, for M-R2 only.** About 107 of about 1,650 sessions (6.5%) would
  be decided and filled on the next contract while it carried only about 2% of the previous day's volume. Execution
  at 1 tick per fill may be optimistic on those days. It does not affect MMF: MMF uses the calendar front with the
  DEV-identical rule and roll-window exclusion.

## Options requiring owner approval (nothing is changed or run until one is chosen)

**A. Integrity amendment, then run both as frozen.**
* Correct the timestamp check to the historical schedule: no bars between 17:30 and 18:00 ET.
* Correct the coverage check to exclude quarterly expiry Fridays.
* Run M-R2 v1.1 unchanged, and disclose that about 107 decision days use the next contract under the buffer rule.

**B. As A, plus a pre-run M-R2 amendment.** No M-R2 decision on buffer-forced sessions: the selected contract had
less than 50% of the previous day's volume among the two nearest contracts. This is a substantive rule change,
written before any outcome; it removes about 6.5% of days.

**C. Run MMF only** (after the check corrections in A). M-R2 stays stopped.

**D. Stop both.** The data is held but unused.

**Recommendation: A**, with the disclosure.
* M-R2's rule was frozen with the 10-day buffer on purpose: never hold into the expiry week. Its liquidity rule
  still passes on 97% of those days.
* Changing the rule now (B) would be an amendment written after seeing structural data, though not outcomes.
* Option A keeps the preregistration intact.

**MMF is unaffected under any option except D.**
