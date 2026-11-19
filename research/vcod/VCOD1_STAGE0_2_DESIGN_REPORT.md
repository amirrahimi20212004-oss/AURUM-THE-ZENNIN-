# VCOD-1 (Volatility-Conditioned Overnight Drift): Stage 0–2 Design and Audit Report

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Authority | Owner message "AURUM — VOLATILITY-CONDITIONED OVERNIGHT DRIFT (VCOD-1). Authorization: Stage 0–2 design and audit only" |
| Spend | **£0**. No purchase, download, metadata quote, external service or network call |
| Read-only | No strategy implemented; no backtest. No holdout, VAL or 2022–2023 LSE price opened or evaluated (2022+ files were neither opened nor hashed here; hashes are copied from the 2026-11-19 dossier inventory). No MMF, AP-H23 or frozen file changed |
| New statistics | None computed on market data. Only existing stored results are quoted, plus power and cost arithmetic on them (§1.4, §5.9) |
| Status | **HOLD.** Stop here and wait for explicit authorisation |

**Evidence labels**:

| Label | Meaning |
|---|---|
| [V] | Verified here (path) |
| [R] | Reported by a committed document |
| [I] | Inferred by this audit |
| [U] | Unknown: no evidence in the repository |
| DEV-EXPLORED | A result already viewed on 2017–2021, which can generate hypotheses but never validate them |

---

## Verdicts at a glance

| Item | Verdict | One-line reason |
|---|---|---|
| **1. Economic feasibility (Stage 0)** | **CANNOT BE DETERMINED: inputs missing.** Structural risks are already visible | The repository has no verified fee, payout or overnight-holding rule for any firm. The DEV-EXPLORED worst night (−348.7 pts) and drawdown (−934.8 pts) per NQ imply that a generic $2,000 max-loss account can hold at most about one MNQ |
| **2. MMF suitability (Stage 1)** | **NOT SUITABLE as specified** | MMF's validated forecasts (T2/T3) cover **10:00–16:00 of the next session**: they are made at 10:00, after a 09:30 exit, for the wrong interval. The only forecast available at 16:00 (T1) is **close-to-close variance**, and MMF's feature models **failed** on it (−22.5%). No Aurum model forecasts overnight volatility or downside risk |
| **3. Holdout integrity (Stage 2)** | **CME 2024–2026 is NOT HELD. The period is UNCERTAIN, not demonstrably clean** | No CME bar after 2021-12-31 exists in Aurum. The same calendar period sits on disk on the LSE tape, was loaded by at least four scripts and had structural statistics computed. There are no access logs, and NQ's 2024–2026 direction is public knowledge |
| **4. Overall** | **HOLD** for an H1-only redesign, pending the inputs in §4. **NO-GO for H2/H3** with MMF as the sizing input | See §7 |

---

## 1. Stage 0: Economic feasibility

### 1.1 What the repository holds about prop-firm economics [V]

| Input | Status | Source |
|---|---|---|
| Evaluation fee | **Missing.** Never verified; "Fees are not assumed" | `two_model/PROP_FIRM_LIFECYCLE_RESULTS.md` §1 |
| Reset fee / policy | **Missing** | — |
| Recurring (monthly) fee | **Missing**. P1 used a 60-day horizon ("~3 monthly fees") as a template only | P1 §2 |
| Activation fee | **Missing** | — |
| Profit target / max loss / daily limit | Generic templates only: T1–T3 50K, $3,000 target / $2,000 max loss / optional $1,000 daily limit; P2 G50 / G100 / G150. **Unverified** | P1 §2; `ORIGINAL_INTERVIEW_RECONSTRUCTION_AUDIT.md` §6.6 |
| Payout rules / split | Template only: every 5 winning days ≥ $150, 50% of profit above start, $5,000 cap, **90% split**. **Unverified** | P1 §2 |
| **Overnight / weekend holding permitted?** | **Unverified.** "Most futures prop firms require a flat book by the daily cutoff". Reported exceptions, from blogs: Phidias Premium, Alpha Futures live, FTMO 2-Step "Swing" (CFD US100) | `two_model/news/NEWS_MACRO_RESEARCH_DESIGN.md` §6 l.97–104 |
| QT INSTANT | **No mention anywhere** | Dossier §8.1 |
| CFD swap / spread (FTMO route) | Swap "≈ policy rate ÷ 365 (≈ 1–1.5 bps per night)" (estimate, unverified); CFD spread **missing** | News design §6 |
| Commissions | Assumed all-in: NQ $4.50 RT (stress $6.00); MNQ $1.50 RT. Exchange / NFA fee breakdown **missing** | `two_model/src/engine.py` l.30–46; `academic/pilot/repro.py` l.28 |

