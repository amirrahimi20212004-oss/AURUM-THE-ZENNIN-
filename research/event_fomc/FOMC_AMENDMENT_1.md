# H-FOMC-IND Amendment 1 (v1.0 → v1.1, 2026-11-15; before any execution)

**Authority.** Owner message "resolve three issues before the final approval checkpoint".

**Not done.** The historical test has not been run. No FOMC-window or control-window return has been computed.

**Unchanged:**
* the primary hypothesis (long NQ over the 24 hours ending 15 minutes before the statement);
* direction, contract rule, costs, criteria and secondaries.

**What changes:**
1. The release **clock** now uses official sources.
2. The calibration target of the published-size verdict is now the gross mean.
3. Descriptive sensitivity reporting is added.

**v1.0 preserved:** `FOMC_SPEC_v1.0.md`, `fomc_events_v1.0.json`, `FOMC_EVENT_LIST_v1.0.md`, `power_audit_v1.0.json`,
`FREEZE_RECORD_FOMC_v1.0.json`.

## Issue 1: the nine unconfirmed release times

**The nine dates** (v1.0 volume check failed or disagreed): 2011-01-26, 2011-04-27, 2011-06-22, 2011-08-09,
2011-09-21, 2011-11-02, 2011-12-13, 2012-04-25, 2013-01-30.

**Cached historical pages.** The Fed historical pages already cached (`calendar_raw/fomchistorical*.htm`) list the
meetings and press-conference links but **no release times**. The statement press-release pages say only "For
immediate release".

**Official sources fetched and cached** (`fed_release_time_sources/`, public federalreserve.gov pages):

| Source | Content |
|---|---|
| `monetary20110324a.htm` | Press briefings in 2011 after April 27, June 22 and November 2; *"the FOMC statement is expected to be released at around 12:30 p.m., one hour and forty-five minutes earlier than for other FOMC meetings"*. So other 2011 meetings: **14:15** |
| `monetary20130313a.htm` | *"Committee policy statements for all regularly scheduled meetings will now be released at 2 p.m. Eastern Time."* So statements were 14:15 before this date and **14:00** from 2013-03-20 |
| `fomcpresconf*.htm` (24 pages, 2011–2016) | Each press-conference meeting's statement time, e.g. "(Released January 25, 2012 at 12:20 p.m.)" |

**Results.**
* **All 53 meetings now have an official time:**
  * OFFICIAL_PAGE 24;
  * OFFICIAL_RULE_2011 5;
  * OFFICIAL_SCHEDULE_PRE_2013_CHANGE 9 (2010, 2012 non-press-conference meetings and 2013-01-30; the standing 2:15
    schedule, consistent with the 2013 change notice; volume agrees for every one);
  * OFFICIAL_RULE_2013 15.
* **The v1.0 policy table was wrong in places:**
  * 2012 press-conference statements were at **12:20 (2012-01-25) and 12:35 (04-25, 06-20, 09-13)**, not 12:30;
  * **2013-01-30 was at 14:15**, before the 2:00 pm change.
* **v1.0's conservative rule created mixed pre-release gaps** of 15 to 120 minutes. **v1.1 uses one rule:** exit =
  official time − 15 min; entry = the same clock time on the previous trading day. All 53 windows last exactly 24 h
  and end exactly 15 min before the release (tested).

**Windows that changed from v1.0** (8; every other window is identical):

