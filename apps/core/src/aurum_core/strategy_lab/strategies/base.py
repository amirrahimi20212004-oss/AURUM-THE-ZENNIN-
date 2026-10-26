"""Strategy-generator framework: context, shared features, registry.

A generator is a pure function `(StrategyContext, params) -> SignalSet`.
It decides at bar closes using only data up to that close; the engine
does everything after the decision. Generators never see the partition
boundary beyond `ctx.decision_start` and never see a bar past the
partition end (the context's bars are already truncated).

Every generator is registered with a **version** (bumped whenever its
logic changes, so an experiment hash changes with it) and a small
**coarse grid** — the starting design for sequential parameter research
(directive §19). Grids are deliberately tiny; refinement is earned by
evidence, and every variant tried is counted as a trial.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from aurum_core.strategy_lab.data.bars import BarSeries, BoolArray, FloatArray, IntArray
from aurum_core.strategy_lab.data.sessions import (
    SESSIONS,
    CalendarFeatures,
    DayBoundary,
    calendar_features,
    day_ids,
    in_session,
)
from aurum_core.strategy_lab.engine.orders import Signal
from aurum_core.strategy_lab.indicators import atr

Params = Mapping[str, Any]


@dataclass(slots=True)
class SignalSet:
    signals: list[Signal] = field(default_factory=list)
    exit_long: BoolArray | None = None
    """Bars at whose close an open long should exit (at the next open)
    when the exit policy enables `signal_exit`."""
    exit_short: BoolArray | None = None
    notes: list[str] = field(default_factory=list)


class StrategyContext:
    """Bars plus lazily computed, cached shared features."""

    def __init__(
        self,
        bars: BarSeries,
        *,
        decision_start: int = 0,
        aux: Mapping[str, BarSeries] | None = None,
        cal: CalendarFeatures | None = None,
    ) -> None:
        self.bars = bars
        self.decision_start = decision_start
        self.n = len(bars)
        self.cal = cal if cal is not None else calendar_features(bars)
        self.aux = dict(aux or {})
        self._cache: dict[tuple[object, ...], object] = {}
        self.decide_on_last_bar = False
        """Test hook only: allow decisions on the final bar, which has no
        next bar to fill on. The look-ahead tests turn it on so a
        generator that peeks one bar ahead meets a missing future."""

    @property
    def last_decision(self) -> int:
        """Exclusive upper bound for decision indices."""
        return self.n if self.decide_on_last_bar else self.n - 1

    def can_decide(self, i: int) -> bool:
        return self.decision_start <= i < self.last_decision

    def cached(self, key: tuple[object, ...], fn: Callable[[], object]) -> Any:
        if key not in self._cache:
            self._cache[key] = fn()
        return self._cache[key]

    def atr(self, period: int = 14) -> FloatArray:
        result: FloatArray = self.cached(
            ("atr", period), lambda: atr(self.bars, period)
        )
        return result

    def session_mask(self, session: str) -> BoolArray:
        if session in ("any", ""):
            return np.ones(self.n, dtype=bool)
        result: BoolArray = self.cached(
            ("session", session), lambda: in_session(self.cal, session)
        )
        return result

    def tick(self) -> float:
        return (
            float(10.0 ** -max(self.bars.price_decimals, 0))
            if self.bars.price_decimals
            else 0.0
        )

    def prior_day(
        self, boundary: DayBoundary = "ny_17", atr_days: int = 14
    ) -> PriorDay:
        result: PriorDay = self.cached(
            ("prior_day", boundary, atr_days),
            lambda: _prior_day(self, boundary, atr_days),
        )
        return result

    def session_end(self, session: str) -> IntArray:
        """UTC ns at which `session` next ends, per bar (calendar only)."""
        from aurum_core.strategy_lab.engine.simulator import session_end_ns

        result: IntArray = self.cached(
            ("session_end", session), lambda: session_end_ns(self.bars, session)
        )
        return result

    def day_end(self, boundary: DayBoundary) -> IntArray:
        """UTC ns at which the bar's trading day ends (calendar only)."""
        if boundary == "ny_17":
            return self.session_end("new_york")
        day = np.int64(86_400 * 1_000_000_000)
        if boundary == "utc":
            return np.asarray((self.bars.open_ns // day + 1) * day, dtype=np.int64)
        from aurum_core.strategy_lab.data.sessions import LONDON, local_ns

        local = local_ns(self.bars.open_ns, LONDON)
        offset = local - self.bars.open_ns
        return np.asarray((local // day + 1) * day - offset, dtype=np.int64)

    def valid_bars_until(self, i: int, end_ns: int) -> int:
        """Bars a resting order placed at bar i's close stays valid for,
        to expire at `end_ns` — computed from the clock, never by
        counting how many later bars happen to exist."""
        tf = self.bars.timeframe_seconds * 1_000_000_000
        close_ns = int(self.bars.open_ns[i]) + tf
        return max(1, -(-(end_ns - close_ns) // tf))

    def tod_relative_volume(self, lookback_days: int = 20) -> FloatArray:
        result: FloatArray = self.cached(
            ("rel_vol", lookback_days),
            lambda: _tod_relative_volume(self, lookback_days),
        )
        return result

    def aligned_aux(self, name: str) -> FloatArray:
        """Aux series close aligned to the primary's bar open times; NaN
        where the aux series has no bar at that instant (never
        forward-filled)."""

        def build() -> FloatArray:
            other = self.aux[name]
            idx = np.searchsorted(other.open_ns, self.bars.open_ns)
            idx_c = np.clip(idx, 0, len(other) - 1)
            match = other.open_ns[idx_c] == self.bars.open_ns
            out = np.where(match, other.close[idx_c], np.nan)
            return np.asarray(out, dtype=np.float64)

        result: FloatArray = self.cached(("aux", name), build)
        return result


@dataclass(frozen=True, slots=True)
class PriorDay:
    day: IntArray
    """Day id per bar."""
    first_bar_of_day: BoolArray
    prev_high: FloatArray
    prev_low: FloatArray
    prev_close: FloatArray
    prev_range: FloatArray
    daily_atr: FloatArray
    """Wilder ATR over *completed* days only, as known at each bar."""
    day_high_so_far: FloatArray
    day_low_so_far: FloatArray
    day_open: FloatArray


def _prior_day(ctx: StrategyContext, boundary: DayBoundary, atr_days: int) -> PriorDay:
    b = ctx.bars
    day = day_ids(ctx.cal, boundary)
    starts = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    ends = np.r_[starts[1:], len(day)]
    d_high = np.maximum.reduceat(b.high, starts)
    d_low = np.minimum.reduceat(b.low, starts)
    d_close = b.close[ends - 1]
    d_open = b.open[starts]
    prev_c = np.r_[np.nan, d_close[:-1]]
    tr = np.fmax(
        d_high - d_low, np.fmax(np.abs(d_high - prev_c), np.abs(d_low - prev_c))
    )
    from aurum_core.strategy_lab.indicators import wilder

    d_atr = wilder(np.asarray(tr, dtype=np.float64), atr_days)
    # Map "previous completed day" values onto every bar of each day.
    which = np.repeat(np.arange(len(starts)), ends - starts)
    prev_idx = which - 1
    valid = prev_idx >= 0
    safe = np.where(valid, prev_idx, 0)

    def prev(values: FloatArray) -> FloatArray:
        return np.where(valid, values[safe], np.nan)

    first = np.zeros(len(day), dtype=bool)
    first[starts] = True
    # Running high/low within the current day, up to and including bar i.
    hi_so_far = np.empty(len(day))
    lo_so_far = np.empty(len(day))
    for a, e in zip(starts.tolist(), ends.tolist(), strict=True):
        hi_so_far[a:e] = np.maximum.accumulate(b.high[a:e])
        lo_so_far[a:e] = np.minimum.accumulate(b.low[a:e])
    return PriorDay(
        day=day,
        first_bar_of_day=first,
        prev_high=prev(d_high),
        prev_low=prev(d_low),
        prev_close=prev(d_close),
        prev_range=prev(d_high - d_low),
        daily_atr=prev(d_atr),
        day_high_so_far=hi_so_far,
        day_low_so_far=lo_so_far,
        day_open=d_open[which],
    )


def _tod_relative_volume(ctx: StrategyContext, lookback_days: int) -> FloatArray:
    """Volume of bar i divided by the median volume of the same
    New-York minute-of-day over the previous `lookback_days` days that
    had a bar at that minute. Causal: today's own bar is excluded."""
    vol = ctx.bars.volume.tolist()
    minute = ctx.cal.ny_minute.tolist()
    history: dict[int, deque[float]] = {}
    out = np.full(ctx.n, np.nan)
    for i, (v, mnt) in enumerate(zip(vol, minute, strict=True)):
        past = history.get(mnt)
        if past is not None and len(past) >= max(5, lookback_days // 2):
            med = float(np.median(np.asarray(past)))
            if med > 0 and v == v:
                out[i] = v / med
        if v == v:  # not NaN
            if past is None:
                past = deque(maxlen=lookback_days)
                history[mnt] = past
            past.append(v)
    return out


Generator = Callable[[StrategyContext, Params], SignalSet]


@dataclass(frozen=True, slots=True)
class GeneratorSpec:
    generator_id: str
    fn: Generator
    version: str
    defaults: dict[str, Any]
    grid: dict[str, list[Any]]
    description: str
    requires_real_volume: bool = False
    requires_aux: tuple[str, ...] = ()
    supports_signal_exit: bool = False
    optional_aux: tuple[str, ...] = ()
    """Aux series used when configured, never required (no BLOCK without)."""

    def resolve(self, params: Params | None) -> dict[str, Any]:
        merged = dict(self.defaults)
        for key, value in (params or {}).items():
            if key not in self.defaults:
                raise KeyError(f"{self.generator_id}: unknown parameter {key!r}")
            merged[key] = value
        return merged


GENERATORS: dict[str, GeneratorSpec] = {}


class InstrumentMismatchError(ValueError):
    """A generator was handed bars of an instrument it is not defined for
    (e.g. an NQ opening-range study given gold). Experiments turn this
    into BLOCKED; nothing is relabelled."""


def require_symbol(ctx: StrategyContext, accepted: frozenset[str], who: str) -> None:
    symbol = "".join(ch for ch in ctx.bars.instrument.upper() if ch.isalnum())
    if not any(symbol.startswith(a) for a in accepted):
        raise InstrumentMismatchError(
            f"{who} is defined only for {sorted(accepted)}; refusing "
            f"{ctx.bars.instrument!r} (results would be mislabelled)"
        )


def register(
    generator_id: str,
    *,
    version: str,
    defaults: dict[str, Any],
    grid: dict[str, list[Any]] | None = None,
    description: str,
    requires_real_volume: bool = False,
    requires_aux: tuple[str, ...] = (),
    supports_signal_exit: bool = False,
    optional_aux: tuple[str, ...] = (),
) -> Callable[[Generator], Generator]:
    def wrap(fn: Generator) -> Generator:
        if generator_id in GENERATORS:
            raise ValueError(f"generator {generator_id} registered twice")
        for key in grid or {}:
            if key not in defaults:
                raise ValueError(f"{generator_id}: grid key {key} has no default")
        GENERATORS[generator_id] = GeneratorSpec(
            generator_id=generator_id,
            fn=fn,
            version=version,
            defaults=defaults,
            grid=grid or {},
            description=description,
            requires_real_volume=requires_real_volume,
            requires_aux=requires_aux,
            supports_signal_exit=supports_signal_exit,
            optional_aux=optional_aux,
        )
        return fn

    return wrap


def decision_indices(ctx: StrategyContext, mask: BoolArray) -> list[int]:
    """Indices where `mask` is true, restricted to the decision window
    and to bars that have a next bar."""
    idx = np.flatnonzero(mask)
    return [int(i) for i in idx if ctx.can_decide(int(i))]


def first_per_day(ctx: StrategyContext, indices: list[int], day: IntArray) -> list[int]:
    seen: set[int] = set()
    out: list[int] = []
    for i in indices:
        d = int(day[i])
        if d not in seen:
            seen.add(d)
            out.append(i)
    return out


def session_names() -> tuple[str, ...]:
    return ("any", *SESSIONS)
