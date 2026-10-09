"""P809 exact reconciliation — the residual, measured rather than inferred.

Every trade ends at the stop, at the target, or at the close, so both the
measured and the simulated expectancy split into three buckets that sum
to the total by construction. Subtracting one from the other says not
just how large the residual is but which bucket holds it, and that is the
whole difference between "47.8% unexplained" and an answer.
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import simulator as sm
from state import BARS, Population, mean, stdev


def measured_buckets(rows, side: str) -> dict[str, float]:
    """The three exit buckets, as contributions to the mean R."""
    n = len(rows)
    stop = target = close = 0.0
    for r in rows:
        t = getattr(r, side)
        if t.exit_reason == "stop":
            stop += t.gross_r
        elif t.exit_reason == "target":
            target += t.gross_r
        else:
            close += t.gross_r
    total = mean(getattr(r, side).gross_r for r in rows)
    return {
        "stop": stop / n,
        "target": target / n,
        "close": close / n,
        "total": total,
        "identity": total - (stop + target + close) / n,
        "p_stop": sum(1 for r in rows if getattr(r, side).exit_reason == "stop") / n,
        "p_target": sum(1 for r in rows if getattr(r, side).exit_reason == "target") / n,
        "p_close": sum(1 for r in rows if getattr(r, side).exit_reason == "close") / n,
    }


def problems(pop: Population, side: str, *, drift: float | None = None):
    """Each session's (stop/sigma, drift-per-bar/sigma) for one side."""
    d = pop.drift_to_close if drift is None else drift
    out = []
    for r in pop.rows:
        if r.sigma <= 0:
            continue
        per_bar = (d / BARS) / r.sigma
        ratio = (getattr(r, side).risk_per_share / r.entry) / r.sigma
        follows = r.wide_follows_signal if side == "wide" else not r.wide_follows_signal
        out.append((ratio, per_bar if follows else -per_bar, not follows))
    return out


def simulate(pop: Population, cfg: sm.Config, *, drift=None, paths_each=300, seed=20260929):
    """Both sides under one configuration, with the bucket split."""
    w = sm.population(
        problems(pop, "wide", drift=drift), cfg=cfg, paths_each=paths_each, seed=seed + 11
    )
    nn = sm.population(
        problems(pop, "narrow", drift=drift), cfg=cfg, paths_each=paths_each, seed=seed + 12
    )
    return {
        "wide": w,
        "narrow": nn,
        "gap": w["mean_r"] - nn["mean_r"],
        "gap_stop": w["stop_bucket"] - nn["stop_bucket"],
        "gap_target": w["target_bucket"] - nn["target_bucket"],
        "gap_close": w["close_bucket"] - nn["close_bucket"],
    }


def volatility_profile(pop: Population) -> tuple[float, ...]:
    """Measured per-bar volatility shape, normalised to mean square one.

    Pure shape: the session's total variance is held fixed, so this
    changes when the variance arrives and nothing else. Nothing is fitted
    to any outcome.
    """
    sums = [0.0] * BARS
    counts = [0] * BARS
    for r in pop.rows:
        if r.sigma <= 0:
            continue
        prev = 0.0
        for k, level in enumerate(r.path[:BARS]):
            step = (level - prev) / r.sigma
            sums[k] += step * step
            counts[k] += 1
            prev = level
    var = [s / c if c else 1.0 for s, c in zip(sums, counts, strict=False)]
    scale = math.sqrt(sum(var) / len(var))
    return tuple(math.sqrt(v) / scale for v in var)


def increment_pool(pop: Population, *, cap: int = 200_000) -> tuple[float, ...]:
    """Standardised real five-minute increments, oriented and demeaned."""
    out: list[float] = []
    for r in pop.rows:
        if r.sigma <= 0:
            continue
        prev = 0.0
        for level in r.path[:BARS]:
            out.append((level - prev) / r.sigma)
            prev = level
    m = mean(out)
    s = stdev(out)
    z = [(x - m) / s for x in out]
    if len(z) > cap:
        rng = random.Random(20260929)
        z = rng.sample(z, cap)
    return tuple(z)


