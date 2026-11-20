# AR-8: Per-Source Access Sheets (for source-specific approval)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner decision AR-8: "No blanket approval. For each proposed source, first provide … Wait for source-specific approval before accessing it." |
| Status | **No source below has been accessed.** The information comes from public web searches about each source (2026-11-20), not from using the source. Items marked [UNVERIFIED] must be confirmed on the provider's own terms page before approval |
| Network | Each source needs its host on the environment's allowlist. Hosts are listed per sheet. No allowlist change has been requested |

**Priority.** S1 is required by EID6-E1. S2 and S3 serve EID H3 / H5 and ACI-5. The others are later or optional.

## S1. US Treasury Fiscal Data: Treasury Securities Auctions (needed for EID6-E1)

| Item | Detail |
|---|---|
| Provider | U.S. Department of the Treasury, Bureau of the Fiscal Service (Fiscal Data) |
| Exact data requested | Auction records 2010-01-01 … 2021-12-31 for bills, notes, bonds, TIPS and FRNs. Fields: security type and term, CUSIP, announcement date, auction date, issue (settlement) date, maturity date, offering amount, total accepted. Field names to be confirmed in the data dictionary [UNVERIFIED]. **No record dated 2022 or later** |
| Access method | REST API `https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query` (JSON / CSV; paginated). Host: `api.fiscaldata.treasury.gov` |
| Terms / restrictions | US government open data; terms on fiscaldata.treasury.gov [UNVERIFIED wording] |
| Credentials | None required (per third-party documentation; to confirm) |
| Cost / limits | Free. Rate limits [UNVERIFIED] |

## S2. Federal Reserve Bank of New York: reference rates (EID H3)

| Item | Detail |
|---|---|
| Provider | Federal Reserve Bank of New York (Markets Data) |
| Exact data requested | Daily SOFR, SOFR 1st / 99th percentile, EFFR, OBFR, TGCR, BGCR, 2016-03 … 2021-12 (SOFR from 2018-04) |
| Access method | Markets Data API (host `markets.newyorkfed.org`) or CSV download from newyorkfed.org |
| Terms / restrictions | Subject to the NY Fed website Terms of Use, including disclaimers and conditions for EFFR, OBFR, repo rates and SOFR averages (per an API reference copy) [UNVERIFIED current text] |
| Credentials | Not known whether a key is needed [UNVERIFIED] |
| Cost / limits | Free; limits unknown |
| Timestamps | Secured rates ≈ 08:00 ET and unsecured ≈ 09:00 ET, for the prior business day (NY Fed page) |

## S3. FRED / ALFRED API (EID H5; ACI-5 macro vintages)

| Item | Detail |
|---|---|
| Provider | Federal Reserve Bank of St. Louis |
| Exact data requested | DCPF3M (3-month AA financial commercial paper), DTB3 (3-month T-bill), and vintage dates (ALFRED) for those plus the existing CPIAUCSL / PAYEMS / UNRATE, 2010–2021 |
| Access method | REST API `api.stlouisfed.org` (`series/observations`, `series/vintagedates`) |
| Terms / restrictions | FRED API Terms of Use. The key may only be used in accordance with them; terms can change without notice |
| Credentials | **Free API key required** (account; via `request_credential`, never pasted in chat) |
| Cost / limits | Free. Rate limiting exists; third parties report about 120 requests / minute [UNVERIFIED official figure] |

## S4. Federal Reserve Board: H.4.1 and FOMC calendars (EID H5; ACI-5)

| Item | Detail |
|---|---|
| Provider | Board of Governors of the Federal Reserve System |
| Exact data requested | H.4.1 weekly central-bank liquidity swap amounts 2010–2021; FOMC meeting / statement / minutes calendar 2010–2021 (2017–19 already cached in `mr1`) |
| Access method | HTTPS download from `www.federalreserve.gov` (HTML / CSV / Data Download Program) |
| Terms / restrictions | Public domain US government information [UNVERIFIED wording] |
| Credentials | None |
| Cost / limits | Free; limits unknown |

## S5. GDELT Project (ACI-9 news; EID geopolitical context)

| Item | Detail |
|---|---|
| Provider | The GDELT Project |
| Exact data requested | GDELT 2.0 Events (15-minute files) filtered at ingest to finance / macro / geopolitical themes, ≤ 2021-12-31 for historical; forward only after hosting is authorised |
| Access method | HTTPS file download from `data.gdeltproject.org` (not BigQuery, which is billed) |
| Terms / restrictions | Unlimited, unrestricted use including commercial. **Credit to the GDELT Project with a link is required.** GDELT Cloud (a separate commercial service) has different terms and is not proposed |
| Credentials | None |
| Cost / limits | Free; no stated rate limits. Raw volume is large, so the filter is mandatory |

## S6. IMF PortWatch (EID H10)

| Item | Detail |
|---|---|
| Provider | IMF with the University of Oxford (AIS from the UN Global Platform) |
| Exact data requested | Daily chokepoint transit calls and trade-volume estimates (24–28 chokepoints), ≈ 2019 … 2021-12-31 |
| Access method | ArcGIS REST / Hub API (`portwatch.imf.org`, `services9.arcgis.com`); 1,000 records per call (pagination) |
| Terms / restrictions | Free from the IMF under IMF-specific terms (an aggregator labels them "imf-special-terms-viii"); reuse subject to those terms [UNVERIFIED] |
| Credentials | None known |
| Cost / limits | Free. Data are published with a multi-day lag |

## S7. GPSJam (EID H8) — **not recommended for approval now**

| Item | Detail |
|---|---|
| Provider | GPSJam (independent), derived from ADS-B Exchange / airplanes.live data |
| Exact data requested | Daily interference maps / CSV |
| Access method | Website files (`gpsjam.org`) |
| Terms / restrictions | No GPSJam licence found. The upstream ADS-B Exchange data policy requires a commercial licence for any use by a commercial entity and restricts redistribution and derivatives [applicability UNVERIFIED] |
| Credentials | None for viewing |
| Cost / limits | Unknown |
| Note | History starts about 2022-02, **entirely inside the protected period**, so it is forward-only. Licensing is unclear |

## S8. ENTSO-E Transparency Platform (EID H7) — low priority

| Item | Detail |
|---|---|
| Provider | ENTSO-E |
| Exact data requested | Imbalance prices and total imbalance volumes (selected bidding zones), 2015–2021 |
| Access method | REST API (`web-api.tp.entsoe.eu`; IEC 62325 XML) |
| Terms / restrictions | ENTSO-E Transparency Platform terms [UNVERIFIED] |
| Credentials | **Free security token** (registration plus email request) |
| Cost / limits | Free; limits [UNVERIFIED] |

## Decision table for the owner

| Sheet | Purpose | Approve now? |
|---|---|---|
| S1 Fiscal Data auctions | EID6-E1 dose variable | [ ] |
| S2 NY Fed reference rates | EID H3 | [ ] |
| S3 FRED / ALFRED (free key) | EID H5; ACI-5 | [ ] |
| S4 Federal Reserve Board | EID H5; ACI-5 | [ ] |
| S5 GDELT | ACI-9 | [ ] |
| S6 IMF PortWatch | EID H10 | [ ] |
| S7 GPSJam | EID H8 (forward-only; licence unclear) | Not recommended now |
| S8 ENTSO-E (token) | EID H7 | [ ] |
