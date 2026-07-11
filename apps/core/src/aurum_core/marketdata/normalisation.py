"""L1 normalisation (docs/04 §1, §7; ADR-0003).

Converts L0 raw text into Aurum's canonical, exact `Price` representation
(mantissa+scale, never a float — ADR-0003 rule 7) and validates what L0
deliberately did not: price parseability, the OHLC relationship, and
timestamp precision (ADR-0009 requires zero microseconds so `candle_id`/
`DataRegionRef` string construction is stable). Every row references its
L0 source (`source_raw_id`) and is stamped with `normalisation_version`,
registered in `registry` (docs/04 §7). Re-running at a new version
creates new rows; raw data is never touched (append-only).
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from aurum_contracts import Price
from sqlalchemy import select

from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import ImportRejection, NormalisedBar, RawBar
from aurum_core.registry import ensure_transformation_version

CURRENT_NORMALISATION_VERSION = "v1"

_MALFORMED_PRICE = "MALFORMED_PRICE"
_INVALID_OHLC = "INVALID_OHLC"
_INVALID_TIMESTAMP_PRECISION = "INVALID_TIMESTAMP_PRECISION"
_MALFORMED_VOLUME = "MALFORMED_VOLUME"


@dataclass(frozen=True, slots=True)
class NormalisationSummary:
    candidates: int
    normalised: int
    rejected: int


def _validate_ohlc(*, open_p: Price, high: Price, low: Price, close: Price) -> None:
    """Exact-integer OHLC check (mirrors `aurum_contracts.events`'
    private validator — reimplemented locally rather than imported, since
    that function is not part of `aurum_contracts`' public interface)."""
    common_scale = max(open_p.scale, high.scale, low.scale, close.scale)
    open_i = open_p.rescaled_mantissa(common_scale)
    high_i = high.rescaled_mantissa(common_scale)
    low_i = low.rescaled_mantissa(common_scale)
    close_i = close.rescaled_mantissa(common_scale)
    if not (high_i >= open_i and high_i >= close_i and high_i >= low_i):
        raise ValueError("high must be >= open, close, and low")
    if not (low_i <= open_i and low_i <= close_i and low_i <= high_i):
        raise ValueError("low must be <= open, close, and high")


def normalise_raw_bars(
    *,
    instrument: str,
    resolution: str,
    start: datetime,
    end: datetime,
    normalisation_version: str = CURRENT_NORMALISATION_VERSION,
) -> NormalisationSummary:
    """Normalise every `raw_bars` row for `(instrument, resolution)` in
    `[start, end)` that does not yet have a `normalised_bars` row at
    `normalisation_version`. Idempotent: re-running is a no-op on
    already-normalised rows."""
    ensure_transformation_version(
        module="marketdata",
        transformation_name="normalisation",
        version=normalisation_version,
        description="L0 raw text -> L1 canonical Price (ADR-0003), OHLC "
        "and timestamp-precision validation.",
    )

    candidates = normalised = rejected = 0
    with session_scope() as session:
        already_normalised_ids = set(
            session.execute(
                select(NormalisedBar.source_raw_id)
                .join(RawBar, RawBar.id == NormalisedBar.source_raw_id)
                .where(
                    RawBar.instrument == instrument,
                    RawBar.resolution == resolution,
                    RawBar.vendor_open_time >= start,
                    RawBar.vendor_open_time < end,
                    NormalisedBar.normalisation_version == normalisation_version,
                )
            )
            .scalars()
            .all()
        )
        raw_rows = (
            session.execute(
                select(RawBar)
                .where(
                    RawBar.instrument == instrument,
                    RawBar.resolution == resolution,
                    RawBar.vendor_open_time >= start,
                    RawBar.vendor_open_time < end,
                )
                .order_by(RawBar.vendor_open_time)
            )
            .scalars()
            .all()
        )

    for raw in raw_rows:
        if raw.id in already_normalised_ids:
            continue
        candidates += 1
        outcome = _normalise_one(raw=raw, normalisation_version=normalisation_version)
        if outcome:
            normalised += 1
        else:
            rejected += 1

    return NormalisationSummary(
        candidates=candidates, normalised=normalised, rejected=rejected
    )


def _reject(raw: RawBar, *, reason_code: str, detail: str) -> None:
    with session_scope() as session:
        session.add(
            ImportRejection(
                layer="L1",
                batch_id=raw.batch_id,
                source_raw_id=raw.id,
                reason_code=reason_code,
                detail=detail,
                vendor=raw.vendor,
                instrument=raw.instrument,
                resolution=raw.resolution,
                raw_payload=raw.raw_payload,
                detected_at=datetime.now(UTC),
            )
        )


def _normalise_one(*, raw: RawBar, normalisation_version: str) -> bool:
    try:
        open_p = Price.from_str(raw.raw_payload["open"])
        high_p = Price.from_str(raw.raw_payload["high"])
        low_p = Price.from_str(raw.raw_payload["low"])
        close_p = Price.from_str(raw.raw_payload["close"])
    except (ValueError, KeyError) as exc:
        _reject(raw, reason_code=_MALFORMED_PRICE, detail=str(exc))
        return False

    try:
        _validate_ohlc(open_p=open_p, high=high_p, low=low_p, close=close_p)
    except ValueError as exc:
        _reject(raw, reason_code=_INVALID_OHLC, detail=str(exc))
        return False

    if raw.vendor_open_time.microsecond != 0:
        _reject(
            raw,
            reason_code=_INVALID_TIMESTAMP_PRECISION,
            detail=(
                f"open_time {raw.vendor_open_time.isoformat()!r} carries a "
                f"non-zero microsecond component — candle_id/DataRegionRef "
                f"construction (ADR-0009) requires whole-second precision"
            ),
        )
        return False

    volume: int | None = None
    raw_volume = raw.raw_payload.get("volume")
    if raw_volume is not None and raw_volume != "":
        try:
            volume = int(raw_volume)
        except (TypeError, ValueError) as exc:
            _reject(raw, reason_code=_MALFORMED_VOLUME, detail=str(exc))
            return False

    with session_scope() as session:
        session.add(
            NormalisedBar(
                source_raw_id=raw.id,
                vendor=raw.vendor,
                instrument=raw.instrument,
                resolution=raw.resolution,
                open_time=raw.vendor_open_time,
                open_mantissa=open_p.mantissa,
                open_scale=open_p.scale,
                high_mantissa=high_p.mantissa,
                high_scale=high_p.scale,
                low_mantissa=low_p.mantissa,
                low_scale=low_p.scale,
                close_mantissa=close_p.mantissa,
                close_scale=close_p.scale,
                volume=volume,
                normalisation_version=normalisation_version,
                is_synthetic=raw.is_synthetic,
                normalised_at=datetime.now(UTC),
            )
        )
    return True
