"""P818 engine — one opening-range rule with every knob exposed.

P804 reconstructed a single published rule. P815 froze it. This module
unfreezes it along the five axes the brief names — opening-range length,
entry cutoff, target, stop model and entry logic — and makes a cell of
that grid cost two bisections rather than a walk down the tape.

**Why that matters.** The grid is 9 x 5 x 7 x 5 x 6 = 9,450 cells and
the panel is about seventy thousand sessions. Re-walking the tape per
cell is six hundred million walks and does not finish. But every cell
that shares a session, an opening-range length and an entry logic shares
one entry, and from that entry the running maximum high and running
minimum low are monotone. The first bar that touches any price level is
then a binary search on one of those two arrays, and the whole grid
resolves off two arrays per entry. The result is exact — not sampled,
not approximated — and the cost falls by three orders of magnitude.

**The conventions are P804's, kept deliberately.** A resting stop order
at the range edge; a bar that opens through the level fills at the open;
the stop sits at the opposite edge; the stop wins a bar that touches
both; an ambiguous breakout is taken long. P815 showed the ambiguity
convention changes nothing. Keeping them means a P818 cell at
(30m, 2R, 11:00, OR stop, immediate) must reproduce P815 trade for
trade, and `verify()` checks that it does.

**One inherited convention is not kept, because it is wrong.** P815 set
a floor of one cent on the stop distance — sensible for a fifty-dollar
ETF, meaningless for an exchange rate quoted to five decimals. Carried
into P816 and P817 unchanged, it silently rejected eight of the twelve
FX pairs: EUR/USD contributed *zero* trades to P817's "twelve FX
instruments", and four JPY crosses supplied 10,431 of the 10,451. Here
the floor is two ticks, and the tick is measured from the instrument's
own price history rather than assumed. P817's conclusion survives — FX
still has no edge — but it was a conclusion about four instruments
wearing the label of twelve, and that is recorded in the failure
register rather than quietly corrected.
"""

from __future__ import annotations

from bisect import bisect_left
from collections import Counter
from math import log, sqrt

# --- the five axes -------------------------------------------------------
OR_LENGTHS = (1, 3, 5, 10, 15, 20, 30, 45, 60)
CUTOFFS = (600, 630, 660, 690, 720)          # 10:00 .. 12:00, Eastern minutes
TARGETS = (0.5, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0)
STOP_MODELS = ("or", "atr", "vol", "adaptive", "hybrid")
ENTRY_LOGICS = ("immediate", "retest", "acceptance", "multiclose",
                "volume", "micro")

RTH_OPEN_MIN = 9 * 60 + 30
LEGACY_MIN_STOP = 0.01       # P815's floor, kept only for reconciliation

# Declared before the grid was run. Each is a threshold inside one entry
# logic, not a tuned parameter: changing them would be a sixth axis, and
# the brief names six entry logics, not sixty.
VOLUME_CONFIRM = 1.5         # breakout bar volume, x the mean OR bar
MICRO_CONFIRM = 2.0 / 3.0    # breakout bar must close in the outer third


def tick_size(sessions, *, sample: int = 400, min_count: int = 20) -> float:
    """The instrument's own minimum price increment, measured not assumed.

    The smallest positive gap between consecutive closes that recurs at
    least `min_count` times. A single smallest gap could be a feed
    artefact; one that happens twenty times is the tick.
    """
    diffs: Counter[float] = Counter()
    for s in sessions[:sample]:
        c = s.c
        for i in range(1, len(c)):
            d = abs(c[i] - c[i - 1])
            if d > 0:
                diffs[round(d, 10)] += 1
    good = sorted(d for d, n in diffs.items() if n >= min_count)
    if good:
        return good[0]
    return min(diffs) if diffs else 1e-9


def true_range(s, prev_close: float | None) -> float:
    hi, lo = max(s.h), min(s.l)
    if prev_close is None:
        return hi - lo
    return max(hi - lo, abs(hi - prev_close), abs(lo - prev_close))


def context(sessions, step: int) -> list[dict]:
    """Per-session quantities the stop models need, all causal.

    ATR is the mean true range of the fourteen *prior* sessions and
    never includes today. Opening volatility and opening volume are
    computed inside the opening range itself and so are known at the
    moment the range completes, which is the earliest an entry can
    happen. Nothing here reads a bar the decision could not have seen.
    """
    out = []
    trs: list[float] = []
    for s in sessions:
        atr14 = sum(trs[-14:]) / len(trs[-14:]) if trs else None
        out.append({"atr14": atr14})
        trs.append(true_range(s, s.prev_close))
    return out


def _or_stats(s, nb: int):
    """High, low, realised volatility and mean volume of the opening range."""
    hi = max(s.h[i] for i in range(nb))
    lo = min(s.l[i] for i in range(nb))
    vol = 0.0
    if nb > 1:
        rs = [log(s.c[i] / s.c[i - 1]) for i in range(1, nb)
              if s.c[i] > 0 and s.c[i - 1] > 0]
        if rs:
            m = sum(rs) / len(rs)
            var = sum((r - m) ** 2 for r in rs) / len(rs)
            vol = sqrt(var * nb) * s.c[nb - 1]
    if vol <= 0:
        vol = (hi - lo) / 2.0
    av = sum(s.v[i] for i in range(nb)) / nb
    return hi, lo, vol, av


