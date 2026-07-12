"""Assembles the default `ProviderRegistry` (Milestone 7 Part B) from
every adapter this project has researched to date: the synthetic
fixture (Milestone 2), London Strategic Edge (`docs/06`, Milestones
2/3/6), and the four Milestone 7 Part A candidates with boundary-only
adapters (`docs/28` §3-6: OANDA, Twelve Data, Massive.com, Finnhub).

Every `ProviderMetadata`/`ProviderCapabilities` field below is sourced
from `docs/06`/`docs/28`; every field those documents could not confirm
is `None`, never guessed — see `providers.base.ProviderCapabilities`'s
own docstring for why. dxFeed, Databento, and MetaTrader 5 are
deliberately absent — they never received an adapter module at all (see
`marketdata.adapters`'s package docstring for why), so there is nothing
to register here for them.

Mirrors `pipeline.strategy_bootstrap.build_strategy_registry`'s "a plain
mapping the coordinator is constructed with" shape, but returns a
`ProviderRegistry` (Milestone 7's own in-memory container — `providers.
registry`'s module docstring explains why this is not database-backed)
rather than writing anything to the `registry` schema.

`default_provider_priorities` follows `docs/28` §11's recommendation
exactly: OANDA primary, Twelve Data failover, London Strategic Edge
third, Massive.com fourth, Finnhub fifth. The fixture adapter is
deliberately excluded from priority ordering — it is `is_synthetic=True`
(docs/02 P-11's exclusion from `verified` status applies equally to live
provider selection: synthetic data has no place being "selected" over a
real, if currently blocked, vendor).
"""

from datetime import UTC, datetime
from pathlib import Path

from aurum_core.marketdata.adapters.finnhub import FinnhubAdapter
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.adapters.london_strategic_edge import (
    LondonStrategicEdgeAdapter,
)
from aurum_core.marketdata.adapters.massive import MassiveAdapter
from aurum_core.marketdata.adapters.oanda import OandaAdapter
from aurum_core.marketdata.adapters.twelve_data import TwelveDataAdapter
from aurum_core.marketdata.providers.base import (
    ProviderCapabilities,
    ProviderMetadata,
    RegisteredProvider,
)
from aurum_core.marketdata.providers.registry import ProviderRegistry
from aurum_core.marketdata.providers.selection import ProviderPriority

FIXTURE_PROVIDER_ID = "fixture"
LONDON_STRATEGIC_EDGE_PROVIDER_ID = "london_strategic_edge"
OANDA_PROVIDER_ID = "oanda"
TWELVE_DATA_PROVIDER_ID = "twelve_data"
MASSIVE_PROVIDER_ID = "massive"
FINNHUB_PROVIDER_ID = "finnhub"

_RESEARCHED_AT = datetime(2026, 7, 11, tzinfo=UTC)
"""When docs/28's live web research was performed — the `verified_at`
stamp for every Milestone 7 Part A candidate below. London Strategic
Edge uses the same date for its Milestone 6 re-verification (docs/06
§11), not its original Milestone 3 date, since that is the most recent
independent confirmation."""


def _fixture_provider(fixture_dir: Path) -> RegisteredProvider:
    adapter = FixtureFileAdapter(fixture_dir)
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id=FIXTURE_PROVIDER_ID,
            display_name="Synthetic Fixture (internal)",
            kind="synthetic_fixture",
            documentation_url=(
                "internal — no external vendor; see " "marketdata/adapters/fixture.py"
            ),
            verified_at=None,
            verification_notes=(
                "Internal, deterministic CSV fixtures (Milestone 2) — not a "
                "real vendor; excluded from `verified` status and from live "
                "provider selection priority by is_synthetic=True (docs/02 "
                "P-11)."
            ),
        ),
        capabilities=ProviderCapabilities(
            adapter_capabilities=adapter.capabilities,
            bid_ask_available=False,
            spread_available=False,
            tick_data_available=False,
            websocket_available=False,
            rest_available=False,
            authentication_method=None,
            wire_precision_documented=True,
            timestamp_format="ISO-8601 UTC string",
            timezone_documented="UTC",
            historical_depth_note="Whatever fixture files exist under the configured fixture_dir.",
            smallest_timeframe="1m",
            rate_limit_note=None,
            redistribution_allowed=None,
            local_storage_allowed=True,
            pricing_note="Free — internal test data, no vendor relationship.",
        ),
        adapter=adapter,
    )


