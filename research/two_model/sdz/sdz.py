"""SDZ engine — 15-min supply/demand rejection -> revisit -> breakout (frozen in SDZ_PREREG.md).

Supply zones are handled by mirroring prices (x -> -x), so one demand-zone engine covers both directions:
in mirrored coordinates every zone is a "demand" zone and every failure is a breakdown.
All functions are causal: a value at minute k uses only 1-min bars <= k (15-min bars only once completed).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

TICK = 0.25
NBAR = 390
DISP_K, WMIN, WMAX = 1.5, 0.1, 1.0
REB_WINDOW, REB_MIN_BARS, REVISIT_BAND, LH_PULLBACK = 120, 5, 0.25, 0.25
NO_REB, SWING_ZONE_W = 0.25, 0.3
COMM, COMM_STRESS = 4.50 / 20, 5.50 / 20


# ------------------------------------------------------------------ bars & ATR
def bars15(O, H, L, C):
    """(S, 26) 15-min OHLC from (S, 390) 1-min arrays."""
    S = O.shape[0]
    r = lambda a: a.reshape(S, 26, 15)
    return r(O)[:, :, 0], r(H).max(2), r(L).min(2), r(C)[:, :, -1]


def atr15_by_minute(O, H, L, C, n=20):
    """ATR of the 20 most recently COMPLETED 15-min bars, for every 1-min bar close (S, 390)."""
    o, h, l, c = (a.ravel() for a in bars15(O, H, L, C))
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    cs = np.r_[0.0, np.cumsum(tr)]
    g = np.arange(len(tr))
    atr_bar = np.where(g + 1 >= n, (cs[g + 1] - cs[np.maximum(g + 1 - n, 0)]) / n, np.nan)  # after bar g closes
    S = O.shape[0]
    out = np.full((S, NBAR), np.nan)
    k = np.arange(NBAR)
    last_done = (k + 1) // 15 - 1                    # completed 15-min bar index within the session at minute k close
    for s in range(S):
        gi = s * 26 + last_done
        out[s] = np.where(gi >= 0, atr_bar[np.clip(gi, 0, None)], np.nan)
    return out, atr_bar.reshape(S, 26)


# ------------------------------------------------------------------ zones
@dataclass
class Zone:
    kind: str                # "demand" | "supply"
    lo: float
    hi: float
    s: int                   # creation session
    created_min: int         # minute index (1-min bar index) at which the zone first becomes usable
    atr: float
    disp_bar: int
    origin_bar: int
    source: str = "sd"       # "sd" (primary) | "swing" (control 3)
    meta: dict = field(default_factory=dict)


def zones_in_session(s, o15, h15, l15, c15, atr_bar_prev):
    """Displacement-origin zones created during session s. atr_bar_prev[j] = ATR known before bar j."""
    out = []
    for j in range(1, 26):
        a = atr_bar_prev[j]
        if not np.isfinite(a) or a <= 0:
            continue
        body = c15[j] - o15[j]
        if abs(body) < DISP_K * a:
            continue
        kind = "demand" if body > 0 else "supply"
        cand = [i for i in (j - 1, j - 2, j - 3) if i >= 0]
        opp = [i for i in cand if (c15[i] < o15[i] if kind == "demand" else c15[i] > o15[i])]
        i = opp[0] if opp else j - 1
        lo, hi = l15[i], h15[i]
        w = hi - lo
        if not (WMIN * a <= w <= WMAX * a):
            continue
        out.append(Zone(kind, float(lo), float(hi), s, 15 * j + 15, float(a), j, i))
    return out


def swing_levels_in_session(s, h15, l15, atr_bar_prev):
    """Control 3: confirmed 15-min fractal swing lows/highs (2 bars each side), usable after bar j+2 closes."""
    out = []
    for j in range(2, 24):
        a = atr_bar_prev[min(j + 2, 25)]
        if not np.isfinite(a):
            continue
        if l15[j] < l15[j - 2:j].min() and l15[j] < l15[j + 1:j + 3].min():
            out.append(Zone("demand", float(l15[j]), float(l15[j] + SWING_ZONE_W * a), s, 15 * (j + 2) + 15, float(a),
                            j, j, source="swing"))
        if h15[j] > h15[j - 2:j].max() and h15[j] > h15[j + 1:j + 3].max():
            out.append(Zone("supply", float(h15[j] - SWING_ZONE_W * a), float(h15[j]), s, 15 * (j + 2) + 15, float(a),
                            j, j, source="swing"))
    return out


# ------------------------------------------------------------------ sequence engine (demand coordinates)
def mirror(z: Zone, O, H, L, C):
    """Return (zl, zh, O, H, L, C) in demand coordinates for one session's 1-min arrays."""
    if z.kind == "demand":
        return z.lo, z.hi, O, H, L, C
    return -z.hi, -z.lo, -O, -L, -H, -C


