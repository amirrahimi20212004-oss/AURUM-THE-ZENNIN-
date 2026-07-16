"""Tests for `instrument_registry` (Milestone 23, deliverable 2).
Requires a real Postgres with migrations applied.

Every canonical_symbol/provider_symbol used here is uuid-suffixed:
`register_instrument_metadata` is idempotent on `(canonical_symbol,
metadata_version)`, and this test DB is persistent across runs — a
fixed literal symbol would silently reuse a row (and its old field
values) from a previous run instead of exercising this run's own
registration (see memory: Test Isolation Pattern)."""

import uuid

import pytest

from aurum_core.marketdata.instrument_registry import (
    InstrumentMetadata,
    UnknownInstrumentError,
    get_instrument_metadata,
    register_instrument_metadata,
    resolve_canonical_symbol,
    try_get_instrument_metadata,
)


def _unique(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def _template(**overrides: object) -> InstrumentMetadata:
    defaults: dict[str, object] = {
        "canonical_symbol": _unique("TEST/REG"),
        "metadata_version": "v-test-1",
        "asset_class": "forex",
        "series_type": "cash_session",
        "base_currency": "TST",
        "quote_currency": "REG",
        "price_precision": None,
        "tick_size": None,
        "trading_timezone": None,
        "session_calendar_ref": None,
        "weekend_rule": None,
        "dst_behavior": None,
        "expected_timeframes": ("5m", "1h"),
        "volume_semantics": "unknown",
        "bid_ask_available": None,
        "provider_symbol_map": {"sample": _unique("TESTSYM")},
        "requires_provider_verification": True,
        "verification_notes": "unit test template, unconfirmed by design",
    }
    defaults.update(overrides)
    return InstrumentMetadata(**defaults)  # type: ignore[arg-type]


def test_register_and_get_instrument_metadata_round_trips() -> None:
    template = _template()
    register_instrument_metadata(template)
    fetched = get_instrument_metadata(template.canonical_symbol)
    assert fetched.canonical_symbol == template.canonical_symbol
    assert fetched.provider_symbol_map == template.provider_symbol_map


def test_register_is_idempotent_on_same_version() -> None:
    template = _template()
    register_instrument_metadata(template)
    register_instrument_metadata(template)  # must not raise / must not duplicate
    fetched = get_instrument_metadata(template.canonical_symbol)
    assert fetched.metadata_version == "v-test-1"
    assert fetched.provider_symbol_map == template.provider_symbol_map


def test_unknown_instrument_raises() -> None:
    with pytest.raises(UnknownInstrumentError):
        get_instrument_metadata(_unique("TEST/NEVER-REGISTERED"))


def test_try_get_returns_none_for_unknown() -> None:
    assert try_get_instrument_metadata(_unique("TEST/NEVER-REGISTERED")) is None


def test_resolve_canonical_symbol_maps_provider_symbol() -> None:
    template = _template()
    register_instrument_metadata(template)
    resolved = resolve_canonical_symbol(
        source_provider="sample", provider_symbol=template.provider_symbol_map["sample"]
    )
    assert resolved == template.canonical_symbol


def test_resolve_canonical_symbol_returns_none_for_unmapped_symbol() -> None:
    assert (
        resolve_canonical_symbol(
            source_provider="sample", provider_symbol=_unique("NOSUCHSYMBOL")
        )
        is None
    )


def test_requires_verification_without_notes_rejected() -> None:
    with pytest.raises(ValueError, match="verification_notes"):
        _template(requires_provider_verification=True, verification_notes="")