def _london_strategic_edge_provider() -> RegisteredProvider:
    adapter = LondonStrategicEdgeAdapter()
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id=LONDON_STRATEGIC_EDGE_PROVIDER_ID,
            display_name="London Strategic Edge",
            kind="data_vendor",
            documentation_url="https://londonstrategicedge.com/api-documentation/",
            verified_at=_RESEARCHED_AT,
            verification_notes=(
                "docs/06 (Milestone 3), re-verified live Milestone 6: real "
                "vendor confirmed (londonstrategicedge.com, lse-data PyPI/"
                "GitHub); base URL, response JSON schema, and wire-level "
                "numeric precision remain unpublished; the only confirmed "
                "commodities symbol example is 'GC' (COT data), never "
                "'XAU/USD' — this adapter's symbol_format_example is a "
                "pattern inference, not a confirmed gold example."
            ),
        ),
        capabilities=ProviderCapabilities(
            adapter_capabilities=adapter.capabilities,
            bid_ask_available=True,
            spread_available=None,
            tick_data_available=True,
            websocket_available=True,
            rest_available=True,
            authentication_method="Single API key (constructor arg or LSE_API_KEY env var)",
            wire_precision_documented=False,
            timestamp_format="ISO 8601 string (format confirmed; UTC-vs-offset not shown)",
            timezone_documented=None,
            historical_depth_note="FX 'to 2009' (asset-class general); no commodities-specific figure published (docs/06 §6).",
            smallest_timeframe="1s",
            rate_limit_note="Free tier: 10 databank downloads/hour, <=1,000,000 rows/download (docs/06 §6); REST/WebSocket call-cadence limits not published.",
            redistribution_allowed=None,
            local_storage_allowed=None,
            pricing_note="One free API key tier confirmed; no paid-tier pricing published (docs/06 §3).",
        ),
        adapter=adapter,
    )


def _oanda_provider() -> RegisteredProvider:
    adapter = OandaAdapter()
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id=OANDA_PROVIDER_ID,
            display_name="OANDA (v20 REST API)",
            kind="broker_feed",
            documentation_url="https://developer.oanda.com/rest-live-v20/introduction/",
            verified_at=_RESEARCHED_AT,
            verification_notes=(
                "docs/28 §3: live web research against developer.oanda.com. "
                "Base URL, GET /v3/instruments/{instrument}/candles endpoint, "
                "and string-encoded DecimalNumber/PriceValue wire precision "
                "all confirmed from OANDA's own reference -- the ADR-0003 "
                "question every other candidate leaves unconfirmed. "
                "XAU/USD-specific historical depth and rate limits remain "
                "unconfirmed; 'XAU_USD' is a pattern inference from the "
                "confirmed 'EUR_USD' underscore convention, not a shown "
                "gold example."
            ),
        ),
        capabilities=ProviderCapabilities(
            adapter_capabilities=adapter.capabilities,
            bid_ask_available=True,
            spread_available=True,
            tick_data_available=True,
            websocket_available=None,
            rest_available=True,
            authentication_method="Personal access token (demo or live account, Account Management Portal)",
            wire_precision_documented=True,
            timestamp_format=None,
            timezone_documented=None,
            historical_depth_note=None,
            smallest_timeframe="S5",
            rate_limit_note=None,
            redistribution_allowed=None,
            local_storage_allowed=None,
            pricing_note="Free API access, gated only by holding a demo or live trading account -- no metered tier (docs/28 §3).",
        ),
        adapter=adapter,
    )


def _twelve_data_provider() -> RegisteredProvider:
    adapter = TwelveDataAdapter()
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id=TWELVE_DATA_PROVIDER_ID,
            display_name="Twelve Data",
            kind="data_vendor",
            documentation_url="https://twelvedata.com/docs",
            verified_at=_RESEARCHED_AT,
            verification_notes=(
                "docs/28 §5: /time_series confirmed to return OHLC as JSON "
                "strings (ADR-0003-favorable); XAU/USD confirmed as a "
                "listed commodity instrument. Free-tier gold-specific "
                "access and the full response envelope beyond the "
                "documented example field remain unconfirmed."
            ),
        ),
        capabilities=ProviderCapabilities(
            adapter_capabilities=adapter.capabilities,
            bid_ask_available=None,
            spread_available=None,
            tick_data_available=None,
            websocket_available=True,
            rest_available=True,
            authentication_method="API key (query param or Authorization header); public 'demo' key exists",
            wire_precision_documented=True,
            timestamp_format=None,
            timezone_documented=None,
            historical_depth_note=None,
            smallest_timeframe="1min",
            rate_limit_note="Free tier reported at 800 credits/day, 8 credits/minute (not independently re-derived from a primary pricing page, docs/28 §5).",
            redistribution_allowed=None,
            local_storage_allowed=None,
            pricing_note="Free tier exists; paid tiers add FIGI/pre-post-market/cross-listing features (docs/28 §5); commodities-specific gating unconfirmed.",
        ),
        adapter=adapter,
    )


