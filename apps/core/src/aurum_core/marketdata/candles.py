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

`build_daily_candles` (Milestone 65) is a **separate, dedicated function**
for the `"D"` timeframe, applying `docs/07-sessions-and-time.md` §9's
already-decided daily-candle boundary (17:00 `America/New_York`,
DST-aware) — a non-uniform window (23 or 25 hours, not a fixed 24, on the
two annual US DST-transition dates), incompatible with `build_candles`'s
fixed-epoch-modulus windowing. The five timeframes `build_candles` already
builds are entirely unmodified by its existence.
"""

import bisect
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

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

DAILY_TIMEFRAME = "D"
"""Matches `aurum_contracts.events._Timeframe`'s existing `"D"` literal
(already approved, unmodified since before this platform's daily-boundary
decision existed — see `adapters/base.py`'s own historical note) — never
`dataset_contract.DATASET_TIMEFRAME_SECONDS`'s unrelated `"1d"` key, which
is a second, independent, provisional convention scoped only to the
historical-import/certification surface (`docs/36` §9) and must never be
read back onto this, the live pipeline."""

_NY_TZ = ZoneInfo("America/New_York")
_DAILY_CLOSE_LOCAL_HOUR = 17
"""`docs/07-sessions-and-time.md` §9's decided daily-candle boundary:
daily candles close at 17:00 `America/New_York` local time, converted to
UTC per the active US DST rule for that date (22:00 UTC during EST, 21:00
UTC during EDT) — this milestone (65) is that decision's own anticipated
"small, well-defined follow-up" (§9's own words), applying it for the
first time."""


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


def _daily_close_instant(local_date: date) -> datetime:
    """The UTC instant for 17:00 `America/New_York` local time on
    `local_date` — `docs/07` §9's decided daily-candle boundary,
    DST-aware via `zoneinfo` (no manual DST-date table)."""
    local_close = datetime(
        local_date.year,
        local_date.month,
        local_date.day,
        _DAILY_CLOSE_LOCAL_HOUR,
        0,
        0,
        tzinfo=_NY_TZ,
    )
    return local_close.astimezone(UTC)


def _daily_window_boundaries(start: datetime, end: datetime) -> list[datetime]:
    """Every daily-close instant needed to bucket `[start, end)` into
    whole daily windows, plus a two-day buffer on each side (comfortably
    wider than the +/-1 hour a DST transition could ever shift a
    boundary by), sorted ascending."""
    first_date = (start - timedelta(days=2)).date()
    last_date = (end + timedelta(days=2)).date()
    boundaries: list[datetime] = []
    current = first_date
    while current <= last_date:
        boundaries.append(_daily_close_instant(current))
        current += timedelta(days=1)
    return boundaries


def _bucket_bars_by_daily_window(
    bars: list[NormalisedBar], *, start: datetime, end: datetime
) -> dict[tuple[datetime, datetime], list[NormalisedBar]]:
    """Assigns each bar to the half-open daily window `[open, close)` it
    falls in. A bar whose `open_time` lands exactly on a daily-close
    instant belongs to the window it *opens* (the day starting there),
    not the one it closes — `bisect_right` gives exactly this half-open
    semantics."""
    boundaries = _daily_window_boundaries(start, end)
    windows: dict[tuple[datetime, datetime], list[NormalisedBar]] = {}
    for bar in bars:
        idx = bisect.bisect_right(boundaries, bar.open_time)
        if idx == 0 or idx >= len(boundaries):
            continue  # outside the buffered range — defensive, not expected
        window_open = boundaries[idx - 1]
        window_close = boundaries[idx]
        windows.setdefault((window_open, window_close), []).append(bar)
    return windows


def build_daily_candles(
    *,
    instrument: str,
    source_resolution: str = "1h",
    start: datetime,
    end: datetime,
    candle_build_version: str = CURRENT_CANDLE_BUILD_VERSION,
) -> CandleBuildSummary:
    """Build `"D"` candles for `[start, end)` by aggregating L1
    `normalised_bars` at `source_resolution` (`"1h"` by default — the
    finest granularity this platform ingests that evenly tiles a 24-hour
    day) using `docs/07` §9's decided, DST-aware daily boundary. See this
    module's own docstring for why this is a dedicated function rather
    than a `build_candles` parameterisation: the window length is
    non-uniform (23 or 25 hours, not a fixed 24, twice a year), so the
    expected bar count is computed per-window rather than assumed
    constant — everything else (idempotent rebuild via `_build_one_window`,
    "never fabricate a candle from a partial window") is identical.
    """
    if source_resolution not in TIMEFRAME_SECONDS:
        raise ValueError(
            f"source_resolution {source_resolution!r} not supported "
            f"({sorted(TIMEFRAME_SECONDS)})"
        )
    source_seconds = TIMEFRAME_SECONDS[source_resolution]

    ensure_transformation_version(
        module="marketdata",
        transformation_name="daily_candle_builder",
        version=candle_build_version,
        description="L1->L2 daily candle aggregation, docs/07 §9's 17:00 "
        "America/New_York (DST-aware) boundary.",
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

    windows = _bucket_bars_by_daily_window(list(source_bars), start=start, end=end)

    windows_considered = candles_built = windows_incomplete = 0
    for window_open, window_close in sorted(windows):
        if window_close > end:
            continue  # window not fully within the requested build range
        windows_considered += 1
        bars = sorted(windows[(window_open, window_close)], key=lambda b: b.open_time)
        expected_bars = int(
            (window_close - window_open).total_seconds() // source_seconds
        )
        if expected_bars == 0 or len(bars) != expected_bars:
            windows_incomplete += 1
            continue  # partial window: never fabricate a candle from it

        if _build_one_window(
            instrument=instrument,
            target_timeframe=DAILY_TIMEFRAME,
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
