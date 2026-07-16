# /docs/39-real-data-readiness-blockers.md

# Project Aurum — Real-Data Readiness: Unresolved Blockers

| Field | Value |
|---|---|
| Document ID | DOC-39 |
| Status | APPROVED-DRAFT (new) |
| Version | 0.1.0 |
| Written | Milestone 23, direct task instruction; revised same milestone after ADR-0024 |
| Not a `docs/05` §8 checklist item | See `docs/36` §1's identical note. |

This document does not create a second blocker register — `docs/01` §7's `B-01`…`B-14` table remains the single source of truth. This is the Milestone 23-specific disclosure the brief itself requires: exactly what, concretely, stands between "the certification framework exists" and "a genuinely real-market dataset has been certified", cross-referenced to that register.

**Revised mid-milestone**: this document originally recorded zero vendor credentials existing anywhere in this environment (§1 below, as first written). The user subsequently supplied a live London Strategic Edge (LSE) API key directly in conversation and authorized its use for a read-only investigation, then for building a real adapter (ADR-0024). This revision reflects that — §1 and §2 are updated in place (not layered as a dated addendum, since this is the same, still-uncommitted milestone) rather than left describing a state that is no longer accurate.

---

## 1. The Core Blocker, Updated: One Vendor Credential Now Exists (B-01, Partially Resolved)

**As first written this milestone**: `env | grep -i "API_KEY"` and a repository-wide `.env` search found zero credentials for any market-data vendor. That remains true of this *environment's own configuration* — the LSE key was supplied directly in conversation by the user, used for the investigation and the resulting adapter's own live smoke-test capability, and was never written to any tracked file, `.env`, or committed anywhere. No credential is persisted in this repository for LSE or any other vendor.

**What this concretely unblocks now**: `aurum_core.marketdata.dataset_vendor_lse.import_from_london_strategic_edge` (ADR-0024) can fetch real `XAU/USD`/`EUR/USD`/`NAS100/USD` candles from LSE and certify them with `SOURCE_ORIGIN=real_market`, given a real key supplied by an operator at call time (never read from environment/config automatically inside the module itself). This is a structural capability, proven by comprehensive mocked-HTTP tests and one opt-in-only live smoke test (`LSE_LIVE_SMOKE_TEST=1` + `LSE_API_KEY`, never automatic) — not a claim that a real dataset has been certified and left persisted in this environment's database as of this document (see the Milestone 23 (LSE adapter) completion report for the exact accounting of what was actually run).

**What remains genuinely blocked**: OANDA and Twelve Data — still zero credentials, still zero live verification, exactly as before. LSE's own volume semantics and session/timezone/DST facts remain unconfirmed even now (ADR-0024 §Consequences) — a credential unblocks *connectivity*, not every open question about the data behind it.

## 2. What Is Actually Known About Candidate Vendors (B-01, materially informed for one candidate)

