# /docs/28-market-data-provider-comparison.md

# Project Aurum — Market Data Provider Research and Comparison Record

| Field | Value |
|---|---|
| Document ID | DOC-28 |
| Status | APPROVED-DRAFT — **B-01 further informed, not resolved** (see §9: candidate set widened and a primary/failover recommendation is made; live integration remains unconfirmed for every candidate) |
| Version | 0.1.0 |
| Resolves | B-01 (further, alongside `docs/06`), informs redundancy/failover design for `marketdata.providers` (Milestone 7) |
| Written | 2026-07-11, during Milestone 7, Part A |

Conventions: P-xx (DOC-02), B-xx (DOC-01 §7), PD-xx (DOC-01 §4), ADR-0003 (numeric determinism), docs/06 (the original, single-vendor London Strategic Edge evaluation, Milestone 3/6 — unchanged and not superseded by this document).

---

## 1. Purpose

`docs/06` evaluated exactly one named candidate (London Strategic Edge) and left B-01 partially resolved. Milestone 7 adds `marketdata.providers` — health, selection, failover, synchronization, quality, and snapshot infrastructure that is *provider-count-agnostic by construction* but has nothing to select between if only one candidate has ever been researched. This document widens the candidate set, evaluates each the same way `docs/06` evaluated London Strategic Edge (live web research, confirmed vs. unconfirmed facts kept strictly separate, no fabricated endpoint/schema/pricing), and — new relative to `docs/06` — makes an explicit primary/failover **research recommendation** for whoever eventually completes B-01's acceptance steps. It does not resolve B-01: no credential exists in this environment for any candidate below, so no live integration is demonstrated here, exactly as `docs/06` could not demonstrate one for London Strategic Edge.

## 2. Scope and Method

Live web research performed 2026-07-11 (search + direct fetch of each vendor's own documentation domain, re-verified rather than recalled from training data — the same discipline `docs/06` §11's Milestone 6 addendum applied). Every claim below is sourced; every field this research could not confirm from a vendor's own documentation is recorded as **unconfirmed**, never guessed. No account was created and no API key was obtained for any candidate — creating a real third-party account is outside what this milestone authorizes without explicit confirmation (the same boundary `docs/06` §4 and the `london_strategic_edge.py` module docstring already established).

Seven new candidates were researched, chosen to span the realistic architecture space for a redundant XAU/USD feed: a regulated retail broker (OANDA), a modern aggregator that recently rebranded (Massive.com), two aggregator/redistributor APIs aimed at developers (Twelve Data, Finnhub), an institutional/enterprise feed (dxFeed), a professional tick-data vendor (Databento), and a desktop trading-terminal integration (MetaTrader 5). London Strategic Edge (`docs/06`) is carried forward unchanged in the comparison matrix (§8) for completeness but is not re-researched here.

## 3. OANDA (REST v20 API)

