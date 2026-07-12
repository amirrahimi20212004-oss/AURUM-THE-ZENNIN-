"""`marketdata.providers.base` tests (Milestone 7 Part B): `ProviderMetadata`/
`ProviderCapabilities` validation and `fetch_historical_bars_safely`'s
"never raises, returns None instead" contract. No database required.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.adapters.london_strategic_edge import (
    LondonStrategicEdgeAdapter,
)
from aurum_core.marketdata.providers.base import (
    ProviderCapabilities,
    ProviderMetadata,
    RegisteredProvider,
    fetch_historical_bars_safely,
)

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def test_provider_metadata_rejects_empty_provider_id() -> None:
    with pytest.raises(ValueError):
        ProviderMetadata(
            provider_id="",
            display_name="X",
            kind="data_vendor",
            documentation_url="https://example.com",
            verified_at=None,
            verification_notes="",
        )


def test_provider_metadata_rejects_empty_display_name() -> None:
    with pytest.raises(ValueError):
        ProviderMetadata(
            provider_id="x",
            display_name="   ",
            kind="data_vendor",
            documentation_url="https://example.com",
            verified_at=None,
            verification_notes="",
        )


def test_provider_capabilities_exposes_vendor_id_from_adapter_capabilities() -> None:
    adapter = FixtureFileAdapter(_FIXTURE_DIR)
    capabilities = ProviderCapabilities(
        adapter_capabilities=adapter.capabilities,
        bid_ask_available=False,
        spread_available=False,
        tick_data_available=False,
        websocket_available=False,
        rest_available=False,
        authentication_method=None,
        wire_precision_documented=True,
        timestamp_format=None,
        timezone_documented=None,
        historical_depth_note=None,
        smallest_timeframe="1m",
        rate_limit_note=None,
        redistribution_allowed=None,
        local_storage_allowed=True,
        pricing_note=None,
    )
    assert capabilities.vendor_id == adapter.capabilities.vendor_id == "fixture"


def _registered_fixture_provider() -> RegisteredProvider:
    adapter = FixtureFileAdapter(_FIXTURE_DIR)
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id="fixture",
            display_name="Synthetic Fixture",
            kind="synthetic_fixture",
            documentation_url="internal",
            verified_at=None,
            verification_notes="internal",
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
            timestamp_format=None,
            timezone_documented=None,
            historical_depth_note=None,
            smallest_timeframe="1m",
            rate_limit_note=None,
            redistribution_allowed=None,
            local_storage_allowed=True,
            pricing_note=None,
        ),
        adapter=adapter,
    )


def _registered_blocked_provider() -> RegisteredProvider:
    adapter = LondonStrategicEdgeAdapter()
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id="london_strategic_edge",
            display_name="London Strategic Edge",
            kind="data_vendor",
            documentation_url="https://londonstrategicedge.com/api-documentation/",
            verified_at=None,
            verification_notes="boundary only",
        ),
        capabilities=ProviderCapabilities(
            adapter_capabilities=adapter.capabilities,
            bid_ask_available=True,
            spread_available=None,
            tick_data_available=True,
            websocket_available=True,
            rest_available=True,
            authentication_method="API key",
            wire_precision_documented=False,
            timestamp_format=None,
            timezone_documented=None,
            historical_depth_note=None,
            smallest_timeframe="1s",
            rate_limit_note=None,
            redistribution_allowed=None,
            local_storage_allowed=None,
            pricing_note=None,
        ),
        adapter=adapter,
    )


def test_fetch_historical_bars_safely_returns_bars_for_working_adapter() -> None:
    result = fetch_historical_bars_safely(
        _registered_fixture_provider(),
        instrument="XAU/USD",
        resolution="1m",
        start=datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
        end=datetime(2024, 1, 2, 0, 5, tzinfo=UTC),
    )
    assert result is not None
    assert len(list(result)) == 5


def test_fetch_historical_bars_safely_returns_none_instead_of_raising() -> None:
    result = fetch_historical_bars_safely(
        _registered_blocked_provider(),
        instrument="XAU/USD",
        resolution="1m",
        start=datetime(2024, 1, 2, tzinfo=UTC),
        end=datetime(2024, 1, 2, 1, 0, tzinfo=UTC),
    )
    assert result is None
