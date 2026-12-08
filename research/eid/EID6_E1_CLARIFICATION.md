# EID6-E1 Clarification: Treasury Source, Field Definitions, Timestamping, Channel Separation, H-REB-1

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner review item 4. "Keep the preregistration unfrozen … Do not execute" |
| Status | Clarification of `research/eid/EID6_E1_PREREGISTRATION.md` (unchanged; **unfrozen**). Proposed amendments in §5 are **for owner review**; they will be incorporated only on approval |
| Verification limit | **No network access was authorised for this review.** Field names below are from Aurum's knowledge of the Fiscal Data "Treasury Securities Auctions Data" dataset and are **[UNVERIFIED]**. They must be confirmed against the official data dictionary after source approval S1, before any freeze. If a field does not exist, the definition stays and only the mapping changes (prereg §6) |

## 1. Exact source

| Item | Specification |
|---|---|
| Primary | U.S. Treasury, Bureau of the Fiscal Service: Fiscal Data, dataset **"Treasury Securities Auctions Data"**. Endpoint `https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query` |
| Request | All records with auction date 2009-01-01 … 2021-12-31 (the 2009 start lets the maturing amounts for 2010 settlements be computed from earlier auctions; longer-dated maturities need earlier auctions, see §2.3). **Nothing dated 2022 or later** |
| Fallback (same publisher) | TreasuryDirect "Auction Query" CSV export (`treasurydirect.gov`): same records. Needs its own source approval |
| Validation-only source (never a regressor) | Fiscal Data "Daily Treasury Statement", public-debt cash issues / redemptions. Published after the day, so it may validate the dose ex post; it **cannot** enter the regressor |

## 2. Field definitions required

### 2.1 Fields (names [UNVERIFIED])

| Use | Field (expected name) | Definition |
|---|---|---|
| Key | `cusip` | Security identifier |
| Type | `security_type` (Bill / Note / Bond / TIPS / FRN), `security_term` | — |
| Reopening flag | `reopening` | Yes / No |
| Announcement | `announcemt_date` | Date the offering was announced |
| Auction | `auction_date` | Auction date |
| Settlement | `issue_date` | Settlement (issue) date = the day cash is paid |
| Maturity | `maturity_date` | Date principal is repaid |
| Announced size | `offering_amt` | Announced offering amount (USD), **excluding** Federal Reserve SOMA add-ons |
| Awarded | `total_accepted` | Total accepted |
| SOMA | `soma_accepted` (or equivalent) | Amount awarded to the Federal Reserve (SOMA add-on / rollover) |

### 2.2 Gross new private cash settling on day d (known in advance)

G_d = Σ `offering_amt` over auctions with `issue_date` = d.

### 2.3 Private principal maturing on day d (approximation)

M_d = Σ over CUSIPs with `maturity_date` = d of Σ_auctions(`total_accepted` − `soma_accepted`), including all
reopenings of that CUSIP.

**Known bias.** Federal Reserve secondary-market purchases (QE 2010–14, 2020–21; reserve-management bills 2019–20)
reduce private holdings at maturity below this figure. Correcting it needs NY Fed SOMA holdings by CUSIP, a further
source requiring approval.

### 2.4 Dose

* NS_d = G_d − M_d.
* Standardised z_d: prereg §4.2 (trailing-252-day median / IQR, strictly before d).
* **Robustness:** bills-only; coupons-only; G_d alone; and excluding QE purchase windows (frozen date list at
  preregistration), where the M_d bias is largest.

## 3. Timestamping of the announced quantity

| Quantity | Value known | Effective availability (ACI `TIMESTAMP_SPEC.md` rule) |
|---|---|---|
| G_d (offering amounts) | At announcement | **17:00 ET on `announcemt_date`** (conservative; the announcement time of day is not in the dataset). If the announcement date is missing, 17:00 ET on `auction_date` (substitution reported) |
| Reopening amounts | At their own announcement | As above, per reopening |
| M_d (maturing private principal) | After the last auction of each maturing CUSIP | max over contributing auctions of 17:00 ET on their `auction_date` |
| z_d | Combination | max of the inputs' availability. Required ≤ 09:30 ET on d; **asserted per day**, and a day failing the assertion is excluded and counted |
| NQ outcome bars | — | Bar end + 1 s (receipt assumed at source availability: replay of held data) |

**Replay receipt basis.** The auction records were published years ago. In replay they are stored with
`receipt_basis = ASSUMED_AT_SOURCE_AVAILABILITY`; `source_available_time` is the rule above. Any record that the
retrieved data show was **revised** later is stored as a new vintage, and the first vintage is used if its
availability precedes d.

## 4. Announced supply quantity vs settlement-related liquidity pressure

| | Announced supply quantity | Settlement-related liquidity pressure |
|---|---|---|
| What it is | **Information**: how much will be sold | **A cash flow**: buyers paying for, and holders being repaid, securities on day d |
| When it occurs | Announcement date (days before d) | Settlement morning of d (Fedwire Securities; bunched near the open per Liberty Street Economics 2024) |
| Channel | News / expectation. Should be priced **at announcement** | Intraday liquidity demand on d. Should appear **on d**, conditional on information already known |
| In EID6-E1 | It is the **measure** of the cash need (z_d), fixed before d | The **hypothesised mechanism**, tested by the response on d |
| Separation | Because z_d is known ≥ 1 business day before d, a pure information effect should already be in prices before 09:30 on d. **A settlement-day response therefore points to a flow, not news.** Secondary check: the NQ response at announcement (17:00 ET announcement day → next session) is estimated and reported, to show whether the information channel exists at all |

## 5. Avoiding the H-REB-1 overlap (and two proposed amendments)

**H-REB-1 record:**
* registry row: family FLOW-REBAL, "DESIGNED (feasibility only; not frozen)", verdict "NO-GO now: not independent of
  publication, underpowered";
* design: `research/rebalancing/REBALANCING_FEASIBILITY_2026-11.md`.

| H-REB-1 element | Risk of overlap | EID6-E1 handling |
|---|---|---|
| Month-end timing (last trading day) | Same calendar days | The primary sample **excludes** the last 2 and first 2 trading days of every month, and quarter-ends. Month-ends appear only in a secondary full-sample model with day-of-month fixed effects |
| Drift-signed predictor (60/40 equity − bond return drift) | Reversal confound | **Not used.** The regressor contains no return |
| One observation per month (n = 141) | Low power | About 1,000+ primary settlement days (bills settle on fixed weekdays) |
| Published effect (in-sample replication) | Not independent | No published intraday equity effect of settlement size was found; the run is still EXPLORATORY |
| "Dash for cash" (Etula et al., RFS 2020) | Unconditional turn-of-month liquidity | Month-end excluded; day-of-month FE in the secondary model |
| Auction-cycle price pressure (Lou, Yan & Zhang, RFS 2013) | Pre-auction Treasury price pressure | Auction days are a separate secondary control (auction-day FE). The primary measures settlement days, not auction days |

**Proposed amendments for owner review (not applied):**
* **A-1.** Add the secondary announcement-day information-channel estimate (§4) to prereg §4.4.
* **A-2.** Add the QE-window robustness exclusion and the per-day availability assertion (§2.4, §3) to prereg §4.1 /
  §4.2.

## 6. Unchanged freeze conditions

The preregistration stays **unfrozen** until all three hold:
1. source approval S1 and field verification;
2. owner confirmation of the held NQ files (2010–2016 and 2017–2021; both explored);
3. execution authorisation.