### 1.2 Required inputs (request to the owner)

For **each candidate firm and product**: please provide official pages, dated, or PDFs.

1. Account size, profit target, maximum loss and its type (static / end-of-day trailing / intraday trailing).
2. Daily loss limit, and **which day an overnight gap at the open is charged to**.
3. **Whether positions may be held** overnight, over weekends and through scheduled news. Any flatten-by time.
4. Instrument: CME NQ/MNQ futures or a CFD (US100). For a CFD: the swap formula, typical spread at 16:00 and at 09:30 ET, and the contract size.
5. Evaluation fee, reset fee and reset policy, monthly recurring fee, activation fee.
6. Minimum trading days, consistency rule and inactivity rule.
7. Payout schedule: first-payout eligibility, frequency, minimum, cap, split, and any buffer.
8. Maximum contracts and any scaling plan.
9. Commission per contract on the firm's platform.

Also needed from the owner: **which firm(s)**, and whether the CFD route (FTMO) is in scope at all.

### 1.3 Fee-breakeven requirement (formulas; not filled in, because the inputs are missing)

**Per attempt:**
* Total expected fee: F = E_fee + A + M · E[months] + R · E[resets].
* Expected cash to the trader: C = Σ over payouts of (s · payout amount), integrated over the lifecycle (the P1 engine,
  `two_model/src/prop.py`, computes C from a trade stream and a rule set).
* **Break-even condition:** C(μ) ≥ F, where μ is the net expectancy per night. The minimum required expectancy is μ*,
  the solution of C(μ*) = F.

**Fee-independent pass probability** (a Brownian approximation for ranking only, [I]):
* Let θ = 2μ/σ², with σ the per-night standard deviation of P&L.
* P(reach +G before −L) = (e^{θL} − 1) / (e^{θL} − e^{−θG}).
* With zero edge this is L/(G+L). For the $3,000 / $2,000 template that is **0.40**.

**Minimum viable return per unit of risk:** μ*/σ per night. This needs F, G, L, the payout rules and the night count.
**It is not computed, because F is unknown.**

### 1.4 What can be computed from existing information

**Transaction-cost burden per overnight round trip** [V cost model; I arithmetic].

* The cost model applies one market fill at entry and one at exit, each 1 tick adverse, plus commission.
* The only overnight gross figure on record is the AP-H15a long-night trade on CME DEV 2017-04 → 2021-12:
  **+8.11 pts per night (n = 956)**. It is **DEV-EXPLORED** [V `academic/pilot/pilot_results.json`
  `H15a.trades_long_night`].

| Contract | Cost assumption | Cost (pts) | Cost ($) | Share of the DEV-EXPLORED gross |
|---|---|---|---|---|
| NQ, base | $4.50 RT + 1 tick in + 1 tick out | 0.725 | $14.50 | 8.9% |
| NQ, stress | $6.00 RT + 2 ticks in + 2 ticks out | 1.30 | $26.00 | 16.0% |
| MNQ, base | $1.50 RT + 1 tick in + 1 tick out | 1.25 | $2.50 | 15.4% |
| MNQ, stress | Not defined in the repository | — | — | [U] |
| CFD US100 | Swap ≈ 1–1.5 bp/night + spread | — | — | Swap alone ≈ 11–17% of the 8.9 bp DEV gross [R estimate]; spread [U] |

**Risk scale per contract** (DEV-EXPLORED, from the same stored record; per contract, base costs):

| Quantity | Points | $ per NQ | $ per MNQ |
|---|---|---|---|
| Worst single night | −348.7 | −$6,974 | −$697 |
| Maximum drawdown, 956 nights | −934.8 | −$18,696 | −$1,870 |
| Net mean per night | +7.38 [3.66, 11.28] | +$147.70 | +$14.77 |
| Per-night standard deviation [I, from the stored CI] | ≈ 60–70 | ≈ $1,200–1,400 | ≈ $120–140 |
| Per-night Sharpe ratio [I: 1.517 annual ÷ √201] | 0.107 | | |

The stored record also shows win rate 0.593 and annual net Sharpe 1.52. DEV by year (net pts per night) was positive in
all five years: 5.1, 3.8, 2.2, 16.9 and 8.5.

