"""P818 Phase 2 — the Global Parameter Atlas.

Seven thousand three hundred and fifty cells per instrument, every one
measured, none selected. A cell is an opening-range length, an entry
cutoff, a target, a stop model and an entry logic; it carries its gross
and net expectancy, the cost at which it breaks even, its split across
eras and years, and the accumulators the destruction battery needs
later.

**Four accumulators, and why the fourth matters.** n, the sum of R, and
the sum of R squared give expectancy and its standard error. The fourth
is the sum of entry price over stop distance, which looks odd until you
write down what a cost does to an R: a round-turn cost of c basis
points removes `c/10000 * entry / risk` from every trade, so the sum of
that ratio is the whole cost curve in one number. Net expectancy at any
cost, and the breakeven cost itself, both fall out without a second
pass over the tape. P814 learned this the hard way by scaling a
per-cent burden by a hundred twice.

**The stop models are calibrated on width, never on return.** An ATR
stop and an opening-range stop are not comparable until they are the
same size; otherwise the comparison measures position sizing and calls
it stop design. So each model's constant is set so that its *median*
width over the discovery slice equals the median opening-range stop
width for that instrument and that opening-range length. Medians of
widths, computed on discovery only, never touching a return. What is
left to compare is the thing the brief is asking about: whether a stop
that tracks volatility beats one that tracks structure, at equal size.
"""

from __future__ import annotations

from statistics import median

import engine as eng

DISCOVERY_END = "2020-01-01"
VALIDATION_END = "2023-01-01"


def split_of(day: str) -> str:
    if day < DISCOVERY_END:
        return "discovery"
    return "validation" if day < VALIDATION_END else "holdout"


