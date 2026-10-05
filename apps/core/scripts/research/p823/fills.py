"""P823 — order fills measured against the one-second tape.

Everything downstream of this module is a difference of two prices
that the tape actually shows, which is what lets P823 claim measured
execution rather than modelled execution.

THE TAPE IS SPARSE, SO LATENCY IS IN SECONDS
--------------------------------------------
Only seconds that printed appear in the arrays: ES carries ~11,400
bars across a 14,400-second window, gold ~10,800. Stepping forward one
INDEX is therefore not stepping forward one second, and on the quieter
instruments it averages a third longer. Every latency here is applied
to the TIMESTAMP and resolved by search, so "one second late" means
one second on the clock for every instrument.

A STOP IS NOT FILLED AT ITS LEVEL
---------------------------------
P822 priced the stop gap as a constant 0.0152 R at a one-times stop
and scaled it. This module stops assuming it. A stop becomes a market
order when touched, so it is resolved in two steps: find the first
second whose range crosses the level, then fill at the open of the
first second at or after the trigger plus the latency. The fill is NOT
clamped to the level. A stop that fills better than its level because
price snapped back is a real event and counting only the bad side
would manufacture the very cost this milestone is trying to measure.

Latency zero is kept in the ladder and labelled for what it is: the
idealisation every backtest in this programme has used until now.

LIMIT ORDERS GET A BRACKET, NOT A GUESS
---------------------------------------
Queue position is unmeasurable here (see reality.py), so a resting
limit order is resolved twice: once assuming the front of the queue,
where touching the level fills, and once assuming the back, where
price must trade a full tick through. Conclusions that hold at both
ends hold regardless of queue position; conclusions that do not are
reported as bracketed rather than resolved.
"""

from __future__ import annotations

import pickle
from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
CACHE1S = SCRATCH / "p819" / "cache1s"
SYMBOLS = ("ESF", "GCF", "NQF", "QQQ", "SIF", "SPY")
EASTERN = ZoneInfo("America/New_York")
OPEN_ET = time(9, 30)
OR_MINUTES = 30
LATENCIES = (0, 1, 2, 5, 10, 30)


@dataclass(frozen=True)
class Day:
    """One instrument-day of one-second OHLCV, plus its tick size."""

    symbol: str
    day: str
    ts: list
    o: list
    h: list
    lo: list
    c: list
    v: list
    tick: float

    def __len__(self) -> int:
        return len(self.ts)


def _tick_of(closes) -> float:
    """The modal positive price increment, which is the tick size.

    The minimum increment is the wrong statistic: one bad print or one
    float artefact sets it, and QQQ then reads 0.001 instead of 0.01.
    The mode over observed increments is robust to both.
    """
    seen = Counter()
    prev = None
    for x in closes:
        if prev is not None:
            d = round(abs(x - prev), 6)
            if d > 0:
                seen[d] += 1
        prev = x
    if not seen:
        return 0.01
    # The tick is the smallest increment that accounts for a real share
    # of moves, not merely the most common one: a very liquid name
    # spends most seconds unchanged or one tick, a quiet one two.
    total = sum(seen.values())
    for d, n in sorted(seen.items()):
        if n >= 0.05 * total:
            return d
    return min(seen)


def load(symbol: str) -> dict[str, Day]:
    with open(CACHE1S / f"{symbol}.pkl", "rb") as fh:
        raw = pickle.load(fh)
    out: dict[str, Day] = {}
    for day, (ts, b) in raw.items():
        if len(ts) < 600:
            continue
        out[day] = Day(symbol, day, list(ts), list(b["o"]), list(b["h"]),
                       list(b["l"]), list(b["c"]), list(b["v"]),
                       _tick_of(b["c"]))
    return out


def open_ts(day: str) -> int:
    """09:30 Eastern on that date, as a UTC epoch second.

    Computed through the zone rather than by a fixed offset, so the
    daylight-saving boundary does not silently shift the opening range
    by an hour for half the sample.
    """
    d = datetime.strptime(day, "%Y-%m-%d").date()
    return int(datetime.combine(d, OPEN_ET, tzinfo=EASTERN).timestamp())


def index_at(ts, t: int, lo: int = 0) -> int:
    """First bar at or after time `t`. Returns len(ts) if none."""
    return bisect_left(ts, t, lo)


def opening_range(d: Day, minutes: int = OR_MINUTES):
    """(high, low, index after the range) or None if the day is short."""
    t0 = open_ts(d.day)
    i0 = index_at(d.ts, t0)
    i1 = index_at(d.ts, t0 + minutes * 60, i0)
    if i1 - i0 < 60 or i1 >= len(d):
        return None
    return max(d.h[i0:i1]), min(d.lo[i0:i1]), i1


def first_cross(d: Day, i0: int, i1: int, level: float, up: bool):
    """First index in [i0, i1) whose range reaches `level`."""
    if up:
        for i in range(i0, min(i1, len(d))):
            if d.h[i] >= level:
                return i
    else:
        for i in range(i0, min(i1, len(d))):
            if d.lo[i] <= level:
                return i
    return None


def fill_after(d: Day, trigger: int, latency_s: int, level: float,
               up: bool) -> tuple[int, float]:
    """Where a market order sent at `trigger` actually fills.

    At zero latency the fill is the level itself, which is the
    idealisation; at any real latency it is the open of the first
    second at or after the trigger plus that delay. When the tape ends
    before the delay elapses, the last print is used and the caller
    can see it through the returned index.
    """
    if latency_s <= 0:
        return trigger, level
    j = index_at(d.ts, d.ts[trigger] + latency_s, trigger)
    if j >= len(d):
        j = len(d) - 1
        return j, d.c[j]
    return j, d.o[j]


def stop_order(d: Day, i0: int, i1: int, level: float, up: bool,
               latency_s: int):
    """A stop: trigger on touch, then fill as a market order."""
    t = first_cross(d, i0, i1, level, up)
    if t is None:
        return None
    j, px = fill_after(d, t, latency_s, level, up)
    return {"trigger": t, "fill_index": j, "fill": px,
            "slip": (px - level) if up else (level - px),
            "seconds": d.ts[j] - d.ts[t]}


def limit_order(d: Day, i0: int, i1: int, level: float, up: bool,
                mode: str = "optimistic"):
    """A resting limit order, under one of the two queue assumptions.

    `up` is the direction price must travel to REACH the level, so a
    buy limit below the market has up=False. Optimistic fills on touch;
    pessimistic needs a full tick through, which is the strongest
    statement the tape can make about an order at the back of a queue.
    """
    lvl = level if mode == "optimistic" else (
        level + d.tick if up else level - d.tick)
    i = first_cross(d, i0, i1, lvl, up)
    if i is None:
        return None
    return {"fill_index": i, "fill": level, "mode": mode}


def roll_spread(d: Day, i0: int, i1: int) -> float | None:
    """Roll's effective spread on one-second closes, or None.

    Positive autocovariance means the estimator's assumptions do not
    hold in that window. P820 settled that such windows are reported
    unmeasurable rather than clamped to zero, because clamping turns
    an estimator failure into a free lunch.
    """
    i1 = min(i1, len(d))
    if i1 - i0 < 120:
        return None
    dp = [d.c[i] - d.c[i - 1] for i in range(i0 + 1, i1)]
    n = len(dp) - 1
    if n < 60:
        return None
    m = sum(dp) / len(dp)
    cov = sum((dp[i] - m) * (dp[i + 1] - m) for i in range(n)) / n
    if cov >= 0:
        return None
    return 2.0 * (-cov) ** 0.5