**Implications** [I]:
* Under a $2,000 maximum-loss template, **one NQ is infeasible**: a single worst night is 3.5× the limit.
* **One MNQ** would have come within $130 of a $2,000 limit through the DEV drawdown alone.
* A daily-loss limit of $1,000 would be breached by about 1.4 MNQ on the worst DEV night.
* The whole-contract granularity (one MNQ ≈ $140 per-night σ) leaves almost no room for **any** sizing rule to vary
  exposure in a $50K-type account. Fixed size and "conditioned" size collapse to {0, 1, 2} MNQ.
* **An overnight hold is incompatible with every "flat by cutoff" futures firm.** The route needs a firm that
  verifiably allows overnight holding, and on a CFD route the swap and spread costs are untested.

### 1.5 Stage 0 verdict

**CANNOT BE DETERMINED.** Every fee and payout input is missing. The structural constraints are already binding:
* overnight-holding permission;
* gap size relative to max-loss and daily limits;
* contract granularity.

These, not the fee level, may decide feasibility.

---

## 2. Stage 1: MMF and AP-H23 suitability audit

### 2.1 What each model forecasts [V]

| Model / record | Forecast origin (ET) | Target interval | Quantity | Status |
|---|---|---|---|---|
| **AP-H23** (`academic/pilot/repro.py` `h23_volatility`, l.272–290; `daily_rv` l.195) | After each Globex session close (16:59) | **Next full Globex session**, 18:00 → 17:00 | Variance from 30-minute log returns (forecast as log realized SD, AR(5) on (1−L)^d) | SUPPORTED_DEV: 2017–19 estimation, 2020–21 OOS, n = 403; QLIKE 0.220 vs GARCH 0.283; Holm 0.0013 |
| **MMF T1** (`forecasting/mmf_spec.py` l.13) | 16:00 on d−1 | (16:00 d−1, 16:00 d]: **close-to-close**, which includes the overnight **and** the whole next RTH session | r² (squared close-to-close log return, one-tick floor), scored by QLIKE | **M4/M5 (MMF feature models) FAILED**: −22.5% [−27.9, −17.2] and −17.2%, Holm 1.00, 0 of 4 years. **M3 (H23 long memory)** was the best T1 model: +8.1% vs EWMA, +10.8% vs rv20 (secondary family, Holm ≤ 0.0084) [V `joint/JOINT_RESULTS_2010_2016.md` §3] |
| **MMF T2** | **10:00 on d** | 10:00 → 16:00 of d | Realized variance (72 five-minute returns) | **GO**: M4 vs M3 +13.3% [8.6, 17.2], Holm < 1e-4 |
| **MMF T3** | **10:00 on d** | 10:00 → 15:59 of d | **Log high–low range** | **GO**: +9.0% [4.7, 12.5], Holm 0.002 |
| **MMF T4** | **10:00 on d** | 10:00 → 15:55 of d | P(\|move\| ≥ 2σ_base) | INCONCLUSIVE (Holm 0.24–0.27) |

### 2.2 The eight audit questions

| # | Question | Answer |
|---|---|---|
| 1 | Exactly what does each model forecast? | See §2.1. Every forecast is a **symmetric magnitude** (variance, squared return or log range), never direction or downside |
| 2 | Does MMF forecast the overnight range? | **No.** No MMF or AP-H23 target is the 16:00 → 09:30 interval. T2/T3 are intraday, 10:00–16:00. T1 is close-to-close, overnight plus a full RTH session. AP-H23 is the full Globex session. **The overnight share of T1 or AP-H23 variance has never been measured in Aurum [U]** |
| 3 | Is the forecast available at the proposed entry time (RTH close, 16:00)? | **T2/T3/T4: no.** They are made at 10:00 on the next session, after the proposed 09:30 exit. **T1 (M3) and AP-H23: yes in timing**: T1's origin is 16:00 d−1, after the 15:59 bar (Amendment 1 timing fix; `mmf_spec.py` l.25–28). AP-H23's origin is 16:59, which is **after** a 16:00 entry, so it is not available as specified |
| 4 | Does the horizon match? | **No.** T1's horizon is 24 hours and contains the next RTH session. The overnight hold is ≈ 17.5 hours on weekdays (16:00 → 09:30) and ≈ 65.5 hours over weekends. No forecast targets that interval |
| 5 | Did development or validation use any 2024–2026 observation? | **No** [V]. MMF development and validation: 2010-06 → 2016-12 (forecast rows 2012-11-01 → 2016-12, 875 rows; `out_2010_2016/forecasts_T*.csv`). AP-H23: 2017-04 → 2021-12 (DEV). MMF's features and baselines were *motivated* by DEV-EXPLORED findings (AP-H23, S1-TAIL) |
| 6 | Are there point-in-time input and output records? | **Partly.** `forecasts_T1..T4.csv` store, per target day, `refit_day`, `n_train`, every model's forecast and `y`. `panel.csv` stores the features. The forecasts were produced in **one batch run on 2026-11-12** (walk-forward and causal by construction, audited: `audit/MMF_AUDIT.md` items 2 and 4). They are **not real-time records**: no `available_time` / `recorded_time` fields. **No MMF forecast exists for any date after 2016-12-30** |
| 7 | Can the forecast support position sizing? | **Not for this strategy.** (a) Wrong interval (Q2, Q4). (b) The validated T2/T3 forecasts arrive too late (Q3). (c) The only usable-timed MMF feature model (T1 M4/M5) failed. (d) Every forecast is a symmetric magnitude: **forecast range ≠ forecast volatility ≠ forecast downside risk**. T3 is a range, T2 is a variance, and none estimates the left tail of the overnight return. (e) Whole-MNQ granularity (§1.4) leaves little room for sizing. **An inverse-variance rule could be built on M3's T1 forecast only as a PROXY, under an untested assumption about the overnight share. Under the instruction not to substitute variables or redesign the model, this audit does not adopt it** |
| 8 | Has the magnitude been independently validated for this horizon? | **No.** Independent validation (2010–16) exists only for the 10:00 → 16:00 intraday targets (T2, T3), and for M3 on the close-to-close T1 (secondary family). **No overnight-horizon forecast has been validated** |

