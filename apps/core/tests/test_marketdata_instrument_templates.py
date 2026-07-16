"""Tests for `instrument_templates` (Milestone 23, deliverable 10).
Requires a real Postgres with migrations applied."""

from aurum_core.marketdata.instrument_registry import get_instrument_metadata
from aurum_core.marketdata.instrument_templates import (
    V1_INSTRUMENT_TEMPLATES,
    V2_INSTRUMENT_TEMPLATES,
    register_v1_instrument_templates,
)


def test_three_v1_templates_declared() -> None:
    symbols = {t.canonical_symbol for t in V1_INSTRUMENT_TEMPLATES}
    assert symbols == {"XAU/USD", "EUR/USD", "NAS100"}


def test_three_v2_templates_declared_same_symbols() -> None:
    symbols = {t.canonical_symbol for t in V2_INSTRUMENT_TEMPLATES}
    assert symbols == {"XAU/USD", "EUR/USD", "NAS100"}


def test_every_template_requires_provider_verification() -> None:
    all_templates = (*V1_INSTRUMENT_TEMPLATES, *V2_INSTRUMENT_TEMPLATES)
    assert all(t.requires_provider_verification for t in all_templates)
    assert all(t.verification_notes.strip() for t in all_templates)


def test_register_v1_instrument_templates_is_idempotent() -> None:
    register_v1_instrument_templates()
    register_v1_instrument_templates()
    # "latest" (highest id) resolves to the v2 (London Strategic Edge
    # verified) version — v1-unverified rows are never removed, only
    # ever superseded by resolution order.
    for template in V2_INSTRUMENT_TEMPLATES:
        fetched = get_instrument_metadata(template.canonical_symbol)
        assert fetched.metadata_version == template.metadata_version


def test_v1_version_still_directly_retrievable_by_pinned_version() -> None:
    register_v1_instrument_templates()
    for template in V1_INSTRUMENT_TEMPLATES:
        fetched = get_instrument_metadata(
            template.canonical_symbol, metadata_version=template.metadata_version
        )
        assert fetched.metadata_version == "v1-unverified"


def test_sample_provider_symbols_resolve() -> None:
    register_v1_instrument_templates()
    xau = get_instrument_metadata("XAU/USD")
    assert xau.provider_symbol_map["sample"] == "XAUUSD"
    eur = get_instrument_metadata("EUR/USD")
    assert eur.provider_symbol_map["sample"] == "EURUSD"
    nas = get_instrument_metadata("NAS100")
    assert nas.provider_symbol_map["sample"] == "NAS100"


def test_london_strategic_edge_provider_symbols_resolve() -> None:
    register_v1_instrument_templates()
    xau = get_instrument_metadata("XAU/USD")
    assert xau.provider_symbol_map["london_strategic_edge"] == "XAU/USD"
    assert xau.price_precision == 3
    eur = get_instrument_metadata("EUR/USD")
    assert eur.provider_symbol_map["london_strategic_edge"] == "EUR/USD"
    nas = get_instrument_metadata("NAS100")
    assert nas.provider_symbol_map["london_strategic_edge"] == "NAS100/USD"
