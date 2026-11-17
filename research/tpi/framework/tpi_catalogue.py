"""TPI Stage I event logic (frozen: STAGE_I_DEFINITIONS.md). Pure functions on one RTH session's 1-minute arrays.

Causal: every row is computed from bars at or before its event bar. Nothing here computes a forward return, an
order-flow footprint or a P&L.
"""
from __future__ import annotations

import numpy as np

TICK = 0.25
ARM_U30 = 0.5
ACC_K, FAIL_WIN, LOST_WIN, RECLAIM_WIN = 5, 30, 60, 60
DISP_U1, DISP_MAXBARS, DISP_Q, REJ_FRAC, REJ_WIN = 3.0, 3, 0.25, 0.5, 10
OR_BARS, SWING_BAR, SWING_K = 30, 15, 2
VA_FRAC = 0.70
U_LOOKBACK = 20
N_RTH = 390
PRECEDENCE = ["PD", "ON", "VA", "OR30", "SWING", "SESSION"]
TRAP_TYPES = {"FAILED_BREAKOUT", "FAILED_ACCEPTANCE", "RECLAIM", "RAPID_REJECTION"}


# ---------------------------------------------------------------- value area (verbatim copy of engine._value_area)
def _value_area(counts: np.ndarray, lo: float, frac: float = 0.70) -> tuple[float, float, float]:
    n = len(counts)
    total = counts.sum()
    mid = (n - 1) / 2
    mx = counts.max()
    cand = np.flatnonzero(counts == mx)
    p = int(cand[np.argmin(np.abs(cand - mid))])
    a, b = p, p
    acc = counts[p]
    while acc < frac * total and (a > 0 or b < n - 1):
        up = counts[b + 1:b + 3].sum() if b < n - 1 else -1.0
        dn = counts[max(a - 2, 0):a].sum() if a > 0 else -1.0
        if up >= dn:
            step = min(2, n - 1 - b)
            acc += counts[b + 1:b + 1 + step].sum()
            b += step
        else:
            step = min(2, a)
            acc += counts[a - step:a].sum()
            a -= step
    return lo + p * TICK, lo + b * TICK, lo + a * TICK


def value_area_close(c: np.ndarray, v: np.ndarray):
    """(POC, VAH, VAL) from 1m volume at the 1m close price (frozen §3)."""
    ok = np.isfinite(c) & np.isfinite(v) & (v > 0)
    if ok.sum() < 2:
        return np.nan, np.nan, np.nan
    px = np.rint(c[ok] / TICK).astype(np.int64)
    lo = px.min()
    counts = np.bincount(px - lo, weights=v[ok].astype(float))
    return _value_area(counts, lo * TICK, VA_FRAC)


# ---------------------------------------------------------------- volatility units
def session_ranges30(h, l):
    return [np.nanmax(h[i:i + 30]) - np.nanmin(l[i:i + 30]) for i in range(0, N_RTH, 30) if np.isfinite(h[i:i + 30]).any()]


def session_tr1(h, l, c):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.where(np.isfinite(pc), np.maximum(h, pc) - np.minimum(l, pc), h - l)
    return tr[np.isfinite(tr)]


# ---------------------------------------------------------------- level construction
def swing_levels(h, l):
    """Confirmed 15-minute pivots: list of (type, price, side, avail_idx, arm_from)."""
    nb = len(h) // SWING_BAR
    H = np.array([np.nanmax(h[j * SWING_BAR:(j + 1) * SWING_BAR]) if np.isfinite(h[j * SWING_BAR:(j + 1) * SWING_BAR]).any() else np.nan for j in range(nb)])
    Lw = np.array([np.nanmin(l[j * SWING_BAR:(j + 1) * SWING_BAR]) if np.isfinite(l[j * SWING_BAR:(j + 1) * SWING_BAR]).any() else np.nan for j in range(nb)])
    out = []
    for j in range(SWING_K, nb - SWING_K):
        nbrs = np.r_[j - SWING_K:j, j + 1:j + SWING_K + 1]
        avail = SWING_BAR * (j + SWING_K + 1)
        if avail >= len(h):
            continue
        if np.isfinite(H[j]) and np.all(np.isfinite(H[nbrs])) and np.all(H[j] > H[nbrs]):
            out.append(("SWING", float(H[j]), +1, avail, SWING_BAR * j, f"SWING_H@{j}"))
        if np.isfinite(Lw[j]) and np.all(np.isfinite(Lw[nbrs])) and np.all(Lw[j] < Lw[nbrs]):
            out.append(("SWING", float(Lw[j]), -1, avail, SWING_BAR * j, f"SWING_L@{j}"))
    return out