- **London Strategic Edge — the only candidate with a real, live-verified integration** (ADR-0024, `docs/06` §12): confirmed base URLs (`https://api.londonstrategicedge.com/vault`, `wss://data-ws.londonstrategicedge.com`), confirmed `/candles` response schema, confirmed `XAU/USD` is a genuine spot commodity dataset (not the `GC` COT product Milestone 6 worried about), confirmed pagination semantics, and a confirmed, characterized data-quality defect (gold-specific float noise, corrected deterministically — ADR-0024). Confirmed provider symbols for all three Version-1 instruments (`instrument_templates.py`'s `v2-lse-verified` version). **Still unconfirmed even for this vendor**: session/timezone/DST facts (UTC is this adapter's own assumption, not vendor-documented), volume semantics (every LSE-sourced bar is `volume_type="unknown"`, capping certification at `CERTIFIED_WITH_WARNINGS`), bid/ask availability (confirmed *absent* from `/candles` specifically).
- **OANDA** (`docs/28`'s original documentation-only recommendation): confirmed string-encoded (never-float) wire prices *in its own documentation*, confirmed base URLs, confirmed candle endpoint shape, confirmed granularity vocabulary — none of this has ever been checked against a real response (no credential exists). `docs/28` §14 addendum: this ranking predates any real-vendor evidence and should not be read as "the only candidate worth using" now that direct evidence exists for LSE.
- **Twelve Data** (`docs/28`'s original documentation-only failover recommendation): same status as OANDA — credible documentation, zero live verification.
- Five other candidates (Massive.com/Polygon.io, Finnhub, dxFeed, Databento, MetaTrader 5) remain either boundary-adapter-only or explicitly excluded — see `docs/28` §7-9, unchanged.

## 3. What This Milestone Deliberately Did Not Attempt

- **No account was created for any vendor.** The LSE key was supplied by the user, not obtained by any agent action. OANDA/Twelve Data/every other candidate remain exactly as uncredentialed as before.
- **No stress-testing or aggressive use of LSE's real API.** Rate-limit/retry/backoff handling is implemented defensively against standard HTTP semantics and proven via mocked responses — the real vendor was never deliberately rate-limited (an inconsiderate use of a small startup's resources, not requested).
- **No daily-boundary convention was invented for the live pipeline.** `dataset_contract.DATASET_TIMEFRAME_SECONDS["1d"]`'s UTC-midnight convention remains a separate, disclosed, provisional rule scoped only to historical-import/certification code (`docs/36` §9) — it does not touch `marketdata.adapters.base.SUPPORTED_TIMEFRAMES`, which still excludes `"D"` pending B-01/B-09 for the live pipeline.
- **No session/weekend-closure calendar was invented.** The weekend-anomaly detection rule (Sat 00:00–Sun 21:00 UTC) remains explicitly disclosed as mechanical and provisional, not a confirmed session calendar (B-08 remains exactly as open as before this milestone, for every vendor including LSE).
- **No instrument fact was presented as confirmed when it wasn't**, even for LSE: only the provider symbol and (gold only) price precision were added as confirmed to `instrument_templates.py`'s new `v2-lse-verified` version; every other vendor-dependent field remains `None`, `requires_provider_verification=True`.
- **The float-noise normalization was scoped as narrowly as the evidence supports** — `XAU/USD` only, this vendor only, never generalized to other instruments or vendors without their own evidence (ADR-0024).

## 4. What Would Need to Change Next

1. **For LSE**: an operator needs their own real, persistent LSE credential (the one used this milestone was supplied ephemerally in conversation and is not stored anywhere) to actually run `import_from_london_strategic_edge` against a real date range and produce a persisted, real `source_origin="real_market"` certified dataset — the framework is ready; no such dataset has been left in this environment's database as of this document (confirm against the completion report).
2. **For OANDA/Twelve Data**: unchanged from before this milestone — `apps/core/scripts/inspect_provider_raw_response.py` (Milestone 15) should be run by hand against a real credentialed response, checked with `marketdata.providers.activation`'s wire-format gates, before any adapter work begins for either.
3. **Volume semantics**: LSE's own support/documentation would need to confirm whether `/candles`' `volume` field is tick count or real traded volume before any LSE-sourced dataset could certify as plain `CERTIFIED` rather than `CERTIFIED_WITH_WARNINGS`.
4. **Session/timezone/DST**: still requires the `docs/07`-class research this project has never completed for any vendor, LSE included — B-08 remains the binding blocker.
5. Every instrument-metadata field still marked `requires_provider_verification=True` should be updated to a new, confirmed `metadata_version` as evidence arrives — never by editing an existing version in place (insert-only).

## 5. Traceability to `docs/01` §7

| Blocker | Status after this milestone |
|---|---|
| B-01 (confirmed data vendor) | **Materially, though not fully, resolved for LSE / Version-1 historical-candle import** (ADR-0024) — a real, working, tested integration exists; OANDA/Twelve Data/every other candidate remain exactly as uncredentialed as before |
| B-02 (confirmed history depth purchasable) | Untouched for LSE's pricing/plan terms; the investigation observed multi-year tick history exists for `XAU/USD` (first tick 2017-08 for crypto, 2026-04 for the specific gold dataset window sampled) but did not investigate purchase/licensing terms |
| B-03 (spread/bid-ask availability) | Untouched for the live pipeline; confirmed *absent* on LSE's `/candles` endpoint specifically (every LSE-sourced bar's bid/ask are `None`) |
| B-08 (session definition) | Further informed by this milestone's disclosed, provisional weekend-closure rule; not resolved for any vendor including LSE |
| B-09 (backtest fill model / daily boundary) | Further informed by this milestone's disclosed, provisional UTC-midnight daily convention for historical import only; not resolved for the live pipeline |

No blocker in `docs/01` §7 is fully resolved by this milestone; B-01 is the closest to resolution it has ever been, for one candidate, within the scope this milestone actually exercised. See the Milestone 23 (LSE adapter) completion report for the full, brutally honest accounting.
