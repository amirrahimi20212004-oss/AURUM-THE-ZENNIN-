"""P904 — the registered cells, the null and the seven-criterion chain.

One implementation serves the pipeline placebo and the real read, so
the placebo tests exactly the chain that will judge the data.

A View is the data seen through a target permutation: predictors are
read at date d, TARGETS at perm(d). The identity permutation is the
real data. Permutations are drawn per split over the union of dates,
one permutation applied to every instrument at once (P903 NULL).

Every cell returns its ORIENTED t (positive = the registered
direction) and n, or None when it has fewer than 100 clusters.
"""
from __future__ import annotations

import math
import random

PRIMARY = ("ES.F", "NQ.F", "SPY", "QQQ", "IWM", "DIA")
CONTROLS = ("GC.F", "SI.F", "GLD", "SLV", "TLT")
TRANSFER = ("US2000/USD", "US30/USD", "SPX500/USD", "NAS100/USD")
SP, NDX = ("ES.F", "SPY"), ("NQ.F", "QQQ")
TARGETS = ("r_close", "r_pre", "r_mid", "r_c2", "r_next", "y4", "y5",
           "range", "vshare", "r_cc")
MIN_CL = 100
Z05 = 1.6448536269514722          # one-sided 5%
COMMISSION_BP = {"ES.F": 0.1102, "NQ.F": 0.0739}   # P831, $4 per RT


def split_of(day):
    if day <= "2016-12-31":
        return "discovery"
    return "validation" if day <= "2020-12-31" else "holdout"


