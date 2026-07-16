"""Versioned instrument metadata registry for historical dataset import
and certification (Milestone 23 brief, deliverable 2).

`InstrumentMetadata` carries every vendor-agnostic fact
`dataset_import`/`dataset_certification`/`dataset_resampling` need about
an instrument, so those modules never hardcode a per-instrument
assumption directly — "do not encode provider-specific assumptions
directly into generic market-data logic" (deliverable 2). Registration is
insert-only and versioned (`metadata_version`): correcting a fact creates
a new version, the old one is never mutated (docs/02 P-06/P-10, the same
append-only discipline every other `marketdata` table already follows).

Many facts about the three Version-1 instruments this milestone
initially configures (`instrument_templates.py`) are not yet confirmed by
any vendor (no vendor credentials exist in this environment — see the
Milestone 23 completion report). Rather than guessing, those fields are
left `None` and `requires_provider_verification=True` records the
outstanding gap explicitly — "never present unconfirmed facts as
confirmed" (deliverable 10).
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal, get_args

from aurum_contracts import Price
from sqlalchemy import select

from aurum_core.marketdata.dataset_contract import AssetClass, VolumeType
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import InstrumentMetadataRecord

InstrumentSeriesType = Literal["cash_session", "continuous", "synthetic_test_only"]
"""What kind of series this instrument's bars actually represent
(deliverable 2's "continuous/cash-session/synthetic flag"):
`"cash_session"` — genuine session-based real-market bars (every
Version-1 real instrument); `"continuous"` — a rolled/continuous series
(no Version-1 instrument uses this; named now so a future futures
asset class has a place to declare it, per docs/02 P-04 extensibility,
without this milestone building futures support itself);
`"synthetic_test_only"` — a test-only instrument definition, never a
real tradable instrument (deliverable 11's structural guard checks this
alongside the dataset-level `SourceOrigin`)."""

_INSTRUMENT_SERIES_TYPE_VALUES = frozenset(get_args(InstrumentSeriesType))


def _require_nonempty(value: str, *, field_name: str) -> str:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


@dataclass(frozen=True, slots=True, kw_only=True)
class InstrumentMetadata:
    """One versioned instrument metadata record (deliverable 2's full
    field list). `provider_symbol_map` maps a provider name (e.g.
    `"oanda"`) to that provider's own symbol spelling for this
    instrument (e.g. `"XAU_USD"`) — the only place a provider-specific
    symbol string is allowed to live."""

    canonical_symbol: str
    metadata_version: str
    asset_class: AssetClass
    series_type: InstrumentSeriesType
    base_currency: str | None
    quote_currency: str | None
    price_precision: int | None
    tick_size: Price | None
    trading_timezone: str | None
    session_calendar_ref: str | None
    weekend_rule: str | None
    dst_behavior: str | None
    expected_timeframes: tuple[str, ...]
    volume_semantics: VolumeType
    bid_ask_available: bool | None
    provider_symbol_map: dict[str, str] = field(default_factory=dict)
    requires_provider_verification: bool = False
    verification_notes: str = ""

    def __post_init__(self) -> None:
        _require_nonempty(self.canonical_symbol, field_name="canonical_symbol")
        _require_nonempty(self.metadata_version, field_name="metadata_version")
        if self.series_type not in _INSTRUMENT_SERIES_TYPE_VALUES:
            raise ValueError(
                f"series_type must be one of "
                f"{sorted(_INSTRUMENT_SERIES_TYPE_VALUES)}, got "
                f"{self.series_type!r}"
            )
        if self.price_precision is not None and self.price_precision < 0:
            raise ValueError("price_precision must be >= 0")
        if not self.expected_timeframes:
            raise ValueError("expected_timeframes must be non-empty")
        for provider, symbol in self.provider_symbol_map.items():
            _require_nonempty(provider, field_name="provider_symbol_map key")
            _require_nonempty(symbol, field_name="provider_symbol_map value")
        if self.requires_provider_verification and not self.verification_notes.strip():
            raise ValueError(
                "verification_notes must explain what is unconfirmed when "
                "requires_provider_verification is True"
            )


class UnknownInstrumentError(LookupError):
    """No registered metadata exists for a canonical symbol (any
    version). `dataset_certification` treats this as
    `INSUFFICIENT_METADATA`, never a silent default."""


def register_instrument_metadata(metadata: InstrumentMetadata) -> None:
    """Insert-only registration. Re-registering the same
    `(canonical_symbol, metadata_version)` is a no-op (idempotent seed,
    same pattern as `registry.ensure_transformation_version`) — it never
    overwrites a prior registration's field values, since versions are
    immutable once written."""
    with session_scope() as session:
        existing = session.execute(
            select(InstrumentMetadataRecord).where(
                InstrumentMetadataRecord.canonical_symbol == metadata.canonical_symbol,
                InstrumentMetadataRecord.metadata_version == metadata.metadata_version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return
        session.add(
            InstrumentMetadataRecord(
                canonical_symbol=metadata.canonical_symbol,
                metadata_version=metadata.metadata_version,
                asset_class=metadata.asset_class,
                series_type=metadata.series_type,
                base_currency=metadata.base_currency,
                quote_currency=metadata.quote_currency,
                price_precision=metadata.price_precision,
                tick_size_mantissa=(
                    metadata.tick_size.mantissa if metadata.tick_size else None
                ),
                tick_size_scale=(
                    metadata.tick_size.scale if metadata.tick_size else None
                ),
                trading_timezone=metadata.trading_timezone,
                session_calendar_ref=metadata.session_calendar_ref,
                weekend_rule=metadata.weekend_rule,
                dst_behavior=metadata.dst_behavior,
                expected_timeframes=list(metadata.expected_timeframes),
                volume_semantics=metadata.volume_semantics,
                bid_ask_available=metadata.bid_ask_available,
                provider_symbol_map=metadata.provider_symbol_map,
                requires_provider_verification=metadata.requires_provider_verification,
                verification_notes=metadata.verification_notes,
                created_at=datetime.now(UTC),
            )
        )


def _to_metadata(row: InstrumentMetadataRecord) -> InstrumentMetadata:
    tick_size = (
        Price(mantissa=row.tick_size_mantissa, scale=row.tick_size_scale)
        if row.tick_size_mantissa is not None and row.tick_size_scale is not None
        else None
    )
    return InstrumentMetadata(
        canonical_symbol=row.canonical_symbol,
        metadata_version=row.metadata_version,
        asset_class=row.asset_class,  # type: ignore[arg-type]
        series_type=row.series_type,  # type: ignore[arg-type]
        base_currency=row.base_currency,
        quote_currency=row.quote_currency,
        price_precision=row.price_precision,
        tick_size=tick_size,
        trading_timezone=row.trading_timezone,
        session_calendar_ref=row.session_calendar_ref,
        weekend_rule=row.weekend_rule,
        dst_behavior=row.dst_behavior,
        expected_timeframes=tuple(row.expected_timeframes),
        volume_semantics=row.volume_semantics,  # type: ignore[arg-type]
        bid_ask_available=row.bid_ask_available,
        provider_symbol_map=dict(row.provider_symbol_map),
        requires_provider_verification=row.requires_provider_verification,
        verification_notes=row.verification_notes,
    )


def get_instrument_metadata(
    canonical_symbol: str, *, metadata_version: str | None = None
) -> InstrumentMetadata:
    """Look up one instrument's metadata. `metadata_version=None` resolves
    to the most recently registered version (highest `id`) — the
    "current" version; an explicit version pins to that exact one
    (reproducibility, same reasoning as `candle_build_version`)."""
    with session_scope() as session:
        query = select(InstrumentMetadataRecord).where(
            InstrumentMetadataRecord.canonical_symbol == canonical_symbol
        )
        if metadata_version is not None:
            query = query.where(
                InstrumentMetadataRecord.metadata_version == metadata_version
            )
        row = session.execute(
            query.order_by(InstrumentMetadataRecord.id.desc()).limit(1)
        ).scalar_one_or_none()
    if row is None:
        raise UnknownInstrumentError(
            f"no registered instrument metadata for {canonical_symbol!r}"
            + (f" at version {metadata_version!r}" if metadata_version else "")
        )
    return _to_metadata(row)


def try_get_instrument_metadata(
    canonical_symbol: str, *, metadata_version: str | None = None
) -> InstrumentMetadata | None:
    """Same as `get_instrument_metadata` but returns `None` instead of
    raising — the form `dataset_certification` uses to decide
    `INSUFFICIENT_METADATA` without a try/except for ordinary control
    flow."""
    try:
        return get_instrument_metadata(
            canonical_symbol, metadata_version=metadata_version
        )
    except UnknownInstrumentError:
        return None


def resolve_canonical_symbol(
    *, source_provider: str, provider_symbol: str
) -> str | None:
    """Reverse lookup: which canonical instrument does
    `(source_provider, provider_symbol)` map to, across every registered
    instrument's latest version? Returns `None` (never a guess) if no
    registered instrument declares that provider/symbol pair —
    `dataset_import` records this as a rejection, never silently invents
    a canonical symbol from the provider's own spelling."""
    with session_scope() as session:
        rows = session.execute(select(InstrumentMetadataRecord)).scalars().all()
    latest_by_symbol: dict[str, InstrumentMetadataRecord] = {}
    for row in rows:
        current = latest_by_symbol.get(row.canonical_symbol)
        if current is None or row.id > current.id:
            latest_by_symbol[row.canonical_symbol] = row
    for row in latest_by_symbol.values():
        if row.provider_symbol_map.get(source_provider) == provider_symbol:
            return row.canonical_symbol
    return None
