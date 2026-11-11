"""ONZ engine — overnight, multi-day supply/demand zone study (frozen in ONZ_PREREG.md).

Zone      = the complete 15-min consolidation base that immediately precedes a displacement bar.
Sequence  = touch (A) -> meaningful rebound (B) -> return (C) -> first confirmed break (D1)
            -> [failed break (F1) -> second confirmed break (D2)] / [retest confirmation (P3)].
Supply zones are handled by mirroring prices (x -> -x): in mirrored coordinates every zone is a demand zone and
every failure is a breakdown, so one engine covers both directions.
Everything is causal: a value stamped at minute n uses only 1-min bars <= n and 15-min bars completed by n.
Indices are GLOBAL minutes on the trading-time grid of onz_data (1,380 per trading day, sessions concatenated).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from onz_data import NB, NS, RTH0, RTH1, Grid

TICK = 0.25
LIFE = 5 * NS                                    # active life of a zone: five trading days
K_D = 1.25                                       # displacement body, in U (set by the outcome-blind rule, prereg §3)
W_MIN, W_MAX = 0.1, 1.5                          # base height limits, in U
N_MIN, N_MAX = 2, 8                              # base length limits, in 15-min bars
OVERLAP = 0.5                                    # a new zone overlapping a live same-kind zone by more than this is dropped
R_REB, NO_REB, REB_MIN_BARS, REVISIT_BAND = 1.0, 0.25, 5, 0.25
W_FAIL = W_SECOND = W_CONFIRM = NS               # tracking windows after the first confirmed break: one trading day each
MAX_HOLD, TGT_R = NS, 1.5                        # maximum holding time (one trading day) and target multiple
HORIZONS = (15, 30, 60, 120, 240, 1380)
EXC_H = (60, 240, 1380)
COMM, COMM_STRESS = 4.50 / 20, 5.50 / 20         # round-trip commission in NQ points


# ------------------------------------------------------------------ context
class View:
    """Price arrays in demand coordinates (sign=+1) or mirrored for supply zones (sign=-1)."""

    def __init__(self, g: Grid, sign: int):
        self.sign = sign
        if sign > 0:
            self.O, self.H, self.L, self.C, self.h15 = g.O, g.H, g.L, g.C, g.h15
        else:
            self.O, self.H, self.L, self.C, self.h15 = -g.O, -g.L, -g.H, -g.C, -g.l15


class Ctx:
    def __init__(self, g: Grid):
        self.g = g
        N = len(g.C)
        n = np.arange(N)
        self.N = N
        self.is15 = (n % 15) == 14
        self.is5 = (n % 5) == 4
        self.slot = n % NS
        self.rth = (self.slot >= RTH0) & (self.slot < RTH1)
        idx = np.where(g.T, n, N)
        self.nxt = np.r_[np.minimum.accumulate(idx[::-1])[::-1], N]      # first traded minute at or after n (N = none)
        self.views = {1: View(g, 1), -1: View(g, -1)}
        self.seg_of_min = np.repeat(g.seg, NS)

    def next_real(self, n: int, end: int) -> int:
        """First minute with a trade in [n, end], or -1."""
        if n > end or n >= self.N:
            return -1
        m = int(self.nxt[n])
        return m if m <= end else -1


def first(mask: np.ndarray, start: int) -> int:
    idx = np.flatnonzero(mask)
    return int(idx[0] + start) if idx.size else -1


# ------------------------------------------------------------------ zones
@dataclass
class Zone:
    kind: str                # "demand" | "supply"
    lo: float
    hi: float
    n_create: int            # global minute at which the displacement bar closes (zone usable from n_create + 1)
    n_expire: int            # last minute of the active life (five trading days, capped at the segment end)
    seg_end: int             # last minute of the contract segment
    u: float                 # volatility unit known before the displacement bar opened
    base_n: int              # number of 15-min bars in the base
    disp_body_u: float
    width_u: float


def detect_zones(g: Grid, k_d: float = None) -> list[Zone]:
    """All base-then-displacement zones, in creation order. Uses 15-min bars completed by the creation minute."""
    k_d = K_D if k_d is None else k_d
    out = []
    for s, (a, b) in sorted(g.seg_bounds().items()):
        for jb in range(a // 15, b // 15 + 1):
            j = jb % NB
            if j < N_MIN or not g.t15[jb]:
                continue
            u = g.U[jb * 15 - 1]                              # known before this bar opens
            if not np.isfinite(u) or u <= 0:
                continue
            body = g.c15[jb] - g.o15[jb]
            if abs(body) < k_d * u:
                continue
            lo, hi, n = np.inf, -np.inf, 0
            for i in range(jb - 1, jb - 1 - min(N_MAX, j), -1):   # extend the base backward inside the session
                if not g.t15[i]:
                    break
                nlo, nhi = min(lo, g.l15[i]), max(hi, g.h15[i])
                if nhi - nlo > W_MAX * u:
                    break
                lo, hi, n = nlo, nhi, n + 1
            if n < N_MIN or hi - lo < W_MIN * u:
                continue
            if body > 0 and g.c15[jb] > hi:
                kind = "demand"
            elif body < 0 and g.c15[jb] < lo:
                kind = "supply"
            else:
                continue                                      # the displacement must close beyond the base
            nc = jb * 15 + 14
            out.append(Zone(kind, float(lo), float(hi), nc, min(nc + LIFE, b), b, float(u), n,
                            float(abs(body) / u), float((hi - lo) / u)))
    return out


def overlaps(z: Zone, o: Zone) -> bool:
    ov = min(z.hi, o.hi) - max(z.lo, o.lo)
    return ov > OVERLAP * min(z.hi - z.lo, o.hi - o.lo)


# ------------------------------------------------------------------ sequence (demand coordinates)
def lower_highs(v: View, n_h1: int, h1: float, n_ref: int) -> tuple[int, int]:
    """Confirmed 15-min swing highs (2 bars each side) after the rebound-high bar, confirmed by minute n_ref.
    Returns (count, count of successively lower ones). The swing at bar i is known when bar i + 2 has closed."""
    b0 = n_h1 // 15 + 1
    b1 = (n_ref - 14) // 15 - 2                               # last bar whose confirmation bar closed by n_ref
    cnt = desc = 0
    prev = h1
    h = v.h15
    for i in range(max(b0, 2), b1 + 1):
        if h[i] > max(h[i - 2], h[i - 1]) and h[i] > max(h[i + 1], h[i + 2]) and h[i] < h1 - TICK:
            cnt += 1
            if h[i] < prev:
                desc += 1
                prev = h[i]
    return cnt, desc


def run_sequence(z: Zone, cx: Ctx, r: float = None) -> dict:
    """One zone, first interaction only. Returns event minutes (-1 = none) and causal metrics."""
    r = R_REB if r is None else r
    g = cx.g
    sign = 1 if z.kind == "demand" else -1
    v = cx.views[sign]
    lo, hi = (z.lo, z.hi) if sign > 0 else (-z.hi, -z.lo)
    ev = dict(A=-1, B=-1, Cv=-1, D_wick=-1, D_1m=-1, D_5m=-1, D1=-1, F1=-1, Rin=-1, D2=-1, P3=-1,
              reb_class=None, death=z.n_expire)
    a0, a1 = z.n_create + 1, z.n_expire
    if a0 > a1:
        return ev
    # ---- A: first minute trading into the zone after closing outside it
    n_a = first((v.L[a0:a1 + 1] <= hi) & (v.C[a0 - 1:a1] > hi), a0)
    if n_a < 0:
        return ev
    u = g.U[n_a]
    if not np.isfinite(u) or u <= 0:
        return ev
    ev.update(A=n_a, u=float(u))
    pre = slice(max(z.n_create + 1, n_a - 60), n_a)
    ev["approach_u"] = float((v.H[pre].max() - hi) / u) if n_a > z.n_create + 1 else 0.0
    ev["depart_u"] = float((v.H[z.n_create + 1:n_a + 1].max() - hi) / u)      # how far price left the zone before A
    k0 = n_a - 240
    ev["prior240_ret_u"] = float((v.C[n_a - 1] - v.C[k0]) / u) if k0 >= 0 and cx.seg_of_min[k0] == cx.seg_of_min[n_a] else np.nan
    # ---- the zone's structural end: first completed 15-min close beyond the far boundary (invalidation or D1)
    x15 = first(cx.is15[n_a:a1 + 1] & (v.C[n_a:a1 + 1] < lo), n_a)
    ev["death"] = x15 if x15 >= 0 else a1
    top = x15 if x15 >= 0 else a1
    ev["max_exc_u"] = float((v.H[n_a:top + 1].max() - hi) / u)
    # ---- B: meaningful rebound, on a 1-min close, while the zone is still valid
    b_end = (x15 - 1) if x15 >= 0 else a1
    n_b = first(v.C[n_a + REB_MIN_BARS:b_end + 1] >= hi + r * u, n_a + REB_MIN_BARS) if b_end >= n_a + REB_MIN_BARS else -1
    ev["B"] = n_b
    if n_b < 0:
        if x15 >= 0:                                          # broken with no meaningful rebound: ordinary zone break
            ev["reb_class"] = "none" if ev["max_exc_u"] < NO_REB else "small"
            ev["X"] = x15
        else:
            ev["reb_class"] = "unresolved"
        return ev
    ev["reb_class"] = "meaningful"
    # ---- C: return to the zone; rebound metrics are measured up to C (or to the end of life)
    n_c = first(v.L[n_b + 1:a1 + 1] <= hi + REVISIT_BAND * u, n_b + 1)
    upto = n_c if n_c >= 0 else a1 + 1
    seg = v.H[n_a:upto]
    n_h1 = int(n_a + np.argmax(seg))
    h1 = float(seg.max())
    ev.update(Cv=n_c, reb_max_u=float((h1 - hi) / u), reb_high_min=n_h1, reb_dur=n_h1 - n_a, a_to_b=n_b - n_a,
              new_high=bool(h1 > v.H[max(z.n_create + 1, n_a - 60):n_a].max()) if n_a > z.n_create + 1 else False)
    if n_c < 0:
        return ev
    ev["ret_dur"] = n_c - n_h1
    ev["lh_c"], ev["lh_c_desc"] = lower_highs(v, n_h1, h1, n_c)
    # ---- breaks after the return (four definitions; the 15-min close is primary and equals x15)
    w = slice(n_c, a1 + 1)
    ev["D_wick"] = first(v.L[w] < lo - TICK, n_c)
    ev["D_1m"] = first(v.C[w] < lo, n_c)
    ev["D_5m"] = first(cx.is5[w] & (v.C[w] < lo), n_c)
    ev["D1"] = x15
    if x15 < 0:
        return ev
    d1 = x15
    ev["lh_d"], ev["lh_d_desc"] = lower_highs(v, n_h1, h1, d1)
    # ---- after the first confirmed break: failure, second break, retest confirmation (fixed windows, same segment)
    e1 = min(d1 + W_FAIL, z.seg_end)
    f1 = first(cx.is15[d1 + 1:e1 + 1] & (v.C[d1 + 1:e1 + 1] > hi), d1 + 1)
    ev["F1"] = f1
    ev["Rin"] = first(cx.is15[d1 + 1:e1 + 1] & (v.C[d1 + 1:e1 + 1] >= lo), d1 + 1)
    if f1 >= 0:
        e2 = min(f1 + W_SECOND, z.seg_end)
        ev["D2"] = first(cx.is15[f1 + 1:e2 + 1] & (v.C[f1 + 1:e2 + 1] < lo), f1 + 1)
    e3 = min(d1 + W_CONFIRM, z.seg_end)
    if f1 >= 0:
        e3 = min(e3, f1 - 1)
    if e3 > d1:
        hh = np.maximum.accumulate(v.H[d1 + 1:e3 + 1])
        ev["P3"] = first(cx.is15[d1 + 1:e3 + 1] & (v.C[d1 + 1:e3 + 1] < lo) & (hh >= lo), d1 + 1)
    return ev


# ------------------------------------------------------------------ continuation and trades (demand coords: profit = falling price)
def continuation(z: Zone, cx: Ctx, n_sig: int) -> dict | None:
    """Forward moves in the break direction after a signal bar closing at n_sig. Entry reference = next traded open."""
    g = cx.g
    v = cx.views[1 if z.kind == "demand" else -1]
    n_e = cx.next_real(n_sig + 1, z.seg_end)
    u = g.U[n_sig]
    if n_e < 0 or not np.isfinite(u) or u <= 0:
        return None
    e = v.O[n_e]
    out = dict(n_entry=n_e, entry_delay=n_e - n_sig, u_sig=float(u), entry_ref=float(e * v.sign))
    for h in HORIZONS:
        k = n_sig + h
        ok = k <= z.seg_end and k >= n_e
        out[f"ret{h}_u"] = float((e - v.C[k]) / u) if ok else np.nan
    for h in EXC_H:
        k = n_sig + h
        ok = k <= z.seg_end and k >= n_e
        out[f"mfe{h}_u"] = float((e - v.L[n_e:k + 1].min()) / u) if ok else np.nan
        out[f"mae{h}_u"] = float((v.H[n_e:k + 1].max() - e) / u) if ok else np.nan
    return out


def trade(cx: Ctx, sign: int, n_sig: int, stop: float, seg_end: int, tgt_r: float | None = TGT_R,
          max_hold: int = MAX_HOLD, stress: bool = False) -> dict | None:
    """Short in demand coordinates, entered at the next traded 1-min open after the signal bar. `stop` is a price in
    demand coordinates. Stop is checked before the target inside a bar; a bar opening beyond the stop fills at its open."""
    g = cx.g
    v = cx.views[sign]
    n_e = cx.next_real(n_sig + 1, seg_end)
    if n_e < 0:
        return None
    slip = TICK * (2 if stress else 1)
    comm = COMM_STRESS if stress else COMM
    e = v.O[n_e] - slip
    risk = stop - e
    if risk <= 0:
        return None
    tgt = e - tgt_r * risk if tgt_r else None
    n_time = n_e + max_hold
    n_x = cx.next_real(n_time, seg_end) if n_time <= seg_end else -1
    last = (n_x - 1) if n_x >= 0 else seg_end                 # bars on which stop/target can still fill
    T = g.T[n_e:last + 1]
    ks = np.flatnonzero(T & (v.H[n_e:last + 1] >= stop))
    kt = np.flatnonzero(T & (v.L[n_e:last + 1] <= tgt - TICK)) if tgt is not None else np.array([], int)
    k_s = int(ks[0]) if ks.size else None
    k_t = int(kt[0]) if kt.size else None
    if k_s is not None and (k_t is None or k_s <= k_t):
        k = n_e + k_s
        return _res(e, max(v.O[k], stop) + slip, comm, n_e, k, "stop", risk)
    if k_t is not None:
        return _res(e, tgt, comm, n_e, n_e + k_t, "target", risk)
    if n_x >= 0:
        return _res(e, v.O[n_x] + slip, comm, n_e, n_x, "time", risk)
    real = np.flatnonzero(g.T[n_e:seg_end + 1])              # segment ends first: exit on its last traded minute
    k = n_e + int(real[-1])
    return _res(e, v.C[k] + slip, comm, n_e, k, "segment_end", risk)


def _res(e, x, comm, n_e, n_x, why, risk):
    net = e - x - comm
    return dict(entry=float(e), exit=float(x), net_pts=float(net), n_entry=int(n_e), n_exit=int(n_x), reason=why,
                risk_pts=float(risk), net_R=float(net / risk))


# ------------------------------------------------------------------ scan: zones in creation order, de-duplicated, with sequences
def scan(cx: Ctx, k_d: float = None, r: float = None) -> list[tuple[Zone, dict]]:
    """A new zone is dropped when it overlaps (by more than OVERLAP of the smaller height) a same-kind zone that is
    still on the chart at its creation. A zone leaves the chart at its first completed 15-min close beyond the far
    boundary, or at expiry. Only information available at the new zone's creation is used."""
    live, out = [], []
    for z in detect_zones(cx.g, k_d):
        live = [(o, d) for o, d in live if d > z.n_create]
        if any(o.kind == z.kind and o.seg_end == z.seg_end and overlaps(z, o) for o, _ in live):
            continue
        ev = run_sequence(z, cx, r)
        live.append((z, ev["death"]))
        out.append((z, ev))
    return out
