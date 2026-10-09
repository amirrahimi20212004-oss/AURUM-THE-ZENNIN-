"""A driftless random walk playing exactly the ORB's barrier game.

The ORB exits at a stop one unit away, a target ten units away, or the
session close, whichever comes first. Two of those three are barriers and
Brownian motion is scale-free, so a driftless walk hits the stop first
with probability 10/11 whatever the stop's width. Stop width should not
matter at all.

The third exit is what breaks the symmetry. The session ends after a
fixed number of bars, and a fixed duration is not scale-free. A stop one
bar's volatility away is resolved almost at once; a stop five bars'
volatility away, with a target fifty away, often outlives the session.

This module measures that. It walks a driftless process at a grid of
stop-to-volatility ratios, applies the same three exits, and reports what
the geometry alone implies. Nothing about the real market enters.

**Barriers are watched continuously, not once a bar.** Stepping bar by bar
and testing only at each step misses the crossings that happen in
between, and when the stop is a fraction of a bar's volatility that is
most of them - a coarse walk returns 0.83 where the right answer is
0.9091. Between two sampled points the path is a Brownian bridge, whose
probability of having touched a barrier has a closed form, and drawing
against it restores continuous monitoring at bar cost. `validate` below
checks the whole thing against 10/11 with the clock switched off.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from itertools import pairwise

TARGET_MULTIPLE = 10.0
BARS_AFTER_ENTRY = 77  # the ORB enters on bar 2 of 78 and exits on the last
PATHS = 12000
# Below this the bridge probability is under 5e-5 and is not worth an exp().
_NEGLIGIBLE = 5.0
# One Gaussian increment per bar plus a bridge correction is accurate while
# the stop is not tiny against a bar's move. Below roughly a quarter of a
# bar's volatility the path can cross both barriers several times inside one
# bar and a single bridge draw stops being enough; `validate` measures where
# that starts to bite. Every real trade in this study sits above it, and
# `run.py` reports the share that does.
ACCURACY_FLOOR = 0.25


@dataclass(frozen=True, slots=True)
class Point:
    """What the geometry implies at one stop-to-volatility ratio."""

    stop_over_sigma: float
    p_stop: float
    p_target: float
    p_close: float
    mean_r: float
    mean_r_given_close: float
    paths: int

    @property
    def p_stop_given_resolved(self) -> float:
        resolved = self.p_stop + self.p_target
        return self.p_stop / resolved if resolved > 0 else float("nan")


def simulate(
    stop_over_sigma: float,
    *,
    paths: int = PATHS,
    bars: int = BARS_AFTER_ENTRY,
    seed: int = 20260927,
) -> Point:
    """One point on the curve. Increments are one bar's volatility."""
    stop = -stop_over_sigma
    target = TARGET_MULTIPLE * stop_over_sigma
    rng = random.Random(seed)
    gauss = rng.gauss
    uniform = rng.random
    exp = math.exp

    stops = targets = closes = 0
    total_r = 0.0
    close_r = 0.0
    for _ in range(paths):
        x = 0.0
        outcome = "close"
        for _bar in range(bars):
            y = x + gauss(0.0, 1.0)
            # The stop is tested first in every case, matching the rule's own
            # within-bar convention. Accepting a target because the bar closed
            # beyond it, without first asking whether the path dipped through
            # the stop on the way, is the mistake that makes a small stop look
            # profitable: at a stop 0.15 of a bar's volatility away, a bar
            # closing at +2 had a better-than-even chance of touching it first.
            if y <= stop:
                outcome = "stop"
                break
            d = (x - stop) * (y - stop)
            if d < _NEGLIGIBLE and uniform() < exp(-2.0 * d):
                outcome = "stop"
                break
            if y >= target:
                outcome = "target"
                break
            d = (target - x) * (target - y)
            if d < _NEGLIGIBLE and uniform() < exp(-2.0 * d):
                outcome = "target"
                break
            x = y
        if outcome == "stop":
            stops += 1
            total_r += -1.0
        elif outcome == "target":
            targets += 1
            total_r += TARGET_MULTIPLE
        else:
            closes += 1
            r = x / stop_over_sigma
            total_r += r
            close_r += r
    return Point(
        stop_over_sigma=stop_over_sigma,
        p_stop=stops / paths,
        p_target=targets / paths,
        p_close=closes / paths,
        mean_r=total_r / paths,
        mean_r_given_close=(close_r / closes) if closes else float("nan"),
        paths=paths,
    )


def validate(*, paths: int = 20000) -> dict[str, object]:
    """With the clock switched off the answer must be 10/11 at every scale.

    This is the check that the barrier monitoring is right. A walk that
    tests only at bar closes fails it badly at small ratios, which is
    exactly where the ORB's narrow side lives.
    """
    rows = []
    for ratio in (0.10, 0.25, 0.5, 1.0, 2.0, 4.0):
        p = simulate(ratio, paths=paths, bars=20000, seed=11 + int(ratio * 100))
        rows.append(
            {
                "stop_over_sigma": ratio,
                "in_scope": ratio >= ACCURACY_FLOOR,
                "p_stop": round(p.p_stop, 4),
                "p_target": round(p.p_target, 4),
                "p_unresolved": round(p.p_close, 4),
                "mean_r": round(p.mean_r, 4),
                "error_in_p_stop": round(p.p_stop - 10.0 / 11.0, 4),
            }
        )
    in_scope = [r for r in rows if r["in_scope"]]
    worst = max(abs(r["error_in_p_stop"]) for r in in_scope)  # type: ignore[arg-type]
    below = [r for r in rows if not r["in_scope"]]
    return {
        "theory_p_stop": round(10.0 / 11.0, 4),
        "theory_mean_r": 0.0,
        "accuracy_floor": ACCURACY_FLOOR,
        "rows": rows,
        "worst_absolute_error_in_scope": round(worst, 4),
        "worst_absolute_error_below_the_floor": round(
            max((abs(r["error_in_p_stop"]) for r in below), default=0.0),
            4,  # type: ignore[arg-type]
        ),
        "passes": worst < 0.008,
    }


def curve(
    low: float = ACCURACY_FLOOR,
    high: float = 6.0,
    points: int = 28,
    *,
    paths: int = PATHS,
) -> list[Point]:
    """The whole curve, on a logarithmic grid of stop-to-volatility."""
    return [
        simulate(
            low * (high / low) ** (i / (points - 1)),
            paths=paths,
            seed=20260927 + i,
        )
        for i in range(points)
    ]


def interpolate(points: list[Point], ratio: float) -> float:
    """Expectancy the curve implies at an arbitrary ratio, log-linearly."""
    if ratio <= points[0].stop_over_sigma:
        return points[0].mean_r
    if ratio >= points[-1].stop_over_sigma:
        return points[-1].mean_r
    for a, b in pairwise(points):
        if a.stop_over_sigma <= ratio <= b.stop_over_sigma:
            span = math.log(b.stop_over_sigma / a.stop_over_sigma)
            w = math.log(ratio / a.stop_over_sigma) / span if span > 0 else 0.0
            return a.mean_r + w * (b.mean_r - a.mean_r)
    return points[-1].mean_r