def session_levels(h, l, fixed):
    """fixed: dict with PD_H, PD_L, ON_H, ON_L, VAH, VAL (NaN when unavailable). Returns level tuples
    (type, price, side, avail_idx, arm_from, name); price None = dynamic SESSION level."""
    lv = []
    for t, name, side in (("PD", "PD_H", 1), ("PD", "PD_L", -1), ("ON", "ON_H", 1), ("ON", "ON_L", -1),
                          ("VA", "VAH", 1), ("VA", "VAL", -1)):
        p = fixed.get(name, np.nan)
        if p is not None and np.isfinite(p):
            lv.append((t, float(p), side, 0, 0, name))
    if np.isfinite(h[:OR_BARS]).any() and len(h) > OR_BARS:
        lv.append(("OR30", float(np.nanmax(h[:OR_BARS])), 1, OR_BARS, 0, "OR30_H"))
        lv.append(("OR30", float(np.nanmin(l[:OR_BARS])), -1, OR_BARS, 0, "OR30_L"))
    lv += swing_levels(h, l)
    lv.append(("SESSION", None, 1, 1, 0, "SESSION_H"))
    lv.append(("SESSION", None, -1, 1, 0, "SESSION_L"))
    return lv


# ---------------------------------------------------------------- helpers
def _frac_beyond(h, l, L, s):
    """Fraction of each bar's range beyond L (side s), uniform-in-range approximation."""
    rng = h - l
    if s == 1:
        f = np.where(rng > 0, (h - L) / np.where(rng > 0, rng, 1), (h > L).astype(float))
    else:
        f = np.where(rng > 0, (L - l) / np.where(rng > 0, rng, 1), (l < L).astype(float))
    return np.clip(np.nan_to_num(f), 0, 1)


def _vol_beyond(h, l, v, L, s, a, b):
    """(volume beyond L, vwap of beyond part) over bars a..b inclusive."""
    hh, ll, vv = h[a:b + 1], l[a:b + 1], np.nan_to_num(v[a:b + 1])
    f = _frac_beyond(hh, ll, L, s)
    w = vv * f
    if s == 1:
        mid = (np.maximum(ll, L) + hh) / 2
    else:
        mid = (np.minimum(hh, L) + ll) / 2
    tv = float(w.sum())
    return tv, (float((w * mid).sum() / tv) if tv > 0 else np.nan)


def touch_episodes(h, l, c, L, s, A, start, end):
    """Touch episodes of a fixed level over bars [start, end). Returns list of dicts first, last (touch bars)."""
    eps, cur = [], None
    for i in range(start, end):
        touch = (h[i] >= L - TICK) if s == 1 else (l[i] <= L + TICK)
        sep = (c[i] <= L - A) if s == 1 else (c[i] >= L + A)
        if touch:
            if cur is None:
                cur = dict(first=i, last=i)
                eps.append(cur)
            else:
                cur["last"] = i
        if sep and cur is not None and i > cur["last"]:
            cur = None
        elif sep and cur is not None and not touch:
            cur = None
    return eps


def reactions(l_or_h, eps, L, s, u30):
    """r_k between consecutive episodes (k = 1..len(eps)-1), in u30."""
    r = []
    for a, b in zip(eps[:-1], eps[1:]):
        seg = l_or_h[a["last"]:b["first"] + 1]
        r.append(float((L - np.nanmin(seg)) / u30) if s == 1 else float((np.nanmax(seg) - L) / u30))
    return r


