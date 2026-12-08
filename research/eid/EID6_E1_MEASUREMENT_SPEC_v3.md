# EID6-E1 Measurement Specification v3: Coverage Framework and Verdict Terminology

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner Phase 8 directions A11 (common vocabulary), A12 (correct the negative-verdict wording) and A14 (adopt the four-class measurement framework **provisionally, subject to source verification**); Phase 8 §E (specification only) |
| Basis | Phase 7 K-8 and K-10 (`5d8d021`) |
| Unchanged | `EID6_E1_PREREGISTRATION.md` (unfrozen), `EID6_E1_CLARIFICATION.md` (`721e96f`), `EID6_E1_CLARIFICATION_v2.md` and `EID6_E1_PHASE3_MEASUREMENT_REPORT.md` (`2591ed0`), and `EID6_E1_MEASUREMENT_AUDIT.md`. **None is edited** |
| Not authorised | Any Treasury or other source access. **S1 VERIFY and S1 DOWNLOAD remain separate future permissions.** No data download, no execution, no freeze |

## 1. What is in force, what is proposed and what is adopted

| Item | Status |
|---|---|
| Quantity definitions G_d, M_d, NS_d and z_d | As in Clarification §2.2–§2.4 and prereg §4.2 (unchanged) |
| Clarification v2 amendments V2-1 … V2-8 (availability at 23:59:59 ET, CMB rule, proceeds basis, SOMA / FIMA, QE robustness, tax dates, channel separation, interpretation limit) | **Still proposed** (decision F-1 open). Referenced below only where they would apply |
| Coverage requirement and four observation classes (§3–§5) | **Adopted provisionally (A14).** They become final only after S1 VERIFY confirms field names and historical coverage (§7) |
| Verdict terminology (§6) | **Adopted (A11, A12).** It enters the preregistration in its next version; the current prereg file is not edited |

## 2. Required coverage

| Requirement | Value |
|---|---|
| Analysis sample | Settlement days 2010-06-07 … 2021-12-31, excluding the 2017-01 … 2017-04-01 file gap (prereg l.66) |
| Burn-in | z_d uses settlement days in the trailing 252 trading days strictly before d. NS is therefore needed from about **2009-06** |
| M_d inputs | Every original and reopening auction of every CUSIP maturing about 2009-06 … 2021-12-31, **whatever its auction date** |
| G_d inputs | Every auction settling about 2009-06 … 2021-12-31 |
| Proposed S1 request range (for the future DOWNLOAD permission) | Auction dates from the dataset start through 2021-12-31, filtered to securities maturing or settling 2009-06 … 2021-12-31. **Nothing dated 2022 or later.** A security maturing on or before 2021-12-31 cannot be reopened after it matures, so no protected-period information enters |

Issue years needed by security class (approximate; **[unverified]** against issuance history):

| Class | Issue years | Principal repaid at maturity |
|---|---|---|
| Bills (4–52 week, CMBs) | 2008-06 … 2021 | Face |
| 2-, 3-, 5-, 7-year notes | 2002 … 2019, by tenor | Face |
| 10-year notes | 1999 … 2011 | Face |
| 30-year bonds | 1979 … 1991 | Face |
| Callable bonds (issued up to 1984) | 1970s … 1984 | Face, **but the call date, not the maturity date, if called** |
| TIPS | 1999 … 2016 | **Face × index ratio** (not in auction data) |
| FRNs | 2014 … 2019 | Face |

For nominal securities the principal repaid is face, so a face-based M_d is exact for them. It is not a proxy. (The
V2-3 proceeds basis, if adopted, changes G_d, not the M_d principal of nominals.)

## 3. CUSIP-level classification (for M_d)

Each CUSIP maturing on d is classified first:

| CUSIP class | Condition |
|---|---|
| C-COMPLETE | The original auction and every reopening are present, each with `total_accepted` and `soma_accepted`. Nominal, non-callable security, not affected by the 2000–2002 buybacks |
| C-PARTIAL | The original auction is present, but a reopening is missing (detected, for example, from a gap in the reopening sequence or an outstanding-amount mismatch), or `soma_accepted` is missing for one contributing auction |
| C-PROXY | All auctions are present, but a known-bias approximation applies: Fed secondary-market holdings at maturity (QE 2010–14 and 2020–21; reserve-management bills 2019–20) not removed; FIMA holdings treated as private; TIPS principal at face; a CUSIP affected by the 2000–2002 buybacks measured at its original awards |
| C-UNUSABLE | The original auction is absent; a callable bond whose call may have been exercised; or a required field is absent on the original auction |

