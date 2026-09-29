"""P815 sweeps — did the opening auction take liquidity, and then hold it?

Phase 4's hypothesis is that "liquidity interaction matters more than OR
parameters". Testing it needs two things the brief runs together and
which behave very differently.

**A sweep is not a breach.** Price trading through yesterday's high and
staying above it is a breakout: the pool is gone and the market has
accepted the new level. Price trading through yesterday's high and
coming back inside is a sweep: the resting orders were taken and
rejected. Those are close to opposite signals and collapsing them into
"was the level touched" throws away the whole content of the idea. Each
pool therefore gets a five-way state - untouched, swept up, swept down,
held above, held below - measured over the 09:30-10:00 window only, so
it has closed before the earliest possible entry.

**Which pools are reachable.** The pools that live in the instrument's
own regular-hours history are available for all fifteen instruments
over the full nineteen years: yesterday's high, low and close, the
completed week's high and low, and the five- and twenty-session
extremes. The pools the brief also names - overnight, Asia, London -
need a tape that trades when the ETF does not. The vendor serves no
extended hours for these ETFs at any resolution (checked: a full-day
request returns exactly the 78 regular bars), and the twenty-four-hour
instruments that could stand in for them, ES.F and NQ.F, begin around
2016. Those pools are therefore measured in a separate, shorter study
with its own declared splits rather than silently shortening the main
one, and the distinction is carried in the feature names.
"""

from __future__ import annotations

OR_BARS = 6

POOLS = ("prev_high", "prev_low", "prev_close", "week_high", "week_low",
         "d5_high", "d5_low", "d20_high", "d20_low")
STATES = ("untouched", "swept_up", "swept_down", "held_above", "held_below")


def _state(pool: float, or_high: float, or_low: float, or_close: float,
           tol: float) -> str:
    """Five-way pool state from the opening range alone.

    `tol` is a hair of price so that an exact equality counts as a
    touch; it is one basis point of the level, which is smaller than
    any real quote increment at these prices and larger than the
    floating-point noise in an aggregated bar.
    """
    above = or_high >= pool - tol
    below = or_low <= pool + tol
    if not above and not below:
        return "untouched"
    if above and not below:
        return "held_above" if or_close > pool + tol else "swept_up"
    if below and not above:
        return "held_below" if or_close < pool - tol else "swept_down"
    # both sides traded: the close decides whether anything was accepted
    if or_close > pool + tol:
        return "held_above"
    if or_close < pool - tol:
        return "held_below"
    return "swept_up" if (or_high - pool) > (pool - or_low) else "swept_down"


def levels(history) -> dict[str, float] | None:
    """The pools, from completed prior sessions only.

    `history` is the instrument's sessions in order, ending with
    yesterday. Nothing from today is read, so every level here is known
    before the opening bell.
    """
    if len(history) < 21:
        return None
    y = history[-1]
    yhi = max(b.high for b in y.bars)
    ylo = min(b.low for b in y.bars)

    # the completed week: walk back to the most recent Monday boundary and
    # take the five sessions before it, so "this week so far" is excluded
    def iso_week(day: str) -> tuple[int, int]:
        from datetime import date
        d = date(int(day[:4]), int(day[5:7]), int(day[8:10]))
        y_, w_, _ = d.isocalendar()
        return (y_, w_)

    this_week = iso_week(history[-1].day)
    prior = [s for s in history if iso_week(s.day) != this_week]
    if prior:
        last_week = iso_week(prior[-1].day)
        wk = [s for s in prior if iso_week(s.day) == last_week]
    else:
        wk = []
    out = {
        "prev_high": yhi,
        "prev_low": ylo,
        "prev_close": y.bars[-1].close,
        "d5_high": max(b.high for s in history[-5:] for b in s.bars),
        "d5_low": min(b.low for s in history[-5:] for b in s.bars),
        "d20_high": max(b.high for s in history[-20:] for b in s.bars),
        "d20_low": min(b.low for s in history[-20:] for b in s.bars),
    }
    if wk:
        out["week_high"] = max(b.high for s in wk for b in s.bars)
        out["week_low"] = min(b.low for s in wk for b in s.bars)
    return out


def features(bars, pools: dict[str, float] | None) -> dict:
    """Pool states plus two summaries, all from the opening range."""
    or_high = max(b.high for b in bars[:OR_BARS])
    or_low = min(b.low for b in bars[:OR_BARS])
    or_close = bars[OR_BARS - 1].close
    out: dict = {}
    if not pools:
        for p in POOLS:
            out[f"sweep_{p}"] = ""
        out["swept_any"] = None
        out["swept_up_count"] = None
        out["swept_down_count"] = None
        out["held_beyond_count"] = None
        out["nearest_pool_distance_pct"] = None
        return out

    up = dn = held = 0
    for p in POOLS:
        lvl = pools.get(p)
        if lvl is None:
            out[f"sweep_{p}"] = ""
            continue
        st = _state(lvl, or_high, or_low, or_close, abs(lvl) * 1e-4)
        out[f"sweep_{p}"] = st
        if st == "swept_up":
            up += 1
        elif st == "swept_down":
            dn += 1
        elif st in ("held_above", "held_below"):
            held += 1
    out["swept_up_count"] = up
    out["swept_down_count"] = dn
    out["held_beyond_count"] = held
    out["swept_any"] = 1 if (up + dn) else 0
    mid = 0.5 * (or_high + or_low)
    gaps = [abs(lvl - mid) / mid for lvl in pools.values() if lvl]
    out["nearest_pool_distance_pct"] = round(100.0 * min(gaps), 4) if gaps else None
    return out


CATEGORICAL = tuple(f"sweep_{p}" for p in POOLS)
NUMERIC = ("swept_any", "swept_up_count", "swept_down_count",
           "held_beyond_count", "nearest_pool_distance_pct")
