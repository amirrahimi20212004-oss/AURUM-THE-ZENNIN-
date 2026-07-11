"""Test-only fakes for exercising `strategies.trend_pullback` without a
database: a minimal `CandleLike` implementation, a `MarketViewLike`/
`FeatureViewLike` pair that serve pre-built in-memory data, and a small
OHLC-series builder. Not importable from production code (same
convention as `fixture_strategies.py`).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from aurum_contracts import DecimalValue, FeatureId, FeatureValueEntry, Price

from aurum_core.strategies.framework.types import CandleLike


@dataclass(frozen=True, slots=True)
class FakeCandle:
    candle_id: str
    instrument: str
    timeframe: str
    open: Price
    high: Price
    low: Price
    close: Price
    open_time: datetime
    close_time: datetime


def build_candle_series(
    ohlc: list[tuple[str, str, str, str]],
    *,
    instrument: str,
    timeframe: str,
    start: datetime,
    step: timedelta,
    id_prefix: str,
) -> tuple[FakeCandle, ...]:
    candles = []
    open_time = start
    for index, (open_, high, low, close) in enumerate(ohlc):
        close_time = open_time + step
        candles.append(
            FakeCandle(
                candle_id=f"{id_prefix}-{index}",
                instrument=instrument,
                timeframe=timeframe,
                open=Price.from_str(open_),
                high=Price.from_str(high),
                low=Price.from_str(low),
                close=Price.from_str(close),
                open_time=open_time,
                close_time=close_time,
            )
        )
        open_time = close_time
    return tuple(candles)


class FakeMarketView:
    def __init__(
        self, *, evaluation_time: datetime, series: dict[str, tuple[CandleLike, ...]]
    ) -> None:
        self._evaluation_time = evaluation_time
        self._series = series

    @property
    def evaluation_time(self) -> datetime:
        return self._evaluation_time

    def candles(
        self, *, instrument: str, timeframe: str, start: datetime
    ) -> tuple[CandleLike, ...]:
        return tuple(
            candle
            for candle in self._series.get(timeframe, ())
            if candle.close_time > start and candle.close_time <= self._evaluation_time
        )


@dataclass(frozen=True, slots=True)
class FakeServedFeatureValue:
    entry: FeatureValueEntry
    source_candle_ids: tuple[str, ...]
    engine_version: str
    evaluation_time: datetime


def fake_ok_feature(
    *, feature_id: str, version: str, value: Decimal, evaluation_time: datetime
) -> FakeServedFeatureValue:
    return FakeServedFeatureValue(
        entry=FeatureValueEntry(
            feature_id=FeatureId(feature_id),
            definition_version=version,
            value=DecimalValue.from_decimal(value, scale=6),
            status="OK",
        ),
        source_candle_ids=("fake-source",),
        engine_version="v1",
        evaluation_time=evaluation_time,
    )


class FakeFeatureView:
    def __init__(
        self,
        *,
        evaluation_time: datetime,
        values: dict[tuple[str, str], FakeServedFeatureValue],
    ) -> None:
        self._evaluation_time = evaluation_time
        self._values = values

    @property
    def evaluation_time(self) -> datetime:
        return self._evaluation_time

    def feature(
        self, *, feature_id: str, version: str, instrument: str
    ) -> FakeServedFeatureValue | None:
        return self._values.get((feature_id, version))