- **What it is**: a regulated retail FX/CFD broker publishing a public REST API (`developer.oanda.com`, "v20") alongside its trading platform. Source: `developer.oanda.com/rest-live-v20/introduction/`, `.../instrument-ep/`, `.../instrument-df/`, `.../primitives-df/`, `.../development-guide/`.
- **Credentials**: a personal access token, generated from the Account Management Portal on either a **free demo (practice) account or a live account** — both work with the same API (confirmed, `introduction/`). No paid API tier exists; the API itself is free, gated only by holding an account.
- **Base URL — confirmed, unlike London Strategic Edge**: `https://api-fxpractice.oanda.com` (practice) or `https://api-fxtrade.oanda.com` (live), documented on OANDA's own developer domain (`development-guide/`, `authentication/`), independently corroborated by multiple third-party integrations. This is the one candidate in this document (or in `docs/06`) with a publicly confirmed base URL.
- **Historical candles endpoint — confirmed**: `GET /v3/instruments/{instrument}/candles`, instrument name pattern `XAU_USD` (underscore-separated, confirmed convention; gold specifically not shown in an example but the pattern is documented for the general instrument-name convention OANDA uses across its catalog).
- **Response schema — confirmed from OANDA's own reference (`instrument-df/`)**: a `Candlestick` has `time` (DateTime), `volume` (integer), `complete` (boolean), and `bid`/`ask`/`mid` sub-objects, each a `CandlestickData` with `o`/`h`/`l`/`c` fields of type `PriceValue`.
- **Wire-level numeric precision — confirmed, resolves the ADR-0003 question this document's candidates otherwise all leave open**: OANDA's own primitives reference (`primitives-df/`) documents its `DecimalNumber` type explicitly as *"A decimal number encoded as a string. The amount of precision provided depends on what the number represents"* — prices are transmitted as JSON strings, not floats. Independent corroboration (OANDA's own `v20-openapi` schema repository and its pricing documentation) describes `PriceValue` the same way: a string representation of a price. This is the only candidate researched (across this document and `docs/06`) whose vendor-published documentation directly and explicitly answers the ADR-0003-critical question.
- **Granularity / resolution set — confirmed, quoted exactly from `instrument-df/`'s `CandlestickGranularity` enum**: `S5, S10, S15, S30, M1, M2, M4, M5, M10, M15, M30, H1, H2, H3, H4, H6, H8, H12, D, W, M` (21 values, 5-second through monthly).
- **Rate limits**: not found published on any fetched page. Unconfirmed.
- **Streaming**: OANDA's v20 API includes a distinct pricing-stream endpoint (live bid/ask ticks) per the API's own URL structure (`pricing-ep/`); this document did not verify its schema — out of scope for a historical-bars comparison, noted for `marketdata.providers.streaming`'s future benefit.
- **XAU/USD-specific historical depth**: not found published. Unconfirmed.
- **Licensing / redistribution terms**: not found published for API-sourced data. Unconfirmed.

## 4. Massive.com (formerly Polygon.io)

- **What it is**: a market-data aggregator formerly branded Polygon.io, renamed to Massive.com effective **2025-10-30**, confirmed via the vendor's own announcement (`massive.com/blog/polygon-is-now-massive`) and independent trade press. Existing Polygon.io API keys, accounts, and (for a transition period) the `api.polygon.io` host continue to work; new integrations should target `massive.com`/`api.massive.com`. This rename is itself a material, previously-unrecorded finding for this project (nothing in Aurum's prior documentation mentions either name).
- **Endpoint — confirmed**: `GET /v2/aggs/ticker/{forexTicker}/range/{multiplier}/{timespan}/{from}/{to}` (`massive.com/docs/rest/forex/aggregates/custom-bars`), ticker convention `C:<PAIR>` confirmed by a live example (`C:EURUSD`); a gold-specific example (e.g. `C:XAUUSD`) was not found in the fetched excerpt — **the exact XAU/USD ticker is a pattern inference from the confirmed `C:EURUSD` convention, not itself a confirmed example**, the same epistemic status `docs/06` already flags for London Strategic Edge's `"XAU/USD"` assumption. The `timespan` path parameter's full enumerated value set (e.g. `minute`/`hour`/`day`/...) was not itself enumerated on the fetched page — **unconfirmed**, not guessed; only `minute` is confirmed by the documentation's own worked example.
- **Wire-level numeric precision — confirmed, and unfavorable for ADR-0003**: the documented example response returns `o`/`h`/`l`/`c`/`vw` as bare JSON numbers (e.g. `"c": 1.17721`), not strings. A naive `json.loads` integration would silently produce Python floats, which ADR-0003 prohibits anywhere in a `Price`'s construction path. Any future adapter for this vendor would need to intercept and re-parse the raw response bytes before any JSON-number-to-float conversion occurs, or otherwise obtain an exact-string representation — an engineering question this document raises but does not resolve.
- **Free tier — confirmed**: **5 API requests per minute** (`massive.com/knowledge-base/article/what-is-the-request-limit-for-massives-restful-apis`), paid tiers remove the limit. No specific paid-tier pricing figures were captured in this pass.
- **Credentials**: API key via signup; whether the free tier requires a credit card was not confirmed.
- **Streaming**: WebSocket access exists per the vendor's own product description (`massive.com/currencies`); not independently verified against a schema in this pass.
- **Historical depth**: not confirmed for forex/commodities specifically.

## 5. Twelve Data

