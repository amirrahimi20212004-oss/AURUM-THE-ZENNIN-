# EID6-E1 Measurement Audit

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Reviews | `research/eid/EID6_E1_CLARIFICATION.md` (`721e96f`) and `EID6_E1_PREREGISTRATION.md` (`8f6c306`). **Both unchanged; prereg unfrozen; nothing executed; no network access** |

## 1. Claims that remain unverified

| # | Claim | Where stated | Status | What would verify it |
|---|---|---|---|---|
| U-1 | The dataset and endpoint are "Treasury Securities Auctions Data" at `…/v1/accounting/od/auctions_query` | Clarification §1 | **[UNVERIFIED]**: from third-party documentation seen during the earlier authorised search; never accessed | Source approval S1, then the official dataset page and dictionary |
| U-2 | The field names `cusip`, `security_type`, `security_term`, `reopening`, `announcemt_date`, `auction_date`, `issue_date`, `maturity_date`, `offering_amt`, `total_accepted`, `soma_accepted` exist with the stated meanings | Clarification §2.1 | **[UNVERIFIED]**: from recollection of the dataset, not documentation read in this programme. `announcemt_date` and `soma_accepted` are the least certain | Data dictionary after S1 |
| U-3 | `offering_amt` excludes SOMA add-ons | Clarification §2.1 | **[UNVERIFIED]** | Dictionary; cross-check against a known auction announcement |
| U-4 | `total_accepted` includes (or excludes) SOMA and FIMA add-ons | Clarification §2.3 implicitly | **[UNVERIFIED]**; the definition of M_d depends on it | Dictionary; FIMA add-on rules by period |
| U-5 | The announcement time of day is not in the dataset; announcements precede settlement by ≥ 1 business day | Clarification §3 | **[UNVERIFIED]**. **Exceptions are likely:** cash-management bills (CMBs) can be announced and settled on short notice | Inspect `announcemt_date` vs `issue_date` gaps after S1; flag CMBs by `security_term` / type |
| U-6 | Settlement (`issue_date`) is a date only; intraday settlement timing is concentrated near the open | Clarification §4; prereg §1 | Date only: expected. Timing concentration: **secondary source** (Liberty Street Economics 2024, via search summary; not verified against the original) | Read the original source (needs a network approval of its own) |
| U-7 | Auction records are not revised after publication | Clarification §3 | **[UNVERIFIED]** | Vintage comparison is impossible from one retrieval. Treat as an assumption, disclosed |
| U-8 | The Daily Treasury Statement gives actual cash issues / redemptions, published after the day | Clarification §1 | **[UNVERIFIED]** (separate dataset; separate approval) | — |

## 2. The 17:00 ET availability assumption

* **What it is:** a conservative placeholder for the announcement time of day (U-5).
* **What validity actually requires:** the dose must be known **before 09:30 ET on settlement day d**. Because
  `announcemt_date` is a date, that holds whenever **`announcemt_date` ≤ d − 1 business day**, whatever the time of
  day. **The 17:00 ET value itself is never binding.**
* **The real risk is same-day or overnight announcements** (CMBs, irregular bills). The per-day assertion (prereg
  amendment A-2) must therefore exclude any day where any contributing announcement is on d. A day with an
  announcement on d − 1 is kept.
* **Reopenings and maturities:** their availability is the latest contributing auction date, and that date is always
  before d for maturing securities. The same rule applies.

## 3. Announced issuance vs maturing private principal vs actual settlement cash

| Quantity | Nature | Relation to actual cash on d |
|---|---|---|
| G_d = Σ announced offering amounts settling on d | **Directly measured** (announced face value) | Face ≠ cash. Cash paid = face × price + accrued interest: discount for bills; near par for coupons; plus accrued interest on reopenings; TIPS indexation. Also, the accepted amount can differ from the offering through add-ons (U-4). **Proxy for gross cash** |
| M_d = private principal maturing on d (approximation) | **Proxy**: Σ(accepted − SOMA-accepted) over all auctions of the maturing CUSIPs | Overstates private holdings where the Fed bought in the secondary market (§4). Ignores private secondary-market transfers. That is irrelevant for redemption cash, which goes to whoever holds the security |
| NS_d = G_d − M_d | **Proxy** for net private cash drained on d | Actual net cash also depends on prices, accrued interest, SOMA rollover mechanics and the TGA. The ex-post DTS figures (U-8) could validate it, but cannot be used as a regressor (published after d) |
| Settlement-related liquidity pressure | **Unobserved (hypothesis)** | Inferred only through the NQ response on d |

## 4. Federal Reserve holdings and QE distortions

| Issue | Effect on M_d (and NS_d) | Handling |
|---|---|---|
| SOMA add-ons at auction (rollover of maturing Fed holdings) | Already removed from G_d if `offering_amt` excludes them (U-3). Removed from M_d via `soma_accepted` (U-4) **only for holdings bought at auction** | Depends on U-3 / U-4 |
| Fed secondary-market purchases (QE: 2010–11, 2012–14, 2020–21; reserve-management bills 2019–20) | The Fed holds part of the maturing securities that it bought *after* issuance. M_d **overstates** private maturing principal, so NS_d is **understated** (too negative) on those maturity days | Robustness excluding QE windows (amendment A-2). The exact window dates are frozen at preregistration from Federal Reserve announcements (needs source S4). The full correction needs NY Fed SOMA holdings by CUSIP (not yet a requested source) |
| SOMA runoff (2017-10 … 2019-09, caps) | Maturing Fed holdings not fully rolled. The Treasury then raises more from the public to repay the Fed, which raises private G_d relative to the private M_d | Captured if G_d and M_d are measured as above. A runoff-period indicator is a secondary covariate |

## 5. Measured vs proxy vs assumption (summary)

| Category | Items |
|---|---|
| **Directly measured (once verified)** | Auction, announcement, issue and maturity **dates**; announced offering amounts (face); accepted amounts (face); SOMA-accepted amounts (if the field exists); NQ 1-minute prices (held) |
| **Proxies** | NS_d as net private cash need; G_d face as cash; M_d as private maturing principal; z_d as relative pressure; the 09:30–11:30 window as the settlement-pressure window |
| **Assumptions** | Announcement before d (U-5); 17:00 ET placeholder (non-binding, §2); records not revised (U-7); settlement concentrated near the open (U-6); replay receipt = source availability (ACI `ASSUMED_AT_SOURCE_AVAILABILITY`); no information effect on d beyond what was priced earlier (tested secondarily via the announcement-day estimate, amendment A-1) |
