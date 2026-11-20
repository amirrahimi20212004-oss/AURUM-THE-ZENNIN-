# EID6-E1 Clarification v2 (proposed revisions; not incorporated; prereg unfrozen)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Supersedes (when approved) | `EID6_E1_CLARIFICATION.md` (`721e96f`, kept unchanged) |
| Status | **Proposed.** It amends nothing until the owner approves. `EID6_E1_PREREGISTRATION.md` is unchanged and unfrozen |
| Evidence status | All dataset fields remain **unverified** (`EID6_E1_PHASE3_MEASUREMENT_REPORT.md` §1) |

## Proposed amendments (v2)

| # | Amendment | Replaces | Reason |
|---|---|---|---|
| V2-1 | **Availability = 23:59:59 ET on the announcement date** (not 17:00 ET). Validity condition: every component's announcement date ≤ d − 1, asserted per day. A day failing it is excluded and counted | Clarification §3 (17:00 ET placeholder) | A date field proves only the date. The end of the date is the defensible bound |
| V2-2 | **CMB rule.** Flag cash-management bills. Exclude day d if any security settling on d was announced on d. Sensitivity: exclude all CMB-settlement days | New | Short-notice issuance can violate the availability assumption |
| V2-3 | **Proceeds basis.** Use G_d and M_d on a cash-proceeds basis (face × price / 100 + accrued) when the fields exist; otherwise face, labelled PROXY | Clarification §2.2–§2.3 (face only) | Cash, not face, moves reserves |
| V2-4 | **SOMA / FIMA treatment.** Exclude SOMA amounts from G_d and M_d. FIMA cannot be separated by CUSIP: it is treated as private, with the bias disclosed. A correction with NY Fed SOMA holdings by CUSIP is optional and needs a source approval | Clarification §2.3 | Reserve-effect logic (report §2) |
| V2-5 | **QE robustness.** Exclude maturity-driven variation during QE purchase windows (frozen dates from S4). Report a SOMA-runoff indicator (2017-10 … 2019-09) as a secondary covariate | Clarification §2.4 (A-2) | The M_d upward bias in QE periods |
| V2-6 | **Tax-date control.** Corporate tax dates (15 Mar / Jun / Sep / Dec, business-day adjusted) and individual estimated-tax dates as indicators in the primary model | New | Tax receipts drain the TGA on the same days as mid-month coupon settlement |
| V2-7 | **Channel separation.**<br>• H6a: announcement-day response (end of the announcement date → the next session 09:30–11:30) to the size relative to its trailing norm.<br>• H6b: the primary d-morning response to z_d, controlling for H6a.<br>• H6c: interaction (secondary). Distinguishing predictions as in report §4 | Clarification §4 / amendment A-1 | Separates information from flow |
| V2-8 | **Interpretation limit.** Any result is stated as "debt-settlement cash need", not "liquidity pressure" | New | NS_d excludes other TGA flows |

**Unchanged:**
* the primary outcome (09:30–11:30 ET NQ log return);
* the sample exclusions (month-end, quarter-end, FOMC, roll windows, data quality);
* the permutation inference;
* the EXPLORATORY label;
* the three freeze conditions.