def donors(pop: Population, session_by_day, *, cap: int = 4000) -> tuple[sm.Donor, ...]:
    """Real oriented paths with their real intrabar extremes, standardised."""
    out: list[sm.Donor] = []
    for r in pop.rows:
        if r.sigma <= 0:
            continue
        session = session_by_day[r.day]
        rest = session.bars[1:][:BARS]
        if len(rest) < BARS:
            continue
        e, sig, d = r.entry, r.sigma, r.signal
        close, high, low = [], [], []
        for b in rest:
            c = d * (b.close - e) / e / sig
            hi = d * ((b.high if d == 1 else b.low) - e) / e / sig
            lo = d * ((b.low if d == 1 else b.high) - e) / e / sig
            close.append(c)
            high.append(hi)
            low.append(lo)
        out.append(
            sm.Donor(
                close=tuple(close), high=tuple(high), low=tuple(low), net=close[-1]
            )
        )
    if len(out) > cap:
        rng = random.Random(20260929)
        out = rng.sample(out, cap)
    return tuple(out)


def drift_shape(pop: Population) -> tuple[float, ...]:
    """How the measured drift actually arrives, bar by bar.

    P808 handed the simulator one number and spread it evenly over the
    session. The measured ramp is steeply front-loaded, and the shape is
    read straight off the tape here: each entry is that bar's share of
    the total, so the shares sum to one and the total is untouched.
    """
    steps = [0.0] * BARS
    for r in pop.rows:
        prev = 0.0
        for k, level in enumerate(r.path[:BARS]):
            steps[k] += level - prev
            prev = level
    total = sum(steps)
    if total == 0:
        return ()
    return tuple(x / total for x in steps)


def range_buckets(pop: Population, k: int = 5):
    """Sessions split by opening-range width, for state-dependent drift."""
    widths = sorted(
        (abs(r.wide.risk_per_share + r.narrow.risk_per_share) / r.entry, r.day)
        for r in pop.rows
    )
    edges = [widths[int(i * len(widths) / k)][0] for i in range(1, k)]
    out: dict[str, list] = {f"q{i + 1}": [] for i in range(k)}
    for r in pop.rows:
        w = abs(r.wide.risk_per_share + r.narrow.risk_per_share) / r.entry
        b = sum(1 for e in edges if w >= e)
        out[f"q{b + 1}"].append(r)
    return out, edges


def problems_per_session(pop: Population, side: str, drift_by_day: dict[str, float]):
    """Like `problems`, but each session carries its own measured drift."""
    out = []
    for r in pop.rows:
        if r.sigma <= 0:
            continue
        d = drift_by_day.get(r.day, pop.drift_to_close)
        per_bar = (d / BARS) / r.sigma
        ratio = (getattr(r, side).risk_per_share / r.entry) / r.sigma
        follows = r.wide_follows_signal if side == "wide" else not r.wide_follows_signal
        out.append((ratio, per_bar if follows else -per_bar))
    return out


def simulate_problems(pw, pn, cfg, *, paths_each=300, seed=20260929):
    """Both sides from pre-built problem lists."""
    import simulator as sm

    w = sm.population(pw, cfg=cfg, paths_each=paths_each, seed=seed + 11)
    nn = sm.population(pn, cfg=cfg, paths_each=paths_each, seed=seed + 12)
    return {
        "wide": w,
        "narrow": nn,
        "gap": w["mean_r"] - nn["mean_r"],
        "gap_stop": w["stop_bucket"] - nn["stop_bucket"],
        "gap_target": w["target_bucket"] - nn["target_bucket"],
        "gap_close": w["close_bucket"] - nn["close_bucket"],
    }
