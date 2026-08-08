# /docs/06-market-data-vendor-decision.md

# Project Aurum — Market Data Vendor Decision Record

| Field | Value |
|---|---|
| Document ID | DOC-06 |
| Status | APPROVED-DRAFT — **London Strategic Edge formally confirmed as Aurum's selected primary Version-1 provider** (Milestone 64, see §13); B-01 materially resolved for historical/dataset-certification import (Milestone 23/ADR-0024, see §12); live/streaming integration still NOT implemented |
| Version | 0.2.0 |
| Resolves | B-01 (partially — see §8 acceptance steps for what remains), informs B-02, B-03 |
| Written | 2026-07-11, during Milestone 3, as the pre-milestone blocker-resolution item its task required |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), PD-xx (DOC-01 §4), ADR-0003 (numeric determinism), docs/04 §2 (vendor adapter contract), `marketdata.adapters` (Milestone 2 implementation).

---

## 1. Purpose

DOC-01 §7 B-01 ("Confirmed data vendor — live + historical XAU/USD; licensing") has blocked Phase 2 exit criteria since the roadmap was written. Milestone 2 built the vendor-neutral adapter architecture and a boundary-only `LondonStrategicEdgeAdapter` stub, explicitly deferring the vendor-confirmation question to this document. This document performs that evaluation, states plainly what is and is not verifiable without credentials, and resolves B-01 to the extent the evidence permits — no further, and no fabrication to close the gap artificially.

## 2. The Naming Collision (resolve first, before any evaluation)

Two entirely unrelated things share the phrase "London Strategic Edge" in this project's own history, and conflating them would corrupt this record:

1. **PD-08** (`docs/01-vision-and-scope.md` §4): *"'London Strategic Edge' concept — Provisional only — not confirmed; nothing may depend on it."* Cross-referenced in `docs/14-strategy-trend-pullback.md` §14: *"no session filter (any London/NY-open bias — including the provisional 'London Strategic Edge', PD-08 — must arrive as evidence through validation, not assumption)."* **This is a trading-bias hypothesis** — an unconfirmed idea that price action around the London session open carries some exploitable directional tendency. It is a strategy-research concept, epistemic tier [H] in DOC-16 terms, and PD-08's "nothing may depend on it" is about **not assuming a session-open trading edge**, not about a data vendor.
2. **The market-data vendor** evaluated in this document: `londonstrategicedge.com`, a real, independently operated market-data platform with a public REST/WebSocket API and an MIT-licensed Python client (`lse-data` on PyPI). This is the "intended v1 provider" this document's task explicitly names.

These are unrelated by subject matter (a trading hypothesis vs. a data vendor) and unrelated by evidence (PD-08 has zero supporting research; the vendor is a real, verifiable company). The coincidence is almost certainly just that: a company trading under a name that also describes a folk-hypothesis about the London session. **This document does not resolve or touch PD-08.** PD-08 remains exactly as recorded — an unconfirmed trading-bias concept that "nothing may depend on it" — and any future strategy spec citing a London-open effect must still earn that citation through DOC-15 registration and validation, never by pointing at this vendor's name as if it were evidence.

**Recommendation to the documentation owner:** rename PD-08's label (e.g., to "session-open directional bias hypothesis") to remove the string collision entirely. Left as-is only because renaming an existing PD entry is a documentation-governance decision this milestone's author should not make unilaterally without confirming the rename doesn't break any existing cross-reference silently.

## 3. Vendor Overview (what is publicly confirmable, no credentials required)

Source: `londonstrategicedge.com` (landing/data/API-documentation pages) and the `lse-data` PyPI package (MIT license, published by London Strategic Edge), independently verified during this and the prior milestone's research — not asserted from training-data memory.