def first(mask, start=0):
    idx = np.flatnonzero(mask[start:])
    return int(idx[0] + start) if len(idx) else -1


def swing_high_confirmed(H, i):
    return H[i] > H[i - 3:i].max() and H[i] > H[i + 1:i + 4].max()


def run_sequence(z: Zone, O, H, L, C, atr_min, start: int, R: float):
    """One zone in one session (demand coordinates). Returns a dict of event times/metrics (minutes; -1 = none)."""
    zl, zh, O, H, L, C = mirror(z, O, H, L, C)
    n = len(C)
    ev = dict(A=-1, B=-1, Cv=-1, D_wick=-1, D_1m=-1, D_5m=-1, D_15m=-1, invalid_before_A=False, reb_class=None)
    close5 = np.zeros(n, bool); close5[4::5] = True
    close15 = np.zeros(n, bool); close15[14::15] = True
    # ---- invalidation by a completed 15-min close below the zone before interaction
    ka = -1
    for k in range(max(start, 1), n):
        if close15[k] and C[k] < zl and k >= start:
            ev["invalid_before_A"] = True
            return ev
        if L[k] <= zh and C[k - 1] > zh:
            ka = k
            break
    if ka < 0:
        return ev
    a = atr_min[ka]
    if not np.isfinite(a) or a <= 0:
        return ev
    ev.update(A=ka, atr=float(a))
    pre = slice(max(0, ka - 60), ka)
    ev["approach_atr"] = float((H[pre].max() - zh) / a) if ka > 0 else np.nan
    ev["prior60_ret_atr"] = float((C[ka - 1] - C[max(0, ka - 61)]) / a)        # >0 = approaching from a rally? (demand coords)
    # ---- rebound
    end = min(n - 1, ka + REB_WINDOW)
    brk5 = first(close5 & (C < zl), ka)
    reb_lim = end if brk5 < 0 else min(end, brk5)
    ev["max_exc_120_atr"] = float((H[ka:reb_lim + 1].max() - zh) / a)
    kb = -1
    for k in range(ka + REB_MIN_BARS, reb_lim + 1):
        if C[k] >= zh + R * a and (brk5 < 0 or k < brk5):
            kb = k
            break
    exc = ev["max_exc_120_atr"]
    ev["reb_class"] = "meaningful" if kb >= 0 else ("none" if exc < NO_REB else "small")
    ev["B"] = kb
    if kb < 0:
        # controls 1/2/4: breaks measured from A (no rejection-and-rebound sequence)
        _breaks(ev, zl, zh, H, L, C, close5, close15, ka)
        ev["direct_break"] = ev["reb_class"] == "none" and ev["D_5m"] >= 0
        return ev
    # ---- rebound metrics, revisit
    kc = first(L <= zh + REVISIT_BAND * a, kb + 1)
    upto = kc if kc >= 0 else n
    seg = H[ka:upto]
    t1 = int(ka + np.argmax(seg))
    H1 = float(seg.max())
    ev.update(Cv=kc, reb_max_atr=float((H1 - zh) / a), reb_high_min=t1, reb_duration=t1 - ka,
              reb_speed=float((H1 - zh) / a / max(t1 - ka, 1)),
              new_swing_high=bool(ka > 0 and H1 > H[max(0, ka - 60):ka].max()))
    if kc < 0:
        return ev
    ev["return_speed"] = float((H1 - zh) / a / max(kc - t1, 1))
    lh = False
    for i in range(t1 + 1, kc - 2):
        if i + 3 > kc or i - 3 < 0 or i + 4 > n:
            continue
        if swing_high_confirmed(H, i) and H[i] < H1 - TICK and L[t1:i + 1].min() <= H1 - LH_PULLBACK * a:
            lh = True
            break
    ev["lower_high"] = lh
    _breaks(ev, zl, zh, H, L, C, close5, close15, kc)
    return ev


