"""ONZ runner — the single frozen run of the overnight, multi-day zone study (ONZ_PREREG.md).

Development data only (2017-04 .. 2021-12, held full-session NQ bars). $0. Nothing after 2021 is loaded.
`ONZ_SYNTH=1` runs the identical code on a synthetic random-walk market (smoke test; writes to out_synth/).
Outputs (out/): events.csv, signals.csv, matched_controls.csv, trades_*.csv, onz_results.json.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import onz
from onz_data import NS, RTH0, RTH1, assemble, build

HERE = Path(__file__).resolve().parent
SYNTH = bool(os.environ.get("ONZ_SYNTH"))
OUT = HERE / ("out_synth" if SYNTH else "out")
SEED, B = 7, 2000
DAY = NS
DEDUP_MIN = 60                    # same-direction signals of one type closer than this are one event (first kept)
PER_CTRL = 20
PRIMARY_H = 240                   # primary continuation horizon (trading minutes)
SESOI_D = 0.15                    # smallest effect of interest, in SDs of the matched-control move
LARGE_Q = 0.90                    # "large move" = top decile of |240-min move| among pattern first breaks
CAT_BEFORE, CAT_AFTER = 60, 240   # catalyst window around a signal, wall-clock minutes
BIG_U = 1.0                       # "meaningful continuation" = at least 1 U in the break direction at the primary horizon


# ------------------------------------------------------------------ data
def synth_grid(seed=1, G=320):
    rng = np.random.default_rng(seed)
    N = G * NS
    slot = np.arange(N) % NS
    vol = np.where((slot >= RTH0) & (slot < RTH1), 1.0, 0.45)
    r = rng.normal(0, 0.9, N) * vol
    jump = rng.random(N) < 0.0008
    r[jump] += rng.normal(0, 12, jump.sum())
    C = np.round((8000 + np.cumsum(r)) * 4) / 4
    O = np.r_[C[0], C[:-1]]
    H = np.maximum(O, C) + np.round(np.abs(rng.normal(0, 0.5, N)) * vol * 4) / 4
    L = np.minimum(O, C) - np.round(np.abs(rng.normal(0, 0.5, N)) * vol * 4) / 4
    keep = rng.random(N) > 0.02
    n = np.arange(N)[keep]
    days = pd.bdate_range("2017-04-03", periods=G).values.astype("datetime64[D]")
    excluded = (np.arange(G) % 63) >= 55
    return assemble(days, n // NS, n % NS, O[keep], H[keep], L[keep], C[keep], (np.arange(G) // 63), excluded)


def load():
    g = synth_grid() if SYNTH else build()
    assert pd.Timestamp(g.days.max()) <= pd.Timestamp("2021-12-31"), "development data only"
    return g


def et_time(g, n):
    """Wall-clock ET timestamp of the START of global minute n."""
    n = np.asarray(n)
    return pd.to_datetime(g.days[n // NS]) - pd.Timedelta(days=1) + pd.to_timedelta(18 * 60 + n % NS, unit="min")


def week_of(g, n):
    iso = pd.to_datetime(g.days[np.asarray(n) // NS]).isocalendar()
    return (np.asarray(iso.year) * 100 + np.asarray(iso.week)).astype(int)


# ------------------------------------------------------------------ statistics (cluster = ISO week of the session)
def _clusters(groups):
    u, inv = np.unique(np.asarray(groups), return_inverse=True)
    return u, [np.flatnonzero(inv == i) for i in range(len(u))]


def cboot(vals, groups, fn=np.mean, b=B, seed=SEED):
    v, g = np.asarray(vals, float), np.asarray(groups)
    ok = np.isfinite(v)
    v, g = v[ok], g[ok]
    if len(v) == 0:
        return dict(n=0, clusters=0, est=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    u, idx = _clusters(g)
    rng = np.random.default_rng(seed)
    bs = np.array([fn(v[np.concatenate([idx[i] for i in rng.integers(0, len(u), len(u))])]) for _ in range(b)])
    p = float(min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
    return dict(n=int(len(v)), clusters=int(len(u)), est=float(fn(v)), lo=float(np.quantile(bs, .025)),
                hi=float(np.quantile(bs, .975)), p=p)


def cboot_diff(v1, g1, v2, g2, b=B, seed=SEED):
    """Difference of means of two groups of events; weeks are resampled jointly."""
    v1, g1, v2, g2 = (np.asarray(x) for x in (v1, g1, v2, g2))
    k1, k2 = np.isfinite(v1.astype(float)), np.isfinite(v2.astype(float))
    v1, g1, v2, g2 = v1[k1].astype(float), g1[k1], v2[k2].astype(float), g2[k2]
    if len(v1) < 2 or len(v2) < 2:
        return dict(n1=int(len(v1)), n2=int(len(v2)), est=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    u = np.unique(np.r_[g1, g2])
    i1 = {w: np.flatnonzero(g1 == w) for w in u}
    i2 = {w: np.flatnonzero(g2 == w) for w in u}
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(b):
        ws = u[rng.integers(0, len(u), len(u))]
        a = np.concatenate([i1[w] for w in ws]) if len(ws) else np.array([], int)
        c = np.concatenate([i2[w] for w in ws]) if len(ws) else np.array([], int)
        if len(a) and len(c):
            bs.append(v1[a].mean() - v2[c].mean())
    bs = np.array(bs)
    return dict(n1=int(len(v1)), n2=int(len(v2)), est=float(v1.mean() - v2.mean()), lo=float(np.quantile(bs, .025)),
                hi=float(np.quantile(bs, .975)), p=float(min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))))


def ols_boot(y, X, groups, names, b=1000, seed=SEED):
    """Linear model y ~ 1 + X with week-clustered bootstrap intervals for each coefficient."""
    y, X, g = np.asarray(y, float), np.asarray(X, float), np.asarray(groups)
    ok = np.isfinite(y) & np.isfinite(X).all(1)
    y, X, g = y[ok], X[ok], g[ok]
    if len(y) < 30:
        return dict(n=int(len(y)), note="fewer than 30 events: not estimated")
    A = np.c_[np.ones(len(y)), X]
    fit = lambda ii: np.linalg.lstsq(A[ii], y[ii], rcond=None)[0]
    est = fit(np.arange(len(y)))
    u, idx = _clusters(g)
    rng = np.random.default_rng(seed)
    bs = np.array([fit(np.concatenate([idx[i] for i in rng.integers(0, len(u), len(u))])) for _ in range(b)])
    out = dict(n=int(len(y)), clusters=int(len(u)))
    for j, nm in enumerate(names, 1):
        out[nm] = dict(coef=float(est[j]), lo=float(np.quantile(bs[:, j], .025)), hi=float(np.quantile(bs[:, j], .975)),
                       p=float(min(1.0, 2 * min((bs[:, j] <= 0).mean(), (bs[:, j] >= 0).mean()))))
    return out


def holm(ps: dict) -> dict:
    items = sorted((p, k) for k, p in ps.items() if p is not None and np.isfinite(p))
    out, run, m = {}, 0.0, len(items)
    for i, (p, k) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def z(x):
    x = np.asarray(x, float)
    s = np.nanstd(x)
    return (x - np.nanmean(x)) / s if s > 0 else x * 0.0


def terc(x):
    return pd.qcut(pd.Series(x).rank(method="first"), 3, labels=["low", "mid", "high"]).astype(str).values


def rate(mask, groups):
    return cboot(np.asarray(mask, float), groups)


def qtl(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return [float(v) for v in np.quantile(x, [.25, .5, .75])] if len(x) else None


# ------------------------------------------------------------------ events and signals
def event_table(g, cx, sc):
    rows = []
    for zi, (zn, ev) in enumerate(sc):
        r = dict(zone=zi, kind=zn.kind, lo=zn.lo, hi=zn.hi, width_u=zn.width_u, base_n=zn.base_n, disp_body_u=zn.disp_body_u,
                 u_create=zn.u, n_create=zn.n_create, n_expire=zn.n_expire, seg_end=zn.seg_end,
                 life_truncated=bool(zn.n_expire < zn.n_create + onz.LIFE), created_rth=bool(cx.rth[zn.n_create]),
                 t_create=str(et_time(g, zn.n_create)))
        r.update({k: v for k, v in ev.items()})
        r.setdefault("X", -1)
        if ev["A"] >= 0:
            a = ev["A"]
            r.update(t_A=str(et_time(g, a)), A_rth=bool(cx.rth[a]), age_min=a - zn.n_create,
                     later_session=bool(a // NS > zn.n_create // NS), year=int(pd.Timestamp(g.days[a // NS]).year),
                     week=int(week_of(g, ev["B"] if ev["B"] >= 0 else a)))
        rows.append(r)
    E = pd.DataFrame(rows)
    for k in ("A", "B", "Cv", "D_wick", "D_1m", "D_5m", "D1", "F1", "Rin", "D2", "P3", "X"):
        E[k] = E[k].fillna(-1).astype(int)
    return E


def signal_table(g, cx, sc, E, col, label):
    """One row per signal of a type (column of the event table), de-duplicated, with continuation."""
    S = E[E[col] >= 0].sort_values(col)
    rows, last = [], {}
    for _, r in S.iterrows():
        zn = sc[int(r.zone)][0]
        n = int(r[col])
        dup = (zn.kind in last) and (n - last[zn.kind] < DEDUP_MIN)
        last[zn.kind] = n if not dup else last[zn.kind]
        if dup:
            continue
        c = onz.continuation(zn, cx, n)
        if c is None:
            continue
        sign = 1 if zn.kind == "demand" else -1
        stop = (zn.hi + onz.TICK) if sign > 0 else (-zn.lo + onz.TICK)             # beyond the zone, demand coordinates
        rows.append(dict(sig=label, zone=int(r.zone), kind=zn.kind, direction="short" if sign > 0 else "long", n_sig=n,
                         t_sig=str(et_time(g, n) + pd.Timedelta(minutes=1)), rth=bool(cx.rth[n]),
                         year=int(pd.Timestamp(g.days[n // NS]).year), week=int(week_of(g, n)), stop_dc=float(stop),
                         seg_end=zn.seg_end, reb_class=r.reb_class, later_session=bool(r.later_session), **c))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ trades
def run_policy(cx, S, tgt_r, stress=False):
    """One open position at a time: a signal is skipped while a trade from the same policy is still open."""
    rows, busy = [], -1
    for _, r in S.sort_values("n_sig").iterrows():
        if r.n_sig < busy:
            continue
        sign = 1 if r.kind == "demand" else -1
        t = onz.trade(cx, sign, int(r.n_sig), float(r.stop_dc), int(r.seg_end), tgt_r=tgt_r, stress=stress)
        if t is None:
            continue
        busy = t["n_exit"]
        rows.append(dict(zone=r.zone, kind=r.kind, direction=r.direction, n_sig=int(r.n_sig), t_sig=r.t_sig, year=r.year,
                         week=r.week, rth=r.rth, later_session=r.later_session, u_sig=r.u_sig, hold_min=t["n_exit"] - t["n_entry"],
                         **t))
    return pd.DataFrame(rows)


def trade_stats(T, n_sessions):
    if not len(T):
        return dict(n=0)
    T = T.sort_values("n_entry")
    net = T.net_pts.values
    eq = np.cumsum(net)
    wins, losses = net[net > 0], net[net <= 0]
    by = T.groupby("year").net_pts.agg(["size", "mean"])
    pts, rr = cboot(net, T.week), cboot(T.net_R, T.week)
    return dict(n=int(len(T)), net_pts=pts, net_R=rr, win_rate=float((net > 0).mean()),
                avg_win=float(wins.mean()) if len(wins) else None, avg_loss=float(losses.mean()) if len(losses) else None,
                profit_factor=float(wins.sum() / -losses.sum()) if len(losses) and losses.sum() < 0 else None,
                max_dd_pts=float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()), total_pts=float(net.sum()),
                median_risk_pts=float(T.risk_pts.median()), trades_per_252_sessions=float(len(T) / n_sessions * 252),
                by_year={int(y): dict(n=int(r["size"]), mean=round(float(r["mean"]), 2)) for y, r in by.iterrows()},
                years_positive=int((by["mean"] > 0).sum()), years_with_trades=int(len(by)),
                exits=T.reason.value_counts().to_dict(), median_hold_min=float(T.hold_min.median()),
                share_entered_overnight=float((~T.rth.astype(bool)).mean()))


# ------------------------------------------------------------------ matched random entries (control)
def build_pool(cx):
    g = cx.g
    ns = []
    for s, (a, b) in sorted(g.seg_bounds().items()):
        n = np.arange(a, b - DAY + 1)
        ns.append(n[(n % 15 == 14) & (n - 240 >= a)])
    n = np.concatenate(ns)
    n = n[g.t15[n // 15] & np.isfinite(g.U[n]) & (g.U[n] > 0)]
    P = pd.DataFrame(dict(n=n, year=pd.to_datetime(g.days[n // NS]).year, hour=(18 + (n % NS) // 60) % 24, u=g.U[n],
                          mv=g.C[n] - g.C[n - 240]))
    cuts = {y: np.quantile(x.u, [1 / 3, 2 / 3]) for y, x in P.groupby("year")}
    P["ut"] = [int(np.searchsorted(cuts[y], u)) for y, u in zip(P.year, P.u)]
    return P, cuts


def matched_controls(cx, S, pool, cuts, tgt_r=onz.TGT_R, per=PER_CTRL, seed=SEED):
    """Per signal: the mean over `per` random entries in the same direction, matched on year, U tercile within the
    year, clock hour and the sign of the prior 240-min move in the trade direction. Control trades use the event's
    stop distance (in U), target multiple and maximum holding time."""
    g = cx.g
    rng = np.random.default_rng(seed)
    groups = {k: x for k, x in pool.groupby(["year", "ut", "hour"])}
    seg_start = {s: a for s, (a, b) in g.seg_bounds().items()}
    rows = []
    for _, r in S.iterrows():
        n = int(r.n_sig)
        d = -1.0 if r.kind == "demand" else 1.0
        if n - 240 < seg_start[int(cx.seg_of_min[n])] or r.year not in cuts:
            continue
        tr = np.sign(d * (g.C[n] - g.C[n - 240]))
        gp = groups.get((r.year, int(np.searchsorted(cuts[r.year], r.u_sig)), (18 + (n % NS) // 60) % 24))
        if gp is None:
            continue
        gp = gp[(np.abs(gp.n - n) > DAY) & (np.sign(d * gp.mv) == tr)]
        if not len(gp):
            continue
        risk_u = (r.risk_pts / r.u_sig) if "risk_pts" in r and np.isfinite(r.get("risk_pts", np.nan)) else np.nan
        acc = []
        for m in gp.n.values[rng.integers(0, len(gp), per)]:
            m = int(m)
            se = g.seg_bounds_cache[int(cx.seg_of_min[m])][1]
            zc = onz.Zone(r.kind, 0.0, 0.0, m, m, se, float(g.U[m]), 0, 0.0, 0.0)
            c = onz.continuation(zc, cx, m)
            if c is None:
                continue
            row = {k: v for k, v in c.items() if k.startswith(("ret", "mfe", "mae"))}
            row["cont_ge1"] = float(c[f"ret{PRIMARY_H}_u"] >= BIG_U) if np.isfinite(c[f"ret{PRIMARY_H}_u"]) else np.nan
            row["adv_ge1"] = float(c[f"ret{PRIMARY_H}_u"] <= -BIG_U) if np.isfinite(c[f"ret{PRIMARY_H}_u"]) else np.nan
            if np.isfinite(risk_u):
                sign = 1 if r.kind == "demand" else -1
                v = cx.views[sign]
                stop = v.O[c["n_entry"]] - onz.TICK + risk_u * g.U[m]
                t = onz.trade(cx, sign, m, float(stop), se, tgt_r=tgt_r)
                row["net_pts"] = t["net_pts"] if t else np.nan
                row["net_R"] = t["net_R"] if t else np.nan
            acc.append(row)
        if acc:
            cm = pd.DataFrame(acc).mean()
            rows.append(dict(zone=r.zone, n_sig=n, week=r.week, year=r.year, rth=r.rth, n_ctrl=len(acc),
                             **{f"ctrl_{k}": float(v) for k, v in cm.items()},
                             **{f"evt_{k}": float(r[k]) for k in cm.index if k in r.index}))
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ catalysts
def load_catalysts():
    p = HERE / "catalysts.json"
    if SYNTH or not p.exists():
        return None
    J = json.load(open(p))
    timed = [(pd.Timestamp(f"{c['date']} {c['time_et']}"), c["kind"]) for c in J["catalysts"] if c["time_et"]]
    dated = [(pd.Timestamp(c["date"]), c["kind"]) for c in J["catalysts"] if not c["time_et"]]
    return dict(timed=timed, dated=dated, status=J["status"])


def tag_catalysts(S, cat):
    """Known scheduled catalysts inside [signal - 60 min, signal + 240 min] (wall clock). Earnings and unscheduled
    news are UNKNOWN (no reliable point-in-time source), never 'none'."""
    S = S.copy()
    if cat is None or not len(S):
        S["cat_known"] = None
        return S
    t = pd.to_datetime(S.t_sig)
    lo, hi = t - pd.Timedelta(minutes=CAT_BEFORE), t + pd.Timedelta(minutes=CAT_AFTER)
    kinds = [[] for _ in range(len(S))]
    for ts, k in cat["timed"]:
        for i in np.flatnonzero(((lo <= ts) & (ts <= hi)).values):
            kinds[i].append(k)
    for d, k in cat["dated"]:
        for i in np.flatnonzero(((lo.dt.normalize() <= d) & (d <= hi.dt.normalize())).values):
            kinds[i].append(k)
    S["cat_known"] = ["+".join(sorted(set(k))) for k in kinds]
    S["cat_any"] = [bool(k) for k in kinds]
    return S


# ------------------------------------------------------------------ analysis blocks
def fmtd(d, pct=False):
    if not d or d.get("n", d.get("n1", 0)) == 0:
        return "n=0"
    f = (lambda x: f"{100 * x:.1f}%") if pct else (lambda x: f"{x:+.2f}")
    n = f"n={d['n']}" if "n" in d else f"n={d['n1']} vs {d['n2']}"
    return f"{f(d['est'])} [{f(d['lo'])}, {f(d['hi'])}] ({n})"


def q_a(M):
    """After a meaningful rebound: return and confirmed break, by fixed horizon after B (zones with that much life left)."""
    out = dict(n=int(len(M)))
    if not len(M):
        return out
    w = M.week.values
    ret, brk = M.Cv >= 0, M.D1 >= 0
    out["by_expiry"] = dict(p_return=rate(ret, w), p_break=rate(brk, w), p_holds=rate(ret & ~brk, w), p_no_return=rate(~ret, w),
                            share_life_cut_short_by_segment_end=float(M.life_truncated.mean()))
    for h in (1, 2, 3):
        el = M[M.B + h * DAY <= M.n_expire]
        lim = el.B + h * DAY
        out[f"within_{h}d"] = dict(n=int(len(el)),
                                   p_return=rate((el.Cv >= 0) & (el.Cv <= lim), el.week),
                                   p_break=rate((el.D1 >= 0) & (el.D1 <= lim), el.week),
                                   p_break_wick=rate((el.D_wick >= 0) & (el.D_wick <= lim), el.week),
                                   p_break_1m=rate((el.D_1m >= 0) & (el.D_1m <= lim), el.week),
                                   p_break_5m=rate((el.D_5m >= 0) & (el.D_5m <= lim), el.week))
    out["minutes"] = dict(A_to_B=qtl(M.a_to_b), A_to_rebound_high=qtl(M.reb_dur), B_to_return=qtl((M.Cv - M.B)[ret]),
                          return_to_break=qtl((M.D1 - M.Cv)[brk]), B_to_break=qtl((M.D1 - M.B)[brk]))
    return out


def slopes(y, X: dict, groups):
    res = {}
    for k, x in X.items():
        x = np.asarray(x, float)
        ok = np.isfinite(x) & np.isfinite(np.asarray(y, float))
        if ok.sum() < 30 or np.nanstd(x[ok]) == 0:
            res[k] = dict(n=int(ok.sum()), note="not estimated")
            continue
        yy, xx, gg = np.asarray(y, float)[ok], x[ok], np.asarray(groups)[ok]
        o = ols_boot(yy, z(xx)[:, None], gg, ["slope_per_sd"])
        t = terc(xx)
        res[k] = dict(n=int(ok.sum()), **o["slope_per_sd"], tercile_means=[float(yy[t == c].mean()) for c in ("low", "mid", "high")],
                      tercile_medians_of_x=[float(np.median(xx[t == c])) for c in ("low", "mid", "high")])
    hp = holm({k: v.get("p") for k, v in res.items()})
    for k in res:
        res[k]["holm_p"] = hp.get(k)
    return res


def main():
    OUT.mkdir(exist_ok=True)
    g = load()
    g.seg_bounds_cache = g.seg_bounds()
    cx = onz.Ctx(g)
    n_sess = int((g.seg >= 0).sum())
    sc = onz.scan(cx)
    E = event_table(g, cx, sc)
    E.to_csv(OUT / "events.csv", index=False)
    R = dict(prereg="ONZ_PREREG.md", synthetic=SYNTH,
             data=dict(sessions=int(g.G), usable_sessions=n_sess, segments=len(g.seg_bounds_cache),
                       first=str(g.days[0]), last=str(g.days[-1])),
             parameters=dict(K_D=onz.K_D, W_MIN=onz.W_MIN, W_MAX=onz.W_MAX, N_MIN=onz.N_MIN, N_MAX=onz.N_MAX, R=onz.R_REB,
                             life_days=5, revisit_band=onz.REVISIT_BAND, target_R=onz.TGT_R, max_hold_min=onz.MAX_HOLD))
    T_ = E[E.A >= 0]
    M = E[E.reb_class == "meaningful"].copy()
    per_year = lambda k: round(k / n_sess * 252, 1)
    # ---------------- frequency
    R["frequency"] = dict(
        zones=int(len(E)), zones_demand=int((E.kind == "demand").sum()), zones_supply=int((E.kind == "supply").sum()),
        touched=int(len(T_)), classes=T_.reb_class.value_counts().to_dict(),
        meaningful_rebounds=int(len(M)), returned=int((M.Cv >= 0).sum()), first_breaks=int((M.D1 >= 0).sum()),
        failed_first_breaks=int((M.F1 >= 0).sum()), second_breaks=int((M.D2 >= 0).sum()), retest_confirmations=int((M.P3 >= 0).sum()),
        ordinary_breaks=int((E.X >= 0).sum()),
        per_252_sessions=dict(rebounds=per_year(len(M)), first_breaks=per_year((M.D1 >= 0).sum()),
                              second_breaks=per_year((M.D2 >= 0).sum()), retest_confirmations=per_year((M.P3 >= 0).sum())),
        rebounds_by_year=M.groupby("year").size().to_dict())
    # ---------------- A. return and break after the rebound
    R["A_return_and_break"] = dict(
        all=q_a(M), demand_bearish=q_a(M[M.kind == "demand"]), supply_bullish=q_a(M[M.kind == "supply"]),
        touch_in_regular_hours=q_a(M[M.A_rth.astype(bool)]), touch_overnight=q_a(M[~M.A_rth.astype(bool)]),
        touch_same_session_as_creation=q_a(M[~M.later_session.astype(bool)]), touch_on_a_later_session=q_a(M[M.later_session.astype(bool)]))
    # break rate by rebound class (all touched zones): zone closed through (15-min) within the active life
    R["A_return_and_break"]["closed_through_within_life_by_class"] = {
        c: rate(((x.D1 >= 0) | (x.X >= 0)), x.week) for c, x in T_.groupby("reb_class")}
    # ---------------- B. rebound size and duration
    qb = {}
    el3 = M[M.B + 3 * DAY <= M.n_expire].copy()
    if len(el3) >= 30:
        el3["t"] = terc(el3.reb_max_u)
        qb["break_within_3d_by_rebound_size_tercile"] = {
            c: dict(median_size_u=float(x.reb_max_u.median()), p_break=rate((x.D1 >= 0) & (x.D1 <= x.B + 3 * DAY), x.week),
                    p_return=rate((x.Cv >= 0) & (x.Cv <= x.B + 3 * DAY), x.week)) for c, x in el3.groupby("t")}
        y3 = ((el3.D1 >= 0) & (el3.D1 <= el3.B + 3 * DAY)).astype(float)
        qb["break_within_3d_slopes_all_rebounds"] = slopes(y3, dict(rebound_size_u=el3.reb_max_u, rebound_duration_min=el3.reb_dur,
                                                                    minutes_A_to_B=el3.a_to_b), el3.week)
    RC = M[(M.Cv >= 0) & (M.Cv + DAY <= M.n_expire)].copy()                # returned, with one more trading day of life
    RC["y"] = ((RC.D1 >= 0) & (RC.D1 <= RC.Cv + DAY)).astype(float)
    qb["given_return_break_within_1d"] = dict(n=int(len(RC)), p=rate(RC.y, RC.week))
    if len(RC) >= 30:
        qb["given_return_slopes"] = slopes(RC.y, dict(rebound_size_u=RC.reb_max_u, rebound_duration_min=RC.reb_dur,
                                                     minutes_A_to_B=RC.a_to_b, return_duration_min=RC.ret_dur), RC.week)
    R["B_rebound_size_and_duration"] = qb
    # ---------------- C. return structure (lower highs / higher lows)
    qc = {}
    if len(RC) >= 30:
        lh = RC.lh_c >= 1
        qc["break_within_1d_given_return"] = dict(
            with_structure=rate(RC.y[lh], RC.week[lh]), without=rate(RC.y[~lh], RC.week[~lh]),
            difference=cboot_diff(RC.y[lh], RC.week[lh], RC.y[~lh], RC.week[~lh]),
            by_count={k: rate(RC.y[m_], RC.week[m_]) for k, m_ in (("0", RC.lh_c_desc == 0), ("1", RC.lh_c_desc == 1), ("2+", RC.lh_c_desc >= 2))},
            adjusted=ols_boot(RC.y, np.c_[lh.astype(float), z(RC.reb_max_u), z(np.log1p(RC.ret_dur))], RC.week,
                              ["structure", "rebound_size_z", "log_return_duration_z"]))
    R["C_return_structure"] = qc
    # ---------------- signals
    D1 = signal_table(g, cx, sc, M, "D1", "first_break")
    D2 = signal_table(g, cx, sc, M, "D2", "second_break")
    P3 = signal_table(g, cx, sc, M, "P3", "retest_confirmation")
    X1 = signal_table(g, cx, sc, E[E.reb_class == "none"], "X", "ordinary_break_no_rebound")
    X2 = signal_table(g, cx, sc, E[E.reb_class == "small"], "X", "ordinary_break_small_rebound")
    cat = load_catalysts()
    D1, D2, P3, X1, X2 = (tag_catalysts(s, cat) for s in (D1, D2, P3, X1, X2))
    # ---------------- D. how often does the first break fail?
    qd = {}
    if len(D1):
        Mi = M.set_index("zone")
        f = D1[D1.n_sig + DAY <= D1.seg_end].copy()
        f["F1"] = Mi.loc[f.zone, "F1"].values >= 0
        f["Rin"] = Mi.loc[f.zone, "Rin"].values >= 0
        f["mins_to_fail"] = np.where(f.F1, Mi.loc[f.zone, "F1"].values - f.n_sig.values, np.nan)
        f["stop_touched"] = f.mae1380_u * f.u_sig >= (f.stop_dc - np.array([cx.views[1 if k == "demand" else -1].O[n] for k, n in zip(f.kind, f.n_entry)]))
        blk = lambda x: dict(n=int(len(x)), p_reclaim_close_above_zone=rate(x.F1, x.week), p_close_back_inside_or_above=rate(x.Rin, x.week),
                             p_trade_beyond_stop_level=rate(x.stop_touched, x.week), minutes_to_reclaim=qtl(x.mins_to_fail))
        qd = dict(all=blk(f), regular_hours=blk(f[f.rth.astype(bool)]), overnight=blk(f[~f.rth.astype(bool)]),
                  bearish=blk(f[f.kind == "demand"]), bullish=blk(f[f.kind == "supply"]))
    R["D_first_break_failure"] = qd
    # ---------------- continuation tables
    cols = [f"ret{h}_u" for h in onz.HORIZONS] + [f"{m}{h}_u" for h in onz.EXC_H for m in ("mfe", "mae")]
    cont = lambda S: {c: cboot(S[c], S.week) for c in cols} if len(S) else {}
    R["continuation"] = dict(first_break=cont(D1), second_break=cont(D2), retest_confirmation=cont(P3),
                             ordinary_break_no_rebound=cont(X1), ordinary_break_small_rebound=cont(X2))
    for nm, S in (("first_break", D1), ("second_break", D2)):
        if len(S):
            R["continuation"][nm + "_by_session"] = {k: cont(S[S.rth.astype(bool) == v]) for k, v in (("regular_hours", True), ("overnight", False))}
            R["continuation"][nm + "_by_direction"] = {k: cont(S[S.kind == v]) for k, v in (("bearish", "demand"), ("bullish", "supply"))}
            R["continuation"][nm + "_by_zone_age"] = {k: cont(S[S.later_session.astype(bool) == v]) for k, v in (("touch_on_a_later_session", True), ("touch_same_session", False))}
    # ---------------- trades: three entry policies x two exits x two cost levels, plus ordinary-break control trades
    pol = dict(P1_first_break=D1, P2_second_break=D2, P3_retest_confirmation=P3,
               C_ordinary_break=pd.concat([X1, X2]) if len(X1) or len(X2) else X1)
    trades, R["policies"] = {}, {}
    for nm, S in pol.items():
        for ex, tg in (("target_1.5R", onz.TGT_R), ("no_target", None)):
            for st in (False, True):
                T = run_policy(cx, S, tg, st) if len(S) else pd.DataFrame()
                key = f"{nm}__{ex}" + ("__stress" if st else "")
                trades[key] = T
                T.to_csv(OUT / f"trades_{key}.csv", index=False)
                R["policies"][key] = trade_stats(T, n_sess)
                if len(T):
                    R["policies"][key]["by_session"] = {k: cboot(T.net_pts[T.rth.astype(bool) == v], T.week[T.rth.astype(bool) == v])
                                                        for k, v in (("regular_hours", True), ("overnight", False))}
                    R["policies"][key]["by_direction"] = {k: cboot(T.net_pts[T.kind == v], T.week[T.kind == v])
                                                          for k, v in (("bearish", "demand"), ("bullish", "supply"))}
    prim = ["P1_first_break__target_1.5R", "P2_second_break__target_1.5R", "P3_retest_confirmation__target_1.5R"]
    hp = holm({k: R["policies"][k]["net_pts"]["p"] for k in prim if R["policies"][k].get("n", 0)})
    for k in prim:
        R["policies"][k]["holm_p_net_pts"] = hp.get(k)
    # ---------------- matched random controls (continuation: all signals; trades: the policy's own trades)
    pool, cuts = build_pool(cx)
    mc_all, R["matched"] = [], {}
    for nm, S, key in (("first_break", D1, prim[0]), ("second_break", D2, prim[1]), ("retest_confirmation", P3, prim[2])):
        if not len(S):
            continue
        T = trades[key]
        S2 = S.merge(T[["n_sig", "risk_pts", "net_pts", "net_R"]], on="n_sig", how="left") if len(T) else S.assign(risk_pts=np.nan, net_pts=np.nan, net_R=np.nan)
        mc = matched_controls(cx, S2, pool, cuts)
        if not len(mc):
            continue
        mc.insert(0, "sig", nm)
        mc_all.append(mc)
        blk = dict(n_matched=int(len(mc)), n_signals=int(len(S)))
        for h in onz.HORIZONS:
            c = f"ret{h}_u"
            blk[c] = dict(pattern=cboot(mc[f"evt_{c}"], mc.week), matched=cboot(mc[f"ctrl_{c}"], mc.week),
                          difference=cboot(mc[f"evt_{c}"] - mc[f"ctrl_{c}"], mc.week))
        for c in ("mfe240_u", "mae240_u"):
            blk[c] = dict(pattern=cboot(mc[f"evt_{c}"], mc.week), matched=cboot(mc[f"ctrl_{c}"], mc.week))
        ev_ret = mc[f"evt_ret{PRIMARY_H}_u"]
        fin = np.isfinite(ev_ret)
        blk["share_continuing_at_least_1u"] = dict(pattern=cboot((ev_ret[fin] >= BIG_U).astype(float), mc.week[fin]),
                                                   matched=cboot(mc.ctrl_cont_ge1[fin], mc.week[fin]))
        blk["share_reversing_at_least_1u"] = dict(pattern=cboot((ev_ret[fin] <= -BIG_U).astype(float), mc.week[fin]),
                                                  matched=cboot(mc.ctrl_adv_ge1[fin], mc.week[fin]))
        if "ctrl_net_pts" in mc:
            tr = mc[np.isfinite(mc.evt_net_pts)] if "evt_net_pts" in mc else mc.iloc[:0]
            blk["trade_net_pts"] = dict(policy=cboot(tr.evt_net_pts, tr.week), matched=cboot(tr.ctrl_net_pts, tr.week),
                                        difference=cboot(tr.evt_net_pts - tr.ctrl_net_pts, tr.week)) if len(tr) else {}
        R["matched"][nm] = blk
    MC = pd.concat(mc_all) if mc_all else pd.DataFrame()
    MC.to_csv(OUT / "matched_controls.csv", index=False)
    # ---------------- the complete sequence versus ordinary zone breaks (no rebound / smaller rebound)
    R["sequence_vs_ordinary_breaks"] = {
        nm: {f"ret{h}_u": cboot_diff(D1[f"ret{h}_u"], D1.week, X[f"ret{h}_u"], X.week) for h in onz.HORIZONS}
        for nm, X in (("minus_break_with_no_rebound", X1), ("minus_break_after_smaller_rebound", X2)) if len(X) and len(D1)}
    # ---------------- cost sensitivity: extra ticks of slippage on every market fill (targets are limit fills)
    R["cost_sensitivity_net_pts"] = {}
    for k in prim:
        T = trades[k]
        if len(T):
            fills = 1 + (T.reason != "target").astype(int)
            R["cost_sensitivity_net_pts"][k] = {f"+{x}_ticks_per_fill": cboot(T.net_pts - x * onz.TICK * fills, T.week) for x in (0, 1, 2, 3)}
    # ---------------- E. second break versus first break
    qe = {}
    if len(D2) and len(D1):
        qe["continuation_second_minus_first"] = {f"ret{h}_u": cboot_diff(D2[f"ret{h}_u"], D2.week, D1[f"ret{h}_u"], D1.week) for h in onz.HORIZONS}
        t1, t2 = trades[prim[0]], trades[prim[1]]
        if len(t1) and len(t2):
            qe["policy_P2_minus_P1"] = dict(net_pts=cboot_diff(t2.net_pts, t2.week, t1.net_pts, t1.week),
                                            net_R=cboot_diff(t2.net_R, t2.week, t1.net_R, t1.week))
    R["E_second_vs_first_break"] = qe
    # ---------------- C (continued): does the return structure predict continuation after the break?
    if len(D1) >= 30:
        Mi = M.set_index("zone")
        d = D1.assign(lh=(Mi.loc[D1.zone, "lh_d"].values >= 1), reb=Mi.loc[D1.zone, "reb_max_u"].values,
                      b2d=(D1.n_sig.values - Mi.loc[D1.zone, "B"].values))
        c = f"ret{PRIMARY_H}_u"
        R["C_return_structure"]["continuation_after_first_break"] = dict(
            with_structure=cboot(d[c][d.lh], d.week[d.lh]), without=cboot(d[c][~d.lh], d.week[~d.lh]),
            difference=cboot_diff(d[c][d.lh], d.week[d.lh], d[c][~d.lh], d.week[~d.lh]),
            adjusted=ols_boot(d[c], np.c_[d.lh.astype(float), z(d.reb), z(np.log1p(d.b2d))], d.week,
                              ["structure", "rebound_size_z", "log_minutes_B_to_break_z"]))
        R["B_rebound_size_and_duration"]["continuation_after_first_break_slopes"] = slopes(
            d[c], dict(rebound_size_u=d.reb, minutes_B_to_break=d.b2d), d.week)
    # ---------------- by year
    by = {}
    for y in sorted(M.year.dropna().unique()):
        m_, d_ = M[M.year == y], D1[D1.year == y] if len(D1) else D1
        e1 = m_[m_.B + DAY <= m_.n_expire]
        by[int(y)] = dict(rebounds=int(len(m_)), p_break_within_1d=float(((e1.D1 >= 0) & (e1.D1 <= e1.B + DAY)).mean()) if len(e1) else None,
                          first_breaks=int(len(d_)), ret240_u_mean=float(d_[f"ret{PRIMARY_H}_u"].mean()) if len(d_) else None,
                          **{k.split("__")[0]: R["policies"][k].get("by_year", {}).get(int(y)) for k in prim})
    R["by_year"] = by
    # ---------------- catalysts
    qcat = dict(status=cat["status"] if cat else "not loaded", window_minutes=[-CAT_BEFORE, CAT_AFTER])
    if cat and len(D1):
        c = f"ret{PRIMARY_H}_u"
        d = D1[np.isfinite(D1[c])].copy()
        thr = float(np.quantile(np.abs(d[c]), LARGE_Q))
        big = np.abs(d[c]) >= thr
        qcat.update(first_breaks=int(len(d)), share_with_known_scheduled_macro=float(d.cat_any.mean()),
                    by_kind=d.cat_known[d.cat_any].value_counts().to_dict(), large_move_threshold_u=thr,
                    large_moves=int(big.sum()), large_moves_with_known_scheduled_macro=int((big & d.cat_any).sum()),
                    share_large_with_known=float(d.cat_any[big].mean()), share_other_with_known=float(d.cat_any[~big].mean()),
                    earnings="UNKNOWN for all events", other_news="UNKNOWN for all events",
                    continuation_excluding_known_catalyst=cboot(d[c][~d.cat_any], d.week[~d.cat_any]),
                    continuation_with_known_catalyst=cboot(d[c][d.cat_any], d.week[d.cat_any]))
        t1 = trades[prim[0]]
        if len(t1):
            tt = t1.merge(D1[["n_sig", "cat_any"]], on="n_sig", how="left")
            qcat["P1_net_pts_excluding_known_catalyst"] = cboot(tt.net_pts[~tt.cat_any.astype(bool)], tt.week[~tt.cat_any.astype(bool)])
            qcat["P1_net_pts_with_known_catalyst"] = cboot(tt.net_pts[tt.cat_any.astype(bool)], tt.week[tt.cat_any.astype(bool)])
    R["catalysts"] = qcat
    SIG = pd.concat([s for s in (D1, D2, P3, X1, X2) if len(s)]) if any(len(s) for s in (D1, D2, P3, X1, X2)) else pd.DataFrame()
    SIG.to_csv(OUT / "signals.csv", index=False)
    # ---------------- classification (frozen rule, prereg §9)
    cls = dict(rule="prereg §9")
    mb = R["matched"].get("first_break", {})
    if mb:
        dd = mb[f"ret{PRIMARY_H}_u"]["difference"]
        sd_ctrl = float(np.nanstd(D1[f"ret{PRIMARY_H}_u"]))               # SD of the pattern's own 240-min move (U)
        sesoi = SESOI_D * sd_ctrl
        pol_ok = {k: bool(R["policies"][k].get("n", 0) and R["policies"][k]["net_pts"]["est"] > 0 and (R["policies"][k].get("holm_p_net_pts") or 1) < 0.05
                          and R["policies"][k]["years_positive"] >= 3) for k in prim}
        if dd["lo"] > 0 and any(pol_ok.values()):
            verdict = "PROMISING (worth independent validation)"
        elif dd["hi"] < sesoi and not any(pol_ok.values()):
            verdict = "NO INCREMENTAL EDGE"
        else:
            verdict = "INCONCLUSIVE"
        cls.update(primary_difference_u=dd, sd_of_240min_move_u=sd_ctrl, smallest_effect_of_interest_u=sesoi,
                   policies_passing=pol_ok, verdict=verdict)
    R["classification"] = cls
    # ---------------- prespecified sensitivity: rebound threshold R and displacement K_D
    sens = {}
    for lab, kd, rr in (("R=0.5", None, 0.5), ("R=1.5", None, 1.5), ("K_D=1.0", 1.0, None), ("K_D=1.5", 1.5, None)):
        sc2 = onz.scan(cx, k_d=kd, r=rr)
        E2 = event_table(g, cx, sc2)
        M2 = E2[E2.reb_class == "meaningful"]
        e1 = M2[M2.B + DAY <= M2.n_expire]
        S2 = signal_table(g, cx, sc2, M2, "D1", "first_break")
        T2 = run_policy(cx, S2, onz.TGT_R) if len(S2) else pd.DataFrame()
        sens[lab] = dict(rebounds=int(len(M2)), p_break_within_1d=rate((e1.D1 >= 0) & (e1.D1 <= e1.B + DAY), e1.week) if len(e1) else None,
                         first_breaks=int(len(S2)), ret240_u=cboot(S2[f"ret{PRIMARY_H}_u"], S2.week) if len(S2) else None,
                         P1_net_pts=cboot(T2.net_pts, T2.week) if len(T2) else None, P1_n=int(len(T2)))
    R["sensitivity"] = sens
    json.dump(R, open(OUT / "onz_results.json", "w"), indent=1, default=str)
    print("wrote", OUT)
    print("classification:", json.dumps(cls, indent=1, default=str))


if __name__ == "__main__":
    main()