- **What it is**: a market-data aggregator API (`twelvedata.com`) with stocks, forex, crypto, and commodities coverage, including a listed `XAU/USD` "Gold Spot / US Dollar" instrument (`twelvedata.com/markets/300755/commodity/xau-usd`).
- **Wire-level numeric precision — confirmed, favorable for ADR-0003**: the `/time_series` endpoint's own documentation (`twelvedata.com/docs`) shows OHLC fields returned as JSON strings (e.g. `"close": "148.85001"`), not numbers — the same safe-for-exact-parsing shape OANDA uses, and the opposite of Massive.com's.
- **Interval enum — confirmed**: `1min, 5min, 15min, 30min, 45min, 1h, 2h, 4h, 8h, 1day, 1week, 1month` (Twelve Data's own `/time_series` `interval` parameter documentation).
- **Authentication**: API key via query parameter or `Authorization` header; a public `apikey=demo` key exists for trying the API without signup.
- **Free tier**: **800 API credits/day, 8 credits/minute** (multiple independent sources; not independently re-derived from a primary Twelve Data pricing page in this pass — recorded with that caveat rather than presented as vendor-primary-sourced).
- **Commodities on the free tier**: XAU/USD is listed in the general commodities catalog; this research did not find an explicit statement that gold specifically requires a paid plan, but also did not find an explicit confirmation that it is included free — **unconfirmed either way**, flagged rather than assumed.
- **Streaming**: WebSocket endpoint documented (`wss://ws.twelvedata.com`); schema not independently verified in this pass.
- **Historical depth for XAU/USD specifically**: not confirmed.
- **Provenance**: Twelve Data is an aggregator/redistributor (it does not itself operate an exchange or brokerage) — its ultimate upstream source(s) for gold pricing were not identified in this research pass.

## 6. Finnhub

- **What it is**: a market-data API (`finnhub.io`) covering stocks, forex, and crypto, with a documented Forex Candles endpoint (`finnhub.io/docs/api/forex-candles`, resolution values `1, 5, 15, 30, 60, D, W, M`, UNIX-timestamp `from`/`to` parameters — confirmed from the endpoint's own parameter list found via search).
- **Provenance — redistributor, not primary source**: Finnhub's forex data is itself sourced from upstream brokers/venues addressed as `<VENUE>:<SYMBOL>` (a confirmed live example found: `OANDA:XAU_GBP`, and a separate confirmed GitHub issue titled "`/forex/candle` OANDA & IC_MARKETS response issues," `finnhubio/Finnhub-API#100`, showing Finnhub itself proxies OANDA and IC Markets data). This document could not find a directly confirmed `OANDA:XAU_USD` example (only the analogous `OANDA:XAU_GBP` pairing) — **the exact gold/USD symbol is a pattern inference, not a confirmed example**, the same epistemic status already flagged for London Strategic Edge (`docs/06`) and Massive.com (§4) above.
- **Wire-level numeric precision**: could not be confirmed in this research pass — Finnhub's documentation site is heavily JavaScript-rendered and did not yield a literal example response body through the fetch tooling available. Unconfirmed, not assumed.
- **Free tier**: **60 API calls/minute with a free key** (2/minute without one) — confirmed via multiple independent sources; whether forex/commodity candles specifically are gated to a paid tier was not confirmed (one third-party source suggests historical *stock* candles were moved behind a paywall on the free key; this document did not find an equivalent statement for forex candles specifically).
- **Pricing tiers**: a `finnhub.io/pricing` page exists but did not yield tier-by-tier feature detail through the fetch tooling available in this pass.

## 7. dxFeed

- **What it is**: an institutional/enterprise market-data feed and API vendor (`dxfeed.com`) advertising coverage across equities, derivatives, commodities, treasuries, indices, forex, and crypto.
- **Access model — the defining finding**: **no public self-serve pricing or API-key signup flow was found.** Independent third-party pricing trackers (Vendr) estimate a minimum annual subscription cost around $4,200, and dxFeed's own site directs prospective users to "contact the dxFeed sales team to request trial access." This is a structurally different blocker from every other candidate in this document: it is not "sign up for a free key and the rest is a documentation gap" (OANDA, Twelve Data, Finnhub, Massive.com, Databento all offer that) but "initiate a sales conversation," which this milestone's authorization does not extend to.
- **Gold/XAU coverage specifically**: not confirmed — the vendor's marketing copy claims commodities coverage generally; no gold-specific example, symbol convention, or schema was found.
- **Recommendation impact**: deprioritized primarily on access-model grounds (§9), independent of any technical merit dxFeed's actual feed may have.

## 8. Databento

- **What it is**: a modern, developer-oriented historical and live market-data API (`databento.com`) with confirmed CME futures coverage.
- **Gold coverage — confirmed, but a different product than XAU/USD**: Databento confirms **CME Gold futures (`GC`)** and **CME Micro Gold futures (`MGC`)** as catalogued datasets (`databento.com/catalog/cme/GLBX.MDP3/futures/GC`, `.../futures/MGC`). This is the same product-category distinction already flagged for London Strategic Edge in `docs/06` §5.4/§11 (a `GC`-style exchange-traded futures/COT-adjacent product is not necessarily interchangeable with a forex-pair-style spot/CFD `XAU/USD` feed — different contract specifications, different trading hours, different roll/expiry mechanics). No spot/forex-style `XAU/USD` product was found on Databento.
- **Pricing — confirmed and unusually transparent relative to every other candidate**: usage-based/pay-as-you-go, **$125 in free credits on signup** (`databento.com/pricing`, corroborated independently), and a CME "Standard" subscription plan cited at **$179/month** in a vendor blog post about new CME pricing plans. Exact per-gigabyte or per-record historical pricing was not captured in this pass.
- **Data granularity**: confirmed to include tick/MBO/MBP-1/MBP-10 order-book depth in addition to OHLCV aggregates — richer than every other candidate here, but irrelevant if the underlying instrument (futures) is not the product Aurum needs.
- **Recommendation impact**: not recommended as a primary/failover *XAU/USD* source without a separate, explicit decision to treat `GC`/`MGC` futures as an acceptable proxy for spot gold (a scope decision this document does not make — see §9).

## 9. MetaTrader 5 (`MetaTrader5` Python package)

- **What it is**: the official Python integration for the MetaTrader 5 desktop trading terminal, published by MetaQuotes on PyPI (`pypi.org/project/MetaTrader5/`) and documented at `mql5.com/en/docs/python_metatrader5`.
- **Architecture — the defining finding, confirmed from PyPI's own file listing**: every distributed wheel is `win_amd64` — **no Linux or macOS build is published.** The package's own documentation additionally states candle data is limited to "a history available to a user on charts," implying (though not explicitly stating, in the excerpt fetched) that a running, locally-connected MetaTrader 5 terminal instance is required on the same machine as the Python process, bound to one specific broker account. This is a fundamentally different integration shape from every REST/WebSocket candidate in this document: a stateful desktop-terminal dependency rather than a stateless cloud API call, and one that structurally conflicts with Aurum's containerized, Linux-hosted service architecture (docs/00 §14) without a separate architecture decision (e.g., a Windows VM/VPS sidecar running a real broker terminal) — a decision beyond this document's scope to make unilaterally.
- **Return shape**: `copy_rates_range`/`copy_rates_from` return a NumPy structured array with named `time`/`open`/`high`/`low`/`close`/`tick_volume`/`spread`/`real_volume` columns (confirmed, `mql5.com` official docs) — the documentation's own example output shows plain decimal values (e.g. `109.513`) with no explicit dtype stated in the excerpt fetched; the exact numpy dtype (`float64` or otherwise) is **unconfirmed** from this research pass, not assumed.
- **Credentials**: requires a broker account (demo or live) connected through the terminal; no separate cloud API key model exists.
- **Gold coverage**: MT5 is broker-dependent — whichever broker's terminal is connected determines instrument availability (`XAUUSD` is broker-listed by convention across most retail brokers offering MT5, but this is a broker-specific fact, not a MetaQuotes/MT5-platform-level guarantee, and was not independently confirmed against a specific broker in this pass).

## 10. Comparison Matrix

| Provider | Kind | XAU/USD symbol | Wire precision (ADR-0003) | REST | WebSocket | Free tier | Credential model | Historical depth (XAU/USD) | Architecture fit |
|---|---|---|---|---|---|---|---|---|---|
| **OANDA** | Regulated broker | `XAU_USD` (pattern confirmed, gold example not shown) | **String — confirmed favorable** | Yes, base URL confirmed | Yes (pricing stream, unverified schema) | Free (demo/live account, no paid tier) | Free account signup | Unconfirmed | Good — stateless REST |
| **Twelve Data** | Aggregator | `XAU/USD` (confirmed listed) | **String — confirmed favorable** | Yes | Yes (unverified schema) | 800 credits/day, 8/min | Free key (`demo` key exists) | Unconfirmed | Good — stateless REST |
| **Massive.com** (ex-Polygon.io) | Aggregator | `C:XAUUSD` (pattern inferred) | **JSON number — confirmed unfavorable** | Yes | Yes | 5 req/min | Free key signup | Unconfirmed | Good, but precision needs raw-byte handling |
| **Finnhub** | Redistributor (proxies OANDA/IC Markets) | `OANDA:XAU_USD`-style (pattern inferred from `OANDA:XAU_GBP`) | Unconfirmed | Yes | Unconfirmed | 60 calls/min (free key) | Free key signup | Unconfirmed | Good, but symbol/precision unconfirmed |
| **London Strategic Edge** (`docs/06`, unchanged) | Aggregator | `XAU/USD` (pattern inferred, `docs/06` §3) | Unconfirmed (`docs/06` §5.3) | Yes (base URL unpublished) | Yes (unverified) | 10 downloads/hr, 1M rows | Free key signup | Unconfirmed | Base URL itself unpublished |
| **dxFeed** | Enterprise feed | Unconfirmed | Unconfirmed | Unconfirmed schema | Unconfirmed | None published | **Sales contact required** | Unconfirmed | Blocked by access model, not just missing docs |
| **Databento** | Professional tick vendor | N/A — `GC`/`MGC` **futures**, not spot XAU/USD | Unconfirmed | Yes | Yes | $125 free credit | Free signup, usage-based billing | N/A (different product) | Product-type mismatch, not a technical blocker |
| **MetaTrader 5** | Desktop terminal integration | Broker-dependent (`XAUUSD` conventional, unconfirmed platform-wide) | Unconfirmed (NumPy array, dtype not confirmed) | N/A — local terminal IPC | N/A | N/A (broker account, not an API tier) | Broker account + running terminal | Broker-dependent | **Architecturally incompatible** with headless Linux service (Windows-only wheels) |

## 11. Recommendation

This is a **research recommendation for prioritizing future integration effort**, not an activation decision — B-01 explicitly requires "confirmed... licensing," none of which this document (or any credential-free research pass) can demonstrate. Nothing below authorizes skipping `docs/06` §8's acceptance-step pattern (obtain credentials → inspect a real raw response → confirm precision/coverage/depth → only then implement) for whichever candidate is pursued first.

- **Recommended primary candidate: OANDA.** It is the only candidate across this document and `docs/06` combined whose own documentation explicitly and directly answers the ADR-0003 wire-precision question (string-encoded decimals, §3), the only one with a publicly confirmed base URL, and the only one that is free at any usage level (gated by holding a demo/live account, not a metered API tier) — the lowest-friction real acceptance-step path of any candidate researched. Its remaining unknowns (rate limits, XAU/USD-specific historical depth, exact granularity enum) are exactly the kind of thing `docs/06` §8's "obtain a key, inspect a real response" step resolves, not open architectural risks.
- **Recommended failover candidate: Twelve Data.** Also string-encoded prices (ADR-0003-favorable), a confirmed `XAU/USD` catalog listing, and a genuinely free, no-signup `demo` key for initial verification — the second-lowest-friction path, and structurally independent of OANDA (a different company, different upstream data path), which is what a failover candidate needs to be worth anything under `providers.selection`'s failover model.
- **London Strategic Edge** (`docs/06`) remains a viable third candidate — its adapter already exists (Milestone 2) — but is no longer the strongest candidate now that OANDA and Twelve Data both resolve the wire-precision unknown that has blocked it since Milestone 3.
- **Massive.com** is a plausible fourth candidate *if* the ADR-0003 JSON-number handling is solved architecturally (raw-byte interception before float parsing); not recommended ahead of the three string-precision candidates above.
- **Finnhub** is not recommended ahead of the above: its own precision and exact gold-symbol convention are both unconfirmed, giving it the same open-question profile as London Strategic Edge without an existing adapter investment.
- **dxFeed** is not recommended for near-term pursuit: the blocker is an enterprise sales relationship, not a documentation gap this project's research-only methodology can close.
- **Databento** is not recommended as an XAU/USD source without a separate, explicit scope decision to accept `GC`/`MGC` futures as a spot-gold proxy — a decision this document deliberately does not make.
- **MetaTrader 5** is not recommended without a separate architecture decision (e.g., a Windows sidecar host) — its blocker is structural/architectural, not credential-only, and out of place alongside the other six candidates' "get a free key" path.

## 12. Consequences

- B-01 is further informed, not resolved: "vendor identity/candidacy" is now a *ranked set of real candidates* rather than one, but "confirmed... licensing" remains open for every one of them pending live credential-based verification per `docs/06` §8's acceptance-step pattern, applied to whichever candidate is pursued.
- `marketdata.providers` (Milestone 7 Parts B–G) is unblocked to register boundary-only adapters for each candidate researched here (§13), the same pattern `LondonStrategicEdgeAdapter` already established — structurally present, capabilities declared from this document's confirmed facts only, every data-fetching call fails closed.
- No code changes result directly from this document; adapter modules implementing the boundary-only pattern for each candidate are separate Milestone 7 deliverables that cite this document as their factual source.
- PD-06/PD-07 (source resolution preferences) are informed but not amended: OANDA's and Twelve Data's confirmed resolution/timeframe sets should be checked against PD-07's "1-minute minimum" preference before either is pursued for real (not attempted in this document — no credential to confirm behavior against a live response).
- **Milestone 15 Part F** built the tooling this section's own acceptance-step pattern needed but did not yet have: `marketdata.providers.activation` (credential-presence checking that never exposes a secret's value, an `ActivationState` vocabulary with no "active"/"live" value reachable from credential presence alone, an exact-decimal-string precision gate, and an unambiguous-UTC timestamp gate) plus `marketdata.providers.raw_response_capture` and its `scripts/inspect_provider_raw_response.py` CLI wrapper (a generic, vendor-agnostic one-real-request capture tool that refuses to save outside this repository's working tree). None of this activates any candidate above — it is the missing workflow an operator runs by hand once they hold a real credential, per this section's own "obtain credentials → inspect a real raw response → confirm precision" steps.

## 13. Acceptance Criteria for This Document

- [x] AC-28-1: Seven new candidates evaluated with confirmed vs. unconfirmed facts strictly separated, no fabricated endpoint, schema, credential, or pricing figure anywhere above.
- [x] AC-28-2: The ADR-0003 wire-precision question is explicitly addressed for every candidate where evidence permits an answer (§3–§9), and left honestly unconfirmed where it does not.
- [x] AC-28-3: A primary and failover candidate are recommended with explicit reasoning (§11), without claiming B-01 is resolved.
- [x] AC-28-4: `docs/06`'s London Strategic Edge evaluation is carried into the comparison (§10) unchanged, not re-litigated or contradicted.
- [x] AC-28-5: Architectural/access-model blockers (dxFeed's sales gate, MT5's platform mismatch, Databento's product-type mismatch) are distinguished from ordinary "needs a free API key" blockers, since they require different remediation paths.

## 14. Milestone 23 (LSE Adapter) Addendum — §11's Recommendation Overtaken by Events (ADR-0024)

§11's "no longer the strongest candidate" framing for London Strategic Edge was written under a specific condition: OANDA and Twelve Data's *documentation* answers the ADR-0003 wire-precision question, while nothing had ever actually been verified against any candidate's live service, LSE included. That condition changed this milestone: the user supplied a real LSE API key and authorized its use, making LSE — as of this addendum — **the only candidate in this document or `docs/06` with a genuine, live-verified, working historical-candle integration**, not merely a documentation-favorable one. OANDA and Twelve Data remain undemonstrated: no credential for either exists in this environment, and their own "string-encoded decimals" documentation claim, however credible, has never actually been checked against a real response the way LSE's now has (finding, among other things, a real data-quality defect — gold-specific float noise — that pure documentation review could never have surfaced for *any* candidate).

**This does not retroactively make §11's reasoning wrong** — it was an honest ranking given what was knowable without credentials, and remains the correct read of "if you had to pick one to pursue first with no access to any of them." It does mean the practical, current state has moved past that ranking: `aurum_core.marketdata.dataset_vendor_lse` (ADR-0024) is real, tested, and reused by Milestone 23's certification pipeline, while no code exists anywhere in this platform that has ever made a real call to OANDA or Twelve Data. A future credential for either would still be worth obtaining (independent verification, redundancy, `providers.selection`'s own failover model needs more than one working source) — but "recommended primary" as a *documentation-only* ranking should not be read as "the only candidate worth using" now that direct evidence exists for one of them.

See `docs/06` §12 and `docs/39` for the full disclosure of what was and wasn't verified, and ADR-0024 for the adapter architecture itself.

---
*End of DOC-28.*
