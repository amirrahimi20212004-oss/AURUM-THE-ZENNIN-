"""`marketdata.providers.snapshots` tests (Milestone 7 Part F). Needs
real Postgres (audit schema) — `build_provider_snapshot` always writes
an audit event on success.
"""

from datetime import UTC, datetime
from pathlib import Path

from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.adapters.london_strategic_edge import (
    LondonStrategicEdgeAdapter,
)
from aurum_core.marketdata.providers.base import (
    ProviderCapabilities,
    ProviderMetadata,
    RegisteredProvider,
)
from aurum_core.marketdata.providers.snapshots import build_provider_snapshot

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def _fixture_provider() -> RegisteredProvider:
    adapter = FixtureFileAdapter(_FIXTURE_DIR)
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id="fixture",
            display_name="Synthetic Fixture",
            kind="synthetic_fixture",
            documentation_url="internal",
            verified_at=None,
            verification_notes="internal test fixture",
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
            historical_depth_note=None,
            smallest_timeframe="1m",
            rate_limit_note=None,
            redistribution_allowed=None,
            local_storage_allowed=True,
            pricing_note="free",
        ),
        adapter=adapter,
    )


def _blocked_provider() -> RegisteredProvider:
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


def test_build_provider_snapshot_returns_manifest_for_working_adapter() -> None:
    manifest = build_provider_snapshot(
        provider=_fixture_provider(),
        instrument="XAU/USD",
        resolution="1m",
        start=datetime(2024, 1, 2, 0, 0, tzinfo=UTC),
        end=datetime(2024, 1, 2, 0, 5, tzinfo=UTC),
        created_by="test-suite",
    )
    assert manifest is not None
    assert manifest.provider_id == "fixture"
    assert manifest.bar_count == 5
    assert manifest.snapshot_hash
    assert manifest.raw_payload_hash


def test_build_provider_snapshot_is_deterministic_for_the_same_inputs() -> None:
    start = datetime(2024, 1, 2, 0, 0, tzinfo=UTC)
    end = datetime(2024, 1, 2, 0, 5, tzinfo=UTC)
    first = build_provider_snapshot(
        provider=_fixture_provider(),
        instrument="XAU/USD",
        resolution="1m",
        start=start,
        end=end,
        created_by="test-suite",
    )
    second = build_provider_snapshot(
        provider=_fixture_provider(),
        instrument="XAU/USD",
        resolution="1m",
        start=start,
        end=end,
        created_by="test-suite",
    )
    assert first is not None and second is not None
    assert first.snapshot_hash == second.snapshot_hash
    assert first.raw_payload_hash == second.raw_payload_hash


def test_build_provider_snapshot_returns_none_for_blocked_adapter() -> None:
    manifest = build_provider_snapshot(
        provider=_blocked_provider(),
        instrument="XAU/USD",
        resolution="1m",
        start=datetime(2024, 1, 2, tzinfo=UTC),
        end=datetime(2024, 1, 2, 1, 0, tzinfo=UTC),
        created_by="test-suite",
    )
    assert manifest is None


def test_build_provider_snapshot_returns_none_when_no_bars_in_range() -> None:
    manifest = build_provider_snapshot(
        provider=_fixture_provider(),
        instrument="XAU/USD",
        resolution="1m",
        start=datetime(2099, 1, 1, tzinfo=UTC),
        end=datetime(2099, 1, 2, tzinfo=UTC),
        created_by="test-suite",
    )
    assert manifest is None
