"""P820 Phase 1 — the six aspects of an outcome, defined separately.

P819 measured three things about a session and found that the auction
knows two of them. The brief asks for six, and the point of separating
them is that they are NOT the same quantity wearing different clothes:

* **direction** is the sign of what happens next;
* **magnitude** is how far, unsigned;
* **excursion** is how far in the best direction before the close,
  which is the most any exit rule could have taken;
* **volatility expansion** is whether the session gets noisier after
  the range closes, which is a statement about the path rather than
  its endpoints;
* **liquidity consumption** is how many resting reference levels the
  rest of the session runs through;
* **range extension** is how much wider the day gets than its opening
  range.

A structure that cannot use direction may still be able to use the
other five, and they do not have to move together. Range extension can
be large while excursion is small (price widens the day in both
directions and ends in the middle); volatility can expand while the
range does not (churn inside an established band).

Everything is measured from the close of the opening range forward and
normalised by the range width, so nothing here is causal information —
these are outcomes, and the whole of Phase 1 is about how much of each
is knowable in advance.
"""

from __future__ import annotations

from math import log, sqrt

POOLS = ("prev_high", "prev_low", "prev_close", "week_high", "week_low",
         "month_high", "month_low", "on_high", "on_low")

NAMES = ("t_dir", "t_abs", "t_mfe", "t_vol_exp", "t_liq_post",
         "t_range_ext")

LABELS = {
    "t_dir": "direction", "t_abs": "magnitude", "t_mfe": "excursion",
    "t_vol_exp": "volatility expansion",
    "t_liq_post": "liquidity consumption",
    "t_range_ext": "range extension",
}


def _rv(c, lo: int, hi: int) -> float | None:
    """Realised volatility of close-to-close log returns over [lo, hi)."""
    r = []
    for i in range(lo + 1, hi):
        a, b = c[i - 1], c[i]
        if a > 0 and b > 0:
            r.append(log(b / a))
    if len(r) < 3:
        return None
    m = sum(r) / len(r)
    return sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1))


def outcomes(s, nb: int, hist: dict) -> dict:
    """The six aspects for one session, or None where undefined."""
    n = len(s.c)
    if n <= nb:
        return {}
    or_hi = max(s.h[i] for i in range(nb))
    or_lo = min(s.l[i] for i in range(nb))
    w = or_hi - or_lo
    if w <= 0:
        return {}
    anchor = s.c[nb - 1]                       # the last observed price
    post_hi = max(s.h[i] for i in range(nb, n))
    post_lo = min(s.l[i] for i in range(nb, n))
    end = s.c[-1]

    out = {
        "t_dir": (end - anchor) / w,
        "t_abs": abs(end - anchor) / w,
        "t_mfe": max(post_hi - anchor, anchor - post_lo) / w,
        # The day's full range against its opening range. Zero means the
        # rest of the session stayed entirely inside the first thirty
        # minutes; one means it doubled the day's width.
        "t_range_ext": (max(or_hi, post_hi) - min(or_lo, post_lo)) / w - 1.0,
    }

    # Volatility expansion: the post-range bar-return volatility against
    # the range's own. A ratio, so it is unit-free and comparable
    # across instruments without further normalisation.
    a, b = _rv(s.c, 0, nb), _rv(s.c, nb - 1, n)
    out["t_vol_exp"] = (b / a) if (a and b and a > 0) else None

    # Liquidity consumption AFTER the range closes, counting only levels
    # the range had not already taken. A level the opening range swept
    # is not available to be consumed again, and counting it would make
    # this target a restatement of the causal feature that measures the
    # same sweep.
    levels = {
        "prev_high": hist.get("prev_high"), "prev_low": hist.get("prev_low"),
        "prev_close": s.prev_close,
        "week_high": hist.get("week_high"), "week_low": hist.get("week_low"),
        "month_high": hist.get("month_high"),
        "month_low": hist.get("month_low"),
        "on_high": max(s.on_h) if len(s.on_h) else None,
        "on_low": min(s.on_l) if len(s.on_l) else None,
    }
    fresh = consumed = 0
    for lvl in levels.values():
        if lvl is None or lvl <= 0:
            continue
        if or_lo <= lvl <= or_hi:          # already taken by the range
            continue
        fresh += 1
        if post_lo <= lvl <= post_hi:
            consumed += 1
    out["t_liq_post"] = (consumed / fresh) if fresh else None
    out["_fresh_pools"] = fresh
    return out
