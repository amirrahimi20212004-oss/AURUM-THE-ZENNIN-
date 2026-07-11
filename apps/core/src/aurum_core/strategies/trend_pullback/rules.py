"""DOC-14 §5's swing-point, impulse-leg, and pullback-depth primitives.

Pure functions over `CandleLike` sequences (`strategies.framework.types`
— already served by `MarketView` in ascending close-time order, the
approved raw-data channel every `StrategyContext` carries). These are
**not** Feature Engine features: `find_confirmed_swing_lows/highs` and
`identify_impulse_leg` need to scan an up-to-`leg_lookback`-candle
historical window and label *every* candle in it, which
`FeatureView.feature()`'s single-current-value-at-evaluation_time
interface structurally cannot serve (see `intelligence.engine`'s `atr`/
`ema_close_1h` for the features that *are* real-time, current-value
quantities and so *are* Feature-Engine-owned). DOC-14 §5's swing/leg
definitions are also this strategy's own rules, not a shared
cross-strategy descriptor — so computing them here, directly over
`MarketView`-served candles, does not "calculate a feature" in the
Feature Engine sense; it is the same category of work as computing the
candidate's own entry/stop/target prices, which nobody disputes belongs
to the strategy.

One narrow, explicitly-flagged exception: DOC-14 §5.2's L-02
("`B.high - A.low >= leg_min_atr x atr` **at B's close**") needs ATR's
value at a specific *past* candle, not "now" — again something
`FeatureView` cannot serve (it only ever answers "what is ATR at
`context.evaluation_time`"). `_average_true_range_ending_at` below
recomputes the same bounded, stateless SMA-of-true-range arithmetic
`intelligence.features.average_true_range` uses, purely as an internal
helper for this one historical check. The strategy's *real-time* ATR
check (DOC-14 §7 C-05, "volatility floor now") still comes exclusively
from `FeatureView` in `strategy.py` — this helper is never used for
that.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from aurum_core.strategies.framework.types import CandleLike

Direction = Literal["long", "short"]


def _low(candle: CandleLike) -> Decimal:
    return Decimal(candle.low.as_decimal_string())


def _high(candle: CandleLike) -> Decimal:
    return Decimal(candle.high.as_decimal_string())


def _close(candle: CandleLike) -> Decimal:
    return Decimal(candle.close.as_decimal_string())


@dataclass(frozen=True, slots=True)
class SwingPoint:
    candle_id: str
    index: int
    price: Decimal


def find_confirmed_swing_lows(
    candles: Sequence[CandleLike], *, k: int
) -> tuple[SwingPoint, ...]:
    """DOC-14 §5.1: candle `i` is a swing low iff `low[i] < low[i-j]` and
    `low[i] < low[i+j]` for every `j` in `1..k` (strict — ties
    disqualify), confirmed only once `k` further candles have closed
    (i.e. only indices with both `k` neighbours present in `candles`
    are considered at all)."""
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")
    lows = [_low(c) for c in candles]
    n = len(candles)
    points = []
    for i in range(k, n - k):
        if all(lows[i] < lows[i - j] for j in range(1, k + 1)) and all(
            lows[i] < lows[i + j] for j in range(1, k + 1)
        ):
            points.append(
                SwingPoint(candle_id=candles[i].candle_id, index=i, price=lows[i])
            )
    return tuple(points)


def find_confirmed_swing_highs(
    candles: Sequence[CandleLike], *, k: int
) -> tuple[SwingPoint, ...]:
    """Mirror of `find_confirmed_swing_lows` for swing highs."""
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")
    highs = [_high(c) for c in candles]
    n = len(candles)
    points = []
    for i in range(k, n - k):
        if all(highs[i] > highs[i - j] for j in range(1, k + 1)) and all(
            highs[i] > highs[i + j] for j in range(1, k + 1)
        ):
            points.append(
                SwingPoint(candle_id=candles[i].candle_id, index=i, price=highs[i])
            )
    return tuple(points)


def _average_true_range_ending_at(
    candles: Sequence[CandleLike], *, end_index: int, period: int
) -> Decimal | None:
    """SMA of true range over the `period` candles ending at `end_index`
    (inclusive) — `None` if fewer than `period + 1` candles are
    available up to that point (no prior candle to seed the first true
    range). See module docstring: used only for DOC-14 §5.2 L-02's
    historical check, never for the strategy's real-time ATR (C-05)."""
    if end_index - period < 0:
        return None
    window = candles[end_index - period : end_index + 1]
    true_ranges = []
    for i in range(1, len(window)):
        previous, current = window[i - 1], window[i]
        high_d, low_d, prev_close_d = _high(current), _low(current), _close(previous)
        true_ranges.append(
            max(high_d - low_d, abs(high_d - prev_close_d), abs(low_d - prev_close_d))
        )
    return sum(true_ranges, Decimal(0)) / Decimal(period)


