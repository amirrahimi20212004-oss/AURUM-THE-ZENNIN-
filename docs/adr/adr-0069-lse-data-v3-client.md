# ADR-0069 — London Strategic Edge Data 3.0 client (`download.londonstrategicedge.com/v3`)

| Field | Value |
|---|---|
| ADR ID | ADR-0069 |
| Status | **Approved** — additive; the retired `/vault` code is left in place, unchanged |
| Date | 2026-10-27 |
| Creates | `aurum_core.marketdata.lse_v3`; `apps/core/scripts/lse_v3_sync.py`; `tests/test_marketdata_lse_v3.py` |
| Concerns | ADR-0024 (LSE vendor, XAU/USD 3-decimal correction); docs/84 §5.1 (410 on `/vault`); docs/86 (activation runbook) |

## Context

Every `/vault`, `/iso` and `/v1` path that `dataset_vendor_lse` and
`adapters.london_strategic_edge` call answers 410 Gone (2026-10-25). The
vendor's published reference for `lse-data` 3.0 (`docs/api.md`, linked from
PyPI) moves historical data to `https://download.londonstrategicedge.com/v3`:
the key in an `X-API-Key` header; candles exported as CSV/Parquet via
`/v3/export`, small requests answered at once (200, `x-checksum-sha256`),
large ones as 24-hour jobs (202 → `/v3/jobs/{id}` → `/file`); refusals
with codes (`key-unknown`, `plan-required`, `history-limit`, ...).
Forex and commodities serve candles only on included markets (no
trades/quotes); quotes, trades and book are paid feeds (`cme`, `nasdaq`).

## Decision

1. A new, stdlib-only client (`lse_v3`) implementing that protocol, read
   from the reference text and the vendor client's source (never imported
   or executed): header-only key, no redirects, same-origin download
   addresses only, size and SHA-256 checks, vendor codes mapped to owner
   actions. Read-only: it cannot buy, subscribe or create keys.
2. A bridge script (`lse_v3_sync.py`), like `strategy_lab_export.py`:
   `diagnose` (key source by name only, health, usage/plan, markets,
   instrument search) and `sync` (yearly exports kept raw and unchanged,
   one immutable, dated Strategy Lab dataset per timeframe with a
   `real_market` manifest and an audit).
3. Symbols are resolved from `/v3/pairs` and passed explicitly; never
   guessed (forex codes are `EUR_USD`, not `EUR/USD`).
4. No volume is claimed (undocumented meaning on forex/commodities; kept in
   the raw files). ADR-0024's XAU/USD rounding applies only when every
   value beyond 3 decimals is float noise within 1e-9 of a tick; otherwise
   the sync stops. Applied corrections are recorded in the manifest.
5. The governed Aurum store (`dataset_certification`, `MarketView`) is not
   switched to v3 in this ADR: that needs the certification pipeline's own
   tests against real v3 responses first. Until then the lab reads v3 data
   directly, and the old adapters keep their 410 behaviour.

## Consequences

- Real data can reach the lab without the manual Postgres export, as soon
  as the host is reachable and the key is valid.
- The vendor's intraday timestamp timezone is documented as UTC for query
  bounds and daily bars; candles are written with an explicit `+00:00`, and
  the audit's grid-alignment and New York break checks would expose an
  offset.
- Not yet verified against the live server: response field names of
  `/v3/usage`, `/v3/pairs`, `/v3/estimate` beyond those the reference
  states. `diagnose` prints them raw (minus any key field) on first contact.
