"""P828 — replaying every session under every action, exactly.

The cost problem and how it is solved
-------------------------------------
Nine entries x eleven stops x sixteen exits is 1,584 rules, and the
panel is about thirty-seven thousand sessions. Simulating each rule by
walking the tape is fifty-eight million walks and does not finish.

P818 solved the same problem for targets and stops by noticing that
the running maximum high and running minimum low are MONOTONE, so the
first bar to touch any price level is a bisection rather than a scan.
This module extends that to the two exit families P818 never had.

  TRAILING. A trailing stop exits at the first bar where price has
  given back T risk-units from its running peak. The giveback itself
  is not monotone -- but its running maximum is, so one O(n) pass
  builds an array on which every trail distance is a bisection, the
  same trick one level up.

  TIME. A time exit is an index, so it needs no search at all; it
  only has to lose to a stop that came first.

Breakeven and partial exits genuinely need a short forward scan from
the bar the first target was touched on, because "the first bar after
bar k at or below a level" is not answerable from an array anchored at
entry. Those scans are bounded and rare enough to pay for.

Everything is exact. Nothing is sampled, interpolated or approximated.

The conventions are P804's, unchanged
-------------------------------------
A resting stop order at the range edge; a bar that opens through the
level fills at the open; the stop wins any bar that touches both the
stop and the target, because a five-minute bar spanning both gives no
evidence about which came first and assuming the good one is how a
backtest invents money.
"""

from __future__ import annotations

from bisect import bisect_left

RTH_OPEN_MIN = 9 * 60 + 30


class Path:
    """Everything every exit rule needs, built once per entry.

    Holds the post-entry bars plus three monotone arrays. `risk` is
    deliberately NOT a member: eleven stop policies share one path,
    and baking a risk into it would multiply the work by eleven for
    no reason.

    THE ENTRY BAR. A trade filled intrabar at a level is filled at an
    unknown moment inside that bar, and the bar reports its high and
    its low without their order. So the entry bar's ADVERSE extreme
    is charged -- it may have come after the fill -- and its
    FAVOURABLE extreme is NOT credited, because it may have come
    before. Under `conservative` the favourable running extreme
    starts at the fill price rather than at the entry bar's own
    extreme.

    For the incumbent this is worth +0.00186 R: it buys the range
    high, so there is almost nothing above the fill to credit. For a
    FADE it is worth +0.22021 R, because a fade sells the range high
    and the entry bar's low -- very likely printed before price rose
    to the level being sold -- is the entire downswing that preceded
    the breakout. With the entry bar credited, fade + or_0.5 +
    target_0.5R returns +0.13780 R at t +19.97 and is the best
    policy in the grid. With it withheld it returns -0.08241 R at
    t -9.89.
    """

    __slots__ = ("bar", "c", "close", "d", "entry", "h", "l", "mdd",
                 "n", "rmax", "rmin")

    def __init__(self, s, bar: int, entry: float, d: int, last: int,
                 conservative: bool = True):
        hi, lo, cl = s.h, s.l, s.c
        end = min(last, len(hi) - 1)
        self.bar, self.entry, self.d = bar, entry, d
        self.h = hi[bar:end + 1]
        self.l = lo[bar:end + 1]
        self.c = cl[bar:end + 1]
        n = len(self.h)
        self.n = n
        rmax = [0.0] * n
        rmin = [0.0] * n
        mdd = [0.0] * n
        pk, tr, worst = -1e308, 1e308, 0.0
        for j in range(n):
            # On the entry bar the favourable extreme is replaced by
            # the fill itself: the bar may have reached it before the
            # trade existed, and the bar does not say. The adverse
            # extreme is taken as printed, because it may have come
            # after and must be charged. Initialising the running
            # extreme to the fill is NOT enough -- bar zero's own
            # extreme would overwrite it on the first comparison --
            # so the bar's favourable value is substituted here.
            skip = conservative and j == 0
            fav_h = entry if (skip and d > 0) else self.h[j]
            fav_l = entry if (skip and d < 0) else self.l[j]
            if fav_h > pk:
                pk = fav_h
            if fav_l < tr:
                tr = fav_l
            if skip:
                # the adverse side still sees the real extreme
                if d > 0 and self.l[j] < tr:
                    tr = self.l[j]
                elif d < 0 and self.h[j] > pk:
                    pk = self.h[j]
            rmax[j] = pk
            rmin[j] = -tr                 # negated so both ascend
            # Giveback from the running peak, in price. Its own
            # running maximum is monotone, which is what makes every
            # trailing distance a bisection.
            give = (pk - self.l[j]) if d > 0 else (self.h[j] + tr)
            if give > worst:
                worst = give
            mdd[j] = worst
        self.rmax, self.rmin, self.mdd = rmax, rmin, mdd
        self.close = self.c[-1]

    def first_at_or_beyond(self, px: float) -> int:
        """First bar whose extreme reaches `px` in the trade's favour."""
        return (bisect_left(self.rmax, px) if self.d > 0
                else bisect_left(self.rmin, -px))

    def first_against(self, px: float) -> int:
        """First bar whose extreme reaches `px` against the trade."""
        return (bisect_left(self.rmin, -px) if self.d > 0
                else bisect_left(self.rmax, px))


