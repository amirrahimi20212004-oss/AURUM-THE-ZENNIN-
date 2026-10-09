"""P831 — the edge recomputed under friction that was actually measured.

Every number in this module is built from two inputs and nothing
else: a trade's GROSS outcome in R, rebuilt from the five-minute tape,
and its stop width in basis points of price, rebuilt from the same
tape. Friction then enters once, in basis points, and converts to R
through the burden identity.

The burden identity, from P820
------------------------------
One basis point of price costs `entry * 1e-4` in price units. A trade
risks `stop_width` in price units and calls that 1 R. So

    R lost per basis point = entry * 1e-4 / stop_width = 1 / stop_bp

which means a narrow stop is expensive twice over: it is hit more
often AND every basis point of friction costs more of it. The stop
sets the risk and the cost together, and that is why the cost column
and the stop column of any sweep can never be read independently.

Why the gross outcome is rebuilt rather than taken from the panel
-----------------------------------------------------------------
P822's panel stores a cost already baked in, as `_spread_r`. Backing
the stop width out of it requires dividing by the spread that was
assumed when it was written, which would put the assumed spread on
both sides of every sensitivity test below. Recovering the width from
the tape instead keeps the cost model out of its own inputs.

What that recovery found
------------------------
The implied spread in P822's panel is 0.33120 bp for all twenty-eight
instruments, to five decimal places, including the four whose spreads
P820 measured directly. SI.F measures 1.1962 bp and is charged
0.3312. So the panel's friction is not "measured for six and assumed
for twenty-two". It is assumed for twenty-eight of twenty-eight, and
the six measurements were never carried into it.

Inference is per session, never per trade
-----------------------------------------
Sixteen instruments share one session and co-move; P830 measured the
design effect at 3.47, so a trade-level standard error is too small
by 1.86x. Every t below is computed on per-session means.
"""

from __future__ import annotations

from math import erf, sqrt

# P823's measured execution costs, in R at the stop width they were
# measured on, with the bootstrap intervals that qualify them.
ENTRY_SLIP_R = 0.00407          # [+0.00233, +0.00569], 1,150 trades
STOP_SLIP_R = 0.00122           # [-0.00656, +0.00948], 143 exits
REF_STOP_BP = 42.61             # the stop width those R figures mean
ENTRY_SLIP_BP = ENTRY_SLIP_R * REF_STOP_BP      # 0.1734 bp of price
STOP_SLIP_BP = STOP_SLIP_R * REF_STOP_BP        # 0.0520 bp of price

# P823's correction: Roll returns the FULL spread, so a round trip
# crosses it once. P822 charged it twice.
SPREAD_CROSSINGS = 1.0


def net_r(t, spread_bp: float, extra_bp: float = 0.0,
          entry_bp: float = ENTRY_SLIP_BP,
          stop_bp_slip: float = STOP_SLIP_BP) -> float:
    """One trade's outcome after friction, in R."""
    burden = 1.0 / t["stop_bp"]
    cost_bp = SPREAD_CROSSINGS * spread_bp + entry_bp + stop_bp_slip + extra_bp
    return t["gross"] - cost_bp * burden


def by_session(trades, spread, extra_bp: float = 0.0, **kw):
    """Per-session mean net R. `spread` is a dict or a float."""
    g: dict[str, list[float]] = {}
    for t in trades:
        sb = spread[t["sym"]] if isinstance(spread, dict) else spread
        if sb is None:
            continue
        g.setdefault(t["day"], []).append(net_r(t, sb, extra_bp, **kw))
    return [sum(v) / len(v) for _, v in sorted(g.items())]


def stat(xs):
    """mean, sd, t, n over whatever units are passed in."""
    n = len(xs)
    if n < 3:
        return {"mean": 0.0, "sd": 0.0, "t": 0.0, "n": n, "se": 0.0}
    m = sum(xs) / n
    sd = sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    se = sd / sqrt(n)
    return {"mean": m, "sd": sd, "se": se,
            "t": (m / se if se > 0 else 0.0), "n": n}


def pooled(trades, spread, extra_bp: float = 0.0, **kw):
    """The session-clustered estimate of the net edge."""
    return stat(by_session(trades, spread, extra_bp, **kw))


def breakeven_bp(trades) -> float | None:
    """Total round-trip friction, in bp of price, that zeroes the edge.

    Solves sum(gross) = C * sum(burden) for C, which is the only
    friction figure in this milestone that depends on no cost
    assumption whatsoever.
    """
    g = sum(t["gross"] for t in trades)
    b = sum(1.0 / t["stop_bp"] for t in trades)
    return (g / b) if b > 0 else None


def breakeven_session_bp(trades) -> float | None:
    """The same thing, weighted the way the inference is weighted.

    `breakeven_bp` sums over trades, which lets a heavily-traded
    session count more than a quiet one. Every t in this milestone is
    computed on per-session means, so the figure that belongs beside
    those t's is the one weighted the same way: the session-mean gross
    divided by the session-mean burden. The two differ by about 11%
    on this panel and both are reported, because quoting whichever is
    larger would be a choice rather than a measurement.
    """
    g, b = {}, {}
    for t in trades:
        g.setdefault(t["day"], []).append(t["gross"])
        b.setdefault(t["day"], []).append(1.0 / t["stop_bp"])
    gs = [sum(v) / len(v) for _, v in sorted(g.items())]
    bs = [sum(v) / len(v) for _, v in sorted(b.items())]
    if not bs:
        return None
    mb = sum(bs) / len(bs)
    return (sum(gs) / len(gs)) / mb if mb > 0 else None


def phi(z: float) -> float:
    return 0.5 * (1.0 + erf(z / sqrt(2.0)))


def two_sided_p(t: float) -> float:
    return 2.0 * (1.0 - phi(abs(t)))


def group(trades, key):
    out: dict = {}
    for t in trades:
        out.setdefault(key(t), []).append(t)
    return out
