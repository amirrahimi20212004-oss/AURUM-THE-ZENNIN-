"""Initial Version-1 instrument configuration templates (Milestone 23
brief, deliverable 10): XAU/USD, EUR/USD, NAS100 — one metal, one forex
pair, one index, matching this milestone's initial target instruments.

Every field that is a genuine, vendor-independent fact (asset class,
base/quote currency, that these are cash/session instruments rather than
a continuous futures roll, and the timeframes this milestone intends to
import) is populated directly. Every field that actually depends on a
specific vendor's behaviour (price precision, tick size, trading
timezone, session calendar, weekend/DST rules, volume semantics, bid/ask
availability) is left `None` and disclosed via `requires_provider_
verification=True` plus a `verification_notes` explanation — "never
present unconfirmed facts as confirmed" (deliverable 10). No vendor
credentials exist in this environment (see the Milestone 23 completion
report), so none of these templates have been checked against a live
connection; `provider_symbol_map`'s OANDA entries follow OANDA's
publicly documented `BASE_QUOTE` naming convention (docs/28) but are
themselves unverified against a real OANDA account.
"""

from aurum_core.marketdata.instrument_registry import (
    InstrumentMetadata,
    register_instrument_metadata,
)

_TEMPLATE_METADATA_VERSION = "v1-unverified"

_EXPECTED_TIMEFRAMES = ("5m", "15m", "1h", "1d")

_UNCONFIRMED_NOTES = (
    "Vendor-dependent facts (price_precision, tick_size, trading_timezone, "
    "session_calendar_ref, weekend_rule, dst_behavior, volume_semantics, "
    "bid_ask_available) are unconfirmed: no vendor credentials exist in "
    "this environment (Milestone 23 completion report). "
    "provider_symbol_map's 'oanda' entry follows OANDA's publicly "
    "documented BASE_QUOTE symbol convention (docs/28) but has not been "
    "verified against a live, authenticated OANDA connection. Every field "
    "here must be reconfirmed against a real vendor connection before this "
    "instrument's data may be treated as production-grade."
)

XAU_USD_TEMPLATE = InstrumentMetadata(
    canonical_symbol="XAU/USD",
    metadata_version=_TEMPLATE_METADATA_VERSION,
    asset_class="metal",
    series_type="cash_session",
    base_currency="XAU",
    quote_currency="USD",
    price_precision=None,
    tick_size=None,
    trading_timezone=None,
    session_calendar_ref=None,
    weekend_rule=None,
    dst_behavior=None,
    expected_timeframes=_EXPECTED_TIMEFRAMES,
    volume_semantics="unknown",
    bid_ask_available=None,
    provider_symbol_map={"sample": "XAUUSD", "oanda": "XAU_USD"},
    requires_provider_verification=True,
    verification_notes=_UNCONFIRMED_NOTES,
)

EUR_USD_TEMPLATE = InstrumentMetadata(
    canonical_symbol="EUR/USD",
    metadata_version=_TEMPLATE_METADATA_VERSION,
    asset_class="forex",
    series_type="cash_session",
    base_currency="EUR",
    quote_currency="USD",
    price_precision=None,
    tick_size=None,
    trading_timezone=None,
    session_calendar_ref=None,
    weekend_rule=None,
    dst_behavior=None,
    expected_timeframes=_EXPECTED_TIMEFRAMES,
    volume_semantics="unknown",
    bid_ask_available=None,
    provider_symbol_map={"sample": "EURUSD", "oanda": "EUR_USD"},
    requires_provider_verification=True,
    verification_notes=_UNCONFIRMED_NOTES,
)

NAS100_TEMPLATE = InstrumentMetadata(
    canonical_symbol="NAS100",
    metadata_version=_TEMPLATE_METADATA_VERSION,
    asset_class="index",
    series_type="cash_session",
    base_currency=None,
    quote_currency="USD",
    price_precision=None,
    tick_size=None,
    trading_timezone=None,
    session_calendar_ref=None,
    weekend_rule=None,
    dst_behavior=None,
    expected_timeframes=_EXPECTED_TIMEFRAMES,
    volume_semantics="unknown",
    bid_ask_available=None,
    provider_symbol_map={"sample": "NAS100", "oanda": "NAS100_USD"},
    requires_provider_verification=True,
    verification_notes=_UNCONFIRMED_NOTES
    + " Additionally unconfirmed: whether any given vendor constructs "
    "this index series from a genuine cash/spot index feed versus an "
    "internally-rolled futures continuation — 'series_type=cash_session' "
    "here is Aurum's own declared modeling intent, not a vendor-confirmed "
    "fact about how the feed is built.",
)

V1_INSTRUMENT_TEMPLATES = (XAU_USD_TEMPLATE, EUR_USD_TEMPLATE, NAS100_TEMPLATE)


def register_v1_instrument_templates() -> None:
    """Idempotently seed all three Version-1 instrument templates
    (`register_instrument_metadata` is itself idempotent per
    `(canonical_symbol, metadata_version)`)."""
    for template in V1_INSTRUMENT_TEMPLATES:
        register_instrument_metadata(template)
