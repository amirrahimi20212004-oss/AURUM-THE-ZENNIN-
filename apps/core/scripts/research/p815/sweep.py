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


def _state(pool: float, or_open: float, or_high: float, or_low: float,
           or_close: float, tol: float) -> str:
    """Five-way pool state from the opening range alone.

    The pool has to be *inside* the opening range to have been
    interacted with at all. An opening range that sits entirely below
    yesterday's high has not held anything, swept anything or done
    anything to it - it is untouched, and an earlier version of this
    function that called it "held below" put ninety-nine per cent of
    every pool into the held buckets and left the sweep buckets with
    under one per cent, which is what prompted the check.

    Once the pool is inside the range, the side price approached from
    decides what the interaction was. The session open is the
    reference: a range that opened below the pool and reached above it
    has taken the liquidity sitting there, and whether that liquidity
    was accepted or rejected is what the opening close says.

    `tol` is one basis point of the level - below any real quote
    increment at these prices, above the floating-point noise of an
    aggregated bar.
    """
    if pool > or_high + tol or pool < or_low - tol:
        return "untouched"
    from_below = or_open < pool - tol
    from_above = or_open > pool + tol
    if not from_below and not from_above:
        # the session opened on the pool; the larger excursion decides
        from_below = (or_high - pool) >= (pool - or_low)
    if from_below:
        return "held_above" if or_close > pool + tol else "swept_up"
    return "held_below" if or_close < pool - tol else "swept_down"


def daily(sessions) -> list[tuple[str, float, float, float, tuple[int, int]]]:
    """One (day, high, low, close, iso-week) row per session, computed once.

    Recomputing a twenty-session high from raw bars costs 1,560 `max`
    comparisons and was three quarters of the feature layer's runtime.
    The extremes are session-level facts, so they are reduced once here
    and sliced afterwards.
    """
    from datetime import date
    out = []
    for s in sessions:
        d = date(int(s.day[:4]), int(s.day[5:7]), int(s.day[8:10]))
        y_, w_, _ = d.isocalendar()
        out.append((s.day,
                    max(b.high for b in s.bars),
                    min(b.low for b in s.bars),
                    s.bars[-1].close,
                    (y_, w_)))
    return out


def levels(rows) -> dict[str, float] | None:
    """The pools, from completed prior sessions only.

    `rows` is `daily(...)` truncated at yesterday. Nothing from today is
    read, so every level here is known before the opening bell.
    """
    if len(rows) < 21:
        return None
    _day, yhi, ylo, yclose, this_week = rows[-1]
    out = {
        "prev_high": yhi,
        "prev_low": ylo,
        "prev_close": yclose,
        "d5_high": max(r[1] for r in rows[-5:]),
        "d5_low": min(r[2] for r in rows[-5:]),
        "d20_high": max(r[1] for r in rows[-20:]),
        "d20_low": min(r[2] for r in rows[-20:]),
    }
    # the completed week, so "this week so far" is excluded
    prior = [r for r in rows[-15:] if r[4] != this_week]
    if prior:
        last_week = prior[-1][4]
        wk = [r for r in prior if r[4] == last_week]
        if wk:
            out["week_high"] = max(r[1] for r in wk)
            out["week_low"] = min(r[2] for r in wk)
    return out


def features(bars, pools: dict[str, float] | None) -> dict:
    """Pool states plus four summaries, all from the opening range."""
    or_open = bars[0].open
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
        out["pools_touched"] = None
        out["nearest_pool_distance_pct"] = None
        return out

    up = dn = held = 0
    for p in POOLS:
        lvl = pools.get(p)
        if lvl is None:
            out[f"sweep_{p}"] = ""
            continue
        st = _state(lvl, or_open, or_high, or_low, or_close, abs(lvl) * 1e-4)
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
    out["pools_touched"] = up + dn + held
    out["swept_any"] = 1 if (up + dn) else 0
    mid = 0.5 * (or_high + or_low)
    gaps = [abs(lvl - mid) / mid for lvl in pools.values() if lvl]
    out["nearest_pool_distance_pct"] = round(100.0 * min(gaps), 4) if gaps else None
    return out


CATEGORICAL = tuple(f"sweep_{p}" for p in POOLS)
NUMERIC = ("swept_any", "swept_up_count", "swept_down_count",
           "held_beyond_count", "pools_touched", "nearest_pool_distance_pct")
