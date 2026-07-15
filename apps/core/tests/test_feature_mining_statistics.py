"""`feature_mining.statistics` tests (utilities and the seven
"Statistical"-category v1 features). Pure functions -- no database
required.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_core.feature_mining.engine import compute_feature
from aurum_core.feature_mining.feature import FeatureComputationContext, MarketBar
from aurum_core.feature_mining.statistics import (
    kurtosis,
    mean_absolute_deviation,
    normalise,
    percentile,
    percentile_rank,
    quantile,
    rank_transform,
    rolling_mean,
    rolling_median,
    rolling_stdev,
    rolling_variance,
    skewness,
    zscore,
)

_T0 = datetime(2026, 1, 5, tzinfo=UTC)


def _bar(index: int, close: Decimal) -> MarketBar:
    return MarketBar(
        timestamp=_T0 + timedelta(minutes=index),
        open=close,
        high=close + Decimal("1"),
        low=close - Decimal("1"),
        close=close,
    )


def _context(closes: list[Decimal]) -> FeatureComputationContext:
    bars = tuple(_bar(i, c) for i, c in enumerate(closes))
    return FeatureComputationContext(
        bars=bars,
        instrument="XAUUSD",
        timeframe="H1",
        evaluation_time=bars[-1].timestamp,
    )


# --- utilities -----------------------------------------------------------------------


def test_rolling_mean_empty_is_none() -> None:
    assert rolling_mean([]) is None


def test_rolling_mean() -> None:
    assert rolling_mean([Decimal("1"), Decimal("2"), Decimal("3")]) == Decimal("2")


def test_rolling_median_odd_length() -> None:
    assert rolling_median([Decimal("3"), Decimal("1"), Decimal("2")]) == Decimal("2")


def test_rolling_median_even_length() -> None:
    assert rolling_median(
        [Decimal("1"), Decimal("2"), Decimal("3"), Decimal("4")]
    ) == Decimal("2.5")


def test_rolling_variance_none_below_two() -> None:
    assert rolling_variance([Decimal("1")]) is None


def test_rolling_variance_sample_ddof1() -> None:
    values = [Decimal("2"), Decimal("4"), Decimal("6")]
    # mean=4, sq devs: 4,0,4 -> sum=8, ddof1 -> /2 = 4
    assert rolling_variance(values) == Decimal("4")


def test_rolling_stdev() -> None:
    values = [Decimal("2"), Decimal("4"), Decimal("6")]
    assert rolling_stdev(values) == Decimal("4").sqrt()


def test_mean_absolute_deviation() -> None:
    values = [Decimal("1"), Decimal("2"), Decimal("3"), Decimal("10")]
    result = mean_absolute_deviation(values)
    assert result is not None


def test_percentile_linear_interpolation() -> None:
    values = [Decimal("1"), Decimal("2"), Decimal("3"), Decimal("4")]
    assert percentile(values, Decimal("50")) == Decimal("2.5")
    assert percentile(values, Decimal("0")) == Decimal("1")
    assert percentile(values, Decimal("100")) == Decimal("4")


def test_quantile_matches_percentile() -> None:
    values = [Decimal("1"), Decimal("2"), Decimal("3"), Decimal("4")]
    assert quantile(values, Decimal("0.5")) == percentile(values, Decimal("50"))


def test_percentile_rank_of_value_within_series() -> None:
    values = [Decimal("1"), Decimal("2"), Decimal("3"), Decimal("4")]
    assert percentile_rank(values, Decimal("4")) == Decimal("100")
    assert percentile_rank(values, Decimal("1")) == Decimal("25")


def test_rank_transform_average_ties() -> None:
    ranks = rank_transform([Decimal("1"), Decimal("1"), Decimal("2")])
    assert ranks == [Decimal("1.5"), Decimal("1.5"), Decimal("3")]


def test_zscore_none_on_zero_stdev() -> None:
    assert zscore(Decimal("5"), mean=Decimal("5"), stdev=Decimal("0")) is None


def test_zscore() -> None:
    assert zscore(Decimal("7"), mean=Decimal("5"), stdev=Decimal("2")) == Decimal("1")


def test_normalise_none_when_flat() -> None:
    assert normalise(Decimal("5"), minimum=Decimal("5"), maximum=Decimal("5")) is None


def test_normalise() -> None:
    assert normalise(
        Decimal("5"), minimum=Decimal("0"), maximum=Decimal("10")
    ) == Decimal("0.5")


def test_skewness_symmetric_series_is_near_zero() -> None:
    values = [Decimal("1"), Decimal("2"), Decimal("3"), Decimal("4"), Decimal("5")]
    result = skewness(values)
    assert result is not None
    assert abs(result) < Decimal("0.01")


def test_kurtosis_none_below_two() -> None:
    assert kurtosis([Decimal("1")]) is None


# --- registered features --------------------------------------------------------------


def test_rolling_mean_feature_computes_via_engine() -> None:
    closes = [Decimal(str(100 + i)) for i in range(25)]
    result = compute_feature(
        feature_id="FM-STAT-001", version="v1", context=_context(closes)
    )
    assert result.status == "OK"
    assert result.value == rolling_mean([Decimal(str(x)) for x in range(105, 125)])


def test_rolling_median_feature_warmup() -> None:
    closes = [Decimal("100")] * 5
    result = compute_feature(
        feature_id="FM-STAT-002", version="v1", context=_context(closes)
    )
    assert result.status == "WARMUP"


def test_zscore_feature_computes() -> None:
    closes = [Decimal("100")] * 19 + [Decimal("110")]
    result = compute_feature(
        feature_id="FM-STAT-007", version="v1", context=_context(closes)
    )
    assert result.status == "OK"
    assert result.value is not None
