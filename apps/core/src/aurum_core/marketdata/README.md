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
