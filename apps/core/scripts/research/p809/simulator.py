"""P809 configurable barrier walk — every assumption P808 made, switchable.

P808's simulator made six choices at once: Gaussian increments, constant
volatility across the session, independent increments, Brownian-bridge
barrier monitoring, the stop tested before the target inside a bar, and a
77-bar clock. It reproduced 52.2% of the measured gap. Any of those six
could be carrying the other 47.8%, and the only way to find out is to
change one at a time.

Every mode here is validated the same way P807 validated the original:
with the drift switched off the walk must return 10/11 and an expectancy
of zero, because optional stopping says so whatever the increment
distribution is. A mode that fails that gate is not used.

Nothing is fitted. The drift is P808's one measured number; the
volatility profile, the increment pool and the donor paths are all read
off the tape.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

TARGET_MULTIPLE = 10.0
BARS_AFTER_ENTRY = 77
_NEGLIGIBLE = 5.0


@dataclass(frozen=True, slots=True)
class Outcome:
    p_stop: float
    p_target: float
    p_close: float
    mean_r: float
    paths: int


@dataclass(frozen=True, slots=True)
class Donor:
    """One real session's oriented path, in its own volatility units."""

    close: tuple[float, ...]  # cumulative, standardised
    high: tuple[float, ...]  # running intrabar extreme, same units
    low: tuple[float, ...]
    net: float  # the donor's own total move, for demeaning


@dataclass(frozen=True, slots=True)
class Config:
    """Which of P808's six assumptions this run keeps."""

    increments: str = "gauss"  # gauss | empirical | session | session_ohlc
    monitor: str = "bridge"  # bridge | bridge_target_first | close | substep
    order: str = "stop_first"  # stop_first | target_first (bridge modes)
    substeps: int = 1  # >1 splits each bar, for the substep monitor
    bars: int = BARS_AFTER_ENTRY  # the clock; a huge value switches it off
    profile: tuple[float, ...] = ()  # per-bar sd multipliers, mean square 1
    pool: tuple[float, ...] = ()  # standardised increments, for empirical
    donors: tuple[Donor, ...] = field(default=())
    pairing: str = "random"  # random | self  (which donor a session gets)
    recentre: bool = True  # replace the donor's own drift with the target's
    drift_shape: tuple[float, ...] = ()  # per-bar shares of the total drift


def _sd_at(cfg: Config, bar: int) -> float:
    if not cfg.profile:
        return 1.0
    return cfg.profile[bar] if bar < len(cfg.profile) else cfg.profile[-1]


def _drift_at(cfg: Config, bar: int, total: float) -> float:
    """How much of the session's drift arrives in this bar.

    P808 spread the measured drift evenly over the session. The measured
    ramp is not even - more than half of it has arrived by the first
    hour - so the shape is switchable here and the flat case is the
    default only because that is what P808 assumed.
    """
    if not cfg.drift_shape:
        return total
    share = (
        cfg.drift_shape[bar] if bar < len(cfg.drift_shape) else cfg.drift_shape[-1]
    )
    return total * len(cfg.drift_shape) * share


def _touch(x: float, y: float, barrier: float, var: float, uniform) -> bool:
    """Brownian-bridge crossing over one step of variance `var`."""
    d = (x - barrier) * (y - barrier)
    if d <= 0.0:
        return True
    d /= var
    return d < _NEGLIGIBLE and uniform() < math.exp(-2.0 * d)


def _walk_synthetic(
    stop: float, target: float, drift: float, cfg: Config, rng: random.Random
) -> tuple[str, float]:
    """One path with drawn increments. Returns (outcome, terminal level)."""
    gauss = rng.gauss
    uniform = rng.random
    pool = cfg.pool
    n_pool = len(pool)
    choice = rng.randrange
    sub = max(1, cfg.substeps)
    x = 0.0
    for bar in range(cfg.bars):
        sd = _sd_at(cfg, bar)
        step_sd = sd / math.sqrt(sub)
        step_mu = _drift_at(cfg, bar, drift) / sub
        for _ in range(sub):
            if cfg.increments == "empirical" and n_pool:
                z = pool[choice(n_pool)]
            else:
                z = gauss(0.0, 1.0)
            y = x + step_mu + step_sd * z
            var = step_sd * step_sd
            if cfg.monitor == "close" or cfg.monitor == "substep":
                if y <= stop:
                    return "stop", y
                if y >= target:
                    return "target", y
            else:
                first, second = (stop, target)
                if cfg.order == "target_first" or cfg.monitor == "bridge_target_first":
                    first, second = (target, stop)
                if _touch(x, y, first, var, uniform):
                    return ("stop" if first == stop else "target"), y
                if _touch(x, y, second, var, uniform):
                    return ("stop" if second == stop else "target"), y
            x = y
    return "close", x


