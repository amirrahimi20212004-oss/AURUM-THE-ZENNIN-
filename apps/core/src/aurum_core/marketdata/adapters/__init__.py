"""Vendor-neutral historical market-data adapters (docs/04 §2).

Public interface — import from here, not the submodules directly.

Milestone 7 Part A (`docs/28`) researched seven new candidates beyond
`docs/06`'s London Strategic Edge. Four gained boundary-only adapters
here (OANDA, Twelve Data, Massive.com, Finnhub) — each had enough
vendor-confirmed capability data (a real symbol convention, resolution
enum, and endpoint or schema fact) to populate `AdapterCapabilities`
honestly. The remaining three deliberately did **not** get an adapter
module this milestone, each for a distinct, documented reason
(`docs/28` §7-9) rather than oversight: dxFeed publishes no self-serve
symbol/resolution/schema facts at all (sales-gated, not merely
undocumented — fabricating a `supported_resolutions` tuple for it would
be exactly the guessing this project's conventions prohibit); Databento's
confirmed gold coverage is CME `GC`/`MGC` **futures**, a different
product from spot XAU/USD, and treating them as interchangeable without
an explicit scope decision would misrepresent what the adapter serves;
MetaTrader 5 is a Windows-only desktop-terminal integration (confirmed
from PyPI's own wheel listing — no Linux/macOS build exists), an
architectural mismatch with this service's containerized Linux
deployment (docs/00 §14), not a credentials-only gap.
"""

from aurum_core.marketdata.adapters.base import (
    SUPPORTED_TIMEFRAMES,
    AdapterCapabilities,
    HistoricalBar,
    HistoricalMarketDataAdapter,
    VendorAdapterUnavailableError,
)
from aurum_core.marketdata.adapters.finnhub import FinnhubAdapter, FinnhubConfig
from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.adapters.london_strategic_edge import (
    LondonStrategicEdgeAdapter,
    LondonStrategicEdgeConfig,
)
from aurum_core.marketdata.adapters.massive import MassiveAdapter, MassiveConfig
from aurum_core.marketdata.adapters.oanda import OandaAdapter, OandaConfig
from aurum_core.marketdata.adapters.twelve_data import (
    TwelveDataAdapter,
    TwelveDataConfig,
)

__all__ = [
    "SUPPORTED_TIMEFRAMES",
    "AdapterCapabilities",
    "FinnhubAdapter",
    "FinnhubConfig",
    "FixtureFileAdapter",
    "HistoricalBar",
    "HistoricalMarketDataAdapter",
    "LondonStrategicEdgeAdapter",
    "LondonStrategicEdgeConfig",
    "MassiveAdapter",
    "MassiveConfig",
    "OandaAdapter",
    "OandaConfig",
    "TwelveDataAdapter",
    "TwelveDataConfig",
    "VendorAdapterUnavailableError",
]
