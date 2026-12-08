# PSP/SMT Stage 0 Report (2026-11-16)

**Authority.** Owner message "AURUM — PSP/SMT STAGE 0 AUTHORIZATION".

**What was not done.** $0 spent. No paid data, no protected data, no forward or signal-conditioned return, no
backtest, no profitability figure.

**Status.** The frozen Stage 1 spec (`XI_STAGE1_SPEC.md`, `FREEZE_RECORD_XI.json`) awaits approval.

## Requirement status

| # | Requirement | Status | Evidence |
|---|---|---|---|
| 1 | Reassess power (clustering, serial / day dependence, effective n) | **PASS** | After all exclusions: **239 primary events on 208 event-days** (1 event: 178 days; 2: 29; 3: 1); 5.9% of next events within 1 h, 8.4% within 2 h; no overlapping outcome windows. Design effect ≤ 1.07 under ICC 0.2 and ρ 0.2. Unconditional contemporaneous residual s.d. 14.3 bp (excess kurtosis 7.3, so bootstrap inference). **MDE 2.30–2.37 bp** against the 3 bp base-cost break-even; **power 0.93–0.95** at break-even. Not underpowered by the pre-declared rule |
| 2 | Strictly point-in-time beta | **PASS** | Trailing 20 RTH sessions, hours closing ≤ the close of the hour before the decision hour, ≥ 60 pairs (C2). Available for 7,978 hours. β(NQ on ES) median 1.21 [p5 0.97, p95 1.55]; β(ES on NQ) median 0.66 [0.42, 0.86] |
| 3 | One primary; all else secondary and multiplicity-controlled | **PASS** | H-XI-1: combined aligned, consecutive valid hours, same strong index, 1-h beta-hedged R_rel. Secondaries Holm m = 5; controls descriptive |
| 4 | Audit continuous construction, adjustment, rolls, missing bars, sessions, DST | **PASS** | **No back-adjustment.** Outside roll windows LSE NQ equals CME NQ.c.0 (unadjusted) to within about 1 pt of bar noise; 38.7% of minutes are identical. **LSE rolls early**: at the 18:00 ET session open on the Monday–Wednesday of expiry week, a few days before CME c.0, with a calendar-spread jump (+7 to +30 pts in 2017–19, −2 to −23 pts in 2020–21). One intraday case (2021Q4, −2 pts). Minute sync 99.6% (NQ) / 99.5% (ES). Invalid RTH hours 0.49% (all hours 4.8%: thin overnight). 1,168 of 1,226 trading days have 23 hours; shorter days are holidays. DST weeks keep 23-hour days with no duplicated or split hours (2017 spring is before the data start) |
| 5 | NQ and ES comparable, without artificial divergence from rolls or adjustments | **PASS, with mitigation and a limitation** | No vendor adjustment, so candle colours, highs/lows and breaks are raw prices. Roll jumps at the session open cannot enter any signal or return: no comparison or return crosses the 18:00 trading-day boundary. **The ES roll minute could not be verified** (no unadjusted ES reference; its session-open gaps mask a jump; an intraday z-scan is dominated by news such as FOMC and NFP). **Mitigation:** every expiry-week trading day (prior Friday evening → expiry Friday) plus the NQ step days is excluded for both instruments (179 days). **Residual risk:** an ES roll *intraday and outside* the expiry week. Removable only with paid CME ES (about $6, not requested) |
| 6 | Verify volume, rows and free-plan eligibility before download | **PASS** | Before download: `/estimate` 1,653,474 rows / about 58 MB; `/usage` plan free, futures included, 2.5 M rows per export, 12.5 M per day (0 used), about 12.5 GiB per week. Downloaded once: 1,653,441 rows, 24.7 MB parquet; SHA-256 `6ae690fa…` = the vendor checksum. NQ was not re-downloaded (held file `08e76d51…`) |
| — | Download only free data | **PASS** | One free export (ES). No paid call |
| — | Synchronisation and coverage | **PASS** | As in row 4. Both files cover 2017-04-02 22:00 → 2021-12-31 21:59 UTC |
| — | Missing-bar and invalid-hour rates | **PASS** | As in row 4 |
| — | NQ/ES correlation (contemporaneous hourly) | **PASS** | RTH 0.907 (0.900 after exclusions); by year 2017 0.80, 2018 0.93, 2019 0.94, 2020 0.92, 2021 0.87; all hours 0.91. PSP rate 13.6–13.9% matches the bivariate-normal arccos(ρ)/π ≈ 13.6% |
| — | PSP and SMT counts and overlap | **PASS** | RTH, after exclusions: valid hours 7,482; **PSP 1,020**; **SMT 2,013**; combined 324 → **aligned 283** / misaligned 41; primary usable **239** (by year 48 / 33 / 31 / 62 / 65; ES strong 43.5%; by PSP hour 09 h most). Before exclusions: PSP and SMT in the same hour 477; 36.8% of PSPs followed by an SMT; all-session PSP 3,024, combined aligned 817 |
| — | Doji, equality and outside-bar frequencies | **PASS** | Doji (either index) 2.65% of valid RTH hours; equal previous low 2.76%, equal previous high 3.68%; two-sided agreeing SMT 308; ambiguous (two sides disagree) 39 excluded |
| — | Effective counts and revised power without outcomes | **PASS** | Row 1 |
| — | Synthetic tests for event logic | **PASS** | 9 tests (`xi_tests.log`): transcript example; doji; equality = protected; both/neither break; ambiguous outside bar; agreeing two-sided SMT; invalid hours; non-consecutive hours; roll exclusion; misaligned; trading-day boundary |
| — | Freeze corrected spec and record hashes | **PASS** | `XI_STAGE1_SPEC.md`; `FREEZE_RECORD_XI.json` (13 files plus 3 data-file hashes) |

## Changes made during Stage 0 (all before any outcome; disclosed)

* **C6 (definitional, found by a synthetic test before any data).** A two-sided divergence naming the *same* strong
  index is an SMT; only disagreeing two-sided hours are ambiguous.
* **The beta window aligned to the C2 wording** (hours ≤ t). The first draft also dropped hour t; corrected before the
  run.
* **The expiry-week exclusion** (data validity) added after the structural roll audit showed that ES roll timing is
  unverifiable. Event logic is unchanged.

## Limitations carried into Stage 1

* The ES roll minute is unverified (mitigated).
* LSE minute closes are reference prices.
* Heavy-tailed residuals (bootstrap).
* 2017's lower correlation.
* NQ alone was explored extensively on these years; the cross-index structure was not.
* The 1-hour relative cost hurdle (about 3 bp against a 14.3 bp residual s.d.) implies a break-even IC of about 0.2,
  which makes an *economic* result unlikely a priori. The test is powered to show that decisively either way.

## Decision checkpoint

**Stage 0: complete. Every requirement is PASS; requirement 5 passes with a mitigation and a residual limitation.**

**Stopping for owner approval before Stage 1** (the single frozen run of H-XI-1).
