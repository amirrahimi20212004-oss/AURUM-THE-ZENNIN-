"""Contract tests for the four Milestone 7 Part A boundary-only adapters
(OANDA, Twelve Data, Massive.com, Finnhub — `docs/28`). Separate from
`test_marketdata_adapters.py` (Milestones 2/6) because each of these
declares its own vendor-native `symbol_format_example` and
`supported_resolutions` rather than the `"XAU/USD"`/Aurum-timeframe
convention that file's shared parametrize asserts — a real difference
between vendor capability conventions, not an oversight (see each
adapter's module docstring and `docs/28` §10).
"""

from datetime import UTC, datetime

import pytest

from aurum_core.marketdata import (
    FinnhubAdapter,
    HistoricalMarketDataAdapter,
    MassiveAdapter,
    OandaAdapter,
    TwelveDataAdapter,
    VendorAdapterUnavailableError,
)
from aurum_core.marketdata.adapters.finnhub import FinnhubConfig
from aurum_core.marketdata.adapters.massive import MassiveConfig
from aurum_core.marketdata.adapters.oanda import OandaConfig
from aurum_core.marketdata.adapters.twelve_data import TwelveDataConfig

_ADAPTERS = [OandaAdapter(), TwelveDataAdapter(), MassiveAdapter(), FinnhubAdapter()]
_IDS = ["oanda", "twelve_data", "massive", "finnhub"]


@pytest.mark.parametrize("adapter", _ADAPTERS, ids=_IDS)
def test_adapter_satisfies_protocol(adapter: HistoricalMarketDataAdapter) -> None:
    assert isinstance(adapter, HistoricalMarketDataAdapter)


@pytest.mark.parametrize("adapter", _ADAPTERS, ids=_IDS)
def test_adapter_declares_real_non_empty_capabilities(
    adapter: HistoricalMarketDataAdapter,
) -> None:
    capabilities = adapter.capabilities
    assert capabilities.vendor_id
    assert capabilities.adapter_version
    assert capabilities.symbol_format_example
    assert len(capabilities.supported_resolutions) > 0
    assert capabilities.supports_historical_bars is True


@pytest.mark.parametrize("adapter", _ADAPTERS, ids=_IDS)
def test_adapter_is_not_synthetic(adapter: HistoricalMarketDataAdapter) -> None:
    # Declares real vendor data (docs/04 §2's capability-declaration
    # obligation) even though it cannot actually serve any -- is_synthetic
    # describes what the vendor would supply, not this adapter's current
    # usability (same convention as london_strategic_edge.py).
    assert adapter.capabilities.is_synthetic is False


@pytest.mark.parametrize("adapter", _ADAPTERS, ids=_IDS)
def test_adapter_raises_deterministically_on_fetch(
    adapter: HistoricalMarketDataAdapter,
) -> None:
    with pytest.raises(VendorAdapterUnavailableError, match="B-01"):
        list(
            adapter.fetch_historical_bars(
                instrument="XAU/USD",
                resolution="1m",
                start=datetime(2024, 1, 2, tzinfo=UTC),
                end=datetime(2024, 1, 2, 1, tzinfo=UTC),
            )
        )


def test_oanda_raises_regardless_of_configured_token() -> None:
    adapter = OandaAdapter(OandaConfig(account_token="configured-token"))
    with pytest.raises(VendorAdapterUnavailableError):
        list(
            adapter.fetch_historical_bars(
                instrument="XAU_USD",
                resolution="H1",
                start=datetime(2024, 1, 2, tzinfo=UTC),
                end=datetime(2024, 1, 2, 1, tzinfo=UTC),
            )
        )


def test_twelve_data_raises_regardless_of_configured_key() -> None:
    adapter = TwelveDataAdapter(TwelveDataConfig(api_key="configured-key"))
    with pytest.raises(VendorAdapterUnavailableError):
        list(
            adapter.fetch_historical_bars(
                instrument="XAU/USD",
                resolution="1h",
                start=datetime(2024, 1, 2, tzinfo=UTC),
                end=datetime(2024, 1, 2, 1, tzinfo=UTC),
            )
        )


def test_massive_raises_regardless_of_configured_key() -> None:
    adapter = MassiveAdapter(MassiveConfig(api_key="configured-key"))
    with pytest.raises(VendorAdapterUnavailableError):
        list(
            adapter.fetch_historical_bars(
                instrument="C:XAUUSD",
                resolution="minute",
                start=datetime(2024, 1, 2, tzinfo=UTC),
                end=datetime(2024, 1, 2, 1, tzinfo=UTC),
            )
        )


def test_finnhub_raises_regardless_of_configured_key() -> None:
    adapter = FinnhubAdapter(FinnhubConfig(api_key="configured-key"))
    with pytest.raises(VendorAdapterUnavailableError):
        list(
            adapter.fetch_historical_bars(
                instrument="OANDA:XAU_USD",
                resolution="60",
                start=datetime(2024, 1, 2, tzinfo=UTC),
                end=datetime(2024, 1, 2, 1, tzinfo=UTC),
            )
        )


@pytest.mark.parametrize(
    "adapter,expected_symbol",
    list(
        zip(
            _ADAPTERS,
            ["XAU_USD", "XAU/USD", "C:XAUUSD", "OANDA:XAU_USD"],
            strict=True,
        )
    ),
    ids=_IDS,
)
def test_adapter_symbol_convention_matches_its_own_vendor(
    adapter: HistoricalMarketDataAdapter, expected_symbol: str
) -> None:
    # Each vendor's own native symbol convention (docs/28), not forced
    # into a shared "XAU/USD" shape -- that normalisation, if ever
    # needed, is L0/L1 ingestion's job, not a capability declaration's.
    assert adapter.capabilities.symbol_format_example == expected_symbol