- **What it is**: a market-data platform ("Open Market Data and API") publishing REST + WebSocket access to a claimed 133 billion ticks across ~118,000 datasets: stocks, options (with greeks), forex, crypto, futures, ETFs, commodities, indices, government bond yields, and macro-economic series for 100+ countries.
- **Coverage breadth stated**: 3,979 stocks with tick history, options prints across 3,186 US underlyings, 62 currency pairs, 58 cryptocurrencies, 54 futures, 25 ETFs, **23 commodities**, 19 indices, 202 government bond yield series, 14,640 macro series.
- **Historical depth stated (by asset class, not instrument-specific)**: "US stocks back to 2003, FX to 2009, crypto to 2017, options prints to 2014, and 14,000+ economics series, some reaching back over a century." **No commodities-specific depth figure is published anywhere found** — XAU/USD's actual available history is not stated (see §5).
- **Access tier**: one free API key; free tier permits "10 databank downloads per hour at up to 1,000,000 rows each," plus REST API and live WebSocket access. No paid-tier details are published anywhere found (existence, price, or what it adds).
- **Client library**: `lse-data` (PyPI, MIT license): `from lse import LSE; client = LSE(api_key=...)`. Confirmed real methods/behaviour from its README: `client.stream(symbols)` (live ticks over WebSocket), `client.candles(symbol, resolution, start=...)` (OHLCV), `client.history(symbol)` (raw tick tape, whole-range pull), symbol format `"XAU/USD"`-style (slash-separated, confirmed via `"BTC/USD"`, `"EUR/USD"` examples), resolutions **"1s, 5s, 15s, 30s, 1m, 3m, 5m, 15m, 30m, 1h, 4h, 1d, 1w, 1mo"** (14 — matches the site's "fourteen resolutions" claim independently, a useful cross-check), tick object fields `symbol, price, bid, ask, volume, timestamp (ISO 8601), name, replay`, errors raised as `LSEError` with `.status`/`.message`, pagination via `start`/`end` windowing or `history()` for a full pull, and a `GET /vault/usage` endpoint mentioned in prose for checking quota (no host/scheme given).

## 4. Required Credentials

- **One API key** signs every call (`LSE(api_key=...)` or `LSE_API_KEY` environment variable). Obtained via a free signup at `londonstrategicedge.com/data`.
- No credential of any kind is available in this implementation environment. Every statement below about "what the API actually returns" is therefore unverified — see §5.

## 5. What Cannot Be Verified Without Credentials (stated exactly, per this document's mandate)

Even with an API key in hand, the following are **not resolvable from public documentation alone** and would need live testing:

1. **Base URL and REST endpoint paths.** No page found publishes them. The only concrete path fragment anywhere is `/vault/usage`, with no scheme/host. The `lse-data` SDK presumably knows its own base URL internally, but that is SDK-internal, not documented API surface a hand-rolled HTTP client could target without either using the SDK itself or reverse-engineering it from its source (not attempted — reverse-engineering an undisclosed API surface from decompiled/read SDK source and calling it "documented" would be exactly the fabrication this milestone prohibits).
2. **Response JSON schema and field-level types for candles specifically.** The README states candles return "OHLCV format" and describes tick fields precisely, but never shows a literal example JSON payload for a candle response. Field names (`open`/`o`, `high`/`h`, etc.), presence/absence of a sequence number, and — critically —
3. **Wire-level numeric precision.** Whether prices arrive as JSON numbers (parsed to native float by any standard JSON decoder), decimal strings, or something else is not stated anywhere public. This is the single most consequential unknown for Aurum: ADR-0003 requires exact, never-float price representation. If the vendor's wire format is a bare JSON number, a naive client integration would silently violate ADR-0003 the moment `json.loads` parses it. This can only be resolved by inspecting a real raw HTTP response body with valid credentials — not by reading documentation, because the documentation doesn't say.
4. **Whether XAU/USD specifically is covered, at what resolutions, and how far back.** The site advertises "23 commodities" generically; gold is not named as an example anywhere found. The `symbol_format_example` used throughout Aurum's adapter code (`"XAU/USD"`) is an assumption based on the confirmed pattern for other instruments (`"BTC/USD"`, `"EUR/USD"`), not a confirmed gold-specific example.
5. **Rate limits beyond the free tier's stated 10 downloads/hour, 1M rows/download.** No per-second/per-minute REST call rate is published; no WebSocket connection/subscription limits are published; no paid-tier rate schedule is published (existence of a paid tier itself is unconfirmed).
6. **Whether ticks are genuinely available for XAU/USD**, as opposed to only OHLCV bars. The README shows tick examples for `"BTC/USD"`/`"EUR/USD"`-class instruments and states coverage spans forex and commodities together, but no example ties tick availability to commodities specifically.
7. **SLA, uptime, support channel, and licensing terms for redistribution/commercial use** of downloaded data — not published anywhere found. "Free" is stated; the terms attached to that word are not.
8. **Historical daily-candle boundary convention** (00:00 UTC vs. NY 5pm vs. some other cutover) — not published for any instrument. This is exactly the gap `docs/04` §5 flagged as depending on "vendor convention." Aurum has separately adopted its own internal convention for this (`docs/07-sessions-and-time.md` §9), which may or may not match whatever this vendor actually does internally — reconciliation requires the same live verification as items above.

## 6. Symbols, Timeframes, Timestamp Semantics, Pricing Precision, Rate Limits, Historical Depth — Summary Table

| Attribute | Status | Value / finding |
|---|---|---|
| Symbol format | Confirmed (by pattern, not gold-specific example) | Slash-separated, e.g. `"BTC/USD"`, `"EUR/USD"` → assumed `"XAU/USD"` for gold |
| Timeframes/resolutions | Confirmed | `1s, 5s, 15s, 30s, 1m, 3m, 5m, 15m, 30m, 1h, 4h, 1d, 1w, 1mo` (14) |
| Tick fields | Confirmed | `symbol, price, bid, ask, volume, timestamp (ISO 8601), name, replay` |
| Timestamp format | Confirmed (string format only) | ISO 8601 string; UTC vs. offset-carrying not shown in any example; must be verified live |
| Pricing precision (wire format) | **Not verifiable without credentials** | Unknown whether numeric JSON or decimal string (§5.3) — the ADR-0003-critical unknown |
| Rate limits (free tier) | Confirmed | 10 databank downloads/hour, ≤1,000,000 rows/download |
| Rate limits (REST/WebSocket call cadence) | Not published | Unknown |
| Historical depth (asset-class general) | Confirmed | FX "to 2009"; no commodities-specific figure |
| Historical depth (XAU/USD specific) | **Not published** | Unknown |
| XAU/USD coverage at all | **Not published** | Assumed present ("23 commodities" claimed) but not demonstrated |
| Authentication | Confirmed | Single API key, constructor arg or `LSE_API_KEY` env var |
| Base URL / REST paths | **Not published** | Unknown — SDK-internal only |
| Licensing / redistribution terms | Not published | Unknown |

## 7. Adapter Architecture Consequence (already implemented, unchanged by this document)

Per docs/04 §2 (vendor adapter contract) and PD-09 ("vendor adapter must be replaceable behind a stable interface"), Aurum's core never depends on this vendor directly. `marketdata.adapters.HistoricalMarketDataAdapter` is the only interface the rest of the system consumes; `LondonStrategicEdgeAdapter` (Milestone 2) implements that interface, declares capabilities sourced from §6 above, and **every data-fetching method raises `VendorAdapterUnavailableError` rather than guessing an endpoint or a payload shape** — this document's findings are exactly why that adapter is structured that way, and change nothing about that design. `FixtureFileAdapter` remains the only adapter any test or ingestion path actually exercises. This document does not propose changing that.

**Explicit prohibition, restated for this document's own scope:** nothing in this record may be read as license to hardcode a guessed base URL, guessed endpoint path, or guessed response schema into `LondonStrategicEdgeAdapter` or anywhere else. Where §5 says "not verifiable without credentials," the correct engineering response is exactly what Milestone 2 already did — build the boundary, fail closed and explicitly, wait for real verification.

## 8. B-01 Resolution

**Partially resolved.** Specifically:

- **RESOLVED**: London Strategic Edge is confirmed as a real, operating market-data vendor (not a fabrication, not confused with PD-08), with a public API and an official, MIT-licensed Python client. It is designated **Aurum's intended v1 provider candidate** — the vendor the project will attempt to integrate first when the acceptance steps below are satisfied. This is a real narrowing of B-01 (from "no vendor identified" to "one specific, named, real vendor with a credible integration path"), and directly informs PD-06/PD-07 (source resolution: the vendor's own resolution list, §6, is now a known constraint rather than an unknown).
- **NOT RESOLVED**: B-01 cannot be marked fully closed because "confirmed" per DOC-01 §7's own definition ("Confirmed data vendor — live + historical XAU/USD; licensing") requires knowing that XAU/USD is actually served, at what depth, under what license, and — the hard architectural gate — with what numeric precision on the wire. None of those four are answerable from public documentation (§5 items 3, 4, 7, plus the base-URL gap that blocks even attempting to answer them).