def find_entry(s, nb: int, last_bar: int, logic: str, or_hi: float,
               or_lo: float, or_vol_mean: float):
    """The opening-range form: the scan starts where the range ends."""
    return find_entry_from(s, 0, nb, last_bar, logic, or_hi, or_lo,
                           or_vol_mean)


def find_entry_from(s, anchor: int, or_bars: int, last_bar: int, logic: str,
                    or_hi: float, or_lo: float, or_vol_mean: float):
    """The first entry this logic produces, or None.

    Returns (bar index, fill price, direction, first bar the trade is
    exposed to). An *immediate* breakout is exposed from its own bar:
    the fill happens at the first touch of the level, so everything
    beyond the level in that bar comes after the fill, and everything
    against it came before — which makes the convention conservative,
    exactly as P804 intended.

    Every other logic is exposed from the *next* bar, and the retest is
    the one that had to be fixed to get there. A retest long fills when
    price comes back down to the range high, but that bar's own high is
    the excursion *above* the level that happened before the pullback.
    Counting it as post-entry profit is look-ahead, and with a tight
    target it is look-ahead that always pays: the first version of this
    module ranked retest entries at the top of the atlas with a
    t-statistic of sixty-five, which is not an edge, it is a bar
    boundary being read backwards.
    """
    h, low, c, o, v = s.h, s.l, s.c, s.o, s.v
    beyond_run = 0
    armed_dir = 0
    for i in range(anchor + or_bars, last_bar + 1):
        up = h[i] >= or_hi
        dn = low[i] <= or_lo
        if logic == "retest":
            # Arm on a close beyond the edge, then enter when price
            # comes back to it. The retest may be the arming bar's own
            # later action, so arming and entry can share a bar only if
            # the close is beyond and the bar also traded back — which
            # cannot be told apart at five minutes, so arming takes
            # effect from the next bar.
            if armed_dir:
                lvl = or_hi if armed_dir > 0 else or_lo
                touched = (low[i] <= lvl) if armed_dir > 0 else (h[i] >= lvl)
                if touched:
                    fill = (min(lvl, o[i]) if armed_dir > 0
                            else max(lvl, o[i]))
                    return i, fill, armed_dir, i + 1
            if c[i] > or_hi:
                armed_dir = 1
            elif c[i] < or_lo:
                armed_dir = -1
            continue
        if not (up or dn):
            beyond_run = 0
            continue
        d = 1 if (up and not dn) else (-1 if dn and not up else 1)
        lvl = or_hi if d > 0 else or_lo
        if logic == "immediate":
            fill = max(lvl, o[i]) if d > 0 else min(lvl, o[i])
            return i, fill, d, i
        if logic == "acceptance":
            if (c[i] > or_hi and d > 0) or (c[i] < or_lo and d < 0):
                return i, c[i], d, i + 1
            continue
        if logic == "multiclose":
            closed = (c[i] > or_hi and d > 0) or (c[i] < or_lo and d < 0)
            if closed:
                beyond_run += 1
                if beyond_run >= 2:
                    return i, c[i], d, i + 1
            else:
                beyond_run = 0
            continue
        if logic == "volume":
            if or_vol_mean > 0 and v[i] >= VOLUME_CONFIRM * or_vol_mean:
                return i, c[i], d, i + 1
            continue
        if logic == "micro":
            rng = h[i] - low[i]
            if rng <= 0:
                continue
            clv = (c[i] - low[i]) / rng
            if (d > 0 and clv >= MICRO_CONFIRM) or \
               (d < 0 and clv <= 1.0 - MICRO_CONFIRM):
                return i, c[i], d, i + 1
            continue
    return None


def runners(s, start: int):
    """Running max-high and min-low from `start` to the session close.

    Both are monotone, which is the whole point: the first bar to reach
    any level is then a bisection rather than a scan, and every target
    and every stop width reads off the same two arrays.
    """
    n = len(s.h)
    rmax = [0.0] * (n - start)
    rmin = [0.0] * (n - start)
    hi, lo = -1e308, 1e308
    for j in range(start, n):
        hi = s.h[j] if s.h[j] > hi else hi
        lo = s.l[j] if s.l[j] < lo else lo
        rmax[j - start] = hi
        rmin[j - start] = -lo          # negated so both arrays ascend
    return rmax, rmin


def resolve(entry: float, d: int, risk: float, target_r: float,
            rmax, rmin, session_close: float) -> tuple[float, str, int]:
    """The R this config returns, off the two monotone arrays.

    The stop wins a bar that touches both, which is P804's convention
    and the conservative one: a five-minute bar that spans entry, stop
    and target gives no evidence about which came first, and assuming
    the good one is how a backtest invents money.
    """
    if d > 0:
        stop_px, targ_px = entry - risk, entry + target_r * risk
        si = bisect_left(rmin, -stop_px)
        ti = bisect_left(rmax, targ_px)
    else:
        stop_px, targ_px = entry + risk, entry - target_r * risk
        si = bisect_left(rmax, stop_px)
        ti = bisect_left(rmin, -targ_px)
    n = len(rmax)
    if si < n and si <= ti:
        return -1.0, "stop", si
    if ti < n:
        return target_r, "target", ti
    return (session_close - entry) * d / risk, "close", n - 1