def _massive_provider() -> RegisteredProvider:
    adapter = MassiveAdapter()
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id=MASSIVE_PROVIDER_ID,
            display_name="Massive.com (formerly Polygon.io)",
            kind="data_vendor",
            documentation_url="https://massive.com/docs/rest/forex/aggregates/custom-bars",
            verified_at=_RESEARCHED_AT,
            verification_notes=(
                "docs/28 §4: formerly Polygon.io, renamed 2025-10-30 -- a "
                "previously unrecorded finding in this project. Aggregates "
                "endpoint and C:<PAIR> ticker convention confirmed; OHLC "
                "confirmed returned as JSON numbers, not strings "
                "(ADR-0003-unfavorable); gold-specific ticker is a pattern "
                "inference from the confirmed C:EURUSD example."
            ),
        ),
        capabilities=ProviderCapabilities(
            adapter_capabilities=adapter.capabilities,
            bid_ask_available=None,
            spread_available=None,
            tick_data_available=True,
            websocket_available=True,
            rest_available=True,
            authentication_method="API key signup",
            wire_precision_documented=True,
            timestamp_format=None,
            timezone_documented=None,
            historical_depth_note=None,
            smallest_timeframe="minute",
            rate_limit_note="Free tier: 5 API requests/minute (confirmed, docs/28 §4); paid tiers remove the limit.",
            redistribution_allowed=None,
            local_storage_allowed=None,
            pricing_note="Free tier confirmed (5 req/min); paid-tier pricing figures not captured in this research pass.",
        ),
        adapter=adapter,
    )


def _finnhub_provider() -> RegisteredProvider:
    adapter = FinnhubAdapter()
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id=FINNHUB_PROVIDER_ID,
            display_name="Finnhub",
            kind="data_vendor",
            documentation_url="https://finnhub.io/docs/api/forex-candles",
            verified_at=_RESEARCHED_AT,
            verification_notes=(
                "docs/28 §6: Forex Candles endpoint confirmed to exist; "
                "Finnhub is a redistributor proxying upstream venues "
                "(confirmed OANDA/IC Markets). Gold/USD symbol is a pattern "
                "inference from the confirmed 'OANDA:XAU_GBP' example; "
                "wire-level numeric precision could not be confirmed at "
                "all in this research pass."
            ),
        ),
        capabilities=ProviderCapabilities(
            adapter_capabilities=adapter.capabilities,
            bid_ask_available=None,
            spread_available=None,
            tick_data_available=None,
            websocket_available=None,
            rest_available=True,
            authentication_method="API key (60 calls/min free, 2/min without)",
            wire_precision_documented=False,
            timestamp_format=None,
            timezone_documented=None,
            historical_depth_note=None,
            smallest_timeframe="1",
            rate_limit_note="60 calls/minute with a free key, 2/minute without (confirmed, docs/28 §6); forex/commodity-candle-specific tier gating unconfirmed.",
            redistribution_allowed=None,
            local_storage_allowed=None,
            pricing_note="Free tier confirmed to exist; forex/commodity-candle-specific paid-tier gating unconfirmed (docs/28 §6).",
        ),
        adapter=adapter,
    )


def build_provider_registry(*, fixture_dir: Path) -> ProviderRegistry:
    """Idempotent to call repeatedly (each call builds a fresh registry
    from the same fixed set of adapters — no state accumulates, mirroring
    `pipeline.strategy_bootstrap.build_strategy_registry`'s "safe to call
    every process start" convention)."""
    registry = ProviderRegistry()
    for provider in (
        _fixture_provider(fixture_dir),
        _london_strategic_edge_provider(),
        _oanda_provider(),
        _twelve_data_provider(),
        _massive_provider(),
        _finnhub_provider(),
    ):
        registry.register(provider)
    return registry


def default_provider_priorities() -> tuple[ProviderPriority, ...]:
    """`docs/28` §11's recommendation, ranked: OANDA primary, Twelve Data
    failover, London Strategic Edge third, Massive.com fourth, Finnhub
    fifth. The fixture adapter is deliberately absent — see module
    docstring."""
    return (
        ProviderPriority(provider_id=OANDA_PROVIDER_ID, rank=1),
        ProviderPriority(provider_id=TWELVE_DATA_PROVIDER_ID, rank=2),
        ProviderPriority(provider_id=LONDON_STRATEGIC_EDGE_PROVIDER_ID, rank=3),
        ProviderPriority(provider_id=MASSIVE_PROVIDER_ID, rank=4),
        ProviderPriority(provider_id=FINNHUB_PROVIDER_ID, rank=5),
    )
