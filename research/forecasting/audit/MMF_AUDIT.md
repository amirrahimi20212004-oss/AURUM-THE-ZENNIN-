# MMF Success Audit (2026-11-12)

**Authority.** Owner message "AURUM — MMF SUCCESS AUDIT & ECONOMIC UTILITY DESIGN". $0.

**Read-only.** No model was fitted. No original forecast or result was changed: `out_2010_2016/` is untouched.

**Independent code.** `audit/mmf_audit.py` imports none of `mmf_*`, `jdata`, `engine` or `features`. It has its
own expiry calendar, trading-day rule, front selection, minute grid, scores, HAC, bootstraps and Holm.

**Outputs.** `audit/mmf_audit.json` (write-once) and `audit/mmf_audit_supplement.json`.

**Verdict.** No material implementation or statistical defect. MMF's GO on T2 and T3 stands. Four
**non-material** findings:
* the heavy-tailed loss differentials, with gains concentrated in large-surprise sessions;
* the opening information that only M4 and M5 receive;
* a weak 2013;
* one correction to my own earlier description of the window.

## Findings by audit item

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Same target, same interval, for every model | **Pass** | Each forecast file has a single `y`, identical to the panel target on all 875 rows: T1 `r2_floor`, T2 `rv_t2`, T3 `lr_t3`, T4 `event_2.0`. The T1 M3/HAR models use the 18:00→16:00 RV series as *input* and are mapped to the r² scale with a training-only ratio. Their target is the same |close-to-close|² |
| 2 | Features observable at the decision time | **Pass** | Rebuilt from the raw minute file using only bars **starting before 10:00** (grid columns 0–29) and earlier sessions. `or_width`, `relvol30`, `gap`, `vol_exp`, `rv20` and `sigma_base` match the frozen panel to ≤ 5e-9 relative on every compared session. No session needed back-filling from a bar at or after 10:00. T1 uses only `vol_exp` (d−1 information; origin 16:00 on d−1) |
| 3 | Consistent definitions and units | **Pass** | Rebuilt independently: T2 = Σ of 72 five-minute squared log returns 10:00→16:00 (variance); T3 = log(max H / min L) over the 10:00–15:59 bars (log-price units, scored by squared error); T1 = log close-to-close (15:59 → 15:59, same contract), squared with a one-tick floor; T4 move = log(15:55 open / 10:00 price) against σ_base = rv20·√356. Max relative difference against the panel ≤ 1e-12; event flags identical. *Immaterial:* the T4 window holds 355 one-minute returns but the frozen scaling uses √356 (factor 1.0014) |
| 4 | Refits use only completed targets | **Pass** | T2–T4: every row's `n_train` equals the number of eligible rows strictly before its refit day (875/875). T1 is **stricter**: its origin is 16:00 on d−1, and the strict "ended before" rule also drops the previous day's row, whose target ends exactly then (49/49 checkable refits consistent). No refit day falls after its forecast day. Filters use values strictly before d; winsorisation uses past values only |
| 5 | Predictions positive and valid | **Pass** | 0 non-finite and 0 non-positive forecasts in T1/T2/T3. All T4 probabilities lie strictly in (0, 1) |
| 6 | Scoring functions | **Pass** | QLIKE = y/f − ln(y/f) − 1 (Patton's robust form, the same ranking as ln f + y/f); squared error for T3; Brier for T4. Mean losses re-computed to ≤ 4e-11 of the saved values |
| 7 | DM tests and bootstrap intervals | **Pass, with a caveat** | DM t-statistics reproduced exactly. Loss differentials are **very heavy-tailed** (excess kurtosis 45–550) and mildly autocorrelated (lag-1 ACF 0.06–0.48). Every T2/T3 GO contrast stays significant at HAC lags 6, 10, 20 and 40 (largest p 0.0042), for stationary-bootstrap blocks of 5, 10, 20 and 50, and under a calendar-month cluster bootstrap (T2 M4/M3 CI [8.6%, 17.3%]; T3 M4/M3 [5.0%, 12.3%]; block 50: [2.8%, 13.0%]). *Minor:* `p_boot_one_sided` (share of bootstrap means ≤ 0) is not a null-centred p-value. It is reported but never used for a decision |
| 8 | Multiple-testing corrections | **Pass** | Holm re-implemented. All 8 primary and 6 secondary adjusted p-values identical; both families complete. The four GO contrasts survive Bonferroni across all 17 programme tests (largest 0.011) |
| 9 | Fair comparison, identical information | **Pass as preregistered; disclosed limit** | Every model in a target uses the same sessions, target and training rows. **The information sets differ by design:** M4 and M5 add the 09:30–10:00 opening data, which no baseline sees, and no registered baseline uses that data naively. The gain is therefore *opening information plus a regression map*, not modelling alone. Against the strongest feature-free baseline (HAR, descriptive): T2 +12.9% (DM t 5.5), T3 +8.3% (t 2.6). M3's T2 calibration slope is already 0.99, so recalibration of M3 is not the main source. M5's +40.7% mostly reflects how weak the EWMA anchor is |
| 10 | Not dominated by a few sessions | **Pass, with a caveat** | Gains are **concentrated**: the top 10 sessions (1.1%) give 42% (T2) and 52% (T3) of the total M4-vs-M3 gain. But **symmetric trimming** of 1–5% of both tails leaves T2 at +11.9 to +12.3% and T3 at +6.5 to +8.0%. Sign tests: T2 59% of days better (p 4e-8), T3 53% (p 0.021). Month jackknife ranges: T2 12.1–14.0%, T3 7.4–9.6%. Gains are U-shaped in `or_width` and `relvol30` (largest in the extreme quintiles), as expected if the opening data is what informs. **T3 M4 vs M3 is the weakest GO contrast**: its median daily gain is about 1% of the anchor loss |
| 11 | Shortened window explained and reproducible | **Pass; my earlier note corrected** | Reproduced exactly: 1,591 panel sessions → 169 in roll windows → 1,384 eligible → 113 lack 126 rows of past feature history (the window runs over all panel rows) → 1,271 usable → the 378th usable row is **2012-10-02** → first monthly refit **2012-11-01** → **875** rows, identical day sets in all four files. **Correction:** `JOINT_RESULTS_2010_2016.md` §3 gave "the 504th eligible session is 2012-10-19". The mechanism was right but the date was not: the binding row is the 378th *feature-complete* row, 2012-10-02 |
| 12 | M-R2 STOP despite roll limitations | **Pass** | Brier gains (block bootstrap) stay ≤ 0 on every subset. All days: H1 −0.0010, H2 −0.0021, H3 −0.0044. Without the 60 buffer-forced days (n 843): H1 −0.0012, H2 −0.0020, H3 −0.0047. Excluding everything within 14 days of an expiry (n 609): H1 +0.00001 [−0.0021, +0.0022], H2 −0.0018, H3 −0.0066. No roll treatment produces a positive primary result |

## Reconstruction detail

**Sessions.** The independent grid reproduces the panel's 1,591 sessions and front contracts exactly.

**My own bug, found and fixed during the audit.** The first audit version chose the front from regular-hours bars
only. On expiry Fridays that picks the next contract, because the expiring one has no regular-hours bars, which added
the 27 expiry Fridays and shifted the rolling features. The definition chooses the front from all of the day's bars.

**NaN differences.** 11 T1 returns and 37 `gap`/`vol_exp` values are NaN in the frozen panel but defined in the audit
code. They fall in weeks after an early-close session, where the frozen engine marks `prev_ok = False`. All are
ineligible, so this is conservative and changes no scored row.

## Interpretation (unchanged results, clarified)

**What MMF shows.**
* The 10:00 opening information improves forecasts of the **size** of the rest of the session, out of sample and on
  data that played no part in development.
* The improvement is robust to inference choices and trimming. It is moderate against H23 and HAR (8–13%), and
  largest on unusual days.
* It is weak in 2013 (including 2012-Q4) and passes the year rule with no margin.

**What it does not show.** Anything about direction, profit or economic value. Phase 2 addresses that question.
