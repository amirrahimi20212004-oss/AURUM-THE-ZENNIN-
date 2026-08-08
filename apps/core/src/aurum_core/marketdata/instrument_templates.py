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

# ---------------------------------------------------------------------------
# v2: London Strategic Edge provider mappings (ADR-0024).
#
# A live, human-directed, read-only investigation (never committed, key
# never written to any tracked file) confirmed these exact provider symbols
# against the vendor's own `/vault/catalog` endpoint, and confirmed
# XAU/USD's true native precision on that vendor's feed specifically (see
# `dataset_vendor_lse.py`'s module docstring and ADR-0024 for the full
# evidence). Registered as new versions, never as edits to the `v1-
# unverified` rows above — insert-only, same discipline as every other
# versioned record in this platform.
# ---------------------------------------------------------------------------

_TEMPLATE_METADATA_VERSION_V2 = "v2-lse-verified"

_LSE_UNCONFIRMED_NOTES_SUFFIX = (
    " London Strategic Edge ('{}' provider_symbol_map entry): confirmed "
    "directly against the vendor's own /vault/catalog and /vault/candles "
    "endpoints during a live, human-directed investigation (ADR-0024) — "
    "the provider symbol and, for XAU/USD only, price_precision. Every "
    "other vendor-dependent field (trading_timezone, session_calendar_ref, "
    "weekend_rule, dst_behavior, volume_semantics, bid_ask_available) "
    "remains unconfirmed even for this vendor: no bid/ask fields exist on "
    "its /candles response at all (bid_ask_available stays None, not "
    "False, since other endpoints were not checked), and volume semantics "
    "(tick count vs. real traded volume) are undocumented, so "
    "volume_semantics stays 'unknown'. The underlying investigation "
    "sampled ~2,000 XAU/USD bars over one ~3-month window (2026-04 to "
    "2026-07) — strong, direct evidence, not an exhaustive, all-history "
    "guarantee."
)

XAU_USD_TEMPLATE_V2 = InstrumentMetadata(
    canonical_symbol="XAU/USD",
    metadata_version=_TEMPLATE_METADATA_VERSION_V2,
    asset_class="metal",
    series_type="cash_session",
    base_currency="XAU",
    quote_currency="USD",
    price_precision=3,
    tick_size=None,
    trading_timezone=None,
    session_calendar_ref=None,
    weekend_rule=None,
    dst_behavior=None,
    expected_timeframes=_EXPECTED_TIMEFRAMES,
    volume_semantics="unknown",
    bid_ask_available=None,
    provider_symbol_map={
        "sample": "XAUUSD",
        "oanda": "XAU_USD",
        "london_strategic_edge": "XAU/USD",
    },
    requires_provider_verification=True,
    verification_notes=_UNCONFIRMED_NOTES
    + _LSE_UNCONFIRMED_NOTES_SUFFIX.format("london_strategic_edge")
    + " price_precision=3 (tenth-of-a-cent, $0.001/oz) is confirmed "
    "specifically for this vendor's own feed — not a universal claim "
    "about XAU/USD across every vendor.",
)

EUR_USD_TEMPLATE_V2 = InstrumentMetadata(
    canonical_symbol="EUR/USD",
    metadata_version=_TEMPLATE_METADATA_VERSION_V2,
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
    provider_symbol_map={
        "sample": "EURUSD",
        "oanda": "EUR_USD",
        "london_strategic_edge": "EUR/USD",
    },
    requires_provider_verification=True,
    verification_notes=_UNCONFIRMED_NOTES
    + _LSE_UNCONFIRMED_NOTES_SUFFIX.format("london_strategic_edge")
    + " Its price_precision was not rigorously investigated the way "
    "XAU/USD's was (observed values were clean, max 5 decimal places — "
    "the standard forex pip/pipette convention — but not exhaustively "
    "characterised), so it is deliberately left unclaimed here.",
)

