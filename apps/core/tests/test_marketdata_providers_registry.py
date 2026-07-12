"""`marketdata.providers.registry` tests (Milestone 7 Part B): the
in-memory `ProviderRegistry` container. No database required.
"""

from pathlib import Path

import pytest

from aurum_core.marketdata.adapters.fixture import FixtureFileAdapter
from aurum_core.marketdata.providers.base import (
    ProviderCapabilities,
    ProviderMetadata,
    RegisteredProvider,
)
from aurum_core.marketdata.providers.registry import ProviderRegistry

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"


def _provider(provider_id: str) -> RegisteredProvider:
    adapter = FixtureFileAdapter(_FIXTURE_DIR)
    return RegisteredProvider(
        metadata=ProviderMetadata(
            provider_id=provider_id,
            display_name=provider_id,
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


def test_register_and_get_round_trips() -> None:
    registry = ProviderRegistry()
    provider = _provider("p1")
    registry.register(provider)
    assert registry.get("p1") is provider


def test_get_unknown_provider_raises_lookup_error() -> None:
    registry = ProviderRegistry()
    with pytest.raises(LookupError):
        registry.get("does-not-exist")


def test_list_providers_returns_sorted_by_provider_id() -> None:
    registry = ProviderRegistry()
    registry.register(_provider("zzz"))
    registry.register(_provider("aaa"))
    ids = [p.metadata.provider_id for p in registry.list_providers()]
    assert ids == ["aaa", "zzz"]


def test_re_registering_the_identical_object_is_a_no_op() -> None:
    registry = ProviderRegistry()
    provider = _provider("p1")
    registry.register(provider)
    registry.register(provider)  # same object, must not raise
    assert registry.list_providers() == (provider,)


def test_re_registering_a_different_object_under_the_same_id_raises() -> None:
    registry = ProviderRegistry()
    registry.register(_provider("p1"))
    with pytest.raises(ValueError):
        registry.register(_provider("p1"))
