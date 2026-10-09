"""P818 Phase 6 — is the opening range a liquidity event?

Eight reference levels, each one a place where resting orders collect:
yesterday's high and low, the week's, the month's, and the overnight
session's. For each, what the opening range did to it.

**The taxonomy is the brief's, and it needed pinning down.** "Swept"
and "swept and failed" both describe a probe that did not hold, so the
five states here are defined mechanically and the definitions given in
full rather than left to the names:

* `untouched`   the range never reached the level
* `touched`     reached it within a tick, never traded through
* `swept`       traded through, and the range closed back on the near
                side — a probe that was rejected
* `swept_held`  traded through and the range closed beyond — the level
                was lost, which is acceptance rather than a sweep
* `swept_twice` traded through, came back across, and went through
                again inside the range — two-sided churn at the level

P815 used a different four-way taxonomy keyed on which side price
approached from, and that version found the no-sweep effect that has
replicated three times. Both are computed, because changing a
definition and then re-testing a finding against the new one is how a
replication gets quietly lost.
"""

from __future__ import annotations

TOL_BPS = 1e-4          # one basis point of the level


def _five_way(level: float, o: float, hi: float, lo: float, c: float,
              highs, lows, nb: int) -> str:
    tol = abs(level) * TOL_BPS
    if level > hi + tol or level < lo - tol:
        return "untouched"
    through_up = hi > level + tol
    through_dn = lo < level - tol
    if not (through_up and through_dn):
        # Only one side traded through, or neither did.
        if not through_up and not through_dn:
            return "touched"
        beyond = (c > level + tol) if through_up else (c < level - tol)
        if not beyond:
            return "swept"
        # A level lost in one direction: did price cross back inside at
        # any point before the range ended?
        crossings = 0
        side = 1 if o > level else -1
        for i in range(nb):
            s_hi = 1 if highs[i] > level + tol else 0
            s_lo = -1 if lows[i] < level - tol else 0
            if s_hi and side < 0:
                crossings += 1
                side = 1
            elif s_lo and side > 0:
                crossings += 1
                side = -1
        return "swept_twice" if crossings >= 2 else "swept_held"
    return "swept_twice"


def _p815_way(level: float, o: float, hi: float, lo: float, c: float) -> str:
    """P815's approach-direction taxonomy, reproduced exactly."""
    tol = abs(level) * TOL_BPS
    if level > hi + tol or level < lo - tol:
        return "untouched"
    from_below = o < level - tol
    from_above = o > level + tol
    if not from_below and not from_above:
        from_below = (hi - level) >= (level - lo)
    if from_below:
        return "held_above" if c > level + tol else "swept_up"
    return "held_below" if c < level - tol else "swept_down"


POOLS = ("prev_high", "prev_low", "prev_close", "week_high", "week_low",
         "month_high", "month_low", "on_high", "on_low")


def features(s, nb: int, hist: dict) -> dict:
    """Both taxonomies against all nine levels, plus distance to each.

    Distance matters independently of state: a level fifteen basis
    points above the open and one four basis points above are the same
    "untouched" and are not the same setup.
    """
    o = s.o[0]
    hi = max(s.h[i] for i in range(nb))
    lo = min(s.l[i] for i in range(nb))
    c = s.c[nb - 1]
    highs, lows = s.h, s.l
    levels = {
        "prev_high": hist.get("prev_high"),
        "prev_low": hist.get("prev_low"),
        "prev_close": s.prev_close,
        "week_high": hist.get("week_high"),
        "week_low": hist.get("week_low"),
        "month_high": hist.get("month_high"),
        "month_low": hist.get("month_low"),
        "on_high": max(s.on_h) if len(s.on_h) else None,
        "on_low": min(s.on_l) if len(s.on_l) else None,
    }
    out: dict[str, object] = {}
    n_swept = n_untouched = 0
    for name, lvl in levels.items():
        if lvl is None or lvl <= 0 or o <= 0:
            out[f"liq_{name}"] = None
            out[f"liq5_{name}"] = None
            out[f"liqd_{name}"] = None
            continue
        st5 = _five_way(lvl, o, hi, lo, c, highs, lows, nb)
        out[f"liq5_{name}"] = st5
        out[f"liq_{name}"] = _p815_way(lvl, o, hi, lo, c)
        out[f"liqd_{name}"] = (lvl - o) / o
        if st5 == "untouched":
            n_untouched += 1
        elif st5 in ("swept", "swept_twice", "swept_held"):
            n_swept += 1
    out["liq_n_swept"] = n_swept
    out["liq_n_untouched"] = n_untouched
    # How much liquidity the opening range consumed overall. A range
    # that took out four pools is a different object from one that took
    # none, whatever the individual states say.
    out["liq_consumption"] = n_swept / len(POOLS)
    return out


NAMES = tuple([f"liq5_{p}" for p in POOLS] + [f"liq_{p}" for p in POOLS]
              + [f"liqd_{p}" for p in POOLS]
              + ["liq_n_swept", "liq_n_untouched", "liq_consumption"])
