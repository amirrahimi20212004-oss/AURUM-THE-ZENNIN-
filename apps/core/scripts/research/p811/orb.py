"""P811 generalised ORB — the same rule at any bar size and any session.

The published rule is defined on the first five-minute candle of the New
York session. Nothing about its logic is specific to five minutes or to
New York: it takes the first bar of a session as the range, enters at the
open of the second, stops at the range extreme, targets ten times that
distance and liquidates at the session close.

So the rule generalises along exactly two axes and no others. The bar
size changes what "the first bar" means. The session anchor changes when
the first bar starts. Everything else - the direction test, the stop, the
ten-to-one target, the close exit, the stop-wins-a-tied-bar convention -
is held exactly as P804 reconstructed it.

Bars at every size are built from the same one-minute tape, so two cells
of the map differ in bar size and never in where their prices came from.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tape import SESSION_MINUTES, SESSIONS

EASTERN = ZoneInfo("America/New_York")
TARGET_MULTIPLE = 10.0
MIN_STOP_TICKS = 1e-9  # a stop distance of zero is unplaceable at any scale
# A session is used only if the tape covers enough of it for the rule to
# mean anything. The threshold is on the window as a whole and on the
# opening bar in particular, because a hole in the opening bar changes
# the range itself.
MIN_COVERAGE = 0.60


@dataclass(frozen=True, slots=True)
class Trade:
    day: str
    direction: int
    entry: float
    stop: float
    risk: float
    gross_r: float
    exit_reason: str
    bars_held: int
    range_pct: float

    @property
    def stop_pct(self) -> float:
        return self.risk / self.entry


def session_windows(minutes: list[tuple], anchor: str) -> dict[str, list[tuple]]:
    """Split the one-minute tape into session windows at one anchor.

    The window is always SESSION_MINUTES long, so a Tokyo window and a
    New York window are the same size and only start at different times.
    A window is keyed by the Eastern date its anchor falls on.
    """
    hour, minute = SESSIONS[anchor]
    by_day: dict[str, list[tuple]] = {}
    for row in minutes:
        t = datetime.fromtimestamp(row[0] * 60, UTC).astimezone(EASTERN)
        offset = (t.hour * 60 + t.minute) - (hour * 60 + minute)
        if offset < 0:
            offset += 1440
            key_date = (t.toordinal() - 1)
        else:
            key_date = t.toordinal()
        if offset >= SESSION_MINUTES:
            continue
        by_day.setdefault(datetime.fromordinal(key_date).date().isoformat(), []).append(
            (offset, row[1], row[2], row[3], row[4])
        )
    for v in by_day.values():
        v.sort(key=lambda r: r[0])
    return by_day


def bars_from(window: list[tuple], size: int) -> list[tuple]:
    """Aggregate a session's base bars into `size`-minute bars.

    The base may be one, three or five minutes; every target timeframe
    is a multiple of its base, so each base bar falls wholly inside one
    target bar and the aggregation is exact rather than approximate.
    """
    buckets: dict[int, list[tuple]] = {}
    for offset, o, h, low, c in window:
        buckets.setdefault(offset // size, []).append((offset, o, h, low, c))
    out = []
    for k in sorted(buckets):
        group = buckets[k]
        out.append(
            (
                k,
                group[0][1],
                max(g[2] for g in group),
                min(g[3] for g in group),
                group[-1][4],
                len(group),
            )
        )
    return out


def run(window: list[tuple], size: int, base: int = 1) -> Trade | str:
    """The published rule on one session at one bar size."""
    if len(window) < MIN_COVERAGE * SESSION_MINUTES / base:
        return "thin_session"
    bars = bars_from(window, size)
    if len(bars) < 2:
        return "too_few_bars"
    opening = bars[0]
    if opening[0] != 0 or opening[5] < MIN_COVERAGE * max(1, size // base):
        return "thin_opening_bar"
    if opening[4] > opening[1]:
        direction = 1
    elif opening[4] < opening[1]:
        direction = -1
    else:
        return "flat_opening_range"

    rest = bars[1:]
    entry = rest[0][1]
    stop = opening[3] if direction == 1 else opening[2]
    risk = (entry - stop) * direction
    if risk <= MIN_STOP_TICKS:
        return "unplaceable_stop"
    target = entry + direction * TARGET_MULTIPLE * risk

    exit_price, reason, held = rest[-1][4], "close", len(rest)
    for index, bar in enumerate(rest, start=1):
        hit_stop = bar[3] <= stop if direction == 1 else bar[2] >= stop
        hit_target = bar[2] >= target if direction == 1 else bar[3] <= target
        if hit_stop:
            exit_price, reason, held = stop, "stop", index
            break
        if hit_target:
            exit_price, reason, held = target, "target", index
            break
    return Trade(
        day="",
        direction=direction,
        entry=entry,
        stop=stop,
        risk=risk,
        gross_r=(exit_price - entry) * direction / risk,
        exit_reason=reason,
        bars_held=held,
        range_pct=(opening[2] - opening[3]) / entry if entry else 0.0,
    )


def run_delayed(
    window: list[tuple], size: int, bars_late: int, base: int = 1
) -> Trade | str:
    """The same rule with the entry pushed `bars_late` bars later."""
    if len(window) < MIN_COVERAGE * SESSION_MINUTES / base:
        return "thin_session"
    bars = bars_from(window, size)
    if len(bars) < 2 + bars_late:
        return "too_few_bars"
    opening = bars[0]
    if opening[0] != 0 or opening[5] < MIN_COVERAGE * max(1, size // base):
        return "thin_opening_bar"
    if opening[4] > opening[1]:
        direction = 1
    elif opening[4] < opening[1]:
        direction = -1
    else:
        return "flat_opening_range"
    rest = bars[1 + bars_late:]
    if len(rest) < 2:
        return "too_few_bars"
    entry = rest[0][1]
    stop = opening[3] if direction == 1 else opening[2]
    risk = (entry - stop) * direction
    if risk <= MIN_STOP_TICKS:
        return "already_through_the_stop"
    target = entry + direction * TARGET_MULTIPLE * risk
    exit_price, reason, held = rest[-1][4], "close", len(rest)
    for index, bar in enumerate(rest, start=1):
        hit_stop = bar[3] <= stop if direction == 1 else bar[2] >= stop
        hit_target = bar[2] >= target if direction == 1 else bar[3] <= target
        if hit_stop:
            exit_price, reason, held = stop, "stop", index
            break
        if hit_target:
            exit_price, reason, held = target, "target", index
            break
    return Trade(
        day="",
        direction=direction,
        entry=entry,
        stop=stop,
        risk=risk,
        gross_r=(exit_price - entry) * direction / risk,
        exit_reason=reason,
        bars_held=held,
        range_pct=(opening[2] - opening[3]) / entry if entry else 0.0,
    )
