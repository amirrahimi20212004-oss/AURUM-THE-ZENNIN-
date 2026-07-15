"""Volume features (Milestone 21 task brief "Initial Feature Library /
Volume"): Relative Volume, Volume Ratio, Volume Percentile — three
features, exactly as named.

**Honestly `UNAVAILABLE`, never fabricated, when volume is absent**
(P-11): `docs/03` §5.2's own `CandleClosed` event carries no `volume`
field at all, and this platform trades a spot-gold-style instrument
where consolidated volume is not always a vendor-confirmed quantity —
every feature here declares `volume` a required input, so `engine.py`'s
own preflight (`validation.py`) reports `UNAVAILABLE` uniformly whenever
any bar in the window lacks it, rather than each feature re-deriving
that check.
"""

from __future__ import annotations

from decimal import Decimal

from aurum_core.feature_mining.categories import FeatureCategory
from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    RawFeatureOutcome,
)
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import Feature, register_feature
from aurum_core.feature_mining.statistics import percentile_rank, rolling_mean

_CATEGORY: FeatureCategory = "volume"

DEFAULT_WINDOW = 20


def compute_relative_volume(
    context: FeatureComputationContext, *, window: int = DEFAULT_WINDOW
) -> RawFeatureOutcome:
    relevant = context.bars[-window:]
    volumes = [bar.volume for bar in relevant if bar.volume is not None]
    mean_volume = rolling_mean(volumes)
    current_volume = relevant[-1].volume
    if mean_volume is None or current_volume is None or mean_volume == 0:
        return (None, "UNAVAILABLE", ("no computable mean volume in window",))
    return (current_volume / mean_volume, "OK", ())


def compute_volume_ratio(
    context: FeatureComputationContext, *, window: int = DEFAULT_WINDOW
) -> RawFeatureOutcome:
    """Up-volume / down-volume over the window — a bar is "up" when
    `close > open`, "down" when `close < open`; a bar where `close ==
    open` contributes to neither sum. `None` (`UNAVAILABLE`) when there
    is no down-volume to divide by (mirrors `edge.metrics.
    compute_profit_factor`'s own "no losses, never reported as
    infinite" discipline)."""
    relevant = context.bars[-window:]
    up_volume = sum(
        (
            bar.volume
            for bar in relevant
            if bar.volume is not None and bar.close > bar.open
        ),
        Decimal(0),
    )
    down_volume = sum(
        (
            bar.volume
            for bar in relevant
            if bar.volume is not None and bar.close < bar.open
        ),
        Decimal(0),
    )
    if down_volume == 0:
        return (None, "UNAVAILABLE", ("no down-volume in window to divide by",))
    return (up_volume / down_volume, "OK", ())


def compute_volume_percentile(
    context: FeatureComputationContext, *, window: int = DEFAULT_WINDOW
) -> RawFeatureOutcome:
    relevant = context.bars[-window:]
    volumes = [bar.volume for bar in relevant if bar.volume is not None]
    current_volume = relevant[-1].volume
    if current_volume is None or len(volumes) != len(relevant):
        return (None, "UNAVAILABLE", ("volume missing on at least one bar in window",))
    value = percentile_rank(volumes, current_volume)
    if value is None:
        return (None, "UNAVAILABLE", ("empty window",))
    return (value, "OK", ())


def _register_v1() -> None:
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-VOLU-001",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Relative Volume: current bar's volume divided by the mean "
                    f"volume over the trailing {DEFAULT_WINDOW} bars."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("volume",),
            ),
            compute=lambda ctx: compute_relative_volume(ctx, window=DEFAULT_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-VOLU-002",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Volume Ratio: sum of volume on up-close bars divided by sum of "
                    f"volume on down-close bars, over the trailing {DEFAULT_WINDOW} bars."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("volume",),
            ),
            compute=lambda ctx: compute_volume_ratio(ctx, window=DEFAULT_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-VOLU-003",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Volume Percentile: the percentile (0-100) at which the current "
                    f"bar's volume sits within the trailing {DEFAULT_WINDOW} bars."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("volume",),
            ),
            compute=lambda ctx: compute_volume_percentile(ctx, window=DEFAULT_WINDOW),
        )
    )


_register_v1()
