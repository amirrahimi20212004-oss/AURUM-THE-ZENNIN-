# /docs/39-real-data-readiness-blockers.md

# Project Aurum — Real-Data Readiness: Unresolved Blockers

| Field | Value |
|---|---|
| Document ID | DOC-39 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 23, direct task instruction |
| Not a `docs/05` §8 checklist item | See `docs/36` §1's identical note. |

This document does not create a second blocker register — `docs/01` §7's `B-01`…`B-14` table remains the single source of truth. This is the Milestone 23-specific disclosure the brief itself requires: exactly what, concretely, stands between "the certification framework exists" and "a genuinely real-market dataset has been certified", cross-referenced to that register.

---

## 1. The Core Blocker: No Vendor Credential Exists (B-01)

Re-verified this milestone, not assumed stale: `env | grep -i "API_KEY"` and a repository-wide `.env` search turned up **zero credentials for any market-data vendor** in this environment. This is unchanged since Milestone 7's `docs/28` research and Milestone 15's activation-readiness work — no new account has been created, no new key has been issued, and this milestone's own operating rules explicitly prohibited inventing one.

**What this concretely blocks**: every step in `docs/38`'s operator guide works end to end today with `SOURCE_ORIGIN=sample`. The identical command with `SOURCE_ORIGIN=real_market` would run exactly the same code path — but there is no real vendor file to point `FILE=` at, because nothing in this environment can fetch one.

## 2. What Is Actually Known About Candidate Vendors (B-01, informed not resolved)

Per `docs/06` and `docs/28` (unchanged by this milestone):

- **OANDA** (recommended primary): confirmed string-encoded (never-float) wire prices, confirmed base URLs (`api-fxpractice.oanda.com`/`api-fxtrade.oanda.com`), confirmed candle endpoint shape (`GET /v3/instruments/{instrument}/candles`), confirmed granularity vocabulary, confirmed `BASE_QUOTE` symbol convention (used directly in `instrument_templates.py`'s `provider_symbol_map`, disclosed there as unverified against a live connection). A free demo account is reportedly available but has not been created in this environment — creating a real external account on the user's behalf is outside what any milestone to date has been authorized to do without explicit confirmation.
- **Twelve Data** (recommended failover): confirmed string-encoded prices, confirmed free `demo` API key existence, confirmed `XAU/USD` catalog listing. Same "not actually connected" status as OANDA.
- **London Strategic Edge**: still genuinely blocked per `docs/06`'s original findings, reconfirmed in Milestone 6 — no published base URL/endpoint, no wire-format example, and (Milestone 6's own new finding) the vendor's confirmed commodities symbol is `GC` (a COT/futures product), not necessarily the same product as a spot `XAU/USD` candle feed at all.
- Five other candidates (Massive.com/Polygon.io, Finnhub, dxFeed, Databento, MetaTrader 5) were researched in `docs/28` and remain either boundary-adapter-only or explicitly excluded — see that document §7-9 for the per-vendor reasoning, unchanged by this milestone.

## 3. What This Milestone Deliberately Did Not Attempt

- **No account was created, no key was requested, no unofficial/scraped data source was used.** The brief's own operating rule ("do not silently select a vendor, invent credentials, download unofficial data") was followed exactly.
- **No daily-boundary convention was invented for the live pipeline.** `dataset_contract.DATASET_TIMEFRAME_SECONDS["1d"]`'s UTC-midnight convention is a separate, disclosed, provisional rule scoped only to historical-import/certification code (`docs/36` §9) — it does not touch `marketdata.adapters.base.SUPPORTED_TIMEFRAMES`, which still excludes `"D"` pending B-01/B-09.
- **No session/weekend-closure calendar was invented.** The weekend-anomaly detection rule (Sat 00:00–Sun 21:00 UTC) is explicitly disclosed as mechanical and provisional, not a confirmed session calendar (B-08 remains exactly as open as before this milestone).
- **No instrument fact was presented as confirmed when it wasn't.** Every Version-1 instrument template's vendor-dependent field (price precision, tick size, trading timezone, session calendar, weekend rule, DST behaviour, volume semantics, bid/ask availability) is `None` and flagged `requires_provider_verification=True` (`docs/36` §4).

## 4. What Would Need to Change First

To certify a genuine `source_origin="real_market"` dataset, in order:

1. A real account and API credential for one confirmed-viable vendor (OANDA or Twelve Data) must actually be obtained — a step this project has never been authorized to take unilaterally.
2. `apps/core/scripts/inspect_provider_raw_response.py` (Milestone 15) should be run by hand against that vendor's real candle endpoint, and its output checked with `marketdata.providers.activation.assert_wire_value_is_exact_decimal_string`/`assert_wire_timestamp_is_unambiguous_utc` — confirming the ADR-0003-critical wire-format question for real.
3. The vendor's actual response should be reshaped into this milestone's CSV schema (`docs/38` §2) — a real, disclosed data-transformation step, not an automated adapter (no such adapter exists for historical file certification; only the live `HistoricalMarketDataAdapter` path has vendor adapters, and this capability is deliberately separate from that path, ADR-0023).
4. The resulting file should be imported with `SOURCE_ORIGIN=real_market` and inspected honestly: if it certifies `CERTIFIED`/`CERTIFIED_WITH_WARNINGS`, it becomes the first dataset ever eligible to pass `assert_dataset_promotable_for_research`. If it does not, the certification reasons are the actual, mechanical basis for the vendor's data quality — not a guess.
5. Every instrument-metadata field still marked `requires_provider_verification=True` should be updated to a new, confirmed `metadata_version` — never by editing the `v1-unverified` row in place (insert-only).

## 5. Traceability to `docs/01` §7

| Blocker | Status after this milestone |
|---|---|
| B-01 (confirmed data vendor) | Further informed (a complete, working certification framework now exists to *receive* real data the moment a vendor connection exists), not resolved |
| B-02 (confirmed history depth purchasable) | Untouched — no purchase has been made or investigated this milestone |
| B-03 (spread/bid-ask availability) | Untouched for the live pipeline; this milestone's `PriceQuad` bid/ask fields exist and are exercised end to end against sample data only |
| B-08 (session definition) | Further informed by this milestone's disclosed, provisional weekend-closure rule; not resolved |
| B-09 (backtest fill model / daily boundary) | Further informed by this milestone's disclosed, provisional UTC-midnight daily convention for historical import only; not resolved for the live pipeline |

No blocker in `docs/01` §7 is resolved by this milestone. See the Milestone 23 completion report for the full, brutally honest accounting.