**Additional dependency [V `mmf_models.py` l.29–30].**
* M3 uses a fractional-difference filter with up to 1,000 lags (`H23_K = 1000`), at least 378 training rows and 126–252
  sessions of feature history.
* **Producing MMF forecasts for 2024–2026 would therefore need CME history from about 2020–2023 as model input.**
* That window includes CME 2022–2023 (VAL), which is not held and is protected, and the 2017-01 → 2017-03 gap.
* Doing so would also need a decision between frozen 2010–2016 parameters and a walk-forward refit. Refits would train
  on DEV and VAL targets.

**DEV-EXPLORED context relevant to the sign of H2** [V `pilot_results.json` `H15a.by_condition_night.vol_state`].
* The DEV overnight mean was concentrated in the causal **high-volatility** tercile: +18.7 bp (n = 270), against
  +6.0 bp normal and +0.6 bp low.
* An inverse-volatility rule would therefore *reduce* exposure on the nights that carried the DEV premium. A
  proportional rule would raise risk.
* **The direction of the conditioning must be fixed a priori.** That pattern was itself seen on DEV, so it can
  motivate, not validate.

### 2.3 Stage 1 verdict

**MMF is NOT SUITABLE as the sizing input for VCOD-1 as specified.** It does not forecast an overnight risk quantity, its
validated forecasts are not available at entry, and no overnight-horizon forecast has been validated. A suitable input
would be a **new** overnight-variance (or downside-risk) forecaster with its own preregistration and independent
validation. That is a model redesign, so it needs separate authorisation (§4, U-6).

---

## 3. Stage 2: Holdout provenance audit (metadata only)

### 3.1 Inventory relevant to 2024–2026 [V `research/dossier/EXTERNAL_DATA_INVENTORY.csv`; file listings]

| File | Source / coverage | Acquired | SHA-256 | Status |
|---|---|---|---|---|
| **Any CME NQ bars for 2024–2026** | — | — | — | **NOT HELD.** The CME minute bars held end at 2021-12-31 (`NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst`); the latest CME mbp-1 window is 2023-12-12 (contaminated). No 2024+ Databento file exists. No 2024–26 CME quote exists in the repository |
| `raw/NQ_1m_2022_2026.parquet` | **LSE** Data 3.0 `futures/NASDAQ100` 1m, unadjusted continuous, 2022-01-01 → 2026-11-07, 31,488,800 bytes | 2026-11-08T04:27:17Z (sidecar `.json`) | `1dfa55dc…529b22` (= vendor checksum) | Held. **Contains VAL and the holdout, on a different vendor tape than CME** |
| `market.pkl` | LSE 1m grid 2017-04 → 2026-11, built by `two_model/src/data.py` + `engine.Market` | 2026-11-08 | `4f29a943…c0fa32` | **Derived. Contains holdout-period values** |
| `bias.npy` | Model A swing-bias grid over every session, holdout included | 2026-11-08 | `a309bcaf…a9d3e8` | **Derived. Contains holdout-period values** |
| `market_cme_dev.pkl` | CME DEV grid, 1,163 sessions | 2026-11-08 | `f06d962e…85d17` | DEV only |