def _r_at(p: Path, j: int, risk: float) -> float:
    return (p.c[j] - p.entry) * p.d / risk


def evaluate(p: Path, risk: float, kind: str, par: float):
    """The R this exit policy returns on this path, and why it ended.

    The stop is checked first everywhere, so a bar that touches both
    resolves as a loss. That single convention is worth several
    tenths of an R across the grid and is the difference between a
    backtest and a wish.
    """
    if risk <= 0 or p.n == 0:
        return None
    n = p.n
    stop_px = p.entry - p.d * risk
    si = p.first_against(stop_px)

    if kind == "target":
        ti = p.first_at_or_beyond(p.entry + p.d * par * risk)
        if si < n and si <= ti:
            return -1.0, "stop", si
        if ti < n:
            return par, "target", ti
        return _r_at(p, n - 1, risk), "close", n - 1

    if kind == "time":
        k = int(par)
        if si < n and si <= k:
            return -1.0, "stop", si
        j = min(k, n - 1)
        return _r_at(p, j, risk), "time", j

    if kind == "trail":
        # First bar whose giveback from the running peak reaches the
        # trail distance. min() with the initial stop is exact: when
        # the trailing level sits below the initial stop the initial
        # stop is touched first anyway.
        gi = bisect_left(p.mdd, par * risk)
        if si < n and si <= gi:
            return -1.0, "stop", si
        if gi < n:
            peak = p.rmax[gi] if p.d > 0 else -p.rmin[gi]
            return ((peak - p.entry) * p.d / risk) - par, "trail", gi
        return _r_at(p, n - 1, risk), "close", n - 1

    if kind == "breakeven":
        ti = p.first_at_or_beyond(p.entry + p.d * par * risk)
        if si < n and si <= ti:
            return -1.0, "stop", si
        if ti >= n:
            return _r_at(p, n - 1, risk), "close", n - 1
        # From the trigger bar the stop sits at entry. Short scan,
        # because "the first bar after k below a level" is not
        # answerable from an array anchored at entry.
        for j in range(ti, n):
            if (p.l[j] <= p.entry) if p.d > 0 else (p.h[j] >= p.entry):
                return 0.0, "breakeven", j
        return _r_at(p, n - 1, risk), "close", n - 1

    if kind in ("partial", "partial2"):
        ti = p.first_at_or_beyond(p.entry + p.d * par * risk)
        if si < n and si <= ti:
            return -1.0, "stop", si
        if ti >= n:
            return _r_at(p, n - 1, risk), "close", n - 1
        # Half off at the first target, the rest with the stop at
        # entry; the runner either reaches 2R or closes out.
        rest_target = (p.entry + p.d * 2.0 * risk
                       if kind == "partial2" else None)
        for j in range(ti, n):
            if (p.l[j] <= p.entry) if p.d > 0 else (p.h[j] >= p.entry):
                return 0.5 * par + 0.0, "partial_be", j
            if rest_target is not None:
                hit = ((p.h[j] >= rest_target) if p.d > 0
                       else (p.l[j] <= rest_target))
                if hit:
                    return 0.5 * par + 0.5 * 2.0, "partial_target", j
        return 0.5 * par + 0.5 * _r_at(p, n - 1, risk), "partial_close", n - 1

    raise ValueError(f"unknown exit kind {kind!r}")


def or_stats(s, nb: int):
    """Range high, low, width, realised volatility and mean volume."""
    hi = max(s.h[i] for i in range(nb))
    lo = min(s.l[i] for i in range(nb))
    rs = []
    for i in range(1, nb):
        a, b = s.c[i], s.c[i - 1]
        if a > 0 and b > 0:
            rs.append(a / b - 1.0)
    vol = 0.0
    if rs:
        m = sum(rs) / len(rs)
        var = sum((r - m) ** 2 for r in rs) / len(rs)
        vol = (var * nb) ** 0.5 * s.c[nb - 1]
    if vol <= 0:
        vol = (hi - lo) / 2.0
    av = sum(s.v[i] for i in range(nb)) / nb if nb else 0.0
    return hi, lo, hi - lo, vol, av


def find_break(s, nb: int, last: int):
    """The first bar to trade beyond the range, and which side.

    AMBIGUITY. About one session in a hundred has a single bar that
    touches both edges, and a five-minute bar gives no evidence about
    which it reached first. P818's engine resolves these long by
    default. The P822 panel this milestone is perturbing does not: it
    takes the direction the BAR ITSELF closed, which matches on 87.6%
    of the ambiguous cases against 67.1% for always-long.

    That convention is adopted here, explicitly, because a
    counterfactual engine that disagrees with the rule it perturbs is
    measuring its own bugs. The residual disagreement is about one
    session in a thousand and is reported rather than smoothed over.
    """
    hi, lo, _w, _v, _a = or_stats(s, nb)
    end = min(last, len(s.h) - 1)
    for i in range(nb, end + 1):
        th, tl = s.h[i] >= hi, s.l[i] <= lo
        if th and tl:
            d = 1 if s.c[i] >= s.o[i] else -1
            return i, (hi if d > 0 else lo), d
        if th:
            return i, hi, 1
        if tl:
            return i, lo, -1
    return None


