"""The published ORB rule with the direction imposed.

P806 needs to know what the rule would have earned had it been told which
way to trade rather than working it out from the opening range. That is
the only way to separate what the geometry gives from what the entry
signal adds, because the two are otherwise measured on the same trade.

Nothing here changes an entry, an exit or a parameter. The walk is
`rules.run_session` with the direction supplied instead of derived, and
`validate` asserts that supplying the direction the rule would have
chosen reproduces the rule exactly, on every session, before anything is
computed from it.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import Session
from rules import (
    MIN_STOP_DISTANCE,
    NO_TRADE_FLAT,
    NO_TRADE_SUB_TICK,
    NO_TRADE_ZERO_RANGE,
    TARGET_MULTIPLE,
    Trade,
    run_session,
)

LONG = 1
SHORT = -1


def signal_direction(session: Session) -> int:
    """Which way the published rule would trade this session, or 0."""
    opening = session.bars[0]
    if opening.close > opening.open:
        return LONG
    if opening.close < opening.open:
        return SHORT
    return 0


def run_forced(
    session: Session, direction: int, *, pessimistic_stop: bool = False
) -> Trade | str:
    """The published rule, with `direction` imposed on the entry.

    Every other element is the rule's own: entry at the open of the
    second five-minute bar, stop at the opening range's far side, target
    at ten times the entry-to-stop distance, liquidation at the close,
    and the same stop-before-target convention inside a bar.

    `pessimistic_stop` measures one of the paper's own assumptions rather
    than changing the rule. The paper fills a stop at the stop price even
    when price gapped straight through it, which flatters the result.
    With this set, a bar that opens beyond the stop fills at its open
    instead. The default is the rule as published; the flag exists so the
    assumption's cost can be priced.
    """
    if direction not in (LONG, SHORT):
        raise ValueError(f"direction must be +1 or -1, got {direction!r}")
    opening = session.bars[0]
    rest = session.bars[1:]
    if not rest:
        return NO_TRADE_FLAT
    entry = rest[0].open
    stop = opening.low if direction == LONG else opening.high
    risk = (entry - stop) * direction
    if 0.0 < risk < MIN_STOP_DISTANCE:
        return NO_TRADE_SUB_TICK
    if risk <= 0.0:
        return NO_TRADE_ZERO_RANGE
    target = entry + direction * TARGET_MULTIPLE * risk

    exit_price = rest[-1].close
    reason = "close"
    held = len(rest)
    for index, bar in enumerate(rest, start=1):
        hit_stop = bar.low <= stop if direction == LONG else bar.high >= stop
        hit_target = bar.high >= target if direction == LONG else bar.low <= target
        if hit_stop:
            fill = stop
            if pessimistic_stop:
                gapped = bar.open < stop if direction == LONG else bar.open > stop
                if gapped:
                    fill = bar.open
            exit_price, reason, held = fill, "stop", index
            break
        if hit_target:
            exit_price, reason, held = target, "target", index
            break

    return Trade(
        symbol=session.symbol,
        day=session.day,
        direction=direction,
        entry=entry,
        stop=stop,
        target=target,
        risk_per_share=risk,
        exit_price=exit_price,
        exit_reason=reason,
        bars_held=held,
        gross_r=(exit_price - entry) * direction / risk,
        range_pct=(opening.high - opening.low) / entry,
    )


def validate(built: list[Session]) -> int:
    """Forcing the rule's own direction must reproduce the rule exactly."""
    checked = 0
    for session in built:
        actual = run_session(session)
        direction = signal_direction(session)
        if direction == 0:
            if not isinstance(actual, str):
                raise AssertionError(f"{session.day}: flat range produced a trade")
            continue
        mirror = run_forced(session, direction)
        if isinstance(actual, str) or isinstance(mirror, str):
            if type(actual) is not type(mirror) or actual != mirror:
                raise AssertionError(f"{session.day}: {actual!r} vs {mirror!r}")
            continue
        if (
            actual.direction != mirror.direction
            or actual.exit_reason != mirror.exit_reason
            or abs(actual.gross_r - mirror.gross_r) > 1e-12
            or abs(actual.risk_per_share - mirror.risk_per_share) > 1e-12
        ):
            raise AssertionError(
                f"{session.day}: {actual.exit_reason}/{actual.gross_r} vs "
                f"{mirror.exit_reason}/{mirror.gross_r}"
            )
        checked += 1
    return checked