### 3.2 Access and usage history of the 2024–2026 period [V code / R documents]

| Event | Evidence | What was exposed |
|---|---|---|
| Download of the LSE 2022–2026 file | Sidecar, 2026-11-08 | Bytes |
| **Data-hygiene statistics over 2017-04 → 2026-11-06** | `two_model/EXECUTION_VALIDATION.md` §1: 3,363,947 bars; OHLC / tick validity; "contract switches show as ~1% gaps at the 18:00 ET reopen … 2024-03-13 … 2026-03-18"; outages "2026-10-09/12"; usable / tradeable session counts | **Structural information from the holdout**: roll dates, the size of roll gaps, outage dates. **No return, range or performance statistic** |
| `engine.Market` / `bias_grid` built over all sessions | `two_model/src/engine.py` l.52–175; `data.py` l.10 | Holdout bars in memory; derived arrays saved |
| `holdout.py` | Evaluates `HOLDOUT` only for G3 survivors. None existed; sentinel `results/HOLDOUT_OPENED.json` **absent anywhere on disk** | **No holdout outcome computed** |
| `e1/pilot_checks.py`, `e1/zero_cost_diag.py` | Load both LSE files, then inner-join only on mbp-1 window minutes (≤ 2023-12-12) | Holdout rows in memory, not joined |
| `e1/fetch.py` l.48 | Refuses any window in `HOLDOUT` | Guard |
| `conditional/cee/guard.py` l.26–30 | Lists the 2022–2026 file as protected; `market.pkl` loaded only through a DEV-only accessor | Guard |
| `tpi/framework/build_catalogue.py` l.41–48 | Refuses the file by name and any 2022+ date | Guard |
| Documents describing holdout-era **data availability** (OPRA from 2025-10, CME L3 from 2026-02, the NQZ6 Oct-2026 trade count) | `two_model/DATA_REQUIREMENTS.md`, `OPTIONS_ORDERFLOW_MECHANISM_RESEARCH.md` | Vendor metadata, not prices |
| Model training / selection / calibration | MMF: 2010–16; AP-H23: 2017–21; VCOD's motivation: AP-H15a and the vol-state split on DEV | **No holdout influence found** |
| **Access logs** | **None exist.** Protection is by naming guards and procedure; no read audit trail | Cannot be demonstrated |

### 3.3 Independence and future-information assessment [I]

* **Could the forecast pipeline have known future information?**
  * MMF and AP-H23 were never run on post-2016 or post-2021 data respectively.
  * Their code has no path to the LSE 2022–2026 file. `mmf_data.py` and `jdata.py` load the 2010–2016 NQ.FUT file
    (hash `1aa81ebb…`; frozen hashes in `research/joint/FREEZE_RECORD.json` match the current files).
* **Public knowledge.** NQ's broad direction over 2024–2026 is public market knowledge. It was available to the owner
  and to this audit before any test.
  * An **absolute long-only** H1 tested on that period is therefore **not a blind test**. A strongly trending sample
    makes a long-exposure premium likely regardless of any overnight mechanism.
  * This is a general-knowledge contamination of the *period*, independent of files.
* **Tape mismatch.** A CME holdout would be a different vendor from the LSE copy already on disk, so the files are
  "independent". The *market period* is the same.
* **Gaps, roll and session issues on record** (LSE; the CME equivalents are unknown):
  * roll gaps of ≈ 1% at the reopen in 2024–2026, larger than before 2022;
  * outages 2022-06-19/21 and 2026-10-09/12;
  * holiday half-days.

  **CME 2024–2026 metadata (degraded days, roll calendar) has not been inspected [U].**

### 3.4 Stage 2 verdict

**The proposed CME 2024–2026 holdout does not exist in Aurum. The market period is UNCERTAIN, not demonstrably clean.**

* **Outcomes:** no overnight-return or performance statistic for 2024–2026 has been computed on any tape, as far as
  the records show.
* **Structure:** structural information was viewed.
* **Isolation:** the period sits physically on disk (LSE file and derived pickles), and there are no access logs.
* **Direction:** the period's direction is publicly known.

No replacement period is proposed, as instructed.

---

## 4. Unresolved assumptions and owner decisions