def entry_of(s, nb: int, last: int, logic: str, tick: float):
    """Where this entry policy actually fills, or None.

    Every policy is anchored on the SAME break -- the first trade
    beyond the range -- so the entry axis varies one thing only: what
    is done once the break has happened. A policy that also changed
    which break it responded to would be two changes wearing one name.
    """
    br = find_break(s, nb, last)
    if br is None:
        return None
    bi, lvl, d = br
    end = min(last, len(s.h) - 1)

    if logic == "immediate":
        fill = max(lvl, s.o[bi]) if d > 0 else min(lvl, s.o[bi])
        return bi, fill, d
    if logic == "fade":
        fill = max(lvl, s.o[bi]) if d > 0 else min(lvl, s.o[bi])
        return bi, fill, -d
    if logic in ("delay_15m", "delay_30m"):
        k = bi + (3 if logic == "delay_15m" else 6)
        if k > end:
            return None
        return k, s.o[k], d
    if logic == "retest":
        for j in range(bi + 1, end + 1):
            back = (s.l[j] <= lvl) if d > 0 else (s.h[j] >= lvl)
            if back:
                return j, lvl, d
        return None
    if logic == "acceptance":
        for j in range(bi, end + 1):
            if (s.c[j] > lvl) if d > 0 else (s.c[j] < lvl):
                k = j + 1
                return (k, s.o[k], d) if k <= end else None
        return None
    if logic == "multiclose":
        run = 0
        for j in range(bi, end + 1):
            ok = (s.c[j] > lvl) if d > 0 else (s.c[j] < lvl)
            run = run + 1 if ok else 0
            if run >= 2:
                k = j + 1
                return (k, s.o[k], d) if k <= end else None
        return None
    if logic in ("volume", "volume_next"):
        av = sum(s.v[i] for i in range(nb)) / nb if nb else 0.0
        if av <= 0 or s.v[bi] < 1.5 * av:
            return None
        if logic == "volume_next":
            k = bi + 1
            return (k, s.o[k], d) if k <= end else None
        fill = max(lvl, s.o[bi]) if d > 0 else min(lvl, s.o[bi])
        return bi, fill, d
    if logic in ("micro", "micro_next"):
        rng = s.h[bi] - s.l[bi]
        if rng <= tick:
            return None
        pos = ((s.c[bi] - s.l[bi]) / rng if d > 0
               else (s.h[bi] - s.c[bi]) / rng)
        if pos < 2.0 / 3.0:
            return None
        if logic == "micro_next":
            # The close location is read AT the close, so the earliest
            # price available is the next bar's open. `micro` fills at
            # the edge instead, which requires knowing how the bar it
            # is entering on will finish.
            k = bi + 1
            return (k, s.o[k], d) if k <= end else None
        fill = max(lvl, s.o[bi]) if d > 0 else min(lvl, s.o[bi])
        return bi, fill, d
    raise ValueError(f"unknown entry logic {logic!r}")


def risk_of(model: str, mult: float, width: float, vol: float,
            atr: float, entry: float, d: int, or_hi: float,
            or_lo: float, tick: float) -> float | None:
    """The stop distance this policy implies, or None if undefined.

    THE STRUCTURAL STOP IS NOT ALWAYS DEFINED. It sits at the far
    edge of the opening range -- the level that would have to break
    for the premise to be wrong -- and for an entry at the near edge
    that is the full range width. But an entry taken LATER can be on
    the wrong side of the far edge already, and a fade enters AT the
    far edge, so the distance is zero or negative.

    Floored at two ticks, those cases become a stop of almost
    nothing, which produces R values of fifty and a hundred and
    dominates every maximum in the grid. The first run of this
    milestone had exactly that: the fit-period best over 1,584
    policies was delay_30m + struct + close at +0.41825 R, and it
    returned -0.18474 R out of sample, because it was not a trading
    rule at all.

    Measured prevalence: zero for immediate, retest, acceptance,
    multiclose, volume and micro entries; 1.33% for delay_15m, 4.01%
    for delay_30m, and 100% for fade, where the stop distance is
    zero by construction. So the policy is undefined rather than
    tiny, and None is returned.

    The floor is two ticks and the tick is measured from the
    instrument's own history. P815 used one cent, which is sensible
    for a fifty-dollar ETF and meaningless for an exchange rate quoted
    to five decimals; carried forward unexamined it silently rejected
    eight of twelve FX pairs in P817.
    """
    if model == "or":
        r = mult * width
    elif model == "vol":
        r = mult * vol
    elif model == "atr":
        r = mult * atr
    elif model == "struct":
        r = (entry - or_lo) if d > 0 else (or_hi - entry)
        if r <= 2.0 * tick:
            return None
    else:
        raise ValueError(f"unknown stop model {model!r}")
    return max(r, 2.0 * tick)
