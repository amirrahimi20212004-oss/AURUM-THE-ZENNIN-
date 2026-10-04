"""P820 Phase 4 — the brief's twelve microstructure variables, graded.

P819 established the hard boundary: the vendor serves candles and no
quotes, so anything defined over signed trades or the order book is
undefined rather than merely difficult. The brief asks for twelve
variables and the honest response is to say which of them this data
can carry before measuring any of them.

    MEASURABLE   a definition over prices, volumes and time alone
    PROXY        a related quantity under a different name, stated
    UNAVAILABLE  defined over the book or signed trades; not estimated

Seven are measurable at one second, two have proxies that are named
for what they actually compute, and three are not available at any
resolution this feed provides. The three are not approximated and
then reported under the names the brief used.
"""

from __future__ import annotations

GRADE = {
    "sweep_size": "MEASURABLE",
    "sweep_velocity": "MEASURABLE",
    "sweep_depth": "MEASURABLE",
    "failed_auction": "MEASURABLE",
    "unfinished_auction": "MEASURABLE",
    "liquidity_vacuum": "MEASURABLE",
    "trapped_traders": "MEASURABLE",
    "volume_imbalance": "PROXY",
    "absorption": "PROXY",
    "delta_imbalance": "UNAVAILABLE",
    "bid_ask_pressure": "UNAVAILABLE",
    "iceberg_activity": "UNAVAILABLE",
}

WHY_UNAVAILABLE = {
    "delta_imbalance": ("buy volume minus sell volume requires each "
                        "print classified against a quote; no quote "
                        "endpoint is served, so every print is unsigned"),
    "bid_ask_pressure": ("defined over resting size on each side of the "
                         "book; no book or depth endpoint is served"),
    "iceberg_activity": ("inferred from repeated refills at a price "
                         "level in the order book; needs order-level "
                         "data, not trade aggregates"),
}

NAMES = tuple(k for k, v in GRADE.items() if v != "UNAVAILABLE")


def features(secs, cols, start: int, end_or: int, end_rth: int,
             or_hi: float, or_lo: float) -> dict:
    """The nine carryable variables for one session, from one-second bars.

    `start`..`end_or` is the opening range; `end_or`..`end_rth` is the
    rest of the session. Everything returned is measured inside the
    opening range, so all of it is causal for a trade that follows.
    """
    o, h, low, c, v = cols["o"], cols["h"], cols["l"], cols["c"], cols["v"]
    w = or_hi - or_lo
    n = end_or - start
    if w <= 0 or n < 60:
        return {}
    tot_v = sum(v[i] for i in range(start, end_or))
    mu_v = tot_v / n if n else 0.0
    out: dict = {}

    # --- sweeps. A sweep is a second that extends the running extreme.
    #
    # Size, depth and velocity are three different questions and the
    # first version of this module answered one of them three times:
    # with one bar per second, "distance per second" and "distance" are
    # the same number, so velocity and depth came out identical to four
    # decimals. They are separated here by what each is actually about.
    #
    #   size     -- the typical extension, so the median
    #   depth    -- the largest single extension, which is the one a
    #               resting stop gets run through by
    #   velocity -- extension per second of QUIET that preceded it. A
    #               move of a given size after thirty still seconds is
    #               a different event from the same move during
    #               continuous trading, and that gap is the only time
    #               dimension a one-second bar leaves available.
    run_hi, run_lo = h[start], low[start]
    sizes, depths, vels = [], [], []
    last_sweep = start
    for i in range(start + 1, end_or):
        ext = 0.0
        if h[i] > run_hi:
            ext = max(ext, h[i] - run_hi)
            run_hi = h[i]
        if low[i] < run_lo:
            ext = max(ext, run_lo - low[i])
            run_lo = low[i]
        if ext > 0.0:
            sizes.append(ext / w)
            depths.append(ext / w)
            quiet = max(1, i - last_sweep)
            vels.append((ext / w) / quiet)
            last_sweep = i
    if sizes:
        sizes.sort()
        out["sweep_size"] = sizes[len(sizes) // 2]
        out["sweep_depth"] = max(depths)
        out["sweep_velocity"] = max(vels)
    out["sweep_count"] = len(sizes) / n

    # --- failed auction: price leaves the range and comes back inside.
    fails = 0
    outside = 0
    for i in range(start, end_or):
        above = h[i] > or_hi - 1e-12
        below = low[i] < or_lo + 1e-12
        if above or below:
            outside += 1
        if outside and or_lo < c[i] < or_hi:
            fails += 1
            outside = 0
    out["failed_auction"] = fails / n

    # --- unfinished auction: the range extreme is set in its final
    # tenth and is not rejected, so the auction was still running when
    # the clock stopped.
    tail = max(1, n // 10)
    late_hi = max(h[i] for i in range(end_or - tail, end_or))
    late_lo = min(low[i] for i in range(end_or - tail, end_or))
    out["unfinished_auction"] = float(
        (late_hi >= or_hi - 1e-12 and c[end_or - 1] > or_hi - 0.25 * w)
        or (late_lo <= or_lo + 1e-12 and c[end_or - 1] < or_lo + 0.25 * w))

    # --- liquidity vacuum: the share of the range covered by seconds
    # whose move was large and whose volume was small.
    vac = 0.0
    for i in range(start, end_or):
        move = h[i] - low[i]
        if move > 0.02 * w and v[i] < 0.5 * mu_v:
            vac += move
    out["liquidity_vacuum"] = vac / w

    # --- trapped traders: price breaks one edge and then closes beyond
    # the OPPOSITE edge inside the range window. Anyone who took the
    # first break is offside by the width of the range.
    broke_up = broke_dn = False
    trapped = 0
    for i in range(start, end_or):
        if h[i] >= or_hi - 1e-12:
            if broke_dn:
                trapped += 1
                broke_dn = False
            broke_up = True
        if low[i] <= or_lo + 1e-12:
            if broke_up:
                trapped += 1
                broke_up = False
            broke_dn = True
    out["trapped_traders"] = trapped

    # --- the two proxies, named for what they compute.
    signed = 0.0
    for i in range(start + 1, end_or):
        d = c[i] - c[i - 1]
        if d > 0:
            signed += v[i]
        elif d < 0:
            signed -= v[i]
    out["volume_imbalance"] = signed / tot_v if tot_v else None

    absorbed = 0.0
    for i in range(start, end_or):
        rng = h[i] - low[i]
        if v[i] > 3.0 * mu_v and rng < 0.1 * w:
            absorbed += v[i]
    out["absorption"] = absorbed / tot_v if tot_v else None
    _ = (o, end_rth)
    return out
