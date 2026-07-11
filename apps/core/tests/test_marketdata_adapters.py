"""Adapter contract tests (docs/04 §2: replaceability is the point — the
same test body proves both adapters satisfy `HistoricalMarketDataAdapter`
"schema-identically"). No DB required — adapters are pure/file-based.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from aurum_core.marketdata import (
    SUPPORTED_TIMEFRAMES,
    FixtureFileAdapter,
    HistoricalMarketDataAdapter,
    LondonStrategicEdgeAdapter,
    LondonStrategicEdgeConfig,
    VendorAdapterUnavailableError,
)

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def _fixture_adapter() -> FixtureFileAdapter:
    return FixtureFileAdapter(_FIXTURE_DIR)


@pytest.mark.parametrize(
    "adapter",
    [_fixture_adapter(), LondonStrategicEdgeAdapter()],
    ids=["fixture", "london_strategic_edge"],
)
def test_adapter_satisfies_protocol(
    adapter: HistoricalMarketDataAdapter,
) -> None:
    assert isinstance(adapter, HistoricalMarketDataAdapter)


@pytest.mark.parametrize(
    "adapter",
    [_fixture_adapter(), LondonStrategicEdgeAdapter()],
    ids=["fixture", "london_strategic_edge"],
)
def test_adapter_declares_real_capabilities(
    adapter: HistoricalMarketDataAdapter,
) -> None:
    capabilities = adapter.capabilities
    assert capabilities.vendor_id
    assert capabilities.adapter_version
    assert capabilities.symbol_format_example == "XAU/USD"
    assert set(SUPPORTED_TIMEFRAMES).issubset(set(capabilities.supported_resolutions))


def test_fixture_adapter_is_synthetic() -> None:
    assert _fixture_adapter().capabilities.is_synthetic is True


def test_london_strategic_edge_adapter_is_not_synthetic() -> None:
    # Declares real vendor data (docs/04 §2's capability-declaration
    # obligation) even though it cannot actually serve any (see its
    # module docstring) — is_synthetic describes what the vendor *would*
    # supply, not this adapter's current usability.
    assert LondonStrategicEdgeAdapter().capabilities.is_synthetic is False


def test_fixture_adapter_yields_bars_in_range_ascending() -> None:
    adapter = _fixture_adapter()
    bars = list(
        adapter.fetch_historical_bars(
            instrument="XAU/USD",
            resolution="1m",
            start=datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
            end=datetime(2024, 1, 2, 0, 5, tzinfo=UTC),
        )
    )
    assert len(bars) == 5
    assert [bar.open_time for bar in bars] == sorted(bar.open_time for bar in bars)
    for bar in bars:
        assert bar.vendor == "fixture"
        assert bar.instrument == "XAU/USD"
        assert bar.resolution == "1m"
        assert isinstance(bar.open, str)  # never a float


def test_fixture_adapter_excludes_bars_outside_range() -> None:
    adapter = _fixture_adapter()
    bars = list(
        adapter.fetch_historical_bars(
            instrument="XAU/USD",
            resolution="1m",
            start=datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
            end=datetime(2024, 1, 2, 0, 1, tzinfo=UTC),
        )
    )
    assert len(bars) == 1
    assert bars[0].open_time == datetime(2024, 1, 2, 0, 0, tzinfo=UTC)


def test_fixture_adapter_raises_on_unknown_instrument() -> None:
    adapter = _fixture_adapter()
    with pytest.raises(FileNotFoundError):
        list(
            adapter.fetch_historical_bars(
                instrument="EUR/USD",
                resolution="1m",
                start=datetime(2024, 1, 2, tzinfo=UTC),
                end=datetime(2024, 1, 2, 1, tzinfo=UTC),
            )
        )


def test_fixture_adapter_is_deterministic_across_calls() -> None:
    adapter = _fixture_adapter()

    def _fetch() -> list[tuple[object, str, str]]:
        return [
            (b.open_time, b.open, b.close)
            for b in adapter.fetch_historical_bars(
                instrument="XAU/USD",
                resolution="1m",
                start=datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
                end=datetime(2024, 1, 2, 0, 10, tzinfo=UTC),
            )
        ]

    assert _fetch() == _fetch()


def test_london_strategic_edge_adapter_raises_deterministically_on_fetch() -> None:
    adapter = LondonStrategicEdgeAdapter()
    with pytest.raises(VendorAdapterUnavailableError, match="B-01"):
        list(
            adapter.fetch_historical_bars(
                instrument="XAU/USD",
                resolution="1m",
                start=datetime(2024, 1, 2, tzinfo=UTC),
                end=datetime(2024, 1, 2, 1, tzinfo=UTC),
            )
        )


def test_london_strategic_edge_adapter_raises_regardless_of_configured_key() -> None:
    """Never a silent, fabricated success even if an API key is present
    — the blocker is the unverified endpoint/precision contract, not
    merely missing credentials (see module docstring)."""
    adapter = LondonStrategicEdgeAdapter(
        LondonStrategicEdgeConfig(api_key="some-configured-key")
    )
    with pytest.raises(VendorAdapterUnavailableError):
        list(
            adapter.fetch_historical_bars(
                instrument="XAU/USD",
                resolution="1m",
                start=datetime(2024, 1, 2, tzinfo=UTC),
                end=datetime(2024, 1, 2, 1, tzinfo=UTC),
            )
        )
