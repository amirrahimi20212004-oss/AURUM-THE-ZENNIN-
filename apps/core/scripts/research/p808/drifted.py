"""The same barrier walk P807 validated, now carrying a drift.

P807's simulator answered "what would this geometry earn if price were
driftless?" and the answer was zero at every stop width. P808 measures a
drift, so the natural follow-up is the structural one: feed that measured
drift into the same walk and see whether it reproduces what the two sides
actually earned. If it does, the mechanism is closed; if the simulation
falls short, something besides drift is at work.

Each session contributes its own two problems, described by two
dimensionless numbers: the stop in units of that session's per-bar
volatility, and the per-bar drift in the same units. A side that faces
the signal's direction carries the drift; the opposite side carries its
negative. Nothing is fitted - the drift is the one measured number, the
same for every session.

`validate` re-runs P807's check: with the drift set to zero the walk must
return 10/11 and an expectancy of zero.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

TARGET_MULTIPLE = 10.0
BARS_AFTER_ENTRY = 77
_NEGLIGIBLE = 5.0
ACCURACY_FLOOR = 0.25


@dataclass(frozen=True, slots=True)
class Outcome:
    p_stop: float
    p_target: float
    p_close: float
    mean_r: float
    paths: int


def walk(
    stop_over_sigma: float,
    drift_per_bar_sigma: float,
    *,
    paths: int,
    bars: int = BARS_AFTER_ENTRY,
    rng: random.Random,
) -> Outcome:
    """One session-side. Barriers watched continuously by Brownian bridge.

    The bridge probability is the driftless one. Over a single bar the
    drift here is a small fraction of a standard deviation - the measured
    value puts it under one part in a hundred - so its effect on the
    probability of having touched a barrier *within* that bar is far
    below the Monte Carlo error, while its effect on where the bar ends
    is carried exactly by the increment's mean.
    """
    stop = -stop_over_sigma
    target = TARGET_MULTIPLE * stop_over_sigma
    gauss = rng.gauss
    uniform = rng.random
    exp = math.exp

    stops = targets = closes = 0
    total = 0.0
    for _ in range(paths):
        x = 0.0
        outcome = "close"
        for _bar in range(bars):
            y = x + gauss(drift_per_bar_sigma, 1.0)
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
            total += -1.0
        elif outcome == "target":
            targets += 1
            total += TARGET_MULTIPLE
        else:
            closes += 1
            total += x / stop_over_sigma
    return Outcome(
        p_stop=stops / paths,
        p_target=targets / paths,
        p_close=closes / paths,
        mean_r=total / paths,
        paths=paths,
    )


def validate(*, paths: int = 20000, seed: int = 20260928) -> dict[str, object]:
    """With the drift switched off the answer must be 10/11 and zero."""
    rows = []
    for ratio in (0.25, 0.5, 1.0, 2.0, 4.0):
        rng = random.Random(seed + int(ratio * 100))
        o = walk(ratio, 0.0, paths=paths, bars=20000, rng=rng)
        rows.append(
            {
                "stop_over_sigma": ratio,
                "p_stop": round(o.p_stop, 4),
                "mean_r": round(o.mean_r, 4),
                "error_in_p_stop": round(o.p_stop - 10.0 / 11.0, 4),
            }
        )
    worst = max(abs(r["error_in_p_stop"]) for r in rows)  # type: ignore[arg-type]
    return {
        "theory_p_stop": round(10.0 / 11.0, 4),
        "rows": rows,
        "worst_absolute_error": round(worst, 4),
        "passes": worst < 0.008,
    }


def population(
    problems: list[tuple[float, float]],
    *,
    paths_each: int = 300,
    seed: int = 20260928,
) -> dict[str, float]:
    """Average over every session's own (stop/sigma, drift/sigma) pair."""
    rng = random.Random(seed)
    total_r = p_stop = p_target = p_close = 0.0
    used = 0
    for ratio, drift in problems:
        if ratio <= 0 or not math.isfinite(ratio) or not math.isfinite(drift):
            continue
        o = walk(ratio, drift, paths=paths_each, rng=rng)
        total_r += o.mean_r
        p_stop += o.p_stop
        p_target += o.p_target
        p_close += o.p_close
        used += 1
    if used == 0:
        return {"sessions": 0}
    return {
        "sessions": used,
        "paths_each": paths_each,
        "mean_r": total_r / used,
        "p_stop": p_stop / used,
        "p_target": p_target / used,
        "p_close": p_close / used,
    }