### Acceptance steps to fully resolve B-01 (explicit, actionable, none require guessing)

1. Obtain a free API key (`londonstrategicedge.com/data`) and configure it via `AURUM_MARKETDATA_LSE_API_KEY` (already wired, Milestone 2).
2. Using the official `lse-data` SDK (not a hand-rolled client against a guessed endpoint), request `candles("XAU/USD", "1d", start=...)` for a short recent window and **inspect the raw HTTP response body** (not just the SDK's parsed objects) to determine: (a) does XAU/USD resolve at all; (b) exact field names; (c) whether price fields are JSON numbers or strings on the wire.
3. If prices arrive as decimal strings (or the raw bytes can be intercepted before any float-parsing layer): implement `LondonStrategicEdgeAdapter.fetch_historical_bars` for real, parsing via `Price.from_str`-compatible logic, never touching a parsed float. If prices arrive only as JSON numbers with no accompanying exact-string field: **this blocks direct integration** under ADR-0003 as currently written; escalate as a new blocker (a possible resolution would be a documented, explicitly-flagged precision-loss acceptance for this one vendor, which requires its own ADR amendment — not silently done here).
4. Query `GET /vault/usage`-equivalent (via the SDK) to determine actual observed rate limits and confirm the 10/hour, 1M-row figures published are accurate and sufficient for the preferred research depth (PD-04: 2018-01-01 onward).
5. Confirm actual XAU/USD historical depth by requesting the earliest available data and recording the true start date — update PD-04/PD-05 confidence accordingly.
6. Record the vendor's actual daily-bar boundary convention (if daily bars are used) and reconcile against `docs/07-sessions-and-time.md` §9's Aurum-internal convention; amend either document if they conflict.
7. Only after steps 2–6 succeed: flip `LondonStrategicEdgeAdapter`'s capability declaration and implement its data-fetching methods for real, with contract tests proving schema-identical L0 output versus `FixtureFileAdapter` (the Milestone 2 roadmap exit criterion). Until then, the adapter remains boundary-only by design, not by oversight.

## 9. Consequences

- DOC-01 §7 B-01 is updated: "vendor identity" sub-question resolved (this document); "confirmed... licensing" sub-question remains open pending §8's acceptance steps.
- PD-06/PD-07 (source resolution) gain a concrete constraint: if London Strategic Edge is used, the finest available resolution is `1s` per §6 (pending XAU/USD-specific confirmation) — finer than PD-06's "tick or 1-second" preference would need the vendor's raw tick feed, whose commodities coverage is unconfirmed (§5.6).
- No code changes result from this document. `marketdata.adapters.london_strategic_edge` remains exactly as Milestone 2 built it; this document is the evaluation Milestone 2 deferred, not a trigger for new adapter work.
- PD-08 is explicitly untouched (§2) — a rename recommendation is recorded, not executed.

## 10. Acceptance Criteria for This Document

- [x] AC-06-1: London Strategic Edge evaluated as the intended v1 provider, with confirmed vs. unconfirmed facts separated explicitly (§3–§6).
- [x] AC-06-2: The PD-08 naming collision is documented and distinguished; PD-08 itself is not modified (§2).
- [x] AC-06-3: Every item in §5 states plainly that it cannot be verified without credentials — no guessed endpoint or response schema appears anywhere in this document.
- [x] AC-06-4: The provider-neutral adapter architecture (docs/04 §2, PD-09) is restated as unchanged and binding (§7).
- [x] AC-06-5: B-01 is resolved only to the extent evidence permits, with explicit, actionable acceptance steps for the remainder (§8) rather than a forced full closure.

## 11. Milestone 6 Re-Verification Addendum (2026-07-11)

Milestone 6's task required re-verifying this vendor with actual live web research (not relying on this document's prior findings as still-current) before attempting real adapter activation. Findings:

- `londonstrategicedge.com`, `pypi.org/project/lse-data`, and `github.com/londonstrategicedge/lse-data` are all genuinely reachable, real pages — §3's original evaluation is reconfirmed, not merely repeated.
- The `lse-data` README (fetched live) discloses concrete method signatures beyond what §3 originally recorded: `candles(symbol, timeframe, start=None, end=None, limit=None, order=None)`, `history(symbol, timeframe=None, start=None)` (bulk Parquet/DataFrame export with resume), `stream`/`stream_async`/`subscribe`/`unsubscribe`/`connect` (WebSocket), `catalog(category=None)` (22,000+ instrument listing), `dataset`/`economics`/`series`/`economic_calendar`/`insider_trades`/`dividends`/`splits`/`cot`/`financial_reports`/`company_profiles`/`fundamentals`/`bond_yields`, an options surface, and a CLI (`lse auth <key>`, `lse stream <symbols>`). None of this changes §5's core findings below.
- §5's items 1–3 (base URL, response JSON schema, wire-level numeric precision) remain **exactly as unconfirmed** as originally recorded — re-verified as still-true, not assumed stale.
- **New, more specific finding on §5 item 4** (XAU/USD coverage): the README's only confirmed commodities symbol example is `"GC"` (gold, via the `cot()` Commitment-of-Traders endpoint) — never `"XAU/USD"`. §5.4 previously stated gold-specific coverage was simply unconfirmed; it is now additionally clear that the one confirmed gold-adjacent symbol convention (`"GC"`, futures/COT-positioning-shaped) is not evidence that a forex-pair-style spot/candle symbol (`"XAU/USD"`) is served at all — these could be different products entirely. `marketdata.adapters.london_strategic_edge`'s `symbol_format_example="XAU/USD"` is flagged in its own module docstring as this specifically unconfirmed assumption, not fabricated but not verified either.
- No API key exists in this milestone's environment (§4 unchanged); this milestone did not attempt to create one, since signing up for a real third-party account is an action with real-world consequences outside what "verify the vendor" authorizes without explicit confirmation.

