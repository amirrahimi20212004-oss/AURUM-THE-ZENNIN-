"""C3 in-memory research adapter around the UNCHANGED canonical code.

It imports, read-only and unmodified:
* `aurum_core.strategies.failed_breakout.FailedBreakoutStrategy` (DOC-24,
  Milestone 6, `0.1.0-research`);
* `aurum_core.intelligence.engine._FEATURE_SPECS` / `_window_span` and the
  registry default parameters (the FeatureEngine's own pure computations);
* `aurum_core.intelligence.regime.RegimeEngine`.

It replaces only storage, mirroring the live path
(`pipeline.UltronCoordinator.handle_candle_closed`):
* `InMemoryMarketView.candles` serves candles with
  `start < close_time <= evaluation_time`, ascending (`MarketView.candles`).
  `latest_candles` serves the most recent `count` candles at or before
  `evaluation_time`.
* Per 5m close: compute the FeatureVector on the EVENT timeframe (5m) plus
  the 1h EMA series, exactly as `FeatureEngine.evaluate` selects candles.
  Classify the regime from that vector and the previous cycle's record.
  Build `StrategyContext`; call `evaluate`.
* Cross-cycle duplicate suppression mirrors the coordinator: a candidate
  whose (source_candle_ids[0], source_candle_ids[1]) leg key was ever
  emitted before is rejected (`DUPLICATE_LEG`).

Deliberately NOT mirrored, because these are pipeline gates outside
DOC-24 (DOC-24 section 12):
* strategy registry eligibility and activation state;
* news context;
* risk evaluation, sizing and ranking;
* the L2 "verified" data-quality filter. Vendor candles are served as
  provided; provenance is checked separately.

**Status: PROVISIONALLY VERIFIED, NOT PRODUCTION-EQUIVALENT.** Replay
parity with `research.backtest.run_backtest` was not run: it needs
Postgres + TimescaleDB, which this container lacks.

Divergence recorded, not fixed: DOC-24 section 3 names a 15m regime. The
live coordinator classifies the regime from the event-timeframe (5m)
vector, and the adapter follows the live code.
"""

from __future__ import annotations

import bisect
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import DecimalValue, FeatureValueEntry, FeatureVector, Price
from aurum_contracts.feature_vector import FeatureId

from aurum_core.intelligence import engine as fe
from aurum_core.intelligence.feature_view import ServedFeatureValue
from aurum_core.intelligence.regime import RegimeEngine
from aurum_core.marketdata.market_view import ServedCandle
from aurum_core.strategies.failed_breakout import FailedBreakoutStrategy
from aurum_core.strategies.failed_breakout.parameters import PARAMETER_SPECS
from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext

TF_DELTA = {
    "5m": timedelta(minutes=5),
    "15m": timedelta(minutes=15),
    "1h": timedelta(hours=1),
}
PRICE_SCALE = 4
FEATURE_PARAMS = {
    fe.ROLLING_LOOKBACK_PARAMETER_ID: fe.DEFAULT_ROLLING_LOOKBACK,
    fe.ATR_PERIOD_PARAMETER_ID: fe.DEFAULT_ATR_PERIOD,
    fe.EMA_PERIOD_PARAMETER_ID: fe.DEFAULT_EMA_PERIOD,
}
ADAPTER_VERSION = "aree-c3-adapter-v1"


def to_price(x: float) -> Price:
    m = int((Decimal(str(x)) * (Decimal(10) ** PRICE_SCALE)).to_integral_value())
    return Price(mantissa=m, scale=PRICE_SCALE)


