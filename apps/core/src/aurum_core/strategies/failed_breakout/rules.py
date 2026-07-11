"""DOC-24 §5's reference-level, sweep, rejection, retest, and trigger
primitives.

Pure functions over `CandleLike` sequences (`strategies.framework.types`
— already served by `MarketView` in ascending close-time order), exactly
the same "compute deterministically over raw candles rather than force
it through `FeatureView`'s single-current-value interface" pattern
`strategies.trend_pullback.rules` established, for the identical reason:
level/sweep/retest identification needs to scan an up-to-`level_lookback`
-candle historical window and label many candles in it, which
`FeatureView.feature()` structurally cannot serve.

**Swing-point duplication, disclosed:** D-03 (prior swing level) reuses
DOC-14 §5.1's exact swing-point definition (confirmation lag `k`, strict
inequality both sides). The four-line implementation is duplicated here
rather than imported from `strategies.trend_pullback.rules` — each
strategy package is meant to be independent (docs/03 §7: "one package
per strategy," no cross-strategy import), and importing across strategy
packages would create a fragile dependency between two otherwise
unrelated modules for a handful of lines. If a third strategy needs the
same primitive, factoring it into `strategies.framework` (a genuinely
shared, strategy-agnostic location) becomes the right call — not before.

**Session-window simplification, disclosed:** D-02's "most recently
completed session" uses `intelligence.sessions`'s existing, approved
(Milestone 3) pure functions directly. Calling `intelligence.sessions`
from `strategies` does not violate the import boundary (the
import-linter contract forbids `strategies -> marketdata/api/risk/
ai_gateway`, not `-> intelligence`) and does not violate "no storage
clients" (docs/03 §3): these functions are pure, stateless computations
over a UTC timestamp, not a database read. `_most_recent_completed_
session_window` below is a documented, deliberate simplification (step
back exactly one day if still inside today's window) — it does not
handle the Friday/weekend closure boundary specially; good enough for a
research-only strategy, not claimed as a general-purpose session-history
utility.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Literal

from aurum_core.intelligence.sessions import (
    london_session_window_utc,
    new_york_session_window_utc,
)
from aurum_core.strategies.framework.types import CandleLike

Direction = Literal["long", "short"]
LevelKind = Literal["previous_day", "session", "prior_swing"]

_LEVEL_KIND_PRIORITY: dict[LevelKind, int] = {
    "previous_day": 2,
    "session": 1,
    "prior_swing": 0,
}
"""DOC-24 §5.2 OD-3: tie-break priority when two level kinds are
established at the exact same candle index — previous-day beats
session beats prior-swing. Arbitrary but fixed and documented, not
invented ad hoc at the point of use."""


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


def find_confirmed_swing_highs(
    candles: Sequence[CandleLike], *, k: int
) -> tuple[SwingPoint, ...]:
    """DOC-14 §5.1 / DOC-24 §5.1 D-03: candle `i` is a swing high iff
    `high[i] > high[i-j]` and `high[i] > high[i+j]` for every `j` in
    `1..k` (strict — ties disqualify), confirmed only once `k` further
    candles have closed."""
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


def find_confirmed_swing_lows(
    candles: Sequence[CandleLike], *, k: int
) -> tuple[SwingPoint, ...]:
    """Mirror of `find_confirmed_swing_highs` for swing lows."""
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


@dataclass(frozen=True, slots=True)
class ReferenceLevel:
    kind: LevelKind
    direction: Direction
    value: Decimal
    established_index: int
    """Index (into the same candle window every rule function receives)
    at which this level's value became final/knowable — the last
    candle of the defining previous-day/session window, or the swing
    point's own confirmation index (`swing_index + k`). Used only for
    §5.2's "most recently established" tie-break, never persisted."""
    source_candle_id: str
    """The specific candle that set the extreme value — the evidence
    reference, distinct from `established_index` (when the level
    became final)."""


def _floor_to_utc_day(instant: datetime) -> datetime:
    return instant.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)


def previous_day_level(
    candles: Sequence[CandleLike], *, evaluation_time: datetime, direction: Direction
) -> ReferenceLevel | None:
    """DOC-24 §5.1 D-01: previous UTC calendar day's high (short) or low
    (long). A deliberate fixed-UTC-midnight simplification pending the
    vendor daily-boundary convention (docs/06 §5.8, still open) — not
    docs/07 §9's NY-17:00 daily-*candle* convention, flagged as such."""
    day_end = _floor_to_utc_day(evaluation_time)
    day_start = day_end - timedelta(days=1)
    indexed = [
        (i, c) for i, c in enumerate(candles) if day_start <= c.open_time < day_end
    ]
    if not indexed:
        return None
    established_index = indexed[-1][0]
    if direction == "short":
        _, source_candle = max(indexed, key=lambda pair: _high(pair[1]))
        return ReferenceLevel(
            kind="previous_day",
            direction=direction,
            value=_high(source_candle),
            established_index=established_index,
            source_candle_id=source_candle.candle_id,
        )
    _, source_candle = min(indexed, key=lambda pair: _low(pair[1]))
    return ReferenceLevel(
        kind="previous_day",
        direction=direction,
        value=_low(source_candle),
        established_index=established_index,
        source_candle_id=source_candle.candle_id,
    )