| Meeting | v1.0 exit | v1.1 exit | Official time |
|---|---|---|---|
| 2011-08-09 | 13:45 | 14:00 | 14:15 |
| 2011-09-21 | 12:15 | 14:00 | 14:15 |
| 2011-12-13 | 13:45 | 14:00 | 14:15 |
| 2012-01-25 | 12:15 | **12:05** | 12:20 (v1.0's 12:15 exit was only 5 minutes before the release) |
| 2012-04-25 | 12:15 | 12:20 | 12:35 |
| 2012-06-20 | 12:15 | 12:20 | 12:35 |
| 2012-09-13 | 12:15 | 12:20 | 12:35 |
| 2013-01-30 | 13:45 | 14:00 | 14:15 |

**Pre-specified sensitivity** (reported by `run_fomc.py`, descriptive only, cannot change the verdict):
* (a) excluding the nine v1.0-unverified meetings (n = 44);
* (b) the v1.0 conservative windows;
* (c) only meetings with a meeting-specific official page time (n = 24).

**Power at n = 44** (exact noncentral-t, σ 106 bp): **0.89 at 49 bp, 0.40 at 25 bp, 0.19 at 15 bp; MDE 40.4 bp.**
Exclusion would cost about 0.05 of power at 49 bp and about 0.06 at 25 bp.

## Issue 2: execution-price integrity

**Timestamp convention: `ts_event` is the bar OPEN time** (`bar_timestamp_check.json`, timestamps only):

| Bar timestamp | 2014–2016 bar counts (per year) | Meaning |
|---|---|---|
| 16:13 | 326–360 | |
| 16:14 | 360–392 | Last bar before the halt |
| 16:15–16:29 | **0** | The daily halt |
| 16:30 | 318–320 | Reopen |
| 17:59 | **0** | Closed |
| 18:00 | 332–352 | Session open |
| 18:01 | 293–310 | |

No timestamp has non-zero seconds. A bar stamped 16:14 therefore covers 16:14:00–16:14:59. This also matches the
integrity gate's exact agreement with official hourly bars when hour h aggregates minutes h:00–h:59.

**The price used at each stamp ts.**
* It is the **close of the bar starting at ts − 1 min**, i.e. the **last trade in [ts − 1 min, ts)**, falling back to
  bars up to 5 minutes older. All 53 entries and exits have a bar exactly at ts − 1 min.
* It is fully known at ts. **No look-ahead:** the rule is calendar-timed and never conditions on prices, and the exit
  precedes the release by 15 minutes.

**Executable or reference?** It is a **historical reference price, not an executable quote.** A market buy at ts fills
at the prevailing ask, and a sell at the bid. The last trade can be up to about 60 s old and sits at either the bid or
the ask. **No bid/ask history for 2010–2016 is held.**

**Slippage implications.**
* The cost model charges **0.725 pts per round turn (base)**: about 1 tick adverse per side plus fees, against NQ's
  usual 1-tick spread, i.e. half a tick for crossing. It charges **1.30 pts (stress)**.
* The reference-price noise (last trade at bid or ask; within-minute movement) is symmetric. It adds variance (about
  1–2 bp against the 106 bp s.d.), not bias.
* The pre-FOMC drift itself over one minute is about 0.03 bp, negligible.
* Disclosed as an unobserved execution assumption.

## Issue 3: verdict interpretation

**Change made: PUBLISHED_SIZE_EXCLUDED now uses the gross bound.** The published 49 bp is a **gross** figure, and v1.0
compared the **net** bound with it (about 2.4 bp lower). As a result, P(reject 49 | true gross 49) was 5.0–5.7% in
ordinary scenarios and 6.9% under strong clustering. v1.1 compares the upper bound of the **gross** mean (net bound +
mean base cost) with 49 bp. Code and tests are updated.

**Full verdict distribution (v1.1)** under main scenario S2 (σ 106 bp, t(4), heteroskedastic, costs from each event's
price level, 20,000 replications):

| True gross effect | SUPPORTED | NEGATIVE | NOT_ECONOMIC | PUBLISHED_SIZE_EXCLUDED | INCONCLUSIVE | INVALID |
|---|---|---|---|---|---|---|
| 0 bp | 0.023 | 0.562 | 0.000 | 0.361 | 0.054 | 0.000 |
| 15 bp | 0.169 | 0.198 | 0.000 | 0.518 | 0.114 | 0.000 |
| 20 bp | 0.272 | 0.120 | 0.000 | 0.477 | 0.131 | 0.000 |
| 25 bp | 0.386 | 0.069 | 0.000 | 0.407 | 0.138 | 0.000 |
| 30 bp | 0.534 | 0.035 | 0.000 | 0.302 | 0.129 | 0.000 |
| 37 bp | 0.709 | 0.011 | 0.000 | 0.171 | 0.109 | 0.000 |
| 49 bp | 0.895 | 0.002 | 0.000 | 0.041 | 0.062 | 0.000 |

**Other scenarios** (`power_audit.json`):
* S5 year clustering τ = 20 bp: SUPPORTED 0.87 at 49 bp, 0.39 at 25 bp; false SUPPORTED at 0 = 0.038.
* S6 σ × 1.25: SUPPORTED 0.79 at 49 bp, 0.32 at 25 bp; INCONCLUSIVE rises to 0.15–0.31.

**NOT_ECONOMIC has probability 0 everywhere.** At n = 53 the bound cannot fall below 15 bp without the mean being ≤ 0,
which is NEGATIVE first. It is kept for completeness and never relied on.

**Calibration of PUBLISHED_SIZE_EXCLUDED** (100,000 replications). Probability that *any* verdict rejects 49 bp
(PUBLISHED_SIZE_EXCLUDED, NEGATIVE or NOT_ECONOMIC):

| Scenario | True 49 bp | 55 bp | 60 bp |
|---|---|---|---|
| S1 normal, homoskedastic | **0.046** | 0.018 | 0.008 |
| S2 t(4), heteroskedastic | **0.041** | 0.015 | 0.006 |
| S6 σ × 1.25 | **0.046** | 0.022 | 0.011 |
| S5 strong year clustering τ = 20 bp | **0.061** | 0.027 | 0.013 |

* **Calibrated at or below the nominal 5%** in the iid, fat-tailed, heteroskedastic and high-σ scenarios. It is
  conservative because of the max(iid, HAC) standard error.
* **Mildly anti-conservative (6.1%)** only if pre-FOMC returns share a common within-year drift component as large as
  the effect itself. Disclosed.
* A synthetic test asserts 3.5–5.5% under iid normality.

**What a negative result does and does not show:**

| Outcome | What it can conclude | What it cannot conclude |
|---|---|---|
| **NEGATIVE** (mean ≤ 0) | Strong evidence against a sizeable 2010–2016 NQ drift: P(NEGATIVE) = 0.002 at 49 bp, 0.011 at 37, 0.035 at 30. Combined with the published claim, the published-size drift did not occur in NQ in this period | It does **not** show the drift is zero (P(NEGATIVE) = 0.56 at 0 and **0.20 at 15 bp**). It says nothing about the current era (2022+), other instruments (SPX/ES), or other windows |
| **PUBLISHED_SIZE_EXCLUDED** (mean > 0, gross upper bound < 49) | The published 49 bp magnitude is rejected for 2010–2016 NQ at a calibrated ≤ 5% error rate | It does **not** rule out a smaller positive drift of 15–37 bp. Those effects produce this verdict 17–52% of the time. It is not evidence of zero |
| **INCONCLUSIVE** | The data cannot separate the published size from much smaller effects | Nothing about the sign |
| **NOT_ECONOMIC** | Not reachable at n = 53 | — |
| **SUPPORTED_INDEPENDENT** | Historical evidence consistent with a sizeable drift (false-support rate 0.02–0.04 at 0 bp) | It does **not** establish the effect's size: a true 15 bp effect is SUPPORTED 17% of the time. It is not current-era or deployment evidence |

**Bottom line on informativeness.** The test can discriminate **"published size" from "no or small drift"** well,
with error rates of a few percent at both ends. It **cannot discriminate 0 from 15–20 bp**: the standard error is
about 15 bp. A negative result is informative about the published claim and about large effects, not about whether
a small effect exists.

## Freeze

**Tests:** 14 synthetic tests pass (`fomc_tests.log`). New ones cover the gross-bound calibration, the uniform
15-minute gap with 24-hour windows matching the official page times, and the sensitivity helper.

**Freeze record:** `FREEZE_RECORD_FOMC.json` v1.1, with every hash recomputed. The v1.0 record is kept and referenced
by its hash.