| ID | Item | Why it matters | Recommendation |
|---|---|---|---|
| U-1 | Firm(s), product, fees, payout and **overnight-holding** rules (§1.2) | Stage 0 cannot be completed; an overnight strategy may simply be prohibited | Supply official, dated rule pages or allowlist the domains |
| U-2 | Futures vs CFD route | CFD prices, spreads and swaps were never used in Aurum | Decide the scope; a CFD route needs its own data audit |
| U-3 | Weekend and holiday-spanning nights included? | Exposure of ≈ 65.5 h vs 17.5 h; prop rules may forbid it | Primary on all consecutive-session nights (matching the DEV record), with a prespecified weekday-only secondary. **Owner choice** |
| U-4 | Is the absolute long premium (H1) a meaningful test on a publicly trending period? | §3.3 | Add a co-primary **night-minus-day** contrast (DEV-EXPLORED +4.8 bp [−1.8, +12.0], p 0.077) or a beta-matched control. **Owner choice** |
| U-5 | Acquiring CME 2024–2026 bars | A purchase is not authorised; no quote is held | Request a free metadata quote under a separate authorisation |
| U-6 | A sizing input in place of MMF | MMF is unsuitable (§2.3). Any overnight-variance or downside forecaster is a new model | Either (a) drop H2/H3 and run H1 alone, or (b) authorise a separate preregistered study of an overnight-variance forecaster on independent data (2010–16 is partly used; a new instrument or period is needed). **No substitution is made here** |
| U-7 | MMF / M3 input history across 2020–2023 (VAL) for any 2024+ forecast | VAL CME not held and protected | Only relevant if U-6(b) |
| U-8 | Holdout status (UNCERTAIN) | The owner must accept, or refuse, a test on an UNCERTAIN period | Record an explicit owner decision before any use |
| U-9 | The commission and exchange-fee breakdown and MNQ stress costs | Not in the repository | Owner / broker figures |
| U-10 | Programme multiplicity level for H1 | Power falls from 0.84 to 0.28 (§5.9) | Owner choice of α (§5.10) |

---

## 5. Recommended preregistration structure (proposal; nothing frozen or implemented)

### 5.1 Population and timestamps
* **Night *t*:** from the RTH close of CME trading day d−1 to the RTH open of the next CME trading day d, where both are
  eligible sessions on the **same contract** (the DEV rule `prev_g == g−1 and same_contract`, `academic/pilot/repro.py`
  l.71).
* **Decision time:** 16:00:00 ET on d−1, after the 15:59 bar closes, which is the Aurum convention "price at X = close
  of the bar starting X − 1 min". Any input must have availability ≤ 16:00:00.
* **Entry fill:** **the open of the 16:00 bar + 1 tick** (market order after the decision). Not the 15:59 close: that
  price is not executable for a decision made at its close.
* **Exit fill:** **the open of the 09:30 bar − 1 tick**. Sensitivity: the 09:31 bar open (opening-auction risk).
* **Timestamps:** Databento `ts_event` = bar open (verified on DEV). Conversion to America/New_York uses DST-aware
  wall clock. A DST synthetic test is required (the H-XI-1 precedent).

### 5.2 Contract selection and roll
* **Contract:** calendar front, `NQ.c.0` (nearest expiry on or after the trading day), as in DEV, MMF and AP.
* **Roll windows:** exclude nights in the frozen roll window (the day before the roll-month second Thursday → 8 days
  after, through expiry Friday).
* **Contract changes:** no night spans a contract change. A night whose entry and exit contracts differ is excluded
  (never synthetically rolled). Expiry Fridays are excluded.

### 5.3 Holidays, early closes and missing data
* **Early closes:** sessions with fewer than 380 RTH bars are ineligible as entry or exit days (the existing rule;
  this covers 13:00 ET closes).
* **Holidays:** nights spanning a CME holiday are flagged and analysed in the holiday stratum. Whether they are in the
  primary is an owner decision under U-3.
* **Degraded data:** a night is censored (excluded from **both** arms) if the entry or exit bar is missing, if a vendor
  degradation lies inside the night, or if the 16:00 or 09:30 bar is imputed.
* **Validity threshold:** censoring is counted. **More than 10% censored nights makes the run INVALID** (it stops; it
  does not re-specify).

### 5.4 Costs (frozen before data)
* **Base:** commission $4.50 RT per NQ, or $1.50 per MNQ, plus 1 tick in and 1 tick out.
* **Stress:** $6.00 RT plus 2 ticks per fill.
* **Extra-tick table:** +1, +2 and +3 ticks.
* **Spread:** not modelled separately (no bid/ask history); it is absorbed in the ticks. Disclosed as PROVISIONAL.
* **CFD route:** only with real swap and spread data (U-2).