def _most_recent_completed_session_window(
    evaluation_time: datetime,
    window_fn: Callable[[datetime], tuple[datetime, datetime]],
) -> tuple[datetime, datetime]:
    window = window_fn(evaluation_time)
    if window[1] <= evaluation_time:
        return window
    return window_fn(evaluation_time - timedelta(days=1))


def session_level(
    candles: Sequence[CandleLike], *, evaluation_time: datetime, direction: Direction
) -> ReferenceLevel | None:
    """DOC-24 §5.1 D-02: the most recently completed London or New York
    session's high (short) or low (long), whichever session closed most
    recently relative to `evaluation_time`."""
    london_start, london_end = _most_recent_completed_session_window(
        evaluation_time, london_session_window_utc
    )
    ny_start, ny_end = _most_recent_completed_session_window(
        evaluation_time, new_york_session_window_utc
    )
    session_start, session_end = (
        (london_start, london_end) if london_end >= ny_end else (ny_start, ny_end)
    )
    indexed = [
        (i, c)
        for i, c in enumerate(candles)
        if session_start <= c.open_time < session_end
    ]
    if not indexed:
        return None
    established_index = indexed[-1][0]
    if direction == "short":
        _, source_candle = max(indexed, key=lambda pair: _high(pair[1]))
        return ReferenceLevel(
            kind="session",
            direction=direction,
            value=_high(source_candle),
            established_index=established_index,
            source_candle_id=source_candle.candle_id,
        )
    _, source_candle = min(indexed, key=lambda pair: _low(pair[1]))
    return ReferenceLevel(
        kind="session",
        direction=direction,
        value=_low(source_candle),
        established_index=established_index,
        source_candle_id=source_candle.candle_id,
    )


def prior_swing_level(
    candles: Sequence[CandleLike], *, direction: Direction, k: int, level_lookback: int
) -> ReferenceLevel | None:
    """DOC-24 §5.1 D-03: the most recent confirmed swing high (short) or
    low (long) within `level_lookback` candles of the latest candle,
    strictly preceding it."""
    n = len(candles)
    lookback_start_index = max(0, n - level_lookback)
    points = (
        find_confirmed_swing_highs(candles, k=k)
        if direction == "short"
        else find_confirmed_swing_lows(candles, k=k)
    )
    eligible = [
        p for p in points if p.index >= lookback_start_index and p.index < n - 1
    ]
    if not eligible:
        return None
    latest = max(eligible, key=lambda p: p.index)
    return ReferenceLevel(
        kind="prior_swing",
        direction=direction,
        value=latest.price,
        established_index=latest.index + k,
        source_candle_id=latest.candle_id,
    )


def select_active_level(
    candles: Sequence[CandleLike],
    *,
    evaluation_time: datetime,
    direction: Direction,
    k: int,
    level_lookback: int,
) -> ReferenceLevel | None:
    """DOC-24 §5.2: exactly one active reference level (or none) per
    direction — whichever eligible kind was most recently established,
    tie-broken by `_LEVEL_KIND_PRIORITY`."""
    candidates = [
        level
        for level in (
            previous_day_level(
                candles, evaluation_time=evaluation_time, direction=direction
            ),
            session_level(
                candles, evaluation_time=evaluation_time, direction=direction
            ),
            prior_swing_level(
                candles, direction=direction, k=k, level_lookback=level_lookback
            ),
        )
        if level is not None and level.established_index < len(candles) - 1
    ]
    if not candidates:
        return None
    return max(
        candidates,
        key=lambda level: (level.established_index, _LEVEL_KIND_PRIORITY[level.kind]),
    )


SweepCycleState = Literal[
    "no_level",
    "no_sweep",
    "awaiting_rejection",
    "sweep_accepted",
    "sweep_too_shallow",
    "sweep_too_deep",
    "awaiting_retest",
    "retest_not_reached",
    "invalidated_rebreak",
    "awaiting_trigger",
    "trigger_expired",
    "triggered",
]