def vendor_candles(
    rows: Iterable[Mapping[str, object]], instrument: str, timeframe: str
) -> tuple[ServedCandle, ...]:
    """Vendor rows (`ts` = bar open, UTC) -> ServedCandle, ascending. Nothing filled."""
    out = []
    for r in rows:
        t = datetime.strptime(
            str(r["ts"])[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S"
        ).replace(tzinfo=UTC)
        out.append(
            ServedCandle(
                candle_id=f"{instrument}:{timeframe}:{t.isoformat()}",
                instrument=instrument,
                timeframe=timeframe,
                open=to_price(float(r["open"])),  # type: ignore[arg-type]
                high=to_price(float(r["high"])),
                low=to_price(float(r["low"])),  # type: ignore[arg-type]
                close=to_price(float(r["close"])),  # type: ignore[arg-type]
                open_time=t,
                close_time=t + TF_DELTA[timeframe],
            )
        )
    out.sort(key=lambda c: c.close_time)
    return tuple(out)


@dataclass
class Series:
    candles: tuple[ServedCandle, ...]
    closes: list[datetime] = field(init=False)

    def __post_init__(self) -> None:
        self.closes = [c.close_time for c in self.candles]


class InMemoryMarketView:
    """`MarketView` semantics without storage. Records the latest
    close_time it ever served (decision-time availability audit)."""

    def __init__(
        self,
        *,
        evaluation_time: datetime,
        series: Mapping[str, Series],
        instrument: str,
    ) -> None:
        self._t, self._s, self._inst = evaluation_time, series, instrument
        self.served_ids: list[str] = []
        self.max_close_served: datetime | None = None

    @property
    def evaluation_time(self) -> datetime:
        return self._t

    def _serve(self, cs: Sequence[ServedCandle]) -> tuple[ServedCandle, ...]:
        for c in cs:
            if c.close_time > self._t:  # physical invariant (cannot fire)
                raise AssertionError("served a candle after evaluation_time")
            self.served_ids.append(c.candle_id)
            if self.max_close_served is None or c.close_time > self.max_close_served:
                self.max_close_served = c.close_time
        return tuple(cs)

    def candles(
        self, *, instrument: str, timeframe: str, start: datetime
    ) -> tuple[ServedCandle, ...]:
        if instrument != self._inst or timeframe not in self._s or start >= self._t:
            return ()
        s = self._s[timeframe]
        lo = bisect.bisect_right(s.closes, start)
        hi = bisect.bisect_right(s.closes, self._t)
        return self._serve(s.candles[lo:hi])

    def latest_candles(
        self, *, instrument: str, timeframe: str, count: int
    ) -> tuple[ServedCandle, ...]:
        if count <= 0:
            raise ValueError("count must be positive")
        if instrument != self._inst or timeframe not in self._s:
            return ()
        s = self._s[timeframe]
        hi = bisect.bisect_right(s.closes, self._t)
        return self._serve(s.candles[max(0, hi - count) : hi])

    def source_candle_ids(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(self.served_ids))


class InMemoryFeatureView:
    def __init__(self, *, evaluation_time: datetime, vector: FeatureVector) -> None:
        self._t = evaluation_time
        self._by = {
            (str(e.feature_id), e.definition_version): e for e in vector.entries
        }
        self._src = tuple(str(c) for c in vector.source_candle_ids)

    @property
    def evaluation_time(self) -> datetime:
        return self._t

    def feature(
        self, *, feature_id: str, version: str, instrument: str
    ) -> ServedFeatureValue | None:
        e = self._by.get((feature_id, version))
        if e is None:
            return None
        return ServedFeatureValue(
            entry=e,
            source_candle_ids=self._src,
            engine_version=ADAPTER_VERSION,
            evaluation_time=self._t,
        )


def feature_vector(
    mv: InMemoryMarketView, instrument: str, timeframe: str
) -> FeatureVector:
    """FeatureEngine.evaluate's candle selection and computations, minus persistence."""
    n_primary = (
        max(
            FEATURE_PARAMS[fe.ROLLING_LOOKBACK_PARAMETER_ID],
            FEATURE_PARAMS[fe.ATR_PERIOD_PARAMETER_ID],
        )
        + 1
    )
    primary = mv.candles(
        instrument=instrument,
        timeframe=timeframe,
        start=mv.evaluation_time - fe._window_span(timeframe, n_primary),
    )
    hourly: tuple[ServedCandle, ...] = ()
    if any(s.timeframe == "1h" for s in fe._FEATURE_SPECS):
        hourly = mv.latest_candles(
            instrument=instrument,
            timeframe="1h",
            count=FEATURE_PARAMS[fe.EMA_PERIOD_PARAMETER_ID] * fe.EMA_BURN_IN_MULTIPLE,
        )
    entries = []
    for spec in fe._FEATURE_SPECS:
        r = spec.compute(hourly if spec.timeframe == "1h" else primary, FEATURE_PARAMS)
        entries.append(
            FeatureValueEntry(
                feature_id=FeatureId(spec.feature_id),
                definition_version=spec.version,
                value=r.value,
                status=r.status,
            )
        )  # type: ignore[arg-type]
    from aurum_contracts import CandleId

    return FeatureVector(
        instrument=instrument,
        evaluation_time=mv.evaluation_time,
        vector_schema_version=fe.FEATURE_VECTOR_SCHEMA_VERSION,
        entries=tuple(entries),
        source_candle_ids=tuple(CandleId(c) for c in mv.source_candle_ids()),
        dataset_versions=ADAPTER_VERSION,
    )


def _ok_value(vector: FeatureVector, feature_id: str) -> Decimal | None:
    for e in vector.entries:
        if (
            str(e.feature_id) == feature_id
            and e.status == "OK"
            and isinstance(e.value, DecimalValue)
        ):
            return e.value.to_decimal()
    return None


def default_parameters() -> dict[str, DecimalValue]:
    return {s.parameter_id: DecimalValue.from_str(s.default) for s in PARAMETER_SPECS}


@dataclass
class Decision:
    t: datetime
    regime: str
    output: SetupCandidate | NoTrade
    status: str  # EMITTED | DUPLICATE_LEG | NO_TRADE
    max_close_served: datetime | None
    atr: Decimal | None = None  # the served ATR(14) value (descriptive breakdowns)


@dataclass
class Adapter:
    instrument: str
    series: dict[str, Series]
    parameters: dict[str, DecimalValue] = field(default_factory=default_parameters)
    strategy: FailedBreakoutStrategy = field(default_factory=FailedBreakoutStrategy)
    _prev_regime: object = None
    _legs: set[tuple[str, str]] = field(default_factory=set)

    def step(self, t: datetime) -> Decision:
        """One coordinator cycle at the 5m close `t`."""
        mv = InMemoryMarketView(
            evaluation_time=t, series=self.series, instrument=self.instrument
        )
        fv_vec = feature_vector(mv, self.instrument, "5m")
        regime = RegimeEngine().classify(
            feature_vector=fv_vec, previous_regime_record=self._prev_regime
        )  # type: ignore[arg-type]
        self._prev_regime = regime
        mv2 = InMemoryMarketView(
            evaluation_time=t, series=self.series, instrument=self.instrument
        )
        ctx = StrategyContext(
            instrument=self.instrument,
            evaluation_time=t,
            market_view=mv2,
            feature_view=InMemoryFeatureView(evaluation_time=t, vector=fv_vec),
            regime_record=regime,
            config_version=ADAPTER_VERSION,
            parameters=self.parameters,
        )
        out = self.strategy.evaluate(ctx)
        atr = _ok_value(fv_vec, "atr")
        served = max(
            [x for x in (mv.max_close_served, mv2.max_close_served) if x is not None],
            default=None,
        )
        if isinstance(out, NoTrade):
            return Decision(t, regime.regime, out, "NO_TRADE", served, atr)
        ids = out.source_candle_ids
        if len(ids) >= 2:
            key = (ids[0], ids[1])
            if key in self._legs:
                return Decision(t, regime.regime, out, "DUPLICATE_LEG", served, atr)
            self._legs.add(key)
        return Decision(t, regime.regime, out, "EMITTED", served, atr)

    def run(self, times: Iterable[datetime]) -> list[Decision]:
        return [self.step(t) for t in times]
