marketdata — vendor adapters, idempotent historical ingestion (L0/L1), candle builder (L2), integrity checks, MarketView, deterministic replay. Owns schema `marketdata`. docs/03 §3, docs/04.

## Status (Milestone 2 — XAU/USD Market Data Foundation and Deterministic Replay)

Implemented and tested against real PostgreSQL/TimescaleDB (subject to this environment's Docker availability — see the Milestone 2 completion report):

- **Vendor abstraction** (`adapters/`): `HistoricalMarketDataAdapter` protocol, `FixtureFileAdapter` (fully functional, synthetic-tagged), `LondonStrategicEdgeAdapter` (adapter boundary only — see its module docstring for the exact blocker: undocumented base URL/endpoints, unverified numeric precision, no credentials).
- **Historical ingestion** (`ingestion.py`): idempotent L0 raw storage, deterministic duplicate/malformed/conflict rejection, resumable batches (append-only event log, not a mutable status column).
- **Normalisation** (`normalisation.py`): L0 -> L1, exact `Price` parsing (ADR-0003, never float), OHLC/timestamp-precision validation, versioned via `registry.transformation_versions`.
- **Candle builder** (`candles.py`): L1 -> L2, UTC-epoch-aligned windows, closed-window-only (never built from a partial window), deterministic `candle_id` (ADR-0009).
- **Data integrity** (`integrity.py`): missing intervals, duplicate candles, invalid OHLC, out-of-order arrivals, vendor precision drift, staleness, UTC/timeframe validators, synthetic-source exclusion from `verified` (docs/02 P-11). Market-closure-vs-unexplained-gap classification is explicitly **not implemented** — blocked on `docs/07` (sessions/DST), which does not exist yet.
- **MarketView** (`market_view.py`): read-only, `close_time <= evaluation_time` physically enforced by the query predicate, `verified`-only, source-candle-ID capture for the reproducibility fingerprint. No feature/strategy methods (out of this milestone's scope).
- **Replay** (`replay.py`): `HistoricalReplayer` drives `SimulatedClock` (`common/clock.py`) and publishes `CandleClosed` on the same `EventBus` live code would use; two replays of the same stored range are byte-identical (`stream_fingerprint`).
- **Lineage** (`lineage.py`): L2 candle -> L1 -> L0 walk using recorded keys only.

**Timeframes**: `1m, 5m, 15m, 1h, 4h`. **`D` (daily) is not built** — the daily-candle boundary convention is an open sub-decision (docs/04 §5, folded into B-01/B-09) with no vendor decision record to resolve it (`docs/06` does not exist). `CandleClosed.timeframe`'s contract type is unchanged (still includes `"D"`) for when this is resolved.

**Sessions/calendar boundaries**: not implemented at all. `docs/07-sessions-and-time.md` (B-08) does not exist. No session/DST logic, no session-derived levels, no closure-aware gap classification — implementing any of this would mean inventing an unapproved convention, which the Milestone 2 task instructions explicitly prohibit.

**`TickReceived`**: not implemented. Every adapter this milestone supplies is bar-shaped, not tick-shaped (FR-DATA-03 sanctions building candles "from stored ticks/lower-timeframe data" — the latter is what's actually used).

Not implemented (genuinely out of this milestone's scope, per its own instructions): spread/liquidity monitor (needs bid/ask, B-03, unresolved), session service, any strategy/feature consumption of `MarketView`.

### Local setup

Uses the same `make up` / `make check` entry points as the rest of the monorepo — see the repository root `README.md` and `Makefile`. Requires `AURUM_MARKETDATA_DATABASE_URL` (defaults to the `aurum_marketdata` role, seeded by migration `0005`) and, only if ever exercising `LondonStrategicEdgeAdapter`'s boundary/config wiring, `AURUM_MARKETDATA_LSE_API_KEY` (unused today — every data-fetching call on that adapter raises `VendorAdapterUnavailableError` regardless of whether a key is set).

## Status (Milestone 6 — Real Data Provider Activation attempt)

Milestone 6 re-verified London Strategic Edge for real (live web research this time, not just public-documentation review): `londonstrategicedge.com`, the `lse-data` PyPI package, and its GitHub repository (`londonstrategicedge/lse-data`) are all genuinely reachable — this is not a fabricated vendor. The real README confirms concrete method signatures (`candles(symbol, timeframe, start=None, end=None, limit=None, order=None)`, `history(symbol, timeframe=None, start=None)`, `LSEError` with `.status`/`.message`, a `catalog()` instrument listing, a CLI (`lse auth`, `lse stream`)) not previously on record — `LondonStrategicEdgeAdapter`'s module docstring is updated with these.

**Still genuinely blocked**, exactly as `docs/06` (Milestone 3) already found, confirmed again by this milestone's own re-verification rather than assumed stale:

- No base URL or REST endpoint path is published anywhere (site or SDK docs).
- No wire-level example response ties a JSON candle payload to concrete field types — whether prices arrive as JSON numbers or decimal strings (the ADR-0003-critical unknown) remains unanswered.
- **New finding this milestone**: the vendor's own README shows a confirmed commodities symbol example — `GC` (gold, via its Commitment-of-Traders endpoint) — never `"XAU/USD"`. Aurum's adapter has assumed `"XAU/USD"` (a forex-pair-style spot convention) since Milestone 2 by pattern inference from `BTC/USD`/`EUR/USD`; this is now flagged as a *specifically unconfirmed* assumption, not merely "gold coverage in general is unconfirmed" as previously stated — `GC`-style COT data is not necessarily the same product as a spot/candle feed at all.
- No API key exists in this environment, and signing up for one (a real external account, on the user's behalf) is outside what this milestone authorizes without explicit confirmation.

Given the above, `fetch_historical_bars` remains adapter-boundary-only (`VendorAdapterUnavailableError`, unchanged behavior) — implementing real HTTP calls now would mean guessing a base URL and a response schema, exactly what this project's own conventions and this milestone's instructions prohibit. **Data reconciliation** (`reconciliation.py`, new this milestone) is real, tested infrastructure that does not depend on live vendor access: it compares any two already-fetched `HistoricalBar` sequences (e.g. two adapters, or a future real vendor vs. `FixtureFileAdapter`) for duplicate timestamps, price mismatches, precision mismatches, and bars missing from either side — and never merges or silently repairs a conflict. Spread reconciliation is not implemented: `HistoricalBar` has no bid/ask field (B-03 remains open).

No real historical XAU/USD snapshot was imported this milestone — vendor access is unavailable, and fabricating one would be exactly the "fake real-data research result" this milestone's instructions prohibit. See the Milestone 6 completion report and `docs/06`'s own §8 acceptance steps for exactly what unblocking this requires.