### 5.5 Sizing (whole contracts)
* **Instrument unit:** MNQ ($2/pt).
* **Fixed baseline:** n_fixed = 1 MNQ every eligible night, the only size that §1.4 shows is survivable under a
  $2,000-type limit. Alternatively, contracts derived from the verified firm rules (U-1) before data.
* **Risk percentages 0.25% / 0.5% / 1%:** expressed **only** as a capped fixed size, with a stated risk measure:
  * n = floor(f · B / (k · σ_night · $2));
  * σ_night is a **trailing, point-in-time** overnight standard deviation (the last 60 eligible nights, known at 16:00);
  * k = 3 is fixed a priori;
  * **σ_night is a volatility, not a range and not a downside risk.**
* **Downside stress check:** the gap-stress cap n · S_gap · $2 ≤ daily limit, with S_gap fixed a priori from DEV-EXPLORED
  data (e.g. the DEV p99 overnight absolute gap; the 2.75% figure [R news design §6]).
* **Cap and zero size:** n_max = min(cap, gap-stress limit). **n = 0 is a valid "no trade" night** and stays in both
  series as a zero-P&L night. Nights are never dropped for size.
* **Conditioned arm (H2/H3):** **not specified**, because no suitable forecast exists (§2.3).
  * If U-6(b) is authorised: n_cond = clip(round(n_fixed · (σ_ref / σ̂_t)^1), 0, n_max).
  * The exponent and direction (inverse vs proportional) are fixed a priori.
  * σ_ref is the training-period median, so average exposure matches the fixed arm.
  * A missing, non-finite, ≤ 0 or stale forecast sends the conditioned arm to **n_fixed** for that night (flagged).
    **More than 5% fallback nights makes H2/H3 INVALID.**

### 5.6 Hypotheses (proposed definitions; owner to confirm)

| ID | Null / alternative | Statistic | Arm |
|---|---|---|---|
| **H1** | H0: mean net overnight P&L per night ≤ 0. H1: > 0 (one-sided) | Mean net pts per night, fixed arm, base costs. Must also be > 0 under stress costs (point estimate) | Fixed |
| H1-b (co-primary, if U-4) | Mean (night − day) log return ≤ 0 | Paired, per session | Fixed |
| **H2** | Conditioned does not improve risk-adjusted net P&L | Paired difference in Sharpe ratio (or mean of the exposure-matched P&L difference) | Conditioned − fixed |
| **H3** | Conditioned does not reduce tail risk | Paired difference in 5% expected shortfall per night **and** in maximum drawdown, **without** reducing the mean by more than 25% | Conditioned − fixed |

**Success** requires H1 (and H1-b if adopted), H2 and H3 all to reject: an intersection-union test, §5.10.
**Without a suitable forecaster, H2 and H3 cannot be tested and VCOD-1 cannot be "successful" as defined.**

### 5.7 Paired block bootstrap
* **Unit:** the night. Both arms use **the same resampled night indices**.
* **Resampling:** stationary bootstrap, mean block 10 nights; sensitivities 5 and 20; B = 10,000; one-sided percentile
  p-values.
* **Second p-value:** a HAC t (Newey–West lag ⌊4(n/100)^{2/9}⌋). Programme rule: report p = max(bootstrap, HAC).
* **Excluded nights:** censored nights are excluded from both arms before resampling. n = 0 nights are kept.

### 5.8 Risk and stability reporting (descriptive except where H3 uses them)
* **Per contract and per risk level:** maximum drawdown (pts, $, % of B), worst night, 1% and 5% expected shortfall,
  longest underwater spell, and the number of nights breaching a daily-limit proxy.
* **Quarterly stability:** the share of calendar quarters with positive net P&L. ≥ 60% is required for any later
  advancement. Reported, not tested.
* **Simulated prop lifecycle:** P(pass), P(payout), E[net withdrawal − fees] and P(termination), with the P1 engine and
  **verified** rules (U-1).

### 5.9 Power (from stored DEV-EXPLORED summary statistics only [I])
* **Per-night Sharpe in DEV:** 0.107.
* **Holdout size:** ≈ 714 calendar sessions, 2024-01-02 → 2026-11-06. After roll windows and censoring, about 600
  eligible nights; with any burn-in, 450.

| Eligible nights | True effect | Power at one-sided α = 0.05 | Power at programme α = 0.05/75 |
|---|---|---|---|
| 600 | Equal to DEV | 0.84 | 0.28 |
| 600 | Half of DEV | 0.37 | 0.03 |
| 450 | Equal to DEV | 0.73 | 0.17 |
| 450 | Half of DEV | 0.31 | 0.02 |

