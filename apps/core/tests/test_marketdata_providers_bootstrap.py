"""`marketdata.providers.bootstrap` tests (Milestone 7): the assembled
default `ProviderRegistry` and the docs/28 §11 priority ordering. No
database required — `build_provider_registry` only constructs objects,
it does not call any adapter's `fetch_historical_bars` or write audit
events.
"""

from pathlib import Path

from aurum_core.marketdata.providers.bootstrap import (
    FINNHUB_PROVIDER_ID,
    FIXTURE_PROVIDER_ID,
    LONDON_STRATEGIC_EDGE_PROVIDER_ID,
    MASSIVE_PROVIDER_ID,
    OANDA_PROVIDER_ID,
    TWELVE_DATA_PROVIDER_ID,
    build_provider_registry,
    default_provider_priorities,
)

_FIXTURE_DIR = Path(__file__).resolve().parent / "support" / "fixtures" / "marketdata"

_ALL_PROVIDER_IDS = {
    FIXTURE_PROVIDER_ID,
    LONDON_STRATEGIC_EDGE_PROVIDER_ID,
    OANDA_PROVIDER_ID,
    TWELVE_DATA_PROVIDER_ID,
    MASSIVE_PROVIDER_ID,
    FINNHUB_PROVIDER_ID,
}


def test_build_provider_registry_registers_every_researched_provider() -> None:
    registry = build_provider_registry(fixture_dir=_FIXTURE_DIR)
    ids = {p.metadata.provider_id for p in registry.list_providers()}
    assert ids == _ALL_PROVIDER_IDS


def test_build_provider_registry_is_idempotent_across_calls() -> None:
    first = build_provider_registry(fixture_dir=_FIXTURE_DIR)
    second = build_provider_registry(fixture_dir=_FIXTURE_DIR)
    first_ids = {p.metadata.provider_id for p in first.list_providers()}
    second_ids = {p.metadata.provider_id for p in second.list_providers()}
    assert first_ids == second_ids


def test_every_registered_provider_declares_non_empty_capabilities() -> None:
    registry = build_provider_registry(fixture_dir=_FIXTURE_DIR)
    for provider in registry.list_providers():
        assert provider.capabilities.vendor_id
        assert provider.metadata.provider_id
        assert provider.metadata.display_name


def test_only_fixture_provider_is_synthetic() -> None:
    registry = build_provider_registry(fixture_dir=_FIXTURE_DIR)
    for provider in registry.list_providers():
        is_synthetic = provider.capabilities.adapter_capabilities.is_synthetic
        if provider.metadata.provider_id == FIXTURE_PROVIDER_ID:
            assert is_synthetic is True
        else:
            assert is_synthetic is False


def test_default_provider_priorities_matches_docs_28_recommendation() -> None:
    priorities = default_provider_priorities()
    ranked = {p.provider_id: p.rank for p in priorities}
    assert ranked[OANDA_PROVIDER_ID] == 1
    assert ranked[TWELVE_DATA_PROVIDER_ID] == 2
    assert ranked[LONDON_STRATEGIC_EDGE_PROVIDER_ID] == 3
    assert ranked[MASSIVE_PROVIDER_ID] == 4
    assert ranked[FINNHUB_PROVIDER_ID] == 5


def test_default_provider_priorities_excludes_the_fixture_adapter() -> None:
    priorities = default_provider_priorities()
    assert FIXTURE_PROVIDER_ID not in {p.provider_id for p in priorities}


def test_default_provider_priorities_only_covers_registered_providers() -> None:
    registry = build_provider_registry(fixture_dir=_FIXTURE_DIR)
    registered_ids = {p.metadata.provider_id for p in registry.list_providers()}
    priority_ids = {p.provider_id for p in default_provider_priorities()}
    assert priority_ids.issubset(registered_ids)


def test_wire_precision_is_a_known_fact_for_exactly_three_real_providers() -> None:
    # docs/28: wire_precision_documented=True means "we know the answer,"
    # not "the answer is ADR-0003-favorable" -- OANDA and Twelve Data are
    # documented AND favorable (string-encoded); Massive.com is
    # documented but unfavorable (JSON numbers); London Strategic Edge
    # and Finnhub remain genuinely unconfirmed either way. This test
    # guards the "known vs. unknown" split against silent drift, not the
    # separate favorable/unfavorable judgement (docs/28 §11's own job).
    registry = build_provider_registry(fixture_dir=_FIXTURE_DIR)
    documented = {
        p.metadata.provider_id
        for p in registry.list_providers()
        if p.capabilities.wire_precision_documented is True
        and p.metadata.provider_id != FIXTURE_PROVIDER_ID
    }
    assert documented == {
        OANDA_PROVIDER_ID,
        TWELVE_DATA_PROVIDER_ID,
        MASSIVE_PROVIDER_ID,
    }