def calibrate(sessions, ctx, step, or_lens) -> dict[int, dict[str, float]]:
    """Width-matching constants for the four non-structural stop models.

    Computed on the discovery slice alone. A constant fitted on the
    whole panel would leak the holdout into the definition of the
    instrument being tested, which is the subtlest way to ruin a
    holdout and the hardest to see afterwards.
    """
    acc: dict[int, dict[str, list[float]]] = {
        L: {"or": [], "atr": [], "vol": []} for L in or_lens}
    for s, cx in zip(sessions, ctx, strict=True):
        if split_of(s.day) != "discovery" or cx["atr14"] is None:
            continue
        for L in or_lens:
            nb = max(1, L // step)
            if nb > len(s):
                continue
            hi, lo, vol, _av = eng._or_stats(s, nb)
            w = hi - lo
            if w <= 0:
                continue
            acc[L]["or"].append(w)
            acc[L]["atr"].append(cx["atr14"])
            acc[L]["vol"].append(vol)
    out: dict[int, dict[str, float]] = {}
    for L in or_lens:
        a = acc[L]
        if len(a["or"]) < 30:
            out[L] = {"atr": 0.0, "vol": 0.0, "adaptive": 0.0, "hybrid": 0.0}
            continue
        m_or, m_atr, m_vol = (median(a["or"]), median(a["atr"]),
                              median(a["vol"]))
        c_atr = m_or / m_atr if m_atr > 0 else 0.0
        c_vol = m_or / m_vol if m_vol > 0 else 0.0
        out[L] = {"atr": c_atr, "vol": c_vol,
                  # adaptive floors the structural stop at a fraction of
                  # ATR, so its constant is half the width-matched one:
                  # a floor that binds on every session is not a floor.
                  "adaptive": 0.5 * c_atr,
                  # hybrid is the geometric mean of the two, which is
                  # already width-matched when both legs are.
                  "hybrid": c_atr}
    return out


def stop_width(model: str, s_or: float, atr14: float, orvol: float,
               k: dict[str, float]) -> float:
    if model == "or":
        return s_or
    if model == "atr":
        return k["atr"] * atr14
    if model == "vol":
        return k["vol"] * orvol
    if model == "adaptive":
        return max(s_or, k["adaptive"] * atr14)
    floor = k["hybrid"] * atr14
    return (s_or * floor) ** 0.5 if s_or > 0 and floor > 0 else s_or


class Cells:
    """Accumulators for every cell of one instrument's grid."""

    def __init__(self, keys):
        self.keys = keys
        self.idx = {k: i for i, k in enumerate(keys)}
        n = len(keys)
        self.n = [0] * n
        self.sr = [0.0] * n
        self.sr2 = [0.0] * n
        self.sb = [0.0] * n
        self.sbars = [0.0] * n
        self.n1bar = [0] * n
        self.year: list[dict[str, list[float]]] = [{} for _ in range(n)]
        self.split: list[dict[str, list[float]]] = [{} for _ in range(n)]

    def add(self, i: int, r: float, b: float, year: str, sp: str,
            bars: int = 0):
        self.n[i] += 1
        self.sr[i] += r
        self.sr2[i] += r * r
        self.sb[i] += b
        self.sbars[i] += bars
        if bars <= 0:
            # Resolved inside the entry bar itself. A cell where this
            # is most of the sample is not measurable at this bar size,
            # whatever its expectancy says.
            self.n1bar[i] += 1
        y = self.year[i].get(year)
        if y is None:
            y = self.year[i][year] = [0.0, 0.0]
        y[0] += 1
        y[1] += r
        q = self.split[i].get(sp)
        if q is None:
            q = self.split[i][sp] = [0.0, 0.0]
        q[0] += 1
        q[1] += r


def cell_keys(or_lens):
    return [(L, cut, tg, st, en)
            for L in or_lens
            for cut in eng.CUTOFFS
            for tg in eng.TARGETS
            for st in eng.STOP_MODELS
            for en in eng.ENTRY_LOGICS]


def run_instrument(symbol, sessions, step, *, min_stop=None, or_lens=None,
                   collect_months=False, month_cells=None):
    """Every cell of the grid for one instrument, in one pass over its tape.

    The pass is affordable because of two facts about the grid. The
    entry search only has to run to the latest cutoff: an entry is the
    *first* qualifying bar, so an earlier cutoff either admits that same
    entry or admits none, and never a different one. And once the entry
    is fixed, the running extremes from it are monotone, so all
    thirty-five target-and-stop combinations resolve by bisection off
    one pair of arrays.
    """
    or_lens = or_lens or [L for L in eng.OR_LENGTHS if L % step == 0]
    ctx = eng.context(sessions, step)
    k_by_len = calibrate(sessions, ctx, step, or_lens)
    floor = min_stop if min_stop is not None else 2.0 * eng.tick_size(sessions)
    keys = cell_keys(or_lens)
    cells = Cells(keys)
    months: dict[int, dict[str, list[float]]] = {}
    # Month-level accumulators are only affordable for a shortlist, so
    # the caller names which cells need them. Everything else keeps the
    # cheaper per-year breakdown.
    want_months = (None if month_cells is None
                   else {cells.idx[k] for k in month_cells
                         if k in cells.idx})
    nsess = 0
    last_bar_for = {c: (c - eng.RTH_OPEN_MIN) // step - 1 for c in eng.CUTOFFS}
    latest = max(last_bar_for.values())

    for s, cx in zip(sessions, ctx, strict=True):
        atr14 = cx["atr14"]
        if atr14 is None or atr14 <= 0:
            continue
        nsess += 1
        year, mon, sp = s.day[:4], s.day[:7], split_of(s.day)
        nbars = len(s)
        close = s.c[-1]
        for L in or_lens:
            nb = max(1, L // step)
            if nb >= nbars:
                continue
            hi, lo, orvol, avv = eng._or_stats(s, nb)
            if hi - lo < floor:
                continue
            k = k_by_len[L]
            widths = {}
            for en in eng.ENTRY_LOGICS:
                got = eng.find_entry(s, nb, min(latest, nbars - 1), en,
                                   hi, lo, avv)
                if got is None:
                    continue
                i, fill, d, start = got
                if start >= nbars:
                    continue
                entry_min = s.minute[i]
                s_or = (fill - (lo if d > 0 else hi)) * d
                if s_or < floor:
                    continue
                rmax, rmin = eng.runners(s, start)
                for st in eng.STOP_MODELS:
                    w = widths.get(st)
                    if w is None:
                        w = widths[st] = stop_width(st, s_or, atr14, orvol, k)
                    if w < floor:
                        continue
                    b = fill / w
                    for tg in eng.TARGETS:
                        r, _why, xb = eng.resolve(fill, d, w, tg, rmax,
                                                  rmin, close)
                        for cut in eng.CUTOFFS:
                            if entry_min >= cut:
                                continue
                            j = cells.idx[(L, cut, tg, st, en)]
                            cells.add(j, r, b, year, sp, xb)
                            if collect_months and (want_months is None
                                                   or j in want_months):
                                mm = months.get(j)
                                if mm is None:
                                    mm = months[j] = {}
                                q = mm.get(mon)
                                if q is None:
                                    q = mm[mon] = [0.0, 0.0]
                                q[0] += 1
                                q[1] += r
    return cells, months, nsess, k_by_len, floor