**B-01 resolution status is unchanged by this addendum**: still partially resolved per §8, for the same reasons §8 already states. §8's acceptance steps remain the exact path to full resolution; none of them were completed this milestone (no credentials available). `marketdata.reconciliation` (new, Milestone 6) is unrelated to vendor confirmation — it is cross-source comparison infrastructure usable once a second real source exists, built and tested against the existing adapter-neutral `HistoricalBar` shape.

## 12. Milestone 23 (LSE Adapter) Addendum — §8's Acceptance Steps Actually Completed (ADR-0024)

The user supplied a live LSE API key directly and authorized a read-only, human-directed investigation, followed by an explicit instruction to build a real adapter. **This is the first time §8's acceptance steps have actually been executed against the live service**, not merely planned:

- §5 item 1 (base URL): confirmed — `https://api.londonstrategicedge.com/vault` (REST), `wss://data-ws.londonstrategicedge.com` (WebSocket, not connected to).
- §5 item 2 (response JSON schema): confirmed by direct inspection of raw HTTP response bytes (`{"ts", "symbol", "open", "high", "low", "close", "volume"}` for `/vault/candles`).
- §5 item 3 (wire-level numeric precision): confirmed, and **not the answer hoped for** — prices arrive as JSON numbers, not decimal strings, and `XAU/USD` specifically carries visible IEEE-754 float round-trip noise on ~13-25% of values at every timeframe tested (every other instrument tested was clean). A live raw-tick Parquet export proved the noise is introduced by this vendor's own server-side candle aggregation, not present in the underlying tick tape, and that every noisy value rounds unambiguously to an exact 3-decimal-place value. See ADR-0024 for the complete investigation and the resulting `dataset_vendor_lse.py` adapter (Milestone 23's dataset-certification pipeline, **not** this document's `HistoricalMarketDataAdapter`/L0-L1-L2 path — that path and its own §7 architecture remain entirely unchanged).
- **§5 item 4 (XAU/USD coverage) is resolved, and resolved favourably**: `XAU/USD` is confirmed as a genuine spot commodity candle dataset on this vendor (via its own `/vault/catalog` listing), not the `GC` COT-only product §11 worried about. `marketdata.adapters.london_strategic_edge`'s own `symbol_format_example="XAU/USD"` assumption is now independently corroborated for this vendor, though that module itself remains untouched, adapter-boundary-only, for the live pipeline.

