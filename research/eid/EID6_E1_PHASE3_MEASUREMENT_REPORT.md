# EID6-E1 Phase 3: Measurement and Source Audit

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner master authorisation, Phase 3 (measurement audit only; **no network access**) |
| Reviews | `EID6_E1_PREREGISTRATION.md` (`8f6c306`), `EID6_E1_CLARIFICATION.md` (`721e96f`), `EID6_E1_MEASUREMENT_AUDIT.md` (`e76fe3d`). **All unchanged.** The prereg stays **unfrozen and unexecuted** |
| Companion | `EID6_E1_CLARIFICATION_v2.md` (revised clarification: proposed text, not yet incorporated into the prereg) |
| Basis | Conceptual knowledge of Treasury and Federal Reserve operations held by the author. **No source documentation was read in this phase.** Every factual statement about the dataset is marked by status below |

## 1. Source audit

| Item | Status | Statement |
|---|---|---|
| Dataset | **Unverified identity** | Intended: US Treasury, Bureau of the Fiscal Service, Fiscal Data, "Treasury Securities Auctions Data" (endpoint path `/v1/accounting/od/auctions_query`). Known only from third-party summaries seen in an earlier authorised web search. **Never accessed** |
| Fields verified | **None** | No field has been verified |
| Field names (unverified) | Unverified | `cusip`, `security_type`, `security_term`, `reopening`, `announcemt_date`, `auction_date`, `issue_date`, `maturity_date`, `offering_amt`, `total_accepted`, `soma_accepted` (least certain: `announcemt_date`, `soma_accepted`); possibly `price_per100`, `accrued_int_per100` |
| Assumed meanings | Assumptions | `offering_amt` = announced face amount excluding SOMA add-ons. `total_accepted` = awarded face, including or excluding SOMA / FIMA add-ons (**unknown which**). `issue_date` = settlement date. `announcemt_date` = calendar date (ET) of the public offering announcement |
| Proposed derived quantities | Proposals | G_d (gross announced private issuance settling on d), M_d (private principal maturing on d), NS_d = G_d − M_d, z_d (as-of standardised NS_d) |
| Alternatives / validation | Unverified | TreasuryDirect auction query (same publisher). Daily Treasury Statement (actual cash, ex post; validation only). NY Fed SOMA holdings by CUSIP (Fed holdings; would correct M_d). Each needs its own source approval |

## 2. Economic measurement (conceptual)

**Mechanism under test.** Settlement moves cash between the banking system and the Treasury General Account (TGA) at
the Fed:
* private purchases settling on d **drain** bank reserves (cash to the TGA);
* redemptions to private holders **add** reserves.

Flows between the TGA and the Fed's own portfolio (SOMA) are internal to the Fed: no bank-reserve effect.

| Component | Reserve effect on d | Measurability | Treatment |
|---|---|---|---|
| Announced issuance (private), face | Drain ≈ cash proceeds | `offering_amt` (unverified field) | G_d, face basis |
| Cash proceeds vs face | Bills settle at a discount; coupons near par plus accrued interest; TIPS indexation | Price and accrued fields (unverified) | Proposed: proceeds = face × price/100 + accrued, when available; otherwise face (labelled PROXY) |
| SOMA add-ons (Fed rollover) | None (internal) | `soma_accepted` (unverified) | Excluded from G_d (if `offering_amt` excludes them) and from M_d |
| Private principal maturing | Adds reserves | Original private awards from auction records; **Fed secondary-market holdings not in auction data** | M_d approximation, **biased upward in QE periods**; correction needs NY Fed SOMA holdings by CUSIP |
| Foreign official (FIMA) holdings and add-ons | Payments to / from FIMA accounts at the Fed move between FIMA liabilities and the TGA. **No direct bank-reserve effect** | FIMA holdings by CUSIP are not public in auction data (aggregate custody holdings only) | **Not separable.** FIMA is treated as private in the proxy (bias of unknown size, disclosed) |
| Cash-management bills (CMBs) | As bills | Flagged by type / term (unverified) | Short-notice timing risk (§3). Separate flag and sensitivity |
| Other TGA flows (taxes, spending) | Large drains and additions **not** in NS_d | Daily Treasury Statement (ex post) | **Confounds.** Corporate tax dates (15 Mar / Jun / Sep / Dec) coincide with mid-month coupon settlement. A tax-date indicator control is proposed (calendar-known) |

**Is NS_d economically defensible?**
* **Partly.** NS_d is a defensible proxy for the **debt-settlement component** of private-to-TGA cash flow on d, on a
  face basis.
