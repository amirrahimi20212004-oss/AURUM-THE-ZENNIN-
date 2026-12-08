# EID6-E1 Preregistration: Intraday Settlement-Flow Pressure in NQ (COMPLETE DRAFT, NOT EXECUTED)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner decision AR-9: "APPROVED FOR PREREGISTRATION ONLY … Do not execute the experiment until the dataset and access authorization have been separately confirmed." |
| Status | **Specification complete. Not frozen. Not executed.** No data accessed |
| Freeze conditions | Freeze only after all three: (1) source approval S1 (`research/gmi_review/AR8_SOURCE_ACCESS_SHEETS.md`) and verification of the auction-data field names; (2) owner confirmation of the NQ dataset and period (§3); (3) execution authorisation |
| Label | **EXPLORATORY.** The NQ outcome periods have been explored by other studies. No confirmation claim is possible from this run |
| Registry | On freeze, a new row in family **FLOW-SETTLE** (new family), with the programme count K recorded (GR-19) |

## 1. Hypothesis and mechanism

**H6 (EID-01), restated as a falsifiable primary.** On US Treasury settlement days, a larger **net cash settlement**
(new issuance settling minus securities maturing that day) is associated with a lower NQ return over **09:30–11:30
ET** on that day.

**Mechanism.**
1. Treasury purchases settle on Fedwire Securities, and settlement is bunched near the open (Liberty Street Economics,
   2024).
2. Buyers (dealers, money funds) must source cash and reserves on that morning.
3. Larger net settlements raise intraday liquidity demand, which could induce morning risk reduction in other markets.

**Literature position (WS-C):**
* Treasury prices fall before auctions and recover afterwards (Lou, Yan & Zhang, RFS 2013): established, in the
  Treasury market.
* Month-end cash needs move equity and debt returns ("dash for cash", Etula et al., RFS 2020): established.
* **An intraday equity-index effect of Treasury settlement size was not found** in documented searching
  (Underexplored, not "untested").

## 2. Separation of the four phenomena (owner requirement)

| Phenomenon | Definition here | How it is separated |
|---|---|---|
| **Month-end and calendar rebalancing** (H-REB-1; dash for cash) | Drift-signed 60/40 rebalancing at month-end; unconditional turn-of-month liquidity | **Excluded from the primary sample**: the last 2 and first 2 trading days of each month, and quarter-ends. Secondary: the full sample with day-of-month fixed effects |
| **Settlement-related liquidity pressure** | Net settlement cash, standardised (§4.2) | The **dose** variable. Identification comes from **size variation**, not date presence |
| **Treasury settlement dates** | The calendar fact that a settlement occurs | Bills settle on fixed weekdays (Tuesday / Thursday in most of 2010–2021), so date presence is collinear with weekday. **Day-of-week fixed effects**. The date-only contrast is secondary and descriptive |
| **Actual intraday behaviour** | NQ front-month 1-minute bars | Outcomes measured mechanically in fixed windows (§4.3) |

### 2.1 How the rejected H-REB-1 methodology is avoided

H-REB-1 was **NO-GO (not run)** (`research/rebalancing/REBALANCING_FEASIBILITY_2026-11.md` §6, §10; registry row
H-REB-1) because:
1. it was not independent of its publication;
2. it had one observation per month (n = 141, MDE ≈ 25 bp);
3. its regressor was built from past returns, so it was confounded with short-term reversal and biased by a
   persistent predictor.

| H-REB-1 problem | EID6-E1 design |
|---|---|
| Past-return-based predictor (reversal confound; Stambaugh bias) | The dose is a **predetermined supply quantity** announced in advance. No return enters the regressor |
| One observation per month | **About 100 bill-settlement days per year** plus coupon settlements: about 1,000+ primary days 2010–2021 |
| Month-end overlap | Month-end and quarter-end excluded from the primary; tested as secondary |
| In-sample replication of a published effect | No published intraday equity effect was found. Still EXPLORATORY because the NQ periods are explored |
| Plain OLS t-statistics | Inference by **within-weekday date permutation** and week-block bootstrap |

The H-REB-1 drift signal is **not** used as a regressor. It is reported as a secondary covariate on month-end days
only, so that overlap with H-REB-1 is visible.

## 3. Data, period, permissions and availability timestamps