NAS100_TEMPLATE_V2 = InstrumentMetadata(
    canonical_symbol="NAS100",
    metadata_version=_TEMPLATE_METADATA_VERSION_V2,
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
    provider_symbol_map={
        "sample": "NAS100",
        "oanda": "NAS100_USD",
        "london_strategic_edge": "NAS100/USD",
    },
    requires_provider_verification=True,
    verification_notes=_UNCONFIRMED_NOTES
    + _LSE_UNCONFIRMED_NOTES_SUFFIX.format("london_strategic_edge")
    + " Its price_precision was not rigorously investigated the way "
    "XAU/USD's was (observed values were clean at 2 decimal places, but "
    "not exhaustively characterised), so it is deliberately left "
    "unclaimed here. Additionally unconfirmed: whether this vendor "
    "constructs this index series from a genuine cash/spot index feed "
    "versus an internally-rolled futures continuation.",
)

V2_INSTRUMENT_TEMPLATES = (
    XAU_USD_TEMPLATE_V2,
    EUR_USD_TEMPLATE_V2,
    NAS100_TEMPLATE_V2,
)

# ---------------------------------------------------------------------------
# v3: vendor-confirmed session facts, XAU/USD only (docs/06 §16, docs/07 §3a).
#
# A live probe against the vendor's own /vault/candles endpoint returned
# exactly 23 1h candles per trading day on five sampled dates spanning
# 2022-01 -> 2026-07, and the measured gap sits at 17:00-18:00
# America/New_York — matching DOC-16 §1/§4's tier-[F] CME maintenance
# pause. DOC-16 §0 permits relying on an [F] mechanic only "after
# confirmation against the chosen vendor/venue"; that confirmation is
# what this version records.
#
# XAU/USD alone advances: NAS100 shows the same symptom (also CME-family)
# but has NOT been probed, and EUR/USD is interbank FX that genuinely
# trades continuously on weekdays, so both correctly stay at v2 with no
# session calendar. New version, never an edit to the v2 rows — the same
# insert-only discipline ADR-0024 established above, and a *required*
# one: `register_instrument_metadata` treats re-registering an existing
# `(canonical_symbol, metadata_version)` as a no-op, so amending fields
# under v2 would silently do nothing.
# ---------------------------------------------------------------------------

_TEMPLATE_METADATA_VERSION_V3 = "v3-session-confirmed"

XAU_USD_TEMPLATE_V3 = InstrumentMetadata(
    canonical_symbol="XAU/USD",
    metadata_version=_TEMPLATE_METADATA_VERSION_V3,
    asset_class="metal",
    series_type="cash_session",
    base_currency="XAU",
    quote_currency="USD",
    price_precision=3,
    tick_size=None,
    trading_timezone="America/New_York",
    session_calendar_ref="cme-metals-v1",
    weekend_rule=None,
    dst_behavior=None,
    expected_timeframes=_EXPECTED_TIMEFRAMES,
    volume_semantics="unknown",
    bid_ask_available=None,
    provider_symbol_map={
        "sample": "XAUUSD",
        "oanda": "XAU_USD",
        "london_strategic_edge": "XAU/USD",
    },
    requires_provider_verification=True,
    verification_notes=XAU_USD_TEMPLATE_V2.verification_notes
    + " Session facts additionally confirmed (docs/06 §16, Milestone 73): "
    "23h per trading day across five sampled dates 2022-01 to 2026-07, "
    "daily closure 17:00-18:00 America/New_York, weekly reopen Sunday "
    "18:00 America/New_York — consumed by marketdata.integrity via "
    "docs/07 §3a. trading_timezone and session_calendar_ref are therefore "
    "no longer placeholders. weekend_rule/dst_behavior remain None (both "
    "are now expressed by the session calendar itself rather than as "
    "free-text fields), and bid_ask_available remains None — B-03 is "
    "still open, and this confirmation did not address it.",
)

V3_INSTRUMENT_TEMPLATES = (XAU_USD_TEMPLATE_V3,)


def register_v1_instrument_templates() -> None:
    """Idempotently seed every registered Version-1 instrument template
    version, v1 through the latest (`register_instrument_metadata` is
    itself idempotent per `(canonical_symbol, metadata_version)`) — v1
    rows are never edited or removed, only ever superseded by a later
    version resolving as "latest" via `get_instrument_metadata`'s own
    highest-id lookup."""
    for template in (
        *V1_INSTRUMENT_TEMPLATES,
        *V2_INSTRUMENT_TEMPLATES,
        *V3_INSTRUMENT_TEMPLATES,
    ):
        register_instrument_metadata(template)
