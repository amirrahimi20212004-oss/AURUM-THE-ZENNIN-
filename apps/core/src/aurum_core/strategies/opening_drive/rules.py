"""DOC-25 §5's session-selection, opening-range, drive-direction, and
trigger primitives.

Pure functions over `CandleLike` sequences (`strategies.framework.types`
— already served by `MarketView` in ascending close-time order), the
identical "compute deterministically over raw candles rather than force
it through `FeatureView`'s single-current-value interface" pattern
`strategies.trend_pullback.rules`/`strategies.failed_breakout.rules`
both establish — here because opening-window/opening-range identification
needs to scan a small, session-anchored historical window and label
every candle in it, which `FeatureView.feature()` structurally cannot
serve.

Unlike Trend Pullback (swing/leg detection) and Failed Breakout
(reference-level/sweep/rejection/retest detection), Opening Drive needs
**no price-structure primitive at all**: its window is anchored purely
by session-open time, an already-approved, mechanical `intelligence.
sessions` computation (docs/07 §4-§5) — calling it from `strategies` does
not violate the import boundary (the import-linter contract forbids
`strategies -> marketdata/api/risk/ai_gateway`, not `-> intelligence`),
the identical justification DOC-24's `rules.py` already documents for
its own session-level reference.

**Trigger-detection asymmetry, disclosed (matches DOC-24's own
`evaluate_sweep_cycle` precedent exactly):** invalidation (I-01) is a
structural, permanent fact once true — scanned across every candle since
the opening window closed, unbounded by `trigger_window` — while the
trigger (TR-01) is checked **only against the single most-recent candle**
in the sequence passed in: this function is called once per closed
candle, so "did the trigger fire" only ever means "right now," never "at
some earlier point we failed to notice" (the identical semantics DOC-24
`rules.py`'s own module docstring documents for its trigger phase).
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

from aurum_core.intelligence.sessions import (
    london_session_window_utc,
    new_york_session_window_utc,
)
from aurum_core.strategies.framework.types import CandleLike

Direction = Literal["long", "short"]
SessionKind = Literal["london", "new_york"]


def _open(candle: CandleLike) -> Decimal:
    return Decimal(candle.open.as_decimal_string())


def _high(candle: CandleLike) -> Decimal:
    return Decimal(candle.high.as_decimal_string())


def _low(candle: CandleLike) -> Decimal:
    return Decimal(candle.low.as_decimal_string())


def _close(candle: CandleLike) -> Decimal:
    return Decimal(candle.close.as_decimal_string())


def _most_recent_session_open(
    evaluation_time: datetime,
    window_fn: Callable[[datetime], tuple[datetime, datetime]],
) -> datetime:
    """The most recent instant at or before `evaluation_time` at which
    this session (per `window_fn`) opened — today's occurrence if it has
    already started (regardless of whether it has *closed* yet, unlike
    DOC-24 `rules.py`'s `_most_recent_completed_session_window`, which
    requires the whole window closed), else yesterday's."""
    start, _end = window_fn(evaluation_time)
    if start <= evaluation_time:
        return start
    return window_fn(evaluation_time - timedelta(days=1))[0]


def select_active_session(evaluation_time: datetime) -> tuple[SessionKind, datetime]:
    """DOC-25 §5.1 OW-01: whichever of London/New York opened most
    recently at or before `evaluation_time`. Ties (both open at the
    identical instant — not possible under docs/07 §4/§5's real hours,
    kept only for totality) are broken by fixed priority: London wins —
    arbitrary but fixed and documented, the same convention DOC-24 §5.2
    OD-3 already establishes for its own level-kind tie-break."""
    london_open = _most_recent_session_open(evaluation_time, london_session_window_utc)
    ny_open = _most_recent_session_open(evaluation_time, new_york_session_window_utc)
    if ny_open > london_open:
        return "new_york", ny_open
    return "london", london_open


OpeningDriveCycleState = Literal[
    "window_forming",
    "drive_too_shallow",
    "awaiting_trigger",
    "invalidated_rebreak",
    "trigger_expired",
    "triggered",
]


@dataclass(frozen=True, slots=True, kw_only=True)
class OpeningDriveCycleOutcome:
    state: OpeningDriveCycleState
    reason_codes: tuple[str, ...]
    session_kind: SessionKind
    session_date: date
    direction: Direction | None = None
    opening_range_high: Decimal | None = None
    opening_range_low: Decimal | None = None
    window_start_candle_id: str | None = None
    window_end_candle_id: str | None = None
    trigger_candle_id: str | None = None


