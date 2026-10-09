"""P810 execution delay — the same rule, entered late.

The published rule enters at the open of the second five-minute bar. An
account that cannot get there - a slow fill, a manual trader, a queue -
enters later. Nothing else about the rule moves: the stop stays at the
opening range extreme the rule names, so a later entry means a different
distance to it and therefore a different R, and the target stays at ten
times whatever that distance turns out to be.

A delayed entry can also arrive on the wrong side of the stop. The
published rule says nothing about that case, so the trade is recorded as
unplaceable and counted rather than repaired.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import Session
from rules import MIN_STOP_DISTANCE, TARGET_MULTIPLE


def run_delayed(session: Session, bars_late: int) -> dict | str:
    """The published rule with the entry pushed `bars_late` bars later."""
    opening = session.opening_range
    if opening.close > opening.open:
        direction = 1
    elif opening.close < opening.open:
        direction = -1
    else:
        return "flat_opening_range"

    rest = session.bars[1 + bars_late:]
    if len(rest) < 2:
        return "no_session_left"
    entry = rest[0].open
    stop = opening.low if direction == 1 else opening.high
    risk = (entry - stop) * direction
    if risk <= 0.0:
        return "already_through_the_stop"
    if risk < MIN_STOP_DISTANCE:
        return "stop_inside_one_tick"
    target = entry + direction * TARGET_MULTIPLE * risk

    exit_price, reason, held = rest[-1].close, "close", len(rest)
    for index, bar in enumerate(rest, start=1):
        hit_stop = bar.low <= stop if direction == 1 else bar.high >= stop
        hit_target = bar.high >= target if direction == 1 else bar.low <= target
        if hit_stop:
            exit_price, reason, held = stop, "stop", index
            break
        if hit_target:
            exit_price, reason, held = target, "target", index
            break
    return {
        "day": session.day,
        "symbol": session.symbol,
        "direction": direction,
        "entry": entry,
        "risk_per_share": risk,
        "gross_r": (exit_price - entry) * direction / risk,
        "exit_reason": reason,
        "bars_held": held,
    }