* It is **not** a measure of total reserve drain or of "liquidity pressure", which also depends on tax and spending
  flows, reserve levels and dealer balance sheets.
* Its known biases (QE secondary holdings, FIMA, face vs cash) are documented and partly addressable by the
  robustness rules in the v2 clarification.
* A finding would show an association between **debt-settlement cash need** and NQ morning returns. It would not show a
  general liquidity effect.

## 3. Information timing (per input)

| Input | Event date | Public release date | Release time | Settlement date | Earliest defensible availability | Revisions |
|---|---|---|---|---|---|---|
| Offering announcement (G_d components) | Announcement | `announcemt_date` (unverified) | **Not in data** (time of day unknown) | `issue_date` | **End of the announcement date (23:59:59 ET)**. The date field does not prove an earlier time | Rare; unknown (U-7) |
| Auction results (accepted, SOMA) | Auction | `auction_date` | Not in data | `issue_date` | End of the auction date | As above |
| Maturing amounts (M_d components) | Original and reopening auctions | Their auction dates | Not in data | `maturity_date` = d | End of the latest contributing auction date (always before d) | As above |
| CMB announcement | Announcement | Possibly d − 1 or d | Not in data | Possibly 1–3 days later | End of the announcement date. **A day d is excluded if any settling security's announcement date ≥ d** | — |
| QE window dates | FOMC / Desk announcements | Announcement dates | Known publicly; not yet sourced (S4) | — | Announcement date | — |
| Daily Treasury Statement (validation only) | d | After d (next business day, unverified) | — | — | After d, so **never a regressor** | Possible |
| NQ 1-minute bars (held) | Bar | — | Bar end | — | Bar end + 1 s (replay receipt assumed) | — |

**Key point.** A date field does not establish availability at any particular time. The defensible rule uses the
end of the date. Validity then requires **announcement date ≤ d − 1** for every component of z_d. That holds for
regular bills and coupons as typically scheduled (unverified), and must be asserted per day.

## 4. Separating the hypotheses

| Hypothesis | Prediction | Distinguishing observation |
|---|---|---|
| **H6a: announcement-information effect** | NQ responds when the size becomes known, in proportion to its "unexpectedness" (no consensus exists; proxy: the announced size relative to its as-of trailing norm for that security type) | A response from the end of the announcement date to the next session's 09:30–11:30, with **no additional** settlement-day response once the announcement effect is controlled |
| **H6b: settlement cash-flow effect** | NQ responds on d, in the settlement window, in proportion to z_d, even though z_d was known earlier | A d-morning (09:30–11:30) response to z_d that is **not explained by** the announcement-day response. Reversal later on d (11:30–16:00) or the next day. **No response on matched non-settlement days** with similar announcement news |
| **H6c: interaction** | A larger settlement effect when the announcement was unexpectedly large, or when reserves were scarce (for example 2019-Q3) | The z_d × announcement-surprise-proxy coefficient. The z_d × scarcity-period indicator (frozen dates). **Secondary only** |

**Identification note.** z_d is predetermined (known ≥ 1 business day before d). Under market efficiency the
information is priced by d, so a d-morning effect is evidence for the flow channel, conditional on the controls. The
announcement-day estimate tests whether an information channel exists at all.

## 5. Separation from H-REB-1

| Dimension | H-REB-1 (FLOW-REBAL; NO-GO, not run) | EID6-E1 |
|---|---|---|
| Predictor | 60/40 equity − bond return drift (a past-return signal) | Predetermined Treasury settlement quantity (no return input) |
| Timing | Last trading day of the month | Treasury settlement days (bills Tue / Thu; coupons mid- / end-month) |
| Frequency | One observation per month (n ≈ 141) | ≈ 1,000+ settlement days 2010–2021 |
| Month-end | The event itself | **Excluded from the primary** (last 2 / first 2 trading days; quarter-ends). Secondary with day-of-month fixed effects |
| Hypothesis | Rebalancing flows signed by drift | Cash-settlement liquidity demand; H6a / H6b separation |
| Status | Not independent of publication; underpowered | Exploratory; no published intraday result found in documented searching |

## 6. Verdict

| Item | Status |
|---|---|
| Measurement concept | **Defensible as a debt-settlement cash proxy with documented biases.** Not a general liquidity measure |
| Ready to freeze? | **No.** It needs:<br>(1) S1 approval and field verification (none verified);<br>(2) S4 for QE window dates;<br>(3) owner approval of the v2 clarification amendments;<br>(4) dataset confirmation and execution authorisation |
| Execution | Not authorised; not done |