**B-01 is materially, though not fully, resolved for Version-1 historical-candle import as of this addendum** (`docs/39` carries the authoritative, current disclosure). It is not closed: no live/streaming integration exists, this vendor's volume semantics remain undocumented, and the investigation's own sample was one ~3-month window for one instrument — not an exhaustive, all-history guarantee.

## 13. Milestone 64 (Vendor Decision Formalization) Addendum (2026-08-06)

ROADMAP.md's M64 task is a business-decision/documentation milestone: formally document and validate Aurum's existing choice of London Strategic Edge (LSE), not reopen vendor selection. No new vendor investigation was performed for this addendum — every fact below is a consolidation of §1–§12 and ADR-0024/`docs/39`, cross-referenced, not re-derived. This addendum does not amend any prior section; it adds a single current-state summary in the same append-only style §11/§12 already established.

### 13.1 Decision

**London Strategic Edge (LSE) is confirmed as Aurum's selected primary Version-1 market data provider**, for historical/dataset-certification ingestion. This ratifies, rather than re-decides, what §8/§12 and ADR-0024 already established: LSE is the only candidate vendor with a real, live-verified integration (§12; `docs/39` §2), and no genuine blocker was found during this review that would prevent it from fulfilling Aurum's documented Version-1 requirements (§13.5/§13.6 list open validation items, not blockers — see §13.7).

This decision covers the **historical/dataset-certification path only** (`dataset_vendor_lse.py`, ADR-0024). It explicitly does **not** yet cover the live L0-L1-L2 streaming path: `marketdata.adapters.london_strategic_edge.LondonStrategicEdgeAdapter` remains the boundary-only stub built in Milestone 2/6, still raising `VendorAdapterUnavailableError` on every data-fetching call by design (§7), pending ROADMAP.md M77 (Live Data Adapter & Signal State Machine).

### 13.2 Why LSE was selected

- The only candidate vendor with a real, live-verified integration (§12; `docs/39` §2) — every other candidate evaluated in `docs/28` (OANDA, Twelve Data, etc.) remains documentation-only, with no credential ever obtained and nothing checked against a real response.
- Confirmed base URLs, confirmed `/vault/candles` response schema, confirmed `XAU/USD` as a genuine spot commodity dataset (not the `GC` Commitment-of-Traders product §11 worried about), confirmed gap-free/overlap-free pagination semantics (ADR-0024).
- The one adverse technical finding — IEEE-754 float round-trip noise on ~13–25% of `XAU/USD` candle values — was traced to root cause (this vendor's own server-side OHLC aggregation, not present in the underlying tick tape) and resolved with a deterministic, versioned, audited correction (`ROUND_HALF_UP` to 3 decimal places, `LSE_XAU_USD_NORMALIZATION_VERSION`, ADR-0024) — an investigated and handled data-quality quirk, not a blocker.
- Free, self-serve API key access, with no procurement or contract friction, matching Aurum's current pre-revenue stage.

### 13.3 Expected data Aurum will consume

- **Instruments**: `XAU/USD` (gold spot), `EUR/USD`, `NAS100/USD` — Aurum's three confirmed Version-1 instruments (`instrument_templates.py`'s `v2-lse-verified` metadata version).
- **Data shape**: OHLC candle bars via REST `/vault/candles` (`ts, symbol, open, high, low, close, volume`). No bid/ask fields exist on this endpoint (confirmed absent). Volume semantics are undocumented — every LSE-sourced bar carries `volume_type="unknown"`, `volume_value=None` (§12; ADR-0024), which permanently caps certification at `CERTIFIED_WITH_WARNINGS` for this vendor until the vendor confirms otherwise.
- **Resolutions**: a subset of the vendor's 14 published resolutions (§6); 1m/5m/1h/1d are the timeframes actually tested to date (ADR-0024).
- **Not yet consumed**: live/streaming ticks. `wss://data-ws.londonstrategicedge.com` is confirmed reachable but unimplemented — `open_stream` raises `LondonStrategicEdgeStreamingNotImplementedError` unconditionally (ADR-0024); this is scaffolding for a future milestone (M77), not a current data source.