# ---------------------------------------------------------------- breach-episode state machine
def scan_level(o, h, l, c, v, imp, lev, u30, u1):
    """All breach-episode rows for one level instance (frozen §4)."""
    typ, price, s, avail, arm_from, name = lev
    n = len(c)
    A = ARM_U30 * u30
    dyn = price is None
    runmax = None
    if dyn:
        hh = np.where(np.isfinite(h), h, -np.inf) if s == 1 else np.where(np.isfinite(l), -l, -np.inf)
        rm = np.maximum.accumulate(hh)
        runmax = np.r_[np.nan, np.where(np.isfinite(rm[:-1]), rm[:-1], np.nan)]
        runmax = runmax if s == 1 else -runmax

    def level_at(i):
        return runmax[i] if dyn else price

    beyond = (lambda x, L: x >= L + TICK) if s == 1 else (lambda x, L: x <= L - TICK)
    inside = (lambda x, L: x <= L - TICK) if s == 1 else (lambda x, L: x >= L + TICK)
    rows, armed, i, ep = [], False, arm_from, 0
    while i < n:
        L = level_at(i)
        if L is None or not np.isfinite(L) or not np.isfinite(c[i]):
            i += 1
            continue
        if not armed:
            if (c[i] <= L - A) if s == 1 else (c[i] >= L + A):
                armed = True
            i += 1
            continue
        if i < avail:
            i += 1
            continue
        br = (h[i] >= L + TICK) if s == 1 else (l[i] <= L - TICK)
        if not br:
            i += 1
            continue
        ep += 1
        ib = i
        base = dict(level_type=typ, level_name=name, level=float(L), side=s, episode=ep, breach_idx=ib)

        def emit(etype, j, **kw):
            r = dict(base, event_type=etype, event_idx=int(j), **kw)
            rows.append(r)
            return r

        run, out, j = 0, None, ib
        while j < n and j - ib <= FAIL_WIN:
            run = run + 1 if beyond(c[j], L) else 0
            if run >= ACC_K:
                out = ("ACCEPTANCE", j)
                break
            if inside(c[j], L):
                out = ("FAILED_BREAKOUT", j)
                break
            j += 1
        if out is None:
            if j >= n:
                emit("BREACH_CENSORED", n - 1)
                break
            emit("BREACH_UNRESOLVED", ib + FAIL_WIN)
            armed, i = False, ib + FAIL_WIN + 1
            continue
        if out[0] == "FAILED_BREAKOUT":
            emit("FAILED_BREAKOUT", out[1])
            armed, i = False, out[1] + 1
            continue
        ja = out[1]
        emit("ACCEPTANCE", ja)
        j, fail = ja + 1, None
        while j < n and j - ja <= LOST_WIN:
            if inside(c[j], L):
                fail = j
                break
            j += 1
        if fail is None:
            if j - ja <= LOST_WIN:
                emit("ACCEPTANCE_CENSORED", n - 1)
                break
            emit("ACCEPTANCE_HELD", ja + LOST_WIN)
            armed, i = False, ja + LOST_WIN + 1
            continue
        emit("FAILED_ACCEPTANCE", fail, accept_idx=ja)
        run, j, rec = 0, fail + 1, None
        while j < n and j - fail <= RECLAIM_WIN:
            run = run + 1 if beyond(c[j], L) else 0
            if run >= ACC_K:
                rec = j
                break
            j += 1
        if rec is not None:
            emit("RECLAIM", rec, accept_idx=ja, fail_idx=fail)
            i = rec + 1
        else:
            i = j
        armed = False
    # per-row fields (each from bars <= its event bar)
    for r in rows:
        L, je, ib = r["level"], r["event_idx"], r["breach_idx"]
        seg_h, seg_l = h[ib:je + 1], l[ib:je + 1]
        r["beyond_hi"] = float(np.nanmax(seg_h)) if s == 1 else float(L - TICK)
        r["beyond_lo"] = float(L + TICK) if s == 1 else float(np.nanmin(seg_l))
        r["penetration_u30"] = float((np.nanmax(seg_h) - L) / u30) if s == 1 else float((L - np.nanmin(seg_l)) / u30)
        tv, vw = _vol_beyond(h, l, v, L, s, ib, je)
        r["tv_beyond"], r["vwap_beyond"] = tv, vw
        r["event_close"] = float(c[je])
        r["dist_event_u30"] = float(s * (c[je] - L) / u30)
        r["bars_breach_to_event"] = int(je - ib)
        r["imputed_bars_in_event"] = int(imp[ib:je + 1].sum())
        r["underwater_u1"] = float(s * (vw - c[je]) / u1) if r["event_type"] in ("FAILED_BREAKOUT", "FAILED_ACCEPTANCE") and np.isfinite(vw) else np.nan
        if r["event_type"] in ("FAILED_BREAKOUT", "FAILED_ACCEPTANCE"):
            r["tv_cohort"] = tv
        elif r["event_type"] == "RECLAIM":
            r["tv_cohort"] = _vol_beyond(h, l, v, L, -s, r["fail_idx"], je)[0]
        else:
            r["tv_cohort"] = np.nan
        # touches before the breach episode (fixed L at breach)
        eps = touch_episodes(h, l, c, L, s, A, arm_from, ib)
        cur = touch_episodes(h, l, c, L, s, A, arm_from, ib + 1)
        breach_is_new_episode = len(cur) > len(eps)
        prior = eps if breach_is_new_episode else eps[:-1]
        r["prior_touch_count"] = len(prior)
        allep = prior + [cur[-1]]
        rx = reactions(l if s == 1 else h, allep, L, s, u30) if typ != "SESSION" else []
        r["test_number"] = len(allep) if typ != "SESSION" else np.nan
        r["weakening"] = bool(len(rx) >= 2 and rx[-2] > rx[-1]) if typ != "SESSION" else False
    return rows


