"""L2 candle builder (docs/04 §1, §7; task scope item 4).

Aggregates L1 normalised bars into UTC-epoch-aligned windows per
timeframe — deterministic, closed-window-only ("No future-data access":
a window is only ever built once *every* expected constituent bar is
present; a window missing bars produces no candle at all, never a candle
silently built from partial data — the gap surfaces as a "missing
interval" integrity finding instead, `marketdata.integrity`). Candle
identity is `ADR-0009`'s `candle_id`, which embeds `candle_build_version`
so a rebuild (docs/04 §8) always produces new rows, never mutates
existing ones.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from aurum_contracts import Price
from sqlalchemy import select

from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.identity import compute_candle_id
from aurum_core.marketdata.models import Candle, NormalisedBar
from aurum_core.registry import ensure_transformation_version

CURRENT_CANDLE_BUILD_VERSION = "v1"

TIMEFRAME_SECONDS: dict[str, int] = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "1h": 3600,
    "4h": 14400,
}


@dataclass(frozen=True, slots=True)
class CandleBuildSummary:
    windows_considered: int
    candles_built: int
    windows_incomplete: int


def _window_open_time(open_time: datetime, duration_seconds: int) -> datetime:
    epoch = int(open_time.timestamp())
    bucket_start = (epoch // duration_seconds) * duration_seconds
    return datetime.fromtimestamp(bucket_start, tz=UTC)


def build_candles(
    *,
    instrument: str,
    source_resolution: str,
    target_timeframe: str,
    start: datetime,
    end: datetime,
    candle_build_version: str = CURRENT_CANDLE_BUILD_VERSION,
) -> CandleBuildSummary:
    """Build `target_timeframe` candles for `[start, end)` by aggregating
    L1 `normalised_bars` at `source_resolution` (the finest granularity
    actually ingested; `source_resolution == target_timeframe` is the
    direct-promotion case — 1 bar in, 1 candle out, no aggregation
    arithmetic needed beyond the identity mapping).
    """
    if target_timeframe not in TIMEFRAME_SECONDS:
        raise ValueError(
            f"target_timeframe {target_timeframe!r} not supported "
            f"({sorted(TIMEFRAME_SECONDS)})"
        )
    if source_resolution not in TIMEFRAME_SECONDS:
        raise ValueError(
            f"source_resolution {source_resolution!r} not supported "
            f"({sorted(TIMEFRAME_SECONDS)})"
        )
    source_seconds = TIMEFRAME_SECONDS[source_resolution]
    target_seconds = TIMEFRAME_SECONDS[target_timeframe]
    if target_seconds % source_seconds != 0:
        raise ValueError(
            f"target_timeframe {target_timeframe!r} ({target_seconds}s) is "
            f"not an exact multiple of source_resolution "
            f"{source_resolution!r} ({source_seconds}s)"
        )
    expected_bars_per_window = target_seconds // source_seconds

    ensure_transformation_version(
        module="marketdata",
        transformation_name="candle_builder",
        version=candle_build_version,
        description=f"L1->L2 UTC-epoch-aligned window aggregation, "
        f"target_timeframe={target_timeframe}.",
    )

    with session_scope() as session:
        source_bars = (
            session.execute(
                select(NormalisedBar)
                .where(
                    NormalisedBar.instrument == instrument,
                    NormalisedBar.resolution == source_resolution,
                    NormalisedBar.open_time >= start,
                    NormalisedBar.open_time < end,
                )
                .order_by(NormalisedBar.open_time)
            )
            .scalars()
            .all()
        )

    windows: dict[datetime, list[NormalisedBar]] = {}
    for bar in source_bars:
        window_open = _window_open_time(bar.open_time, target_seconds)
        windows.setdefault(window_open, []).append(bar)

    windows_considered = candles_built = windows_incomplete = 0
    for window_open in sorted(windows):
        window_close = window_open + timedelta(seconds=target_seconds)
        if window_close > end:
            continue  # window not fully within the requested build range
        windows_considered += 1
        bars = sorted(windows[window_open], key=lambda b: b.open_time)
        if len(bars) != expected_bars_per_window:
            windows_incomplete += 1
            continue  # partial window: never fabricate a candle from it

        if _build_one_window(
            instrument=instrument,
            target_timeframe=target_timeframe,
            window_open=window_open,
            window_close=window_close,
            bars=bars,
            candle_build_version=candle_build_version,
        ):
            candles_built += 1

    return CandleBuildSummary(
        windows_considered=windows_considered,
        candles_built=candles_built,
        windows_incomplete=windows_incomplete,
    )


def _build_one_window(
    *,
    instrument: str,
    target_timeframe: str,
    window_open: datetime,
    window_close: datetime,
    bars: list[NormalisedBar],
    candle_build_version: str,
) -> bool:
    candle_id = compute_candle_id(
        instrument=instrument,
        timeframe=target_timeframe,
        close_time=window_close,
        candle_build_version=candle_build_version,
    )
    with session_scope() as session:
        existing = session.execute(
            select(Candle).where(
                Candle.instrument == instrument,
                Candle.timeframe == target_timeframe,
                Candle.close_time == window_close,
                Candle.candle_build_version == candle_build_version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return False  # already built (idempotent re-run)

        open_p = Price(mantissa=bars[0].open_mantissa, scale=bars[0].open_scale)
        close_p = Price(mantissa=bars[-1].close_mantissa, scale=bars[-1].close_scale)
        high_p = _max_price(bars, "high_mantissa", "high_scale")
        low_p = _min_price(bars, "low_mantissa", "low_scale")
        volumes = [bar.volume for bar in bars if bar.volume is not None]
        volume = sum(volumes) if volumes else None

        session.add(
            Candle(
                close_time=window_close,
                candle_id=candle_id,
                instrument=instrument,
                timeframe=target_timeframe,
                open_time=window_open,
                open_mantissa=open_p.mantissa,
                open_scale=open_p.scale,
                high_mantissa=high_p.mantissa,
                high_scale=high_p.scale,
                low_mantissa=low_p.mantissa,
                low_scale=low_p.scale,
                close_mantissa=close_p.mantissa,
                close_scale=close_p.scale,
                volume=volume,
                candle_build_version=candle_build_version,
                source_l1_ids=[bar.id for bar in bars],
                is_synthetic=any(bar.is_synthetic for bar in bars),
                created_at=datetime.now(UTC),
            )
        )
    return True


def _max_price(bars: list[NormalisedBar], mantissa_attr: str, scale_attr: str) -> Price:
    candidates = [
        Price(mantissa=getattr(bar, mantissa_attr), scale=getattr(bar, scale_attr))
        for bar in bars
    ]
    common_scale = max(price.scale for price in candidates)
    best = max(candidates, key=lambda price: price.rescaled_mantissa(common_scale))
    return best


def _min_price(bars: list[NormalisedBar], mantissa_attr: str, scale_attr: str) -> Price:
    candidates = [
        Price(mantissa=getattr(bar, mantissa_attr), scale=getattr(bar, scale_attr))
        for bar in bars
    ]
    common_scale = max(price.scale for price in candidates)
    best = min(candidates, key=lambda price: price.rescaled_mantissa(common_scale))
    return best