SWEEP_CYCLE_STATE_PROGRESS: dict[SweepCycleState, int] = {
    "no_level": 0,
    "no_sweep": 1,
    "sweep_too_shallow": 2,
    "sweep_too_deep": 2,
    "sweep_accepted": 2,
    "awaiting_rejection": 3,
    "retest_not_reached": 4,
    "invalidated_rebreak": 4,
    "awaiting_retest": 5,
    "trigger_expired": 6,
    "awaiting_trigger": 6,
    "triggered": 7,
}
"""How far a `SweepCycleOutcome` progressed through DOC-24 §6's state
machine, for `strategy.py`'s own cross-direction tie-break: when neither
`long` nor `short` reaches `triggered`, the more informative (further
progressed) outcome is reported as the `NoTrade` reason, never whichever
direction happened to be tried first."""


@dataclass(frozen=True, slots=True)
class SweepCycleOutcome:
    state: SweepCycleState
    reason_codes: tuple[str, ...]
    level: ReferenceLevel | None = None
    sweep_extreme: Decimal | None = None
    sweep_extreme_candle_id: str | None = None
    rejection_candle_id: str | None = None
    retest_candle_id: str | None = None
    trigger_candle_id: str | None = None


def evaluate_sweep_cycle(
    candles: Sequence[CandleLike],
    *,
    direction: Direction,
    k: int,
    level_lookback: int,
    min_sweep_atr: Decimal,
    max_sweep_atr: Decimal,
    sweep_timeout: int,
    retest_window: int,
    retest_proximity_atr: Decimal,
    trigger_expiry: int,
    atr: Decimal,
) -> SweepCycleOutcome:
    """DOC-24 §5.3-§5.5, §8 I-01/I-04/I-05: the single, stateless,
    forward-scanning evaluation of the sweep/rejection/retest/trigger
    cycle against the current `select_active_level` result, recomputed
    fresh from `candles` every call (P-01) — never stored between
    evaluations. Trigger confirmation (TR-01) is checked only against
    the *last* candle in `candles`, exactly mirroring DOC-14 §7 C-04's
    own "current 5m close" pattern: this function is called once per
    closed candle, so "did the trigger fire" only ever means "right
    now," never "at some earlier point we failed to notice."
    """
    n = len(candles)
    evaluation_time = candles[-1].close_time
    level = select_active_level(
        candles,
        evaluation_time=evaluation_time,
        direction=direction,
        k=k,
        level_lookback=level_lookback,
    )
    if level is None:
        return SweepCycleOutcome(
            state="no_level", reason_codes=("C-02", "NO_ELIGIBLE_REFERENCE_LEVEL")
        )

    is_short = direction == "short"
    beyond: Callable[[Decimal, Decimal], bool] = (
        (lambda price, ref: price > ref)
        if is_short
        else (lambda price, ref: price < ref)
    )
    extreme_of = _high if is_short else _low
    back_inside: Callable[[Decimal, Decimal], bool] = (
        (lambda price, ref: price <= ref)
        if is_short
        else (lambda price, ref: price >= ref)
    )

    sweep_start = next(
        (
            i
            for i in range(level.established_index + 1, n)
            if beyond(extreme_of(candles[i]), level.value)
        ),
        None,
    )
    if sweep_start is None:
        return SweepCycleOutcome(
            state="no_sweep", reason_codes=("C-02", "NO_SWEEP_DETECTED"), level=level
        )

    sweep_timeout_limit = sweep_start + sweep_timeout - 1
    scan_limit = min(sweep_timeout_limit, n - 1)
    running_extreme = extreme_of(candles[sweep_start])
    rejection_index: int | None = None
    for i in range(sweep_start, scan_limit + 1):
        candidate_extreme = extreme_of(candles[i])
        running_extreme = (
            max(running_extreme, candidate_extreme)
            if is_short
            else min(running_extreme, candidate_extreme)
        )
        if back_inside(_close(candles[i]), level.value):
            rejection_index = i
            break

    if rejection_index is None:
        if scan_limit == sweep_timeout_limit:
            return SweepCycleOutcome(
                state="sweep_accepted",
                reason_codes=("C-02", "SWEEP_ACCEPTED_NO_REJECTION"),
                level=level,
                sweep_extreme=running_extreme,
            )
        return SweepCycleOutcome(
            state="awaiting_rejection",
            reason_codes=("C-02", "AWAITING_REJECTION"),
            level=level,
            sweep_extreme=running_extreme,
        )

    sweep_extreme = running_extreme
    sweep_extreme_candle_id = max(
        (candles[i] for i in range(sweep_start, rejection_index + 1)),
        key=lambda c: extreme_of(c) if is_short else -extreme_of(c),
    ).candle_id
    excursion = abs(sweep_extreme - level.value)
    atr_floor_distance = min_sweep_atr * atr
    atr_ceiling_distance = max_sweep_atr * atr
    if excursion < atr_floor_distance:
        return SweepCycleOutcome(
            state="sweep_too_shallow",
            reason_codes=("C-02", "SWEEP_TOO_SHALLOW"),
            level=level,
            sweep_extreme=sweep_extreme,
            sweep_extreme_candle_id=sweep_extreme_candle_id,
            rejection_candle_id=candles[rejection_index].candle_id,
        )
    if excursion > atr_ceiling_distance:
        return SweepCycleOutcome(
            state="sweep_too_deep",
            reason_codes=("C-02", "SWEEP_TOO_DEEP"),
            level=level,
            sweep_extreme=sweep_extreme,
            sweep_extreme_candle_id=sweep_extreme_candle_id,
            rejection_candle_id=candles[rejection_index].candle_id,
        )

    proximity = retest_proximity_atr * atr
    retest_target = level.value + proximity if is_short else level.value - proximity
    inside_of: Callable[[Decimal], bool] = (
        (lambda price: price <= retest_target)
        if is_short
        else (lambda price: price >= retest_target)
    )

    retest_scan_limit = min(rejection_index + retest_window, n - 1)
    retest_index: int | None = None
    for i in range(rejection_index + 1, retest_scan_limit + 1):
        if beyond(extreme_of(candles[i]), sweep_extreme):
            return SweepCycleOutcome(
                state="invalidated_rebreak",
                reason_codes=("I-01", "INVALIDATED_REBREAK"),
                level=level,
                sweep_extreme=sweep_extreme,
                sweep_extreme_candle_id=sweep_extreme_candle_id,
                rejection_candle_id=candles[rejection_index].candle_id,
            )
        entry_side_price = _low(candles[i]) if is_short else _high(candles[i])
        if inside_of(entry_side_price):
            retest_index = i
            break

    if retest_index is None:
        if retest_scan_limit == rejection_index + retest_window:
            return SweepCycleOutcome(
                state="retest_not_reached",
                reason_codes=("I-04", "RETEST_NOT_REACHED"),
                level=level,
                sweep_extreme=sweep_extreme,
                sweep_extreme_candle_id=sweep_extreme_candle_id,
                rejection_candle_id=candles[rejection_index].candle_id,
            )
        return SweepCycleOutcome(
            state="awaiting_retest",
            reason_codes=("C-02", "AWAITING_RETEST"),
            level=level,
            sweep_extreme=sweep_extreme,
            sweep_extreme_candle_id=sweep_extreme_candle_id,
            rejection_candle_id=candles[rejection_index].candle_id,
        )

    for i in range(retest_index + 1, n):
        if beyond(extreme_of(candles[i]), sweep_extreme):
            return SweepCycleOutcome(
                state="invalidated_rebreak",
                reason_codes=("I-01", "INVALIDATED_REBREAK"),
                level=level,
                sweep_extreme=sweep_extreme,
                sweep_extreme_candle_id=sweep_extreme_candle_id,
                rejection_candle_id=candles[rejection_index].candle_id,
                retest_candle_id=candles[retest_index].candle_id,
            )

    current_index = n - 1
    if current_index <= retest_index:
        return SweepCycleOutcome(
            state="awaiting_trigger",
            reason_codes=("C-04", "AWAITING_TRIGGER"),
            level=level,
            sweep_extreme=sweep_extreme,
            sweep_extreme_candle_id=sweep_extreme_candle_id,
            rejection_candle_id=candles[rejection_index].candle_id,
            retest_candle_id=candles[retest_index].candle_id,
        )

    current = candles[current_index]
    retest_candle = candles[retest_index]
    triggered = (
        _close(current) < _low(retest_candle) and _close(current) < level.value
        if is_short
        else _close(current) > _high(retest_candle) and _close(current) > level.value
    )
    if triggered:
        return SweepCycleOutcome(
            state="triggered",
            reason_codes=("TR-01",),
            level=level,
            sweep_extreme=sweep_extreme,
            sweep_extreme_candle_id=sweep_extreme_candle_id,
            rejection_candle_id=candles[rejection_index].candle_id,
            retest_candle_id=candles[retest_index].candle_id,
            trigger_candle_id=current.candle_id,
        )

    candles_since_retest = current_index - retest_index
    if candles_since_retest > trigger_expiry:
        return SweepCycleOutcome(
            state="trigger_expired",
            reason_codes=("I-05", "TRIGGER_EXPIRED"),
            level=level,
            sweep_extreme=sweep_extreme,
            sweep_extreme_candle_id=sweep_extreme_candle_id,
            rejection_candle_id=candles[rejection_index].candle_id,
            retest_candle_id=candles[retest_index].candle_id,
        )
    return SweepCycleOutcome(
        state="awaiting_trigger",
        reason_codes=("C-04", "AWAITING_TRIGGER"),
        level=level,
        sweep_extreme=sweep_extreme,
        sweep_extreme_candle_id=sweep_extreme_candle_id,
        rejection_candle_id=candles[rejection_index].candle_id,
        retest_candle_id=candles[retest_index].candle_id,
    )