# ------------------------------------------------------------ algebra
def _solve(a, b):
    n = len(a)
    m = [[*row[:], b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[p][c]) < 1e-300:
            return None
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                for k in range(c, n + 1):
                    m[r][k] -= f * m[c][k]
    return [m[i][n] / m[i][i] for i in range(n)]


def _inv(a):
    n = len(a)
    cols = []
    for j in range(n):
        e = [1.0 if i == j else 0.0 for i in range(n)]
        s = _solve(a, e)
        if s is None:
            return None
        cols.append(s)
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def fe_ols(rows, k):
    """rows: (inst, cluster, y, [x1..xk]). Demeaned within inst,
    OLS without intercept, cluster-robust (by cluster) covariance.
    Returns (coefs, t-stats, n, n_clusters) or None."""
    by = {}
    for r in rows:
        by.setdefault(r[0], []).append(r)
    dm = []
    for g in by.values():
        n = len(g)
        my = sum(r[2] for r in g) / n
        mx = [sum(r[3][j] for r in g) / n for j in range(k)]
        for r in g:
            dm.append((r[1], r[2] - my, [r[3][j] - mx[j] for j in range(k)]))
    n = len(dm)
    if n < k + 2:
        return None
    xx = [[sum(d[2][i] * d[2][j] for d in dm) for j in range(k)]
          for i in range(k)]
    xy = [sum(d[2][i] * d[1] for d in dm) for i in range(k)]
    inv = _inv(xx)
    if inv is None:
        return None
    b = [sum(inv[i][j] * xy[j] for j in range(k)) for i in range(k)]
    sc = {}
    for c, y, x in dm:
        e = y - sum(b[j] * x[j] for j in range(k))
        s = sc.setdefault(c, [0.0] * k)
        for j in range(k):
            s[j] += x[j] * e
    g = len(sc)
    meat = [[sum(s[i] * s[j] for s in sc.values()) for j in range(k)]
            for i in range(k)]
    adj = g / (g - 1) * (n - 1) / (n - k) if g > 1 and n > k else 1.0
    v = [[adj * sum(inv[i][a] * meat[a][bb] * inv[bb][j]
                    for a in range(k) for bb in range(k))
          for j in range(k)] for i in range(k)]
    t = [b[i] / math.sqrt(v[i][i]) if v[i][i] > 0 else 0.0
         for i in range(k)]
    return b, t, n, g


def ols1(pairs):
    """Slope of y on x with intercept; HC1 t. pairs: (cluster, x, y)."""
    r = fe_ols([("_", c, y, [x]) for c, x, y in pairs], 1)
    if r is None:
        return None
    return r[0][0], r[1][0], r[2], r[3]


def excess_t(events, all_vals):
    """Mean of events minus mean of all, t against sd(all)/sqrt(nE)."""
    ne = len(events)
    if ne < 2 or len(all_vals) < 3:
        return None
    m_all = sum(all_vals) / len(all_vals)
    sd = math.sqrt(sum((v - m_all) ** 2 for v in all_vals)
                   / (len(all_vals) - 1))
    ex = sum(events) / ne - m_all
    return ex, (ex / (sd / math.sqrt(ne)) if sd > 0 else 0.0), ne


def two_sample_t(a, b):
    if len(a) < 2 or len(b) < 2:
        return None
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((x - ma) ** 2 for x in a) / (len(a) - 1)
    vb = sum((x - mb) ** 2 for x in b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    return ma - mb, ((ma - mb) / se if se > 0 else 0.0), len(a)


# --------------------------------------------------------------- view
class View:
    def __init__(self, panel, perms=None):
        self.p = panel
        self.idx = {s: {r["day"]: r for r in rows} for s, rows in panel.items()}
        self.perms = perms or {}          # split -> {day: day}

    def x(self, s, d, v):
        r = self.idx[s].get(d)
        return None if r is None else r.get(v)

    def y(self, s, d, v):
        pd = self.perms.get(split_of(d), {}).get(d, d)
        r = self.idx[s].get(pd)
        return None if r is None else r.get(v)

    def days(self, s, splits):
        return [d for d in self.idx[s] if split_of(d) in splits]


def make_perms(views_days, rng):
    """One permutation per split over the union of dates."""
    perms = {}
    for sp in ("discovery", "validation", "holdout"):
        ds = sorted({d for d in views_days if split_of(d) == sp})
        sh = ds[:]
        rng.shuffle(sh)
        perms[sp] = dict(zip(ds, sh, strict=True))
    return perms


# -------------------------------------------------------------- cells
def a1(v, s, splits, xvar="r_day", yvar="r_close"):
    pr = []
    for d in v.days(s, splits):
        x, y = v.x(s, d, xvar), v.y(s, d, yvar)
        if x is not None and y is not None:
            pr.append((d, x, y))
    if len(pr) < MIN_CL:
        return None
    b, t, n, _g = ols1(pr)
    return {"t": t, "b": b, "n": n}


def b1(v, syms, which, splits):
    rows = []
    for s in syms:
        for d in v.days(s, splits):
            x, y = v.x(s, d, "r_day"), v.y(s, d, "r_close")
            if x is None or y is None:
                continue
            if which == "P1":
                c = v.x(s, d, "cycle")
                if c is None:
                    continue
                dd = 1.0 if c == "after" else 0.0
            else:
                dd = 1.0 if x < 0 else 0.0
            rows.append((s, d, y, [x, x * dd]))
    if len({r[1] for r in rows}) < MIN_CL:
        return None
    r = fe_ols(rows, 2)
    if r is None:
        return None
    return {"t": r[1][1], "b": r[0][1], "n": r[2]}


def d1(v, s, splits, yvar="r_close"):
    pr = []
    for d in v.days(s, splits):
        x, y = v.x(s, d, "dsig"), v.y(s, d, yvar)
        if x is not None and y is not None:
            pr.append((d, x, y))
    if len(pr) < MIN_CL:
        return None
    b, t, n, _g = ols1(pr)
    return {"t": -t, "b": b, "n": n}


def h2(v, s, which, splits):
    flag = "me_a" if which == "a" else "me_b"
    ev, al = [], []
    for d in v.days(s, splits):
        y = v.y(s, d, "y4")
        if y is None:
            continue
        al.append(y)
        if v.x(s, d, flag):
            ev.append(y)
    if len(ev) < MIN_CL:
        return None
    ex, t, n = excess_t(ev, al)
    return {"t": -t if which == "a" else t, "b": ex, "n": n}


def i1(v, s, which, splits):
    if which == "a":
        ev, co = [], []
        for d in v.days(s, splits):
            y = v.y(s, d, "range")
            if y is None:
                continue
            if v.x(s, d, "pin"):
                ev.append(y)
            elif v.x(s, d, "weekday") in (3, 4):
                co.append(y)
        if len(ev) < MIN_CL:
            return None
        diff, t, n = two_sample_t(ev, co)
        return {"t": -t, "b": diff, "n": n}
    ev, al = [], []
    for d in v.days(s, splits):
        y = v.y(s, d, "y5")
        if y is None:
            continue
        al.append(y)
        if v.x(s, d, "exp_week"):
            ev.append(y)
    if len(ev) < MIN_CL:
        return None
    ex, t, n = excess_t(ev, al)
    return {"t": t, "b": ex, "n": n}


def f1(v, s, splits, xvar="net_flip"):
    pr = []
    for d in v.days(s, splits):
        x, y = v.x(s, d, xvar), v.y(s, d, "r_cc")
        if x is not None and y is not None:
            pr.append((d, float(x), y))
    if len(pr) < MIN_CL:
        return None
    b, t, n, _g = ols1(pr)
    return {"t": t, "b": b, "n": n}


def _mtd(v, s, d):
    """Month-to-date log return at close d (from last close of prior month)."""
    rows = v.p[s]
    i = next((k for k, r in enumerate(rows) if r["day"] == d), None)
    if i is None:
        return None
    m = d[:7]
    j = i
    while j > 0 and rows[j - 1]["day"][:7] == m:
        j -= 1
    if j == 0:
        return None
    return math.log(rows[i]["close"] / rows[j - 1]["close"])


def h1(v, a, b, splits, cache):
    pr = []
    for d in v.days(a, splits):
        if not v.x(a, d, "me_a") or d not in v.idx[b]:
            continue
        key = (a, b, d)
        if key not in cache:
            ma, mb = _mtd(v, a, d), _mtd(v, b, d)
            cache[key] = None if ma is None or mb is None else ma - mb
        x = cache[key]
        ya, yb = v.y(a, d, "y5"), v.y(b, d, "y5")
        if x is None or ya is None or yb is None:
            continue
        pr.append((d, x, ya - yb))
    if len(pr) < MIN_CL:
        return None
    bb, t, n, _g = ols1(pr)
    return {"t": -t, "b": bb, "n": n}


def family(v, splits, cache):
    """All 48 registered primary cells -> {mech: {cell: result}}."""
    out = {"A1": {s: a1(v, s, splits) for s in PRIMARY},
           "B1": {f"{nm}:{w}": b1(v, syms, w, splits)
                  for nm, syms in (("SP", SP), ("NDX", NDX))
                  for w in ("P1", "P2")},
           "D1": {s: d1(v, s, splits) for s in PRIMARY},
           "H2": {f"{s}:{w}": h2(v, s, w, splits) for s in PRIMARY
                  for w in ("a", "b")},
           "I1": {f"{s}:{w}": i1(v, s, w, splits) for s in PRIMARY
                  for w in ("a", "b")},
           "F1": {s: f1(v, s, splits) for s in PRIMARY},
           "H1": {f"{a}-TLT": h1(v, a, "TLT", splits, cache)
                  for a in ("SPY", "QQQ")}}
    return out


def maxima(fam):
    per = {m: max((c["t"] for c in cells.values() if c), default=-9.0)
           for m, cells in fam.items()}
    per["GLOBAL"] = max(per.values())
    return per


# ------------------------------------------------- the seven criteria
def _pool(v, syms, splits, xvar, yvar, sign=1.0):
    rows = []
    for s in syms:
        for d in v.days(s, splits):
            x, y = v.x(s, d, xvar), v.y(s, d, yvar)
            if x is not None and y is not None:
                rows.append((s, d, y, [x]))
    r = fe_ols(rows, 1)
    return None if r is None else sign * r[1][0]


def predictions(v, mech, cache):
    """Discriminating predictions on the full sample. -> {name: bool}."""
    full = ("discovery", "validation", "holdout")
    res = {}
    if mech == "A1":
        rows = []
        for s in PRIMARY:
            for d in v.days(s, full):
                x, q, y = v.x(s, d, "r_day"), v.x(s, d, "q_abs"), v.y(s, d, "r_close")
                if None not in (x, q, y) and x != 0:
                    rows.append((s, d, y * (1 if x > 0 else -1), [float(q)]))
        r = fe_ols(rows, 1)
        res["P1_dose"] = bool(r and r[1][0] > Z05)
        rows = []
        for s in SP + NDX:
            for d in v.days(s, full):
                x, y = v.x(s, d, "r_day"), v.y(s, d, "r_close")
                if x is not None and y is not None:
                    rows.append((s, d, y, [x, x * (1.0 if s in NDX else 0.0)]))
        r = fe_ols(rows, 2)
        res["P2_cross_index"] = bool(r and r[1][1] > Z05)
        rows = []
        for s in PRIMARY:
            for d in v.days(s, full):
                xc, yc = v.x(s, d, "r_day"), v.y(s, d, "r_close")
                xp, yp = v.x(s, d, "x_pre"), v.y(s, d, "r_pre")
                if None not in (xc, yc):
                    rows.append((s + ":c", d, yc, [xc, xc]))
                if None not in (xp, yp):
                    rows.append((s + ":p", d, yp, [xp, 0.0]))
        r = fe_ols(rows, 2)
        diff_ok = bool(r and r[1][1] > Z05)
        tp = _pool(v, PRIMARY, full, "x_pre", "r_pre")
        tm = _pool(v, PRIMARY, full, "x_mid", "r_mid")
        rows = []
        for s in ("SPY", "QQQ", "IWM", "DIA"):
            for d in v.days(s, full):
                x, y = v.x(s, d, "r_day"), v.y(s, d, "vshare")
                if x is not None and y is not None:
                    rows.append((s, d, y, [abs(x)]))
        r = fe_ols(rows, 1)
        vol_ok = bool(r and r[1][0] > Z05)
        res["P3_timing"] = bool(diff_ok and tp is not None and tp > Z05
                                and tm is not None and abs(tm) < 2
                                and vol_ok)
        rows = []
        for s in PRIMARY:
            for d in v.days(s, full):
                yr = int(d[:4])
                if not (yr <= 2009 or yr >= 2017):
                    continue
                x, y = v.x(s, d, "r_day"), v.y(s, d, "r_close")
                if x is not None and y is not None:
                    rows.append((s, d, y, [x, x * (1.0 if yr >= 2017 else 0.0)]))
        r = fe_ols(rows, 2)
        res["P5_era"] = bool(r and r[1][1] > Z05)
        # r_c2 and r_next are both target-window quantities: in a
        # permuted view both are read at perm(d)
        rows = []
        for s in PRIMARY:
            for d in v.days(s, full):
                a_, b_ = v.y(s, d, "r_c2"), v.y(s, d, "r_next")
                if a_ is not None and b_ is not None:
                    rows.append((s, d, b_, [a_]))
        r = fe_ols(rows, 1)
        res["P6_pressure"] = bool(r and -r[1][0] > Z05)
    elif mech == "B1":
        for w in ("P1", "P2"):
            r = b1(v, SP + NDX, w, full)
            res[w] = bool(r and r["t"] > Z05)
    elif mech == "D1":
        rows = []
        for s in PRIMARY:
            for d in v.days(s, full):
                x, q, y = v.x(s, d, "dsig"), v.x(s, d, "q_dsig"), v.y(s, d, "r_close")
                if None not in (x, q, y) and x != 0:
                    rows.append((s, d, -y * (1 if x > 0 else -1), [float(q)]))
        r = fe_ols(rows, 1)
        res["P1_dose"] = bool(r and r[1][0] > Z05)
        rows = []
        for s in PRIMARY:
            for d in v.days(s, full):
                x1, x2, y = v.x(s, d, "r_day"), v.x(s, d, "dsig"), v.y(s, d, "r_close")
                if None not in (x1, x2, y):
                    rows.append((s, d, y, [x1, x2]))
        r = fe_ols(rows, 2)
        res["P2_incremental"] = bool(r and -r[1][1] > Z05)
        tp = _pool(v, PRIMARY, full, "dsig", "y4", sign=-1.0)
        res["P4_persistence"] = bool(tp is not None and tp > Z05)
    elif mech == "H2":
        ts = []
        for s in PRIMARY:
            ev_q, ev_o = [], []
            for d in v.days(s, full):
                y = v.y(s, d, "y4")
                if y is None or not v.x(s, d, "me_a"):
                    continue
                (ev_q if v.x(s, d, "quarter_month") else ev_o).append(-y)
            r = two_sample_t(ev_q, ev_o)
            if r:
                ts.append(r[1])
        res["P1_quarter"] = bool(ts and sum(ts) / math.sqrt(len(ts)) > Z05)
        ts = []
        for s in PRIMARY:
            ev, al = [], []
            for d in v.days(s, full):
                y = v.y(s, d, "r_close")
                if y is None:
                    continue
                al.append(y)
                if v.x(s, d, "me_a"):
                    ev.append(y)
            r = excess_t(ev, al)
            if r:
                ts.append(-r[1])
        res["P2_close"] = bool(ts and sum(ts) / math.sqrt(len(ts)) > Z05)
        ok = True
        for s in ("GC.F", "SI.F"):
            for w in ("a", "b"):
                r = h2(v, s, w, full)
                if r and r["t"] >= 2:
                    ok = False
        res["P3_control"] = ok
    elif mech == "I1":
        ts = []
        for s in PRIMARY:
            q, o = [], []
            for d in v.days(s, full):
                y = v.y(s, d, "range")
                if y is None or not v.x(s, d, "pin"):
                    continue
                (q if v.x(s, d, "quarter_month") else o).append(-y)
            r = two_sample_t(q, o)
            if r:
                ts.append(r[1])
        res["P1_quarterly"] = bool(ts and sum(ts) / math.sqrt(len(ts)) > Z05)
        ok = True
        for s in ("GC.F", "SI.F"):
            for w in ("a", "b"):
                r = i1(v, s, w, full)
                if r and r["t"] >= 2:
                    ok = False
        res["P2_control"] = ok
    elif mech == "F1":
        ts = []
        for s in PRIMARY:
            big, one = [], []
            for d in v.days(s, full):
                x, y = v.x(s, d, "net_flip"), v.y(s, d, "r_cc")
                if x is None or y is None or x == 0:
                    continue
                (big if abs(x) >= 2 else one).append(y * (1 if x > 0 else -1))
            r = two_sample_t(big, one)
            if r:
                ts.append(r[1])
        res["P1_dose"] = bool(ts and sum(ts) / math.sqrt(len(ts)) > Z05)
        ts = [f1(v, s, full) for s in ("GC.F", "SI.F")]
        res["P2_transfer"] = all(r and r["t"] > Z05 for r in ts)
    elif mech == "H1":
        res["P1_quarter"] = False   # AMENDMENT_1 D10: cannot reach two
    return res


def controls_ok(v, mech, cache):
    full = ("discovery", "validation", "holdout")
    if mech == "A1":
        rs = [a1(v, s, full) for s in CONTROLS]
    elif mech == "B1":
        rs = [b1(v, (s,), w, full) for s in ("GC.F", "SI.F")
              for w in ("P1", "P2")]
    elif mech == "D1":
        rs = [d1(v, s, full) for s in ("GC.F", "SI.F", "TLT")]
    elif mech == "H2":
        rs = [h2(v, s, w, full) for s in ("GC.F", "SI.F") for w in ("a", "b")]
    elif mech == "I1":
        rs = [i1(v, s, w, full) for s in ("GC.F", "SI.F") for w in ("a", "b")]
    elif mech == "F1":
        rs = [f1(v, s, full, xvar="net_flip_lag5") for s in PRIMARY]
    else:
        rs = [h1(v, "GLD", "TLT", full, cache)]
    return all(r is None or r["t"] < 2 for r in rs), rs


def transfer_ok(v, mech, cell, cache):
    vh = ("validation", "holdout")
    if mech == "A1":
        rs = [a1(v, s, vh) for s in TRANSFER]
    elif mech == "D1":
        rs = [d1(v, s, vh) for s in TRANSFER]
    elif mech == "B1":
        nm, w = cell.split(":")
        other = NDX if nm == "SP" else SP
        rs = [b1(v, other, w, vh)]
    elif mech == "H2":
        w = cell.split(":")[1]
        rs = [h2(v, s, w, vh) for s in TRANSFER]
    elif mech == "I1":
        w = cell.split(":")[1]
        rs = [i1(v, s, w, vh) for s in TRANSFER]
    elif mech == "F1":
        rs = [f1(v, s, vh) for s in ("GC.F", "SI.F")]
    else:
        other = "QQQ" if cell.startswith("SPY") else "SPY"
        rs = [h1(v, other, "TLT", vh, cache)]
    ts = [r["t"] for r in rs if r]
    return bool(ts) and sum(ts) / len(ts) > 0, ts


def cost_bp(sym, spreads):
    sp = spreads.get(sym)
    return (sp if sp is not None else 0.5) + COMMISSION_BP.get(sym, 0.0)


def friction(v, mech, cell, spreads):
    """Conditional mean (bp) in the predicted direction on the cell's
    strong-signal subset vs one measured round trip. -> (ok, mean, cost)."""
    full = ("discovery", "validation", "holdout")
    vals, costs = [], []
    if mech in ("A1", "D1"):
        syms = [cell]
    elif mech == "B1":
        syms = list(SP if cell.startswith("SP") else NDX)
    else:
        syms = [cell.split(":")[0].split("-")[0]]
    for s in syms:
        c = cost_bp(s, spreads)
        for d in v.days(s, full):
            if mech == "A1":
                x, q, y = v.x(s, d, "r_day"), v.x(s, d, "q_abs"), v.y(s, d, "r_close")
                if None in (x, q, y) or q < 3 or x == 0:
                    continue
                vals.append(1e4 * y * (1 if x > 0 else -1))
            elif mech == "D1":
                x, q, y = v.x(s, d, "dsig"), v.x(s, d, "q_dsig"), v.y(s, d, "r_close")
                if None in (x, q, y) or q < 4 or x == 0:
                    continue
                vals.append(-1e4 * y * (1 if x > 0 else -1))
            elif mech == "B1":
                x, y = v.x(s, d, "r_day"), v.y(s, d, "r_close")
                if x is None or y is None or x == 0:
                    continue
                if cell.endswith("P2") and x >= 0:
                    continue
                if cell.endswith("P1") and v.x(s, d, "cycle") != "after":
                    continue
                vals.append(1e4 * y * (1 if x > 0 else -1))
            elif mech == "H2":
                w = cell.split(":")[1]
                if not v.x(s, d, "me_a" if w == "a" else "me_b"):
                    continue
                y = v.y(s, d, "y4")
                if y is not None:
                    vals.append(1e4 * (-y if w == "a" else y))
            elif mech == "I1":
                if not cell.endswith("b") or not v.x(s, d, "exp_week"):
                    continue
                y = v.y(s, d, "y5")
                if y is not None:
                    vals.append(1e4 * y)
            elif mech == "F1":
                x, y = v.x(s, d, "net_flip"), v.y(s, d, "r_cc")
                if x and y is not None:
                    vals.append(1e4 * y * (1 if x > 0 else -1))
            else:
                return False, None, None
            costs.append(c)
    if not vals:
        return False, None, None
    m, cst = sum(vals) / len(vals), sum(costs) / len(costs)
    return (m > cst and m - 2 * cst > 0), m, cst


def resolution_ok(panel5, panel1, mech, cell):
    """ES/NQ cells recomputed on the 1-minute tape (common dates)."""
    s = cell.split(":")[0] if mech != "B1" else ("ES.F" if cell.startswith("SP") else "NQ.F")
    if s not in ("ES.F", "NQ.F") or mech not in ("A1", "B1", "D1"):
        return True, None
    common = {r["day"] for r in panel5[s]} & {r["day"] for r in panel1[s]}
    p5 = {s: [r for r in panel5[s] if r["day"] in common]}
    p1 = {s: [r for r in panel1[s] if r["day"] in common]}
    full = ("discovery", "validation", "holdout")
    v5, v1 = View(p5), View(p1)
    if mech == "A1":
        a, b = a1(v5, s, full), a1(v1, s, full)
    elif mech == "D1":
        a, b = d1(v5, s, full), d1(v1, s, full)
    else:
        w = cell.split(":")[1]
        a, b = b1(v5, (s,), w, full), b1(v1, (s,), w, full)
    if not a or not b:
        return False, (a, b)
    ok = (a["b"] * b["b"] > 0) and abs(b["b"]) >= 0.5 * abs(a["b"])
    return ok, (a["b"], b["b"])


def chain(v, panel5, panel1, thresholds, spreads, cache, skip_resolution=False):
    """Run all seven criteria. -> {mech: {...}}"""
    disc = family(v, ("discovery",), cache)
    val = family(v, ("validation",), cache)
    hold = family(v, ("holdout",), cache)
    out = {}
    for mech, cells in disc.items():
        thr = thresholds[mech]
        preds = predictions(v, mech, cache)
        c3 = sum(preds.values()) >= 2
        c4, _ = controls_ok(v, mech, cache)
        best = None
        for cell, r in cells.items():
            if not r or r["t"] <= thr:
                continue
            rv, rh = val[mech].get(cell), hold[mech].get(cell)
            c2 = bool(rv and rv["t"] >= 1 and rh and rh["t"] > 0)
            c5, _fm, _fc = friction(v, mech, cell, spreads)
            c6, _ = transfer_ok(v, mech, cell, cache)
            c7 = True if skip_resolution else resolution_ok(panel5, panel1, mech, cell)[0]
            crit = {"1": True, "2": c2, "3": c3, "4": c4, "5": c5,
                    "6": c6, "7": c7}
            score = sum(crit.values())
            if best is None or score > best["score"]:
                best = {"cell": cell, "crit": crit, "score": score}
        if best is None:
            verdict = "FAIL"
        elif all(best["crit"].values()):
            verdict = "PASS"
        elif best["crit"]["2"] and sum(best["crit"][k] for k in "34567") >= 4:
            verdict = "WEAK PASS"
        else:
            verdict = "FAIL"
        out[mech] = {"verdict": verdict, "best": best, "preds": preds,
                     "c3": c3, "c4": c4}
    return out, disc, val, hold


def null_maxima(panel, n, seed, cache):
    rng = random.Random(seed)
    alld = sorted({r["day"] for rows in panel.values() for r in rows})
    out = []
    for _ in range(n):
        perms = make_perms(alld, rng)
        v = View(panel, perms)
        out.append(maxima(family(v, ("discovery",), cache)))
    return out