def repeated_tests(o, h, l, c, lev, u30):
    """REPEATED_TEST rows for a fixed level (frozen §5)."""
    typ, price, s, avail, arm_from, name = lev
    if price is None:
        return []
    A = ARM_U30 * u30
    eps = touch_episodes(h, l, c, price, s, A, arm_from, len(c))
    rows = []
    for k in range(1, len(eps)):
        if eps[k]["first"] < avail:
            continue
        rx = reactions(l if s == 1 else h, eps[:k + 1], price, s, u30)
        rows.append(dict(level_type=typ, level_name=name, level=float(price), side=s, event_type="REPEATED_TEST",
                         event_idx=int(eps[k]["first"]), breach_idx=int(eps[k]["first"]), test_number=k + 1,
                         reactions_last3=[round(x, 6) for x in rx[-3:]],
                         weakening=bool(len(rx) >= 2 and rx[-2] > rx[-1]), event_close=float(c[eps[k]["first"]])))
    return rows


# ---------------------------------------------------------------- displacement
def displacements(o, h, l, c, v, imp, u1):
    n = len(c)
    rows, last_end, i, ep = [], -1, 0, 0
    while i < n:
        found = None
        for k in range(1, DISP_MAXBARS + 1):
            st = i - k + 1
            if st <= last_end or st < 0:
                break
            seg_h, seg_l = h[st:i + 1], l[st:i + 1]
            if not (np.isfinite(o[st]) and np.isfinite(c[i]) and np.isfinite(seg_h).all()):
                continue
            net = c[i] - o[st]
            hi, lo = np.max(seg_h), np.min(seg_l)
            rng = hi - lo
            if rng <= 0:
                continue
            if net >= DISP_U1 * u1 and (c[i] - lo) >= (1 - DISP_Q) * rng:
                found = (k, st, +1, hi, lo, net)
                break
            if net <= -DISP_U1 * u1 and (hi - c[i]) >= (1 - DISP_Q) * rng:
                found = (k, st, -1, hi, lo, net)
                break
        if found is None:
            i += 1
            continue
        k, st, d, hi, lo, net = found
        ep += 1
        p0 = float(o[st])
        base = dict(level_type="DISP", level_name="DISPLACEMENT", level=p0, side=d, episode=ep, breach_idx=st,
                    disp_bars=k, disp_net_u1=float(abs(net) / u1))
        rows.append(dict(base, event_type="DISPLACEMENT", event_idx=i, event_close=float(c[i]),
                         imputed_bars_in_event=int(imp[st:i + 1].sum())))
        ext = hi if d == 1 else lo
        res = None
        for j in range(i + 1, min(n, i + REJ_WIN + 1)):
            thr = ext - REJ_FRAC * (ext - p0)
            if (d == 1 and c[j] <= thr) or (d == -1 and c[j] >= thr):
                res = j
                break
            ext = max(ext, h[j]) if d == 1 else min(ext, l[j])
        if res is not None:
            thr_price = ext - REJ_FRAC * (ext - p0)
            tv = _vol_beyond(h, l, v, thr_price, d, st, res - 1)[0] if res - 1 >= st else 0.0
            rows.append(dict(base, event_type="RAPID_REJECTION", event_idx=res, event_close=float(c[res]), extreme=float(ext),
                             rejection_price=float(thr_price), tv_cohort=tv, imputed_bars_in_event=int(imp[st:res + 1].sum())))
        elif i + REJ_WIN < n:
            rows.append(dict(base, event_type="DISPLACEMENT_HELD", event_idx=i + REJ_WIN, event_close=float(c[i + REJ_WIN]),
                             imputed_bars_in_event=int(imp[st:i + REJ_WIN + 1].sum())))
        else:
            rows.append(dict(base, event_type="DISP_CENSORED", event_idx=n - 1, event_close=float(c[n - 1])))
        last_end = i
        i += 1
    return rows


