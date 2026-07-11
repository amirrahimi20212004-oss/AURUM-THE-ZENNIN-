"""Vendor-neutral historical market-data adapters (docs/04 §2).

Public interface — import from here, not the submodules directly.
"""

from aurum_core.marketdata.adapters.base import (
    SUPPORTED_TIMEFRAMES,
    AdapterCapabilities,
    HistoricalBar,
    HistoricalMarketDataAdapter,
    VendorAdapterUnavailableError,
)
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.adapters.london_strategic_edge import (
    LondonStrategicEdgeAdapter,
    LondonStrategicEdgeConfig,
)

__all__ = [
    "SUPPORTED_TIMEFRAMES",
    "AdapterCapabilities",
    "FixtureFileAdapter",
    "HistoricalBar",
    "HistoricalMarketDataAdapter",
    "LondonStrategicEdgeAdapter",
    "LondonStrategicEdgeConfig",
    "VendorAdapterUnavailableError",
]