Published effects usually shrink out of sample: the pre-FOMC drift went from 49 bp to −8.4 bp in Aurum's own test.
**H1 is adequately powered only at the study level and only if most of the DEV effect persists.** H2 needs its own
synthetic power study. The analogous MMF sizing-utility design had power ≤ 12% [R `forecasting/utility/UTILITY_DESIGN.md`].

### 5.10 Multiple testing
* **Intersection-union:** "success = H1 ∧ H2 ∧ H3", each tested at α. The IUT keeps the family error ≤ α without
  dividing α.
* **Programme level:** report α_prog = 0.05/(K+1) with K = 74 completed registry rows (6.7 × 10⁻⁴), and whether each
  result clears it.
* **Owner decision:** which level governs advancement (U-10).
* **Sensitivities:** no other tests are added. Sensitivities (09:31 exit, weekday-only, extra ticks) are descriptive.

### 5.11 Failure, censoring and stopping rules
* **One run.** No parameter, threshold, window or metric changes after data.
* **Defects:** an implementation defect means STOP, document it and get owner approval before any fix (the C2
  precedent).
* **INVALID conditions:** > 10% censored nights; > 5% forecast fallbacks (H2/H3); integrity-gate failure. Each means
  STOP and report.
* **Outcome:** a pass is never permission to trade or purchase. A forward paper phase and a verified-rules prop
  simulation follow.

---

## 6. Exact data and code dependencies

The full list with SHA-256 is in `VCOD1_DEPENDENCIES.json`.

| Role | Path | SHA-256 (prefix) | Note |
|---|---|---|---|
| Overnight DEV record (hypothesis origin) | `research/academic/pilot/pilot_results.json` (`H15a`) | `c6fd77ce…` | DEV-EXPLORED |
| Night definition code | `research/academic/pilot/repro.py` (`h15_night_day` l.138; DEV row builder l.58–90) | `f584ed29…` | Reuse unchanged |
| AP-H23 code | `research/academic/pilot/repro.py` (`h23_volatility` l.272) | same | Not suitable (§2) |
| MMF frozen code | `research/forecasting/mmf_spec.py`, `mmf_data.py`, `mmf_models.py`, `mmf_eval.py`, `run_mmf.py` | `106f3be6…`, `54f4b589…`, `b03687a5…`, `5510d33d…`, `eee3485d…` | Match `research/joint/FREEZE_RECORD.json`; **not to be changed** |
| MMF outputs | `research/forecasting/out_2010_2016/*` | see JSON | 2012-11 → 2016-12 only |
| Calendar front / roll | `research/joint/jdata.py` | `2aa65f2d…` | |
| Prop engine | `research/two_model/src/prop.py` | see JSON | Needs verified rules |
| Guards | `research/tpi/framework/build_catalogue.py` (`guard`), `research/conditional/cee/guard.py` | `308cbddf…`, `1bd0ebfe…` | Extend with a holdout-period guard |
| CME DEV bars | `aurum_data/databento/ohlcv-1m/NQ_c0_ohlcv1m_DEV_20170402_20220101.dbn.zst` | `ee2435ea…` | Held |
| CME 2010–16 bars | `aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst` | `1aa81ebb…` | Held; partly used |
| **CME 2024–2026 bars** | — | — | **NOT HELD** (purchase needs authorisation) |
| LSE 2022–2026 (provenance only; must not be used) | `aurum_data/raw/NQ_1m_2022_2026.parquet`; derived `market.pkl`, `bias.npy` | `1dfa55dc…`, `4f29a943…`, `a309bcaf…` | Protected / co-located |

---

## 7. Recommendation

| Component | Recommendation |
|---|---|
| H2 / H3 with MMF as the sizing input | **NO-GO.** MMF does not forecast overnight risk, its validated forecasts arrive after the exit, and the only correctly timed MMF feature model failed |
| H1 (fixed-size overnight long), as an **H1-only VCOD-1a** | **HOLD**, pending: U-1/U-2 (verified overnight-holding rules and fees); U-4 (a co-primary night-minus-day or beta control, given the public trend); U-5 (a quote and authorisation for CME 2024–2026); U-8 (an owner decision on the UNCERTAIN holdout); U-10 (the α level) |
| A new overnight-variance / downside forecaster (U-6b) | **Not proposed here.** It would be a model redesign and needs its own authorisation and independent data |
| Anything else | **Stopped.** No implementation, backtest, data access or purchase. Waiting for explicit authorisation |
