# AREE S03 — Run Approval Received; Run NOT Executed (Blocker)

**Date:** 2026-10-23. **Owner decision:** Decision 4 approves exactly one
execution of frozen S03, on conditions.

**Result: one condition fails, so S03 was not run.** No S03 outcome has
been computed. The approval is unspent.

## 1. Condition checks

| condition | result | evidence |
|---|---|---|
| Exact preregistration hash | **PASS** | `14-s03-preregistration.md` sha256 `95484c13…ec6a9e` = `s03_month_end.PREREG_SHA` |
| Exact runner code | **PASS** | `s03_month_end`, `s03_core` and `s03_provenance`, the `aree_data` fetch module (unchanged since freeze `1ca890d`), the S02 modules `s02_core`, `s02_month_end` and `s02_data` (unchanged since `2ae6284`), and `lse` (unchanged since `9742537`). Working tree clean |
| Data manifest | **PASS** | ES.F 1m 2,303,319 rows and NQ.F 1m 2,279,661 rows, equal to the frozen `s03_provenance.json`. A 52-file sha256 manifest of every S03 input is recorded in `s03_input_manifest.json` |
| No change to thresholds or hypotheses | **PASS** | nothing edited |
| **Family guard does not newly prohibit the requested data** | **FAIL** | see §2 |
| No protected reserve accessed | **FAIL (by the same read)** | the GLD daily load overlaps the gold reserve cell C06 (2009–2015) in guard2's classification |
| No change to PEI-Q1 or C3 evidence | PASS | none touched |

## 2. The blocker

**What happens.** `s03_month_end.load()` calls the S02 loader
`s02_month_end.load()`. That loader builds total-return indices for
**SPY, TLT, QQQ and GLD**, all daily, 2008–2022.

**What S03 actually uses.** S03 reads only SPY and TLT
(`tr["SPY"]`, `tr["TLT"]` everywhere).

**What guard2 says about each series:**

| series | guard2 (ADR-0067) |
|---|---|
| ES.F, NQ.F 1m 2016–2022; SPY, QQQ 1m 2008–2022; SPY, TLT, QQQ daily | allowed, EXPLORATORY |
| **GLD daily 2008–2022** | **DENIED:** C06 RESERVED (gold 2009–2015, R02) and C11 PROTECTED (a daily bar contains the 15:30–16:30 London fix window) |

GLD daily is not new information: it was read before (X03 census, X10
S02 provenance). But the condition is about the guard, and the guard
refuses it. Running anyway would mean either:
- relaxing guard2, which is forbidden; or
- editing the frozen runner, which fails the exact-code condition.

Neither was done.

## 3. Remedies (owner decision)

| option | what changes | effect on S03 |
|---|---|---|
| **R1 (recommended): runner v1.1** | apply `s03_runner_v1_1_PROPOSED.patch`. S03 loads only the SPY and TLT daily series it uses, through the same S02 data functions | **none.** `test_analysis_uses_only_spy_and_tlt_daily_series` proves every S03 result is identical with only SPY/TLT. The patched loader returns an identical calendar and identical SPY/TLT series (checked). Thresholds, hypotheses and the prereg are untouched. The runner's code hash changes and is recorded at application |
| R2 | an owner-recorded one-time exception for the unused GLD daily load | none, but it creates a guard exception. Not recommended |
| R3 | abandon S03 | — |

Under R1, the run would require (again):
- the preregistration hash;
- the v1.1 runner diff exactly as proposed;
- the data manifest;
- guard2 allowing every remaining read.

## 4. Disclosed during the checks

- **AREE read data guard2 refuses (RE-34).** To verify R1's loader I
  called the frozen `s02_month_end.load()`. That loaded the cached GLD
  and QQQ daily series into memory. Nothing was computed from them, and
  they were already SEEN (X03, X10). The verification should have read
  only SPY and TLT.
- **The S02 provenance sample was missing from the exposure ledger
  (RE-33).** S02's provenance (09) read GLD and TLT 1m RTH bars for
  June 2008, 2015 and 2022 to check the daily-open convention. June 2015
  is a gold-class intraday read inside the R02 period. It was a
  data-property check only, but the exposure ledger (X10) omitted it.
  Now corrected.
