"""SDZ exploratory study runner (frozen in SDZ_PREREG.md). DEV CME NQ only; writes sdz/out/.
Run: python run_sdz.py
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import sdz

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
import os
if os.environ.get("SDZ_LOOSE_POSTHOC"):
    # POST-HOC sensitivity (chosen AFTER seeing the primary run's small counts; disclosed in SDZ_RESULTS.md):
    # looser displacement and width filters. Everything else identical. Not a replacement for the primary.
    sdz.DISP_K, sdz.WMAX = 1.0, 1.5
    OUT = HERE / "out_loose_posthoc"
sys.path.insert(0, str(HERE.parent / "src"))
SEED, B = 7, 2000


def load():
    m = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
    assert set(np.unique(m.split)) == {"DEV"} and m.days.max() <= pd.Timestamp("2021-12-31")
    return m


# ------------------------------------------------------------------ stats
def cboot(vals, groups, fn=np.mean, b=B, seed=SEED):
    v, g = np.asarray(vals, float), np.asarray(groups)
    ok = np.isfinite(v); v, g = v[ok], g[ok]
    if len(v) == 0:
        return dict(n=0, est=np.nan, lo=np.nan, hi=np.nan, sessions=0)
    u, inv = np.unique(g, return_inverse=True)
    idx = [np.flatnonzero(inv == i) for i in range(len(u))]
    rng = np.random.default_rng(seed)
    bs = [fn(v[np.concatenate([idx[i] for i in rng.integers(0, len(u), len(u))])]) for _ in range(b)]
    return dict(n=int(len(v)), sessions=int(len(u)), est=float(fn(v)), lo=float(np.quantile(bs, .025)),
                hi=float(np.quantile(bs, .975)))


def fmt(d, pct=False, nd=2):
    if d["n"] == 0:
        return "n=0"
    f = (lambda x: f"{100 * x:.1f}%") if pct else (lambda x: f"{x:+.{nd}f}")
    return f"{f(d['est'])} [{f(d['lo'])}, {f(d['hi'])}] (n={d['n']}, sessions={d['sessions']})"


# ------------------------------------------------------------------ main scan
def scan(m, R, include_swing=True):
    O, H, L, C = m.O, m.H, m.L, m.C
    atr_min, atr_bar = sdz.atr15_by_minute(O, H, L, C)
    atr_prev = np.full_like(atr_bar, np.nan)
    flat_prev = np.r_[np.nan, atr_bar.ravel()[:-1]].reshape(atr_bar.shape)
    atr_prev[:] = flat_prev
    o15, h15, l15, c15 = sdz.bars15(O, H, L, C)
    ok = m.tradeable & (m.split == "DEV")
    rows, carry = [], []
    for s in range(m.S):
        if not ok[s]:
            carry = []
            continue
        cont = bool(m.prev_ok[s]) and s > 0 and ok[s - 1]
        todo = []
        for z in (carry if cont else []):
            breached = (m.on_low[s] < z.lo) if z.kind == "demand" else (m.on_high[s] > z.hi)
            if not breached:
                todo.append((z, 0, True))
        new = sdz.zones_in_session(s, o15[s], h15[s], l15[s], c15[s], atr_prev[s])
        if include_swing:
            new += sdz.swing_levels_in_session(s, h15[s], l15[s], atr_prev[s])
        todo += [(z, z.created_min, False) for z in new]
        carry = []
        for z, start, carried in todo:
            ev = sdz.run_sequence(z, O[s], H[s], L[s], C[s], atr_min[s], start, R)
            if ev["A"] < 0:
                if not ev["invalid_before_A"] and not carried:
                    carry.append(z)
                continue
            rec = dict(source=z.source, kind=z.kind, s=s, date=str(m.days[s].date()), year=m.days[s].year,
                       zone_lo=z.lo, zone_hi=z.hi, zone_created_session=str(m.days[z.s].date()),
                       zone_created_min=z.created_min, carried=carried, width_atr=(z.hi - z.lo) / ev["atr"],
                       age_min=(390 - z.created_min + ev["A"]) if carried else ev["A"] - z.created_min)
            zl, zh, Om, Hm, Lm, Cm = sdz.mirror(z, O[s], H[s], L[s], C[s])
            seg = slice(start, ev["A"])
            touch = (Lm[seg] <= zh) & (Hm[seg] >= zl)
            rec["prior_touches"] = int(np.sum(np.diff(np.r_[0, touch.astype(int)]) == 1))
            rec.update({k: v for k, v in ev.items()})
            rec["hour"] = int(9 + (ev["A"] + 30) // 60)
            # next-session extension for unresolved meaningful rebounds (Q1 horizon 2)
            rec["next_revisit"], rec["next_break5"], rec["broke_overnight"] = None, None, None
            if ev["reb_class"] == "meaningful" and ev["D_5m"] < 0 and s + 1 < m.S and ok[s + 1] and m.prev_ok[s + 1]:
                far = (m.on_low[s + 1] < z.lo) if z.kind == "demand" else (m.on_high[s + 1] > z.hi)
                rec["broke_overnight"] = bool(far)
                if not far:
                    zl2, zh2, O2, H2, L2, C2 = sdz.mirror(z, O[s + 1], H[s + 1], L[s + 1], C[s + 1])
                    a = ev["atr"]
                    kc = ev["Cv"] if ev["Cv"] >= 0 else -1
                    rv = 0 if kc >= 0 else sdz.first(L2 <= zh2 + sdz.REVISIT_BAND * a, 0)
                    rec["next_revisit"] = int(rv) if kc < 0 else -2           # -2 = revisited same session
                    frm = 0 if kc >= 0 else rv
                    c5 = np.zeros(390, bool); c5[4::5] = True
                    rec["next_break5"] = sdz.first(c5 & (C2 < zl2), frm) if frm >= 0 else -1
            # continuation and next-session close for the primary break
            kd = ev["D_5m"]
            if kd >= 0:
                cont_ = sdz.continuation(z, O[s], H[s], L[s], C[s], kd, ev["atr"])
                if cont_:
                    rec.update(cont_)
                    if s + 1 < m.S and ok[s + 1] and m.prev_ok[s + 1]:
                        sg = 1 if z.kind == "demand" else -1
                        rec["ret_next_close_atr"] = float(sg * (O[s, kd + 1] - C[s + 1, -1]) / ev["atr"])
            rows.append(rec)
    E = pd.DataFrame(rows)
    return E, atr_min


def dedupe_breaks(E):
    """Same direction, same session, primary-break minute within 5 min -> keep the earliest-created zone."""
    P = E[(E.D_5m >= 0)].sort_values(["s", "kind", "D_5m", "zone_created_min"])
    keep, last = [], {}
    for i, r in P.iterrows():
        key = (r.s, r.kind, r.source, r.reb_class == "meaningful")
        if key in last and r.D_5m - last[key] < 5:
            continue
        last[key] = r.D_5m
        keep.append(i)
    return E.loc[keep]


# ------------------------------------------------------------------ trades
def run_trades(m, Pb, rule, stress=False):
    out = []
    last_exit = {}
    sig_col = "D_15m" if rule == "T3" else "D_5m"
    for _, r in Pb.sort_values(["s", sig_col]).iterrows():
        k = int(r[sig_col])
        if k < 0:
            continue
        if r.s in last_exit and k + 1 <= last_exit[r.s]:
            continue
        z = sdz.Zone(r.kind, r.zone_lo, r.zone_hi, r.s, 0, r.atr, 0, 0)
        t = sdz.trade(z, m.O[r.s], m.H[r.s], m.L[r.s], m.C[r.s], k, rule, stress)
        if t is None:
            continue
        last_exit[r.s] = t["exit_min"]
        out.append(dict(s=r.s, date=r.date, year=r.year, kind=r.kind, atr=r.atr, **t))
    return pd.DataFrame(out)


def trade_stats(T):
    if len(T) == 0:
        return dict(n=0)
    x = T.net_pts.values
    w, l = x[x > 0], x[x <= 0]
    cum = np.cumsum(x)
    dd = float((cum - np.maximum.accumulate(np.r_[0, cum])[1:]).min())
    return dict(n=int(len(x)), net_pts=cboot(x, T.s), net_R=cboot(T.net_R, T.s) if T.net_R.notna().any() else None,
                win_rate=float((x > 0).mean()), avg_win=float(w.mean()) if len(w) else 0.0,
                avg_loss=float(l.mean()) if len(l) else 0.0,
                profit_factor=float(w.sum() / -l.sum()) if l.sum() < 0 else np.inf, max_dd_pts=dd,
                total_pts=float(x.sum()), trades_per_year=T.groupby("year").size().to_dict(),
                by_year_net=T.groupby("year").net_pts.mean().round(2).to_dict(),
                exits=T.reason.value_counts().to_dict(), net_usd_per_MNQ=float(x.mean() * 2))


# ------------------------------------------------------------------ matched random controls (control 5)
def matched_controls(m, atr_min, Pb, per=20):
    ok = np.flatnonzero(m.tradeable & (m.split == "DEV"))
    rows = []
    for s in ok:
        for k in range(60, 325, 5):
            rows.append((s, k, m.days[s].year, atr_min[s, k], m.C[s, k] - m.C[s, k - 60], int(9 + (k + 30) // 60)))
    Pool = pd.DataFrame(rows, columns=["s", "k", "year", "atr", "mv60", "hour"]).dropna()
    cuts = {y: np.nanquantile(g.atr, [1 / 3, 2 / 3]) for y, g in Pool.groupby("year")}
    terc = lambda y, a: int(np.searchsorted(cuts[y], a))
    Pool["at"] = [terc(y, a) for y, a in zip(Pool.year, Pool.atr)]
    rng = np.random.default_rng(SEED)
    res = []
    groups = {key: g for key, g in Pool.groupby(["year", "at", "hour"])}
    for _, r in Pb.iterrows():
        kd = int(r.D_5m)
        if kd + 1 >= 385:
            continue
        d = -1 if r.kind == "demand" else 1          # trade direction in original coordinates (down for demand fail)
        tr_sign = np.sign(d * (m.C[r.s, kd] - m.C[r.s, max(0, kd - 60)]))
        key = (r.year, terc(r.year, r.atr), int(9 + (kd + 30) // 60))
        g = groups.get(key)
        if g is None:
            continue
        g = g[(g.s != r.s) & (np.sign(d * g.mv60) == tr_sign)]
        if len(g) == 0:
            continue
        pick = g.iloc[rng.integers(0, len(g), per)]
        cr = []
        for _, c in pick.iterrows():
            s, k = int(c.s), int(c.k)
            e = m.O[s, k + 1]
            a = atr_min[s, k]
            row = {f"ret{h}_atr": d * (m.C[s, k + h] - e) / a if k + h < 390 else np.nan for h in (15, 30, 60, 120)}
            row["ret_close_atr"] = d * (m.C[s, -1] - e) / a
            x = m.O[s, min(k + 1 + 60, 385)]
            row["T2_net_pts"] = d * (x - e) - 2 * sdz.TICK - sdz.COMM
            cr.append(row)
        cm = pd.DataFrame(cr).mean()
        res.append(dict(s=r.s, **{f"ctrl_{k}": v for k, v in cm.items()},
                        **{f"evt_{h}": r[h] for h in ("ret15_atr", "ret30_atr", "ret60_atr", "ret120_atr", "ret_close_atr")}))
    return pd.DataFrame(res)


# ------------------------------------------------------------------ conditions (Phase 4)
def slope_test(x, y, g, b=1000, seed=SEED):
    x, y, g = np.asarray(x, float), np.asarray(y, float), np.asarray(g)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y, g = x[ok], y[ok], g[ok]
    if len(x) < 20 or x.std() == 0:
        return dict(n=int(len(x)), slope=np.nan, p=np.nan)
    z = (x - x.mean()) / x.std()
    sl = lambda zz, yy: np.polyfit(zz, yy, 1)[0]
    est = sl(z, y)
    u, inv = np.unique(g, return_inverse=True)
    idx = [np.flatnonzero(inv == i) for i in range(len(u))]
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(b):
        ii = np.concatenate([idx[i] for i in rng.integers(0, len(u), len(u))])
        if z[ii].std() > 0:
            bs.append(sl(z[ii], y[ii]))
    bs = np.array(bs)
    p = float(min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
    t = pd.qcut(pd.Series(x).rank(method="first"), 3, labels=False)
    return dict(n=int(len(x)), slope_per_sd=float(est), ci=[float(np.quantile(bs, .025)), float(np.quantile(bs, .975))],
                p=p, tercile_means=[float(np.mean(y[t.values == i])) for i in range(3)])


def holm(ps):
    items = sorted((p, k) for k, p in ps.items() if np.isfinite(p))
    out, run, mm = {}, 0.0, len(items)
    for i, (p, k) in enumerate(items):
        run = max(run, min(1.0, (mm - i) * p)); out[k] = run
    return out


def main():
    OUT.mkdir(exist_ok=True)
    m = load()
    E, atr_min = scan(m, R=1.0)
    E.to_csv(OUT / "interactions_all.csv", index=False)
    sd = E[E.source == "sd"].copy()
    sw = E[E.source == "swing"].copy()
    report = dict(prereg="SDZ_PREREG.md", sessions=int((m.tradeable & (m.split == "DEV")).sum()))
    # ---------------- frequency
    report["frequency"] = dict(
        sd_interactions=int(len(sd)), by_class=sd.reb_class.value_counts().to_dict(),
        meaningful_by_kind=sd[sd.reb_class == "meaningful"].kind.value_counts().to_dict(),
        full_pattern_same_session=int(((sd.reb_class == "meaningful") & (sd.Cv >= 0) & (sd.D_5m >= 0)).sum()),
        swing_interactions=int(len(sw)))
    # ---------------- Q1
    q1 = {}
    for kind in ("demand", "supply", "all"):
        M = sd[(sd.reb_class == "meaningful") & ((sd.kind == kind) if kind != "all" else True)]
        rev = (M.Cv >= 0).astype(float); brk = (M.D_5m >= 0).astype(float)
        holds = ((M.Cv >= 0) & (M.D_5m < 0)).astype(float); unres = (M.Cv < 0).astype(float)
        nxt_brk = brk.copy()
        ext = M.D_5m < 0
        nb = M.loc[ext].apply(lambda r: 1.0 if (r.broke_overnight is True) or (r.next_break5 is not None
                                                                                 and r.next_break5 == r.next_break5
                                                                                 and r.next_break5 >= 0) else 0.0, axis=1)
        nxt_brk.loc[ext] = nb if len(nb) else nxt_brk.loc[ext]
        q1[kind] = dict(n=int(len(M)), p_revisit=fmt(cboot(rev, M.s), True), p_break_5m=fmt(cboot(brk, M.s), True),
                        p_holds=fmt(cboot(holds, M.s), True), p_unresolved=fmt(cboot(unres, M.s), True),
                        p_break_by_next_close=fmt(cboot(nxt_brk, M.s), True),
                        break_defs={d: fmt(cboot((M[d] >= 0).astype(float), M.s), True)
                                    for d in ("D_wick", "D_1m", "D_5m", "D_15m")},
                        min_B_to_revisit_median=float((M.Cv - M.B)[M.Cv >= 0].median()) if (M.Cv >= 0).any() else None,
                        min_B_to_break_median=float((M.D_5m - M.B)[M.D_5m >= 0].median()) if (M.D_5m >= 0).any() else None,
                        min_B_to_break_iqr=[float(x) for x in (M.D_5m - M.B)[M.D_5m >= 0].quantile([.25, .75])]
                        if (M.D_5m >= 0).any() else None)
    report["Q1"] = q1
    # rebound size vs failure (controls 1, 2 and the meaningful class)
    rb = {}
    for c in ("none", "small", "meaningful"):
        M = sd[sd.reb_class == c]
        rb[c] = dict(n=int(len(M)), p_break5_by_close=fmt(cboot((M.D_5m >= 0).astype(float), M.s), True))
    M = sd[sd.reb_class == "meaningful"]
    t = pd.qcut(M.reb_max_atr.rank(method="first"), 3, labels=["low", "mid", "high"])
    rb["meaningful_by_rebound_tercile"] = {str(k): dict(n=int(len(g)), p_break=float((g.D_5m >= 0).mean()),
                                                       reb_max_atr_median=float(g.reb_max_atr.median()))
                                           for k, g in M.groupby(t)}
    report["rebound_size_vs_failure"] = rb
    # lower-high value (revisited cases)
    Rv = M[M.Cv >= 0]
    report["lower_high"] = {str(k): dict(n=int(len(g)), p_break=fmt(cboot((g.D_5m >= 0).astype(float), g.s), True),
                                         ret60_atr=fmt(cboot(g.ret60_atr, g.s)))
                            for k, g in Rv.groupby(Rv.lower_high)}
    # ---------------- primary breaks, continuation, controls
    Pb = dedupe_breaks(sd[(sd.reb_class == "meaningful") & (sd.Cv >= 0)])
    Pb.to_csv(OUT / "primary_breaks.csv", index=False)
    cont = {}
    for kind in ("demand", "supply", "all"):
        G = Pb if kind == "all" else Pb[Pb.kind == kind]
        cont[kind] = {h: fmt(cboot(G[h], G.s)) for h in ("ret15_atr", "ret30_atr", "ret60_atr", "ret120_atr",
                                                          "ret_close_atr", "ret_next_close_atr", "mfe60_atr",
                                                          "mae60_atr", "mfe_close_atr", "mae_close_atr")}
        cont[kind]["share_ret60_gt_0.5atr"] = fmt(cboot((G.ret60_atr > 0.5).astype(float), G.s), True)
    report["continuation_primary"] = cont
    ctrl = {}
    C4 = dedupe_breaks(sd[sd.reb_class == "none"]); C2 = dedupe_breaks(sd[sd.reb_class == "small"])
    C3 = dedupe_breaks(sw[(sw.reb_class == "meaningful") & (sw.Cv >= 0)])
    for name, G in (("primary_sequence", Pb), ("ctrl1_4_no_rebound_direct_break", C4), ("ctrl2_small_rebound", C2),
                    ("ctrl3_swing_level_same_sequence", C3)):
        ctrl[name] = {h: fmt(cboot(G[h], G.s)) for h in ("ret30_atr", "ret60_atr", "ret_close_atr")}
    MC = matched_controls(m, atr_min, Pb)
    MC.to_csv(OUT / "matched_controls.csv", index=False)
    for h in ("ret30_atr", "ret60_atr", "ret120_atr", "ret_close_atr"):
        ctrl[f"ctrl5_matched_random_{h}"] = fmt(cboot(MC[f"ctrl_{h}"], MC.s))
        ctrl[f"diff_vs_matched_{h}"] = fmt(cboot(MC[f"evt_{h}"] - MC[f"ctrl_{h}"], MC.s))
    report["controls"] = ctrl
    # ---------------- Q2 trades
    q2 = {}
    for rule in ("T1", "T2", "T3"):
        for stress in (False, True):
            T = run_trades(m, Pb, rule, stress)
            T.to_csv(OUT / f"trades_{rule}{'_stress' if stress else ''}.csv", index=False)
            st = trade_stats(T)
            if st["n"]:
                st["net_pts"] = fmt(st["net_pts"]); st["net_R"] = fmt(st["net_R"]) if st["net_R"] else None
            q2[f"{rule}{'_stress' if stress else ''}"] = st
    q2["matched_random_T2_net_pts"] = fmt(cboot(MC.ctrl_T2_net_pts, MC.s))
    report["Q2"] = q2
    # ---------------- Phase 4 conditions
    var_q1 = ["reb_max_atr", "reb_duration", "atr", "prior60_ret_atr", "hour", "age_min", "prior_touches",
              "approach_atr", "width_atr"]
    M = sd[sd.reb_class == "meaningful"]
    c1 = {v: slope_test(M[v], (M.D_5m >= 0).astype(float), M.s) for v in var_q1}
    c1["lower_high"] = slope_test(Rv.lower_high.astype(float), (Rv.D_5m >= 0).astype(float), Rv.s)
    c1["return_speed"] = slope_test(Rv.return_speed, (Rv.D_5m >= 0).astype(float), Rv.s)
    h1 = holm({k: v["p"] for k, v in c1.items()})
    for k in c1:
        c1[k]["holm_p"] = h1.get(k)
    c2 = {v: slope_test(Pb[v], Pb.ret60_atr, Pb.s) for v in var_q1 + ["lower_high", "return_speed"]}
    h2 = holm({k: v["p"] for k, v in c2.items()})
    for k in c2:
        c2[k]["holm_p"] = h2.get(k)
    report["conditions_Q1_break"] = c1
    report["conditions_ret60"] = c2
    # ---------------- years & regimes
    cuts = {y: np.nanquantile(atr_min[[i for i in range(m.S) if m.days[i].year == y]], [1 / 3, 2 / 3])
            for y in sorted(set(d.year for d in m.days))}
    Pb = Pb.assign(atr_t=[int(np.searchsorted(cuts[y], a)) for y, a in zip(Pb.year, Pb.atr)])
    M = M.assign(atr_t=[int(np.searchsorted(cuts[y], a)) for y, a in zip(M.year, M.atr)])
    T1 = pd.read_csv(OUT / "trades_T1.csv")
    report["by_year"] = {int(y): dict(rebounds=int(len(g)), p_break=float((g.D_5m >= 0).mean()),
                                      primary_breaks=int((Pb.year == y).sum()),
                                      ret60_atr_mean=float(Pb[Pb.year == y].ret60_atr.mean()),
                                      T1_net_pts_mean=float(T1[T1.year == y].net_pts.mean()) if (T1.year == y).any() else None)
                         for y, g in M.groupby("year")}
    report["by_atr_regime"] = {int(k): dict(rebounds=int(len(g)), p_break=float((g.D_5m >= 0).mean()),
                                            ret60_atr_mean=float(Pb[Pb.atr_t == k].ret60_atr.mean()))
                               for k, g in M.groupby("atr_t")}
    # ---------------- sensitivity R
    sens = {}
    for R in (0.5, 1.5):
        E2, _ = scan(m, R=R, include_swing=False)
        M2 = E2[E2.reb_class == "meaningful"]
        P2 = dedupe_breaks(M2[M2.Cv >= 0])
        T2_ = trade_stats(run_trades(m, P2, "T1"))
        sens[f"R={R}"] = dict(rebounds=int(len(M2)), p_break=fmt(cboot((M2.D_5m >= 0).astype(float), M2.s), True),
                              breaks=int(len(P2)), ret60_atr=fmt(cboot(P2.ret60_atr, P2.s)),
                              T1_net_pts=fmt(T2_["net_pts"]) if T2_["n"] else "n=0")
    report["sensitivity_rebound_R"] = sens
    json.dump(report, open(OUT / "sdz_results.json", "w"), indent=1, default=str)
    print(json.dumps(report, indent=1, default=str))


if __name__ == "__main__":
    main()