# ---------------------------------------------------------------- session driver
def subtype(r):
    if r["event_type"] == "FAILED_BREAKOUT" and r.get("prior_touch_count", 0) >= 2:
        return "LIQUIDITY_SWEEP"
    if r["event_type"] == "ACCEPTANCE" and r.get("weakening") and (r.get("test_number") or 0) >= 3:
        return "FATIGUE_BREAK"
    return ""


ROLE = {"FAILED_BREAKOUT": "TRAP", "FAILED_ACCEPTANCE": "TRAP", "RECLAIM": "TRAP", "RAPID_REJECTION": "TRAP",
        "ACCEPTANCE": "INTERMEDIATE", "ACCEPTANCE_HELD": "CONTROL", "BREACH_UNRESOLVED": "CONTROL",
        "DISPLACEMENT_HELD": "CONTROL", "DISPLACEMENT": "INTERMEDIATE", "REPEATED_TEST": "STATE",
        "BREACH_CENSORED": "CENSORED", "ACCEPTANCE_CENSORED": "CENSORED", "DISP_CENSORED": "CENSORED"}
LEVEL_COHORT = {"PD": "prior-day high/low traders", "OR30": "opening-range breakout traders (wrong side)",
                "VA": "out-of-value acceptance traders", "ON": "overnight-extreme breakout traders",
                "SWING": "swing-extreme breakout traders", "SESSION": "session-extreme breakout traders"}


def cohort(r):
    et, s, lt = r["event_type"], r["side"], r["level_type"]
    w = "buyers" if s == 1 else "sellers"
    ctx = LEVEL_COHORT.get(lt, "")
    if et == "FAILED_BREAKOUT":
        x = f"breakout {w} who entered beyond the level ({ctx})"
        return x + "; stop holders beyond the level (liquidity sweep)" if r.get("subtype") == "LIQUIDITY_SWEEP" else x
    if et == "FAILED_ACCEPTANCE":
        return f"confirmation/late breakout {w} who joined after acceptance ({ctx})"
    if et == "RECLAIM":
        return f"premature reversal traders who faded the failed acceptance ({'sellers' if s == 1 else 'buyers'})"
    if et == "ACCEPTANCE" and r.get("subtype") == "FATIGUE_BREAK":
        return f"level defenders ({'sellers' if s == 1 else 'buyers'} / passive liquidity at the level)"
    if et == "RAPID_REJECTION":
        return f"displacement chasers ({w})"
    if et == "REPEATED_TEST":
        return "level defenders (vulnerability state)"
    return ""


def detect_session(o, h, l, c, v, imp, fixed, u30, u1):
    """All Stage I rows for one session. fixed = prior-day/overnight levels known at the open."""
    rows = []
    for lev in session_levels(h, l, fixed):
        rows += scan_level(o, h, l, c, v, imp, lev, u30, u1)
        rows += repeated_tests(o, h, l, c, lev, u30)
    rows += displacements(o, h, l, c, v, imp, u1)
    for r in rows:
        r["subtype"] = subtype(r)
        r["trap_role"] = "TRAP" if r["subtype"] == "FATIGUE_BREAK" else ROLE[r["event_type"]]
        r["cohort"] = cohort(r)
    return rows