def _walk_donor(
    stop: float,
    target: float,
    drift: float,
    cfg: Config,
    rng: random.Random,
    index: int | None = None,
    flip: bool = False,
) -> tuple[str, float]:
    """One path taken from a real session, re-centred on the target drift.

    A donor path is stored oriented in its own session's signal
    direction. A side that trades against the signal sees that path
    negated, and its favourable and adverse extremes swap places -
    without which the replay is not the trade the tape actually took.
    """
    if cfg.pairing == "self" and index is not None:
        donor = cfg.donors[index % len(cfg.donors)]
    else:
        donor = cfg.donors[rng.randrange(len(cfg.donors))]
    sign = -1.0 if flip else 1.0
    n = min(cfg.bars, len(donor.close))
    own = sign * donor.net / len(donor.close)
    adjust = (drift - own) if cfg.recentre else 0.0
    use_ohlc = cfg.increments == "session_ohlc"
    x = 0.0
    for bar in range(n):
        shift = adjust * (bar + 1)
        y = sign * donor.close[bar] + shift
        if use_ohlc:
            if flip:
                hi = -donor.low[bar] + shift
                lo = -donor.high[bar] + shift
            else:
                hi = donor.high[bar] + shift
                lo = donor.low[bar] + shift
            if lo <= stop:
                return "stop", y
            if hi >= target:
                return "target", y
        else:
            if y <= stop:
                return "stop", y
            if y >= target:
                return "target", y
            var = _sd_at(cfg, bar) ** 2
            if _touch(x, y, stop, var, rng.random):
                return "stop", y
            if _touch(x, y, target, var, rng.random):
                return "target", y
        x = y
    return "close", x


def walk(
    stop_over_sigma: float,
    drift_per_bar_sigma: float,
    *,
    paths: int,
    cfg: Config,
    rng: random.Random,
    index: int | None = None,
    flip: bool = False,
) -> Outcome:
    """One session-side under one configuration."""
    stop = -stop_over_sigma
    target = TARGET_MULTIPLE * stop_over_sigma
    donor_mode = cfg.increments in ("session", "session_ohlc")
    stops = targets = closes = 0
    total = 0.0
    for _ in range(paths):
        if donor_mode:
            outcome, level = _walk_donor(
                stop, target, drift_per_bar_sigma, cfg, rng, index, flip
            )
        else:
            outcome, level = _walk_synthetic(
                stop, target, drift_per_bar_sigma, cfg, rng
            )
        if outcome == "stop":
            stops += 1
            total -= 1.0
        elif outcome == "target":
            targets += 1
            total += TARGET_MULTIPLE
        else:
            closes += 1
            total += level / stop_over_sigma
    return Outcome(
        p_stop=stops / paths,
        p_target=targets / paths,
        p_close=closes / paths,
        mean_r=total / paths,
        paths=paths,
    )


def validate(cfg: Config, *, paths: int = 12000, seed: int = 20260929) -> dict:
    """Drift off, clock off: the answer must be 10/11 and zero. A theorem."""
    unclocked = Config(
        increments=cfg.increments,
        monitor=cfg.monitor,
        order=cfg.order,
        substeps=cfg.substeps,
        bars=4000,
        profile=(),
        pool=cfg.pool,
        donors=cfg.donors,
    )
    rows = []
    for ratio in (0.25, 0.5, 1.0, 2.0, 4.0):
        o = walk(
            ratio, 0.0, paths=paths, cfg=unclocked, rng=random.Random(seed + int(ratio * 100))
        )
        resolved = o.p_stop + o.p_target
        rows.append(
            {
                "stop_over_sigma": ratio,
                "p_stop_given_resolved": round(o.p_stop / resolved, 4) if resolved else None,
                "p_unresolved": round(o.p_close, 4),
                "mean_r": round(o.mean_r, 4),
            }
        )
    errs = [
        abs(r["p_stop_given_resolved"] - 10.0 / 11.0)
        for r in rows
        if r["p_stop_given_resolved"] is not None
    ]
    worst = max(errs) if errs else 1.0
    return {
        "theory_p_stop": round(10.0 / 11.0, 4),
        "rows": rows,
        "worst_absolute_error": round(worst, 4),
        "passes": worst < 0.02,
    }


def population(
    problems: list[tuple[float, float]],
    *,
    cfg: Config,
    paths_each: int = 300,
    seed: int = 20260929,
) -> dict[str, float]:
    """Average over every session's own (stop/sigma, drift/sigma) pair."""
    rng = random.Random(seed)
    total_r = p_stop = p_target = p_close = 0.0
    used = 0
    for index, problem in enumerate(problems):
        ratio, drift = problem[0], problem[1]
        flip = bool(problem[2]) if len(problem) > 2 else False
        if ratio <= 0 or not math.isfinite(ratio) or not math.isfinite(drift):
            continue
        o = walk(
            ratio, drift, paths=paths_each, cfg=cfg, rng=rng, index=index, flip=flip
        )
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
        "stop_bucket": -p_stop / used,
        "target_bucket": TARGET_MULTIPLE * p_target / used,
        "close_bucket": (total_r + p_stop - TARGET_MULTIPLE * p_target) / used,
    }