### 13.4 Planned integration approach (provider adapter, not hard-coded)

Per docs/04 §2 and PD-09, Aurum's core code never depends on LSE directly, and this decision changes nothing about that. Two separate, deliberately non-unified adapter paths exist and remain the correct design going forward — not a temporary state to merge:

1. **`aurum_core.marketdata.dataset_vendor_lse`** (real, implemented — Milestone 23/ADR-0024): the sole ingestion path for LSE into the dataset-certification pipeline (`dataset_certification`/`dataset_import`). Never imports the `lse-data` PyPI SDK; parses every wire numeric via `json.loads(..., parse_float=Decimal)` so a Python `float` is never constructed for a price, stricter than the vendor's own official SDK.
2. **`aurum_core.marketdata.adapters.london_strategic_edge.LondonStrategicEdgeAdapter`** (boundary-only stub at the time of this addendum — Milestone 2/6): implements the vendor-neutral `HistoricalMarketDataAdapter` interface (§7) for the live L0-L1-L2 pipeline. **Update, Milestone 65** (`docs/36` §12): this is now a real implementation, applying this same addendum's findings to the live pipeline for the first time — see `docs/36` §12 and `docs/07` §9 (daily-candle boundary) for the current, authoritative detail; this document's own text above is left as originally written (Milestone 64), per this document's append-only-addendum convention.

Both paths, now and if/when path 2 is ever activated, remain swappable behind their respective interfaces. `FixtureFileAdapter` remains the only adapter any test or ingestion path exercises by default (§7) — this addendum changes nothing about that.

### 13.5 Assumptions requiring later validation (licensing, commercial, technical, operational)

None of the following are new — each restates an already-disclosed open item from §5/§6/`docs/39`, consolidated here as what M64 asks this document to state plainly in one place:

- **Licensing/redistribution terms**: not published anywhere found — genuinely unknown. Must be confirmed directly with the vendor before any redistribution or commercial use, and before relying on this data beyond internal research.
- **Commercial terms beyond the free tier**: existence, price, and rate limits of any paid tier are unpublished and unconfirmed.
- **Free-tier rate limits** (10 databank downloads/hour, ≤1,000,000 rows/download — confirmed) have not been validated against Aurum's actual production ingestion cadence at scale.
- **Volume semantics**: undocumented for this vendor; every LSE-sourced bar is `volume_type="unknown"` until the vendor confirms otherwise.
- **Timezone/session-boundary convention**: UTC is Aurum's own adapter-side assumption (`_parse_vendor_timestamp`), not vendor-confirmed (B-08 remains open for every vendor, LSE included).
- **Sample scope**: findings are drawn from one ~3-month window (2026-04 to 2026-07) for `XAU/USD`, with lighter checks on `EUR/USD`/`NAS100/USD` — not an exhaustive, all-history validation. A materially different date range should be spot-checked again before being trusted unconditionally.
- **SLA, uptime, and support channel**: unpublished, unconfirmed.
- **Streaming reliability, latency, and reconnect behaviour**: entirely unverified beyond confirming the WebSocket host is reachable.
- **No stress-testing of the real API has been performed** — retry/backoff/rate-limit handling is proven only against mocked HTTP responses (ADR-0024), deliberately, to avoid inconsiderate use of a small vendor's resources. Real-world behaviour under load remains unvalidated.

