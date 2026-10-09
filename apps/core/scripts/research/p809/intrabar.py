"""P809 intrabar resolution — settling the barrier race by observation.

A five-minute candle records four prices and no order. When both the
stop and the target sit inside one candle's range, the backtest has to
guess which came first, and P804 chose the stop because guessing the
target manufactures wins the data cannot support. That choice is honest
and it is still a guess, so it belongs in the residual until it is
measured.

It can be measured. The vendor serves one-minute, one-second and finer
candles, and at a finer resolution most ambiguous five-minute bars
resolve into an ordered sequence. This module re-runs the identical rule
- same opening range, same entry, same stop, same target, same close -
reading the path between the barriers at whatever resolution is asked
for, and reports how much the answer moves.

Nothing else changes. This is the same trade, watched more closely.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import Session

TARGET_MULTIPLE = 10.0


@dataclass(frozen=True, slots=True)
class Resolved:
    """One trade re-resolved at some resolution."""

    exit_reason: str
    gross_r: float
    bars_held: int
    ambiguous_bars: int  # bars whose range spanned both barriers


def resolve(
    bars,
    entry: float,
    stop: float,
    target: float,
    direction: int,
    *,
    order: str = "stop_first",
) -> Resolved:
    """Walk the bars and take the first barrier the tape shows.

    `order` decides only what happens inside a single bar that spans both
    barriers, which is the one thing the tape does not record. At fine
    enough resolution such bars become rare and the choice stops
    mattering, which is the point of running this at several
    resolutions.
    """
    risk = abs(entry - stop)
    ambiguous = 0
    for i, b in enumerate(bars):
        if direction == 1:
            hit_stop = b.low <= stop
            hit_target = b.high >= target
        else:
            hit_stop = b.high >= stop
            hit_target = b.low <= target
        if hit_stop and hit_target:
            ambiguous += 1
            first = "stop" if order == "stop_first" else "target"
        elif hit_stop:
            first = "stop"
        elif hit_target:
            first = "target"
        else:
            continue
        if first == "stop":
            return Resolved("stop", -1.0, i + 1, ambiguous)
        return Resolved("target", TARGET_MULTIPLE, i + 1, ambiguous)
    last = bars[-1].close
    return Resolved(
        "close", direction * (last - entry) / risk, len(bars), ambiguous
    )


def census(bars, entry: float, stop: float, target: float, direction: int) -> dict:
    """How often the tape cannot say which barrier came first."""
    spans = 0
    seen = 0
    for b in bars:
        seen += 1
        if direction == 1:
            both = b.low <= stop and b.high >= target
            done = b.low <= stop or b.high >= target
        else:
            both = b.high >= stop and b.low <= target
            done = b.high >= stop or b.low <= target
        if both:
            spans += 1
        if done:
            break
    return {"ambiguous": spans, "bars_scanned": seen}


def trade_bars(session: Session, fine: Session | None, resolution: str):
    """The bars a trade is watched on, from the entry bar onward."""
    if resolution == "5m" or fine is None:
        return session.bars[1:]
    # The five-minute entry is the open of the 09:35 candle. At a finer
    # resolution the same instant is the open of the first fine bar whose
    # timestamp is at or after that candle's.
    start = session.bars[1].ts
    return [b for b in fine.bars if b.ts >= start]