## 4. Day-level classification

**Day class for M_d** = the worst class among the CUSIPs maturing on d (UNUSABLE < PARTIAL < PROXY < COMPLETE).

**Expected-maturity check.** A missing original auction can make a CUSIP invisible, so a day could look COMPLETE
with M_d understated.
* For every date on which the issuance calendar of that era implies a regular maturity (for example the 15th of
  February, May, August and November for bonds, and the month-end and mid-month dates for notes), the presence of at
  least one maturing CUSIP is asserted.
* A failed assertion makes the day **UNUSABLE**.
* The calendar used for this check is fixed before any outcome is read. Its source needs confirmation at S1 VERIFY.

**Day class for G_d.** A day fails (UNUSABLE) if any security settling on d lacks the announcement date needed for the
availability assertion. That assertion is: the announcement on or before d − 1 (V2-1, if adopted), else Clarification §3.

**Day class for z_d.**
* z_d is computed only from trailing settlement days whose class is COMPLETE or PROXY.
* If fewer than 60 such days are in the 252-day window, z_d is **UNUSABLE** (a proposed minimum, open item O-4).

**Final day class** = the worst of the M_d, G_d and z_d classes.

## 5. Use of each class

| Day class | Use |
|---|---|
| **COMPLETE** | Primary analysis |
| **PROXY** | Primary analysis, labelled PROXY, with the bias direction disclosed (M_d overstated, so NS_d understated). **Robustness:** COMPLETE days only |
| **PARTIAL** | Excluded from the primary analysis. M_d is a lower bound. Sensitivity analysis only |
| **UNUSABLE** | Excluded. Never imputed |

**Counting (GR-35).**
* Every class is counted by year and by security class, and reported.
* Excluded days stay in the denominators to which they belong.
* The prereg's INCONCLUSIVE rule ("fewer than 500 primary days") is applied after classification. The primary days
  are COMPLETE plus PROXY.
* **Expected dominance of PROXY.** QE covers 2010–14 and 2020–21, so most sample days are expected to be PROXY. The
  COMPLETE-only robustness analysis may therefore fall below 500 days; it is reported regardless.

**Why exclusion, not filling.**
* Missing older records understate M_d, so NS_d is overstated.
* The error concentrates on coupon maturity dates, which coincide with mid-month coupon settlements and corporate tax
  dates.
* It is therefore structured, not random, and could confound the dose with the tax-date control.

## 6. Verdict terminology (adopted: A11, A12)

**Replacement for prereg §4.5** (to be entered in the next prereg version; the current file is not edited):

| Verdict | Condition |
|---|---|
| **EXPLORATORY_SIGNAL** | β < 0, unadjusted one-sided permutation p < 0.05 (a screening threshold, **not a significance claim**), and the same sign in both sub-periods (2010–16; 2017–21) |
| **NO_EXPLORATORY_SIGNAL** | The screening condition fails. Reported with the CI for β. **Not evidence of no effect** |
| **INCONCLUSIVE** | Fewer than 500 primary days (§5) |

* **Corrected wording (A12).** The prereg's "NEGATIVE: β ≥ 0 or p ≥ 0.05" is withdrawn. A non-significant or
  wrong-signed exploratory result is NO_EXPLORATORY_SIGNAL, never "negative".
* **Unchanged:** "No economic claim either way. Any positive result needs forward-independent confirmation."
* Exploratory outputs never use "significant", "supported", "confirmed" or "edge". A later confirmation would be a
  separate study with its own ID and a GR-33 allocation.

## 7. Open items (resolved only at S1 VERIFY or later; no access authorised here)

| ID | Item |
|---|---|
| O-1 | Field names and their historical availability (especially `announcemt_date` and `soma_accepted` before 2000) |
| O-2 | Dataset start date and whether 1979–1991 bond auctions are present |
| O-3 | How calls, buybacks and TIPS index ratios are represented, if at all |
| O-4 | The minimum trailing-window count for z_d (proposed: 60 settlement days) |
| O-5 | The source of the expected-maturity calendar (§4) |
| O-6 | Decision F-1 on the v2 amendments V2-1 … V2-8 |