### 13.6 Open questions to resolve before further implementation

These gate M77 (live adapter work) and any future commercial commitment — they do not gate this decision itself (§13.7):

1. What are LSE's actual licensing/redistribution terms, and do they support Aurum's intended use (internal research now; potentially productized signals later)?
2. Does a paid tier exist, and at what rate limits/cost — is the free tier sufficient through Version 1.0, or does scale require a commercial agreement?
3. What are LSE's actual volume-field semantics, if any — can `CERTIFIED_WITH_WARNINGS` ever be lifted to `CERTIFIED` for this vendor?
4. Is UTC actually correct for LSE's wire timestamps, or does the vendor apply an undisclosed offset/DST rule? (B-08, still open for every vendor.)
5. Does the same validation extend to a materially different date range, and as thoroughly to `EUR/USD`/`NAS100/USD` as it was performed for `XAU/USD`?
6. What are the real-world characteristics of the WebSocket streaming path (uptime, reconnect behaviour, latency) — required before M77 can implement the live adapter for real?
7. Should a formal (even if free-tier) commercial relationship be documented — is any written terms-of-service acceptance required beyond API-key signup, and has Aurum's intended use been reviewed against it?

### 13.7 Conclusion

No genuine blocker was found during this review that would prevent LSE from fulfilling Aurum's documented Version-1 requirements. Per ROADMAP.md M64: **London Strategic Edge is confirmed as Aurum's selected primary Version-1 market data provider**, on the strength of the evidence in §12/ADR-0024. The items in §13.5/§13.6 are carried forward explicitly as pre-implementation validation work — relevant chiefly to M77 and to any future licensing/commercial step — not as unresolved selection criteria. This addendum changes no code and does not alter the vendor-neutral adapter architecture (§7) in any way.

## 16. Milestone 73 — Vendor-Confirmed Session Facts, XAU/USD (2026-08-08)

`marketdata.instrument_templates` carries `trading_timezone`, `session_calendar_ref` and `weekend_rule` as `None` for every instrument, with the standing note that each field *"must be reconfirmed against a real vendor connection before this instrument's data may be treated as production-grade."* A live LSE connection now exists, so this section records the first such confirmation. It is a **data-fact record**, not a vendor re-selection: §8's decision is unchanged.

### 16.1 Confirmed facts

| Field | Confirmed value | Evidence |
|---|---|---|
| Daily coverage | **23 hours per trading day** | Live probe, five sampled dates spanning 2022-01-05 → 2026-07-01, each returning exactly 23 `1h` candles |
| Daily closure window | **17:00–18:00 `America/New_York`** | DOC-16 §1/§4 tier `[F]`; measured gap sits at 21:00–22:00 UTC in July = 17:00–18:00 EDT |
| Weekly reopen | **Sunday 18:00 `America/New_York`** | Measured: exactly one unexplained slot per Sunday against DOC-07 §2's fixed 22:00 UTC boundary, on both `1h` and `5m` |
| `session_calendar_ref` | **`cme-metals-v1`** | DOC-07 §3a |
| Historical depth | **≥ 2022-01** | Probe returned a full 23-candle day at 2022-01-05 |

### 16.2 Scope and limits of this confirmation

- **XAU/USD only.** NAS100 exhibits the same symptom (both are CME-family) but has **not** been probed; its template stays `None` until independently confirmed. EUR/USD is interbank FX, genuinely trades continuously on weekdays, and correctly declares no session calendar.
- **Does not address B-03.** No bid/ask series is available from this vendor; `bid_ask_available` remains unconfirmed and B-03 stays open.
- **Does not resolve holidays.** The 2026-07-03 early close is visible in the same data and remains an unexplained gap by design (DOC-07 §10, open). Confirming a daily pause is not confirming a holiday calendar.
- **Observed effect, not causal identity.** DOC-16 §1 documents the pause for *COMEX futures*; retail spot XAU/USD is LP-aggregated and follows CME conventions. The probe confirms the observed 23h/day coverage of **this vendor's series**, which is what integrity classification actually consumes — it does not assert that the spot feed *is* the futures venue.

---
*End of DOC-06.*