@dataclass(frozen=True, slots=True)
class ImpulseLeg:
    direction: Direction
    start: SwingPoint  # "A" — the swing preceding the move
    end: SwingPoint  # "B" — the swing the pullback retraces from


def identify_impulse_leg(
    candles: Sequence[CandleLike],
    *,
    direction: Direction,
    k: int,
    leg_lookback: int,
    leg_min_atr: Decimal,
    atr_period: int,
) -> ImpulseLeg | None:
    """DOC-14 §5.2, generalised to both directions. Long: `B` is the most
    recent confirmed swing high within `leg_lookback` candles of the
    latest candle, `A` is the most recent confirmed swing low strictly
    preceding `B`. Short mirrors this with highs/lows swapped. Tie-break
    (multiple candidate `B`s): most recent wins — this function searches
    from the most recent confirmed swing point backward and returns the
    first that satisfies L-01/L-02/L-03."""
    n = len(candles)
    lookback_start_index = max(0, n - leg_lookback)

    swing_highs = find_confirmed_swing_highs(candles, k=k)
    swing_lows = find_confirmed_swing_lows(candles, k=k)
    end_points, start_points = (
        (swing_highs, swing_lows) if direction == "long" else (swing_lows, swing_highs)
    )

    candidate_ends = [p for p in end_points if p.index >= lookback_start_index]
    candidate_ends.sort(key=lambda p: p.index, reverse=True)

    for end in candidate_ends:
        preceding_starts = [p for p in start_points if p.index < end.index]
        if not preceding_starts:
            continue  # L-01: no qualifying A
        start = max(preceding_starts, key=lambda p: p.index)

        atr_at_end = _average_true_range_ending_at(
            candles, end_index=end.index, period=atr_period
        )
        if atr_at_end is None or atr_at_end <= 0:
            continue  # cannot evaluate L-02 without a real ATR at B

        leg_size = (
            (end.price - start.price)
            if direction == "long"
            else (start.price - end.price)
        )
        if leg_size < leg_min_atr * atr_at_end:
            continue  # L-02 fails

        # L-03: kept as an explicit, independent check for DOC-14
        # fidelity even though it is provably unreachable given how
        # `start` was just chosen above: `start` is always the *nearest*
        # preceding member of `start_points` before `end` (the `max(...,
        # key=index)` two lines up), so by construction no other member
        # of `start_points` can have an index strictly between
        # `start.index` and `end.index` — `breaking_points` is always
        # empty, for any candle data. DOC-14 §5.2's own definition of A
        # ("most recent confirmed swing low strictly preceding B")
        # already guarantees this; see `test_strategies_trend_pullback_
        # rules.py`'s corresponding test for the real, provable
        # consequence (a superseded earlier swing low is simply never
        # chosen as A, not "chosen then rejected"). Left in place rather
        # than deleted so a future revision of how `start` is selected
        # doesn't silently lose this rule.
        breaking_points = [p for p in start_points if start.index < p.index < end.index]
        if direction == "long":
            broke = any(p.price < start.price for p in breaking_points)
        else:
            broke = any(p.price > start.price for p in breaking_points)
        if broke:
            continue  # L-03 fails

        return ImpulseLeg(direction=direction, start=start, end=end)

    return None


@dataclass(frozen=True, slots=True)
class PullbackState:
    deepest_candle_id: str
    deepest_index: int
    deepest_price: Decimal
    depth_ratio: Decimal


def compute_pullback_depth(
    candles: Sequence[CandleLike], *, leg: ImpulseLeg
) -> PullbackState | None:
    """DOC-14 §5.3: `d = (B.high - L_pb) / (B.high - A.low)` for a long
    leg (mirrored low/high for short), where `L_pb` is the deepest
    retracement extreme among closed candles strictly after `B` up to
    the latest candle. `None` if no candle has closed after `B` yet (no
    pullback has had a chance to form)."""
    after_end = candles[leg.end.index + 1 :]
    if not after_end:
        return None

    leg_span = abs(leg.end.price - leg.start.price)
    if leg_span == 0:
        return None

    # (index, price, candle) triples so ties can be broken toward the
    # most recent candle (DOC-14 §5.3: "most recent if tied") by sorting
    # on index *after* price, rather than relying on min/max's
    # first-occurrence-wins default.
    extremes = [
        (
            leg.end.index + 1 + offset,
            (_low(c) if leg.direction == "long" else _high(c)),
            c,
        )
        for offset, c in enumerate(after_end)
    ]
    if leg.direction == "long":
        best_index, deepest_price, deepest_candle = min(
            extremes, key=lambda item: (item[1], -item[0])
        )
        depth = (leg.end.price - deepest_price) / leg_span
    else:
        best_index, deepest_price, deepest_candle = max(
            extremes, key=lambda item: (item[1], item[0])
        )
        depth = (deepest_price - leg.end.price) / leg_span

    return PullbackState(
        deepest_candle_id=deepest_candle.candle_id,
        deepest_index=best_index,
        deepest_price=deepest_price,
        depth_ratio=depth,
    )