def evaluate_opening_drive_cycle(
    candles: Sequence[CandleLike],
    *,
    evaluation_time: datetime,
    opening_window_candles: int,
    min_drive_atr: Decimal,
    trigger_window: int,
    atr: Decimal,
) -> OpeningDriveCycleOutcome:
    """DOC-25 §5.1-§5.4, §8 I-01/I-03: the single, stateless,
    forward-scanning evaluation of the opening-window/opening-range/
    drive/trigger cycle for whichever session (`select_active_session`)
    is current at `evaluation_time`, recomputed fresh from `candles`
    every call (P-01) — never stored between evaluations. Unlike
    `strategies.failed_breakout.rules.evaluate_sweep_cycle`, no
    `direction` parameter is taken: exactly one direction (or none) is
    ever eligible per opening window (DOC-25 §5.3 OR-03), determined by
    the drive itself, never chosen by the caller.
    """
    session_kind, active_open = select_active_session(evaluation_time)
    session_date = active_open.date()

    eligible_indices = [i for i, c in enumerate(candles) if c.open_time >= active_open]
    if len(eligible_indices) < opening_window_candles:
        return OpeningDriveCycleOutcome(
            state="window_forming",
            reason_codes=("C-02", "OPENING_WINDOW_NOT_FORMED"),
            session_kind=session_kind,
            session_date=session_date,
        )

    window_indices = eligible_indices[:opening_window_candles]
    window = [candles[i] for i in window_indices]
    window_end_index = window_indices[-1]

    or_high = max(_high(c) for c in window)
    or_low = min(_low(c) for c in window)
    drive = _close(window[-1]) - _open(window[0])
    threshold = min_drive_atr * atr
    window_start_candle_id = window[0].candle_id
    window_end_candle_id = window[-1].candle_id

    if drive >= threshold:
        direction: Direction = "long"
    elif drive <= -threshold:
        direction = "short"
    else:
        return OpeningDriveCycleOutcome(
            state="drive_too_shallow",
            reason_codes=("C-03", "DRIVE_TOO_SHALLOW"),
            session_kind=session_kind,
            session_date=session_date,
            opening_range_high=or_high,
            opening_range_low=or_low,
            window_start_candle_id=window_start_candle_id,
            window_end_candle_id=window_end_candle_id,
        )

    is_long = direction == "long"
    trigger_level = or_high if is_long else or_low
    invalidate_level = or_low if is_long else or_high
    triggered_at: Callable[[Decimal], bool] = (
        (lambda price: price > trigger_level)
        if is_long
        else (lambda price: price < trigger_level)
    )
    invalidated_at: Callable[[Decimal], bool] = (
        (lambda price: price < invalidate_level)
        if is_long
        else (lambda price: price > invalidate_level)
    )

    n = len(candles)

    # I-01: invalidation is a structural, permanent fact -- scan every
    # candle since the window closed, unbounded by trigger_window (a
    # re-break after the nominal trigger deadline is still a real
    # invalidation, mirroring DOC-24 rules.py's own post-retest rebreak
    # scan precedence exactly).
    for i in range(window_end_index + 1, n):
        if invalidated_at(_close(candles[i])):
            return OpeningDriveCycleOutcome(
                state="invalidated_rebreak",
                reason_codes=("I-01", "INVALIDATED_OPENING_RANGE_REBREAK"),
                session_kind=session_kind,
                session_date=session_date,
                direction=direction,
                opening_range_high=or_high,
                opening_range_low=or_low,
                window_start_candle_id=window_start_candle_id,
                window_end_candle_id=window_end_candle_id,
            )

    current_index = n - 1
    if current_index <= window_end_index:
        return OpeningDriveCycleOutcome(
            state="awaiting_trigger",
            reason_codes=("C-04", "AWAITING_TRIGGER"),
            session_kind=session_kind,
            session_date=session_date,
            direction=direction,
            opening_range_high=or_high,
            opening_range_low=or_low,
            window_start_candle_id=window_start_candle_id,
            window_end_candle_id=window_end_candle_id,
        )

    current = candles[current_index]
    if triggered_at(_close(current)):
        return OpeningDriveCycleOutcome(
            state="triggered",
            reason_codes=("TR-01",),
            session_kind=session_kind,
            session_date=session_date,
            direction=direction,
            opening_range_high=or_high,
            opening_range_low=or_low,
            window_start_candle_id=window_start_candle_id,
            window_end_candle_id=window_end_candle_id,
            trigger_candle_id=current.candle_id,
        )

    if current_index - window_end_index > trigger_window:
        return OpeningDriveCycleOutcome(
            state="trigger_expired",
            reason_codes=("I-03", "TRIGGER_EXPIRED"),
            session_kind=session_kind,
            session_date=session_date,
            direction=direction,
            opening_range_high=or_high,
            opening_range_low=or_low,
            window_start_candle_id=window_start_candle_id,
            window_end_candle_id=window_end_candle_id,
        )
    return OpeningDriveCycleOutcome(
        state="awaiting_trigger",
        reason_codes=("C-04", "AWAITING_TRIGGER"),
        session_kind=session_kind,
        session_date=session_date,
        direction=direction,
        opening_range_high=or_high,
        opening_range_low=or_low,
        window_start_candle_id=window_start_candle_id,
        window_end_candle_id=window_end_candle_id,
    )