| Item | Specification | Permission status |
|---|---|---|
| NQ outcomes, 2010–2016 | CME NQ 1-min, `/home/user/aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst` (held). Calendar-front via `research/joint/jdata.py`; RTH grid via `research/two_model/src/engine.py` | Held; **not protected**; "partly used". **Needs owner confirmation for this study** |
| NQ outcomes, 2017–2021 | `/home/user/aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst` (held DEV) | Held; **DEV exhausted** (exploratory only). **Needs owner confirmation** |
| Period | 2010-06-07 … 2021-12-31, excluding the 2017-01 … 2017-04-01 file gap. **No 2022+ data** (guard `research/mbil/sui1/guards.py`) | — |
| Treasury auctions | Fiscal Data `auctions_query` (S1): announcement date, auction date, issue date, maturity date, security type, offering amount, total accepted | **Source approval S1 pending**; field names to verify |
| Maturing amounts | From the same auction records (securities whose maturity date = the settlement date, by original accepted amount) | As S1 |
| Exclusion calendars | FOMC days (`research/market_intelligence/mr2/calendar_2010_2016.json` for 2010–16; 2017–21 from S4 or `mr1` cache); early closes and holidays from the frozen session rules | Held / S4 |

**Availability timestamps (point-in-time rules):**
* **Dose.** The offering amount is available from the announcement date (take 17:00 ET that day). The accepted
  amount is available at 17:00 ET on the auction day. **Primary dose uses the announced offering amount**, available
  ≥ 1 business day before settlement. Maturing amounts are known from original issuance. If announcement dates are
  missing, the auction date at 17:00 ET is used and the substitution is reported.
* **Outcomes.** Bar end + 1 s. Windows end ≤ 16:00 ET.

## 4. Definitions (frozen at freeze; listed here in full)

### 4.1 Sample

**Primary sample:** trading days d that are a Treasury settlement date (any marketable security) and are **not**:
* among the last 2 / first 2 trading days of a month;
* a quarter-end;
* an FOMC statement day;
* an early close or holiday-adjacent day;
* a roll window (MMF rule `research/forecasting/mmf_data.py` `roll_window`);
* a day with more than 15 flat-filled minutes in 09:30–16:00.

### 4.2 Dose

* NS_d = Σ offering amounts settling on d − Σ amounts maturing on d (USD).
* **Standardised dose** z_d = (NS_d − median_{1y}) / IQR_{1y}. Median and IQR are taken over settlement days in the
  trailing 252 trading days **strictly before d**, so the value is as-of and absorbs the issuance trend.

### 4.3 Outcomes

| Role | Outcome |
|---|---|
| **Primary** | R_d = ln(P_11:30 / P_09:30): close of the 11:29 bar / open of the 09:30 bar |
| Secondary | RV_d over 09:30–11:30 (1-min); R_d over 11:30–16:00 (reversal); daily return |

### 4.4 Model

* **Primary:** R_d = α + β·z_d + day-of-week FE + year FE + ε.
* **Test:** one-sided, H1: β < 0.
* **Inference:** p-value by **within-weekday permutation** of z across days within the same year (10,000 permutations,
  seed 20261120). The interval is from a week-block bootstrap (B = 10,000).
* **Robustness (secondary):** bills only; coupons only; gross issuance dose; full sample with month-end and day-of-month
  fixed effects; H-REB-1 signal on month-end days (descriptive).

### 4.5 Decision rule (EXPLORATORY verdicts)

| Verdict | Condition |
|---|---|
| SUPPORTED_EXPLORATORY | β < 0, permutation p < 0.05, and the same sign in both sub-periods (2010–16; 2017–21) |
| NEGATIVE | β ≥ 0 or p ≥ 0.05 |
| INCONCLUSIVE | Fewer than 500 primary days |

**No economic claim either way.** Any positive result needs forward-independent confirmation (GR-31 draft).

## 5. Power (arithmetic; no outcomes)

* Assume NQ 2-hour window return SD ≈ 50–70 bp and about 1,000 primary days.
* Then SE(β) ≈ 1.6–2.2 bp per 1-unit z, and the one-sided 80%-power MDE is ≈ 4–6 bp.

## 6. Anti-tuning

* The window, exclusions, dose definition, standardisation, fixed effects, test and seed are listed above. They are
  frozen before any outcome is read.
* One run. No alternative windows or doses are promoted.
* Field-name verification (S1) may change **only** variable mappings, never definitions. Any definition change before
  freeze is listed in the freeze record.

## 7. Outputs (on execution, after authorisation)

* Write-once results JSON and a report.
* A registry row (family FLOW-SETTLE).
* A memory FindingRecord through the ACI seed builder at the next pinned commit.
