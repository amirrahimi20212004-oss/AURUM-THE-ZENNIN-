"""marketdata — vendor adapters, idempotent historical ingestion, L0/L1/L2
data layers, integrity, MarketView, deterministic replay (docs/03 §3;
docs/04). Owns schema `marketdata`. See README.md for the Milestone 2
scope and its vendor/session blockers.

Public interface — import from here, not the submodules directly.
"""

from aurum_core.marketdata.adapters import (
    SUPPORTED_TIMEFRAMES,
    AdapterCapabilities,
    FinnhubAdapter,
    FinnhubConfig,
    FixtureFileAdapter,
    HistoricalBar,
    HistoricalMarketDataAdapter,
    LondonStrategicEdgeAdapter,
    LondonStrategicEdgeConfig,
    MassiveAdapter,
    MassiveConfig,
    OandaAdapter,
    OandaConfig,
    TwelveDataAdapter,
    TwelveDataConfig,
    VendorAdapterUnavailableError,
)
from aurum_core.marketdata.candles import (
    CURRENT_CANDLE_BUILD_VERSION,
    DAILY_TIMEFRAME,
    TIMEFRAME_SECONDS,
    CandleBuildSummary,
    build_candles,
    build_daily_candles,
)
from aurum_core.marketdata.ingestion import (
    ImportBatchSummary,
    UnsupportedTimeframeError,
    get_batch_status,
    ingest_historical_bars,
)
from aurum_core.marketdata.integrity import (
    IntegrityFinding,
    IntegrityReport,
    check_duplicate_candles,
    check_invalid_ohlc_candles,
    check_missing_intervals,
    check_out_of_order_arrivals,
    check_stale_data,
    check_unsupported_timeframe,
    check_vendor_precision_inconsistency,
    run_integrity_checks,
    validate_utc_timestamp,
)
from aurum_core.marketdata.lineage import LineageWalk, walk_candle_lineage
from aurum_core.marketdata.market_view import (
    MarketView,
    ServedCandle,
    build_market_view,
)
from aurum_core.marketdata.normalisation import (
    CURRENT_NORMALISATION_VERSION,
    NormalisationSummary,
    normalise_raw_bars,
)
from aurum_core.marketdata.reconciliation import (
    Discrepancy,
    ReconciliationReport,
    reconcile,
)
from aurum_core.marketdata.replay import HistoricalReplayer, ReplaySummary

__all__ = [
    "CURRENT_CANDLE_BUILD_VERSION",
    "CURRENT_NORMALISATION_VERSION",
    "DAILY_TIMEFRAME",
    "SUPPORTED_TIMEFRAMES",
    "TIMEFRAME_SECONDS",
    "AdapterCapabilities",
    "CandleBuildSummary",
    "Discrepancy",
    "FinnhubAdapter",
    "FinnhubConfig",
    "FixtureFileAdapter",
    "HistoricalBar",
    "HistoricalMarketDataAdapter",
    "HistoricalReplayer",
    "ImportBatchSummary",
    "IntegrityFinding",
    "IntegrityReport",
    "LineageWalk",
    "LondonStrategicEdgeAdapter",
    "LondonStrategicEdgeConfig",
    "MarketView",
    "MassiveAdapter",
    "MassiveConfig",
    "NormalisationSummary",
    "OandaAdapter",
    "OandaConfig",
    "ReconciliationReport",
    "ReplaySummary",
    "ServedCandle",
    "TwelveDataAdapter",
    "TwelveDataConfig",
    "UnsupportedTimeframeError",
    "VendorAdapterUnavailableError",
    "build_candles",
    "build_daily_candles",
    "build_market_view",
    "check_duplicate_candles",
    "check_invalid_ohlc_candles",
    "check_missing_intervals",
    "check_out_of_order_arrivals",
    "check_stale_data",
    "check_unsupported_timeframe",
    "check_vendor_precision_inconsistency",
    "get_batch_status",
    "ingest_historical_bars",
    "normalise_raw_bars",
    "reconcile",
    "run_integrity_checks",
    "validate_utc_timestamp",
    "walk_candle_lineage",
]
