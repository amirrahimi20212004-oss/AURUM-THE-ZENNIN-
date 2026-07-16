"""Deterministic resampling of certified historical bars into coarser
timeframes (Milestone 23 brief, deliverable 6).

Mirrors `marketdata.candles.build_candles`'s UTC-epoch-aligned,
closed-window-only discipline ("No future-data access": a window is only
ever built once *every* expected constituent bar is present — a window
missing bars produces no output at all, never a bar silently built from
partial data), applied to in-memory `ImportedBar` sequences rather than
persisted `NormalisedBar` rows: this milestone does not persist raw
imported bars (deliverable 8 explicitly says not to duplicate existing
candle storage), so resampling here operates purely on whatever the
caller already holds in memory from `dataset_import.import_dataset_file`.

`DATASET_TIMEFRAME_SECONDS["1d"] == 86400` UTC-epoch-aligned bucketing
lands exactly on UTC midnight (epoch zero is itself a UTC midnight) —
this is this milestone's disclosed, *provisional* daily-boundary
convention (see `dataset_contract.DATASET_TIMEFRAME_SECONDS`'s docstring
and docs/39), not a claim that the live pipeline's own unresolved
daily-boundary question (docs/04 §5, B-01/B-09) has been settled.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from aurum_contracts import FingerprintRef, Price

from aurum_core.marketdata.dataset_contract import (
    DATASET_TIMEFRAME_SECONDS,
    BarQualityStatus,
    ImportedBar,
    PriceQuad,
    VolumeType,
)

_DERIVED_FROM_FLAGGED_SOURCE = "DERIVED_FROM_FLAGGED_SOURCE_BAR"


@dataclass(frozen=True, slots=True, kw_only=True)
class ResampledBar:
    """One coarser-timeframe bar built from certified finer-timeframe
    bars, carrying explicit provenance back to the exact source dataset
    content it was built from (deliverable 6: "provenance linking
    derived bars to source dataset fingerprint")."""

    bar: ImportedBar
    source_dataset_fingerprint: FingerprintRef
    source_bar_count: int


@dataclass(frozen=True, slots=True)
class ResampleSummary:
    windows_considered: int
    bars_built: int
    windows_incomplete: int


def _window_open_time(event_timestamp: datetime, duration_seconds: int) -> datetime:
    epoch = int(event_timestamp.timestamp())
    bucket_start = (epoch // duration_seconds) * duration_seconds
    return datetime.fromtimestamp(bucket_start, tz=UTC)


def _max_price(prices: list[Price]) -> Price:
    common_scale = max(p.scale for p in prices)
    return max(prices, key=lambda p: p.rescaled_mantissa(common_scale))


def _min_price(prices: list[Price]) -> Price:
    common_scale = max(p.scale for p in prices)
    return min(prices, key=lambda p: p.rescaled_mantissa(common_scale))


def _aggregate_quad(quads: list[PriceQuad | None]) -> PriceQuad | None:
    if any(q is None for q in quads):
        return None
    present = [q for q in quads if q is not None]
    return PriceQuad(
        open=present[0].open,
        high=_max_price([q.high for q in present]),
        low=_min_price([q.low for q in present]),
        close=present[-1].close,
    )


def resample_bars(
    bars: tuple[ImportedBar, ...],
    *,
    source_timeframe: str,
    target_timeframe: str,
    source_dataset_fingerprint: FingerprintRef,
) -> tuple[tuple[ResampledBar, ...], ResampleSummary]:
    """Aggregate `bars` (already-certified, deduplicated, sorted or not —
    this function sorts them itself) at `source_timeframe` into
    `target_timeframe` windows. `bars` must all share one
    `canonical_instrument`/`source_provider`/`source_dataset_id`/
    `source_revision` — resampling across more than one source dataset in
    a single call is refused rather than silently blended.
    """
    if source_timeframe not in DATASET_TIMEFRAME_SECONDS:
        raise ValueError(f"unsupported source_timeframe {source_timeframe!r}")
    if target_timeframe not in DATASET_TIMEFRAME_SECONDS:
        raise ValueError(f"unsupported target_timeframe {target_timeframe!r}")
    source_seconds = DATASET_TIMEFRAME_SECONDS[source_timeframe]
    target_seconds = DATASET_TIMEFRAME_SECONDS[target_timeframe]
    if target_seconds <= source_seconds:
        raise ValueError(
            f"target_timeframe {target_timeframe!r} ({target_seconds}s) must "
            f"be strictly coarser than source_timeframe {source_timeframe!r} "
            f"({source_seconds}s)"
        )
    if target_seconds % source_seconds != 0:
        # Every pair in today's DATASET_TIMEFRAME_SECONDS (5m/15m/1h/1d)
        # already divides evenly, so this branch is currently
        # unreachable through this function's own timeframe validation
        # above — kept as defensive validation for whenever this
        # vocabulary grows (e.g. a future "4h" or "1w").
        raise ValueError(
            f"target_timeframe {target_timeframe!r} ({target_seconds}s) is "
            f"not an exact multiple of source_timeframe {source_timeframe!r} "
            f"({source_seconds}s)"
        )
    expected_bars_per_window = target_seconds // source_seconds

    if not bars:
        return (), ResampleSummary(
            windows_considered=0, bars_built=0, windows_incomplete=0
        )

    identity = {
        (
            bar.canonical_instrument,
            bar.source_provider,
            bar.source_dataset_id,
            bar.source_revision,
        )
        for bar in bars
    }
    if len(identity) > 1:
        raise ValueError(
            "bars span more than one source dataset identity — resampling "
            "requires a single homogeneous source, never a silent blend"
        )

    windows: dict[datetime, list[ImportedBar]] = {}
    for bar in bars:
        window_open = _window_open_time(bar.event_timestamp, target_seconds)
        windows.setdefault(window_open, []).append(bar)

    resampled: list[ResampledBar] = []
    windows_considered = bars_built = windows_incomplete = 0
    for window_open in sorted(windows):
        windows_considered += 1
        window_bars = sorted(windows[window_open], key=lambda b: b.event_timestamp)
        if len(window_bars) != expected_bars_per_window:
            windows_incomplete += 1
            continue  # partial window: never fabricate a bar from it

        resampled.append(
            ResampledBar(
                bar=_aggregate_window(
                    window_bars,
                    window_open=window_open,
                    target_timeframe=target_timeframe,
                ),
                source_dataset_fingerprint=source_dataset_fingerprint,
                source_bar_count=len(window_bars),
            )
        )
        bars_built += 1

    return tuple(resampled), ResampleSummary(
        windows_considered=windows_considered,
        bars_built=bars_built,
        windows_incomplete=windows_incomplete,
    )


def _aggregate_window(
    window_bars: list[ImportedBar], *, window_open: datetime, target_timeframe: str
) -> ImportedBar:
    first, last = window_bars[0], window_bars[-1]
    mid = PriceQuad(
        open=first.mid.open,
        high=_max_price([b.mid.high for b in window_bars]),
        low=_min_price([b.mid.low for b in window_bars]),
        close=last.mid.close,
    )
    bid = _aggregate_quad([b.bid for b in window_bars])
    ask = _aggregate_quad([b.ask for b in window_bars])

    volume_types = {b.volume_type for b in window_bars}
    volume_type: VolumeType
    volume_value: int | None
    if (
        len(volume_types) == 1
        and next(iter(volume_types)) != "unknown"
        and all(b.volume_value is not None for b in window_bars)
    ):
        volume_type = next(iter(volume_types))
        volume_value = sum(
            b.volume_value for b in window_bars if b.volume_value is not None
        )
    else:
        volume_type = "unknown"
        volume_value = None

    flags: list[str] = []
    if any(b.quality_status == "flagged" for b in window_bars):
        flags.append(_DERIVED_FROM_FLAGGED_SOURCE)
    quality_status: BarQualityStatus = "flagged" if flags else "ok"

    return ImportedBar(
        canonical_instrument=first.canonical_instrument,
        provider_instrument=first.provider_instrument,
        asset_class=first.asset_class,
        timeframe=target_timeframe,
        event_timestamp=window_open,
        source_timestamp_text=window_open.isoformat(),
        source_timezone_label="UTC",
        mid=mid,
        bid=bid,
        ask=ask,
        volume_type=volume_type,
        volume_value=volume_value,
        source_provider=first.source_provider,
        source_dataset_id=first.source_dataset_id,
        source_revision=first.source_revision,
        ingestion_timestamp=datetime.now(UTC),
        quality_status=quality_status,
        quality_flags=tuple(flags),
    )
