"""P822 Q9, Q10, Q11 — stop, target and sizing, measured rather than argued.

**The analytical point that shapes this module.** For a symmetric
target-against-stop at k risk units, expected net R per trade is
approximately

    (2p - 1) - c / k

where p is the win rate and c the round-trip cost in price terms. The
cost term shrinks as the stop widens because R is denominated in the
stop. So widening the stop can only move a negative number toward
zero; it cannot manufacture p > 1/2.

What *can* change p is the third outcome. A trade that reaches neither
barrier before the cutoff exits flat at whatever price is there, and
that outcome is not a coin flip -- it is the session's drift over the
holding period, in the direction of the break. The wider the stop, the
more trades land in that bucket. So the sweep is not pointless: it is
a test of whether the flat-at-close bucket carries anything, and the
three outcome classes are counted separately so the answer is visible
rather than buried in an average.

Targets include open-ended and trailing variants because a fixed R
multiple assumes the payoff should be symmetric and P821 measured
P(3R|2R) > P(2R|1R) -- the tail gets easier once reached, which is an
argument against capping.
"""

from __future__ import annotations

STOPS = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0)
TARGETS = ("1R", "2R", "3R", "4R", "5R", "open", "trail1R", "trail05R")
BASIS = ("range", "atr")


def resolve(s, nb: int, last_bar: int, *, stop_px: float, target: str,
            or_hi: float, or_lo: float) -> dict:
    """One session, one geometry. Returns R and which barrier ended it.

    Conventions are P804's throughout: a bar touching both stop and
    target is a stop; a breakout is exposed from its own bar because
    the fill happens at the first touch; a trailing stop only ratchets
    on a bar after the one that set the new extreme.
    """
    n = len(s.c)
    last = min(last_bar, n - 1)
    if last <= nb or stop_px <= 0:
        return {"ran": False}

    bi = d = fill = None
    for i in range(nb, last + 1):
        up, dn = s.h[i] >= or_hi, s.l[i] <= or_lo
        if up and dn:
            continue
        if up:
            bi, d, fill = i, 1, max(or_hi, s.o[i])
            break
        if dn:
            bi, d, fill = i, -1, min(or_lo, s.o[i])
            break
    if bi is None:
        return {"ran": True, "traded": 0, "r": 0.0, "why": "no_break"}

    stop = fill - d * stop_px
    tgt = None
    if target.endswith("R") and not target.startswith("trail"):
        tgt = fill + d * float(target[:-1]) * stop_px
    trail_at = None
    if target.startswith("trail"):
        trail_at = float(target[5:-1]) if target[5:-1] else 1.0

    best = 0.0
    for j in range(bi, last + 1):
        hit_s = (s.l[j] <= stop) if d > 0 else (s.h[j] >= stop)
        if hit_s:
            return {"ran": True, "traded": 1, "r": -1.0, "why": "stop",
                    "bars": j - bi, "dir": d}
        if tgt is not None:
            hit_t = (s.h[j] >= tgt) if d > 0 else (s.l[j] <= tgt)
            if hit_t:
                return {"ran": True, "traded": 1,
                        "r": float(target[:-1]), "why": "target",
                        "bars": j - bi, "dir": d}
        if trail_at is not None:
            fav = ((s.h[j] - fill) if d > 0 else (fill - s.l[j])) / stop_px
            if fav > best:
                best = fav
                if best >= trail_at:
                    # Ratchet to `trail_at` behind the running extreme,
                    # effective from the NEXT bar: a bar cannot both set
                    # the extreme and be stopped by the stop it created.
                    newstop = fill + d * (best - trail_at) * stop_px
                    stop = max(stop, newstop) if d > 0 \
                        else min(stop, newstop)
    out_px = s.c[last]
    return {"ran": True, "traded": 1, "r": (out_px - fill) * d / stop_px,
            "why": "flat", "bars": last - bi, "dir": d}


def stop_price(s, nb: int, mult: float, basis: str, *,
               atr: float | None = None) -> float | None:
    """The stop distance in price, from either basis."""
    if basis == "range":
        hi = max(s.h[i] for i in range(nb))
        lo = min(s.l[i] for i in range(nb))
        w = hi - lo
        return mult * w if w > 0 else None
    if basis == "atr":
        return mult * atr if atr and atr > 0 else None
    return None


def cost_r(price: float, stop_px: float, spread_bp: float,
           gap_r_at_1x: float, stop_mult: float) -> float | None:
    """Round-trip cost in R for this geometry.

    Two parts and they scale differently, which is the whole reason
    the stop sweep matters:

      spread -- fixed in price, so in R it falls as 1 / stop width;
      gap    -- the distance a stop order travels past its level. It
                is measured in RANGE units, so in R it also falls with
                the stop multiple, but it does not vanish: a wider
                stop is hit less often and slips the same when it is.
    """
    if stop_px <= 0 or price <= 0:
        return None
    burden = price / stop_px / 1e4
    return 2.0 * spread_bp * burden + gap_r_at_1x / max(stop_mult, 1e-9)


def kelly(p: float, b: float = 1.0) -> float:
    """Kelly fraction for a win probability p at odds b to 1.

    Returned unclipped and possibly negative, because a negative Kelly
    is the correct answer to a losing bet and clipping it to zero
    hides the thing the sizing question is about.
    """
    q = 1.0 - p
    return (b * p - q) / b if b > 0 else 0.0


SIZERS = ("flat", "volatility", "probability", "kelly", "half_kelly",
          "quarter_kelly", "drawdown_aware")


def size_of(kind: str, *, p_win: float | None, exp_net: float | None,
            vol_ratio: float | None, drawdown: float | None,
            cap: float = 2.0) -> float:
    """A size multiple in [0, cap]. Never negative: the engine's way of
    saying "do not take this" is a size of zero, not a reversed bet.
    """
    if kind == "flat":
        return 1.0
    if kind == "volatility":
        v = vol_ratio or 1.0
        return min(cap, max(0.0, 1.0 / v)) if v > 0 else 0.0
    if kind == "probability":
        if p_win is None:
            return 0.0
        return min(cap, max(0.0, (p_win - 0.5) * 20.0))
    if kind in ("kelly", "half_kelly", "quarter_kelly"):
        if p_win is None:
            return 0.0
        f = kelly(p_win)
        scale = {"kelly": 1.0, "half_kelly": 0.5, "quarter_kelly": 0.25}[kind]
        return min(cap, max(0.0, f * scale * 10.0))
    if kind == "drawdown_aware":
        if exp_net is None:
            return 0.0
        base = 1.0 if exp_net > 0 else 0.0
        d = drawdown or 0.0
        return min(cap, max(0.0, base * (1.0 - min(d, 0.9))))
    return 1.0
