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
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from aurum_core.intelligence.sessions import MajorSessionKind
from aurum_core.intelligence.sessions import (
    opening_drive_active_session_utc as _opening_drive_active_session_utc,
)
from aurum_core.strategies.framework.types import CandleLike

Direction = Literal["long", "short"]
SessionKind = MajorSessionKind
"""Alias, preserved for backward compatibility with every existing
caller/test of this module — the type itself now lives in
`intelligence.sessions.MajorSessionKind` (docs/07 §16, Milestone 66:
`select_active_session`'s rule was promoted there so it is reusable
outside this one strategy's own rules module, not duplicated)."""


def _open(candle: CandleLike) -> Decimal:
    return Decimal(candle.open.as_decimal_string())


def _high(candle: CandleLike) -> Decimal:
    return Decimal(candle.high.as_decimal_string())


def _low(candle: CandleLike) -> Decimal:
    return Decimal(candle.low.as_decimal_string())


def _close(candle: CandleLike) -> Decimal:
    return Decimal(candle.close.as_decimal_string())


def select_active_session(evaluation_time: datetime) -> tuple[SessionKind, datetime]:
    """DOC-25 §5.1 OW-01, formalized as docs/07 §16 (Milestone 66):
    whichever of London/New York opened most recently at or before
    `evaluation_time`. Delegates entirely to `intelligence.sessions.
    opening_drive_active_session_utc` — this wrapper exists only so
    every pre-existing caller/test of this module (and `strategy.py`)
    keeps working unchanged; the implementation itself now lives in the
    shared session-mechanics module, not duplicated here."""
    return _opening_drive_active_session_utc(evaluation_time)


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