def _breaks(ev, zl, zh, H, L, C, close5, close15, frm):
    ev["D_wick"] = first(L < zl - TICK, frm)
    ev["D_1m"] = first(C < zl, frm)
    ev["D_5m"] = first(close5 & (C < zl), frm)
    ev["D_15m"] = first(close15 & (C < zl), frm)


# ------------------------------------------------------------------ continuation & trades (demand coords: profit = falling price)
def continuation(z: Zone, O, H, L, C, kd, a):
    zl, zh, O, H, L, C = mirror(z, O, H, L, C)
    n = len(C)
    if kd + 1 >= n:
        return None
    e = O[kd + 1]
    out = dict(entry_ref=float(e))
    for h in (15, 30, 60, 120):
        j = kd + h
        out[f"ret{h}_pts"] = float(e - C[j]) if j < n else np.nan
        out[f"ret{h}_atr"] = out[f"ret{h}_pts"] / a if j < n else np.nan
    out["ret_close_pts"] = float(e - C[-1]); out["ret_close_atr"] = out["ret_close_pts"] / a
    w = slice(kd + 1, min(n, kd + 61))
    out["mfe60_atr"] = float((e - L[w].min()) / a); out["mae60_atr"] = float((H[w].max() - e) / a)
    w2 = slice(kd + 1, n)
    out["mfe_close_atr"] = float((e - L[w2].min()) / a); out["mae_close_atr"] = float((H[w2].max() - e) / a)
    return out


def trade(z: Zone, O, H, L, C, k_sig, rule, stress=False):
    """Short (in demand coords) entered at the open of k_sig + 1. Returns dict or None."""
    zl, zh, O, H, L, C = mirror(z, O, H, L, C)
    k0 = k_sig + 1
    if k0 >= 385:
        return None
    slip = TICK * (2 if stress else 1)
    comm = COMM_STRESS if stress else COMM
    e = O[k0] - slip
    stop = zh + TICK if rule in ("T1", "T3") else None
    risk = (stop - e) if stop is not None else None
    if risk is not None and risk <= 0:
        return None
    tgt = e - 1.5 * risk if rule == "T1" else None
    t_exit = 385 if rule in ("T1", "T3") else min(k0 + 60, 385)
    for k in range(k0, t_exit):
        if stop is not None and H[k] >= stop:
            x = max(O[k], stop) + slip
            return _res(e, x, comm, k, "stop", risk)
        if tgt is not None and L[k] <= tgt - TICK:
            return _res(e, tgt, comm, k, "target", risk)
    return _res(e, O[t_exit] + slip, comm, t_exit, "time", risk)


def _res(e, x, comm, k, why, risk):
    net = e - x - comm
    return dict(entry=float(e), exit=float(x), net_pts=float(net), exit_min=int(k), reason=why,
                risk_pts=float(risk) if risk else np.nan, net_R=float(net / risk) if risk else np.nan)
