"""Reusable deterministic statistical utilities (Milestone 21 task brief
"Statistics Utilities"), plus the "Statistical" feature category's own
initial library (Rolling Mean, Rolling Median, Rolling Variance, Rolling
Standard Deviation, Rolling Skew, Rolling Kurtosis, Z-Score) — the two
sections share this one file since the task's fixed file list names no
separate "statistical features" module.

**Sample variance (ddof=1) throughout**, mirroring `research.metrics`/
`edge.metrics`'s own convention for cross-module consistency — a
disclosed, deliberate choice (many technical-analysis libraries use
population variance/ddof=0 instead; this module picks the platform's
own existing convention rather than a third one).
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from aurum_core.feature_mining.categories import FeatureCategory
from aurum_core.feature_mining.feature import (
    FeatureComputationContext,
    RawFeatureOutcome,
)
from aurum_core.feature_mining.metadata import build_feature_metadata
from aurum_core.feature_mining.registry import Feature, register_feature

_SAMPLE_STDEV_MIN_N = 2
DEFAULT_WINDOW = 20
"""[FEATURE DEFAULT — CONFIGURABLE]. Every function below accepts
`window` as an explicit keyword argument; this is only the value the
v1 registered features bind to, never a hidden literal a caller cannot
see or change."""


def rolling_mean(values: Sequence[Decimal]) -> Decimal | None:
    if not values:
        return None
    return sum(values, Decimal(0)) / Decimal(len(values))


def rolling_median(values: Sequence[Decimal]) -> Decimal | None:
    if not values:
        return None
    ordered = sorted(values)
    n = len(ordered)
    midpoint = n // 2
    if n % 2 == 1:
        return ordered[midpoint]
    return (ordered[midpoint - 1] + ordered[midpoint]) / Decimal(2)


def rolling_variance(values: Sequence[Decimal]) -> Decimal | None:
    """Sample variance (ddof=1) — `None` below two observations."""
    if len(values) < _SAMPLE_STDEV_MIN_N:
        return None
    n = Decimal(len(values))
    mean = rolling_mean(values)
    assert mean is not None
    return sum(((v - mean) ** 2 for v in values), Decimal(0)) / (n - 1)


def rolling_stdev(values: Sequence[Decimal]) -> Decimal | None:
    variance = rolling_variance(values)
    if variance is None or variance < 0:
        return None
    return variance.sqrt()


def mean_absolute_deviation(values: Sequence[Decimal]) -> Decimal | None:
    """MAD around the *median* (the classical, outlier-robust
    definition) — `None` on an empty sequence."""
    if not values:
        return None
    median = rolling_median(values)
    assert median is not None
    deviations = [abs(v - median) for v in values]
    return rolling_median(deviations)


def percentile(values: Sequence[Decimal], pct: Decimal) -> Decimal | None:
    """Linear-interpolation percentile (`pct` in `[0, 100]`) — the
    standard "linear"/"Type 7" method, a disclosed choice among several
    equally-valid conventions (nearest-rank would give different tie
    behaviour at small `n`). `None` on an empty sequence."""
    if not values:
        return None
    if not (Decimal(0) <= pct <= Decimal(100)):
        raise ValueError("pct must be within [0, 100]")
    ordered = sorted(values)
    n = len(ordered)
    if n == 1:
        return ordered[0]
    rank = (pct / Decimal(100)) * Decimal(n - 1)
    lower_index = int(rank.to_integral_value(rounding="ROUND_FLOOR"))
    upper_index = min(lower_index + 1, n - 1)
    fraction = rank - Decimal(lower_index)
    return (
        ordered[lower_index] + (ordered[upper_index] - ordered[lower_index]) * fraction
    )


def quantile(values: Sequence[Decimal], q: Decimal) -> Decimal | None:
    if not (Decimal(0) <= q <= Decimal(1)):
        raise ValueError("q must be within [0, 1]")
    return percentile(values, q * Decimal(100))


def percentile_rank(values: Sequence[Decimal], value: Decimal) -> Decimal | None:
    """The percentile (`[0, 100]`) at which `value` itself sits within
    `values` — the inverse operation of `percentile`, used by every
    "...Percentile" feature (Volume Percentile, Range Percentile).
    Ties are resolved by counting every value `<= value` (a standard,
    disclosed convention). `None` on an empty sequence."""
    if not values:
        return None
    n = len(values)
    count_at_or_below = sum(1 for v in values if v <= value)
    return Decimal(count_at_or_below) / Decimal(n) * Decimal(100)


def rank_transform(values: Sequence[Decimal]) -> list[Decimal]:
    """1-indexed ranks, average rank assigned across ties — independently
    reimplemented here (never imported) from the identical algorithm
    `discovery.feature_importance._rank` already uses one layer
    downstream, mirroring this platform's own "independently
    reimplemented, never imported" precedent (`paper.metrics`/`shadow.
    metrics`/`edge.metrics`/`discovery.metrics`) since no import path
    from `feature_mining` to `discovery` exists or should."""
    n = len(values)
    order = sorted(range(n), key=lambda i: values[i])
    ranks = [Decimal(0)] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[order[j + 1]] == values[order[i]]:
            j += 1
        average_rank = Decimal(i + j + 2) / Decimal(2)
        for k in range(i, j + 1):
            ranks[order[k]] = average_rank
        i = j + 1
    return ranks


def zscore(value: Decimal, *, mean: Decimal, stdev: Decimal) -> Decimal | None:
    if stdev == 0:
        return None
    return (value - mean) / stdev


def normalise(value: Decimal, *, minimum: Decimal, maximum: Decimal) -> Decimal | None:
    """Min-max normalisation to `[0, 1]`. `None` when `maximum ==
    minimum` (nothing to normalise against)."""
    if maximum == minimum:
        return None
    return (value - minimum) / (maximum - minimum)


def skewness(values: Sequence[Decimal]) -> Decimal | None:
    """Population (moment) skewness: `m3 / m2^1.5`, where `m_k` is the
    `k`-th central moment. A disclosed simplification — no small-sample
    bias correction (the "sample skewness" adjustment) is applied.
    `None` below two observations or when the population variance is
    zero (a flat series has no defined skew)."""
    if len(values) < _SAMPLE_STDEV_MIN_N:
        return None
    n = Decimal(len(values))
    mean = rolling_mean(values)
    assert mean is not None
    m2 = sum(((v - mean) ** 2 for v in values), Decimal(0)) / n
    if m2 == 0:
        return None
    m3 = sum(((v - mean) ** 3 for v in values), Decimal(0)) / n
    return m3 / (m2 ** Decimal("1.5"))


def kurtosis(values: Sequence[Decimal]) -> Decimal | None:
    """Population excess kurtosis: `m4 / m2^2 - 3` (so a normal
    distribution scores `0`). Same disclosed simplification as
    `skewness` — no small-sample bias correction. `None` below two
    observations or when the population variance is zero."""
    if len(values) < _SAMPLE_STDEV_MIN_N:
        return None
    n = Decimal(len(values))
    mean = rolling_mean(values)
    assert mean is not None
    m2 = sum(((v - mean) ** 2 for v in values), Decimal(0)) / n
    if m2 == 0:
        return None
    m4 = sum(((v - mean) ** 4 for v in values), Decimal(0)) / n
    return m4 / (m2**2) - Decimal(3)


def _closes(context: FeatureComputationContext, *, window: int) -> tuple[Decimal, ...]:
    return tuple(bar.close for bar in context.bars[-window:])


def _compute_rolling_mean(
    context: FeatureComputationContext, *, window: int
) -> RawFeatureOutcome:
    value = rolling_mean(_closes(context, window=window))
    return (
        (value, "OK", ())
        if value is not None
        else (None, "UNAVAILABLE", ("empty window",))
    )


def _compute_rolling_median(
    context: FeatureComputationContext, *, window: int
) -> RawFeatureOutcome:
    value = rolling_median(_closes(context, window=window))
    return (
        (value, "OK", ())
        if value is not None
        else (None, "UNAVAILABLE", ("empty window",))
    )


def _compute_rolling_variance(
    context: FeatureComputationContext, *, window: int
) -> RawFeatureOutcome:
    value = rolling_variance(_closes(context, window=window))
    return (
        (value, "OK", ())
        if value is not None
        else (None, "UNAVAILABLE", ("fewer than 2 observations",))
    )


def _compute_rolling_stdev(
    context: FeatureComputationContext, *, window: int
) -> RawFeatureOutcome:
    value = rolling_stdev(_closes(context, window=window))
    return (
        (value, "OK", ())
        if value is not None
        else (None, "UNAVAILABLE", ("fewer than 2 observations",))
    )


def _compute_rolling_skew(
    context: FeatureComputationContext, *, window: int
) -> RawFeatureOutcome:
    value = skewness(_closes(context, window=window))
    return (
        (value, "OK", ())
        if value is not None
        else (None, "UNAVAILABLE", ("fewer than 2 observations or zero variance",))
    )


def _compute_rolling_kurtosis(
    context: FeatureComputationContext, *, window: int
) -> RawFeatureOutcome:
    value = kurtosis(_closes(context, window=window))
    return (
        (value, "OK", ())
        if value is not None
        else (None, "UNAVAILABLE", ("fewer than 2 observations or zero variance",))
    )


def _compute_zscore(
    context: FeatureComputationContext, *, window: int
) -> RawFeatureOutcome:
    closes = _closes(context, window=window)
    mean = rolling_mean(closes)
    stdev = rolling_stdev(closes)
    if mean is None or stdev is None:
        return (None, "UNAVAILABLE", ("fewer than 2 observations",))
    value = zscore(closes[-1], mean=mean, stdev=stdev)
    if value is None:
        return (None, "UNAVAILABLE", ("zero variance in window",))
    return (value, "OK", ())


_CATEGORY: FeatureCategory = "statistical"


def _register_v1() -> None:
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-STAT-001",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Sample mean of close over the trailing {DEFAULT_WINDOW} bars."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("close",),
            ),
            compute=lambda ctx: _compute_rolling_mean(ctx, window=DEFAULT_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-STAT-002",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Median of close over the trailing {DEFAULT_WINDOW} bars."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("close",),
            ),
            compute=lambda ctx: _compute_rolling_median(ctx, window=DEFAULT_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-STAT-003",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Sample variance (ddof=1) of close over the trailing "
                    f"{DEFAULT_WINDOW} bars."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("close",),
            ),
            compute=lambda ctx: _compute_rolling_variance(ctx, window=DEFAULT_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-STAT-004",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Sample standard deviation (ddof=1) of close over the trailing "
                    f"{DEFAULT_WINDOW} bars."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("close",),
            ),
            compute=lambda ctx: _compute_rolling_stdev(ctx, window=DEFAULT_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-STAT-005",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Population moment skewness (m3/m2^1.5) of close over the "
                    f"trailing {DEFAULT_WINDOW} bars."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("close",),
            ),
            compute=lambda ctx: _compute_rolling_skew(ctx, window=DEFAULT_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-STAT-006",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Population excess kurtosis (m4/m2^2 - 3) of close over the "
                    f"trailing {DEFAULT_WINDOW} bars."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("close",),
            ),
            compute=lambda ctx: _compute_rolling_kurtosis(ctx, window=DEFAULT_WINDOW),
        )
    )
    register_feature(
        Feature(
            metadata=build_feature_metadata(
                feature_id="FM-STAT-007",
                version="v1",
                category=_CATEGORY,
                description=(
                    f"Z-score of the latest close against the trailing "
                    f"{DEFAULT_WINDOW}-bar mean/stdev."
                ),
                warmup_length=DEFAULT_WINDOW,
                required_inputs=("close",),
            ),
            compute=lambda ctx: _compute_zscore(ctx, window=DEFAULT_WINDOW),
        )
    )


_register_v1()
