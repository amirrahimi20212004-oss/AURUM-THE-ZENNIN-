"""P808 — the intraday path as the object of study.

P807 left one thing unexplained. The session's endpoint drifts nowhere in
the *wide-stop* direction, geometry is neutral by theorem, session state
is controlled by the paired design, and yet the wide side reaches the
close far more often and earns the strategy's return there.

So the question moved to the path. This module reconstructs every
session's full intraday evolution from the entry bar onward and measures
its shape, with no reference to any trade's outcome.

One convention runs through everything. The path is always expressed **in
the signal's direction** - the direction the opening range closed, which
is what the rule keys on - so that a positive number means price went the
way the opening move pointed, whether that way was up or down. That makes
long and short sessions directly comparable and is the only orientation
in which the question "does the opening move persist?" can be asked at
all.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p806"))

from data import Session
from forced import LONG, SHORT, run_forced, signal_direction
from rules import Trade

BARS_AFTER_ENTRY = 77

# Eastern wall-clock for each bar index after the entry. The entry is the
# open of bar 2, at 09:35, so bar index 1 closes at 09:40.
CLOCK: dict[int, str] = {
    1: "09:40",
    2: "09:45",
    3: "09:50",
    6: "10:05",
    9: "10:20",
    12: "10:35",
    18: "11:05",
    24: "11:35",
    30: "12:05",
    36: "12:35",
    42: "13:05",
    48: "13:35",
    54: "14:05",
    60: "14:35",
    66: "15:05",
    72: "15:35",
    77: "close",
}
# The horizons the brief names, as bar counts after the entry.
HORIZONS: list[tuple[int, str]] = [
    (1, "5 min"),
    (2, "10 min"),
    (3, "15 min"),
    (6, "30 min"),
    (12, "60 min"),
    (18, "90 min"),
    (24, "120 min"),
    (77, "close"),
]


@dataclass(frozen=True, slots=True)
class PathShape:
    """What a session's path looks like, independent of any trade."""

    bars_positive: int
    bars_negative: int
    distance_travelled: float  # total absolute bar-to-bar movement
    net_move: float  # signed, in the signal's direction
    efficiency: float  # |net| / distance; 1 is a straight line
    tortuosity: float  # distance / |net|; the reciprocal, capped
    reversals: int  # sign changes of the bar-to-bar move
    turning_points: int  # local extrema of the running path
    persistence: float  # lag-1 autocorrelation of bar-to-bar moves
    max_favourable: float  # in the signal's direction
    max_adverse: float
    time_to_max_favourable: int
    time_to_max_adverse: int
    directional_consistency: float  # share of bars closing the signal's way
    curvature: float  # mean signed second difference, normalised


@dataclass(frozen=True, slots=True)
class SessionPath:
    """One session: its oriented path, its shape, and both sides' trades."""

    day: str
    signal: int
    entry: float
    sigma: float  # per-bar volatility, as a fraction of price
    path: tuple[float, ...]  # oriented return from entry, one per bar
    shape: PathShape
    wide: Trade
    narrow: Trade
    wide_follows_signal: bool

    def at(self, bar: int) -> float:
        return self.path[min(bar, len(self.path)) - 1]


def _stdev(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = sum(values) / len(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def describe(path: list[float]) -> PathShape:
    """Shape metrics for one oriented path. No outcome is consulted."""
    steps = [path[0]] + [path[k] - path[k - 1] for k in range(1, len(path))]
    distance = sum(abs(s) for s in steps)
    net = path[-1]
    efficiency = abs(net) / distance if distance > 0 else 0.0
    reversals = sum(
        1
        for a, b in pairwise(steps)
        if a != 0 and b != 0 and (a > 0) != (b > 0)
    )
    turning = sum(
        1
        for k in range(1, len(path) - 1)
        if (path[k] - path[k - 1]) * (path[k + 1] - path[k]) < 0
    )
    m = sum(steps) / len(steps)
    num = sum((steps[k] - m) * (steps[k + 1] - m) for k in range(len(steps) - 1))
    den = sum((s - m) ** 2 for s in steps)
    best = max(path)
    worst = min(path)
    second = [path[k + 1] - 2 * path[k] + path[k - 1] for k in range(1, len(path) - 1)]
    scale = _stdev(steps)
    return PathShape(
        bars_positive=sum(1 for v in path if v > 0),
        bars_negative=sum(1 for v in path if v < 0),
        distance_travelled=distance,
        net_move=net,
        efficiency=efficiency,
        tortuosity=min(50.0, distance / abs(net)) if net != 0 else 50.0,
        reversals=reversals,
        turning_points=turning,
        persistence=num / den if den > 0 else 0.0,
        max_favourable=best,
        max_adverse=worst,
        time_to_max_favourable=path.index(best) + 1,
        time_to_max_adverse=path.index(worst) + 1,
        directional_consistency=sum(1 for s in steps if s > 0) / len(steps),
        curvature=(sum(second) / len(second) / scale) if scale > 0 and second else 0.0,
    )


def build(built: list[Session], *, warmup: int = 252) -> list[SessionPath]:
    """Every session that carries both sides, with its oriented path."""
    out: list[SessionPath] = []
    for i, session in enumerate(built):
        if i < warmup or len(session.bars) < BARS_AFTER_ENTRY + 1:
            continue
        signal = signal_direction(session)
        if signal == 0:
            continue
        long_trade = run_forced(session, LONG)
        short_trade = run_forced(session, SHORT)
        if isinstance(long_trade, str) or isinstance(short_trade, str):
            continue
        wide_is_long = long_trade.risk_per_share > short_trade.risk_per_share
        wide = long_trade if wide_is_long else short_trade
        narrow = short_trade if wide_is_long else long_trade

        entry = long_trade.entry
        rest = session.bars[1:]
        path = [signal * (b.close - entry) / entry for b in rest]
        steps = [path[0]] + [path[k] - path[k - 1] for k in range(1, len(path))]
        out.append(
            SessionPath(
                day=session.day,
                signal=signal,
                entry=entry,
                sigma=_stdev(steps),
                path=tuple(path),
                shape=describe(path),
                wide=wide,
                narrow=narrow,
                wide_follows_signal=(wide.direction == signal),
            )
        )
    return out


def excursions(trade: Trade, session: Session) -> dict[str, float]:
    """MAE and MFE inside the trade's own life, in R, and when they landed."""
    rest = session.bars[1:][: trade.bars_held]
    entry, risk, d = trade.entry, trade.risk_per_share, trade.direction
    favourable = [
        ((b.high - entry) if d == LONG else (entry - b.low)) / risk for b in rest
    ]
    adverse = [
        ((b.low - entry) if d == LONG else (entry - b.high)) / risk for b in rest
    ]
    mfe = max(favourable)
    mae = min(adverse)
    return {
        "mfe_r": mfe,
        "mae_r": mae,
        "time_to_mfe": favourable.index(mfe) + 1,
        "time_to_mae": adverse.index(mae) + 1,
        "bars_held": float(trade.bars_held),
    }
