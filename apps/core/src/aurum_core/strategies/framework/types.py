"""Structural (`Protocol`) types describing the shape of `MarketView`
and `FeatureView` (docs/03 §6) without importing `marketdata` or
`intelligence` — `strategies` may not import either (docs/03 §4: allowed
imports are `common` and "strategy-framework types (MarketView, Regime,
SetupCandidate)" only). Python's `Protocol` gives structural typing:
`pipeline` passes the *real* `marketdata.MarketView` / `intelligence.FeatureView`
instances, which satisfy these shapes without `strategies` ever
depending on those modules — the import-linter contract already
forbidding `strategies -> marketdata`/`strategies -> intelligence`
(indirectly, via the existing "strategies may not reach ...marketdata
internals" contract) stays enforceable because no such import exists to
begin with.

Every data member below is declared as a `@property` rather than a
plain attribute: mypy treats a plain `Protocol` attribute as *settable*,
which every real implementation here (`ServedCandle`, `ServedFeatureValue`
— both frozen dataclasses) is not — a `@property` makes the Protocol
member read-only, which is what structurally matches a frozen
dataclass's field (a plain attribute happens to satisfy a read-only
Protocol member too, so this costs nothing for simpler fakes in tests).
"""

from datetime import datetime
from typing import Protocol

from aurum_contracts import FeatureValueEntry, Price


class CandleLike(Protocol):
    """Structural match for `marketdata.market_view.ServedCandle`."""

    @property
    def candle_id(self) -> str: ...
    @property
    def instrument(self) -> str: ...
    @property
    def timeframe(self) -> str: ...
    @property
    def open(self) -> Price: ...
    @property
    def high(self) -> Price: ...
    @property
    def low(self) -> Price: ...
    @property
    def close(self) -> Price: ...
    @property
    def open_time(self) -> datetime: ...
    @property
    def close_time(self) -> datetime: ...


class MarketViewLike(Protocol):
    """Structural match for `marketdata.MarketView`'s public surface."""

    @property
    def evaluation_time(self) -> datetime: ...

    def candles(
        self, *, instrument: str, timeframe: str, start: datetime
    ) -> tuple[CandleLike, ...]: ...


class ServedFeatureValueLike(Protocol):
    """Structural match for `intelligence.feature_view.ServedFeatureValue`."""

    @property
    def entry(self) -> FeatureValueEntry: ...
    @property
    def source_candle_ids(self) -> tuple[str, ...]: ...
    @property
    def engine_version(self) -> str: ...
    @property
    def evaluation_time(self) -> datetime: ...


class FeatureViewLike(Protocol):
    """Structural match for `intelligence.FeatureView`'s public surface."""

    @property
    def evaluation_time(self) -> datetime: ...

    def feature(
        self, *, feature_id: str, version: str, instrument: str
    ) -> ServedFeatureValueLike | None: ...
