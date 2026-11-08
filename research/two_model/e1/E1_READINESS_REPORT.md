# E1 Readiness Report — zero out-of-pocket (2026-11-08)

**Status: QUOTED, NOT REQUESTED.** No billable Databento endpoint has been called. `fetch.py` refuses to run without
an owner approval file. Holdout locked; preregistration unchanged (window rules clarified pre-data in
`E1_SPEC_v1_1.md`).

## 1. Access (verified)

* Network: `hist.databento.com` (API) and `databento.com` (docs) added to this environment's allowlist.
* Auth: proxy-injected HTTP Basic (API key as username). Free metadata calls return HTTP 200.
  The owner reported the account password was entered in the password field. Databento ignores that field, but it is
  stored and sent; clearing it is recommended.

## 2. Schema verification (official docs + live metadata)

| Requirement | Evidence | Status |
|---|---|---|
| Aggressor side per trade | `tbbo`/`mbp-1` `side`: B = buy aggressor, A = sell aggressor, N = none. CME implied trades may be N | ✓ (N share measured in pilot) |
| Displayed size **before** each trade | TBBO = "BBO immediately before the effect of each trade". TBBO is derived from MBP-1 by keeping action = T | ✓ (semantics checked in pilot) |
| Top-of-book replenishment (bonus) | MBP-1 carries every top-of-book update | ✓ (`mbp-1` only) |
| Coverage of DEV/VAL | `GLBX.MDP3` `tbbo`/`mbp-1` from 2010-06-06; `mbo` from 2017-05-21 | ✓ |
| Front-month mapping | `NQ.c.0` (calendar) rolls at expiry, inside Aurum's roll-exclusion window | ✓ (price alignment with LSE checked in pilot) |

## 3. Official cost quotes (`metadata.get_cost`, free; windows aligned outward to 10-minute boundaries → upper bound)

Unit prices (`list_unit_prices`, historical): **tbbo $28.00/GB, trades $28.00/GB, mbp-1 $1.80/GB, mbo $1.80/GB,
mbp-10 $0.50/GB.**

| Request | Windows | `mbp-1` | `tbbo` |
|---|---|---|---|
| Full E1 (DEV+VAL, 4,959 signals, 864 sessions) | 2,171 | **$94.50** (56.37 GB) | $104.76 (4.02 GB) |
| DEV only | — | $48.39 | $59.79 |
| VAL only | — | $46.11 | $44.97 |
| **Pilot** (P-A: 26 windows in the 12 sessions with held LSE ticks; P-B: 40 seeded random DEV windows) | 66 | **$2.51** (1.50 GB) | $3.24 (0.12 GB) |

Cost by year (mbp-1): 2017 $3.89 · 2018 $8.58 · 2019 $9.64 · 2020 $10.13 · 2021 $16.15 · 2022 $23.38 · 2023 $22.73.

**Recommendation: `mbp-1`.** It is cheaper than `tbbo` and a superset of it. The full E1 at **$94.50**
(pilot windows are skipped in the full run, so pilot + full = $94.50 total) leaves ~$30 of a fresh $125 credit as
margin.

## 4. Licensing, exchange and access charges

* Databento's licensing docs say venue license fees apply to real-time/intraday data from the **last 24 hours**
  (display, non-display, distribution). The E1 data is 2017–2023 historical, billed only per GB.
  No venue license fee is shown for it. **Residual risk:** this was read from Databento's general licensing guide,
  not a CME-specific historical statement. Confirm in the portal that the data request shows no license line item.
* No subscription is needed for usage-based historical data. A card is required on the account; credits are applied
  before any charge.
* Redistribution: raw vendor data will not be committed to git (only derived features and statistics).

## 5. Credit balance — NOT verifiable via API

The remaining credit is shown only on the portal **Billing** page. Credits are $125 per team, expire **6 months after
signup**, and apply automatically. **The owner must read the balance and its expiry date before approval.**

## 6. Pilot (smallest scientifically useful), outcome-blind

Measures only: side-N share; pre-trade BBO semantics; NQ.c.0 vs LSE 1m price alignment; free-tape tick-rule
accuracy vs exchange aggressor (F0, P-A); AR/PEN/LASTMIN distributions and **absorption prevalence** (P-B, for the
frozen 5–95% rule). No exit, return or outcome is computed. Quote: **$2.51**.

If the confirmed balance is below $94.50 + margin, the smallest scientifically useful split is **DEV only ($48.39)**
for a development-stage result, with VAL ($46.11) when credits allow. A result from DEV alone cannot pass G3.

## 7. Remaining risks

1. **Credit balance/expiry unknown** until read from the portal (blocking).
2. **Overage protection:** Databento's spend-limit doc page returned 404. Check the portal billing settings for a
   monthly limit. The code-level caps in `fetch.py` (re-quote ≤ approved cap) are the enforced guard here.
3. **Ephemeral container:** streamed data is re-billed if lost. Mitigation: per-window files kept on local disk and
   never re-requested (resumable), with features extracted immediately. Batch jobs (free re-download for 30 days)
   are an alternative for the full run.
4. **Disk:** mbp-1 full = 56 GB uncompressed vs ~30 GB free. Mitigation: zstd-compressed DBN on disk, process per
   window, then keep only trades + features.
5. **Quote vs bill:** billing is on actual bytes sent; aligned-window quotes are an upper bound.
6. **Implied trades with side N** reduce usable signed volume (measured in the pilot).

## 8. Approval needed (owner)

Approve the **pilot: GLBX.MDP3 `mbp-1`, `NQ.c.0`, the 66 windows in `e1_pilot_windows.csv`
(SHA-256 `e6196231…73d9df`), cap $2.60**, after confirming in the portal that the credit balance is ≥ $97 and not
expiring. The full run ($94.50, cap $95.00) would be a separate approval after the pilot report.
